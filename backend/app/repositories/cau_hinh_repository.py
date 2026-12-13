"""Raw SQL cho bảng cau_hinh_he_thong (khóa → giá trị, migration 20261215_1100). Khóa hợp lệ do service quy định."""

from app.db import get_connection, release_connection


def doc_tat_ca() -> list[dict]:
    """Mọi khóa kèm người sửa lần cuối."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.khoa, c.gia_tri, c.thoi_gian_sua, n.ho_ten AS ten_nguoi_sua
                FROM cau_hinh_he_thong c LEFT JOIN nguoi_dung n ON n.id = c.nguoi_sua_id
                """
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        release_connection(conn)


def ghi(khoa: str, gia_tri: str, nguoi_id: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO cau_hinh_he_thong (khoa, gia_tri, nguoi_sua_id, thoi_gian_sua) VALUES (%s, %s, %s, now())
                ON CONFLICT (khoa) DO UPDATE SET gia_tri = EXCLUDED.gia_tri, nguoi_sua_id = EXCLUDED.nguoi_sua_id,
                                                 thoi_gian_sua = EXCLUDED.thoi_gian_sua
                """,
                (khoa, gia_tri, nguoi_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
