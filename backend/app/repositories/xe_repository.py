"""Raw SQL cho loai_xe (UC-32, DATABASE.md mục 3.1) và xe (UC-34, mục 3.2).
Không chứa quy tắc nghiệp vụ — việc đó thuộc services/xe_service.py
(ARCHITECTURE.md mục 2).
"""

import json

from app.db import get_connection, release_connection
from app.repositories import bien_che_sql
from app.utils import bien_che
from app.repositories import ma_repository
from app.utils import ma_tu_sinh


def _thanh_dict(cur, row):
    if row is None:
        return None
    cols = [d[0] for d in cur.description]
    return dict(zip(cols, row))


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


# ---------------------------------------------------------
# Loại xe (UC-32)
# ---------------------------------------------------------
def tao_loai_xe(ten: str, so_do_ghe: list[dict], he_so_ghe: dict) -> dict:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            ma = ma_tu_sinh.ma_loai_xe(ma_repository.so_tiep_theo(cur, "loai_xe"))
            cur.execute(
                """
                INSERT INTO loai_xe (ma, ten, so_do_ghe, he_so_ghe)
                VALUES (%s, %s, %s, %s)
                RETURNING id, ma, ten, so_do_ghe, he_so_ghe, phien_ban
                """,
                (ma, ten, json.dumps(so_do_ghe), json.dumps(he_so_ghe)),
            )
            ket_qua = _thanh_dict(cur, cur.fetchone())
        conn.commit()
        return ket_qua
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def sua_loai_xe(loai_xe_id: str, ten: str, so_do_ghe: list[dict], he_so_ghe: dict, kiem_tra) -> bool:
    """Khóa dòng loại xe (FOR UPDATE) rồi gọi `kiem_tra(hien_tai)` (service quyết định có được sửa không — ném GiaTriLoi/XungDot
    nếu không) và ghi, tất cả trong 1 giao dịch. Nhờ khóa dòng, việc "kiểm tra rồi mới ghi" không bị người khác chen vào giữa
    (VD tạo xe thuộc loại này ngay sau lúc kiểm tra "chưa có xe"): tao_xe/sua_xe/sinh chuyến lấy FOR SHARE trên cùng dòng này.
    Trả về False nếu không có loại xe này."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, ma, ten, so_do_ghe, he_so_ghe, phien_ban,
                       (EXISTS (SELECT 1 FROM xe WHERE xe.loai_xe_id = loai_xe.id)
                        OR EXISTS (SELECT 1 FROM chuyen_xe WHERE chuyen_xe.loai_xe_id = loai_xe.id)) AS khoa_so_do_ghe
                FROM loai_xe WHERE id = %s FOR UPDATE
                """,
                (loai_xe_id,),
            )
            hien_tai = _thanh_dict(cur, cur.fetchone())
            if hien_tai is None:
                conn.rollback()
                return False
            kiem_tra(hien_tai)
            cur.execute(
                "UPDATE loai_xe SET ten = %s, so_do_ghe = %s, he_so_ghe = %s, phien_ban = phien_ban + 1 WHERE id = %s",
                (ten, json.dumps(so_do_ghe), json.dumps(he_so_ghe), loai_xe_id),
            )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tim_loai_xe_theo_id(loai_xe_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT id, ma, ten, so_do_ghe, he_so_ghe, phien_ban,
                       (EXISTS (SELECT 1 FROM xe WHERE xe.loai_xe_id = loai_xe.id)
                        OR EXISTS (SELECT 1 FROM chuyen_xe WHERE chuyen_xe.loai_xe_id = loai_xe.id)) AS khoa_so_do_ghe
                FROM loai_xe WHERE id = %s""", (loai_xe_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def danh_sach_loai_xe() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT id, ma, ten, so_do_ghe, he_so_ghe, phien_ban,
                       (EXISTS (SELECT 1 FROM xe WHERE xe.loai_xe_id = loai_xe.id)
                        OR EXISTS (SELECT 1 FROM chuyen_xe WHERE chuyen_xe.loai_xe_id = loai_xe.id)) AS khoa_so_do_ghe
                FROM loai_xe ORDER BY ten""")
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def xoa_loai_xe(loai_xe_id: str) -> None:
    """Có thể ném psycopg2.errors.ForeignKeyViolation nếu còn xe đang dùng
    loại này — service.py bắt lỗi này để báo thông báo thân thiện."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM loai_xe WHERE id = %s", (loai_xe_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Xe (UC-34)
# ---------------------------------------------------------
_SELECT_XE = """
    SELECT x.id, x.bien_so, x.loai_xe_id, lx.ma AS ma_loai_xe, lx.ten AS ten_loai_xe, x.trang_thai,
           x.diem_goc_id, d.ma AS ma_diem_goc, d.ten AS ten_diem_goc, x.tuyen_id, t.ma AS ma_tuyen, t.ten AS ten_tuyen,
           (SELECT count(*) FROM xe_nhan_su xn JOIN nhan_su_van_hanh n ON n.id = xn.nhan_su_van_hanh_id
             WHERE xn.xe_id = x.id AND xn.loai = 'co_dinh' AND n.chuc_danh = 'tai_xe') AS so_tai_xe_co_dinh,
           (SELECT count(*) FROM xe_nhan_su xn JOIN nhan_su_van_hanh n ON n.id = xn.nhan_su_van_hanh_id
             WHERE xn.xe_id = x.id AND xn.loai = 'co_dinh' AND n.chuc_danh = 'phu_xe') AS so_phu_xe_co_dinh,
           """ + bien_che_sql.cot_hieu_luc("x") + """
    FROM xe x
    JOIN loai_xe lx ON lx.id = x.loai_xe_id
    JOIN diem_don_tra d ON d.id = x.diem_goc_id
    LEFT JOIN tuyen t ON t.id = x.tuyen_id
"""


def tao_xe(bien_so: str, loai_xe_id: str, diem_goc_id: str, tuyen_id: str | None, trang_thai: str) -> str:
    """Có thể ném UniqueViolation nếu trùng biển số — service.py bắt lỗi này."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM loai_xe WHERE id = %s FOR SHARE", (loai_xe_id,))  # chờ nếu đang có người sửa sơ đồ loại xe
            cur.execute(
                """
                INSERT INTO xe (bien_so, loai_xe_id, diem_goc_id, tuyen_id, trang_thai)
                VALUES (%s, %s, %s, %s, %s) RETURNING id
                """,
                (bien_so, loai_xe_id, diem_goc_id, tuyen_id, trang_thai),
            )
            xe_id = cur.fetchone()[0]
        conn.commit()
        return xe_id
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def sua_xe(xe_id: str, bien_so: str, loai_xe_id: str, diem_goc_id: str, tuyen_id: str | None, trang_thai: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM loai_xe WHERE id = %s FOR SHARE", (loai_xe_id,))  # xem tao_xe
            cur.execute(
                """
                UPDATE xe SET bien_so = %s, loai_xe_id = %s, diem_goc_id = %s, tuyen_id = %s, trang_thai = %s
                WHERE id = %s
                """,
                (bien_so, loai_xe_id, diem_goc_id, tuyen_id, trang_thai, xe_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tim_xe_theo_id(xe_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE + " WHERE x.id = %s", (xe_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def danh_sach_xe() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_XE + " ORDER BY x.bien_so")
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def xoa_xe(xe_id: str) -> None:
    """Có thể ném ForeignKeyViolation nếu xe đã có chuyến/biên chế — service.py bắt lỗi này."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM xe WHERE id = %s", (xe_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def dem_chuyen_chua_xong_cua_xe(xe_id: str) -> int:
    """Số chuyến chưa kết thúc mà xe này đang là xe gốc hoặc xe chạy thực tế."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*) FROM chuyen_xe
                WHERE (xe_id = %s OR xe_thuc_te_id = %s)
                  AND trang_thai IN ('chua_khoi_hanh', 'dang_chay', 'gap_su_co')
                """,
                (xe_id, xe_id),
            )
            return cur.fetchone()[0]
    finally:
        release_connection(conn)


def danh_dau_co_mat_o_goc(xe_id: str) -> None:
    """Xe vừa hoạt động lại (sửa xong): coi như có mặt ở văn phòng gốc từ bây giờ (chốt 13/12/2026)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE xe SET co_mat_o_goc_tu = now() WHERE id = %s", (xe_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def dieu_do_vien_cua_chuyen_chay_thay(xe_id: str) -> list[str]:
    """Điều độ viên (đang hoạt động) phụ trách tuyến của các chuyến chưa xong mà xe gốc này đang được xe khác chạy thay."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT d.nguoi_dung_id FROM chuyen_xe c
                JOIN dieu_do_vien_tuyen d ON d.tuyen_id = c.tuyen_id
                JOIN nguoi_dung nd ON nd.id = d.nguoi_dung_id AND nd.vai_tro = 'dieu_do_vien' AND nd.dang_hoat_dong
                WHERE c.xe_id = %s AND c.xe_thuc_te_id IS NOT NULL AND c.trang_thai = 'chua_khoi_hanh'
                """,
                (xe_id,),
            )
            return [str(r[0]) for r in cur.fetchall()]
    finally:
        release_connection(conn)


def dem_chuyen_dang_chay_thay(xe_id: str) -> int:
    """Số chuyến chưa xong của xe gốc này đang được xe khác chạy thay (xe_thuc_te_id) — UC-34/UC-40."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*) FROM chuyen_xe
                WHERE xe_id = %s AND xe_thuc_te_id IS NOT NULL
                  AND trang_thai IN ('chua_khoi_hanh', 'dang_chay')
                """,
                (xe_id,),
            )
            return cur.fetchone()[0]
    finally:
        release_connection(conn)


def danh_sach_xe_thieu_nhan_su() -> list[dict]:
    """Xe đang hoạt động, CỐ ĐỊNH tuyến (xe dự phòng không tính) mà chưa đủ nhân sự hiệu lực — để nhắc quản lý (jobs/nhac_quan_ly)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT q.id, q.bien_so, q.so_tai_xe_hieu_luc, q.so_phu_xe_hieu_luc FROM (" + _SELECT_XE + """) q
                WHERE q.trang_thai = 'hoat_dong' AND q.tuyen_id IS NOT NULL
                  AND (q.so_tai_xe_hieu_luc < %s OR q.so_phu_xe_hieu_luc < %s)
                ORDER BY q.bien_so""",
                (bien_che.SO_TAI_XE_YEU_CAU, bien_che.SO_PHU_XE_TOI_THIEU),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)
