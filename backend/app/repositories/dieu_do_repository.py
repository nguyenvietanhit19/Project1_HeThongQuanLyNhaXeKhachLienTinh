"""Raw SQL cho phần điều độ viên gán xe theo CHU TRÌNH (chuyến đi + chuyến về cùng `chu_trinh_id`) —
DIEU_DO_VIEN_THIET_KE_MOI.md. Không chứa quy tắc nghiệp vụ — việc đó thuộc services/dieu_do_service.py.

Mỗi chuyến trả về kèm: thời gian chạy cả tuyến (`tong_phut` = mốc muộn nhất của tuyến_diem_don_tra), giờ kết thúc dự kiến,
điểm xuất phát/điểm đến THEO CHIỀU của chuyến.
"""

from app.db import get_connection, release_connection
from app.repositories import bien_che_sql

_SELECT_CHUYEN = """
    SELECT c.id, c.ma, c.chu_trinh_id, c.tuyen_id, t.ma AS ma_tuyen, t.ten AS ten_tuyen, c.chieu, c.gio_khoi_hanh,
           c.loai_xe_id, lx.ten AS ten_loai_xe, c.trang_thai, c.dang_hoan, c.xe_id, x.bien_so AS bien_so_xe, x.trang_thai AS trang_thai_xe, c.xe_thuc_te_id,
           x.co_mat_o_goc_tu AS co_mat_o_goc_tu_xe, x.diem_goc_id AS diem_goc_xe_id, dg.ten AS ten_diem_goc_xe,
           xt.bien_so AS bien_so_xe_thuc_te, xt.trang_thai AS trang_thai_xe_thuc_te,
           c.co_canh_bao_xung_dot_vi_tri, c.loai_su_co, c.ly_do_su_co, c.ly_do_hoan, c.bao_xe_hong_luc, c.bao_xe_hong_mo_ta,
           c.gio_xac_nhan_xuat_phat, c.gio_hoan_thanh, c.dang_di_chuyen, c.gio_bat_dau_su_co, c.gio_dieu_xe_thay,
           c.quay_ve_tu_luc, c.quay_ve_xong_luc, c.huy_truoc_gio_chay_luc, c.ly_do_huy_truoc_gio_chay,
           qv.ma AS ma_chuyen_quay_ve_truoc, qv.diem_id AS diem_quay_ve_id, qv.ten_diem AS ten_diem_quay_ve,
           CASE WHEN c.trang_thai = 'chua_khoi_hanh' THEN (
               SELECT c2.ma FROM chuyen_xe c2
               WHERE c2.trang_thai = 'gap_su_co' AND c2.id <> c.id
                 AND COALESCE(c2.xe_thuc_te_id, c2.xe_id) = COALESCE(c.xe_thuc_te_id, c.xe_id)
               LIMIT 1) END AS ma_chuyen_su_co_cua_xe,
           tp.tong_phut,
           c.gio_khoi_hanh + tp.tong_phut * interval '1 minute' AS gio_ket_thuc,
           CASE WHEN c.chieu = 'xuoi' THEN dau.diem_id ELSE cuoi.diem_id END AS diem_di_id,
           CASE WHEN c.chieu = 'xuoi' THEN dau.ten ELSE cuoi.ten END AS ten_diem_di,
           CASE WHEN c.chieu = 'xuoi' THEN cuoi.diem_id ELSE dau.diem_id END AS diem_den_id,
           CASE WHEN c.chieu = 'xuoi' THEN cuoi.ten ELSE dau.ten END AS ten_diem_den
    FROM chuyen_xe c
    JOIN tuyen t ON t.id = c.tuyen_id
    JOIN loai_xe lx ON lx.id = c.loai_xe_id
    LEFT JOIN xe x ON x.id = c.xe_id
    LEFT JOIN diem_don_tra dg ON dg.id = x.diem_goc_id
    LEFT JOIN xe xt ON xt.id = c.xe_thuc_te_id
    JOIN LATERAL (
        SELECT COALESCE(MAX(thoi_gian_du_kien_phut), 0) AS tong_phut FROM tuyen_diem_don_tra WHERE tuyen_id = c.tuyen_id
    ) tp ON true
    JOIN LATERAL (
        SELECT d.diem_don_tra_id AS diem_id, dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id
        WHERE d.tuyen_id = c.tuyen_id ORDER BY d.thu_tu ASC LIMIT 1
    ) dau ON true
    JOIN LATERAL (
        SELECT d.diem_don_tra_id AS diem_id, dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id
        WHERE d.tuyen_id = c.tuyen_id ORDER BY d.thu_tu DESC LIMIT 1
    ) cuoi ON true
    -- Chuyến gần nhất TRƯỚC đó của cùng xe (bỏ qua chuyến hủy trước giờ chạy — xe không đi): nếu đó là chuyến bị hủy giữa đường cho
    -- xe quay về thì xe đã về lại điểm xuất phát của chuyến ấy (12/12/2026) → chuyến này phải xuất phát đúng ở đó, không thì cần xử lý.
    LEFT JOIN LATERAL (
        SELECT c2.ma, c2.quay_ve_tu_luc, dq.diem_don_tra_id AS diem_id, ddq.ten AS ten_diem
        FROM chuyen_xe c2
        JOIN LATERAL (
            SELECT d.diem_don_tra_id FROM tuyen_diem_don_tra d WHERE d.tuyen_id = c2.tuyen_id
            ORDER BY CASE WHEN c2.chieu = 'xuoi' THEN d.thu_tu ELSE -d.thu_tu END LIMIT 1
        ) dq ON true
        JOIN diem_don_tra ddq ON ddq.id = dq.diem_don_tra_id
        WHERE c.trang_thai = 'chua_khoi_hanh' AND c2.id <> c.id AND c2.gio_khoi_hanh < c.gio_khoi_hanh
          AND COALESCE(c2.xe_thuc_te_id, c2.xe_id) = COALESCE(c.xe_thuc_te_id, c.xe_id)
          AND c2.huy_truoc_gio_chay_luc IS NULL
        ORDER BY c2.gio_khoi_hanh DESC LIMIT 1
    ) qv ON qv.quay_ve_tu_luc IS NOT NULL
"""

_SELECT_XE = """
    SELECT x.id, x.bien_so, x.loai_xe_id, x.trang_thai, x.tuyen_id, x.diem_goc_id, d.ten AS ten_diem_goc, x.co_mat_o_goc_tu,
           """ + bien_che_sql.cot_hieu_luc("x") + """
    FROM xe x
    JOIN diem_don_tra d ON d.id = x.diem_goc_id
"""


def _thanh_dict(cur, row):
    if row is None:
        return None
    cols = [d[0] for d in cur.description]
    return dict(zip(cols, row))


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def danh_sach_chuyen_trong_cua_so(tu_thoi_diem, den_thoi_diem, tuyen_ids: list[str] | None) -> list[dict]:
    """Các chuyến `chua_khoi_hanh` thuộc những chu trình có chuyến đầu khởi hành trong [tu, den) — cộng các chu trình có chuyến
    ĐANG HOÃN (đã quá giờ mà chưa có xe, NGHIEP_VU.md mục 3.3) dù giờ khởi hành đã qua, vì điều độ viên vẫn phải gán xe cho chúng.
    `tuyen_ids` khác None thì chỉ lấy các tuyến đó (phạm vi của điều độ viên = tuyến được phân công; danh sách rỗng = không có gì).
    Sắp theo giờ khởi hành."""
    if tuyen_ids is not None and not tuyen_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            tham_so: list = [tu_thoi_diem, den_thoi_diem]
            loc_tuyen = ""
            if tuyen_ids is not None:
                loc_tuyen = " AND c.tuyen_id = ANY(%s::uuid[])"
                tham_so.append(tuyen_ids)
            cur.execute(
                _SELECT_CHUYEN
                + """
                WHERE c.trang_thai = 'chua_khoi_hanh'
                  AND c.chu_trinh_id IN (
                      SELECT chu_trinh_id FROM chuyen_xe
                      WHERE chu_trinh_id IS NOT NULL AND trang_thai = 'chua_khoi_hanh'
                      GROUP BY chu_trinh_id
                      HAVING (MIN(gio_khoi_hanh) >= %s AND MIN(gio_khoi_hanh) < %s) OR bool_or(dang_hoan)
                  )"""
                + loc_tuyen
                + " ORDER BY c.gio_khoi_hanh, c.chieu DESC",
                tham_so,
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def danh_sach_chuyen_theo_khoang(tu_thoi_diem, den_thoi_diem, tuyen_ids: list[str] | None) -> list[dict]:
    """Trang Gán xe (sửa 12/12/2026): MỌI chuyến (mọi trạng thái — để điều độ viên quan sát cả chuyến đã qua giờ / đã chạy) của những chu
    trình có chuyến đầu khởi hành trong [tu, den) (den None = không giới hạn về sau), cộng chu trình còn chuyến ĐANG HOÃN dù giờ đã qua.
    Sắp theo giờ khởi hành."""
    if tuyen_ids is not None and not tuyen_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            tham_so: dict = {"tu": tu_thoi_diem, "den": den_thoi_diem}
            loc_tuyen = ""
            if tuyen_ids is not None:
                loc_tuyen = " AND c.tuyen_id = ANY(%(tuyen_ids)s::uuid[])"
                tham_so["tuyen_ids"] = tuyen_ids
            cur.execute(
                _SELECT_CHUYEN
                + """
                WHERE c.chu_trinh_id IN (
                      SELECT chu_trinh_id FROM chuyen_xe
                      WHERE chu_trinh_id IS NOT NULL
                      GROUP BY chu_trinh_id
                      HAVING (MIN(gio_khoi_hanh) >= %(tu)s AND (%(den)s::timestamptz IS NULL OR MIN(gio_khoi_hanh) < %(den)s::timestamptz))
                          OR bool_or(dang_hoan AND trang_thai = 'chua_khoi_hanh')
                  )"""
                + loc_tuyen
                + " ORDER BY c.gio_khoi_hanh, c.chieu DESC",
                tham_so,
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def _chuyen_cua_chu_trinh(cur, chu_trinh_id: str, khoa: bool = False) -> list[dict]:
    cur.execute(
        _SELECT_CHUYEN + " WHERE c.chu_trinh_id = %s ORDER BY c.gio_khoi_hanh" + (" FOR UPDATE OF c" if khoa else ""),
        (chu_trinh_id,),
    )
    return _thanh_list(cur, cur.fetchall())


def lay_chu_trinh(chu_trinh_id: str) -> list[dict]:
    """Mọi chuyến (mọi trạng thái) của chu trình, theo giờ khởi hành. Rỗng nếu không có chu trình này."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            return _chuyen_cua_chu_trinh(cur, chu_trinh_id)
    finally:
        release_connection(conn)


_SELECT_XE_DE_CHON = """
    SELECT x.id, x.bien_so, x.loai_xe_id, x.trang_thai, x.tuyen_id, x.diem_goc_id, d.ten AS ten_diem_goc, x.co_mat_o_goc_tu,
           lx.ma AS ma_loai_xe, lx.ten AS ten_loai_xe,
           CASE WHEN jsonb_typeof(lx.so_do_ghe) = 'array' THEN jsonb_array_length(lx.so_do_ghe) ELSE 0 END AS so_ghe,
           COALESCE((SELECT max((g->>'tang')::int)
                     FROM jsonb_array_elements(CASE WHEN jsonb_typeof(lx.so_do_ghe) = 'array' THEN lx.so_do_ghe ELSE '[]'::jsonb END) g), 1) AS so_tang,
           t.ma AS ma_tuyen_co_dinh, t.ten AS ten_tuyen_co_dinh,
           """ + bien_che_sql.cot_hieu_luc("x") + """
    FROM xe x
    JOIN diem_don_tra d ON d.id = x.diem_goc_id
    JOIN loai_xe lx ON lx.id = x.loai_xe_id
    LEFT JOIN tuyen t ON t.id = x.tuyen_id
"""


def danh_sach_xe_de_chon() -> list[dict]:
    """MỌI xe còn dùng (trừ `ngung_su_dung`) kèm loại xe, số ghế/tầng và tuyến cố định — để điều độ viên xem cả xe không phù hợp
    (khác loại, đang bảo trì...) cùng vị trí của chúng, không chỉ xe gán được."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE_DE_CHON + " WHERE x.trang_thai <> 'ngung_su_dung' ORDER BY x.bien_so")
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def thong_tin_diem(diem_ids: list[str]) -> dict[str, dict]:
    """Khu vực + địa chỉ của các điểm đón/trả (để điều độ viên biết xe đang ở đâu, không chỉ tên văn phòng)."""
    if not diem_ids:
        return {}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT d.id, kv.ten AS ten_khu_vuc, d.dia_chi
                   FROM diem_don_tra d JOIN khu_vuc kv ON kv.id = d.khu_vuc_id
                   WHERE d.id = ANY(%s::uuid[])""",
                ([str(i) for i in diem_ids],),
            )
            return {str(r["id"]): r for r in _thanh_list(cur, cur.fetchall())}
    finally:
        release_connection(conn)


def _lich_xe(cur, xe_id: str, tu_khung, den_khung, moc_truoc, loai_tru_ids: list[str]) -> dict:
    """Lịch của 1 xe quanh một chu trình (không tính chính các chuyến của chu trình đó, `loai_tru_ids`):
    "Xe của chuyến" ở đây là xe THỰC SỰ chạy: xe chạy thay nếu có (`xe_thuc_te_id`), không thì xe gốc — nên xe đang bị thay
    ra được coi là rảnh ở chuyến đó, còn xe chạy thay thì bận.
    - trong_khoang: chuyến chồng lên [tu_khung, den_khung];
    - truoc: chuyến gần nhất kết thúc không muộn hơn `moc_truoc` — để suy ra vị trí xe tại giờ khởi hành;
    - sau: chuyến sớm nhất khởi hành từ `den_khung` trở đi — để kiểm tra chu trình không làm hỏng chuyến kế tiếp."""
    cur.execute(
        "SELECT * FROM (" + _SELECT_CHUYEN + """
            WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = %s AND c.trang_thai <> 'da_huy' AND NOT (c.id = ANY(%s::uuid[]))
        ) q WHERE q.gio_khoi_hanh < %s AND q.gio_ket_thuc > %s ORDER BY q.gio_khoi_hanh""",
        (xe_id, loai_tru_ids, den_khung, tu_khung),
    )
    trong_khoang = _thanh_list(cur, cur.fetchall())
    cur.execute(
        "SELECT * FROM (" + _SELECT_CHUYEN + """
            WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = %s AND c.trang_thai <> 'da_huy' AND NOT (c.id = ANY(%s::uuid[]))
        ) q WHERE q.gio_ket_thuc <= %s ORDER BY q.gio_ket_thuc DESC LIMIT 1""",
        (xe_id, loai_tru_ids, moc_truoc),
    )
    truoc = _thanh_dict(cur, cur.fetchone())
    cur.execute(
        _SELECT_CHUYEN + """
            WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = %s AND c.trang_thai <> 'da_huy' AND NOT (c.id = ANY(%s::uuid[]))
              AND c.gio_khoi_hanh >= %s
            ORDER BY c.gio_khoi_hanh LIMIT 1""",
        (xe_id, loai_tru_ids, den_khung),
    )
    sau = _thanh_dict(cur, cur.fetchone())
    return {"trong_khoang": trong_khoang, "truoc": truoc, "sau": sau}


def lich_cac_xe(xe_ids: list[str], tu_khung, den_khung, moc_truoc, loai_tru_ids: list[str]) -> dict[str, dict]:
    """Lịch quanh chu trình của nhiều xe trong 1 kết nối — khóa kết quả là str(xe_id)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            return {str(xe_id): _lich_xe(cur, str(xe_id), tu_khung, den_khung, moc_truoc, loai_tru_ids) for xe_id in xe_ids}
    finally:
        release_connection(conn)


def gan_xe_cho_chu_trinh(chu_trinh_id: str, xe_id: str, kiem_tra) -> list[dict]:
    """Khóa dòng xe rồi dòng các chuyến của chu trình (FOR UPDATE, luôn theo thứ tự xe → chuyến để không bế tắc), gọi
    `kiem_tra(chuyen, xe, lich_xe)` (service ném GiaTriLoi/KhongTimThay... nếu không được gán) rồi gán `xe_id` cho mọi
    chuyến `chua_khoi_hanh` của chu trình — tất cả trong 1 giao dịch. Nhờ khóa dòng xe, 2 điều độ viên cùng gán 1 xe cho 2
    chu trình chồng giờ sẽ được xử lý tuần tự (người sau thấy lịch người trước đã ghi). `lich_xe(tu_khung, den_khung,
    moc_truoc, loai_tru_ids)` đọc cùng giao dịch. Trả về các chuyến của chu trình sau khi gán."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE + " WHERE x.id = %s FOR UPDATE OF x", (xe_id,))
            xe = _thanh_dict(cur, cur.fetchone())
            chuyen = _chuyen_cua_chu_trinh(cur, chu_trinh_id, khoa=True)
            kiem_tra(
                chuyen,
                xe,
                lambda tu_khung, den_khung, moc_truoc, loai_tru_ids: _lich_xe(cur, xe_id, tu_khung, den_khung, moc_truoc, loai_tru_ids),
            )
            cur.execute(
                "UPDATE chuyen_xe SET xe_id = %s, dang_hoan = false, ly_do_hoan = NULL, co_canh_bao_xung_dot_vi_tri = false, "
                "bao_xe_hong_luc = NULL, bao_xe_hong_mo_ta = NULL WHERE chu_trinh_id = %s AND trang_thai = 'chua_khoi_hanh'",
                (xe_id, chu_trinh_id),
            )
            ket_qua = _chuyen_cua_chu_trinh(cur, chu_trinh_id)
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def _khoa_xe_va_chuyen(cur, chu_trinh_id: str, xe_id: str | None):
    """Khóa dòng xe (nếu có) rồi các chuyến của chu trình — luôn theo thứ tự xe → chuyến để không bế tắc."""
    xe = None
    if xe_id:
        cur.execute(_SELECT_XE + " WHERE x.id = %s FOR UPDATE OF x", (xe_id,))
        xe = _thanh_dict(cur, cur.fetchone())
    return xe, _chuyen_cua_chu_trinh(cur, chu_trinh_id, khoa=True)


def thay_xe_cho_chu_trinh(chu_trinh_id: str, xe_thay_id: str, kiem_tra) -> list[dict]:
    """UC-20: cho xe `xe_thay_id` CHẠY THAY các chuyến `chua_khoi_hanh` đã có xe của chu trình — chỉ ghi `xe_thuc_te_id`, giữ nguyên
    `xe_id` (xe gốc) để sau này trả về xe gốc được. Cùng kiểu khóa/kiểm tra trong 1 giao dịch như `gan_xe_cho_chu_trinh`;
    `kiem_tra(chuyen, xe, lich_xe)` ném lỗi nếu không được. Tắt cờ cảnh báo vị trí của các chuyến đó (đã được xử lý)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            xe, chuyen = _khoa_xe_va_chuyen(cur, chu_trinh_id, xe_thay_id)
            kiem_tra(
                chuyen,
                xe,
                lambda tu_khung, den_khung, moc_truoc, loai_tru_ids: _lich_xe(cur, xe_thay_id, tu_khung, den_khung, moc_truoc, loai_tru_ids),
            )
            cur.execute(
                "UPDATE chuyen_xe SET xe_thuc_te_id = %s, co_canh_bao_xung_dot_vi_tri = false, dang_hoan = false, ly_do_hoan = NULL, "
                "bao_xe_hong_luc = NULL, bao_xe_hong_mo_ta = NULL WHERE chu_trinh_id = %s AND trang_thai = 'chua_khoi_hanh' AND xe_id IS NOT NULL",
                (xe_thay_id, chu_trinh_id),
            )
            # Xe gốc bị thay: bỏ mốc "có mặt ở văn phòng gốc" cũ — nhắc "xe gốc đã sửa xong" chỉ hiện khi quản lý bật lại Hoạt động
            cur.execute(
                "UPDATE xe SET co_mat_o_goc_tu = NULL WHERE id IN (SELECT xe_id FROM chuyen_xe WHERE chu_trinh_id = %s AND xe_thuc_te_id IS NOT NULL)",
                (chu_trinh_id,),
            )
            ket_qua = _chuyen_cua_chu_trinh(cur, chu_trinh_id)
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tra_xe_goc_nhieu_chu_trinh(xe_goc_id: str, chu_trinh_ids: list[str], xet, ghi: bool) -> list[dict]:
    """UC-20 "Trả về xe gốc" (chốt 13/12/2026): trả LẦN LƯỢT các chu trình `chu_trinh_ids` (chu trình được chọn trước, rồi các chu trình
    sau đang chạy thay) về xe gốc trong 1 giao dịch — chu trình sau thấy lịch của xe gốc đã gồm các chu trình trả trước (vị trí / trùng lịch).
    `xet(thu_tu, chu_trinh_id, chuyen, xe_goc, lich_xe)` trả dict có `tra_duoc`; chu trình không trả được thì giữ nguyên xe chạy thay,
    chu trình được chọn (thu_tu 0) không trả được thì dừng luôn. `ghi=False` = xem trước: chạy y hệt rồi ROLLBACK (không khóa dòng)."""
    conn = get_connection()
    try:
        ket_qua = []
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE + " WHERE x.id = %s" + (" FOR UPDATE OF x" if ghi else ""), (xe_goc_id,))
            xe = _thanh_dict(cur, cur.fetchone())
            for i, ct in enumerate(chu_trinh_ids):
                chuyen = _chuyen_cua_chu_trinh(cur, ct, khoa=ghi)
                kq = xet(i, ct, chuyen, xe,
                         lambda tu_khung, den_khung, moc_truoc, loai_tru_ids: _lich_xe(cur, xe_goc_id, tu_khung, den_khung, moc_truoc, loai_tru_ids))
                kq["chu_trinh_id"] = ct
                if kq["tra_duoc"]:
                    cur.execute(
                        "UPDATE chuyen_xe SET xe_thuc_te_id = NULL, dang_hoan = false, ly_do_hoan = NULL, bao_xe_hong_luc = NULL, "
                        "bao_xe_hong_mo_ta = NULL WHERE chu_trinh_id = %s AND trang_thai = 'chua_khoi_hanh' AND xe_id = %s",
                        (ct, xe_goc_id),
                    )
                    kq["chuyen_sau"] = _chuyen_cua_chu_trinh(cur, ct)
                ket_qua.append(kq)
                if i == 0 and not kq["tra_duoc"]:
                    break
        if ghi:
            conn.commit()
        else:
            conn.rollback()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def danh_sach_chuyen_gap_su_co(tuyen_ids: list[str] | None) -> list[dict]:
    """Các chuyến đang `gap_su_co` (xe đang dọc đường, chưa xử lý xong) thuộc `tuyen_ids` (None = mọi tuyến), mới nhất trước."""
    if tuyen_ids is not None and not tuyen_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            tham_so: list = []
            loc_tuyen = ""
            if tuyen_ids is not None:
                loc_tuyen = " AND c.tuyen_id = ANY(%s::uuid[])"
                tham_so.append(tuyen_ids)
            cur.execute(_SELECT_CHUYEN + " WHERE c.trang_thai = 'gap_su_co'" + loc_tuyen + " ORDER BY c.gio_khoi_hanh DESC", tham_so)
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Thống kê tổng quan (trang Tổng quan của điều độ viên)
# ---------------------------------------------------------
def thong_ke_doi_xe(tu_thoi_diem, den_thoi_diem) -> dict:
    """Đội xe toàn hệ thống (xe dùng chung giữa các tuyến, NGHIEP_VU.md mục 8.6): số xe hoạt động / bảo trì, trong số hoạt động bao nhiêu
    xe dự phòng (không cố định tuyến) và bao nhiêu xe cố định tuyến, bao nhiêu xe RẢNH (chưa có chuyến nào chưa kết thúc khởi hành trong
    [tu, den) — tính xe chạy thay nếu có). Bỏ qua xe `ngung_su_dung`."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*) FILTER (WHERE x.trang_thai = 'hoat_dong') AS hoat_dong,
                       count(*) FILTER (WHERE x.trang_thai = 'bao_tri') AS bao_tri,
                       count(*) FILTER (WHERE x.trang_thai = 'hoat_dong' AND x.tuyen_id IS NULL) AS du_phong,
                       count(*) FILTER (WHERE x.trang_thai = 'hoat_dong' AND x.tuyen_id IS NOT NULL) AS co_dinh_tuyen,
                       count(*) FILTER (WHERE x.trang_thai = 'hoat_dong' AND NOT EXISTS (
                           SELECT 1 FROM chuyen_xe c
                           WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = x.id AND c.trang_thai NOT IN ('da_huy', 'hoan_thanh')
                             AND c.gio_khoi_hanh >= %s AND c.gio_khoi_hanh < %s)) AS ranh
                FROM xe x WHERE x.trang_thai <> 'ngung_su_dung'
                """,
                (tu_thoi_diem, den_thoi_diem),
            )
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def dem_chuyen_theo_trang_thai(tu_thoi_diem, den_thoi_diem, tuyen_ids: list[str] | None) -> dict[str, int]:
    """Số chuyến khởi hành trong [tu, den) theo trạng thái (`hoan_thanh`, `dang_chay`, `gap_su_co`, `da_huy`, `chua_khoi_hanh`),
    thuộc `tuyen_ids` (None = mọi tuyến)."""
    if tuyen_ids is not None and not tuyen_ids:
        return {}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            tham_so: list = [tu_thoi_diem, den_thoi_diem]
            loc_tuyen = ""
            if tuyen_ids is not None:
                loc_tuyen = " AND tuyen_id = ANY(%s::uuid[])"
                tham_so.append(tuyen_ids)
            cur.execute(
                "SELECT trang_thai, count(*) FROM chuyen_xe WHERE gio_khoi_hanh >= %s AND gio_khoi_hanh < %s" + loc_tuyen + " GROUP BY trang_thai",
                tham_so,
            )
            return {tt: int(so) for tt, so in cur.fetchall()}
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Cho job nhắc / đang hoãn (jobs/quet_chuyen_chua_co_xe.py)
# ---------------------------------------------------------
def chuyen_chua_gan_xe_sap_toi(tu_thoi_diem, den_thoi_diem) -> list[dict]:
    """Chuyến `chua_khoi_hanh` CHƯA có xe (`xe_id` NULL), chưa bị hoãn, khởi hành trong (tu, den] — để nhắc điều độ viên."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                _SELECT_CHUYEN + """
                WHERE c.trang_thai = 'chua_khoi_hanh' AND c.xe_id IS NULL AND NOT c.dang_hoan
                  AND c.gio_khoi_hanh > %s AND c.gio_khoi_hanh <= %s
                ORDER BY c.gio_khoi_hanh""",
                (tu_thoi_diem, den_thoi_diem),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def danh_dau_dang_hoan_chuyen_qua_gio(bay_gio, tu_thoi_diem) -> list[dict]:
    """UC-44 ⏱: chuyến `chua_khoi_hanh` đã tới/quá giờ khởi hành (trong khoảng [tu_thoi_diem, bay_gio]) mà `xe_id` vẫn NULL → bật
    `dang_hoan`. Chặn dưới `tu_thoi_diem` để chuyến quá khứ xa (dữ liệu cũ chưa từng chạy) không bị hoãn hàng loạt và báo khách nhầm.
    Trả các chuyến vừa được bật (chỉ những chuyến đổi từ chưa hoãn sang hoãn, nên mỗi chuyến chỉ được báo 1 lần). Câu UPDATE duy nhất nên 2 lần chạy job
    chồng nhau cũng không bật/báo trùng."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe SET dang_hoan = true, ly_do_hoan = 'Chưa có xe'
                WHERE trang_thai = 'chua_khoi_hanh' AND xe_id IS NULL AND NOT dang_hoan AND gio_khoi_hanh <= %s AND gio_khoi_hanh >= %s
                RETURNING id
                """,
                (bay_gio, tu_thoi_diem),
            )
            ids = [str(r[0]) for r in cur.fetchall()]
            ket_qua = []
            if ids:
                cur.execute(_SELECT_CHUYEN + " WHERE c.id = ANY(%s::uuid[]) ORDER BY c.gio_khoi_hanh", (ids,))
                ket_qua = _thanh_list(cur, cur.fetchall())
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Tab "Điều hành" + "Tra cứu chuyến" của điều độ viên
# ---------------------------------------------------------
def _loc_tuyen(tuyen_ids: list[str] | None, tham_so: dict) -> str:
    if tuyen_ids is None:
        return ""
    tham_so["tuyen_ids"] = tuyen_ids
    return " AND c.tuyen_id = ANY(%(tuyen_ids)s::uuid[])"


def danh_sach_dieu_hanh(bay_gio, den_sap_toi, tu_qua_gio, dau_ngay, tuyen_ids: list[str] | None) -> list[dict]:
    """Chuyến cho bảng Điều hành: đang chạy / gặp sự cố (mọi lúc); chưa khởi hành mà đang hoãn (mọi lúc) hoặc khởi hành trong
    [tu_qua_gio, den_sap_toi) (gồm cả chuyến đã quá giờ mà chưa xuất phát); đã xong / đã hủy trong ngày (từ `dau_ngay`)."""
    if tuyen_ids is not None and not tuyen_ids:
        return []
    tham_so = {"bay_gio": bay_gio, "den": den_sap_toi, "tu_qua": tu_qua_gio, "dau_ngay": dau_ngay}
    loc = _loc_tuyen(tuyen_ids, tham_so)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                _SELECT_CHUYEN + """
                WHERE (c.trang_thai IN ('dang_chay', 'gap_su_co')
                   OR (c.trang_thai = 'da_huy' AND c.quay_ve_tu_luc IS NOT NULL AND c.quay_ve_xong_luc IS NULL)
                   OR (c.trang_thai = 'chua_khoi_hanh' AND (c.dang_hoan OR (c.gio_khoi_hanh >= %(tu_qua)s AND c.gio_khoi_hanh < %(den)s)))
                   OR (c.trang_thai IN ('hoan_thanh', 'da_huy') AND COALESCE(c.gio_hoan_thanh, c.gio_khoi_hanh) >= %(dau_ngay)s
                       AND c.gio_khoi_hanh <= %(bay_gio)s))""" + loc + " ORDER BY c.gio_khoi_hanh",
                tham_so,
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def tra_cuu_chuyen(tu_thoi_diem, den_thoi_diem, tuyen_ids: list[str] | None, tuyen_id: str | None, trang_thai: str | None,
                   gioi_han: int) -> list[dict]:
    """Chuyến (mọi trạng thái) khởi hành trong [tu, den) thuộc phạm vi người gọi, mới nhất trước — tab Tra cứu chuyến. Tìm theo từ
    khóa làm ở service (trên kết quả đã giới hạn theo ngày)."""
    if tuyen_ids is not None and not tuyen_ids:
        return []
    tham_so = {"tu": tu_thoi_diem, "den": den_thoi_diem, "gioi_han": gioi_han}
    loc = _loc_tuyen(tuyen_ids, tham_so)
    if tuyen_id:
        loc += " AND c.tuyen_id = %(tuyen_id)s"
        tham_so["tuyen_id"] = tuyen_id
    if trang_thai == "dang_hoan":
        loc += " AND c.dang_hoan"
    elif trang_thai:
        loc += " AND c.trang_thai = %(trang_thai)s"
        tham_so["trang_thai"] = trang_thai
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                _SELECT_CHUYEN + " WHERE c.gio_khoi_hanh >= %(tu)s AND c.gio_khoi_hanh < %(den)s" + loc
                + " ORDER BY c.gio_khoi_hanh DESC LIMIT %(gioi_han)s",
                tham_so,
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def lay_xe(xe_id: str) -> dict | None:
    """1 xe (không khóa) — cùng cột như khi gán: trạng thái, điểm gốc, mốc có mặt ở gốc, số tài xế / phụ xe hiệu lực."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE + " WHERE x.id = %s", (xe_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def dat_co_mat_o_goc(xe_id: str, tu_luc) -> None:
    """Ghi mốc xe có mặt ở văn phòng gốc (NULL = bỏ mốc)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE xe SET co_mat_o_goc_tu = %s WHERE id = %s", (tu_luc, xe_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def chuyen_cua_xe_ngoai(xe_id: str, loai_tru_ids: list[str]) -> dict:
    """Ngoài các chuyến `loai_tru_ids` (chu trình sắp trả về xe gốc), xe này (là xe THỰC SỰ chạy) còn:
    - ke_tiep: chuyến chưa khởi hành sớm nhất (có ⇒ xe ở lại chạy tiếp, không về văn phòng gốc);
    - cuoi: chuyến (không hủy) khởi hành muộn nhất — xe sẽ ở điểm đến của nó."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            dk = " WHERE COALESCE(c.xe_thuc_te_id, c.xe_id) = %s AND NOT (c.id = ANY(%s::uuid[])) AND c.trang_thai {} "
            cur.execute(_SELECT_CHUYEN + dk.format("= 'chua_khoi_hanh'") + " ORDER BY c.gio_khoi_hanh LIMIT 1", (xe_id, loai_tru_ids))
            ke_tiep = _thanh_dict(cur, cur.fetchone())
            cur.execute(_SELECT_CHUYEN + dk.format("<> 'da_huy'") + " ORDER BY c.gio_khoi_hanh DESC LIMIT 1", (xe_id, loai_tru_ids))
            return {"ke_tiep": ke_tiep, "cuoi": _thanh_dict(cur, cur.fetchone())}
    finally:
        release_connection(conn)


def dem_don_tren_chuyen(chuyen_ids: list[str]) -> dict[str, int]:
    """Số đơn gửi hàng đã chất lên từng chuyến (`da_len_xe`)."""
    if not chuyen_ids:
        return {}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT chuyen_id, count(*) FROM don_hang WHERE chuyen_id = ANY(%s::uuid[]) AND trang_thai = 'da_len_xe' GROUP BY chuyen_id",
                        (chuyen_ids,))
            return {str(cid): n for cid, n in cur.fetchall()}
    finally:
        release_connection(conn)


def phut_giua_hai_diem(tuyen_id: str, diem_a: str, diem_b: str) -> int | None:
    """Thời gian chạy (phút) giữa 2 điểm cùng nằm trên tuyến — theo mốc thời gian dự kiến của tuyến. None nếu 1 trong 2 không thuộc tuyến."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT abs(a.thoi_gian_du_kien_phut - b.thoi_gian_du_kien_phut)
                   FROM tuyen_diem_don_tra a JOIN tuyen_diem_don_tra b ON b.tuyen_id = a.tuyen_id
                   WHERE a.tuyen_id = %s AND a.diem_don_tra_id = %s AND b.diem_don_tra_id = %s""",
                (tuyen_id, diem_a, diem_b),
            )
            dong = cur.fetchone()
            return int(dong[0]) if dong else None
    finally:
        release_connection(conn)


def chu_trinh_khac_dang_chay_thay(xe_goc_id: str, bo_chu_trinh_id: str) -> list[dict]:
    """Các chu trình KHÁC của xe gốc này đang có chuyến chưa khởi hành do xe khác chạy thay — chuyến chạy thay sớm nhất của mỗi chu trình,
    theo giờ."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT ON (q.chu_trinh_id) * FROM (" + _SELECT_CHUYEN + """
                    WHERE c.xe_id = %s AND c.xe_thuc_te_id IS NOT NULL AND c.trang_thai = 'chua_khoi_hanh' AND c.chu_trinh_id <> %s
                ) q ORDER BY q.chu_trinh_id, q.gio_khoi_hanh""",
                (xe_goc_id, bo_chu_trinh_id),
            )
            return sorted(_thanh_list(cur, cur.fetchall()), key=lambda c: c["gio_khoi_hanh"])
    finally:
        release_connection(conn)


def thong_tin_them_cua_chuyen(chuyen_ids: list[str], xe_ids: list[str]) -> dict:
    """Số liệu kèm theo cho thẻ chuyến (1 lượt truy vấn cho cả danh sách):
    - so_ve: {chuyen_id: số vé còn hiệu lực (giữ chỗ còn hạn, đã trả, đã lên/xuống xe)};
    - so_khach_tren_xe: {chuyen_id: số vé đang `da_len_xe`};
    - diem_cuoi: {chuyen_id: {ten, gio_thuc_te, so_diem}} — điểm phụ xe xác nhận tới gần nhất;
    - phu_xe: {xe_id: [{ho_ten, so_dien_thoai}]} — phụ xe đang hoạt động trong biên chế xe."""
    kq = {"so_ve": {}, "so_khach_tren_xe": {}, "diem_cuoi": {}, "phu_xe": {}}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if chuyen_ids:
                cur.execute(
                    """
                    SELECT chuyen_id,
                           count(*) FILTER (WHERE trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe')
                                             OR (trang_thai = 'khong_den' AND gio_thanh_toan IS NOT NULL)
                                             OR (trang_thai = 'giu_cho' AND (han_giu_cho_den IS NULL OR han_giu_cho_den > now()))),
                           count(*) FILTER (WHERE trang_thai = 'da_len_xe')
                    FROM ve WHERE chuyen_id = ANY(%s::uuid[]) GROUP BY chuyen_id
                    """,
                    (chuyen_ids,),
                )
                for cid, so_ve, tren_xe in cur.fetchall():
                    kq["so_ve"][str(cid)] = so_ve
                    kq["so_khach_tren_xe"][str(cid)] = tren_xe
                cur.execute(
                    """
                    SELECT DISTINCT ON (ls.chuyen_id) ls.chuyen_id, dd.ten, ls.gio_thuc_te,
                           count(*) OVER (PARTITION BY ls.chuyen_id) AS so_diem
                    FROM lich_su_diem_dung_chuyen ls JOIN diem_don_tra dd ON dd.id = ls.diem_don_tra_id
                    WHERE ls.chuyen_id = ANY(%s::uuid[])
                    ORDER BY ls.chuyen_id, ls.gio_thuc_te DESC
                    """,
                    (chuyen_ids,),
                )
                for cid, ten, gio, so_diem in cur.fetchall():
                    kq["diem_cuoi"][str(cid)] = {"ten": ten, "gio_thuc_te": gio, "so_diem": so_diem}
            if xe_ids:
                cur.execute(
                    """
                    SELECT xn.xe_id, n.ho_ten, n.so_dien_thoai
                    FROM xe_nhan_su xn JOIN nhan_su_van_hanh n ON n.id = xn.nhan_su_van_hanh_id
                    WHERE xn.xe_id = ANY(%s::uuid[]) AND xn.trang_thai = 'dang_hoat_dong' AND n.trang_thai = 'dang_lam'
                      AND n.chuc_danh = 'phu_xe'
                    ORDER BY n.ho_ten
                    """,
                    (xe_ids,),
                )
                for xe_id, ho_ten, sdt in cur.fetchall():
                    kq["phu_xe"].setdefault(str(xe_id), []).append({"ho_ten": ho_ten, "so_dien_thoai": sdt})
        return kq
    finally:
        release_connection(conn)


def go_xe_cho_chu_trinh(chu_trinh_id: str, kiem_tra) -> list[dict]:
    """Gỡ xe gốc khỏi mọi chuyến `chua_khoi_hanh` của chu trình (khóa các chuyến, gọi `kiem_tra(chuyen)` trước khi ghi). Chuyến đã quá
    giờ khởi hành thì chuyển ngay "đang hoãn" (chưa có xe); chuyến chưa tới giờ thì quay về "chưa gán xe". Trả các chuyến sau khi gỡ."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            chuyen = _chuyen_cua_chu_trinh(cur, chu_trinh_id, khoa=True)
            kiem_tra(chuyen)
            cur.execute(
                "UPDATE chuyen_xe SET xe_id = NULL, co_canh_bao_xung_dot_vi_tri = false, dang_hoan = (gio_khoi_hanh <= now()), "
                "ly_do_hoan = CASE WHEN gio_khoi_hanh <= now() THEN 'Nhà xe đang bố trí lại xe' END, bao_xe_hong_luc = NULL, bao_xe_hong_mo_ta = NULL "
                "WHERE chu_trinh_id = %s AND trang_thai = 'chua_khoi_hanh'",
                (chu_trinh_id,),
            )
            ket_qua = _chuyen_cua_chu_trinh(cur, chu_trinh_id)
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def lay_chuyen(chuyen_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_CHUYEN + " WHERE c.id = %s", (chuyen_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def dat_dang_hoan(chuyen_id: str, gia_tri: bool, ly_do: str | None = None) -> bool:
    """Bật / tắt "đang hoãn" cho 1 chuyến còn `chua_khoi_hanh` và đang ở trạng thái ngược lại (bật thì lưu lý do, tắt thì xóa).
    False nếu chuyến vừa đổi trạng thái."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE chuyen_xe SET dang_hoan = %s, ly_do_hoan = %s WHERE id = %s AND trang_thai = 'chua_khoi_hanh' AND dang_hoan <> %s",
                (gia_tri, (ly_do or None) if gia_tri else None, chuyen_id, gia_tri),
            )
            doi = cur.rowcount == 1
        conn.commit()
        return doi
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
