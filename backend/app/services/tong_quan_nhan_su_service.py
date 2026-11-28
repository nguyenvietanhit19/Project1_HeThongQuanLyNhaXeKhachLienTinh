"""Số liệu cho trang Tổng quan của quản lý nhân sự (NGHIEP_VU.md mục 8.9): quy mô, giấy tờ cần xử lý, biến động
vào làm / nghỉ việc 12 tháng, cơ cấu thâm niên / độ tuổi / hạng bằng lái, tài khoản vận hành và biên chế.

Quy ước:
- "Đang làm" = hồ sơ `dang_lam`; người đã nghỉ việc chỉ tính vào số nghỉ việc và biến động.
- Hạn giấy tờ dùng đúng ngưỡng cảnh báo của UC-49 (`bien_che_service.phan_loai_han`, NGUONG_CANH_BAO_GIAY_TO_NGAY).
- Tài xế bắt buộc có bằng lái (UC-49) → tài xế đang làm thiếu bằng lái là việc cần xử lý. Giấy khám sức khỏe chỉ đếm
  "chưa khai báo" cho tài xế (người cầm lái); phụ xe không bắt buộc nên không tính.
- Thâm niên, tuổi tính tới hôm nay (giờ VN); thiếu ngày thì vào nhóm "Chưa rõ".
"""

import datetime
from zoneinfo import ZoneInfo

from app.config import NGUONG_CANH_BAO_GIAY_TO_NGAY
from app.repositories import tong_quan_nhan_su_repository as repo
from app.services.bien_che_service import phan_loai_han

MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")
SO_THANG_BIEN_DONG = 12
SO_GIAY_TO_HIEN_THI = 10

NHOM_THAM_NIEN = [("Dưới 1 năm", 0, 12), ("1 – 3 năm", 12, 36), ("3 – 5 năm", 36, 60), ("Từ 5 năm", 60, None)]
NHOM_TUOI = [("Dưới 30", 0, 30), ("30 – 39", 30, 40), ("40 – 49", 40, 50), ("Từ 50", 50, None)]


def _hom_nay() -> datetime.date:
    return datetime.datetime.now(MUI_GIO_VN).date()


def _so_thang(tu: datetime.date, den: datetime.date) -> int:
    """Số tháng tròn từ `tu` tới `den` (chưa đủ ngày trong tháng thì chưa tính tháng đó)."""
    return (den.year - tu.year) * 12 + den.month - tu.month - (1 if den.day < tu.day else 0)


def _tuoi(ngay_sinh: datetime.date, hom_nay: datetime.date) -> int:
    return hom_nay.year - ngay_sinh.year - ((hom_nay.month, hom_nay.day) < (ngay_sinh.month, ngay_sinh.day))


def _xep_nhom(gia_tri: int | None, cac_nhom) -> str:
    if gia_tri is None:
        return "Chưa rõ"
    for ten, tu, den in cac_nhom:
        if gia_tri >= tu and (den is None or gia_tri < den):
            return ten
    return cac_nhom[-1][0]


def _cac_thang(hom_nay: datetime.date) -> list[str]:
    """12 tháng gần nhất tính cả tháng này, dạng 'YYYY-MM', cũ → mới."""
    ket_qua = []
    nam, thang = hom_nay.year, hom_nay.month
    for _ in range(SO_THANG_BIEN_DONG):
        ket_qua.append(f"{nam:04d}-{thang:02d}")
        thang -= 1
        if thang == 0:
            nam, thang = nam - 1, 12
    return ket_qua[::-1]


def tong_quan(hom_nay: datetime.date | None = None) -> dict:
    hom_nay = hom_nay or _hom_nay()
    ho_so = repo.ho_so_tom_tat()
    dang_lam = [h for h in ho_so if h["trang_thai"] == "dang_lam"]
    theo_id = {str(h["id"]): h for h in dang_lam}

    # ---------- Giấy tờ ----------
    giay_to_theo_nguoi: dict[str, dict[str, dict]] = {}
    for g in repo.giay_to_tat_ca():
        nid = str(g["nhan_su_van_hanh_id"])
        if nid in theo_id:
            giay_to_theo_nguoi.setdefault(nid, {})[g["loai"]] = g

    can_xu_ly = []
    dem_han = {"het_han": 0, "sap_het_han": 0}
    for nid, cac_loai in giay_to_theo_nguoi.items():
        h = theo_id[nid]
        for loai, g in cac_loai.items():
            tinh_trang = phan_loai_han(g["ngay_het_han"], hom_nay)
            if tinh_trang in dem_han:
                dem_han[tinh_trang] += 1
                can_xu_ly.append({
                    "nhan_su_id": h["id"], "ho_ten": h["ho_ten"], "ma": h["ma"], "chuc_danh": h["chuc_danh"],
                    "loai": loai, "hang": g["hang"], "ngay_het_han": g["ngay_het_han"], "tinh_trang": tinh_trang,
                    "so_ngay_con": (g["ngay_het_han"] - hom_nay).days,
                })
    can_xu_ly.sort(key=lambda x: x["ngay_het_han"])

    tai_xe = [h for h in dang_lam if h["chuc_danh"] == "tai_xe"]
    phu_xe = [h for h in dang_lam if h["chuc_danh"] == "phu_xe"]
    thieu_bang_lai = sum(1 for h in tai_xe if "bang_lai" not in giay_to_theo_nguoi.get(str(h["id"]), {}))
    thieu_kham = sum(1 for h in tai_xe if "giay_kham_suc_khoe" not in giay_to_theo_nguoi.get(str(h["id"]), {}))

    # ---------- Biến động 12 tháng ----------
    thang = _cac_thang(hom_nay)
    bien_dong = {t: {"thang": t, "vao_tai_xe": 0, "vao_phu_xe": 0, "nghi_viec": 0} for t in thang}
    for h in ho_so:
        if h["ngay_vao_lam"] and (k := h["ngay_vao_lam"].strftime("%Y-%m")) in bien_dong:
            bien_dong[k]["vao_tai_xe" if h["chuc_danh"] == "tai_xe" else "vao_phu_xe"] += 1
        if h["trang_thai"] == "da_nghi_viec" and h["ngay_nghi_viec"] and (k := h["ngay_nghi_viec"].strftime("%Y-%m")) in bien_dong:
            bien_dong[k]["nghi_viec"] += 1
    ds_bien_dong = [bien_dong[t] for t in thang]

    # ---------- Cơ cấu ----------
    def chia_nhom(gia_tri_cua, cac_nhom):
        ten_nhom = [n[0] for n in cac_nhom] + ["Chưa rõ"]
        dem = {t: {"nhom": t, "tai_xe": 0, "phu_xe": 0} for t in ten_nhom}
        for h in dang_lam:
            dem[_xep_nhom(gia_tri_cua(h), cac_nhom)][h["chuc_danh"]] += 1
        return [d for d in dem.values() if d["nhom"] != "Chưa rõ" or d["tai_xe"] or d["phu_xe"]]

    tham_nien_thang = [_so_thang(h["ngay_vao_lam"], hom_nay) for h in dang_lam if h["ngay_vao_lam"]]
    tuoi = [_tuoi(h["ngay_sinh"], hom_nay) for h in dang_lam if h["ngay_sinh"]]

    hang_bang_lai: dict[str, int] = {}
    for h in tai_xe:
        bl = giay_to_theo_nguoi.get(str(h["id"]), {}).get("bang_lai")
        ten = (bl["hang"] or "Chưa ghi hạng").strip().upper() if bl else "Chưa có bằng lái"
        hang_bang_lai[ten] = hang_bang_lai.get(ten, 0) + 1

    # ---------- Tài khoản vận hành ----------
    tk = {r["vai_tro"]: r for r in repo.dem_tai_khoan_theo_vai_tro()}
    tai_khoan = [{"vai_tro": v, "hoat_dong": tk.get(v, {}).get("hoat_dong", 0), "bi_khoa": tk.get(v, {}).get("bi_khoa", 0)}
                 for v in repo.VAI_TRO_VAN_HANH]

    nam_truoc = hom_nay - datetime.timedelta(days=365)  # "12 tháng qua" = 365 ngày gần nhất
    return {
        "hom_nay": hom_nay,
        "nguong_canh_bao_ngay": NGUONG_CANH_BAO_GIAY_TO_NGAY,
        "quy_mo": {
            "dang_lam": len(dang_lam), "tai_xe": len(tai_xe), "phu_xe": len(phu_xe),
            "da_nghi_viec": len(ho_so) - len(dang_lam),
            "vao_12_thang": sum(1 for h in ho_so if h["ngay_vao_lam"] and h["ngay_vao_lam"] > nam_truoc),
            "nghi_12_thang": sum(1 for h in ho_so if h["trang_thai"] == "da_nghi_viec" and h["ngay_nghi_viec"] and h["ngay_nghi_viec"] > nam_truoc),
            "tham_nien_tb_thang": round(sum(tham_nien_thang) / len(tham_nien_thang)) if tham_nien_thang else None,
            "tuoi_tb": round(sum(tuoi) / len(tuoi), 1) if tuoi else None,
        },
        "giay_to": {
            "het_han": dem_han["het_han"], "sap_het_han": dem_han["sap_het_han"],
            "tai_xe_thieu_bang_lai": thieu_bang_lai, "tai_xe_thieu_kham_suc_khoe": thieu_kham,
            "tong_can_xu_ly": len(can_xu_ly), "danh_sach": can_xu_ly[:SO_GIAY_TO_HIEN_THI],
        },
        "bien_che": {
            "tai_xe_chua_co_xe": sum(1 for h in tai_xe if not h["co_xe"]),
            "phu_xe_chua_co_xe": sum(1 for h in phu_xe if not h["co_xe"]),
        },
        "phu_xe_chua_co_tai_khoan": sum(1 for h in phu_xe if not h["co_tai_khoan"]),
        "bien_dong": ds_bien_dong,
        "tham_nien": chia_nhom(lambda h: _so_thang(h["ngay_vao_lam"], hom_nay) if h["ngay_vao_lam"] else None,
                               NHOM_THAM_NIEN),
        "do_tuoi": chia_nhom(lambda h: _tuoi(h["ngay_sinh"], hom_nay) if h["ngay_sinh"] else None, NHOM_TUOI),
        "hang_bang_lai": sorted(({"hang": k, "so": v} for k, v in hang_bang_lai.items()), key=lambda x: (-x["so"], x["hang"])),
        "tai_khoan": tai_khoan,
    }
