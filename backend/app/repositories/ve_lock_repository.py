"""Khóa ghế & vòng đời "đặt chỗ" của vé (UC-05, UC-08) — NGHIEP_VU.md mục 3.4, 6; DATABASE.md mục 4.

Đây là file riêng đúng như CONTRIBUTING.md mục 5.1: nơi DUY NHẤT chống bán trùng ghế. Cách làm (mục 6):
trong 1 transaction, khóa dòng `chuyen_xe` (tuần tự hóa mọi lượt đặt cùng chuyến — kể cả khi ghế chưa có vé
nào để khóa) rồi khóa các dòng `ve` đang chiếm cùng ghế và kiểm tra đoạn nửa mở `[don, tra)` có giao nhau hay
không. Ràng buộc UNIQUE đơn giản không đủ vì 1 ghế hợp lệ có nhiều vé cùng lúc nếu các chặng không giao nhau.

`hl` = thứ tự hiệu lực theo chiều chuyến (xuôi: thu_tu, ngược: −thu_tu), như tim_kiem_chuyen_repository.
File này chỉ chứa SQL + cơ chế khóa; quy tắc nghiệp vụ (ai được đặt, điểm đón/trả hợp lệ, cọc...) ở
services/dat_ve_service.py.
"""

import datetime

from app.db import get_connection, release_connection
from app.repositories import ma_repository
from app.utils import ma_tu_sinh
from app.utils.loi import GiaTriLoi, KhongTimThay

# Vé đang chiếm ghế: đã trả tiền, hoặc đang giữ chỗ mà chưa hết hạn (hạn NULL = "thanh toán tại quầy", không hạn).
_DANG_CHIEM_GHE = """(v.trang_thai = 'da_thanh_toan'
                       OR (v.trang_thai = 'giu_cho' AND (v.han_giu_cho_den IS NULL OR v.han_giu_cho_den > now())))"""

# Vé còn trong lượt đặt chỗ (chưa thanh toán xong, chưa hết hạn)
_DANG_GIU_CHO = "v.trang_thai = 'giu_cho' AND (v.han_giu_cho_den IS NULL OR v.han_giu_cho_den > now())"


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def _hl_cua_diem(cur, chuyen_id: str, diem_ids: list[str]) -> dict[str, int]:
    """thu_tu hiệu lực của các điểm trên tuyến của chuyến; điểm không thuộc tuyến thì không có trong kết quả."""
    cur.execute(
        """
        SELECT tdt.diem_don_tra_id::text AS diem_id,
               CASE WHEN c.chieu = 'xuoi' THEN tdt.thu_tu ELSE -tdt.thu_tu END AS hl
        FROM chuyen_xe c
        JOIN tuyen_diem_don_tra tdt ON tdt.tuyen_id = c.tuyen_id
        WHERE c.id = %s AND tdt.diem_don_tra_id = ANY(%s::uuid[])
        """,
        (chuyen_id, diem_ids),
    )
    return {r[0]: r[1] for r in cur.fetchall()}


def giu_ghe(
    chuyen_id: str,
    danh_sach_ghe: list[str],
    diem_don_id: str,
    diem_tra_id: str,
    khach_hang_id: str,
    gia_theo_ghe: dict[str, int],
    ma_dat_cho: str,
    han_giu_tam_phut: int,
) -> list[dict]:
    """Mốc khóa ghế (khách bấm "Tiếp tục" sau khi đã chọn điểm đón/trả): tạo `ve` trạng thái `giu_cho` cho từng ghế
    trên đúng đoạn [don, tra) khách chọn hoặc báo lỗi nếu có ghế bị người khác chiếm — tất cả trong 1 transaction, hoặc
    giữ đủ mọi ghế hoặc không giữ ghế nào. Ai bấm "Tiếp tục" trước thì giữ được ghế."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # 1. Tuần tự hóa mọi lượt đặt cùng chuyến
            cur.execute("SELECT id FROM chuyen_xe WHERE id = %s FOR UPDATE", (chuyen_id,))
            if cur.fetchone() is None:
                raise GiaTriLoi("Chuyến không tồn tại")

            # 2. Nhả các ghế giữ tạm đã quá hạn của chuyến này để không cản đường người sau
            cur.execute(
                """
                UPDATE ve SET trang_thai = 'het_han'
                WHERE chuyen_id = %s AND trang_thai = 'giu_cho'
                  AND han_giu_cho_den IS NOT NULL AND han_giu_cho_den <= now()
                """,
                (chuyen_id,),
            )

            hl = _hl_cua_diem(cur, chuyen_id, [diem_don_id, diem_tra_id])
            if diem_don_id not in hl or diem_tra_id not in hl:
                raise GiaTriLoi("Điểm đón/trả không thuộc tuyến của chuyến này")
            hl_don, hl_tra = hl[diem_don_id], hl[diem_tra_id]
            if hl_don >= hl_tra:
                raise GiaTriLoi("Điểm trả phải đứng sau điểm đón")

            # 3. Khóa + kiểm tra giao đoạn với mọi vé đang chiếm các ghế này
            cur.execute(
                f"""
                SELECT v.so_ghe
                FROM ve v
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                WHERE v.chuyen_id = %(chuyen)s AND v.so_ghe = ANY(%(ghe)s)
                  AND {_DANG_CHIEM_GHE}
                  AND (CASE WHEN c.chieu = 'xuoi' THEN a.thu_tu ELSE -a.thu_tu END) < %(tra)s
                  AND %(don)s < (CASE WHEN c.chieu = 'xuoi' THEN b.thu_tu ELSE -b.thu_tu END)
                ORDER BY v.so_ghe
                FOR UPDATE OF v
                """,
                {"chuyen": chuyen_id, "ghe": danh_sach_ghe, "don": hl_don, "tra": hl_tra},
            )
            bi_chiem = sorted({r[0] for r in cur.fetchall()})  # FOR UPDATE không đi cùng DISTINCT nên gộp ở đây
            if bi_chiem:
                raise GiaTriLoi(f"Ghế {', '.join(bi_chiem)} đã có người chọn — vui lòng chọn ghế khác")

            # 4. Tạo vé giữ chỗ. Chưa chốt cách thanh toán nên tạm ghi 'thanh_toan_ngay' kèm hạn giữ tạm
            # (nhả ghế nếu khách bỏ dở); chọn xong cách thanh toán thì hạn được đặt lại đúng quy tắc mục 6.
            ve_tao = []
            for so_ghe in danh_sach_ghe:
                cur.execute(
                    """
                    INSERT INTO ve (ma_ve, chuyen_id, so_ghe, diem_don_id, diem_tra_id, khach_hang_id, gia, ma_dat_cho,
                                    loai_hinh_thanh_toan, trang_thai, han_giu_cho_den)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'thanh_toan_ngay', 'giu_cho',
                            now() + make_interval(mins => %s))
                    RETURNING id, so_ghe, gia, han_giu_cho_den
                    """,
                    (ma_tu_sinh.ma_ve(ma_repository.so_tiep_theo(cur, "ve")), chuyen_id, so_ghe, diem_don_id, diem_tra_id,
                     khach_hang_id, gia_theo_ghe[so_ghe], ma_dat_cho, han_giu_tam_phut),
                )
                ve_tao.append(_thanh_list(cur, [cur.fetchone()])[0])
        conn.commit()
        return ve_tao
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def tao_ve_quay(
    chuyen_id: str,
    danh_sach_ghe: list[str],
    diem_don_id: str,
    diem_tra_id: str,
    gia_theo_ghe: dict[str, int],
    ma_dat_cho: str,
    nhan_vien_id: str,
    khach_hang_id: str | None,
    ten_khach: str,
    sdt_khach: str,
    kenh_ban: str,
    phuong_thuc: str,
) -> list[dict]:
    """Tạo vé qua quầy, dùng chung transaction khóa/kiểm tra ghế.

    Bán tại quầy (tiền mặt / chuyển khoản đã nhận) ghi nhận thanh toán cùng transaction tạo vé. Vé hotline chưa thu
    tiền: đặt thành công trả tại quầy, không hạn — giữ tới khi xe rời điểm đón như vé khách đặt online trả tại quầy.
    """
    if not danh_sach_ghe or len(set(danh_sach_ghe)) != len(danh_sach_ghe):
        raise GiaTriLoi("Danh sách ghế không hợp lệ")
    if kenh_ban not in ("tai_quay", "hotline"):
        raise GiaTriLoi("Kênh bán không hợp lệ")
    if (kenh_ban, phuong_thuc) not in (("tai_quay", "tien_mat"), ("tai_quay", "chuyen_khoan"),
                                       ("hotline", "thanh_toan_tai_quay")):
        raise GiaTriLoi("Phương thức thanh toán không hợp lệ")

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM chuyen_xe WHERE id = %s FOR UPDATE", (chuyen_id,))
            if cur.fetchone() is None:
                raise GiaTriLoi("Chuyến không tồn tại")

            cur.execute(
                """UPDATE ve SET trang_thai = 'het_han'
                   WHERE chuyen_id = %s AND trang_thai = 'giu_cho'
                     AND han_giu_cho_den IS NOT NULL AND han_giu_cho_den <= now()""",
                (chuyen_id,),
            )
            hl = _hl_cua_diem(cur, chuyen_id, [diem_don_id, diem_tra_id])
            if diem_don_id not in hl or diem_tra_id not in hl or hl[diem_don_id] >= hl[diem_tra_id]:
                raise GiaTriLoi("Điểm đón/trả không hợp lệ với chuyến")

            cur.execute(
                f"""SELECT v.so_ghe FROM ve v
                    JOIN chuyen_xe c ON c.id = v.chuyen_id
                    JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                    JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                    WHERE v.chuyen_id = %(chuyen)s AND v.so_ghe = ANY(%(ghe)s) AND {_DANG_CHIEM_GHE}
                      AND (CASE WHEN c.chieu = 'xuoi' THEN a.thu_tu ELSE -a.thu_tu END) < %(tra)s
                      AND %(don)s < (CASE WHEN c.chieu = 'xuoi' THEN b.thu_tu ELSE -b.thu_tu END)
                    FOR UPDATE OF v""",
                {"chuyen": chuyen_id, "ghe": danh_sach_ghe, "don": hl[diem_don_id], "tra": hl[diem_tra_id]},
            )
            bi_chiem = sorted({r[0] for r in cur.fetchall()})
            if bi_chiem:
                raise GiaTriLoi(f"Ghế {', '.join(bi_chiem)} đã có người chọn")

            cur.execute("SELECT c.trang_thai, c.gio_khoi_hanh FROM chuyen_xe c WHERE c.id = %s", (chuyen_id,))
            chuyen = cur.fetchone()
            if chuyen[0] != "chua_khoi_hanh" or chuyen[1] <= datetime.datetime.now(datetime.timezone.utc):
                raise GiaTriLoi("Chuyến không còn mở bán")

            if not khach_hang_id:
                # Khóa theo SĐT để hai quầy bán cùng lúc không lưu hai tên khác nhau.
                cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (sdt_khach,))
                cur.execute(
                    """SELECT BTRIM(v.ten_khach_vang_lai)
                       FROM ve v
                       WHERE v.sdt_khach_vang_lai = %s
                         AND NULLIF(BTRIM(v.ten_khach_vang_lai), '') IS NOT NULL
                       ORDER BY CASE WHEN v.gio_thanh_toan IS NOT NULL THEN 0 ELSE 1 END,
                                v.ngay_tao DESC, v.id DESC
                       LIMIT 1""",
                    (sdt_khach,),
                )
                khach_cu = cur.fetchone()
                if khach_cu:
                    ten_khach = khach_cu[0]

            ve_tao = []
            da_thanh_toan = kenh_ban == "tai_quay"
            for so_ghe in danh_sach_ghe:
                cur.execute(
                    """INSERT INTO ve (
                           ma_ve, chuyen_id, so_ghe, diem_don_id, diem_tra_id, khach_hang_id, gia, ma_dat_cho,
                           loai_hinh_thanh_toan, la_ve_dat_coc, trang_thai,
                           ten_khach_vang_lai, sdt_khach_vang_lai, nhan_vien_ban_id,
                           nhan_vien_thu_id, kenh_ban, phuong_thuc_thanh_toan, gio_thanh_toan, van_phong_thu_id
                       ) VALUES (
                           %s, %s, %s, %s, %s, %s, %s, %s, 'thanh_toan_tai_quay', false, %s,
                           %s, %s, %s, %s, %s, %s, CASE WHEN %s THEN now() ELSE NULL END, %s
                       ) RETURNING id, ma_ve, ma_dat_cho, so_ghe, gia, trang_thai, han_giu_cho_den,
                                 ten_khach_vang_lai, la_ve_dat_coc, loai_hinh_thanh_toan""",
                    (
                        ma_tu_sinh.ma_ve(ma_repository.so_tiep_theo(cur, "ve")), chuyen_id, so_ghe,
                        diem_don_id, diem_tra_id, khach_hang_id, gia_theo_ghe[so_ghe], ma_dat_cho,
                        "da_thanh_toan" if da_thanh_toan else "giu_cho",
                        ten_khach, sdt_khach,
                        nhan_vien_id, nhan_vien_id if da_thanh_toan else None, kenh_ban,
                        phuong_thuc if da_thanh_toan else None, da_thanh_toan,
                        diem_don_id if da_thanh_toan else None,  # bán tại quầy: tiền vào két văn phòng đón (= văn phòng bán)
                    ),
                )
                ve_tao.append(_thanh_list(cur, [cur.fetchone()])[0])
        conn.commit()
        return ve_tao
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def thanh_toan_ve_quay(ma_dat_cho: str, van_phong_id: str, nhan_vien_id: str, phuong_thuc: str, so_ve_ky_vong: int) -> int:
    """Thu tiền tại quầy (tiền mặt / chuyển khoản) cho các vé giữ chỗ trả tại quầy, chỉ tại văn phòng điểm đón."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE ve v SET trang_thai = 'da_thanh_toan', phuong_thuc_thanh_toan = %s,
                           nhan_vien_thu_id = %s, gio_thanh_toan = now(), han_giu_cho_den = NULL,
                           van_phong_thu_id = d.id
                   FROM diem_don_tra d
                   WHERE v.diem_don_id = d.id AND d.id = %s AND v.ma_dat_cho = %s
                     AND v.trang_thai = 'giu_cho' AND v.loai_hinh_thanh_toan = 'thanh_toan_tai_quay'
                     AND (v.han_giu_cho_den IS NULL OR v.han_giu_cho_den > now())
                     AND NOT EXISTS (
                         SELECT 1 FROM ve coc
                         WHERE coc.ma_dat_cho = v.ma_dat_cho AND coc.la_ve_dat_coc = true
                           AND coc.trang_thai <> 'da_thanh_toan'
                     )
                     AND EXISTS (SELECT 1 FROM chuyen_xe c
                                 WHERE c.id = v.chuyen_id AND c.trang_thai NOT IN ('hoan_thanh', 'da_huy'))
                     AND d.loai = 'van_phong'""",
                (phuong_thuc, nhan_vien_id, van_phong_id, ma_dat_cho),
            )
            so_ve = cur.rowcount
            if so_ve != so_ve_ky_vong:
                conn.rollback()
                return 0
        conn.commit()
        return so_ve
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def huy_ve_quay(ma_dat_cho: str, van_phong_id: str | None, so_ve_ky_vong: int, ve_ids: list[str] | None = None) -> int:
    """Hủy các vé giữ chỗ trả tại quầy của lượt (chỉ các vé trong ve_ids nếu có). Số vé đổi khác kỳ vọng thì không hủy gì."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE ve v SET trang_thai = 'da_huy', gio_huy = now()
                   WHERE (%s::uuid IS NULL OR v.diem_don_id = %s::uuid)
                     AND v.ma_dat_cho = %s AND v.trang_thai = 'giu_cho'
                     AND v.loai_hinh_thanh_toan = 'thanh_toan_tai_quay'
                     AND (%s::uuid[] IS NULL OR v.id = ANY(%s::uuid[]))""",
                (van_phong_id, van_phong_id, ma_dat_cho, ve_ids, ve_ids),
            )
            so_ve = cur.rowcount
            if so_ve != so_ve_ky_vong:
                conn.rollback()
                return 0
        conn.commit()
        return so_ve
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def lay_dat_cho(ma_dat_cho: str, khach_hang_id: str) -> list[dict]:
    """Mọi vé của 1 lượt đặt chỗ thuộc đúng khách này (kèm thông tin chuyến, điểm đón/trả, giờ dự kiến tại điểm đón).
    Không trả vé của khách khác — mã đặt chỗ đoán trúng cũng không xem được."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT v.id, v.so_ghe, v.gia, v.trang_thai, v.loai_hinh_thanh_toan, v.la_ve_dat_coc, v.kenh_ban,
                       v.han_giu_cho_den, v.gio_bat_dau_dem_han, v.ma_dat_cho, v.chuyen_id, v.diem_don_id, v.diem_tra_id,
                       c.ma AS ma_chuyen, c.gio_khoi_hanh, c.tuyen_id, c.chieu, c.trang_thai AS trang_thai_chuyen,
                       lx.ten AS ten_loai_xe,
                       dd.ten AS ten_diem_don, dt.ten AS ten_diem_tra, dd.khu_vuc_id AS khu_vuc_di_id,
                       dt.khu_vuc_id AS khu_vuc_den_id,
                       c.gio_khoi_hanh + make_interval(mins =>
                           CASE WHEN c.chieu = 'xuoi' THEN a.thoi_gian_du_kien_phut
                                ELSE tong.tong_phut - a.thoi_gian_du_kien_phut END) AS gio_don_du_kien,
                       c.gio_khoi_hanh + make_interval(mins =>
                           CASE WHEN c.chieu = 'xuoi' THEN b.thoi_gian_du_kien_phut
                                ELSE tong.tong_phut - b.thoi_gian_du_kien_phut END) AS gio_den_du_kien
                FROM ve v
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                JOIN loai_xe lx ON lx.id = c.loai_xe_id
                JOIN diem_don_tra dd ON dd.id = v.diem_don_id
                JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
                JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                JOIN (SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut
                      FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong ON tong.tuyen_id = c.tuyen_id
                WHERE v.ma_dat_cho = %s AND v.khach_hang_id = %s
                ORDER BY v.so_ghe
                """,
                (ma_dat_cho, khach_hang_id),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def tim_diem_cua_chuyen(chuyen_id: str) -> list[dict]:
    """Mọi điểm của tuyến của chuyến, kèm `hl` theo chiều chạy thật — để kiểm tra điểm đón/trả khách chọn."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.id::text AS diem_id, d.ten, d.loai, d.khu_vuc_id::text AS khu_vuc_id, kv.tinh_thanh,
                       CASE WHEN c.chieu = 'xuoi' THEN tdt.thu_tu ELSE -tdt.thu_tu END AS hl
                FROM chuyen_xe c
                JOIN tuyen_diem_don_tra tdt ON tdt.tuyen_id = c.tuyen_id
                JOIN diem_don_tra d ON d.id = tdt.diem_don_tra_id
                JOIN khu_vuc kv ON kv.id = d.khu_vuc_id
                WHERE c.id = %s
                ORDER BY hl
                """,
                (chuyen_id,),
            )
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def tim_ma_dat_cho_con_giu(khach_hang_id: str) -> list[str]:
    """Giỏ hàng: các lượt đặt chỗ của khách còn đang giữ ghế CÓ HẠN (chưa chốt tại quầy, chưa thanh toán, chưa hết hạn),
    lượt sắp hết hạn nhất xếp trước."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ma_dat_cho FROM ve
                WHERE khach_hang_id = %s AND trang_thai = 'giu_cho'
                  AND kenh_ban IS NULL
                  AND han_giu_cho_den IS NOT NULL AND han_giu_cho_den > now()
                GROUP BY ma_dat_cho ORDER BY MIN(han_giu_cho_den)
                """,
                (khach_hang_id,),
            )
            return [r[0] for r in cur.fetchall()]
    finally:
        release_connection(conn)


def chot_thanh_toan_tai_quay(ma_dat_cho: str, khach_hang_id: str, so_ghe_chon: list[str], so_ve_con_giu: int) -> bool:
    """"Thanh toán tại quầy khi nhận vé" (mục 6) cho đúng các ghế khách đã tích: đặt thành công ngay — bỏ hạn, giữ ghế
    tới giờ khởi hành. Các ghế còn lại của lượt đặt (không tích) KHÔNG được đặt: chuyển `da_huy`, ghế mở lại ngay.
    Làm cùng 1 transaction và chỉ thành công nếu đủ `so_ve_con_giu` vé còn sống (không vé nào hết hạn/hủy giữa chừng),
    nếu không thì không đổi gì cả."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE ve v SET trang_thai = 'da_huy', gio_huy = now()
                WHERE v.ma_dat_cho = %s AND v.khach_hang_id = %s AND {_DANG_GIU_CHO} AND v.so_ghe <> ALL(%s)
                """,
                (ma_dat_cho, khach_hang_id, so_ghe_chon),
            )
            so_nha = cur.rowcount
            cur.execute(
                f"""
                UPDATE ve v SET loai_hinh_thanh_toan = 'thanh_toan_tai_quay', han_giu_cho_den = NULL, gio_bat_dau_dem_han = NULL
                WHERE v.ma_dat_cho = %s AND v.khach_hang_id = %s AND {_DANG_GIU_CHO} AND v.so_ghe = ANY(%s)
                """,
                (ma_dat_cho, khach_hang_id, so_ghe_chon),
            )
            so_chot = cur.rowcount
            if so_chot != len(so_ghe_chon) or so_chot + so_nha != so_ve_con_giu:
                conn.rollback()
                return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def bo_ghe(ma_dat_cho: str, khach_hang_id: str, so_ghe: str) -> bool:
    """Khách bấm ✕ ở 1 ghế trong lượt đặt: hủy riêng ghế đó, ghế mở lại ngay cho người khác."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE ve v SET trang_thai = 'da_huy', gio_huy = now()
                WHERE v.ma_dat_cho = %s AND v.khach_hang_id = %s AND {_DANG_GIU_CHO} AND v.so_ghe = %s
                """,
                (ma_dat_cho, khach_hang_id, so_ghe),
            )
            xong = cur.rowcount == 1
        conn.commit()
        return xong
    finally:
        release_connection(conn)


def huy_dat_cho(ma_dat_cho: str, khach_hang_id: str) -> int:
    """UC-08: khách tự hủy giữ chỗ trước khi thanh toán — mở lại ghế. Trả số vé đã hủy."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE ve v SET trang_thai = 'da_huy', gio_huy = now()
                WHERE v.ma_dat_cho = %s AND v.khach_hang_id = %s AND {_DANG_GIU_CHO}
                """,
                (ma_dat_cho, khach_hang_id),
            )
            so_ve = cur.rowcount
        conn.commit()
        return so_ve
    finally:
        release_connection(conn)


def danh_dau_het_han_qua_han() -> list[dict]:
    """Job quét: vé giữ chỗ có hạn mà đã quá hạn → `het_han` (ghế đã mở lại từ lúc quá hạn nhờ kiểm tra hạn lúc truy
    vấn; job chỉ dọn trạng thái để không bị tính nhầm là no-show). Trả các vé vừa chuyển (để báo khách)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ve SET trang_thai = 'het_han'
                WHERE trang_thai = 'giu_cho' AND han_giu_cho_den IS NOT NULL AND han_giu_cho_den <= now()
                RETURNING id, ma_dat_cho, so_ghe, khach_hang_id
                """
            )
            ve_het_han = _thanh_list(cur, cur.fetchall())
        conn.commit()
        return ve_het_han
    finally:
        release_connection(conn)


def doi_diem_ve(ve_id: str, van_phong_id: str | None, nhan_vien_id: str, diem_don_moi: str, diem_tra_moi: str) -> dict:
    """Quầy đổi điểm đón / điểm trả của 1 vé (các vé khác cùng lượt giữ nguyên). Chỉ trong cùng khu vực (giá không đổi),
    vé còn giữ chỗ / đã thanh toán, chuyến chưa khởi hành; ghế phải trống trên đoạn mới. Ghi lịch sử đổi điểm."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT v.id::text, v.chuyen_id::text, v.so_ghe, v.trang_thai, v.han_giu_cho_den, v.kenh_ban,
                          v.diem_don_id::text, v.diem_tra_id::text, c.trang_thai
                   FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id
                   WHERE v.id = %s AND (%s::uuid IS NULL OR v.diem_don_id = %s::uuid)
                   FOR UPDATE OF c, v""",
                (ve_id, van_phong_id, van_phong_id),
            )
            row = cur.fetchone()
            if row is None:
                raise KhongTimThay("Không tìm thấy vé")
            _, chuyen_id, so_ghe, trang_thai, han, kenh_ban, don_cu, tra_cu, tt_chuyen = row
            now = datetime.datetime.now(datetime.timezone.utc)
            con_giu = trang_thai == "giu_cho" and (han is None or han > now)
            if trang_thai != "da_thanh_toan" and not con_giu:
                raise GiaTriLoi("Chỉ đổi điểm cho vé đang giữ chỗ hoặc đã thanh toán")
            if han is not None and kenh_ban is None:
                raise GiaTriLoi("Khách đang thao tác đặt vé trực tuyến, chưa đổi điểm được")
            if tt_chuyen != "chua_khoi_hanh":
                raise GiaTriLoi("Chuyến đã khởi hành hoặc đã kết thúc, không đổi điểm đón/trả được")
            if (diem_don_moi, diem_tra_moi) == (don_cu, tra_cu):
                raise GiaTriLoi("Điểm đón và điểm trả không thay đổi")

            cur.execute(
                "SELECT id::text, khu_vuc_id::text, loai, ten FROM diem_don_tra WHERE id = ANY(%s::uuid[])",
                ([don_cu, tra_cu, diem_don_moi, diem_tra_moi],),
            )
            diem = {r[0]: {"khu_vuc": r[1], "loai": r[2], "ten": r[3]} for r in cur.fetchall()}
            if diem_don_moi not in diem or diem_tra_moi not in diem:
                raise GiaTriLoi("Điểm đón/trả không tồn tại")
            if diem[diem_don_moi]["khu_vuc"] != diem[don_cu]["khu_vuc"] or diem[diem_don_moi]["loai"] != "van_phong":
                raise GiaTriLoi("Điểm đón mới phải là văn phòng cùng khu vực với điểm đón cũ")
            if diem[diem_tra_moi]["khu_vuc"] != diem[tra_cu]["khu_vuc"]:
                raise GiaTriLoi("Điểm trả mới phải cùng khu vực với điểm trả cũ (đổi khu vực thì giá vé khác)")
            hl = _hl_cua_diem(cur, chuyen_id, [diem_don_moi, diem_tra_moi])
            if diem_don_moi not in hl or diem_tra_moi not in hl or hl[diem_don_moi] >= hl[diem_tra_moi]:
                raise GiaTriLoi("Điểm đón/trả không hợp lệ với lộ trình chuyến")

            cur.execute(
                f"""SELECT v.ma_ve FROM ve v
                    JOIN chuyen_xe c ON c.id = v.chuyen_id
                    JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                    JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                    WHERE v.chuyen_id = %(chuyen)s AND v.so_ghe = %(ghe)s AND v.id <> %(ve)s AND {_DANG_CHIEM_GHE}
                      AND (CASE WHEN c.chieu = 'xuoi' THEN a.thu_tu ELSE -a.thu_tu END) < %(tra)s
                      AND %(don)s < (CASE WHEN c.chieu = 'xuoi' THEN b.thu_tu ELSE -b.thu_tu END)
                    FOR UPDATE OF v""",
                {"chuyen": chuyen_id, "ghe": so_ghe, "ve": ve_id, "don": hl[diem_don_moi], "tra": hl[diem_tra_moi]},
            )
            if cur.fetchone():
                raise GiaTriLoi(f"Ghế {so_ghe} đã có khách khác trên đoạn mới, không đổi được")

            cur.execute("UPDATE ve SET diem_don_id = %s, diem_tra_id = %s WHERE id = %s",
                        (diem_don_moi, diem_tra_moi, ve_id))
            cur.execute(
                """INSERT INTO lich_su_doi_diem_ve (ve_id, diem_don_cu_id, diem_tra_cu_id, diem_don_moi_id, diem_tra_moi_id, nhan_vien_id)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (ve_id, don_cu, tra_cu, diem_don_moi, diem_tra_moi, nhan_vien_id),
            )
        conn.commit()
        return {
            "ve_id": ve_id, "so_ghe": so_ghe,
            "diem_don_cu": diem[don_cu]["ten"], "diem_tra_cu": diem[tra_cu]["ten"],
            "diem_don_moi": diem[diem_don_moi]["ten"], "diem_tra_moi": diem[diem_tra_moi]["ten"],
            "doi_van_phong": diem_don_moi != don_cu,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
