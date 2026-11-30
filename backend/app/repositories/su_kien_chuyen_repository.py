"""Raw SQL cho DIỄN BIẾN của chuyến (bảng su_kien_chuyen, migration 20261129_1000) và người liên hệ khi chuyến có sự cố:
điều độ viên phụ trách tuyến (để phụ xe gọi), tài khoản phụ xe của xe (để báo phụ xe khi điều độ viên quyết định).
Không chứa quy tắc nghiệp vụ.
"""

from app.db import get_connection, release_connection


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def ghi(chuyen_ids: list[str], loai: str, noi_dung: str, nguoi_id: str | None) -> None:
    """Ghi 1 diễn biến (cùng nội dung) cho từng chuyến — VD đổi xe cả chu trình thì ghi cho mỗi chuyến chưa xuất phát."""
    if not chuyen_ids:
        return
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO su_kien_chuyen (chuyen_id, loai, noi_dung, nguoi_id) VALUES (%s, %s, %s, %s)",
                [(str(cid), loai, noi_dung, nguoi_id) for cid in chuyen_ids],
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def theo_chuyen(chuyen_id: str) -> list[dict]:
    """Diễn biến của 1 chuyến, cũ trước mới sau, kèm họ tên + vai trò người làm (NULL = hệ thống)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.loai, s.noi_dung, s.thoi_gian, nd.ho_ten AS nguoi, nd.vai_tro
                FROM su_kien_chuyen s LEFT JOIN nguoi_dung nd ON nd.id = s.nguoi_id
                WHERE s.chuyen_id = %s
                ORDER BY s.thoi_gian, s.id
                """,
                (chuyen_id,),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def dieu_do_vien_lien_he(tuyen_id: str) -> list[dict]:
    """Điều độ viên đang hoạt động phụ trách tuyến: họ tên + số điện thoại — để phụ xe gọi khi xe hỏng / gặp sự cố / đang hoãn."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT nd.ho_ten, nd.so_dien_thoai FROM dieu_do_vien_tuyen d
                JOIN nguoi_dung nd ON nd.id = d.nguoi_dung_id
                WHERE d.tuyen_id = %s AND nd.vai_tro = 'dieu_do_vien' AND nd.dang_hoat_dong = true
                ORDER BY nd.ho_ten
                """,
                (tuyen_id,),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def id_tai_khoan_phu_xe_cua_xe(xe_id: str) -> list[str]:
    """Tài khoản phụ xe đang thuộc biên chế (đang hoạt động) của 1 xe — để báo họ khi điều độ viên quyết định về chuyến."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT n.nguoi_dung_id FROM xe_nhan_su xn JOIN nhan_su_van_hanh n ON n.id = xn.nhan_su_van_hanh_id
                WHERE xn.xe_id = %s AND xn.trang_thai = 'dang_hoat_dong' AND n.trang_thai = 'dang_lam'
                  AND n.chuc_danh = 'phu_xe' AND n.nguoi_dung_id IS NOT NULL
                """,
                (xe_id,),
            )
            return [str(r[0]) for r in cur.fetchall()]
    finally:
        release_connection(conn)
