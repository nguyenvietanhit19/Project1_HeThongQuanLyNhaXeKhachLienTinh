"""Raw SQL cho xử lý sự cố GIỮA ĐƯỜNG (UC-19, chốt 30/11/2026, sửa 07/12/2026): cho chạy tiếp, đổi nguyên nhân, điều xe thay giữa
đường, khách xuống giữa đường / hủy nhận hoàn (đủ 2 tiếng, lỗi nhà xe), hủy chuyến quay về (khách quan) và trả khách / hàng khi quay về.
Không chứa quy tắc nghiệp vụ — việc đó thuộc services/su_co_giua_duong_service.py.
"""

from app.db import get_connection, release_connection

# Vé "còn được phục vụ" trên chuyến: đã trả tiền mà chưa lên xe, hoặc đang ngồi trên xe. Vé đã xuống xe là đã được phục vụ xong.
_VE_CON_PHUC_VU = "('da_thanh_toan', 'da_len_xe')"

_COT_VE_HOAN = """v.id AS ve_id, v.ma_ve, v.gia, v.khach_hang_id, v.phuong_thuc_thanh_toan, v.ma_tham_chieu_vnpay,
                  v.ma_giao_dich_cong_thanh_toan"""


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def cho_chay_tiep(chuyen_id: str) -> bool:
    """gap_su_co → dang_chay (giữ nguyên loại / lý do / giờ dừng để xem lại). False nếu chuyến không còn gặp sự cố."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE chuyen_xe SET trang_thai = 'dang_chay', gio_dieu_xe_thay = NULL WHERE id = %s AND trang_thai = 'gap_su_co'", (chuyen_id,))
            doi = cur.rowcount == 1
        conn.commit()
        return doi
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# Lý do hoàn tiền phát sinh TRONG sự cố giữa đường (quyền lợi đã trao cho khách → không đổi nguyên nhân sự cố được nữa)
_LY_DO_HOAN_SU_CO = "('loi_nha_xe_giua_duong', 'tu_dong_hoan_qua_3_tieng')"


def doi_nguyen_nhan(chuyen_id: str, loai_su_co: str) -> bool:
    """Đổi lỗi nhà xe ↔ khách quan khi chuyến còn gặp sự cố và CHƯA có vé nào được hoàn vì sự cố (quyền lợi đã phát sinh)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe SET loai_su_co = %s
                WHERE id = %s AND trang_thai = 'gap_su_co' AND loai_su_co IS DISTINCT FROM %s
                  AND NOT EXISTS (SELECT 1 FROM lich_su_hoan_tien h JOIN ve v ON v.id = h.ve_id
                                  WHERE v.chuyen_id = chuyen_xe.id AND h.ly_do IN """ + _LY_DO_HOAN_SU_CO + """)
                """,
                (loai_su_co, chuyen_id, loai_su_co),
            )
            doi = cur.rowcount == 1
        conn.commit()
        return doi
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def so_ve_da_hoan_vi_su_co(chuyen_id: str) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT count(*) FROM lich_su_hoan_tien h JOIN ve v ON v.id = h.ve_id WHERE v.chuyen_id = %s AND h.ly_do IN {_LY_DO_HOAN_SU_CO}",
                (chuyen_id,),
            )
            return int(cur.fetchone()[0])
    finally:
        release_connection(conn)


def chuyen_chua_chay_cua_xe(xe_id: str, bo_qua_chuyen_id: str) -> list[dict]:
    """Chuyến chưa khởi hành đang do xe này chạy (xe chạy thay nếu có, không thì xe gốc) — sẽ chuyển sang xe thay khi xe hỏng giữa đường."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.id, c.ma, c.xe_id, c.xe_thuc_te_id, c.gio_khoi_hanh,
                       c.gio_khoi_hanh + COALESCE((SELECT MAX(thoi_gian_du_kien_phut) FROM tuyen_diem_don_tra WHERE tuyen_id = c.tuyen_id), 0)
                           * interval '1 minute' AS gio_ket_thuc
                FROM chuyen_xe c
                WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = %s AND c.trang_thai = 'chua_khoi_hanh' AND c.id <> %s
                ORDER BY c.gio_khoi_hanh
                """,
                (xe_id, bo_qua_chuyen_id),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def lich_cac_xe(xe_ids: list[str], tu_luc) -> list[dict]:
    """Chuyến còn hiệu lực (chưa chạy / đang chạy / gặp sự cố) của các xe, kết thúc từ `tu_luc` trở đi — để biết xe nào đang bận,
    xe nào trùng lịch với các chuyến sắp nhận."""
    if not xe_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT * FROM (
                    SELECT COALESCE(c.xe_thuc_te_id, c.xe_id) AS xe_chay_id, c.id, c.ma,
                           CASE WHEN c.trang_thai = 'da_huy' THEN 'dang_quay_ve' ELSE c.trang_thai END AS trang_thai, c.gio_khoi_hanh,
                           c.gio_khoi_hanh + COALESCE((SELECT MAX(thoi_gian_du_kien_phut) FROM tuyen_diem_don_tra WHERE tuyen_id = c.tuyen_id), 0)
                               * interval '1 minute' AS gio_ket_thuc
                    FROM chuyen_xe c
                    WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = ANY(%s::uuid[])
                      AND (c.trang_thai IN ('chua_khoi_hanh', 'dang_chay', 'gap_su_co')
                           OR (c.trang_thai = 'da_huy' AND c.quay_ve_tu_luc IS NOT NULL AND c.quay_ve_xong_luc IS NULL))
                ) l
                WHERE l.trang_thai <> 'chua_khoi_hanh' OR l.gio_ket_thuc >= %s
                ORDER BY l.gio_khoi_hanh
                """,
                ([str(x) for x in xe_ids], tu_luc),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def thay_xe_giua_duong(chuyen_id: str, xe_moi_id: str, xe_hong_id: str, chuyen_tuong_lai_ids: list[str], kiem_tra) -> None:
    """1 giao dịch: khóa xe mới + xe hỏng + các chuyến, gọi `kiem_tra()` (đọc lại trạng thái đã khóa), rồi
    - chuyến đang gặp sự cố và các chuyến chưa chạy của xe hỏng: xe chạy thực tế = xe mới (nếu xe mới chính là xe gốc của chuyến thì bỏ
      xe chạy thay); các chuyến chưa chạy hết hoãn / hết báo xe hỏng / gỡ cờ cảnh báo vị trí;
    - xe hỏng chuyển 'bao_tri' (chuyến của chính nó sẽ hiện "xe bảo trì" nếu còn sót)."""
    ids = [chuyen_id, *chuyen_tuong_lai_ids]
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, trang_thai FROM xe WHERE id = ANY(%s::uuid[]) ORDER BY id FOR UPDATE", ([xe_moi_id, xe_hong_id],))
            cur.execute("SELECT id FROM chuyen_xe WHERE id = ANY(%s::uuid[]) ORDER BY id FOR UPDATE", (ids,))
            kiem_tra()
            cur.execute(
                """
                UPDATE chuyen_xe SET xe_thuc_te_id = CASE WHEN xe_id = %s THEN NULL ELSE %s::uuid END, gio_dieu_xe_thay = now()
                WHERE id = %s AND trang_thai = 'gap_su_co' AND gio_dieu_xe_thay IS NULL
                """,
                (xe_moi_id, xe_moi_id, chuyen_id),
            )
            if cur.rowcount != 1:
                from app.utils.loi import GiaTriLoi
                raise GiaTriLoi("Chuyến đã được điều xe thay hoặc không còn gặp sự cố, vui lòng tải lại")
            if chuyen_tuong_lai_ids:
                cur.execute(
                    """
                    UPDATE chuyen_xe SET xe_thuc_te_id = CASE WHEN xe_id = %s THEN NULL ELSE %s::uuid END,
                           dang_hoan = false, ly_do_hoan = NULL, bao_xe_hong_luc = NULL, bao_xe_hong_mo_ta = NULL,
                           co_canh_bao_xung_dot_vi_tri = false
                    WHERE id = ANY(%s::uuid[]) AND trang_thai = 'chua_khoi_hanh'
                    """,
                    (xe_moi_id, xe_moi_id, chuyen_tuong_lai_ids),
                )
            cur.execute("UPDATE xe SET trang_thai = 'bao_tri' WHERE id = %s AND trang_thai = 'hoat_dong'", (xe_hong_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def _ve_hoan(cur, moi: dict) -> list[dict]:
    """Các vé vừa tạo yêu cầu hoàn, kèm thông tin thanh toán để thử hoàn VNPay ngay."""
    if not moi:
        return []
    cur.execute(f"SELECT {_COT_VE_HOAN} FROM ve v WHERE v.id = ANY(%s::uuid[])", (list(moi),))
    return [{**v, "hoan_tien_id": moi[str(v["ve_id"])]} for v in _thanh_list(cur, cur.fetchall())]


def huy_chuyen_quay_ve(chuyen_id: str) -> tuple[list[dict], int, int]:
    """Sự cố khách quan không thể đi tiếp — 1 giao dịch:
    - chuyến → da_huy, quay_ve_tu_luc = now() (xe đang quay về: vẫn chiếm xe tới khi phụ xe xác nhận quay về xong);
    - vé CHƯA TỚI NƠI (đã trả tiền: chưa lên xe hoặc đang ngồi trên xe) → yêu cầu hoàn 100% ('bat_kha_khang_khong_hoan_thanh');
      vé chưa lên xe → da_huy ngay; vé đang trên xe GIỮ da_len_xe tới khi phụ xe trả khách về đúng điểm đã lên (lúc đó → da_huy);
    - vé giữ chỗ chưa trả tiền → da_huy. Vé đã xuống xe giữ nguyên (đã được phục vụ xong).
    Trả (vé vừa tạo yêu cầu hoàn, số vé chưa lên xe bị hủy, số khách còn trên xe)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE chuyen_xe SET trang_thai = 'da_huy', quay_ve_tu_luc = now(), quay_ve_xong_luc = NULL
                   WHERE id = %s AND trang_thai = 'gap_su_co' AND loai_su_co = 'loi_khach_quan'""",
                (chuyen_id,),
            )
            if cur.rowcount != 1:
                from app.utils.loi import GiaTriLoi
                raise GiaTriLoi("Chuyến không còn gặp sự cố khách quan, vui lòng tải lại")
            cur.execute(
                f"""
                INSERT INTO lich_su_hoan_tien (ve_id, ly_do, so_tien, trang_thai)
                SELECT v.id, 'bat_kha_khang_khong_hoan_thanh', v.gia, 'cho_xu_ly' FROM ve v
                WHERE v.chuyen_id = %s AND v.trang_thai IN {_VE_CON_PHUC_VU}
                ON CONFLICT (ve_id) DO NOTHING
                RETURNING ve_id, id AS hoan_tien_id
                """,
                (chuyen_id,),
            )
            ket_qua = _ve_hoan(cur, {str(r[0]): str(r[1]) for r in cur.fetchall()})
            cur.execute("UPDATE ve SET trang_thai = 'da_huy', gio_huy = now() WHERE chuyen_id = %s AND trang_thai = 'da_thanh_toan'", (chuyen_id,))
            so_ve_huy = cur.rowcount
            cur.execute("UPDATE ve SET trang_thai = 'da_huy', gio_huy = now() WHERE chuyen_id = %s AND trang_thai = 'giu_cho'", (chuyen_id,))
            cur.execute("SELECT count(*) FROM ve WHERE chuyen_id = %s AND trang_thai = 'da_len_xe'", (chuyen_id,))
            so_tren_xe = int(cur.fetchone()[0])
        conn.commit()
        return ket_qua, so_ve_huy, so_tren_xe
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def khach_xuong_giua_duong(chuyen_id: str, ve_id: str) -> dict | None:
    """Khách tự xuống khi xe đang gặp sự cố (không hoàn tiền): da_len_xe → da_xuong_xe. None nếu vé không còn trên xe / chuyến không còn
    gặp sự cố."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ve SET trang_thai = 'da_xuong_xe', gio_xuong_xe = now()
                WHERE id = %s AND chuyen_id = %s AND trang_thai = 'da_len_xe'
                  AND EXISTS (SELECT 1 FROM chuyen_xe c WHERE c.id = %s AND c.trang_thai = 'gap_su_co')
                RETURNING ma_ve, so_ghe
                """,
                (ve_id, chuyen_id, chuyen_id),
            )
            row = cur.fetchone()
        conn.commit()
        return {"ma_ve": row[0], "so_ghe": row[1]} if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def huy_ve_hoan_tien_su_co(chuyen_id: str, ve_id: str, so_gio: int) -> dict:
    """Lỗi nhà xe, xe dừng đủ `so_gio` tiếng: vé (chưa lên xe hoặc đang trên xe) → da_huy + yêu cầu hoàn 100% ('loi_nha_xe_giua_duong').
    Điều kiện kiểm lại trong giao dịch (khóa chuyến). Trả vé kèm thông tin thanh toán + hoan_tien_id."""
    from app.utils.loi import GiaTriLoi
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT 1 FROM chuyen_xe WHERE id = %s AND trang_thai = 'gap_su_co' AND loai_su_co = 'loi_nha_xe'
                     AND gio_bat_dau_su_co <= now() - make_interval(hours => %s) FOR UPDATE""",
                (chuyen_id, so_gio),
            )
            if cur.fetchone() is None:
                raise GiaTriLoi(f"Chuyến không còn gặp sự cố lỗi nhà xe đủ {so_gio} tiếng, vui lòng tải lại")
            cur.execute(
                f"""UPDATE ve SET trang_thai = 'da_huy', gio_huy = now()
                    WHERE id = %s AND chuyen_id = %s AND trang_thai IN {_VE_CON_PHUC_VU} RETURNING id""",
                (ve_id, chuyen_id),
            )
            if cur.fetchone() is None:
                raise GiaTriLoi("Vé không còn ở trạng thái hủy được (chỉ vé đã thanh toán chưa lên xe hoặc đang trên xe), vui lòng tải lại")
            cur.execute(
                """INSERT INTO lich_su_hoan_tien (ve_id, ly_do, so_tien, trang_thai)
                   SELECT v.id, 'loi_nha_xe_giua_duong', v.gia, 'cho_xu_ly' FROM ve v WHERE v.id = %s
                   ON CONFLICT (ve_id) DO NOTHING RETURNING ve_id, id""",
                (ve_id,),
            )
            r = cur.fetchone()
            if r is None:
                raise GiaTriLoi("Vé này đã có yêu cầu hoàn tiền")
            ket_qua = _ve_hoan(cur, {str(r[0]): str(r[1])})[0]
            cur.execute("SELECT so_ghe FROM ve WHERE id = %s", (ve_id,))
            ket_qua["so_ghe"] = cur.fetchone()[0]
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


_DANG_QUAY_VE = "c.trang_thai = 'da_huy' AND c.quay_ve_tu_luc IS NOT NULL AND c.quay_ve_xong_luc IS NULL"


def tra_khach_quay_ve(chuyen_id: str, ve_id: str) -> dict | None:
    """Xe quay về: khách (vé đã hoàn từ lúc hủy chuyến) xuống xe → da_huy. None nếu không còn trên xe / chuyến không đang quay về."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE ve SET trang_thai = 'da_huy', gio_huy = now(), gio_xuong_xe = now()
                WHERE id = %s AND chuyen_id = %s AND trang_thai = 'da_len_xe'
                  AND EXISTS (SELECT 1 FROM chuyen_xe c WHERE c.id = %s AND {_DANG_QUAY_VE})
                RETURNING ma_ve, so_ghe
                """,
                (ve_id, chuyen_id, chuyen_id),
            )
            row = cur.fetchone()
        conn.commit()
        return {"ma_ve": row[0], "so_ghe": row[1]} if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tra_hang_quay_ve(chuyen_id: str, don_hang_id: str, nguoi_dung_id: str) -> str | None:
    """Xe quay về: đơn đang trên xe trả về văn phòng gửi → cho_van_chuyen, gỡ khỏi chuyến (văn phòng gửi giữ, chờ chuyến sau hoặc người
    gửi lấy lại — phần xử lý tiếp do nhóm gửi hàng). Ghi người thực hiện cho lịch sử trạng thái đơn. Trả mã vận đơn, None nếu không đổi."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT set_config('app.nguoi_dung_id', %s, true)", (str(nguoi_dung_id),))
            cur.execute(
                f"""
                UPDATE don_hang SET trang_thai = 'cho_van_chuyen', chuyen_id = NULL
                WHERE id = %s AND chuyen_id = %s AND trang_thai = 'da_len_xe'
                  AND EXISTS (SELECT 1 FROM chuyen_xe c WHERE c.id = %s AND {_DANG_QUAY_VE})
                RETURNING ma_van_don
                """,
                (don_hang_id, chuyen_id, chuyen_id),
            )
            row = cur.fetchone()
        conn.commit()
        return row[0] if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def quay_ve_xong(chuyen_id: str) -> tuple[bool, int, int]:
    """Phụ xe xác nhận đã quay về xong. Chỉ được khi không còn khách / hàng nào trên xe. Trả (đã ghi, số khách còn, số đơn còn)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT 1 FROM chuyen_xe c WHERE c.id = %s AND {_DANG_QUAY_VE} FOR UPDATE", (chuyen_id,))
            if cur.fetchone() is None:
                from app.utils.loi import GiaTriLoi
                raise GiaTriLoi("Chuyến không ở trạng thái đang quay về, vui lòng tải lại")
            cur.execute("SELECT count(*) FROM ve WHERE chuyen_id = %s AND trang_thai = 'da_len_xe'", (chuyen_id,))
            so_khach = int(cur.fetchone()[0])
            cur.execute("SELECT count(*) FROM don_hang WHERE chuyen_id = %s AND trang_thai = 'da_len_xe'", (chuyen_id,))
            so_don = int(cur.fetchone()[0])
            if so_khach or so_don:
                conn.rollback()
                return False, so_khach, so_don
            cur.execute("UPDATE chuyen_xe SET quay_ve_xong_luc = now() WHERE id = %s", (chuyen_id,))
        conn.commit()
        return True, 0, 0
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
