"""Raw SQL cho trang Thống kê của nhân viên quầy vé (NGHIEP_VU.md mục 8.4) — 3 tab: Tổng quan, Thu tiền & đối soát, Bán vé.

Mọi hàm nhận `p = {"tu": date, "den": date, "vp": str, "nv": str | None}`: khoảng NGÀY theo giờ Việt Nam gồm cả hai đầu; `vp` là văn
phòng của nhân viên; `nv` = None → phạm vi "cả văn phòng", có giá trị → phạm vi "của tôi" (chỉ việc nhân viên đó làm).

Quy ước (chốt 08/12/2026):
- TIỀN QUẦY = tiền quầy thực thu (tiền mặt / chuyển khoản vào tài khoản nhà xe), ghi theo NGÀY THU (`gio_thanh_toan`) và VĂN PHÒNG
  ĐÃ THU (`ve.van_phong_thu_id`), kể cả vé sau đó bị hủy (tiền đã vào két; hoàn tiền do kế toán chuyển riêng). Phạm vi "của tôi" =
  khoản do chính mình thu (`nhan_vien_thu_id`). Vé khách trả online qua cổng (VNPay) không qua két — chỉ ghi riêng để tham khảo.
- BÁN VÉ tính theo NGÀY ĐẶT (`ngay_tao`) trên các vé đã chốt (không tính vé khách đang thao tác dở trên web). Phạm vi văn phòng = vé
  đón tại văn phòng (mọi kênh); "của tôi" = vé mình tiếp nhận (`nhan_vien_ban_id`), kể cả đặt hộ văn phòng khác.
"""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from app.db import get_connection, release_connection
from app.repositories.quay_ve_repository import VE_DA_CHOT

VN = "Asia/Ho_Chi_Minh"
VE_DA_BAN = ("(v.trang_thai IN ('da_thanh_toan', 'da_len_xe', 'da_xuong_xe') "
             "OR (v.trang_thai = 'khong_den' AND v.gio_thanh_toan IS NOT NULL))")
VE_CON_CHO = ("(v.trang_thai = 'giu_cho' AND (v.han_giu_cho_den IS NULL OR v.han_giu_cho_den > now()) "
              "AND c.trang_thai NOT IN ('hoan_thanh', 'da_huy'))")
# Tiền do quầy thu trong phạm vi đang xem
PHAM_VI_THU = ("v.van_phong_thu_id IS NOT NULL AND (CASE WHEN %(nv)s::uuid IS NULL THEN v.van_phong_thu_id = %(vp)s::uuid "
               "ELSE v.nhan_vien_thu_id = %(nv)s::uuid END)")
# Vé bán trong phạm vi đang xem
PHAM_VI_BAN = ("(CASE WHEN %(nv)s::uuid IS NULL THEN v.diem_don_id = %(vp)s::uuid "
               "ELSE v.nhan_vien_ban_id = %(nv)s::uuid END)")
# Giờ xe đón tại điểm đón của vé (giờ khởi hành + thời gian tới điểm đó theo chiều chạy)
GIO_DON = ("(c.gio_khoi_hanh + make_interval(mins => CASE WHEN c.chieu = 'xuoi' THEN a.thoi_gian_du_kien_phut "
           "ELSE tong.tong_phut - a.thoi_gian_du_kien_phut END))")
TONG_PHUT = ("(SELECT tuyen_id, MAX(thoi_gian_du_kien_phut) AS tong_phut, MAX(thu_tu) AS thu_tu_cuoi, MIN(thu_tu) AS thu_tu_dau "
             "FROM tuyen_diem_don_tra GROUP BY tuyen_id) tong")
# Khung "sắp tới" của tab Tổng quan: từ 0h hôm nay tới hết hôm nay, hoặc tới 12 giờ tới nếu muộn hơn (ca tối thấy chuyến rạng sáng)
GIO_TOI = 12
HET_KHUNG = (f"GREATEST(((now() AT TIME ZONE '{VN}')::date + 1)::timestamp AT TIME ZONE '{VN}', "
             f"now() + interval '{GIO_TOI} hours')")
DAU_HOM_NAY = f"((now() AT TIME ZONE '{VN}')::date::timestamp AT TIME ZONE '{VN}')"
DON_VI_CHUOI = {
    "gio": ("hour", "1 hour", "%Y-%m-%dT%H:00"),
    "ngay": ("day", "1 day", "%Y-%m-%d"),
    "thang": ("month", "1 month", "%Y-%m-01"),
}


def _khoang(cot: str) -> str:
    """`cot` (timestamptz) nằm trong [0h ngày tu, 0h ngày sau den) giờ Việt Nam."""
    return (f"({cot} >= %(tu)s::date::timestamp AT TIME ZONE '{VN}' "
            f"AND {cot} < (%(den)s::date + 1)::timestamp AT TIME ZONE '{VN}')")


def _chuan(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, UUID):
        return str(v)
    return v


def _rows(cur) -> list[dict]:
    cot = [d[0] for d in cur.description]
    return [{k: _chuan(v) for k, v in zip(cot, r)} for r in cur.fetchall()]


def _mot(cur) -> dict:
    ds = _rows(cur)
    return ds[0] if ds else {}


def _chay(ham):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            return ham(cur)
    finally:
        release_connection(conn)


def _moc_sql(don_vi: str) -> tuple[str, str]:
    trunc, buoc, dinh_dang = DON_VI_CHUOI[don_vi]
    sql = (f"moc AS (SELECT generate_series(date_trunc('{trunc}', %(tu)s::date::timestamp), "
           f"date_trunc('{trunc}', (%(den)s::date + 1)::timestamp - interval '1 second'), interval '{buoc}') AS m)")
    return sql, dinh_dang


def _gan_nhan_moc(rows: list[dict], dinh_dang: str) -> list[dict]:
    for r in rows:
        m = r["moc"]
        r["moc"] = m.strftime(dinh_dang) if isinstance(m, (datetime, date)) else str(m)
    return rows


# Một "lượt thu" = 1 lần bấm thu tiền cho 1 mã đặt chỗ (mọi vé của lượt ghi cùng giây, cùng người thu, cùng phương thức)
_LUOT_THU = "(v.ma_dat_cho, v.nhan_vien_thu_id, v.phuong_thuc_thanh_toan, date_trunc('second', v.gio_thanh_toan))"
_COT_THU = f"""count(DISTINCT {_LUOT_THU})::int AS so_luot, count(*)::int AS so_ve,
    COALESCE(sum(v.gia) FILTER (WHERE v.phuong_thuc_thanh_toan = 'tien_mat'), 0)::bigint AS tien_mat,
    COALESCE(sum(v.gia) FILTER (WHERE v.phuong_thuc_thanh_toan = 'chuyen_khoan'), 0)::bigint AS chuyen_khoan,
    COALESCE(sum(v.gia), 0)::bigint AS tong"""


# =====================================================================================================================
# Thu tiền & đối soát
# =====================================================================================================================
def tong_thu(p: dict) -> dict:
    """Tiền quầy thu trong kỳ + phần khách tự trả online (vé đón tại văn phòng, chỉ phạm vi văn phòng) để tham khảo."""
    def ham(cur):
        cur.execute(f"SELECT {_COT_THU} FROM ve v WHERE {PHAM_VI_THU} AND {_khoang('v.gio_thanh_toan')}", p)
        kq = _mot(cur)
        cur.execute(
            f"""SELECT count(*)::int AS so_ve, COALESCE(sum(v.gia), 0)::bigint AS so_tien FROM ve v
                WHERE %(nv)s::uuid IS NULL AND v.diem_don_id = %(vp)s::uuid AND v.van_phong_thu_id IS NULL
                  AND v.gio_thanh_toan IS NOT NULL AND {_khoang('v.gio_thanh_toan')}""",
            p,
        )
        online = _mot(cur)
        return {**kq, "online_so_ve": online["so_ve"], "online_tien": online["so_tien"]}
    return _chay(ham)


def chuoi_thu(p: dict, don_vi: str) -> list[dict]:
    moc, dinh_dang = _moc_sql(don_vi)
    trunc = DON_VI_CHUOI[don_vi][0]

    def ham(cur):
        cur.execute(
            f"""WITH {moc}, thu AS (SELECT v.gio_thanh_toan AS t, v.gia, v.phuong_thuc_thanh_toan AS pt FROM ve v
                                    WHERE {PHAM_VI_THU} AND {_khoang('v.gio_thanh_toan')})
                SELECT moc.m AS moc,
                       COALESCE(sum(thu.gia) FILTER (WHERE thu.pt = 'tien_mat'), 0)::bigint AS tien_mat,
                       COALESCE(sum(thu.gia) FILTER (WHERE thu.pt = 'chuyen_khoan'), 0)::bigint AS chuyen_khoan,
                       count(thu.t)::int AS so_ve
                FROM moc LEFT JOIN thu ON date_trunc('{trunc}', thu.t AT TIME ZONE '{VN}') = moc.m
                GROUP BY moc.m ORDER BY moc.m""",
            p,
        )
        return _gan_nhan_moc(_rows(cur), dinh_dang)
    return _chay(ham)


def thu_theo_nhan_vien(p: dict) -> list[dict]:
    """Bảng chốt ca: mỗi nhân viên đã thu bao nhiêu (theo phương thức)."""
    def ham(cur):
        cur.execute(
            f"""SELECT nv.id AS nhan_vien_id, nv.ma, nv.ho_ten, {_COT_THU}
                FROM ve v JOIN nguoi_dung nv ON nv.id = v.nhan_vien_thu_id
                WHERE {PHAM_VI_THU} AND {_khoang('v.gio_thanh_toan')}
                GROUP BY nv.id, nv.ma, nv.ho_ten ORDER BY tong DESC, nv.ho_ten""",
            p,
        )
        return _rows(cur)
    return _chay(ham)


def khoan_thu(p: dict, trang: int, kich_thuoc_trang: int) -> dict:
    """Từng lượt thu tiền trong kỳ, mới nhất trước (xuất Excel dùng kích thước trang lớn)."""
    q = {**p, "limit": kich_thuoc_trang, "offset": (trang - 1) * kich_thuoc_trang}

    def ham(cur):
        cur.execute(f"SELECT count(DISTINCT {_LUOT_THU})::int AS n FROM ve v WHERE {PHAM_VI_THU} AND {_khoang('v.gio_thanh_toan')}", q)
        tong_so = _mot(cur)["n"]
        cur.execute(
            f"""SELECT v.ma_dat_cho, date_trunc('second', v.gio_thanh_toan) AS thoi_diem, v.phuong_thuc_thanh_toan AS phuong_thuc,
                       nv.ma AS ma_nhan_vien, nv.ho_ten AS nhan_vien,
                       MAX(COALESCE(kh.ho_ten, v.ten_khach_vang_lai, '')) AS ten_khach,
                       MAX(COALESCE(kh.so_dien_thoai, v.sdt_khach_vang_lai, '')) AS sdt_khach,
                       MAX(COALESCE(v.kenh_ban, 'online')) AS kenh_ban,
                       string_agg(DISTINCT c.ma, ', ') AS ma_chuyen,
                       string_agg(v.so_ghe, ', ' ORDER BY v.so_ghe) AS ghe,
                       count(*)::int AS so_ve, sum(v.gia)::bigint AS so_tien
                FROM ve v
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                LEFT JOIN nguoi_dung kh ON kh.id = v.khach_hang_id
                LEFT JOIN nguoi_dung nv ON nv.id = v.nhan_vien_thu_id
                WHERE {PHAM_VI_THU} AND {_khoang('v.gio_thanh_toan')}
                GROUP BY v.ma_dat_cho, date_trunc('second', v.gio_thanh_toan), v.phuong_thuc_thanh_toan, nv.id, nv.ma, nv.ho_ten
                ORDER BY MAX(v.gio_thanh_toan) DESC, v.ma_dat_cho
                LIMIT %(limit)s OFFSET %(offset)s""",
            q,
        )
        return {"tong_so": tong_so, "ds": _rows(cur)}
    return _chay(ham)


# =====================================================================================================================
# Bán vé (theo ngày đặt)
# =====================================================================================================================
_COT_BAN = f"""count(*)::int AS tong_ve, count(DISTINCT v.ma_dat_cho)::int AS so_luot,
    count(*) FILTER (WHERE {VE_DA_BAN})::int AS da_ban,
    COALESCE(sum(v.gia) FILTER (WHERE {VE_DA_BAN}), 0)::bigint AS gia_tri_da_ban,
    count(*) FILTER (WHERE {VE_CON_CHO})::int AS dang_cho,
    count(*) FILTER (WHERE v.trang_thai = 'da_huy')::int AS da_huy,
    count(*) FILTER (WHERE v.trang_thai = 'het_han')::int AS het_han,
    count(*) FILTER (WHERE v.trang_thai = 'khong_den')::int AS khong_den,
    count(*) FILTER (WHERE v.trang_thai = 'khong_den' AND v.gio_thanh_toan IS NULL)::int AS khong_den_chua_tra"""
_TU_VE_BAN = f"FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id WHERE {PHAM_VI_BAN} AND {VE_DA_CHOT} AND {_khoang('v.ngay_tao')}"


def tong_ban(p: dict) -> dict:
    def ham(cur):
        cur.execute(f"SELECT {_COT_BAN} {_TU_VE_BAN}", p)
        return _mot(cur)
    return _chay(ham)


def ban_theo_kenh(p: dict) -> list[dict]:
    def ham(cur):
        cur.execute(f"SELECT COALESCE(v.kenh_ban, 'online') AS kenh, {_COT_BAN} {_TU_VE_BAN} GROUP BY 1", p)
        co = {r["kenh"]: r for r in _rows(cur)}
        rong = {k: 0 for k in ("tong_ve", "so_luot", "da_ban", "gia_tri_da_ban", "dang_cho", "da_huy", "het_han", "khong_den",
                            "khong_den_chua_tra")}
        return [{**rong, **co.get(k, {}), "kenh": k} for k in ("tai_quay", "hotline", "online")]
    return _chay(ham)


def ban_theo_gio(p: dict) -> list[dict]:
    """Số vé đặt theo giờ trong ngày (0–23h) theo kênh — xem giờ cao điểm của quầy."""
    def ham(cur):
        cur.execute(
            f"""WITH gio AS (SELECT generate_series(0, 23) AS h),
                     ve_ban AS (SELECT extract(hour FROM v.ngay_tao AT TIME ZONE '{VN}')::int AS h, COALESCE(v.kenh_ban, 'online') AS kenh
                                {_TU_VE_BAN})
                SELECT gio.h AS gio,
                       count(ve_ban.h) FILTER (WHERE ve_ban.kenh = 'tai_quay')::int AS tai_quay,
                       count(ve_ban.h) FILTER (WHERE ve_ban.kenh = 'hotline')::int AS hotline,
                       count(ve_ban.h) FILTER (WHERE ve_ban.kenh = 'online')::int AS online
                FROM gio LEFT JOIN ve_ban ON ve_ban.h = gio.h GROUP BY gio.h ORDER BY gio.h""",
            p,
        )
        return _rows(cur)
    return _chay(ham)


def ban_theo_tuyen(p: dict) -> list[dict]:
    """Tuyến (theo chiều) bán chạy: số vé đã bán + giá trị."""
    def ham(cur):
        cur.execute(
            f"""SELECT tu.ma, tu.ten, c.chieu,
                       count(*) FILTER (WHERE {VE_DA_BAN})::int AS da_ban,
                       COALESCE(sum(v.gia) FILTER (WHERE {VE_DA_BAN}), 0)::bigint AS gia_tri_da_ban,
                       count(*)::int AS tong_ve
                FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id JOIN tuyen tu ON tu.id = c.tuyen_id
                WHERE {PHAM_VI_BAN} AND {VE_DA_CHOT} AND {_khoang('v.ngay_tao')}
                GROUP BY tu.ma, tu.ten, c.chieu ORDER BY da_ban DESC, tong_ve DESC, tu.ma, c.chieu""",
            p,
        )
        return _rows(cur)
    return _chay(ham)


def ban_theo_nhan_vien(p: dict) -> list[dict]:
    """Vé quầy tiếp nhận (tại quầy + hotline) theo nhân viên văn phòng — mọi điểm đón, có cột vé đặt hộ văn phòng khác."""
    def ham(cur):
        cur.execute(
            f"""SELECT nv.id AS nhan_vien_id, nv.ma, nv.ho_ten, {_COT_BAN},
                       count(*) FILTER (WHERE v.kenh_ban = 'tai_quay')::int AS tai_quay,
                       count(*) FILTER (WHERE v.kenh_ban = 'hotline')::int AS hotline,
                       count(*) FILTER (WHERE v.diem_don_id <> %(vp)s::uuid)::int AS dat_ho_vp_khac
                FROM ve v
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                JOIN nguoi_dung nv ON nv.id = v.nhan_vien_ban_id
                LEFT JOIN ho_so_can_bo_diem hs ON hs.nguoi_dung_id = nv.id
                WHERE v.kenh_ban IS NOT NULL AND {VE_DA_CHOT} AND {_khoang('v.ngay_tao')}
                  AND (CASE WHEN %(nv)s::uuid IS NULL THEN hs.van_phong_id = %(vp)s::uuid ELSE nv.id = %(nv)s::uuid END)
                GROUP BY nv.id, nv.ma, nv.ho_ten ORDER BY gia_tri_da_ban DESC, nv.ho_ten""",
            p,
        )
        return _rows(cur)
    return _chay(ham)


# =====================================================================================================================
# Tổng quan — tình hình hiện tại (không theo kỳ)
# =====================================================================================================================
def tong_dang_cho(p: dict) -> dict:
    """Mọi vé giữ chỗ chưa thu còn hiệu lực trong phạm vi (không giới hạn ngày)."""
    def ham(cur):
        cur.execute(
            f"""SELECT count(DISTINCT v.ma_dat_cho)::int AS so_luot, count(*)::int AS so_ve, COALESCE(sum(v.gia), 0)::bigint AS so_tien
                FROM ve v JOIN chuyen_xe c ON c.id = v.chuyen_id
                WHERE {PHAM_VI_BAN} AND {VE_DA_CHOT} AND {VE_CON_CHO}""",
            p,
        )
        return _mot(cur)
    return _chay(ham)


def cho_thu_hom_nay(p: dict) -> list[dict]:
    """Lượt còn vé chờ thu có giờ đón trước hết khung sắp tới (kể cả đã quá giờ đón mà chuyến chưa kết thúc), sớm nhất trước."""
    def ham(cur):
        cur.execute(
            f"""SELECT v.ma_dat_cho, MIN({GIO_DON}) AS gio_don, count(*)::int AS so_ve, sum(v.gia)::bigint AS so_tien,
                       MAX(COALESCE(kh.ho_ten, v.ten_khach_vang_lai, '')) AS ten_khach,
                       MAX(COALESCE(kh.so_dien_thoai, v.sdt_khach_vang_lai, '')) AS sdt_khach,
                       MAX(COALESCE(v.kenh_ban, 'online')) AS kenh_ban, MAX(nv.ho_ten) AS nhan_vien_ban,
                       MAX(c.ma) AS ma_chuyen, MAX(tu.ten) AS ten_tuyen, MAX(c.chieu) AS chieu,
                       MAX(dd.ten) AS ten_diem_don, bool_or(v.diem_don_id = %(vp)s::uuid) AS tai_van_phong_cua_toi,
                       MAX(c.trang_thai) AS trang_thai_chuyen, bool_or(c.dang_hoan) AS dang_hoan
                FROM ve v
                JOIN chuyen_xe c ON c.id = v.chuyen_id
                JOIN tuyen tu ON tu.id = c.tuyen_id
                JOIN diem_don_tra dd ON dd.id = v.diem_don_id
                JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = v.diem_don_id
                JOIN {TONG_PHUT} ON tong.tuyen_id = c.tuyen_id
                LEFT JOIN nguoi_dung kh ON kh.id = v.khach_hang_id
                LEFT JOIN nguoi_dung nv ON nv.id = v.nhan_vien_ban_id
                WHERE {PHAM_VI_BAN} AND {VE_DA_CHOT} AND {VE_CON_CHO}
                  AND {GIO_DON} < {HET_KHUNG}
                GROUP BY v.ma_dat_cho ORDER BY gio_don, v.ma_dat_cho LIMIT 200""",
            p,
        )
        return _rows(cur)
    return _chay(ham)


def chuyen_hom_nay(p: dict) -> list[dict]:
    """Chuyến có giờ đón tại văn phòng từ 0h hôm nay tới hết khung sắp tới (văn phòng không phải điểm cuối theo chiều chạy)
    + tình hình khách đón ở đây."""
    def ham(cur):
        cur.execute(
            f"""SELECT c.id, c.ma, tu.ma AS ma_tuyen, tu.ten AS ten_tuyen, c.chieu, c.gio_khoi_hanh, {GIO_DON} AS gio_don,
                       c.trang_thai, c.dang_hoan, c.loai_su_co, x.bien_so,
                       COALESCE(k.so_khach, 0) AS so_khach, COALESCE(k.da_thu, 0) AS da_thu, COALESCE(k.chua_thu, 0) AS chua_thu,
                       COALESCE(k.tien_chua_thu, 0) AS tien_chua_thu, COALESCE(k.da_len, 0) AS da_len,
                       COALESCE(k.khong_den, 0) AS khong_den
                FROM chuyen_xe c
                JOIN tuyen tu ON tu.id = c.tuyen_id
                JOIN tuyen_diem_don_tra a ON a.tuyen_id = c.tuyen_id AND a.diem_don_tra_id = %(vp)s::uuid
                JOIN {TONG_PHUT} ON tong.tuyen_id = c.tuyen_id
                LEFT JOIN xe x ON x.id = COALESCE(c.xe_thuc_te_id, c.xe_id)
                LEFT JOIN LATERAL (
                    SELECT count(*) FILTER (WHERE v.trang_thai <> 'giu_cho' OR {VE_CON_CHO})::int AS so_khach,
                           count(*) FILTER (WHERE {VE_DA_BAN})::int AS da_thu,
                           count(*) FILTER (WHERE {VE_CON_CHO})::int AS chua_thu,
                           COALESCE(sum(v.gia) FILTER (WHERE {VE_CON_CHO}), 0)::bigint AS tien_chua_thu,
                           count(*) FILTER (WHERE v.trang_thai IN ('da_len_xe', 'da_xuong_xe'))::int AS da_len,
                           count(*) FILTER (WHERE v.trang_thai = 'khong_den')::int AS khong_den
                    FROM ve v
                    WHERE v.chuyen_id = c.id AND v.diem_don_id = %(vp)s::uuid AND {VE_DA_CHOT}
                      AND v.trang_thai IN ('giu_cho', 'da_thanh_toan', 'da_len_xe', 'da_xuong_xe', 'khong_den')
                ) k ON true
                WHERE (CASE WHEN c.chieu = 'xuoi' THEN a.thu_tu < tong.thu_tu_cuoi ELSE a.thu_tu > tong.thu_tu_dau END)
                  AND {GIO_DON} >= {DAU_HOM_NAY} AND {GIO_DON} < {HET_KHUNG}
                ORDER BY gio_don, c.ma""",
            p,
        )
        return _rows(cur)
    return _chay(ham)
