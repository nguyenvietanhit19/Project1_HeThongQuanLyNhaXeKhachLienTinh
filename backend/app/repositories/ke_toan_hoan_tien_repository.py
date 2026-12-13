"""Raw SQL cho trang Hoàn tiền vé của kế toán (UC-22) — bảng lich_su_hoan_tien + cuoc_goi_hoan_tien.

- Danh sách khoản hoàn kèm vé, chuyến, khách, cuộc gọi gần nhất và giao dịch VNPay (nếu khách đã trả qua VNPay).
- Ghi cuộc gọi (chỉ thêm).
- Lưu trước tài khoản nhận (khách đọc qua điện thoại) → "Bắt đầu chuyển khoản" (đánh dấu ai đang chuyển) → xác nhận đã chuyển
  kèm mã giao dịch. Mọi điều kiện (còn chờ, ai đang chuyển, đã có tài khoản) đặt NGAY TRONG câu UPDATE.
- Đánh dấu đã chuyển khoản / đã hoàn qua VNPay: chỉ khi khoản còn `cho_xu_ly`, khóa dòng để 2 kế toán không xử lý trùng.
"""

from typing import Any, Callable

from app.db import get_connection, release_connection


def _danh_sach(cur: Any) -> list[dict]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


# Giao dịch VNPay đã trừ tiền của khoản hoàn: khoản "thanh toán không ghi nhận được" lưu ngay trên khoản hoàn,
# các khoản khác lấy trên vé (chỉ vé trả qua VNPay mới có đủ cả mã tham chiếu lẫn mã giao dịch của cổng).
_COT = """
    ht.id, ht.ve_id, ht.ly_do, ht.so_tien, ht.trang_thai, ht.ma_giao_dich_hoan_tien, ht.nhan_vien_xu_ly_id,
    ht.so_tai_khoan_nhan, ht.ten_ngan_hang_nhan, ht.ten_chu_tai_khoan_nhan, ht.thoi_gian_xac_dinh, ht.thoi_gian_hoan_xong,
    xl.ho_ten AS ten_nguoi_xu_ly,
    ht.dang_chuyen_khoan_boi, ht.dang_chuyen_khoan_luc, ck.ho_ten AS ten_nguoi_dang_chuyen,
    ht.tai_khoan_nhap_luc, tn.ho_ten AS ten_nguoi_nhap_tai_khoan,
    v.ma_ve, v.ma_dat_cho, v.so_ghe, v.trang_thai AS trang_thai_ve, v.phuong_thuc_thanh_toan, v.kenh_ban,
    v.gia AS gia_ve, v.gio_thanh_toan, v.gio_huy, kh.email AS email_khach,
    COALESCE(c.ly_do_huy_truoc_gio_chay, c.ly_do_su_co, c.ly_do_hoan) AS ly_do_chuyen, c.trang_thai AS trang_thai_chuyen,
    COALESCE(kh.ho_ten, v.ten_khach_vang_lai) AS ten_khach,
    COALESCE(kh.so_dien_thoai, v.sdt_khach_vang_lai) AS sdt_khach,
    (v.khach_hang_id IS NOT NULL) AS co_tai_khoan,
    c.ma AS ma_chuyen, c.gio_khoi_hanh, t.ma AS ma_tuyen, t.ten AS ten_tuyen,
    dd.ten AS ten_diem_don, dt.ten AS ten_diem_tra,
    gd.ma_tham_chieu_vnpay, gd.ma_giao_dich_cong,
    (SELECT COALESCE(SUM(v2.gia), 0) FROM ve v2 WHERE v2.ma_tham_chieu_vnpay = gd.ma_tham_chieu_vnpay) AS tong_tien_giao_dich,
    cg.ket_qua AS cuoc_goi_ket_qua, cg.hen_goi_lai_luc AS cuoc_goi_hen_luc, cg.noi_dung AS cuoc_goi_noi_dung,
    cg.thoi_gian AS cuoc_goi_luc, cg.ten_nguoi AS cuoc_goi_nguoi,
    (SELECT count(*) FROM cuoc_goi_hoan_tien x WHERE x.hoan_tien_id = ht.id) AS so_cuoc_goi
"""

_TU = """
    FROM lich_su_hoan_tien ht
    JOIN ve v ON v.id = ht.ve_id
    JOIN chuyen_xe c ON c.id = v.chuyen_id
    JOIN tuyen t ON t.id = c.tuyen_id
    LEFT JOIN diem_don_tra dd ON dd.id = v.diem_don_id
    LEFT JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
    LEFT JOIN nguoi_dung kh ON kh.id = v.khach_hang_id
    LEFT JOIN nguoi_dung xl ON xl.id = ht.nhan_vien_xu_ly_id
    LEFT JOIN nguoi_dung ck ON ck.id = ht.dang_chuyen_khoan_boi
    LEFT JOIN nguoi_dung tn ON tn.id = ht.tai_khoan_nhap_boi
    LEFT JOIN LATERAL (
        SELECT CASE WHEN ht.ma_tham_chieu_vnpay_da_tru IS NOT NULL THEN ht.ma_tham_chieu_vnpay_da_tru
                    WHEN v.phuong_thuc_thanh_toan = 'chuyen_khoan' AND v.ma_giao_dich_cong_thanh_toan IS NOT NULL
                    THEN v.ma_tham_chieu_vnpay END AS ma_tham_chieu_vnpay,
               CASE WHEN ht.ma_tham_chieu_vnpay_da_tru IS NOT NULL THEN ht.ma_giao_dich_cong_da_tru
                    WHEN v.phuong_thuc_thanh_toan = 'chuyen_khoan' AND v.ma_tham_chieu_vnpay IS NOT NULL
                    THEN v.ma_giao_dich_cong_thanh_toan END AS ma_giao_dich_cong
    ) gd ON true
    LEFT JOIN LATERAL (
        SELECT g.ket_qua, g.hen_goi_lai_luc, g.noi_dung, g.thoi_gian, n.ho_ten AS ten_nguoi
        FROM cuoc_goi_hoan_tien g JOIN nguoi_dung n ON n.id = g.nguoi_id
        WHERE g.hoan_tien_id = ht.id ORDER BY g.thoi_gian DESC LIMIT 1
    ) cg ON true
"""


def danh_sach(trang_thai: str, gioi_han: int = 500) -> list[dict]:
    """Khoản hoàn theo trạng thái. Chờ xử lý: khoản đã tới giờ hẹn gọi lại lên đầu, rồi khoản cũ nhất,
    khoản hẹn gọi lại chưa tới giờ xuống cuối. Đã xử lý: mới xong trước."""
    if trang_thai == "cho_xu_ly":
        thu_tu = """CASE WHEN cg.ket_qua = 'hen_goi_lai' AND cg.hen_goi_lai_luc <= now() THEN 0
                         WHEN cg.ket_qua = 'hen_goi_lai' THEN 2 ELSE 1 END,
                    CASE WHEN cg.ket_qua = 'hen_goi_lai' THEN cg.hen_goi_lai_luc END,
                    ht.thoi_gian_xac_dinh"""
    else:
        thu_tu = "ht.thoi_gian_hoan_xong DESC NULLS LAST"
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {_COT} {_TU} WHERE ht.trang_thai = %s ORDER BY {thu_tu} LIMIT %s", (trang_thai, gioi_han))
            return _danh_sach(cur)
    finally:
        release_connection(conn)


def lay(hoan_tien_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {_COT} {_TU} WHERE ht.id = %s", (hoan_tien_id,))
            ds = _danh_sach(cur)
            return ds[0] if ds else None
    finally:
        release_connection(conn)


def cac_cuoc_goi(hoan_tien_id: str) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT g.id, g.ket_qua, g.hen_goi_lai_luc, g.noi_dung, g.thoi_gian, n.ho_ten AS ten_nguoi
                   FROM cuoc_goi_hoan_tien g JOIN nguoi_dung n ON n.id = g.nguoi_id
                   WHERE g.hoan_tien_id = %s ORDER BY g.thoi_gian DESC""",
                (hoan_tien_id,),
            )
            return _danh_sach(cur)
    finally:
        release_connection(conn)


def them_cuoc_goi(hoan_tien_id: str, nguoi_id: str, ket_qua: str, hen_goi_lai_luc, noi_dung: str | None) -> bool:
    """Chỉ ghi được khi khoản còn `cho_xu_ly`. Trả False nếu khoản đã được xử lý xong."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO cuoc_goi_hoan_tien (hoan_tien_id, nguoi_id, ket_qua, hen_goi_lai_luc, noi_dung)
                   SELECT ht.id, %s, %s, %s, %s FROM lich_su_hoan_tien ht WHERE ht.id = %s AND ht.trang_thai = 'cho_xu_ly'""",
                (nguoi_id, ket_qua, hen_goi_lai_luc, noi_dung, hoan_tien_id),
            )
            ok = cur.rowcount == 1
        conn.commit()
        return ok
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def _cap_nhat_1_dong(sql: str, tham_so: tuple) -> bool:
    """Chạy 1 câu UPDATE có điều kiện; True nếu khớp đúng 1 dòng."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, tham_so)
            ok = cur.rowcount == 1
        conn.commit()
        return ok
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def luu_tai_khoan(hoan_tien_id: str, nguoi_id: str, so_tai_khoan: str, ten_ngan_hang: str, ten_chu_tai_khoan: str) -> bool:
    """Lưu / sửa tài khoản nhận khi khoản còn chờ và CHƯA ai bắt đầu chuyển khoản."""
    return _cap_nhat_1_dong(
        """UPDATE lich_su_hoan_tien
           SET so_tai_khoan_nhan = %s, ten_ngan_hang_nhan = %s, ten_chu_tai_khoan_nhan = %s,
               tai_khoan_nhap_boi = %s, tai_khoan_nhap_luc = now()
           WHERE id = %s AND trang_thai = 'cho_xu_ly' AND dang_chuyen_khoan_boi IS NULL""",
        (so_tai_khoan, ten_ngan_hang, ten_chu_tai_khoan, nguoi_id, hoan_tien_id),
    )


def bat_dau_chuyen_khoan(hoan_tien_id: str, nguoi_id: str, nhan_thay: bool) -> bool:
    """Đánh dấu `nguoi_id` đang chuyển khoản. Cần đã có tài khoản nhận; người khác đang chuyển thì chỉ được khi `nhan_thay`.
    Bấm lại khi chính mình đang chuyển: giữ nguyên giờ bắt đầu."""
    return _cap_nhat_1_dong(
        """UPDATE lich_su_hoan_tien
           SET dang_chuyen_khoan_luc = CASE WHEN dang_chuyen_khoan_boi = %s THEN dang_chuyen_khoan_luc ELSE now() END,
               dang_chuyen_khoan_boi = %s
           WHERE id = %s AND trang_thai = 'cho_xu_ly' AND so_tai_khoan_nhan IS NOT NULL
             AND (dang_chuyen_khoan_boi IS NULL OR dang_chuyen_khoan_boi = %s OR %s)""",
        (nguoi_id, nguoi_id, hoan_tien_id, nguoi_id, nhan_thay),
    )


def thoi_chuyen_khoan(hoan_tien_id: str, nguoi_id: str) -> bool:
    """Người đang chuyển bấm "Thôi, chưa chuyển": bỏ dấu, khoản trở lại chờ."""
    return _cap_nhat_1_dong(
        """UPDATE lich_su_hoan_tien SET dang_chuyen_khoan_boi = NULL, dang_chuyen_khoan_luc = NULL
           WHERE id = %s AND trang_thai = 'cho_xu_ly' AND dang_chuyen_khoan_boi = %s""",
        (hoan_tien_id, nguoi_id),
    )


def danh_dau_da_chuyen_khoan(hoan_tien_id: str, nguoi_id: str, ma_giao_dich: str) -> bool:
    """Người đang chuyển khoản xác nhận đã chuyển (tài khoản nhận đã lưu trước) + mã giao dịch ngân hàng.
    False nếu khoản không còn chờ hoặc người này không phải người đang chuyển."""
    return _cap_nhat_1_dong(
        """UPDATE lich_su_hoan_tien
           SET trang_thai = 'da_hoan_chuyen_khoan_thu_cong', nhan_vien_xu_ly_id = %s,
               ma_giao_dich_hoan_tien = %s, thoi_gian_hoan_xong = now(),
               dang_chuyen_khoan_boi = NULL, dang_chuyen_khoan_luc = NULL
           WHERE id = %s AND trang_thai = 'cho_xu_ly' AND dang_chuyen_khoan_boi = %s""",
        (nguoi_id, ma_giao_dich, hoan_tien_id, nguoi_id),
    )


def khoa_va_hoan(hoan_tien_id: str, nguoi_id: str, goi_cong: Callable[[], str | None]) -> str:
    """Khóa dòng khoản hoàn (còn `cho_xu_ly`) trong lúc gọi cổng VNPay để 2 người bấm cùng lúc không hoàn 2 lần.
    `goi_cong()` trả mã giao dịch hoàn nếu thành công, None nếu không. Trả: da_hoan · that_bai · dang_xu_ly (người khác
    đang hoàn) · dang_chuyen_khoan (có kế toán đang chuyển khoản tay) · khong_con_cho (đã xử lý xong)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout = '1s'")
            try:
                cur.execute("SELECT trang_thai, dang_chuyen_khoan_boi FROM lich_su_hoan_tien WHERE id = %s FOR UPDATE NOWAIT",
                            (hoan_tien_id,))
            except Exception as loi:  # noqa: BLE001 — dòng đang bị khóa bởi người khác
                conn.rollback()
                if getattr(loi, "pgcode", None) == "55P03":
                    return "dang_xu_ly"
                raise
            dong = cur.fetchone()
            if not dong or dong[0] != "cho_xu_ly":
                conn.rollback()
                return "khong_con_cho"
            if dong[1] is not None:
                conn.rollback()
                return "dang_chuyen_khoan"
            ma_hoan = goi_cong()
            if not ma_hoan:
                conn.rollback()
                return "that_bai"
            cur.execute(
                """UPDATE lich_su_hoan_tien SET trang_thai = 'da_hoan_tu_dong', ma_giao_dich_hoan_tien = %s,
                          nhan_vien_xu_ly_id = %s, thoi_gian_hoan_xong = now()
                   WHERE id = %s""",
                (ma_hoan, nguoi_id, hoan_tien_id),
            )
        conn.commit()
        return "da_hoan"
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# ====================================================================
# Lịch sử chi tiền của kế toán: hoàn vé đã xong + bồi thường khiếu nại đã chi (14/12/2026)
# ====================================================================

_SO_CHI = """
    SELECT 'hoan_ve' AS loai, ht.id::text AS id, v.ma_ve AS ma, v.ma_dat_cho AS ma_phu, ht.ly_do,
           ht.so_tien::bigint AS so_tien,
           CASE WHEN ht.trang_thai = 'da_hoan_tu_dong' THEN 'vnpay' ELSE 'chuyen_khoan' END AS cach,
           ht.ma_giao_dich_hoan_tien AS ma_giao_dich,
           COALESCE(kh.ho_ten, v.ten_khach_vang_lai) AS ten_khach, COALESCE(kh.so_dien_thoai, v.sdt_khach_vang_lai) AS sdt_khach,
           ht.so_tai_khoan_nhan AS so_tai_khoan, ht.ten_ngan_hang_nhan AS ngan_hang, ht.ten_chu_tai_khoan_nhan AS chu_tai_khoan,
           ht.nhan_vien_xu_ly_id::text AS nguoi_xu_ly_id, xl.ho_ten AS ten_nguoi_xu_ly, ht.thoi_gian_hoan_xong AS thoi_gian
    FROM lich_su_hoan_tien ht
    JOIN ve v ON v.id = ht.ve_id
    LEFT JOIN nguoi_dung kh ON kh.id = v.khach_hang_id
    LEFT JOIN nguoi_dung xl ON xl.id = ht.nhan_vien_xu_ly_id
    WHERE ht.trang_thai <> 'cho_xu_ly' AND ht.thoi_gian_hoan_xong IS NOT NULL
    UNION ALL
    SELECT 'khieu_nai', k.id::text, k.so_bien_ban, d.ma_van_don, k.loai,
           (k.tien_hoan_cuoc + k.tien_den_bu)::bigint, 'chuyen_khoan', k.ma_giao_dich_chi,
           k.ten_nguoi_khieu_nai, k.sdt_nguoi_khieu_nai, k.so_tai_khoan, k.ngan_hang, k.ten_chu_tai_khoan,
           k.ke_toan_chi_id::text, kt.ho_ten, k.thoi_gian_chi
    FROM khieu_nai_don_hang k
    JOIN don_hang d ON d.id = k.don_hang_id
    LEFT JOIN nguoi_dung kt ON kt.id = k.ke_toan_chi_id
    WHERE k.trang_thai = 'hoan_tat' AND k.thoi_gian_chi IS NOT NULL
"""


def lich_su(tu_ngay, den_ngay, loai: str | None, cach: str | None, nguoi_id: str | None, tim: str | None,
            gioi_han: int, bo_qua: int) -> dict:
    """Trả {items, tong, tong_tien}. Ngày lọc theo giờ Việt Nam của lúc chi xong; `nguoi_id = 'tu_dong'` = hoàn VNPay tự động."""
    dk, ts = [], []
    if tu_ngay:
        dk.append("(s.thoi_gian AT TIME ZONE 'Asia/Ho_Chi_Minh')::date >= %s"); ts.append(tu_ngay)
    if den_ngay:
        dk.append("(s.thoi_gian AT TIME ZONE 'Asia/Ho_Chi_Minh')::date <= %s"); ts.append(den_ngay)
    if loai:
        dk.append("s.loai = %s"); ts.append(loai)
    if cach:
        dk.append("s.cach = %s"); ts.append(cach)
    if nguoi_id == "tu_dong":
        dk.append("s.nguoi_xu_ly_id IS NULL")
    elif nguoi_id:
        dk.append("s.nguoi_xu_ly_id = %s"); ts.append(nguoi_id)
    if tim:
        dk.append("""(s.ma ILIKE %s OR s.ma_phu ILIKE %s OR s.ten_khach ILIKE %s OR s.sdt_khach ILIKE %s
                      OR s.so_tai_khoan ILIKE %s OR s.ma_giao_dich ILIKE %s)""")
        ts += [f"%{tim}%"] * 6
    where = ("WHERE " + " AND ".join(dk)) if dk else ""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT count(*), COALESCE(sum(s.so_tien), 0) FROM ({_SO_CHI}) s {where}", ts)
            tong, tong_tien = cur.fetchone()
            cur.execute(f"SELECT s.* FROM ({_SO_CHI}) s {where} ORDER BY s.thoi_gian DESC, s.id LIMIT %s OFFSET %s",
                        ts + [gioi_han, bo_qua])
            return {"items": _danh_sach(cur), "tong": int(tong), "tong_tien": int(tong_tien)}
    finally:
        release_connection(conn)


def nguoi_da_chi() -> list[dict]:
    """Kế toán từng xử lý ít nhất 1 khoản (bộ lọc "Người xử lý")."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""SELECT DISTINCT n.id::text AS id, n.ho_ten, n.ma FROM ({_SO_CHI}) s
                    JOIN nguoi_dung n ON n.id::text = s.nguoi_xu_ly_id ORDER BY n.ho_ten"""
            )
            return _danh_sach(cur)
    finally:
        release_connection(conn)


def chi_theo_ngay(tu_ngay, den_ngay) -> list[dict]:
    """Tổng tiền đã chi mỗi ngày (giờ VN) theo nhóm: hoàn qua VNPay / hoàn vé chuyển khoản / bồi thường khiếu nại."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""SELECT (s.thoi_gian AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS ngay,
                           CASE WHEN s.loai = 'khieu_nai' THEN 'khieu_nai' WHEN s.cach = 'vnpay' THEN 'vnpay' ELSE 'chuyen_khoan' END AS nhom,
                           count(*) AS so, sum(s.so_tien)::bigint AS tien
                    FROM ({_SO_CHI}) s
                    WHERE (s.thoi_gian AT TIME ZONE 'Asia/Ho_Chi_Minh')::date BETWEEN %s AND %s
                    GROUP BY 1, 2 ORDER BY 1""",
                (tu_ngay, den_ngay),
            )
            return _danh_sach(cur)
    finally:
        release_connection(conn)
