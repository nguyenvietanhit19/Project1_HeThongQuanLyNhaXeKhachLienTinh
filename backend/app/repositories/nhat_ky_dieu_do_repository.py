"""Raw SQL cho nhật ký thao tác của điều độ viên (bảng nhat_ky_dieu_do — chỉ THÊM, trigger chặn sửa/xóa).
Không chứa quy tắc nghiệp vụ — việc đó thuộc services/nhat_ky_dieu_do_service.py.
"""

from psycopg2.extras import Json

from app.db import get_connection, release_connection


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def ghi(nguoi_id: str, hanh_dong: str, chuyen_ids: list[str], noi_dung: str, chi_tiet: dict | None = None) -> int:
    """Ghi 1 dòng cho mỗi chuyến, chụp lại mã chuyến / tuyến / giờ chạy / biển số lúc ghi. CHỈ ghi khi người làm là điều độ viên
    (cùng hàm diễn biến được phụ xe gọi — phụ xe không vào nhật ký này). Trả số dòng đã ghi."""
    if not chuyen_ids or not nguoi_id:
        return 0
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO nhat_ky_dieu_do (nguoi_id, hanh_dong, chuyen_id, ma_chuyen, ma_tuyen, ten_tuyen, gio_khoi_hanh, bien_so_xe,
                                             noi_dung, chi_tiet)
                SELECT nd.id, %s, c.id, c.ma, t.ma, t.ten, c.gio_khoi_hanh, x.bien_so, %s, %s
                FROM chuyen_xe c
                JOIN tuyen t ON t.id = c.tuyen_id
                LEFT JOIN xe x ON x.id = COALESCE(c.xe_thuc_te_id, c.xe_id)
                JOIN nguoi_dung nd ON nd.id = %s AND nd.vai_tro = 'dieu_do_vien'
                WHERE c.id = ANY(%s::uuid[])
                """,
                (hanh_dong, noi_dung, Json(chi_tiet) if chi_tiet is not None else None, str(nguoi_id), [str(i) for i in chuyen_ids]),
            )
            so = cur.rowcount
        conn.commit()
        return so
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def _dieu_kien(nguoi_id, tu, den, hanh_dong, tim) -> tuple[str, list]:
    dk, ts = [], []
    if nguoi_id:
        dk.append("n.nguoi_id = %s")
        ts.append(str(nguoi_id))
    if tu is not None:
        dk.append("n.thoi_gian >= %s")
        ts.append(tu)
    if den is not None:
        dk.append("n.thoi_gian < %s")
        ts.append(den)
    if hanh_dong:
        dk.append("n.hanh_dong = %s")
        ts.append(hanh_dong)
    if tim:
        dk.append("(n.ma_chuyen ILIKE %s OR n.ma_tuyen ILIKE %s OR n.ten_tuyen ILIKE %s OR n.bien_so_xe ILIKE %s OR n.noi_dung ILIKE %s)")
        ts.extend([f"%{tim}%"] * 5)
    return (" WHERE " + " AND ".join(dk)) if dk else "", ts


def tim(nguoi_id=None, tu=None, den=None, hanh_dong=None, tim=None, trang: int = 1, so_dong: int = 50) -> tuple[list[dict], int]:
    """Một trang nhật ký (mới nhất trước) + tổng số dòng khớp."""
    where, ts = _dieu_kien(nguoi_id, tu, den, hanh_dong, tim)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM nhat_ky_dieu_do n{where}", ts)
            tong = cur.fetchone()[0]
            cur.execute(
                f"""
                SELECT n.id, n.nguoi_id, u.ho_ten AS ten_nguoi, u.ma AS ma_nguoi, n.hanh_dong, n.chuyen_id, n.ma_chuyen, n.ma_tuyen,
                       n.ten_tuyen, n.gio_khoi_hanh, n.bien_so_xe, n.noi_dung, n.chi_tiet, n.thoi_gian
                FROM nhat_ky_dieu_do n JOIN nguoi_dung u ON u.id = n.nguoi_id
                {where}
                ORDER BY n.thoi_gian DESC, n.id
                LIMIT %s OFFSET %s
                """,
                ts + [so_dong, (trang - 1) * so_dong],
            )
            return _thanh_list(cur, cur.fetchall()), tong
    finally:
        release_connection(conn)


def danh_sach_nguoi() -> list[dict]:
    """Điều độ viên đã từng có dòng nhật ký — đổ ô lọc "người thực hiện" cho quản lý."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DISTINCT u.id, u.ho_ten, u.ma FROM nhat_ky_dieu_do n JOIN nguoi_dung u ON u.id = n.nguoi_id ORDER BY u.ho_ten"""
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)
