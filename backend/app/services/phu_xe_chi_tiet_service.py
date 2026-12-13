"""Phần "xem lại" của phụ xe: tổng quan 1 chuyến (hành khách lên/xuống, hàng hóa, hành trình),
chi tiết 1 đơn hàng (mốc đổi trạng thái) và danh sách chuyến đã chạy.

Chỉ ĐỌC dữ liệu — mọi thao tác ghi (lên/xuống xe, chất/dỡ hàng, báo sự cố) vẫn ở
chuyen_xe_service / ve_service / gui_hang_service. Phụ xe chỉ xem được chuyến của xe mình
(biên chế, NGHIEP_VU.md mục 3.2), kể cả khi chuyến đã hoàn thành/sự cố/hủy.
"""

from app.repositories import chuyen_xe_repository as chuyen_xe_repo
from app.repositories import don_hang_repository as don_hang_repo
from app.repositories import nhan_su_van_hanh_repository as nhan_su_repo
from app.repositories import su_kien_chuyen_repository as su_kien_repo
from app.repositories import ve_repository as ve_repo
from app.repositories import xe_repository as xe_repo
from app.services import chuyen_xe_service, theo_doi_don_service
from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongDuQuyen, KhongTimThay
from app.utils.trang_thai_don import gan_mo_ta_moc, mo_ta_trang_thai


def _so_do_ghe_cua_chuyen(chuyen: dict) -> list[dict]:
    """Sơ đồ ghế (mã ghế + tầng + vị trí) của loại xe chuyến này — để phụ xe nhìn khách theo vị trí ghế."""
    loai_xe_id = chuyen.get("loai_xe_id")
    loai_xe = xe_repo.tim_loai_xe_theo_id(str(loai_xe_id)) if loai_xe_id else None
    so_do = loai_xe["so_do_ghe"] if loai_xe else None
    return [{"ma_ghe": g["ma_ghe"], "tang": g["tang"], "x": g["x"], "y": g["y"]} for g in so_do] if isinstance(so_do, list) else []


def tong_quan_chuyen(chuyen_id: str, nguoi_dung_id: str) -> dict:
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    xe_id_hien_thi = chuyen["xe_thuc_te_id"] or chuyen["xe_id"]
    ten = chuyen_xe_repo.lay_ten_tuyen_va_bien_so(chuyen["tuyen_id"], xe_id_hien_thi)

    return {
        "chuyen": {
            "id": chuyen["id"],
            "ma": chuyen.get("ma"),
            "tuyen_ten": ten["tuyen_ten"],
            "chieu": chuyen["chieu"],
            "bien_so": ten["bien_so"],
            "gio_khoi_hanh": chuyen["gio_khoi_hanh"],
            "gio_xac_nhan_xuat_phat": chuyen.get("gio_xac_nhan_xuat_phat"),
            "gio_hoan_thanh": chuyen.get("gio_hoan_thanh"),
            "trang_thai": chuyen["trang_thai"],
            "dang_hoan": chuyen["dang_hoan"],
            "dang_di_chuyen": bool(chuyen.get("dang_di_chuyen")),
            "gio_roi_diem": chuyen.get("gio_roi_diem"),
            "loai_su_co": chuyen.get("loai_su_co"),
            "ly_do_su_co": chuyen.get("ly_do_su_co"),
            "xe_chay_thay": bool(chuyen["xe_thuc_te_id"]),
            "bien_so_xe_goc": chuyen_xe_repo.lay_ten_tuyen_va_bien_so(chuyen["tuyen_id"], chuyen["xe_id"])["bien_so"] if chuyen["xe_thuc_te_id"] else None,
        },
        "dien_bien": su_kien_repo.theo_chuyen(chuyen_id),
        "hanh_trinh": chuyen_xe_service.hanh_trinh(chuyen_id, nguoi_dung_id),
        "hanh_khach": ve_repo.tim_hanh_khach_cua_chuyen(chuyen_id),
        "hang_hoa": don_hang_repo.tim_hang_hoa_cua_chuyen(chuyen_id),
        "so_do_ghe": _so_do_ghe_cua_chuyen(chuyen),
    }


def chi_tiet_don_hang(don_hang_id: str, nguoi_dung_id: str) -> dict:
    """Đơn đã lên xe → phải là chuyến của chính phụ xe. Đơn còn chờ chất → phụ xe phải có
    chuyến đang/sắp chạy cùng tuyến. Đơn khác → không xem."""
    don = don_hang_repo.tim_theo_id(don_hang_id)
    if not don:
        raise KhongTimThay("Đơn hàng không tồn tại")

    if don.get("chuyen_id"):
        lay_chuyen_cua_phu_xe(str(don["chuyen_id"]), nguoi_dung_id)
    elif don["trang_thai"] == "cho_van_chuyen":
        chuyen_cua_toi = chuyen_xe_service.danh_sach_chuyen_cua_toi(nguoi_dung_id)
        if not any(str(c["tuyen_id"]) == str(don["tuyen_id"]) for c in chuyen_cua_toi):
            raise CamTruyCap("Đơn hàng này không thuộc tuyến xe của bạn")
    else:
        raise CamTruyCap("Đơn hàng này không thuộc chuyến của bạn")

    return {
        **don,
        "mo_ta_trang_thai": mo_ta_trang_thai(don),
        "lich_su_trang_thai": gan_mo_ta_moc(don_hang_repo.lay_lich_su_trang_thai(don_hang_id), don),
        "hanh_trinh": theo_doi_don_service.hanh_trinh_noi_bo(don),
    }


def chuyen_da_chay(nguoi_dung_id: str, tu_ngay, den_ngay) -> list[dict]:
    """`den_ngay` là mốc loại trừ — route cộng thêm 1 ngày như thong_ke_cua_toi."""
    if tu_ngay >= den_ngay:
        raise GiaTriLoi("Ngày bắt đầu phải trước ngày kết thúc")

    nhan_su = nhan_su_repo.tim_theo_nguoi_dung_id(nguoi_dung_id)
    if not nhan_su or nhan_su["chuc_danh"] != "phu_xe":
        raise KhongDuQuyen("Tài khoản không phải phụ xe")

    xe_id = nhan_su_repo.tim_xe_dang_gan(nhan_su["id"])
    if not xe_id:
        return []
    return chuyen_xe_repo.danh_sach_chuyen_da_chay(xe_id, tu_ngay, den_ngay)


def bien_che_cua_toi(nguoi_dung_id: str) -> dict:
    """Phụ xe tự xem mình thuộc biên chế xe nào, xe chạy tuyến nào và đi cùng ai (NGHIEP_VU.md mục 3.2). Dòng tạm nghỉ vẫn trả về
    để giao diện ghi rõ; người đi cùng chỉ lấy cho dòng đang hoạt động."""
    nhan_su = nhan_su_repo.tim_theo_nguoi_dung_id(nguoi_dung_id)
    if not nhan_su or nhan_su["chuc_danh"] != "phu_xe":
        raise KhongDuQuyen("Tài khoản không phải phụ xe")
    nhan_su_id = str(nhan_su["id"])
    ds = nhan_su_repo.bien_che_theo_nhan_su([nhan_su_id]).get(nhan_su_id, [])
    for b in ds:
        b["dong_nghiep"] = nhan_su_repo.dong_nghiep_cung_xe(str(b["xe_id"]), nhan_su_id) if b["trang_thai"] == "dang_hoat_dong" else []
        b["dieu_do_vien"] = su_kien_repo.dieu_do_vien_lien_he(str(b["tuyen_id"])) if b.get("tuyen_id") else []
    return {"bien_che": ds}
