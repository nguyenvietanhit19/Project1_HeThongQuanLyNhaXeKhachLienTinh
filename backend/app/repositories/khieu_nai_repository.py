"""Raw SQL Repository cho khieu_nai_don_hang + lich_su_khieu_nai_don — KHIEU_NAI_DON_HANG_GUI.md.

Không chứa logic nghiệp vụ (thuộc services/khieu_nai_service.py). Mọi bước đổi trạng thái đặt điều kiện trạng thái NGAY TRONG câu UPDATE
(2 người cùng bấm thì chỉ 1 người thành công, người còn lại nhận None) và ghi nhật ký trong CÙNG 1 transaction.
"""

from typing import Any

from psycopg2 import errors

from app.db import get_connection, release_connection


class DonDaCoBienBan(Exception):
    """Đơn đã có biên bản khiếu nại (chỉ mục duy nhất uq_khieu_nai_moi_don_mot_bien_ban)."""


def _thanh_dict(cur: Any, row: Any) -> dict | None:
    if row is None:
        return None
    return dict(zip([d[0] for d in cur.description], row))


def _thanh_danh_sach_dict(cur: Any, rows: list) -> list[dict]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]


SELECT_KHIEU_NAI = """
    SELECT
        k.*,
        d.ma_van_don,
        d.gia_cuoc AS cuoc_don,
        dn.ten AS ten_diem_nhan,
        nv.ho_ten AS ten_nhan_vien_lap,
        kt.ho_ten AS ten_ke_toan_chi,
        ck.ho_ten AS ten_nguoi_dang_chuyen
    FROM khieu_nai_don_hang k
    JOIN don_hang d ON d.id = k.don_hang_id
    LEFT JOIN diem_don_tra dn ON dn.id = d.diem_nhan_id
    LEFT JOIN nguoi_dung nv ON nv.id = k.nhan_vien_lap_id
    LEFT JOIN nguoi_dung kt ON kt.id = k.ke_toan_chi_id
    LEFT JOIN nguoi_dung ck ON ck.id = k.dang_chuyen_khoan_boi
"""


def _ghi_lich_su(cur: Any, don_hang_id: str, khieu_nai_id: str | None, hanh_dong: str, ghi_chu: str | None, nguoi_id: str) -> None:
    cur.execute(
        """INSERT INTO lich_su_khieu_nai_don (don_hang_id, khieu_nai_id, hanh_dong, ghi_chu, nguoi_thuc_hien_id)
           VALUES (%s, %s, %s, %s, %s)""",
        (don_hang_id, khieu_nai_id, hanh_dong, ghi_chu, nguoi_id),
    )


def tim_theo_id(khieu_nai_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"{SELECT_KHIEU_NAI} WHERE k.id = %s", (khieu_nai_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def tim_theo_don(don_hang_id: str) -> dict | None:
    """Biên bản của đơn (mỗi đơn tối đa 1)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"{SELECT_KHIEU_NAI} WHERE k.don_hang_id = %s", (don_hang_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def tao(du_lieu: dict) -> dict:
    """INSERT biên bản `cho_chi` (hoàn cước = cước của đơn lúc lập, đền bù thêm do nhân viên nhập) + dòng nhật ký 'lap'.
    Ném DonDaCoBienBan nếu đơn đã có biên bản."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO khieu_nai_don_hang (
                        don_hang_id, loai, mo_ta, da_xem_video_dong_hang, da_xem_video_mo_hang, ghi_chu_bang_chung,
                        ten_nguoi_khieu_nai, sdt_nguoi_khieu_nai, so_giay_to_nguoi_khieu_nai, ngan_hang, so_tai_khoan, ten_chu_tai_khoan,
                        nhan_vien_lap_id, tien_den_bu, tien_hoan_cuoc
                    ) VALUES (
                        %(don_hang_id)s, %(loai)s, %(mo_ta)s, %(da_xem_video_dong_hang)s, %(da_xem_video_mo_hang)s, %(ghi_chu_bang_chung)s,
                        %(ten_nguoi_khieu_nai)s, %(sdt_nguoi_khieu_nai)s, %(so_giay_to_nguoi_khieu_nai)s, %(ngan_hang)s, %(so_tai_khoan)s, %(ten_chu_tai_khoan)s, %(nhan_vien_lap_id)s,
                        %(tien_den_bu)s, (SELECT d.gia_cuoc FROM don_hang d WHERE d.id = %(don_hang_id)s)
                    ) RETURNING id
                    """,
                    du_lieu,
                )
            except errors.UniqueViolation as exc:
                conn.rollback()
                raise DonDaCoBienBan() from exc
            khieu_nai_id = str(cur.fetchone()[0])
            _ghi_lich_su(cur, du_lieu["don_hang_id"], khieu_nai_id, "lap", du_lieu.get("ghi_chu_lich_su") or du_lieu["mo_ta"], du_lieu["nhan_vien_lap_id"])
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
    return tim_theo_id(khieu_nai_id) or {}


def _doi_trang_thai(sql_update: str, tham_so: tuple, hanh_dong: str, ghi_chu: str | None, nguoi_id: str, khieu_nai_id: str) -> dict | None:
    """UPDATE có điều kiện trạng thái trong câu lệnh; khớp 1 dòng thì ghi nhật ký cùng transaction, không khớp thì trả None."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql_update, tham_so)
            row = cur.fetchone()
            if not row:
                conn.rollback()
                return None
            _ghi_lich_su(cur, str(row[0]), khieu_nai_id, hanh_dong, ghi_chu, nguoi_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
    return tim_theo_id(khieu_nai_id)


def da_chi(khieu_nai_id: str, ke_toan_id: str, ma_giao_dich: str) -> dict | None:
    """Chỉ người đang chuyển khoản (đã bấm "Bắt đầu chuyển khoản") mới xác nhận đã chi được."""
    return _doi_trang_thai(
        """
        UPDATE khieu_nai_don_hang
        SET trang_thai = 'hoan_tat', ke_toan_chi_id = %s, thoi_gian_chi = now(), ma_giao_dich_chi = %s,
            dang_chuyen_khoan_boi = NULL, dang_chuyen_khoan_luc = NULL
        WHERE id = %s AND trang_thai = 'cho_chi' AND dang_chuyen_khoan_boi = %s
        RETURNING don_hang_id
        """,
        (ke_toan_id, ma_giao_dich, khieu_nai_id, ke_toan_id), "da_chi", f"Mã giao dịch: {ma_giao_dich}", ke_toan_id, khieu_nai_id,
    )


def _cap_nhat_1_dong(sql: str, tham_so: tuple) -> bool:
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


def bat_dau_chuyen_khoan(khieu_nai_id: str, ke_toan_id: str, nhan_thay: bool) -> bool:
    """Đánh dấu kế toán đang chuyển khoản; người khác đang chuyển thì chỉ được khi `nhan_thay`. Bấm lại: giữ giờ bắt đầu."""
    return _cap_nhat_1_dong(
        """UPDATE khieu_nai_don_hang
           SET dang_chuyen_khoan_luc = CASE WHEN dang_chuyen_khoan_boi = %s THEN dang_chuyen_khoan_luc ELSE now() END,
               dang_chuyen_khoan_boi = %s
           WHERE id = %s AND trang_thai = 'cho_chi'
             AND (dang_chuyen_khoan_boi IS NULL OR dang_chuyen_khoan_boi = %s OR %s)""",
        (ke_toan_id, ke_toan_id, khieu_nai_id, ke_toan_id, nhan_thay),
    )


def thoi_chuyen_khoan(khieu_nai_id: str, ke_toan_id: str) -> bool:
    return _cap_nhat_1_dong(
        """UPDATE khieu_nai_don_hang SET dang_chuyen_khoan_boi = NULL, dang_chuyen_khoan_luc = NULL
           WHERE id = %s AND trang_thai = 'cho_chi' AND dang_chuyen_khoan_boi = %s""",
        (khieu_nai_id, ke_toan_id),
    )


def ghi_khong_du_dieu_kien(don_hang_id: str, nguoi_id: str, ghi_chu: str | None) -> None:
    """Dòng lịch sử cho trường hợp khách phản ánh nhưng thiếu video: không có biên bản nên khieu_nai_id để trống."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            _ghi_lich_su(cur, don_hang_id, None, "khong_du_dieu_kien", ghi_chu, nguoi_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def lich_su_theo_don(don_hang_id: str) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT l.id, l.hanh_dong, l.ghi_chu, l.thoi_gian, nd.ho_ten AS ten_nguoi_thuc_hien
                FROM lich_su_khieu_nai_don l
                LEFT JOIN nguoi_dung nd ON nd.id = l.nguoi_thuc_hien_id
                WHERE l.don_hang_id = %s
                ORDER BY l.thoi_gian, l.id
                """,
                (don_hang_id,),
            )
            return _thanh_danh_sach_dict(cur, cur.fetchall())
    finally:
        release_connection(conn)


def danh_sach(trang_thai: str | None, gioi_han: int = 200) -> list[dict]:
    """Danh sách biên bản (quản lý / kế toán): lọc theo trạng thái; lập sớm nhất lên trước (khoản chờ chi lâu nhất),
    riêng biên bản đã chi (`hoan_tat`) thì vừa chi lên trước."""
    dieu_kien = "WHERE k.trang_thai = %s" if trang_thai else ""
    tham_so: tuple = (trang_thai, gioi_han) if trang_thai else (gioi_han,)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            thu_tu = "k.thoi_gian_chi DESC NULLS LAST" if trang_thai == "hoan_tat" else "k.thoi_gian_lap ASC"
            cur.execute(f"{SELECT_KHIEU_NAI} {dieu_kien} ORDER BY {thu_tu} LIMIT %s", tham_so)
            return _thanh_danh_sach_dict(cur, cur.fetchall())
    finally:
        release_connection(conn)
