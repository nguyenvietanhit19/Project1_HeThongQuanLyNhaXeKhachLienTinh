from app.db import get_connection, release_connection


# Vé đã CHỐT mới hiện ở quầy: đã trả tiền / đặt thành công trả tại quầy (hệ thống xóa hạn giữ khi chốt), hoặc vé do
# nhân viên lập (kenh_ban). Vé khách đang thao tác online (giữ ghế, chờ trả VNPay, chờ cọc) còn hạn giữ — kể cả khi đã
# bị hủy / hết hạn giữa chừng (khách bấm ✕, ghế không tích bị nhả, hết 5 phút) — không phải việc của quầy.
VE_DA_CHOT = "(v.han_giu_cho_den IS NULL OR v.kenh_ban IS NOT NULL)"


def _rows(cur, rows=None):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in (rows if rows is not None else cur.fetchall())]


def van_phong(van_phong_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT d.id, d.ten, d.dia_chi, d.khu_vuc_id, kv.ten AS ten_khu_vuc
                   FROM diem_don_tra d JOIN khu_vuc kv ON kv.id = d.khu_vuc_id
                   WHERE d.id = %s AND d.loai = 'van_phong'""",
                (van_phong_id,),
            )
            rows = _rows(cur)
            return rows[0] if rows else None
    finally:
        release_connection(conn)


def khu_vuc_co_van_phong(van_phong_id: str) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DISTINCT kv.id, kv.ten, kv.tinh_thanh
                   FROM khu_vuc kv
                   JOIN diem_don_tra d ON d.khu_vuc_id = kv.id AND d.loai = 'van_phong'
                   JOIN tuyen_diem_don_tra td ON td.diem_don_tra_id = d.id
                   WHERE EXISTS (
                       SELECT 1 FROM tuyen_diem_don_tra mytd
                       WHERE mytd.tuyen_id = td.tuyen_id AND mytd.diem_don_tra_id = %s
                   )
                   ORDER BY kv.tinh_thanh, kv.ten""",
                (van_phong_id,),
            )
            return _rows(cur)
    finally:
        release_connection(conn)


def khu_vuc_tat_ca_van_phong() -> list[dict]:
    """Hotline: mọi khu vực có văn phòng nằm trên ít nhất 1 tuyến (điểm đi / điểm đến bất kỳ)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DISTINCT kv.id, kv.ten, kv.tinh_thanh
                   FROM khu_vuc kv
                   JOIN diem_don_tra d ON d.khu_vuc_id = kv.id AND d.loai = 'van_phong'
                   JOIN tuyen_diem_don_tra td ON td.diem_don_tra_id = d.id
                   ORDER BY kv.tinh_thanh, kv.ten"""
            )
            return _rows(cur)
    finally:
        release_connection(conn)


def chuyen_co_van_phong(chuyen_id: str, van_phong_id: str) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT 1 FROM chuyen_xe c
                   JOIN tuyen_diem_don_tra td ON td.tuyen_id = c.tuyen_id
                   WHERE c.id = %s AND td.diem_don_tra_id = %s""",
                (chuyen_id, van_phong_id),
            )
            return cur.fetchone() is not None
    finally:
        release_connection(conn)


def thong_tin_chuyen_tai_van_phong(chuyen_ids: list[str], van_phong_id: str, khu_vuc_den_id: str) -> dict[str, dict]:
    """Điểm đón của quầy và điểm trả cuối cùng hợp lệ cho từng chuyến."""
    if not chuyen_ids:
        return {}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.id::text AS chuyen_id,
                       CASE WHEN c.chieu = 'xuoi' THEN don.thu_tu ELSE -don.thu_tu END AS hl_don,
                       tra.hl_tra,
                       tra.diem_tra_id, tra.ten_diem_tra,
                       c.gio_khoi_hanh + make_interval(mins =>
                           CASE WHEN c.chieu = 'xuoi' THEN don.thoi_gian_du_kien_phut
                                ELSE tong.tong_phut - don.thoi_gian_du_kien_phut END) AS gio_don_du_kien,
                       c.gio_khoi_hanh + make_interval(mins => tra.phut_tra) AS gio_den_du_kien
                FROM chuyen_xe c
                JOIN tuyen_diem_don_tra don ON don.tuyen_id = c.tuyen_id AND don.diem_don_tra_id = %s
                JOIN (SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut
                      FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong ON tong.tuyen_id = c.tuyen_id
                JOIN LATERAL (
                    SELECT d.id AS diem_tra_id, d.ten AS ten_diem_tra,
                           CASE WHEN c.chieu = 'xuoi' THEN dt.thu_tu ELSE -dt.thu_tu END AS hl_tra,
                           CASE WHEN c.chieu = 'xuoi' THEN dt.thoi_gian_du_kien_phut
                                ELSE tong.tong_phut - dt.thoi_gian_du_kien_phut END AS phut_tra
                    FROM tuyen_diem_don_tra dt
                    JOIN diem_don_tra d ON d.id = dt.diem_don_tra_id
                    WHERE dt.tuyen_id = c.tuyen_id AND d.khu_vuc_id = %s
                      AND d.loai IN ('van_phong', 'diem_dung')
                      AND ((c.chieu = 'xuoi' AND don.thu_tu < dt.thu_tu)
                        OR (c.chieu = 'nguoc' AND don.thu_tu > dt.thu_tu))
                    ORDER BY hl_tra DESC LIMIT 1
                ) tra ON true
                WHERE c.id = ANY(%s::uuid[])
                """,
                (van_phong_id, khu_vuc_den_id, chuyen_ids),
            )
            return {row["chuyen_id"]: row for row in _rows(cur)}
    finally:
        release_connection(conn)


def khach_hang(khach_hang_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, ho_ten, so_dien_thoai FROM nguoi_dung WHERE id = %s AND vai_tro = 'khach_hang' AND dang_hoat_dong",
                (khach_hang_id,),
            )
            rows = _rows(cur)
            return rows[0] if rows else None
    finally:
        release_connection(conn)


def khach_hang_theo_sdt(sdt: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, ho_ten, so_dien_thoai FROM nguoi_dung WHERE vai_tro = 'khach_hang' AND so_dien_thoai = %s AND dang_hoat_dong LIMIT 1",
                (sdt,),
            )
            rows = _rows(cur)
            return rows[0] if rows else None
    finally:
        release_connection(conn)


def khach_vang_lai_theo_sdt(sdt: str) -> dict | None:
    """Lấy tên từ vé đã thanh toán gần nhất, hoặc lượt giữ chỗ gần nhất."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT BTRIM(v.ten_khach_vang_lai) AS ho_ten
                   FROM ve v
                   WHERE v.sdt_khach_vang_lai = %s
                     AND NULLIF(BTRIM(v.ten_khach_vang_lai), '') IS NOT NULL
                   ORDER BY CASE WHEN v.gio_thanh_toan IS NOT NULL THEN 0 ELSE 1 END,
                            v.ngay_tao DESC, v.id DESC
                   LIMIT 1""",
                (sdt,),
            )
            rows = _rows(cur)
            return rows[0] if rows else None
    finally:
        release_connection(conn)


def diem_hop_le(chuyen_id: str, van_phong_id: str, diem_tra_id: str) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT 1
                   FROM chuyen_xe c
                   JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = %s
                   JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = %s
                   JOIN diem_don_tra d ON d.id = b.diem_don_tra_id
                   WHERE c.id = %s AND d.loai IN ('van_phong', 'diem_dung')
                     AND ((c.chieu = 'xuoi' AND a.thu_tu < b.thu_tu)
                       OR (c.chieu = 'nguoc' AND a.thu_tu > b.thu_tu))""",
                (van_phong_id, diem_tra_id, chuyen_id),
            )
            return cur.fetchone() is not None
    finally:
        release_connection(conn)


def diem_tra_thuoc_khu_vuc(diem_tra_id: str, khu_vuc_id: str) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM diem_don_tra WHERE id = %s AND khu_vuc_id = %s", (diem_tra_id, khu_vuc_id))
            return cur.fetchone() is not None
    finally:
        release_connection(conn)


# Phần SELECT ... FROM ... JOIN dùng chung cho tra cứu theo mã / SĐT và danh sách lượt vé.
_CHON_VE_QUAY = """SELECT v.id, v.ma_ve, v.ma_dat_cho, v.diem_don_id, v.so_ghe, v.gia, v.trang_thai, v.gio_huy,
                          v.ngay_tao, v.gio_thanh_toan,
                          v.phuong_thuc_thanh_toan, v.loai_hinh_thanh_toan, v.la_ve_dat_coc,
                          v.han_giu_cho_den, v.kenh_ban,
                          v.ma_tham_chieu_vnpay, v.ma_giao_dich_cong_thanh_toan,
                          COALESCE(nd.ho_ten, v.ten_khach_vang_lai, '') AS ten_khach,
                          COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai, '') AS sdt_khach,
                          nv.ho_ten AS nhan_vien_ban, nv.ma AS ma_nhan_vien_ban,
                          nv_thu.ho_ten AS nhan_vien_thu, nv_thu.ma AS ma_nhan_vien_thu,
                          vp_ban.ten AS van_phong_nhan_vien_ban,
                          c.id AS chuyen_id, c.ma AS ma_chuyen, c.gio_khoi_hanh,
                          c.trang_thai AS trang_thai_chuyen, c.dang_hoan, c.loai_su_co, c.gio_bat_dau_su_co,
                          c.chieu, tu.ma AS ma_tuyen,
                          tu.ten AS ten_tuyen, lx.ten AS ten_loai_xe, x.bien_so,
                          dd.ten AS ten_diem_don, dt.ten AS ten_diem_tra,
                          c.gio_khoi_hanh + make_interval(mins =>
                              CASE WHEN c.chieu = 'xuoi' THEN a.thoi_gian_du_kien_phut
                                   ELSE tong.tong_phut - a.thoi_gian_du_kien_phut END) AS gio_don_du_kien,
                          c.gio_khoi_hanh + make_interval(mins =>
                              CASE WHEN c.chieu = 'xuoi' THEN b.thoi_gian_du_kien_phut
                                   ELSE tong.tong_phut - b.thoi_gian_du_kien_phut END) AS gio_den_du_kien,
                          ht.id AS hoan_tien_id, ht.so_tien AS so_tien_hoan,
                          ht.ly_do AS ly_do_hoan, ht.trang_thai AS trang_thai_hoan,
                          ht.thoi_gian_xac_dinh, ht.thoi_gian_hoan_xong
                   FROM ve v
                   LEFT JOIN nguoi_dung nd ON nd.id = v.khach_hang_id
                   LEFT JOIN nguoi_dung nv ON nv.id = v.nhan_vien_ban_id
                   LEFT JOIN nguoi_dung nv_thu ON nv_thu.id = v.nhan_vien_thu_id
                   LEFT JOIN ho_so_can_bo_diem hs_ban ON hs_ban.nguoi_dung_id = nv.id
                   LEFT JOIN diem_don_tra vp_ban ON vp_ban.id = hs_ban.van_phong_id
                   JOIN chuyen_xe c ON c.id = v.chuyen_id
                   JOIN tuyen tu ON tu.id = c.tuyen_id
                   JOIN loai_xe lx ON lx.id = c.loai_xe_id
                   LEFT JOIN xe x ON x.id = COALESCE(c.xe_thuc_te_id, c.xe_id)
                   JOIN diem_don_tra dd ON dd.id = v.diem_don_id
                   JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
                   JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                   JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                   JOIN (SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut
                         FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong ON tong.tuyen_id = c.tuyen_id
                   LEFT JOIN lich_su_hoan_tien ht ON ht.ve_id = v.id
"""


def tra_cuu(van_phong_id: str | None, ma_dat_cho: str | None = None, sdt: str | None = None) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                _CHON_VE_QUAY + f"""                   WHERE (%s::uuid IS NULL OR v.diem_don_id = %s::uuid) AND {VE_DA_CHOT}
                     AND (%s IS NULL OR v.ma_dat_cho = %s)
                     AND (%s IS NULL OR COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai) = %s)
                   ORDER BY v.ngay_tao DESC, v.so_ghe
                   LIMIT 100""",
                (van_phong_id, van_phong_id, ma_dat_cho, ma_dat_cho, sdt, sdt),
            )
            return _rows(cur)
    finally:
        release_connection(conn)


def ve_cua_cac_luot(van_phong_id: str | None, cac_ma_dat_cho: list[str]) -> list[dict]:
    """Mọi vé đã chốt (đón tại văn phòng) của các mã đặt chỗ cho trước."""
    if not cac_ma_dat_cho:
        return []
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                _CHON_VE_QUAY + f"""                   WHERE (%s::uuid IS NULL OR v.diem_don_id = %s::uuid) AND {VE_DA_CHOT} AND v.ma_dat_cho = ANY(%s)
                   ORDER BY v.ngay_tao DESC, v.so_ghe""",
                (van_phong_id, van_phong_id, list(cac_ma_dat_cho)),
            )
            return _rows(cur)
    finally:
        release_connection(conn)


# Bỏ dấu tiếng Việt trong SQL (DB không có extension unaccent) để tìm tên gõ không dấu.
_CO_DAU = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
_KHONG_DAU = "a" * 17 + "e" * 11 + "i" * 5 + "o" * 17 + "u" * 11 + "y" * 5 + "d"
assert len(_CO_DAU) == len(_KHONG_DAU)


def bo_dau(chuoi: str) -> str:
    return chuoi.lower().translate(str.maketrans(_CO_DAU, _KHONG_DAU))


TRANG_THAI_LUOT = {
    "cho_thanh_toan": "co_cho",
    "da_thanh_toan": "co_da_tt",
    "da_di": "co_da_di",
    "khong_den": "co_khong_den",
    "da_huy": "co_huy",
    "het_han": "co_het_han",
}


def danh_sach_luot(van_phong_id: str | None, tu_khoa: str | None, loai_ngay: str, tu_ngay, den_ngay,
                   trang_thai: str | None, kenh: str | None, phuong_thuc: str | None,
                   trang: int, kich_thuoc_trang: int) -> dict:
    """Lượt vé (mã đặt chỗ) đón tại văn phòng, mới đặt nhất trước. Lọc theo lượt: lượt khớp nếu có ít nhất 1 vé khớp
    điều kiện (tìm theo tên / SĐT / mã đặt chỗ / mã vé / mã chuyến, ngày đặt hoặc ngày khởi hành, kênh, phương thức). Trả kèm số
    lượt theo từng trạng thái (cùng bộ lọc, chưa lọc trạng thái) để làm các tab."""
    p = {"vp": van_phong_id, "tu": tu_ngay, "den": den_ngay, "limit": kich_thuoc_trang,
         "offset": (trang - 1) * kich_thuoc_trang}
    dk_ve = []
    if tu_khoa:
        p["kw_ma"] = f"%{tu_khoa.upper()}%"
        p["kw_ten"] = f"%{bo_dau(tu_khoa)}%"
        so = "".join(ch for ch in tu_khoa if ch.isdigit())
        p["kw_sdt"] = f"%{so}%" if len(so) >= 3 else None
        dk_ve.append("(UPPER(v.ma_dat_cho) LIKE %(kw_ma)s OR UPPER(v.ma_ve) LIKE %(kw_ma)s OR UPPER(c.ma) LIKE %(kw_ma)s"
                     f" OR translate(lower(COALESCE(nd.ho_ten, v.ten_khach_vang_lai, '')), '{_CO_DAU}', '{_KHONG_DAU}') LIKE %(kw_ten)s"
                     " OR (%(kw_sdt)s IS NOT NULL AND COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai, '') LIKE %(kw_sdt)s))")
    cot_ngay = "c.gio_khoi_hanh" if loai_ngay == "khoi_hanh" else "v.ngay_tao"
    if tu_ngay:
        dk_ve.append(f"({cot_ngay} AT TIME ZONE 'Asia/Ho_Chi_Minh')::date >= %(tu)s")
    if den_ngay:
        dk_ve.append(f"({cot_ngay} AT TIME ZONE 'Asia/Ho_Chi_Minh')::date <= %(den)s")
    if kenh == "online":
        dk_ve.append("v.kenh_ban IS NULL")
    elif kenh in ("tai_quay", "hotline"):
        p["kenh"] = kenh
        dk_ve.append("v.kenh_ban = %(kenh)s")
    if phuong_thuc == "tien_mat":
        dk_ve.append("v.phuong_thuc_thanh_toan = 'tien_mat'")
    elif phuong_thuc == "chuyen_khoan":
        dk_ve.append("v.phuong_thuc_thanh_toan = 'chuyen_khoan' AND v.ma_giao_dich_cong_thanh_toan IS NULL")
    elif phuong_thuc == "vnpay":
        dk_ve.append("v.ma_giao_dich_cong_thanh_toan IS NOT NULL")
    khop = " AND ".join(dk_ve) or "true"
    cte = f"""WITH luot AS (
                SELECT v.ma_dat_cho, MIN(v.ngay_tao) AS dat_luc,
                       bool_or({khop}) AS khop,
                       bool_or(v.trang_thai = 'giu_cho') AS co_cho,
                       bool_or(v.trang_thai = 'da_thanh_toan') AS co_da_tt,
                       bool_or(v.trang_thai IN ('da_len_xe', 'da_xuong_xe')) AS co_da_di,
                       bool_or(v.trang_thai = 'khong_den') AS co_khong_den,
                       bool_or(v.trang_thai = 'da_huy') AS co_huy,
                       bool_or(v.trang_thai = 'het_han') AS co_het_han
                FROM ve v
                LEFT JOIN nguoi_dung nd ON nd.id = v.khach_hang_id
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                WHERE (%(vp)s::uuid IS NULL OR v.diem_don_id = %(vp)s::uuid) AND {VE_DA_CHOT}
                GROUP BY v.ma_dat_cho
             )"""
    cot_trang_thai = TRANG_THAI_LUOT.get(trang_thai or "")
    loc_trang_thai = f" AND {cot_trang_thai}" if cot_trang_thai else ""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                cte + """SELECT COUNT(*)::int AS tat_ca,
                       COUNT(*) FILTER (WHERE co_cho)::int AS cho_thanh_toan,
                       COUNT(*) FILTER (WHERE co_da_tt)::int AS da_thanh_toan,
                       COUNT(*) FILTER (WHERE co_da_di)::int AS da_di,
                       COUNT(*) FILTER (WHERE co_khong_den)::int AS khong_den,
                       COUNT(*) FILTER (WHERE co_huy)::int AS da_huy,
                       COUNT(*) FILTER (WHERE co_het_han)::int AS het_han
                FROM luot WHERE khop""",
                p,
            )
            dem = _rows(cur)[0]
            cur.execute(
                cte + f"""SELECT ma_dat_cho, dat_luc FROM luot WHERE khop{loc_trang_thai}
                ORDER BY dat_luc DESC, ma_dat_cho DESC
                LIMIT %(limit)s OFFSET %(offset)s""",
                p,
            )
            cac_luot = _rows(cur)
    finally:
        release_connection(conn)
    tong_so = dem[trang_thai] if cot_trang_thai else dem["tat_ca"]
    return {"tong_so": tong_so, "dem_trang_thai": dem, "cac_luot": cac_luot}


def cac_luot_tra_tai_quay_sap_chay() -> list[dict]:
    """Các lượt giữ chỗ trả tại quầy trong 2 giờ trước giờ xuất phát, theo nhân viên phụ trách văn phòng."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT nd.id AS nguoi_nhan_id, v.ma_dat_cho, c.ma AS ma_chuyen,
                          c.gio_khoi_hanh,
                          MIN(COALESCE(kh.ho_ten, v.ten_khach_vang_lai, '')) AS ten_khach,
                          MIN(COALESCE(kh.so_dien_thoai, v.sdt_khach_vang_lai, '')) AS sdt_khach,
                          COUNT(*)::int AS so_ve,
                          STRING_AGG(v.so_ghe, ', ' ORDER BY v.so_ghe) AS cac_ghe,
                          SUM(v.gia)::bigint AS tong_tien
                   FROM ve v
                   JOIN chuyen_xe c ON c.id = v.chuyen_id
                   JOIN ho_so_can_bo_diem hs ON hs.van_phong_id = v.diem_don_id
                   JOIN nguoi_dung nd ON nd.id = hs.nguoi_dung_id
                   LEFT JOIN nguoi_dung kh ON kh.id = v.khach_hang_id
                   WHERE nd.vai_tro = 'nhan_vien_quay_ve'
                     AND nd.dang_hoat_dong = true
                     AND (v.kenh_ban IS NULL OR v.kenh_ban = 'hotline')
                     AND v.trang_thai = 'giu_cho'
                     AND v.loai_hinh_thanh_toan = 'thanh_toan_tai_quay'
                     AND v.han_giu_cho_den IS NULL
                     AND c.trang_thai = 'chua_khoi_hanh'
                     AND c.gio_khoi_hanh > now()
                     AND c.gio_khoi_hanh <= now() + interval '2 hours'
                   GROUP BY nd.id, v.ma_dat_cho, c.id, c.ma, c.gio_khoi_hanh
                   ORDER BY c.gio_khoi_hanh, v.ma_dat_cho, nd.id"""
            )
            return _rows(cur)
    finally:
        release_connection(conn)


def danh_sach_hoan_tien(van_phong_id: str, ma_dat_cho: str | None = None, sdt: str | None = None) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT ht.id, ht.ve_id, v.ma_ve, v.ma_dat_cho, ht.so_tien, ht.ly_do,
                          ht.trang_thai, ht.thoi_gian_xac_dinh, ht.thoi_gian_hoan_xong
                   FROM lich_su_hoan_tien ht
                   JOIN ve v ON v.id = ht.ve_id
                   LEFT JOIN nguoi_dung nd ON nd.id = v.khach_hang_id
                   WHERE v.diem_don_id = %s
                     AND (%s IS NULL OR v.ma_dat_cho = %s)
                     AND (%s IS NULL OR COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai) = %s)
                   ORDER BY ht.thoi_gian_xac_dinh DESC LIMIT 100""",
                (van_phong_id, ma_dat_cho, ma_dat_cho, sdt, sdt),
            )
            return _rows(cur)
    finally:
        release_connection(conn)


def ve_va_chuyen(ve_id: str, van_phong_id: str | None) -> dict | None:
    """van_phong_id = None: vé của mọi văn phòng (thao tác từ xa qua hotline)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT v.id, v.ma_ve, v.ma_dat_cho, v.so_ghe, v.gia, v.trang_thai,
                          v.phuong_thuc_thanh_toan, v.han_giu_cho_den, v.gio_thanh_toan,
                          v.ma_tham_chieu_vnpay, v.ma_giao_dich_cong_thanh_toan,
                          COALESCE(nd.ho_ten, v.ten_khach_vang_lai, '') AS ten_khach,
                          COALESCE(nd.so_dien_thoai, v.sdt_khach_vang_lai, '') AS sdt_khach,
                          nv.ho_ten AS nhan_vien_ban, nv.ma AS ma_nhan_vien_ban,
                          vp_ban.ten AS van_phong_nhan_vien_ban,
                          c.ma AS ma_chuyen, c.gio_khoi_hanh, c.trang_thai AS trang_thai_chuyen,
                          c.dang_hoan, c.loai_su_co, c.gio_bat_dau_su_co, tu.ten AS ten_tuyen,
                          lx.ten AS ten_loai_xe, x.bien_so, dd.ten AS ten_diem_don, dt.ten AS ten_diem_tra,
                          c.gio_khoi_hanh + make_interval(mins =>
                              CASE WHEN c.chieu = 'xuoi' THEN a.thoi_gian_du_kien_phut
                                   ELSE tong.tong_phut - a.thoi_gian_du_kien_phut END) AS gio_don_du_kien,
                          c.gio_khoi_hanh + make_interval(mins =>
                              CASE WHEN c.chieu = 'xuoi' THEN b.thoi_gian_du_kien_phut
                                   ELSE tong.tong_phut - b.thoi_gian_du_kien_phut END) AS gio_den_du_kien,
                          ht.id AS hoan_tien_id, ht.so_tien AS so_tien_hoan,
                          ht.ly_do AS ly_do_hoan, ht.trang_thai AS trang_thai_hoan,
                          ht.thoi_gian_xac_dinh, ht.thoi_gian_hoan_xong
                   FROM ve v LEFT JOIN nguoi_dung nd ON nd.id = v.khach_hang_id
                   LEFT JOIN nguoi_dung nv ON nv.id = v.nhan_vien_ban_id
                   LEFT JOIN ho_so_can_bo_diem hs_ban ON hs_ban.nguoi_dung_id = nv.id
                   LEFT JOIN diem_don_tra vp_ban ON vp_ban.id = hs_ban.van_phong_id
                   JOIN chuyen_xe c ON c.id = v.chuyen_id JOIN tuyen tu ON tu.id = c.tuyen_id
                   JOIN loai_xe lx ON lx.id = c.loai_xe_id
                   LEFT JOIN xe x ON x.id = COALESCE(c.xe_thuc_te_id, c.xe_id)
                   JOIN diem_don_tra dd ON dd.id = v.diem_don_id JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
                   JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                   JOIN tuyen_diem_don_tra b ON b.tuyen_id = c.tuyen_id AND b.diem_don_tra_id = v.diem_tra_id
                   JOIN (SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut
                         FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong ON tong.tuyen_id = c.tuyen_id
                   LEFT JOIN lich_su_hoan_tien ht ON ht.ve_id = v.id
                   WHERE v.id = %s AND (%s::uuid IS NULL OR v.diem_don_id = %s::uuid)""",
                (ve_id, van_phong_id, van_phong_id),
            )
            result = _rows(cur)
            return result[0] if result else None
    finally:
        release_connection(conn)


def diem_co_the_doi(ve_id: str, van_phong_id: str | None) -> dict | None:
    """Vé (thuộc văn phòng) + các điểm đón (văn phòng cùng khu vực điểm đón cũ) và điểm trả (cùng khu vực điểm trả cũ)
    trên lộ trình chuyến, theo thứ tự chạy, kèm giờ dự kiến."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT v.id, v.ma_ve, v.so_ghe, v.diem_don_id, v.diem_tra_id, c.id AS chuyen_id, c.chieu,
                          dd.khu_vuc_id AS kv_don, dt.khu_vuc_id AS kv_tra
                   FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id
                   JOIN diem_don_tra dd ON dd.id = v.diem_don_id
                   JOIN diem_don_tra dt ON dt.id = v.diem_tra_id
                   WHERE v.id = %s AND (%s::uuid IS NULL OR v.diem_don_id = %s::uuid)""",
                (ve_id, van_phong_id, van_phong_id),
            )
            rows = _rows(cur)
            if not rows:
                return None
            ve = rows[0]
            cur.execute(
                """SELECT d.id, d.ten, d.loai, d.khu_vuc_id,
                          CASE WHEN c.chieu = 'xuoi' THEN tdt.thu_tu ELSE -tdt.thu_tu END AS hl,
                          c.gio_khoi_hanh + make_interval(mins =>
                              CASE WHEN c.chieu = 'xuoi' THEN tdt.thoi_gian_du_kien_phut
                                   ELSE tong.tong_phut - tdt.thoi_gian_du_kien_phut END) AS gio_du_kien
                   FROM chuyen_xe c
                   JOIN tuyen_diem_don_tra tdt ON tdt.tuyen_id = c.tuyen_id
                   JOIN diem_don_tra d ON d.id = tdt.diem_don_tra_id
                   JOIN (SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut
                         FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong ON tong.tuyen_id = c.tuyen_id
                   WHERE c.id = %s AND d.khu_vuc_id IN (%s, %s)
                   ORDER BY hl""",
                (ve["chuyen_id"], ve["kv_don"], ve["kv_tra"]),
            )
            diem = _rows(cur)
            return {
                **ve,
                "diem_don": [d for d in diem if d["khu_vuc_id"] == ve["kv_don"] and d["loai"] == "van_phong"],
                "diem_tra": [d for d in diem if d["khu_vuc_id"] == ve["kv_tra"]],
            }
    finally:
        release_connection(conn)


def lich_su_doi_diem(ve_id: str) -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT ls.thoi_diem, dd_cu.ten AS diem_don_cu, dt_cu.ten AS diem_tra_cu,
                          dd_moi.ten AS diem_don_moi, dt_moi.ten AS diem_tra_moi,
                          nv.ho_ten AS nhan_vien, nv.ma AS ma_nhan_vien
                   FROM lich_su_doi_diem_ve ls
                   JOIN diem_don_tra dd_cu ON dd_cu.id = ls.diem_don_cu_id
                   JOIN diem_don_tra dt_cu ON dt_cu.id = ls.diem_tra_cu_id
                   JOIN diem_don_tra dd_moi ON dd_moi.id = ls.diem_don_moi_id
                   JOIN diem_don_tra dt_moi ON dt_moi.id = ls.diem_tra_moi_id
                   JOIN nguoi_dung nv ON nv.id = ls.nhan_vien_id
                   WHERE ls.ve_id = %s
                   ORDER BY ls.thoi_diem DESC""",
                (ve_id,),
            )
            return _rows(cur)
    finally:
        release_connection(conn)
