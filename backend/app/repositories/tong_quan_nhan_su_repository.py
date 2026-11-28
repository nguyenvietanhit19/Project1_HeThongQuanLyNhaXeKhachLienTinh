"""Raw SQL chỉ-đọc cho trang Tổng quan của quản lý nhân sự (NGHIEP_VU.md mục 8.9).

Lấy dữ liệu thô (từng hồ sơ, từng giấy tờ, số tài khoản theo vai trò) — mọi phép đếm, chia nhóm, xét hạn nằm ở
services/tong_quan_nhan_su_service.py để dễ kiểm thử. Quy mô nhà xe (vài trăm hồ sơ) nên lấy hết 1 lần là đủ nhẹ.
"""

from app.db import get_connection, release_connection

# Tài khoản vận hành do quản lý nhân sự cấp và khóa/mở (mục 8.9 điểm 1, 2)
VAI_TRO_VAN_HANH = ("phu_xe", "nhan_vien_quay_ve", "nhan_vien_gui_hang", "dieu_do_vien")


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]


def ho_so_tom_tat() -> list[dict]:
    """Mọi hồ sơ tài xế / phụ xe (kể cả đã nghỉ việc), kèm tình trạng tài khoản và có đang thuộc xe nào không."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT n.id, COALESCE(n.ma, nd.ma) AS ma, n.ho_ten, n.chuc_danh, n.trang_thai,
                       n.ngay_sinh, n.ngay_vao_lam, n.ngay_nghi_viec,
                       (n.nguoi_dung_id IS NOT NULL) AS co_tai_khoan,
                       EXISTS (SELECT 1 FROM xe_nhan_su xn
                               WHERE xn.nhan_su_van_hanh_id = n.id AND xn.trang_thai = 'dang_hoat_dong') AS co_xe
                FROM nhan_su_van_hanh n
                LEFT JOIN nguoi_dung nd ON nd.id = n.nguoi_dung_id
                """
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def giay_to_tat_ca() -> list[dict]:
    """Mọi giấy tờ (bằng lái, giấy khám sức khỏe) — service tự lọc theo hồ sơ đang làm."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT nhan_su_van_hanh_id, loai, hang, ngay_het_han FROM giay_to_nhan_su")
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def dem_tai_khoan_theo_vai_tro() -> list[dict]:
    """Số tài khoản vận hành đang hoạt động / bị khóa theo từng vai trò."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT vai_tro,
                       count(*) FILTER (WHERE dang_hoat_dong) AS hoat_dong,
                       count(*) FILTER (WHERE NOT dang_hoat_dong) AS bi_khoa
                FROM nguoi_dung
                WHERE vai_tro = ANY(%s)
                GROUP BY vai_tro
                """,
                (list(VAI_TRO_VAN_HANH),),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)
