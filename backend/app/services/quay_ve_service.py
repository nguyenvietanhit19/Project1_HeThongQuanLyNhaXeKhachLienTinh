import datetime
import re
from zoneinfo import ZoneInfo

from app.config import HAN_THANH_TOAN_NGAY_PHUT, VNPAY_CHE_DO, VNPAY_TMN_CODE
from app.repositories import lich_su_hoan_tien_repository as hoan_tien_repo
from app.repositories import quay_ve_repository as repo
from app.repositories import tim_kiem_chuyen_repository as chuyen_repo
from app.repositories import ve_lock_repository as lock_repo
from app.repositories import ve_thanh_toan_repository as thanh_toan_repo
from app.services import dat_ve_service, thanh_toan_service, thong_bao_khach_service as thong_bao, tim_kiem_chuyen_service, vnpay_service
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongTimThay
from app.utils.so_dien_thoai import chuan_hoa_so_dien_thoai

MUI_GIO = ZoneInfo("Asia/Ho_Chi_Minh")


def lay_van_phong(nguoi_dung) -> dict:
    if not nguoi_dung.van_phong_id:
        raise CamTruyCap("Tài khoản chưa được gán văn phòng phụ trách")
    vp = repo.van_phong(nguoi_dung.van_phong_id)
    if not vp:
        raise CamTruyCap("Văn phòng phụ trách không còn hợp lệ")
    return vp


def _diem_don_ban(vp: dict, chuyen_id: str, kenh: str, diem_don_id=None, khu_vuc_di_id=None,
                  khu_vuc_den_id=None) -> dict:
    """Văn phòng đón khách khi bán: tại quầy = văn phòng của nhân viên; hotline = văn phòng bất kỳ trên chuyến
    (thuộc khu vực điểm đi; mặc định văn phòng của mình nếu có, không thì văn phòng đầu tiên theo chiều chạy)."""
    stops = lock_repo.tim_diem_cua_chuyen(str(chuyen_id))
    if kenh != "hotline":
        if diem_don_id and str(diem_don_id) != str(vp["id"]):
            raise CamTruyCap("Bán tại quầy chỉ đón khách tại văn phòng của bạn")
        diem_don_id = vp["id"]
    kv_di = str(khu_vuc_di_id) if khu_vuc_di_id else None
    if not diem_don_id:
        max_den = max((d["hl"] for d in stops if khu_vuc_den_id and d["khu_vuc_id"] == str(khu_vuc_den_id)), default=None)
        ung_vien = [d for d in stops if d["loai"] == "van_phong" and (kv_di is None or d["khu_vuc_id"] == kv_di)
                    and (max_den is None or d["hl"] < max_den)]
        chon = next((d for d in ung_vien if d["diem_id"] == str(vp["id"])), ung_vien[0] if ung_vien else None)
        diem_don_id = chon["diem_id"] if chon else None
    diem = next((d for d in stops if d["diem_id"] == str(diem_don_id)), None)
    if not diem or diem["loai"] != "van_phong":
        raise GiaTriLoi("Điểm đón phải là văn phòng nằm trên chuyến")
    if kv_di and diem["khu_vuc_id"] != kv_di:
        raise GiaTriLoi("Điểm đón không thuộc khu vực điểm đi đã chọn")
    return {**diem, "stops": stops}


def tim_chuyen(nguoi_dung, diem_di_id: str, diem_den_id: str, ngay: datetime.date, kenh: str = "tai_quay") -> list[dict]:
    vp = lay_van_phong(nguoi_dung)
    if kenh != "hotline" and str(diem_di_id) != str(vp["khu_vuc_id"]):
        raise CamTruyCap("Điểm đi phải thuộc khu vực văn phòng của bạn")
    result = tim_kiem_chuyen_service.tim_chuyen(diem_di_id, diem_den_id, ngay)
    # Văn phòng đón của từng chuyến (tại quầy: luôn là văn phòng mình)
    don_cua_chuyen: dict[str, dict] = {}
    for chuyen in result:
        try:
            don_cua_chuyen[str(chuyen["id"])] = _diem_don_ban(vp, str(chuyen["id"]), kenh, None, diem_di_id, diem_den_id)
        except (GiaTriLoi, CamTruyCap):
            continue
    diem_quay: dict[str, dict] = {}
    theo_don: dict[str, list[str]] = {}
    for ma, don in don_cua_chuyen.items():
        theo_don.setdefault(don["diem_id"], []).append(ma)
    for don_id, cac_chuyen in theo_don.items():
        diem_quay.update(repo.thong_tin_chuyen_tai_van_phong(cac_chuyen, don_id, str(diem_den_id)))
    doan_ve: dict[str, list[dict]] = {}
    for ve in chuyen_repo.tim_doan_ve_dang_giu(list(diem_quay)):
        doan_ve.setdefault(str(ve["chuyen_id"]), []).append(ve)
    ket_qua = []
    for chuyen in result:
        ma_chuyen = str(chuyen["id"])
        if ma_chuyen not in diem_quay:
            continue
        diem = diem_quay[ma_chuyen]
        don = don_cua_chuyen[ma_chuyen]
        ghe_bi_giu = tim_kiem_chuyen_service.tinh_ghe_dang_giu(
            doan_ve.get(ma_chuyen, []), diem["hl_don"], diem["hl_tra"]
        )
        ket_qua.append({
            **chuyen,
            "diem_don_id": don["diem_id"], "ten_diem_don": don["ten"],
            "gio_don_du_kien": diem["gio_don_du_kien"],
            "diem_tra_id": diem["diem_tra_id"], "ten_diem_tra": diem["ten_diem_tra"],
            "gio_den_du_kien": diem["gio_den_du_kien"],
            "so_ghe_trong": max(int(chuyen["tong_ghe"]) - len(ghe_bi_giu), 0),
        })
    return ket_qua


def diem_don_hotline(nguoi_dung, chuyen_id: str, diem_di_id: str, diem_den_id: str) -> list[dict]:
    """Hotline: các văn phòng có thể đón khách trên chuyến (thuộc khu vực điểm đi, trước điểm đến)."""
    lay_van_phong(nguoi_dung)
    stops = lock_repo.tim_diem_cua_chuyen(str(chuyen_id))
    max_den = max((d["hl"] for d in stops if d["khu_vuc_id"] == str(diem_den_id)), default=None)
    if max_den is None:
        raise GiaTriLoi("Chuyến không đi tới khu vực điểm đến")
    return [{"diem_id": d["diem_id"], "ten": d["ten"]} for d in stops
            if d["loai"] == "van_phong" and d["khu_vuc_id"] == str(diem_di_id) and d["hl"] < max_den]


def diem_tra(nguoi_dung, chuyen_id: str, diem_den_id: str, kenh: str = "tai_quay", diem_don_id=None) -> list[dict]:
    vp = lay_van_phong(nguoi_dung)
    diem_don = _diem_don_ban(vp, chuyen_id, kenh, diem_don_id)
    return [
        {"diem_id": d["diem_id"], "ten": d["ten"], "loai": d["loai"]}
        for d in diem_don["stops"]
        if d["hl"] > diem_don["hl"] and d["khu_vuc_id"] == str(diem_den_id)
        and d["loai"] in ("van_phong", "diem_dung")
    ]


def so_do_ghe(nguoi_dung, chuyen_id: str, diem_den_id: str, diem_tra_id: str, kenh: str = "tai_quay",
              diem_don_id=None) -> dict:
    vp = lay_van_phong(nguoi_dung)
    origin = _diem_don_ban(vp, chuyen_id, kenh, diem_don_id)
    if not repo.diem_hop_le(chuyen_id, origin["diem_id"], diem_tra_id):
        raise GiaTriLoi("Điểm đón hoặc điểm trả không nằm đúng thứ tự trên chuyến")
    if not repo.diem_tra_thuoc_khu_vuc(diem_tra_id, diem_den_id):
        raise GiaTriLoi("Điểm trả không thuộc khu vực đã chọn")
    detail = tim_kiem_chuyen_service.so_do_ghe_chuyen(chuyen_id, origin["khu_vuc_id"], diem_den_id)
    destination = next((d for d in origin["stops"] if str(d["diem_id"]) == str(diem_tra_id)), None)
    if not destination or origin["hl"] >= destination["hl"]:
        raise GiaTriLoi("Điểm trả không đúng thứ tự trên chuyến")
    occupied = {
        v["so_ghe"]
        for v in chuyen_repo.tim_doan_ve_dang_giu([chuyen_id])
        if int(v["hl_don"]) < int(destination["hl"]) and int(v["hl_tra"]) > int(origin["hl"])
    }
    detail["so_do_ghe"] = [
        {**seat, "trang_thai": "da_co_nguoi" if seat["ma_ghe"] in occupied else "trong"}
        for seat in detail["so_do_ghe"]
    ]
    return detail


def ban_ve(nguoi_dung, du_lieu) -> dict:
    vp = lay_van_phong(nguoi_dung)
    # Tại quầy: khách đón tại văn phòng này. Hotline: văn phòng đón bất kỳ thuộc khu vực điểm đi (nhân viên nhận đặt
    # vẫn được ghi là người bán — nhan_vien_ban_id — để truy xuất).
    if du_lieu.kenh_ban != "hotline" and str(du_lieu.diem_di_id) != str(vp["khu_vuc_id"]):
        raise CamTruyCap("Điểm đi không thuộc khu vực văn phòng của bạn")
    diem_don = _diem_don_ban(vp, str(du_lieu.chuyen_id), du_lieu.kenh_ban, du_lieu.diem_don_id, du_lieu.diem_di_id)
    if not repo.diem_tra_thuoc_khu_vuc(str(du_lieu.diem_tra_id), str(du_lieu.diem_den_id)):
        raise GiaTriLoi("Điểm trả không thuộc khu vực đến đã chọn")
    ghe = dat_ve_service.chuan_hoa_danh_sach_ghe(du_lieu.danh_sach_ghe)
    sdt = chuan_hoa_so_dien_thoai(du_lieu.sdt_khach)
    if not repo.diem_hop_le(str(du_lieu.chuyen_id), diem_don["diem_id"], str(du_lieu.diem_tra_id)):
        raise CamTruyCap("Điểm đón/trả không hợp lệ với chuyến")
    # Bán tại quầy: thu ngay (tiền mặt, hoặc chuyển khoản khách quét mã của nhà xe — nhân viên xác nhận đã nhận).
    # Hotline: chỉ giữ chỗ, khách trả khi đến quầy; nhận đặt hay không do nhân viên quyết định ngoài hệ thống.
    if du_lieu.kenh_ban == "tai_quay" and du_lieu.phuong_thuc not in ("tien_mat", "chuyen_khoan"):
        raise GiaTriLoi("Bán trực tiếp cần thu tiền mặt hoặc chuyển khoản")
    if du_lieu.kenh_ban == "hotline" and du_lieu.phuong_thuc != "thanh_toan_tai_quay":
        raise GiaTriLoi("Đơn hotline chỉ giữ chỗ, khách thanh toán khi đến quầy")
    khach_hang_id = str(du_lieu.khach_hang_id) if du_lieu.khach_hang_id else None
    kh = repo.khach_hang_theo_sdt(sdt)
    if khach_hang_id and (not kh or str(kh["id"]) != khach_hang_id):
        raise GiaTriLoi("Số điện thoại không khớp với hồ sơ khách hàng")
    if kh:
        khach_hang_id = str(kh["id"])
        ten = kh["ho_ten"]
    else:
        khach_cu = repo.khach_vang_lai_theo_sdt(sdt)
        ten = khach_cu["ho_ten"] if khach_cu else " ".join((du_lieu.ten_khach or "").split())
        if len(ten) < 2:
            raise GiaTriLoi("Khách mới cần nhập họ tên ít nhất 2 ký tự")

    detail = tim_kiem_chuyen_service.so_do_ghe_chuyen(
        str(du_lieu.chuyen_id), diem_don["khu_vuc_id"], str(du_lieu.diem_den_id)
    )
    seat_map = {g["ma_ghe"]: int(g["gia"]) for g in detail["so_do_ghe"]}
    if not set(ghe) <= set(seat_map):
        raise GiaTriLoi("Có ghế không thuộc sơ đồ chuyến")
    ma_dat_cho = dat_ve_service.sinh_ma_dat_cho()
    created = lock_repo.tao_ve_quay(
        str(du_lieu.chuyen_id), ghe, diem_don["diem_id"], str(du_lieu.diem_tra_id),
        {s: seat_map[s] for s in ghe}, ma_dat_cho, str(nguoi_dung.id), khach_hang_id, ten, sdt,
        du_lieu.kenh_ban, du_lieu.phuong_thuc,
    )
    return {
        "ma_dat_cho": ma_dat_cho,
        "kenh_ban": du_lieu.kenh_ban,
        "tong_tien": sum(int(x["gia"]) for x in created),
        "ten_khach": created[0].get("ten_khach_vang_lai", ten),
        "ve": created,
        "trang_thai": "da_thanh_toan" if all(v["trang_thai"] == "da_thanh_toan" for v in created) else "giu_cho",
    }


def _duoc_huy_hoan(v: dict) -> bool:
    """UC-41 hủy vé nhận hoàn 100%: chuyến đang hoãn (vé chưa lên xe), hoặc sự cố giữa đường do LỖI NHÀ XE mà xe đã dừng đủ 2 tiếng
    (vé chưa lên xe hoặc khách đang trên xe) — chốt 07/12/2026, NGHIEP_VU.md mục 7."""
    from app.services import su_co_giua_duong_service
    if v["trang_thai_chuyen"] == "gap_su_co":
        return v["trang_thai"] in ("da_thanh_toan", "da_len_xe") and su_co_giua_duong_service.du_gio_hoan(v)
    return v["trang_thai"] == "da_thanh_toan" and bool(v["dang_hoan"])


def _dung_ve(v: dict, luot_co_dat_coc: bool = False, dat_coc_da_thanh_toan: bool = False,
             van_phong_id: str | None = None) -> dict:
    """van_phong_id: văn phòng của nhân viên đang xem. Thu tiền + in vé cứng chỉ tại văn phòng điểm đón (khách phải có
    mặt); hủy giữ chỗ / đổi điểm / hủy nhận hoàn làm được từ bất kỳ quầy nào (hotline)."""
    now = datetime.datetime.now(MUI_GIO)
    gio_don = v["gio_don_du_kien"]
    before_cutoff = dat_ve_service.con_truoc_moc_chot(gio_don, now)
    unpaid_hold = (v["trang_thai"] == "giu_cho" and v["gio_khoi_hanh"] > now
                   and (v.get("han_giu_cho_den") is None or v["han_giu_cho_den"] > now))
    refund_allowed = _duoc_huy_hoan(v)
    # Thu tiền (tiền mặt / chuyển khoản) không phụ thuộc giờ trên lịch (xe trễ / hoãn): chỉ cần vé còn giữ chỗ và
    # chuyến chưa kết thúc — xe rời điểm đón mà khách chưa trả thì phụ xe xác nhận "không đến", vé hết giữ chỗ
    con_thu_duoc = (v["trang_thai"] == "giu_cho" and v.get("trang_thai_chuyen") not in ("hoan_thanh", "da_huy")
                    and (v.get("han_giu_cho_den") is None or v["han_giu_cho_den"] > now))
    tai_van_phong = van_phong_id is None or str(v.get("diem_don_id")) == str(van_phong_id)
    return {
        **v,
        "tai_van_phong_cua_toi": tai_van_phong,
        "co_the_in": v["trang_thai"] == "da_thanh_toan" and tai_van_phong,
        "co_the_thanh_toan": tai_van_phong and con_thu_duoc and (not luot_co_dat_coc or dat_coc_da_thanh_toan)
            and v["loai_hinh_thanh_toan"] == "thanh_toan_tai_quay",
        "co_the_huy_giu_cho": unpaid_hold and before_cutoff and not luot_co_dat_coc
            and v["loai_hinh_thanh_toan"] == "thanh_toan_tai_quay",
        "co_the_huy_hoan_tien": refund_allowed,
        "co_the_doi_diem": (v["trang_thai"] == "da_thanh_toan" or (
            v["trang_thai"] == "giu_cho" and (v.get("han_giu_cho_den") is None or v["han_giu_cho_den"] > now)))
            and v.get("trang_thai_chuyen") == "chua_khoi_hanh",
        "ten_khach": v["ten_khach"] or "Khách vãng lai",
        "gia": int(v["gia"]),
    }


def _dung_danh_sach(tickets: list[dict], van_phong_id: str | None = None) -> list[dict]:
    bookings_with_deposit = {v["ma_dat_cho"] for v in tickets if v.get("la_ve_dat_coc")}
    bookings_unpaid_deposit = {
        v["ma_dat_cho"] for v in tickets
        if v.get("la_ve_dat_coc") and v["trang_thai"] != "da_thanh_toan"
    }
    result = []
    for ticket in tickets:
        has_deposit = ticket["ma_dat_cho"] in bookings_with_deposit
        result.append({
            **_dung_ve(ticket, has_deposit, has_deposit and ticket["ma_dat_cho"] not in bookings_unpaid_deposit,
                       van_phong_id),
            "cho_dat_coc": has_deposit,
        })
    return result


def tra_cuu(nguoi_dung, ma_dat_cho: str | None = None, sdt: str | None = None) -> list[dict]:
    vp = lay_van_phong(nguoi_dung)
    if not ma_dat_cho and not sdt:
        raise GiaTriLoi("Nhập mã đặt chỗ hoặc số điện thoại để tra cứu")
    phone = chuan_hoa_so_dien_thoai(sdt) if sdt else None
    return _dung_danh_sach(repo.tra_cuu(str(vp["id"]), ma_dat_cho, phone), str(vp["id"]))


def danh_sach_luot(nguoi_dung, tu_khoa: str | None = None, loai_ngay: str = "dat", tu_ngay=None, den_ngay=None,
                   trang_thai: str | None = None, kenh: str | None = None, phuong_thuc: str | None = None,
                   trang: int = 1, kich_thuoc_trang: int = 10, pham_vi: str = "van_phong") -> dict:
    """Danh sách lượt vé (mã đặt chỗ), mới đặt nhất trước, có phân trang và bộ lọc. pham_vi = "van_phong": vé đón tại
    văn phòng mình; "tat_ca": mọi văn phòng (nghe hotline không biết khách đón ở đâu)."""
    vp = lay_van_phong(nguoi_dung)
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise GiaTriLoi("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")
    tu_khoa = (tu_khoa or "").strip() or None
    pham_vi_vp = None if pham_vi == "tat_ca" else str(vp["id"])
    kq = repo.danh_sach_luot(pham_vi_vp, tu_khoa, loai_ngay, tu_ngay, den_ngay, trang_thai, kenh, phuong_thuc,
                             trang, kich_thuoc_trang)
    thu_tu = [x["ma_dat_cho"] for x in kq["cac_luot"]]
    theo_luot: dict[str, list[dict]] = {ma: [] for ma in thu_tu}
    for v in _dung_danh_sach(repo.ve_cua_cac_luot(pham_vi_vp, thu_tu), str(vp["id"])):
        theo_luot[v["ma_dat_cho"]].append(v)
    luot = []
    for x in kq["cac_luot"]:
        ves = sorted(theo_luot[x["ma_dat_cho"]], key=lambda v: (str(v["gio_khoi_hanh"]), _khoa_ghe(v["so_ghe"])))
        if not ves:
            continue
        can_thu = [v for v in ves if v["co_the_thanh_toan"]]
        luot.append({
            "ma_dat_cho": x["ma_dat_cho"],
            "dat_luc": x["dat_luc"],
            "kenh_ban": ves[0]["kenh_ban"],
            "ten_khach": ves[0]["ten_khach"],
            "sdt_khach": ves[0]["sdt_khach"],
            "nhan_vien_ban": ves[0].get("nhan_vien_ban"),
            "ma_nhan_vien_ban": ves[0].get("ma_nhan_vien_ban"),
            "so_ve": len(ves),
            "tong_tien": sum(v["gia"] for v in ves),
            "so_ve_can_thu": len(can_thu),
            "tong_can_thu": sum(v["gia"] for v in can_thu),
            "co_the_in": any(v["co_the_in"] for v in ves),
            "co_the_huy_giu_cho": any(v["co_the_huy_giu_cho"] for v in ves),
            "tai_van_phong_cua_toi": all(v["tai_van_phong_cua_toi"] for v in ves),
            "ve": ves,
        })
    return {"tong_so": kq["tong_so"], "trang": trang, "kich_thuoc_trang": kich_thuoc_trang, "pham_vi": pham_vi,
            "van_phong_id": vp["id"], "dem_trang_thai": kq["dem_trang_thai"], "luot": luot}


def _khoa_ghe(so_ghe) -> tuple:
    """Xếp ghế theo số tự nhiên: B2-10 sau B2-9."""
    return tuple(int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(so_ghe or "")))


def tim_khach_hang(sdt: str) -> dict | None:
    phone = chuan_hoa_so_dien_thoai(sdt)
    # Hồ sơ chỉ được dùng để bán vé; không trả email, vai trò hay dữ liệu xác thực.
    kh = repo.khach_hang_theo_sdt(phone)
    if kh:
        return {**kh, "nguon": "tai_khoan"}
    khach_cu = repo.khach_vang_lai_theo_sdt(phone)
    return {"id": None, "ho_ten": khach_cu["ho_ten"], "nguon": "lich_su"} if khach_cu else None


def thu_tien(nguoi_dung, ma_dat_cho: str, phuong_thuc: str) -> dict:
    """Quầy thu các vé trả tại quầy của lượt: tiền mặt, hoặc chuyển khoản khách quét mã của nhà xe (nhân viên xác nhận
    đã nhận, kế toán đối soát với sao kê). Thu được tới khi xe rời điểm đón — không chặn theo giờ trên lịch."""
    vp = lay_van_phong(nguoi_dung)
    if phuong_thuc not in ("tien_mat", "chuyen_khoan"):
        raise GiaTriLoi("Phương thức thanh toán không hợp lệ")
    tickets = repo.tra_cuu(str(vp["id"]), ma_dat_cho=ma_dat_cho)
    held = [v for v in tickets if v["trang_thai"] == "giu_cho"]
    if not held:
        raise GiaTriLoi("Không có vé giữ chỗ chưa thanh toán tại văn phòng này")
    if any(v.get("la_ve_dat_coc") and v["trang_thai"] != "da_thanh_toan" for v in tickets):
        raise GiaTriLoi("Lượt này cần hoàn tất thanh toán đặt cọc qua VNPay trước khi thu tiền phần còn lại")
    if any(v["loai_hinh_thanh_toan"] != "thanh_toan_tai_quay" for v in held):
        raise GiaTriLoi("Lượt này khách đang thanh toán VNPay trực tuyến; quầy không thu được")
    now = datetime.datetime.now(MUI_GIO)
    if any(v.get("han_giu_cho_den") and v["han_giu_cho_den"] <= now for v in held):
        raise GiaTriLoi("Đã hết hạn giữ vé")
    # Không chặn theo giờ trên lịch: xe trễ / hoãn thì khách vẫn trả tiền được; xe đã bỏ khách lại thì vé đã thành "không đến"
    if any(v.get("trang_thai_chuyen") in ("hoan_thanh", "da_huy") for v in held):
        raise GiaTriLoi("Chuyến đã kết thúc hoặc đã hủy, không thu tiền được")
    updated = lock_repo.thanh_toan_ve_quay(ma_dat_cho, str(vp["id"]), str(nguoi_dung.id), phuong_thuc, len(held))
    if updated != len(held):
        raise GiaTriLoi("Một số vé đã thay đổi trạng thái; tải lại danh sách trước khi thu tiền")
    thong_bao.don_nhac_quay_ve(ma_dat_cho)
    return {"ma_dat_cho": ma_dat_cho, "so_ve_da_thanh_toan": updated}


def tao_link_thanh_toan_dat_cho(nguoi_dung, ma_dat_cho: str, frontend_origin: str, ip: str = "127.0.0.1") -> str:
    vp = lay_van_phong(nguoi_dung)
    # Xác thực origin trước khi đổi trạng thái đặt chỗ.
    vnpay_service.kiem_tra_origin_frontend(frontend_origin)
    now = datetime.datetime.now(datetime.timezone.utc)
    giao_dich = thanh_toan_repo.bat_dau_thanh_toan_qr_quay(
        ma_dat_cho, str(vp["id"]), vnpay_service.tao_ma_giao_dich(ma_dat_cho, now), HAN_THANH_TOAN_NGAY_PHUT,
    )
    return vnpay_service.tao_url_thanh_toan(
        ma_dat_cho, giao_dich["tong_tien"], giao_dich["han_thanh_toan"],
        frontend_origin, ip, now, giao_dich["ma_giao_dich"],
        noi_dung=f"Thanh toan luot ve xe {ma_dat_cho}", tra_ve_quay_ve=True,
    )


def xac_nhan_vnpay_sandbox(nguoi_dung, tham_so: dict[str, str]) -> dict:
    """Cho nhân viên chốt giao dịch sandbox từ Return URL đã ký khi IPN/querydr không về máy local."""
    if VNPAY_CHE_DO != "sandbox":
        raise GiaTriLoi("Chức năng xác nhận bằng kết quả trả về chỉ dùng trong VNPay sandbox")
    if not vnpay_service.chu_ky_hop_le(tham_so) or tham_so.get("vnp_TmnCode") != VNPAY_TMN_CODE:
        raise GiaTriLoi("Kết quả VNPay không có chữ ký hợp lệ")
    if tham_so.get("vnp_ResponseCode") != "00" or tham_so.get("vnp_TransactionStatus") != "00":
        raise GiaTriLoi("VNPay chưa xác nhận thanh toán thành công")
    ma_giao_dich = tham_so.get("vnp_TxnRef", "")
    if vnpay_service.la_giao_dich_cua_ve(ma_giao_dich) or not tham_so.get("vnp_TransactionNo"):
        raise GiaTriLoi("Mã giao dịch VNPay không hợp lệ cho lượt bán tại quầy")
    ma_dat_cho = vnpay_service.ma_dat_cho_tu_ma_giao_dich(ma_giao_dich)
    vp = lay_van_phong(nguoi_dung)
    tickets = repo.tra_cuu(str(vp["id"]), ma_dat_cho=ma_dat_cho)
    if not tickets or any(v["kenh_ban"] not in ("tai_quay", "hotline") for v in tickets):
        raise GiaTriLoi("Không tìm thấy lượt đặt chỗ thuộc văn phòng của bạn")
    ve_thanh_toan = [
        v for v in tickets
        if v["loai_hinh_thanh_toan"] == "thanh_toan_ngay" and v["ma_tham_chieu_vnpay"] == ma_giao_dich
    ]
    so_tien_vnpay = tham_so.get("vnp_Amount", "")
    if not ve_thanh_toan or not so_tien_vnpay.isdecimal() or int(so_tien_vnpay) != sum(int(v["gia"]) for v in ve_thanh_toan) * 100:
        raise GiaTriLoi("Số tiền hoặc mã giao dịch không khớp với lượt đặt chỗ")
    ket_qua = thanh_toan_service.xu_ly_ipn(tham_so)
    if ket_qua["RspCode"] not in ("00", "02"):
        raise GiaTriLoi("Chưa thể ghi nhận thanh toán; vui lòng kiểm tra trạng thái lượt đặt chỗ")
    tickets = repo.tra_cuu(str(vp["id"]), ma_dat_cho=ma_dat_cho)
    da_thanh_toan = [v for v in tickets if v["ma_tham_chieu_vnpay"] == ma_giao_dich]
    if len(da_thanh_toan) != len(ve_thanh_toan) or any(v["trang_thai"] != "da_thanh_toan" for v in da_thanh_toan):
        raise GiaTriLoi("Giao dịch chưa được ghi nhận hoặc vé đã hết hạn; cần đối soát VNPay")
    return {"trang_thai": "da_xac_nhan", "ma_dat_cho": ma_dat_cho,
            "so_ve_da_thanh_toan": len(da_thanh_toan),
            "la_dat_coc": any(v["la_ve_dat_coc"] for v in da_thanh_toan)}


def tao_link_thanh_toan(nguoi_dung, ve_id: str, frontend_origin: str, ip: str = "127.0.0.1") -> str:
    vp = lay_van_phong(nguoi_dung)
    v = repo.ve_va_chuyen(ve_id, str(vp["id"]))
    if not v:
        raise KhongTimThay("Không tìm thấy vé thuộc văn phòng này")
    return tao_link_thanh_toan_dat_cho(nguoi_dung, v["ma_dat_cho"], frontend_origin, ip)


def huy_dat_cho(nguoi_dung, ma_dat_cho: str, ve_ids: list[str] | None = None) -> dict:
    """Hủy giữ chỗ tại quầy: nhân viên chọn vé nào trong lượt thì hủy vé đó (bỏ trống = mọi vé giữ chỗ hủy được).
    Vé đã thanh toán trong cùng lượt giữ nguyên."""
    vp = lay_van_phong(nguoi_dung)
    tickets = _dung_danh_sach(repo.tra_cuu(None, ma_dat_cho=ma_dat_cho), str(vp["id"]))
    held = [v for v in tickets if v["trang_thai"] == "giu_cho"]
    if not held:
        raise GiaTriLoi("Lượt này không còn vé giữ chỗ chưa thanh toán")
    if ve_ids:
        wanted = set(ve_ids)
        chosen = [v for v in held if str(v["id"]) in wanted]
        if len(chosen) != len(wanted):
            raise GiaTriLoi("Có vé đã chọn không còn ở trạng thái giữ chỗ của lượt này; vui lòng tải lại")
    else:
        chosen = [v for v in held if v["co_the_huy_giu_cho"]]
        if not chosen:
            raise GiaTriLoi("Không có vé giữ chỗ nào hủy được trong lượt này")
    if any(v["loai_hinh_thanh_toan"] != "thanh_toan_tai_quay" for v in chosen):
        raise GiaTriLoi("Lượt đang thanh toán QR sẽ tự hết hạn; vui lòng chờ kết quả giao dịch")
    now = datetime.datetime.now(MUI_GIO)
    if any(not dat_ve_service.con_truoc_moc_chot(v["gio_don_du_kien"], now) for v in chosen):
        raise GiaTriLoi("Đã qua thời điểm hủy giữ chỗ")
    if any(not v["co_the_huy_giu_cho"] for v in chosen):
        raise GiaTriLoi("Có vé đã chọn không hủy giữ chỗ được")
    count = lock_repo.huy_ve_quay(ma_dat_cho, None, len(chosen), [str(v["id"]) for v in chosen])
    if count != len(chosen):
        raise GiaTriLoi("Trạng thái vé vừa thay đổi; vui lòng tải lại")
    return {"ma_dat_cho": ma_dat_cho, "so_ve_da_huy": count, "ghe_da_huy": [v["so_ghe"] for v in chosen]}


def diem_co_the_doi(nguoi_dung, ve_id: str) -> dict:
    vp = lay_van_phong(nguoi_dung)
    kq = repo.diem_co_the_doi(str(ve_id), None)
    if not kq:
        raise KhongTimThay("Không tìm thấy vé")
    gon = lambda d: {"id": d["id"], "ten": d["ten"], "gio_du_kien": d["gio_du_kien"]}
    return {
        "ve_id": kq["id"], "ma_ve": kq["ma_ve"], "so_ghe": kq["so_ghe"],
        "diem_don_id": kq["diem_don_id"], "diem_tra_id": kq["diem_tra_id"],
        "diem_don": [gon(d) for d in kq["diem_don"]],
        "diem_tra": [gon(d) for d in kq["diem_tra"]],
    }


def doi_diem_ve(nguoi_dung, ve_id: str, diem_don_id: str, diem_tra_id: str) -> dict:
    """Đổi điểm đón / trả cho 1 vé (không đụng vé khác cùng lượt) — cùng khu vực nên giá giữ nguyên."""
    vp = lay_van_phong(nguoi_dung)
    kq = lock_repo.doi_diem_ve(str(ve_id), None, str(nguoi_dung.id), str(diem_don_id), str(diem_tra_id))
    return {**kq, "tai_van_phong_cua_toi": str(diem_don_id) == str(vp["id"])}


def lich_su_doi_diem(nguoi_dung, ve_id: str) -> list[dict]:
    vp = lay_van_phong(nguoi_dung)
    if not repo.ve_va_chuyen(str(ve_id), None):
        raise KhongTimThay("Không tìm thấy vé")
    return repo.lich_su_doi_diem(str(ve_id))


def huy_ve_hoan_tien(nguoi_dung, ve_id: str, ly_do: str | None = None) -> dict:
    vp = lay_van_phong(nguoi_dung)
    v = repo.ve_va_chuyen(ve_id, None)
    if not v:
        raise KhongTimThay("Không tìm thấy vé")
    if not _duoc_huy_hoan(v):
        raise GiaTriLoi("Vé không đủ điều kiện hủy nhận hoàn tiền")
    reason = "loi_nha_xe_giua_duong" if v["trang_thai_chuyen"] == "gap_su_co" else "hoan_truoc_gio_chay"
    refund = hoan_tien_repo.huy_ve_quay_va_tao_hoan_tien(str(v["id"]), reason)
    if (
        refund["trang_thai"] == "cho_xu_ly"
        and v.get("phuong_thuc_thanh_toan") == "chuyen_khoan"
        and v.get("ma_tham_chieu_vnpay")
        and v.get("ma_giao_dich_cong_thanh_toan")
        and vnpay_service.la_giao_dich_cua_ve(v["ma_tham_chieu_vnpay"])
        and VNPAY_CHE_DO == "sandbox"
    ):
        result = vnpay_service.hoan_tien_toan_phan(
            v["ma_tham_chieu_vnpay"], int(v["gia"]), v["ma_giao_dich_cong_thanh_toan"], str(nguoi_dung.id)
        )
        if result and result.get("vnp_ResponseCode") == "00" and result.get("vnp_TransactionStatus") == "00":
            hoan_tien_repo.cap_nhat_da_hoan_tu_dong(str(refund["id"]), str(result.get("vnp_TransactionNo", "")))
            refund["trang_thai"] = "da_hoan_tu_dong"
    message = "Đã hoàn tiền qua VNPay." if refund["trang_thai"] == "da_hoan_tu_dong" else "Yêu cầu hoàn tiền đã được ghi nhận; kế toán sẽ xử lý."
    return {"ma_ve": v["ma_ve"], "trang_thai": "da_huy", "trang_thai_hoan": refund["trang_thai"], "thong_bao": message}


def tra_cuu_hoan_tien(nguoi_dung, ma_dat_cho: str | None = None, sdt: str | None = None) -> list[dict]:
    vp = lay_van_phong(nguoi_dung)
    phone = chuan_hoa_so_dien_thoai(sdt) if sdt else None
    return repo.danh_sach_hoan_tien(str(vp["id"]), ma_dat_cho, phone)
