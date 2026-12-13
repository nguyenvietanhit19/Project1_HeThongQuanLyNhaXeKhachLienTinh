"""Trang Hoàn tiền vé của kế toán (UC-22) — chốt 14/12/2026 (Vanh).

- Danh sách khoản hoàn chờ xử lý / đã xử lý, chi tiết kèm mọi cuộc gọi.
- Ghi cuộc gọi: không nghe máy · hẹn gọi lại lúc … · đã lấy được tài khoản (+ ghi chú). Chỉ thêm.
- Chuyển khoản tay theo 3 bước: lưu tài khoản nhận (khách đọc qua điện thoại, sửa được tới khi bắt đầu chuyển) →
  "Bắt đầu chuyển khoản" (ghi ai đang chuyển; người khác thấy tên, chỉ "nhận thay" khi đã hỏi lại) → người đang chuyển
  xác nhận kèm mã giao dịch (hoặc "Thôi, chưa chuyển"). Đang chuyển thì không sửa tài khoản, không thử hoàn qua VNPay. Không báo khách.
- Thử hoàn lại qua VNPay: chỉ khoản khách đã trả qua VNPay (có mã tham chiếu + mã giao dịch của cổng), chế độ sandbox.
  Vé là cả giao dịch → hoàn toàn phần; vé nằm trong giao dịch cả lượt đặt nhiều vé → hoàn một phần đúng giá vé.
"""

import datetime
import logging

from app.config import VNPAY_CHE_DO
from app.repositories import ke_toan_hoan_tien_repository as repo
from app.services import vnpay_service
from app.utils.loi import GiaTriLoi, KhongTimThay, XungDot

logger = logging.getLogger(__name__)

DUONG_DAN_HOAN_TIEN = "/nhan-vien/ke-toan/hoan-tien.html"  # bấm thông báo của kế toán thì mở trang này
KET_QUA_CUOC_GOI = ("khong_nghe_may", "hen_goi_lai", "da_lay_tai_khoan")
TRANG_THAI = ("cho_xu_ly", "da_hoan_tu_dong", "da_hoan_chuyen_khoan_thu_cong")

# Mã phản hồi API hoàn tiền VNPay → câu cho kế toán
LY_DO_VNPAY = {
    "02": "Mã website (TmnCode) không hợp lệ",
    "03": "Dữ liệu gửi sang VNPay sai định dạng",
    "91": "VNPay không tìm thấy giao dịch thanh toán gốc",
    "94": "Đã có yêu cầu hoàn cho giao dịch này, đang chờ VNPay xử lý",
    "95": "Giao dịch gốc không thành công hoặc không còn hoàn được",
    "97": "Sai chữ ký",
    "99": "Lỗi khác từ VNPay",
}


def _bay_gio() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _gio_vn(t: datetime.datetime | None) -> str:
    return t.astimezone(datetime.timezone(datetime.timedelta(hours=7))).strftime("%H:%M %d/%m") if t else ""


def _bo_sung(k: dict, nguoi_id: str | None = None) -> dict:
    """Thêm các cờ cho giao diện: hoàn qua VNPay được không, hoàn một phần hay toàn phần, đã tới giờ hẹn gọi lại chưa,
    có ai đang chuyển khoản không (và có phải người đang xem)."""
    co_giao_dich = bool(k.get("ma_tham_chieu_vnpay") and k.get("ma_giao_dich_cong"))
    dang_chuyen = k.get("dang_chuyen_khoan_boi")
    k["toi_dang_chuyen"] = dang_chuyen is not None and nguoi_id is not None and str(dang_chuyen) == str(nguoi_id)
    k["co_tai_khoan_nhan"] = bool(k.get("so_tai_khoan_nhan"))
    k["co_the_hoan_vnpay"] = (k["trang_thai"] == "cho_xu_ly" and co_giao_dich and VNPAY_CHE_DO == "sandbox"
                              and dang_chuyen is None)
    k["hoan_mot_phan"] = co_giao_dich and int(k["so_tien"]) < int(k.get("tong_tien_giao_dich") or 0)
    hen = k.get("cuoc_goi_hen_luc")
    k["toi_gio_hen"] = k.get("cuoc_goi_ket_qua") == "hen_goi_lai" and hen is not None and hen <= _bay_gio()
    return k


def danh_sach(trang_thai: str, nguoi_id: str | None = None) -> list[dict]:
    if trang_thai not in TRANG_THAI:
        raise GiaTriLoi("Trạng thái không hợp lệ")
    return [_bo_sung(k, nguoi_id) for k in repo.danh_sach(trang_thai)]


def chi_tiet(hoan_tien_id: str, nguoi_id: str | None = None) -> dict:
    k = repo.lay(hoan_tien_id)
    if not k:
        raise KhongTimThay("Không tìm thấy khoản hoàn")
    k = _bo_sung(k, nguoi_id)
    k["cuoc_goi"] = repo.cac_cuoc_goi(hoan_tien_id)
    return k


def _con_cho(hoan_tien_id: str) -> dict:
    k = repo.lay(hoan_tien_id)
    if not k:
        raise KhongTimThay("Không tìm thấy khoản hoàn")
    if k["trang_thai"] != "cho_xu_ly":
        raise XungDot("Khoản hoàn này đã được xử lý xong")
    return k


def ghi_cuoc_goi(hoan_tien_id: str, nguoi_id: str, ket_qua: str, hen_goi_lai_luc: datetime.datetime | None,
                 noi_dung: str | None) -> dict:
    if ket_qua not in KET_QUA_CUOC_GOI:
        raise GiaTriLoi("Kết quả cuộc gọi không hợp lệ")
    noi_dung = (noi_dung or "").strip() or None
    if ket_qua == "hen_goi_lai":
        if not hen_goi_lai_luc:
            raise GiaTriLoi("Chọn giờ hẹn gọi lại")
        if hen_goi_lai_luc.tzinfo is None:
            raise GiaTriLoi("Giờ hẹn gọi lại phải kèm múi giờ")
        if hen_goi_lai_luc <= _bay_gio():
            raise GiaTriLoi("Giờ hẹn gọi lại phải sau thời điểm hiện tại")
    else:
        hen_goi_lai_luc = None
    _con_cho(hoan_tien_id)
    if not repo.them_cuoc_goi(hoan_tien_id, nguoi_id, ket_qua, hen_goi_lai_luc, noi_dung):
        raise XungDot("Khoản hoàn này đã được xử lý xong")
    return chi_tiet(hoan_tien_id, nguoi_id)


def _nguoi_khac_dang_chuyen(k: dict, nguoi_id: str) -> str | None:
    """Câu báo nếu có kế toán KHÁC đang chuyển khoản khoản này, ngược lại None."""
    boi = k.get("dang_chuyen_khoan_boi")
    if boi is None or str(boi) == str(nguoi_id):
        return None
    return f"{k.get('ten_nguoi_dang_chuyen') or 'Kế toán khác'} đang chuyển khoản khoản này (từ {_gio_vn(k.get('dang_chuyen_khoan_luc'))})"


def _loi_sau_khi_khong_khop(hoan_tien_id: str, nguoi_id: str, mac_dinh: str) -> Exception:
    """Câu UPDATE có điều kiện không khớp (có người vừa thao tác) → đọc lại để báo đúng lý do."""
    k = repo.lay(hoan_tien_id)
    if not k:
        return KhongTimThay("Không tìm thấy khoản hoàn")
    if k["trang_thai"] != "cho_xu_ly":
        return XungDot("Khoản hoàn này đã được xử lý xong")
    khac = _nguoi_khac_dang_chuyen(k, nguoi_id)
    return XungDot(khac) if khac else XungDot(mac_dinh)


def luu_tai_khoan(hoan_tien_id: str, nguoi_id: str, so_tai_khoan: str, ten_ngan_hang: str, ten_chu_tai_khoan: str) -> dict:
    """Lưu trước tài khoản nhận (khách đọc qua điện thoại); sửa được tới khi có người bắt đầu chuyển khoản."""
    gia_tri = [" ".join((s or "").split()) for s in (so_tai_khoan, ten_ngan_hang, ten_chu_tai_khoan)]
    if not all(gia_tri):
        raise GiaTriLoi("Nhập đủ số tài khoản, ngân hàng và chủ tài khoản")
    k = _con_cho(hoan_tien_id)
    if k.get("dang_chuyen_khoan_boi") is not None:
        raise XungDot(_nguoi_khac_dang_chuyen(k, nguoi_id) or "Bạn đang chuyển khoản — bấm \"Thôi, chưa chuyển\" trước khi sửa tài khoản")
    if not repo.luu_tai_khoan(hoan_tien_id, nguoi_id, *gia_tri):
        raise _loi_sau_khi_khong_khop(hoan_tien_id, nguoi_id, "Đang có người chuyển khoản, không sửa tài khoản được")
    return chi_tiet(hoan_tien_id, nguoi_id)


def bat_dau_chuyen_khoan(hoan_tien_id: str, nguoi_id: str, nhan_thay: bool = False) -> dict:
    """Đánh dấu mình đang chuyển khoản. Người khác đang chuyển → chặn, trừ khi `nhan_thay` (đã hỏi lại người đó)."""
    k = _con_cho(hoan_tien_id)
    if not k.get("so_tai_khoan_nhan"):
        raise GiaTriLoi("Lưu tài khoản nhận của khách trước khi chuyển khoản")
    khac = _nguoi_khac_dang_chuyen(k, nguoi_id)
    if khac and not nhan_thay:
        raise XungDot(khac)
    if not repo.bat_dau_chuyen_khoan(hoan_tien_id, nguoi_id, nhan_thay):
        raise _loi_sau_khi_khong_khop(hoan_tien_id, nguoi_id, "Không bắt đầu chuyển khoản được, tải lại rồi thử lại")
    return chi_tiet(hoan_tien_id, nguoi_id)


def thoi_chuyen_khoan(hoan_tien_id: str, nguoi_id: str) -> dict:
    """Người đang chuyển bấm "Thôi, chưa chuyển" (chưa chuyển tiền): bỏ dấu đang chuyển."""
    k = _con_cho(hoan_tien_id)
    if k.get("dang_chuyen_khoan_boi") is None:
        return chi_tiet(hoan_tien_id, nguoi_id)
    khac = _nguoi_khac_dang_chuyen(k, nguoi_id)
    if khac:
        raise XungDot(khac)
    if not repo.thoi_chuyen_khoan(hoan_tien_id, nguoi_id):
        raise _loi_sau_khi_khong_khop(hoan_tien_id, nguoi_id, "Bạn không còn là người đang chuyển khoản khoản này")
    return chi_tiet(hoan_tien_id, nguoi_id)


def da_chuyen_khoan(hoan_tien_id: str, nguoi_id: str, ma_giao_dich: str) -> dict:
    """Người đang chuyển xác nhận đã chuyển vào tài khoản đã lưu, kèm mã giao dịch ngân hàng."""
    ma_giao_dich = (ma_giao_dich or "").strip()
    if not ma_giao_dich:
        raise GiaTriLoi("Nhập mã giao dịch chuyển khoản")
    k = _con_cho(hoan_tien_id)
    khac = _nguoi_khac_dang_chuyen(k, nguoi_id)
    if khac:
        raise XungDot(khac)
    if k.get("dang_chuyen_khoan_boi") is None:
        raise GiaTriLoi("Bấm \"Bắt đầu chuyển khoản\" trước khi chuyển tiền cho khách")
    if not repo.danh_dau_da_chuyen_khoan(hoan_tien_id, nguoi_id, ma_giao_dich):
        raise _loi_sau_khi_khong_khop(hoan_tien_id, nguoi_id, "Bạn không còn là người đang chuyển khoản khoản này")
    return chi_tiet(hoan_tien_id, nguoi_id)


def thu_hoan_vnpay(hoan_tien_id: str, nguoi_id: str) -> dict:
    """Gọi API hoàn tiền VNPay. Thành công → `da_hoan_tu_dong`; không được → giữ `cho_xu_ly`, trả lý do để kế toán chuyển khoản tay."""
    k = _bo_sung(_con_cho(hoan_tien_id), nguoi_id)
    if k.get("dang_chuyen_khoan_boi") is not None:
        raise XungDot(f"{k.get('ten_nguoi_dang_chuyen') or 'Kế toán'} đang chuyển khoản tay khoản này, không hoàn qua VNPay được")
    if VNPAY_CHE_DO != "sandbox":
        raise GiaTriLoi("Hệ thống không kết nối VNPay, hãy chuyển khoản thủ công")
    if not (k.get("ma_tham_chieu_vnpay") and k.get("ma_giao_dich_cong")):
        raise GiaTriLoi("Khoản này khách không trả qua VNPay, hãy chuyển khoản thủ công")

    phan_hoi: dict = {}

    def goi_cong() -> str | None:
        kq = vnpay_service.hoan_tien_toan_phan(
            k["ma_tham_chieu_vnpay"], int(k["so_tien"]), k["ma_giao_dich_cong"], str(nguoi_id), mot_phan=k["hoan_mot_phan"]
        )
        phan_hoi["kq"] = kq
        # VNPay đã nhận yêu cầu hoàn (00) là coi như đã hoàn — kể cả còn "đang xử lý" — để kế toán không chuyển khoản thêm
        if kq and kq.get("vnp_ResponseCode") == "00":
            return str(kq.get("vnp_TransactionNo") or "") or "VNPAY"
        return None

    try:
        ket_qua = repo.khoa_va_hoan(hoan_tien_id, nguoi_id, goi_cong)
    except Exception:  # noqa: BLE001
        logger.exception("Hoàn VNPay khoản %s lỗi", hoan_tien_id)
        if phan_hoi.get("kq") and phan_hoi["kq"].get("vnp_ResponseCode") == "00":
            # VNPay đã nhận hoàn nhưng không lưu được — không để kế toán chuyển khoản thêm lần nữa
            raise GiaTriLoi("VNPay đã nhận yêu cầu hoàn nhưng hệ thống chưa lưu được, đừng chuyển khoản thêm — báo quản trị kiểm tra")
        raise GiaTriLoi("Không gọi được VNPay, thử lại sau hoặc chuyển khoản thủ công")
    if ket_qua == "dang_xu_ly":
        raise XungDot("Có người khác đang hoàn khoản này, tải lại sau ít giây")
    if ket_qua == "khong_con_cho":
        raise XungDot("Khoản hoàn này đã được xử lý xong")
    if ket_qua == "dang_chuyen_khoan":
        raise XungDot("Có kế toán vừa bắt đầu chuyển khoản tay khoản này, không hoàn qua VNPay được")
    if ket_qua == "that_bai":
        kq = phan_hoi.get("kq")
        if kq is None:
            ly_do = "Không nhận được phản hồi hợp lệ từ VNPay"
        else:
            ma = str(kq.get("vnp_ResponseCode", ""))
            ly_do = LY_DO_VNPAY.get(ma) or kq.get("vnp_Message") or f"VNPay trả mã {ma}"
        return {"da_hoan": False, "ly_do": ly_do, "khoan": chi_tiet(hoan_tien_id, nguoi_id)}
    return {"da_hoan": True, "ly_do": None, "khoan": chi_tiet(hoan_tien_id, nguoi_id)}


# ---------------------------------------------------------------- lịch sử chi tiền (14/12/2026)
SO_DONG_MAC_DINH = 50
SO_DONG_TOI_DA = 200
SO_DONG_XUAT_TOI_DA = 10000
LOAI_CHI = ("hoan_ve", "khieu_nai")
CACH_CHI = ("vnpay", "chuyen_khoan")
NHAN_LOAI = {"hoan_ve": "Hoàn vé", "khieu_nai": "Bồi thường khiếu nại"}
NHAN_CACH = {"vnpay": "Hoàn qua VNPay", "chuyen_khoan": "Chuyển khoản"}
NHAN_LY_DO = {
    "bat_kha_khang_khong_hoan_thanh": "Hủy chuyến", "loi_nha_xe_giua_duong": "Lỗi nhà xe giữa đường",
    "hoan_truoc_gio_chay": "Chuyến hoãn", "tu_dong_hoan_qua_3_tieng": "Chờ quá 3 tiếng",
    "thanh_toan_khong_ghi_nhan": "Thanh toán không ghi nhận được",
    "thieu_ben_trong": "Thiếu hàng bên trong", "hu_hong_ben_trong": "Hư hỏng bên trong",
}


def _kiem_loc(tu_ngay, den_ngay, loai, cach):
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise GiaTriLoi("Từ ngày không được sau đến ngày")
    if loai and loai not in LOAI_CHI:
        raise GiaTriLoi("Loại không hợp lệ")
    if cach and cach not in CACH_CHI:
        raise GiaTriLoi("Cách chi không hợp lệ")


def _nhan(d: dict) -> dict:
    d["nhan_loai"] = NHAN_LOAI.get(d["loai"], d["loai"])
    d["nhan_cach"] = NHAN_CACH.get(d["cach"], d["cach"])
    d["nhan_ly_do"] = NHAN_LY_DO.get(d["ly_do"], d["ly_do"])
    return d


def lich_su(tu_ngay=None, den_ngay=None, loai=None, cach=None, nguoi_id=None, tim=None,
            trang: int = 1, so_dong: int = SO_DONG_MAC_DINH) -> dict:
    _kiem_loc(tu_ngay, den_ngay, loai, cach)
    so_dong = max(1, min(int(so_dong), SO_DONG_TOI_DA))
    trang = max(1, int(trang))
    kq = repo.lich_su(tu_ngay, den_ngay, loai, cach, nguoi_id, (tim or "").strip() or None, so_dong, (trang - 1) * so_dong)
    kq["items"] = [_nhan(d) for d in kq["items"]]
    kq.update(trang=trang, so_dong=so_dong, so_trang=(kq["tong"] + so_dong - 1) // so_dong)
    return kq


def tuy_chon_loc_lich_su() -> dict:
    return {
        "loai": [{"gia_tri": k, "nhan": v} for k, v in NHAN_LOAI.items()],
        "cach": [{"gia_tri": k, "nhan": v} for k, v in NHAN_CACH.items()],
        "nguoi_xu_ly": [{"gia_tri": "tu_dong", "nhan": "Tự động (hệ thống)"}]
        + [{"gia_tri": n["id"], "nhan": f"{n['ma'] + ' — ' if n.get('ma') else ''}{n['ho_ten']}"} for n in repo.nguoi_da_chi()],
    }


def xuat_csv(tu_ngay=None, den_ngay=None, loai=None, cach=None, nguoi_id=None, tim=None) -> str:
    """File CSV (UTF-8 có BOM để Excel đọc đúng tiếng Việt) theo đúng bộ lọc, tối đa SO_DONG_XUAT_TOI_DA dòng."""
    import csv
    import io

    _kiem_loc(tu_ngay, den_ngay, loai, cach)
    kq = repo.lich_su(tu_ngay, den_ngay, loai, cach, nguoi_id, (tim or "").strip() or None, SO_DONG_XUAT_TOI_DA, 0)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Thời gian", "Loại", "Mã", "Mã đặt chỗ / vận đơn", "Lý do", "Khách / người khiếu nại", "SĐT", "Số tiền",
                "Cách chi", "Mã giao dịch", "Số tài khoản", "Ngân hàng", "Chủ tài khoản", "Người xử lý"])
    for d in kq["items"]:
        d = _nhan(d)
        tg = d["thoi_gian"].astimezone(datetime.timezone(datetime.timedelta(hours=7))).strftime("%d/%m/%Y %H:%M") if d["thoi_gian"] else ""
        w.writerow([tg, d["nhan_loai"], d["ma"], d["ma_phu"], d["nhan_ly_do"], d["ten_khach"] or "", d["sdt_khach"] or "",
                    d["so_tien"], d["nhan_cach"], d["ma_giao_dich"] or "", d["so_tai_khoan"] or "", d["ngan_hang"] or "",
                    d["chu_tai_khoan"] or "", d["ten_nguoi_xu_ly"] or "Tự động"])
    w.writerow([])
    w.writerow(["Tổng", f"{kq['tong']} khoản", "", "", "", "", "", kq["tong_tien"]])
    return "\ufeff" + buf.getvalue()


# ---------------------------------------------------------------- tổng quan (trang chủ kế toán, 14/12/2026)
SO_VIEC_TOI_DA = 8
SO_GAN_DAY = 6
MUI_GIO_VN = datetime.timezone(datetime.timedelta(hours=7))


def tong_quan() -> dict:
    """Việc đang chờ (hoàn vé + biên bản khiếu nại), số đã chi trong tháng (theo ngày), các khoản chi gần nhất."""
    from app.repositories import khieu_nai_repository as khieu_nai_repo

    bay_gio = _bay_gio()
    hom_nay = bay_gio.astimezone(MUI_GIO_VN).date()
    dau_thang = hom_nay.replace(day=1)

    hoan = [_bo_sung(k) for k in repo.danh_sach("cho_xu_ly")]
    kn = khieu_nai_repo.danh_sach("cho_chi")

    def so_ngay(moc):
        return max(0, (bay_gio - moc).days) if moc else 0

    viec = []
    for k in hoan:
        if k["toi_gio_hen"]:
            ghi_chu, muc = "Tới giờ hẹn gọi lại", 0
        elif not k.get("cuoc_goi_ket_qua"):
            ghi_chu, muc = "Chưa gọi khách", 1
        elif k["cuoc_goi_ket_qua"] == "hen_goi_lai":
            continue  # hẹn chưa tới giờ: chưa phải việc cần làm
        else:
            ghi_chu, muc = ("Đã lấy được tài khoản" if k["cuoc_goi_ket_qua"] == "da_lay_tai_khoan" else "Gọi chưa được"), 1
        viec.append({"loai": "hoan_ve", "id": str(k["id"]), "ma": k["ma_ve"], "ten": k.get("ten_khach"), "so_tien": int(k["so_tien"]),
                     "cho_tu": k["thoi_gian_xac_dinh"], "ghi_chu": ghi_chu, "uu_tien": muc,
                     "co_the_hoan_vnpay": k["co_the_hoan_vnpay"]})
    for b in kn:
        viec.append({"loai": "khieu_nai", "id": str(b["id"]), "ma": b["so_bien_ban"], "ten": b.get("ten_chu_tai_khoan"),
                     "so_tien": int(b.get("tien_hoan_cuoc") or 0) + int(b.get("tien_den_bu") or 0),
                     "cho_tu": b["thoi_gian_lap"], "ghi_chu": "Chờ chuyển khoản", "uu_tien": 1, "co_the_hoan_vnpay": False})
    viec.sort(key=lambda v: (v["uu_tien"], v["cho_tu"]))

    tien_kn = [int(b.get("tien_hoan_cuoc") or 0) + int(b.get("tien_den_bu") or 0) for b in kn]
    moc_hoan = [k["thoi_gian_xac_dinh"] for k in hoan]
    moc_kn = [b["thoi_gian_lap"] for b in kn]

    theo_ngay = {}
    for d in repo.chi_theo_ngay(dau_thang, hom_nay):
        theo_ngay.setdefault(d["ngay"], {})[d["nhom"]] = {"so": int(d["so"]), "tien": int(d["tien"])}
    ngay = [dau_thang + datetime.timedelta(days=i) for i in range((hom_nay - dau_thang).days + 1)]
    nhom = ("vnpay", "chuyen_khoan", "khieu_nai")
    tong_thang = {n: {"so": sum(theo_ngay.get(x, {}).get(n, {}).get("so", 0) for x in ngay),
                      "tien": sum(theo_ngay.get(x, {}).get(n, {}).get("tien", 0) for x in ngay)} for n in nhom}

    gan_day = repo.lich_su(None, None, None, None, None, None, SO_GAN_DAY, 0)["items"]
    return {
        "hom_nay": hom_nay,
        "hoan_ve": {
            "so": len(hoan), "tien": sum(int(k["so_tien"]) for k in hoan),
            "toi_gio_hen": sum(1 for k in hoan if k["toi_gio_hen"]),
            "chua_goi": sum(1 for k in hoan if not k.get("cuoc_goi_ket_qua")),
            "hoan_vnpay_duoc": sum(1 for k in hoan if k["co_the_hoan_vnpay"]),
            "cho_lau_nhat_ngay": so_ngay(min(moc_hoan)) if moc_hoan else None,
        },
        "khieu_nai": {"so": len(kn), "tien": sum(tien_kn), "cho_lau_nhat_ngay": so_ngay(min(moc_kn)) if moc_kn else None},
        "thang_nay": {
            "tu_ngay": dau_thang, "tong": tong_thang,
            "theo_ngay": [{"ngay": x, **{n: theo_ngay.get(x, {}).get(n, {}).get("tien", 0) for n in nhom}} for x in ngay],
        },
        "viec_can_lam": viec[:SO_VIEC_TOI_DA], "tong_viec": len(viec),
        "gan_day": [_nhan(d) for d in gan_day],
    }
