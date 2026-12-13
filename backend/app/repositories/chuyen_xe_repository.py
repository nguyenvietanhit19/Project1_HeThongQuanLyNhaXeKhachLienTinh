"""Raw SQL cho bảng chuyen_xe/lich_su_diem_dung_chuyen — DATABASE.md mục 3.3, 3.4.

Chứa các hàm cho phần phụ xe (xem chuyến của mình, xác nhận xuất phát/tới
điểm/sự cố — UC-15,16,17), sinh chuyến theo khoảng ngày, và xem/sửa/xóa chuyến
từ góc nhìn quản lý (UC-18, cuối file — gọi từ lich_chay_service.py). Gán xe
(UC-44), đổi xe khi hỏng (UC-19/20/40) thuộc điều độ viên, chưa cài đặt ở đây.
"""

import json
import uuid

from app.db import get_connection, release_connection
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


def tim_theo_id(chuyen_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, ma, tuyen_id, chieu, xe_id, loai_xe_id, xe_thuc_te_id, gio_khoi_hanh,
                       trang_thai, dang_hoan, gio_xac_nhan_xuat_phat, gio_hoan_thanh,
                       loai_su_co, ly_do_su_co, co_canh_bao_xung_dot_vi_tri, dang_di_chuyen, gio_roi_diem,
                       ly_do_hoan, bao_xe_hong_luc, bao_xe_hong_mo_ta, gio_bat_dau_su_co, gio_dieu_xe_thay,
                       quay_ve_tu_luc, quay_ve_xong_luc
                FROM chuyen_xe WHERE id = %s
                """,
                (chuyen_id,),
            )
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def tim_chuyen_cua_xe(xe_id: str) -> list[dict]:
    """Chuyến đang/sắp chạy của 1 xe — dùng để suy ra 'chuyến của tôi' của
    phụ xe (NGHIEP_VU.md mục 3.2/8.2 điểm 1). Bỏ qua chuyến đã hoan_thanh/da_huy — trừ chuyến đã hủy mà xe ĐANG QUAY VỀ trả khách/hàng."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT cx.id, cx.ma, cx.chu_trinh_id, cx.chieu, cx.tuyen_id, t.ma AS ma_tuyen, t.ten AS tuyen_ten, x.bien_so,
                       COALESCE(cx.xe_thuc_te_id, cx.xe_id) AS xe_chay_id, (cx.xe_thuc_te_id IS NOT NULL) AS xe_chay_thay,
                       cx.gio_khoi_hanh, cx.trang_thai, cx.dang_hoan, cx.dang_di_chuyen, cx.bao_xe_hong_luc, cx.quay_ve_tu_luc,
                       CASE WHEN cx.chieu = 'xuoi' THEN dau.ten ELSE cuoi.ten END AS ten_diem_di,
                       CASE WHEN cx.chieu = 'xuoi' THEN cuoi.ten ELSE dau.ten END AS ten_diem_den
                FROM chuyen_xe cx
                JOIN tuyen t ON t.id = cx.tuyen_id
                JOIN xe x ON x.id = COALESCE(cx.xe_thuc_te_id, cx.xe_id)
                JOIN LATERAL (SELECT dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id
                              WHERE d.tuyen_id = cx.tuyen_id ORDER BY d.thu_tu ASC LIMIT 1) dau ON true
                JOIN LATERAL (SELECT dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id
                              WHERE d.tuyen_id = cx.tuyen_id ORDER BY d.thu_tu DESC LIMIT 1) cuoi ON true
                WHERE cx.xe_id = %s AND (cx.trang_thai IN ('chua_khoi_hanh', 'dang_chay', 'gap_su_co')
                                         OR (cx.trang_thai = 'da_huy' AND cx.quay_ve_tu_luc IS NOT NULL AND cx.quay_ve_xong_luc IS NULL))
                ORDER BY cx.gio_khoi_hanh ASC
                """,
                (xe_id,),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def lay_ten_tuyen_va_bien_so(tuyen_id: str, xe_id: str) -> dict:
    """Dùng cho chi_tiet_cho_phu_xe() — chỉ cần tên hiển thị, không phụ
    thuộc trạng thái chuyến (khác tim_chuyen_cua_xe, vốn lọc chỉ chuyến
    còn hoạt động)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT t.ten AS tuyen_ten, x.bien_so FROM tuyen t, xe x WHERE t.id = %s AND x.id = %s",
                (tuyen_id, xe_id),
            )
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def lay_diem_da_xac_nhan(chuyen_id: str) -> list[dict]:
    """Điểm đã được phụ xe xác nhận đến, sắp theo thu_tu — dùng để suy ra
    điểm hiện tại (mục 8.2 điểm 1/5)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ls.diem_don_tra_id, tdt.thu_tu, ls.gio_thuc_te
                FROM lich_su_diem_dung_chuyen ls
                JOIN chuyen_xe cx ON cx.id = ls.chuyen_id
                JOIN tuyen_diem_don_tra tdt ON tdt.tuyen_id = cx.tuyen_id AND tdt.diem_don_tra_id = ls.diem_don_tra_id
                WHERE ls.chuyen_id = %s
                ORDER BY tdt.thu_tu DESC
                """,
                (chuyen_id,),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def cap_nhat_xac_nhan_xuat_phat(chuyen_id: str) -> bool:
    """Xuất phát = rời điểm đầu tuyến: sang dang_chay và vào luôn pha đang di chuyển tới điểm kế tiếp.
    True nếu chuyển được. Điều kiện trang_thai nằm ngay
    trong câu UPDATE để bấm đúp / 2 phụ xe cùng bấm không xác nhận 2 lần
    (đè lên gio_xac_nhan_xuat_phat đã ghi) hay xác nhận lên chuyến vừa đổi
    trạng thái giữa lúc kiểm tra và lúc ghi."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe
                SET trang_thai = 'dang_chay', gio_xac_nhan_xuat_phat = now(),
                    dang_di_chuyen = true, gio_roi_diem = now()
                WHERE id = %s AND trang_thai = 'chua_khoi_hanh' AND gio_khoi_hanh <= now()
                """,
                (chuyen_id,),
            )
            da_cap_nhat = cur.rowcount > 0
        conn.commit()
        return da_cap_nhat
    finally:
        release_connection(conn)


def them_lich_su_diem_dung(chuyen_id: str, diem_don_tra_id: str) -> bool:
    """True nếu ghi mới thành công, False nếu điểm này đã được ghi (bấm đúp /
    2 phụ xe cùng bấm — UNIQUE (chuyen_id, diem_don_tra_id)) — không để lỗi
    ràng buộc lọt thành HTTP 500.

    Xe tới điểm nên đồng thời kết thúc pha "đang di chuyển" (cùng giao dịch)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO lich_su_diem_dung_chuyen (chuyen_id, diem_don_tra_id) VALUES (%s, %s)
                ON CONFLICT (chuyen_id, diem_don_tra_id) DO NOTHING
                """,
                (chuyen_id, diem_don_tra_id),
            )
            da_ghi = cur.rowcount > 0
            if da_ghi:
                cur.execute("UPDATE chuyen_xe SET dang_di_chuyen = false WHERE id = %s", (chuyen_id,))
        conn.commit()
        return da_ghi
    finally:
        release_connection(conn)


def dat_dang_di_chuyen(chuyen_id: str, dang_di_chuyen: bool) -> bool:
    """Bật/tắt pha "đang di chuyển". True nếu có đổi trạng thái; điều kiện nằm ngay trong UPDATE nên
    bấm đúp / 2 phụ xe cùng bấm / chuyến vừa đổi trạng thái đều không ghi đè lên nhau."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe
                SET dang_di_chuyen = %s, gio_roi_diem = CASE WHEN %s THEN now() ELSE NULL END
                WHERE id = %s AND trang_thai = 'dang_chay' AND dang_di_chuyen = %s
                """,
                (dang_di_chuyen, dang_di_chuyen, chuyen_id, not dang_di_chuyen),
            )
            da_doi = cur.rowcount > 0
        conn.commit()
        return da_doi
    finally:
        release_connection(conn)


def cap_nhat_hoan_thanh(chuyen_id: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE chuyen_xe SET trang_thai = 'hoan_thanh', gio_hoan_thanh = now(),
                          dang_di_chuyen = false, gio_roi_diem = NULL
                   WHERE id = %s""",
                (chuyen_id,),
            )
        conn.commit()
    finally:
        release_connection(conn)


def cap_nhat_gap_su_co(chuyen_id: str, loai_su_co: str, ly_do: str, gio_bat_dau=None) -> bool:
    """True nếu chuyển được sang gap_su_co. `AND trang_thai = 'dang_chay'` nằm
    trong UPDATE để báo đúp không ghi đè loại/lý do sự cố đã lưu (quyết định
    quyền hoàn tiền của khách — mục 3.3/4/7), và không biến chuyến vừa
    hoan_thanh/da_huy thành gap_su_co."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe
                SET trang_thai = 'gap_su_co', loai_su_co = %s, ly_do_su_co = %s, gio_bat_dau_su_co = COALESCE(%s, now()), gio_dieu_xe_thay = NULL
                WHERE id = %s AND trang_thai = 'dang_chay'
                """,
                (loai_su_co, ly_do, gio_bat_dau, chuyen_id),
            )
            da_cap_nhat = cur.rowcount > 0
        conn.commit()
        return da_cap_nhat
    finally:
        release_connection(conn)


def thong_ke_theo_xe(xe_id: str, tu_ngay, den_ngay) -> list[dict]:
    """Mỗi dòng = 1 chuyến của xe trong khoảng ngày, kèm số ghế đã bán và
    doanh thu — dùng cho UC-39 (thống kê của phụ xe, chỉ tính chuyến của
    xe mình). `loai_xe.so_do_ghe` là MẢNG JSON mỗi phần tử 1 ghế
    (`xe_schema.GheXe`, UC-32) nên tổng ghế = độ dài mảng.

    `tu_ngay` (gồm) / `den_ngay` (loại trừ) là NGÀY theo giờ Việt Nam, không
    phải mốc UTC — DB chạy múi giờ UTC nên so thẳng với gio_khoi_hanh sẽ
    lệch 7 tiếng: chuyến 05:00 sáng ngày D (giờ VN) bị tính vào ngày D-1."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    cx.id, cx.trang_thai,
                    CASE WHEN jsonb_typeof(lx.so_do_ghe) = 'array' THEN jsonb_array_length(lx.so_do_ghe) END AS tong_ghe,
                    COUNT(v.id) FILTER (WHERE v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe')) AS so_ve_ban,
                    COALESCE(SUM(v.gia) FILTER (WHERE v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe')), 0) AS doanh_thu
                FROM chuyen_xe cx
                JOIN loai_xe lx ON lx.id = cx.loai_xe_id
                LEFT JOIN ve v ON v.chuyen_id = cx.id
                WHERE cx.xe_id = %s
                  AND cx.trang_thai <> 'chua_khoi_hanh'
                  AND (cx.gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date >= %s
                  AND (cx.gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date < %s
                GROUP BY cx.id, cx.trang_thai, lx.so_do_ghe
                """,
                (xe_id, tu_ngay, den_ngay),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def danh_sach_chuyen_da_chay(xe_id: str, tu_ngay, den_ngay) -> list[dict]:
    """Các chuyến của xe trong khoảng ngày (giờ Việt Nam, `den_ngay` loại trừ), mới nhất
    trước, kèm số vé bán/doanh thu/số đơn hàng — danh sách "chuyến đã chạy" ở trang thống kê.
    Không lấy chuyến chưa khởi hành (chưa có gì để thống kê)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT cx.id, cx.ma, cx.chieu, cx.chu_trinh_id, cx.gio_khoi_hanh, cx.trang_thai,
                       t.ten AS tuyen_ten, t.ma AS ma_tuyen, xt.bien_so, (cx.xe_thuc_te_id IS NOT NULL) AS xe_chay_thay,
                       CASE WHEN cx.xe_thuc_te_id IS NOT NULL THEN xg.bien_so END AS bien_so_xe_goc,
                       (SELECT dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id WHERE d.tuyen_id = cx.tuyen_id
                        ORDER BY CASE WHEN cx.chieu = 'xuoi' THEN d.thu_tu ELSE -d.thu_tu END LIMIT 1) AS ten_diem_di,
                       (SELECT dd.ten FROM tuyen_diem_don_tra d JOIN diem_don_tra dd ON dd.id = d.diem_don_tra_id WHERE d.tuyen_id = cx.tuyen_id
                        ORDER BY CASE WHEN cx.chieu = 'xuoi' THEN -d.thu_tu ELSE d.thu_tu END LIMIT 1) AS ten_diem_den,
                       CASE WHEN jsonb_typeof(lx.so_do_ghe) = 'array' THEN jsonb_array_length(lx.so_do_ghe) END AS tong_ghe,
                       (SELECT count(*) FROM ve v WHERE v.chuyen_id = cx.id
                          AND v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe'))::int AS so_ve_ban,
                       (SELECT COALESCE(SUM(v.gia), 0) FROM ve v WHERE v.chuyen_id = cx.id
                          AND v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe')) AS doanh_thu,
                       (SELECT count(*) FROM don_hang d WHERE d.chuyen_id = cx.id)::int AS so_don_hang
                FROM chuyen_xe cx
                JOIN tuyen t ON t.id = cx.tuyen_id
                JOIN loai_xe lx ON lx.id = cx.loai_xe_id
                JOIN xe xg ON xg.id = cx.xe_id
                JOIN xe xt ON xt.id = COALESCE(cx.xe_thuc_te_id, cx.xe_id)
                WHERE cx.xe_id = %s
                  AND cx.trang_thai <> 'chua_khoi_hanh'
                  AND (cx.gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date >= %s
                  AND (cx.gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date < %s
                ORDER BY cx.gio_khoi_hanh DESC
                """,
                (xe_id, tu_ngay, den_ngay),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def gan_co_xung_dot_vi_tri_cho_chuyen_tuong_lai(xe_id: str, chuyen_id_hien_tai: str) -> None:
    """NGHIEP_VU.md mục 3.3: ngay khi 1 chuyến của xe_id chuyển gap_su_co,
    mọi chuyến chua_khoi_hanh khác cùng xe_id (xe gốc) bị gắn cờ cảnh báo
    xung đột vị trí — điều độ viên xem lại thủ công (UC-19/20), không tự
    động hủy dây chuyền."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE chuyen_xe
                SET co_canh_bao_xung_dot_vi_tri = true
                WHERE xe_id = %s AND trang_thai = 'chua_khoi_hanh' AND id != %s
                """,
                (xe_id, chuyen_id_hien_tai),
            )
        conn.commit()
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Sinh chuyến theo khoảng ngày (UC-18)
# ---------------------------------------------------------
def sinh_nhieu_chuyen_tu_lich(ke_hoach: list[dict]) -> list[dict]:
    """Sinh chuyến cho nhiều (lịch, ngày) trong 1 giao dịch — lỗi ở đâu thì hủy hết, không để cặp bị sinh dở.
    ke_hoach: [{lich: dict lịch chạy, ngay: date, gio_khoi_hanh: datetime có múi giờ}]. Ngày của lịch đã có chuyến
    thì bỏ qua. Trả về cùng danh sách, mỗi phần tử thêm khóa `da_sinh` (bool)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Hệ số ghế của từng loại xe đọc MỘT LẦN cho cả lô (FOR SHARE: người đang sửa hệ số phải chờ lô này xong) — nếu mỗi
            # chuyến tự đọc lại thì ở mức cô lập Read Committed, sửa hệ số giữa chừng sẽ làm chuyến đầu/cuối lô lệch nhau.
            cac_loai_xe = sorted({str(muc["lich"]["loai_xe_id"]) for muc in ke_hoach})
            he_so_ghe_theo_loai: dict[str, str] = {}
            if cac_loai_xe:
                cur.execute("SELECT id, he_so_ghe FROM loai_xe WHERE id = ANY(%s::uuid[]) ORDER BY id FOR SHARE", (cac_loai_xe,))
                he_so_ghe_theo_loai = {str(i): json.dumps(h) for i, h in cur.fetchall()}
            # Vòng 1: (lịch, ngày) nào đã có chuyến thì bỏ qua; chuyến đã có mang sẵn chu_trinh_id thì chuyến còn lại của chu kỳ (nếu
            # mới được sinh bù) nhận lại đúng id đó để 2 chuyến không bị tách khỏi nhau.
            chu_trinh_theo_chu_ky: dict = {}
            for muc in ke_hoach:
                cur.execute(
                    """
                    SELECT chu_trinh_id FROM chuyen_xe
                    WHERE lich_chay_dinh_ky_id = %s AND (gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date = %s
                    LIMIT 1
                    """,
                    (str(muc["lich"]["id"]), muc["ngay"]),
                )
                dong = cur.fetchone()
                muc["da_sinh"] = dong is None
                if dong is not None and dong[0] is not None:
                    chu_trinh_theo_chu_ky.setdefault(muc["chu_ky"], str(dong[0]))
            # Vòng 2: sinh các chuyến chưa có.
            for muc in ke_hoach:
                if not muc["da_sinh"]:
                    continue
                lich = muc["lich"]
                chu_trinh_id = chu_trinh_theo_chu_ky.setdefault(muc["chu_ky"], str(uuid.uuid4()))
                ma_tuyen, ma_loai_xe = ma_repository.lay_ma_tuyen_va_loai_xe(cur, str(lich["tuyen_id"]), str(lich["loai_xe_id"]))
                cur.execute(
                    """
                    INSERT INTO chuyen_xe (ma, tuyen_id, chieu, loai_xe_id, lich_chay_dinh_ky_id, gio_khoi_hanh, he_so_gia, he_so_ghe, chu_trinh_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (ma_tu_sinh.ma_chuyen(ma_tuyen, ma_loai_xe, muc["gio_khoi_hanh"], lich["chieu"]), str(lich["tuyen_id"]),
                     lich["chieu"], str(lich["loai_xe_id"]), str(lich["id"]), muc["gio_khoi_hanh"], lich["he_so_gia"],
                     he_so_ghe_theo_loai.get(str(lich["loai_xe_id"]), "{}"), chu_trinh_id),
                )
        conn.commit()
        return ke_hoach
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


# ---------------------------------------------------------
# Xem/sửa/xóa chuyến từ góc nhìn quản lý (UC-18) — lọc theo tuyến/chiều/ngày/
# trạng thái/đã-gán-xe cho trang "Chuyến". Chỉ sửa giờ/xóa chuyến CHƯA gán xe;
# gán xe, đổi xe, xử lý sự cố thuộc điều độ viên, không cài đặt ở đây.
# ---------------------------------------------------------
# Vé CÓ THẬT trên chuyến (để hiển thị số vé và sơ đồ ghế): giữ chỗ còn hạn, đã trả, đã lên / xuống xe, và "không đến" đã thu tiền.
# Khác `so_ve_dang_hoat_dong` (chỉ giữ chỗ + đã trả) là điều kiện chặn sửa / xóa chuyến. Hằng cố định, không có dữ liệu người dùng.
_DIEU_KIEN_VE_CO_THAT = """(v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe')
     OR (v.trang_thai = 'khong_den' AND v.gio_thanh_toan IS NOT NULL)
     OR (v.trang_thai = 'giu_cho' AND (v.han_giu_cho_den IS NULL OR v.han_giu_cho_den > now())))"""

_SELECT_CHUYEN_QL = """
    SELECT c.id, c.ma, c.tuyen_id, t.ma AS ma_tuyen, t.ten AS ten_tuyen, c.chieu, c.gio_khoi_hanh,
           CASE WHEN tp.tong_phut > 0 THEN c.gio_khoi_hanh + tp.tong_phut * interval '1 minute' END AS gio_ket_thuc,
           c.loai_xe_id, lx.ma AS ma_loai_xe, lx.ten AS ten_loai_xe, c.he_so_gia, c.he_so_ghe, c.trang_thai,
           c.xe_id, x.bien_so AS bien_so_xe, c.xe_thuc_te_id, xt.bien_so AS bien_so_xe_thuc_te,
           c.lich_chay_dinh_ky_id, c.dang_hoan, c.chu_trinh_id,
           (SELECT count(*) FROM ve v WHERE v.chuyen_id = c.id AND v.trang_thai IN ('giu_cho', 'da_thanh_toan')) AS so_ve_dang_hoat_dong,
           (SELECT count(*) FROM ve v WHERE v.chuyen_id = c.id AND """ + _DIEU_KIEN_VE_CO_THAT + """) AS so_ve
    FROM chuyen_xe c
    JOIN tuyen t ON t.id = c.tuyen_id
    JOIN loai_xe lx ON lx.id = c.loai_xe_id
    LEFT JOIN xe x ON x.id = c.xe_id
    LEFT JOIN xe xt ON xt.id = c.xe_thuc_te_id
    JOIN LATERAL (
        SELECT COALESCE(MAX(thoi_gian_du_kien_phut), 0) AS tong_phut FROM tuyen_diem_don_tra WHERE tuyen_id = c.tuyen_id
    ) tp ON true
"""


def danh_sach_chuyen(
    tuyen_id: str | None = None,
    chieu: str | None = None,
    tu_thoi_diem=None,
    den_thoi_diem=None,
    trang_thai: str | None = None,
    da_gan_xe: bool | None = None,
    lich_chay_id: str | None = None,
    dang_hoan: bool | None = None,
    chu_trinh_id: str | None = None,
) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            dieu_kien = []
            tham_so: list = []
            if dang_hoan is not None:
                dieu_kien.append("c.dang_hoan = %s")
                tham_so.append(dang_hoan)
            if chu_trinh_id:
                dieu_kien.append("c.chu_trinh_id = %s")
                tham_so.append(chu_trinh_id)
            if tuyen_id:
                dieu_kien.append("c.tuyen_id = %s")
                tham_so.append(tuyen_id)
            if chieu:
                dieu_kien.append("c.chieu = %s")
                tham_so.append(chieu)
            if tu_thoi_diem:
                dieu_kien.append("c.gio_khoi_hanh >= %s")
                tham_so.append(tu_thoi_diem)
            if den_thoi_diem:
                dieu_kien.append("c.gio_khoi_hanh < %s")
                tham_so.append(den_thoi_diem)
            if trang_thai:
                dieu_kien.append("c.trang_thai = %s")
                tham_so.append(trang_thai)
            if lich_chay_id:
                dieu_kien.append("c.lich_chay_dinh_ky_id = %s")
                tham_so.append(lich_chay_id)
            if da_gan_xe is True:
                dieu_kien.append("c.xe_id IS NOT NULL")
            elif da_gan_xe is False:
                dieu_kien.append("c.xe_id IS NULL")

            where_sql = (" WHERE " + " AND ".join(dieu_kien)) if dieu_kien else ""
            cur.execute(_SELECT_CHUYEN_QL + where_sql + " ORDER BY c.gio_khoi_hanh", tham_so)
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def tim_chuyen_theo_id_ql(chuyen_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SELECT_CHUYEN_QL + " WHERE c.id = %s", (chuyen_id,))
            return _thanh_dict(cur, cur.fetchone())
    finally:
        release_connection(conn)


def danh_sach_ve_dang_chiem_ghe(chuyen_id: str) -> list[dict]:
    """Vé đang chiếm ghế của 1 chuyến (_DIEU_KIEN_VE_CO_THAT) — để vẽ trạng thái ghế ở chi tiết chuyến."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT v.ma_ve, v.so_ghe, v.trang_thai, v.gia, dd.ten AS ten_diem_don, dt.ten AS ten_diem_tra
                FROM ve v
                JOIN diem_don_tra dd ON dd.id = v.diem_don_id
                JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
                WHERE v.chuyen_id = %s AND """ + _DIEU_KIEN_VE_CO_THAT + """
                ORDER BY v.so_ghe, v.ma_ve
                """,
                (chuyen_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        release_connection(conn)


def tim_trung_loai_xe_va_gio(loai_xe_id: str, gio_khoi_hanh, tru_id: str) -> bool:
    """True nếu đã có chuyến KHÁC (id != tru_id) cùng loại xe, cùng ngày và
    cùng giờ xuất phát (tính theo giờ VN) — dùng chặn sửa giờ chuyến (UC-18)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 1 FROM chuyen_xe
                WHERE loai_xe_id = %s AND id != %s
                  AND (gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::date = (%s::timestamptz AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
                  AND (gio_khoi_hanh AT TIME ZONE 'Asia/Ho_Chi_Minh')::time = (%s::timestamptz AT TIME ZONE 'Asia/Ho_Chi_Minh')::time
                LIMIT 1
                """,
                (loai_xe_id, tru_id, gio_khoi_hanh, gio_khoi_hanh),
            )
            return cur.fetchone() is not None
    finally:
        release_connection(conn)


def sua_gio_chuyen(chuyen_id: str, gio_khoi_hanh) -> None:
    """Quản lý sửa giờ (UC-48): đổi cả mã chuyến theo giờ mới (dựng lại bằng ma_tu_sinh.ma_chuyen). Chỉ đường này
    đổi mã — mọi đường khác đổi gio_khoi_hanh (VD điều độ viên dời giờ khi đang hoãn) không động tới cột ma
    nên mã chuyến giữ nguyên."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT tuyen_id, loai_xe_id, chieu FROM chuyen_xe WHERE id = %s FOR UPDATE", (chuyen_id,))
            dong = cur.fetchone()
            if dong is None:
                return
            ma_tuyen, ma_loai_xe = ma_repository.lay_ma_tuyen_va_loai_xe(cur, dong[0], dong[1])
            cur.execute(
                "UPDATE chuyen_xe SET gio_khoi_hanh = %s, ma = %s WHERE id = %s",
                (gio_khoi_hanh, ma_tu_sinh.ma_chuyen(ma_tuyen, ma_loai_xe, gio_khoi_hanh, dong[2]), chuyen_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def chuyen_khac_dang_giu_xe(xe_ids: list[str], bo_qua_chuyen_id: str | None = None) -> list[dict]:
    """Chuyến KHÁC đang chiếm xe (xe chạy thực tế = xe_thuc_te_id nếu có, không thì xe_id): đang chạy, đang gặp sự cố, hoặc đã hủy mà
    xe đang quay về (trang_thai trả về 'dang_quay_ve'). Xe còn ở chuyến đó thì không thể xuất phát chuyến khác (chốt 30/11/2026).
    Gặp sự cố trước (nặng hơn), rồi theo giờ khởi hành."""
    if not xe_ids:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COALESCE(xe_thuc_te_id, xe_id) AS xe_chay_id, id, ma,
                       CASE WHEN trang_thai = 'da_huy' THEN 'dang_quay_ve' ELSE trang_thai END AS trang_thai, gio_khoi_hanh
                FROM chuyen_xe
                WHERE COALESCE(xe_thuc_te_id, xe_id) = ANY(%s::uuid[])
                  AND (trang_thai IN ('dang_chay', 'gap_su_co')
                       OR (trang_thai = 'da_huy' AND quay_ve_tu_luc IS NOT NULL AND quay_ve_xong_luc IS NULL))
                  AND (%s::uuid IS NULL OR id <> %s::uuid)
                ORDER BY (trang_thai = 'gap_su_co') DESC, gio_khoi_hanh
                """,
                ([str(x) for x in xe_ids], bo_qua_chuyen_id, bo_qua_chuyen_id),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def dat_bao_xe_hong(chuyen_id: str, mo_ta: str) -> bool:
    """Phụ xe báo xe hỏng trước giờ chạy. Điều kiện nằm trong UPDATE (chưa xuất phát, chưa có báo nào đang mở) để báo đúp / chuyến
    vừa xuất phát không ghi đè. False nếu không ghi được."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE chuyen_xe SET bao_xe_hong_luc = now(), bao_xe_hong_mo_ta = %s "
                "WHERE id = %s AND trang_thai = 'chua_khoi_hanh' AND bao_xe_hong_luc IS NULL",
                (mo_ta, chuyen_id),
            )
            doi = cur.rowcount == 1
        conn.commit()
        return doi
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def xoa_bao_xe_hong(chuyen_id: str) -> bool:
    """Đóng báo xe hỏng đang mở của 1 chuyến (xe đã sửa xong / điều độ viên xác nhận xe chạy được). False nếu không có báo nào."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE chuyen_xe SET bao_xe_hong_luc = NULL, bao_xe_hong_mo_ta = NULL WHERE id = %s AND bao_xe_hong_luc IS NOT NULL",
                (chuyen_id,),
            )
            doi = cur.rowcount == 1
        conn.commit()
        return doi
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def xoa_chuyen(chuyen_id: str) -> None:
    """Có thể ném ForeignKeyViolation nếu chuyến còn dữ liệu tham chiếu (VD vé
    đã hủy/hết hạn nhưng vẫn còn dòng) — service.py bắt lỗi này."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM chuyen_xe WHERE id = %s", (chuyen_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
