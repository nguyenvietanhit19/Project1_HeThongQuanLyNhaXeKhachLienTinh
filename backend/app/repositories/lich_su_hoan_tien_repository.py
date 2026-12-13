"""Raw SQL Repository cho bảng lich_su_hoan_tien — DATABASE.md mục 4.1.

Thao tác trực tiếp với CSDL qua psycopg2, phục vụ quy trình hoàn tiền
tự động (UC-21, UC-43) và xử lý thủ công của Kế toán (UC-22).
"""

from typing import Any
from app.db import get_connection, release_connection
from app.utils.loi import GiaTriLoi


def _thanh_dict(cur: Any, row: Any) -> dict | None:
    if row is None:
        return None
    cols = [d[0] for d in cur.description]
    return dict(zip(cols, row))


def _thanh_danh_sach_dict(cur: Any, rows: list) -> list[dict]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]


# ====================================================================
# 1. Tạo và Tra cứu Bản ghi Hoàn tiền
# ====================================================================

def tao_hoan_tien(
    ve_id: str,
    ly_do: str,
    so_tien: int,
    trang_thai: str = "cho_xu_ly",
    ma_giao_dich_hoan_tien: str | None = None,
) -> dict:
    """Tạo bản ghi hoàn tiền mới. Unique constraint trên ve_id ngăn chặn hoàn trùng lặp."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO lich_su_hoan_tien (
                    ve_id, ly_do, so_tien, trang_thai, ma_giao_dich_hoan_tien, thoi_gian_hoan_xong
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    CASE WHEN %s = 'da_hoan_tu_dong' THEN now() ELSE NULL END
                )
                ON CONFLICT (ve_id) DO NOTHING
                RETURNING *
                """,
                (ve_id, ly_do, so_tien, trang_thai, ma_giao_dich_hoan_tien, trang_thai),
            )
            row = cur.fetchone()
            bghi = _thanh_dict(cur, row) if row else None
        conn.commit()

        # Nếu đã tồn tại dòng hoàn tiền trước đó, trả về dòng hiện có
        if not bghi:
            return tim_theo_ve_id(ve_id)
        return bghi
    finally:
        release_connection(conn)


def tao_hoan_thanh_toan_khong_ghi_nhan(ve_ids: list[str], ma_tham_chieu_vnpay: str, ma_giao_dich_cong: str) -> list[dict]:
    """Lưới an toàn của IPN: VNPay đã trừ tiền nhưng vé không ghi nhận được (hết hạn giữ chỗ / đã bị hủy) → mỗi vé 1 khoản hoàn
    `cho_xu_ly` cho kế toán, số tiền = giá vé, lưu giao dịch VNPay đã trừ. Chỉ nhận vé chưa từng được ghi nhận thanh toán (bỏ vé IPN khác vừa ghi nhận)
    và vé đã có khoản hoàn (cổng gọi lại nhiều lần). Trả các khoản vừa tạo (rỗng = không có gì mới)."""
    if not ve_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO lich_su_hoan_tien (ve_id, ly_do, so_tien, trang_thai, ma_tham_chieu_vnpay_da_tru, ma_giao_dich_cong_da_tru)
                SELECT v.id, 'thanh_toan_khong_ghi_nhan', v.gia, 'cho_xu_ly', %s, %s
                FROM ve v
                WHERE v.id = ANY(%s::uuid[]) AND v.trang_thai IN ('giu_cho', 'het_han', 'da_huy')  -- chưa từng được ghi nhận thanh toán
                ON CONFLICT (ve_id) DO NOTHING
                RETURNING *
                """,
                (ma_tham_chieu_vnpay, ma_giao_dich_cong, [str(i) for i in ve_ids]),
            )
            ds = _thanh_danh_sach_dict(cur, cur.fetchall())
        conn.commit()
        return ds
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tim_theo_ve_id(ve_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM lich_su_hoan_tien WHERE ve_id = %s", (ve_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def tim_theo_id(hoan_tien_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM lich_su_hoan_tien WHERE id = %s", (hoan_tien_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def huy_ve_quay_va_tao_hoan_tien(ve_id: str, ly_do: str) -> dict:
    """UC-41: đổi trạng thái vé và tạo yêu cầu hoàn tiền trong cùng transaction."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT v.id, v.gia, v.trang_thai, c.dang_hoan, c.trang_thai, c.loai_su_co,
                          c.gio_bat_dau_su_co <= now() - interval '2 hours'
                   FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id
                   WHERE v.id = %s FOR UPDATE OF v""",
                (ve_id,),
            )
            row = cur.fetchone()
            if not row:
                raise GiaTriLoi("Không tìm thấy vé")
            _, gia, trang_thai_ve, dang_hoan, trang_thai_chuyen, loai_su_co, du_2_tieng = row
            # Chốt 07/12/2026: sự cố lỗi nhà xe phải đủ 2 tiếng kể từ lúc xe dừng; khách đang trên xe cũng được hủy
            if trang_thai_chuyen == "gap_su_co":
                du_dieu_kien = loai_su_co == "loi_nha_xe" and bool(du_2_tieng) and trang_thai_ve in ("da_thanh_toan", "da_len_xe")
            else:
                du_dieu_kien = bool(dang_hoan) and trang_thai_ve == "da_thanh_toan"
            if not du_dieu_kien:
                raise GiaTriLoi("Vé không còn đủ điều kiện hủy nhận hoàn tiền")
            cur.execute(
                """INSERT INTO lich_su_hoan_tien (ve_id, ly_do, so_tien, trang_thai)
                   VALUES (%s, %s, %s, 'cho_xu_ly')
                   ON CONFLICT (ve_id) DO NOTHING""",
                (ve_id, ly_do, int(gia)),
            )
            cur.execute(
                "UPDATE ve SET trang_thai = 'da_huy', gio_huy = now() WHERE id = %s AND trang_thai IN ('da_thanh_toan', 'da_len_xe')",
                (ve_id,),
            )
            if cur.rowcount != 1:
                raise GiaTriLoi("Vé vừa được xử lý; vui lòng tải lại")
            cur.execute("SELECT id, ve_id, ly_do, so_tien, trang_thai FROM lich_su_hoan_tien WHERE ve_id = %s", (ve_id,))
            result = _thanh_dict(cur, cur.fetchone())
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# ====================================================================
# 2. Xử lý Chuyển khoản Thủ công & Cập nhật Trạng thái (UC-22)
# ====================================================================

def lay_danh_sach_cho_xu_ly() -> list[dict]:
    """UC-22: Kế toán xem toàn bộ các khoản đang chờ chuyển khoản thủ công trên toàn hệ thống."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ht.*,
                       v.so_ghe, v.ma_dat_cho, v.gia AS gia_ve,
                       COALESCE(nd.ho_ten, v.ten_khach_vang_lai) AS ten_khach_hang,
                       COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai) AS sdt_khach_hang
                FROM lich_su_hoan_tien ht
                JOIN ve v ON ht.ve_id = v.id
                LEFT JOIN nguoi_dung nd ON v.khach_hang_id = nd.id
                WHERE ht.trang_thai = 'cho_xu_ly'
                ORDER BY ht.thoi_gian_xac_dinh ASC
                """
            )
            return _thanh_danh_sach_dict(cur, cur.fetchall())
    finally:
        release_connection(conn)


def cap_nhat_chuyen_khoan_thu_cong(
    hoan_tien_id: str,
    nhan_vien_xu_ly_id: str,
    so_tai_khoan_nhan: str,
    ten_ngan_hang_nhan: str,
    ten_chu_tai_khoan_nhan: str,
) -> dict | None:
    """UC-22: Kế toán lưu thông tin tài khoản ngân hàng đã chuyển và cập nhật hoàn tất."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE lich_su_hoan_tien
                SET trang_thai = 'da_hoan_chuyen_khoan_thu_cong',
                    nhan_vien_xu_ly_id = %s,
                    so_tai_khoan_nhan = %s,
                    ten_ngan_hang_nhan = %s,
                    ten_chu_tai_khoan_nhan = %s,
                    thoi_gian_hoan_xong = now()
                WHERE id = %s AND trang_thai = 'cho_xu_ly'
                RETURNING *
                """,
                (nhan_vien_xu_ly_id, so_tai_khoan_nhan, ten_ngan_hang_nhan, ten_chu_tai_khoan_nhan, hoan_tien_id),
            )
            bghi = _thanh_dict(cur, cur.fetchone())
        conn.commit()
        return bghi
    finally:
        release_connection(conn)


def cap_nhat_da_hoan_tu_dong(hoan_tien_id: str, ma_giao_dich_hoan_tien: str) -> dict | None:
    """Cập nhật khi hoàn qua cổng VNPay thành công."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE lich_su_hoan_tien
                SET trang_thai = 'da_hoan_tu_dong',
                    ma_giao_dich_hoan_tien = %s,
                    thoi_gian_hoan_xong = now()
                WHERE id = %s AND trang_thai = 'cho_xu_ly'
                RETURNING *
                """,
                (ma_giao_dich_hoan_tien, hoan_tien_id),
            )
            bghi = _thanh_dict(cur, cur.fetchone())
        conn.commit()
        return bghi
    finally:
        release_connection(conn)


# ====================================================================
# 3. Thống kê Hoàn tiền (UC-39 cho Kế toán & Quản lý)
# ====================================================================

def thong_ke_hoan_tien() -> dict:
    """Thống kê tổng số tiền và số lượt hoàn theo từng lý do."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 
                    COUNT(*) AS tong_so_luot,
                    COALESCE(SUM(so_tien), 0) AS tong_so_tien,
                    COUNT(*) FILTER (WHERE trang_thai = 'cho_xu_ly') AS so_luot_cho_xu_ly,
                    COUNT(*) FILTER (WHERE trang_thai = 'da_hoan_tu_dong') AS so_luot_tu_dong,
                    COUNT(*) FILTER (WHERE trang_thai = 'da_hoan_chuyen_khoan_thu_cong') AS so_luot_thu_cong
                FROM lich_su_hoan_tien
                """
            )
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)

