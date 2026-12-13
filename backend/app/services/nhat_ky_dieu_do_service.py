"""Nhật ký thao tác của điều độ viên (chốt 13/12/2026): mọi thao tác điều độ (gán / đổi / gỡ xe, xe chạy thay, hoãn, xử lý sự cố, hủy chuyến)
được lưu lại để đối soát trách nhiệm. Quản lý xem toàn bộ (lọc theo người), điều độ viên chỉ xem dòng của chính mình.

Ghi: `ghi_an_toan` được gọi ngay sau khi thao tác chính đã lưu (cùng chỗ ghi diễn biến chuyến). Lỗi ghi nhật ký KHÔNG làm hỏng thao tác
đã xong, nhưng được ghi log mức ERROR để kiểm tra.
"""

import logging
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.repositories import nhat_ky_dieu_do_repository as repo
from app.utils.loi import CamTruyCap, GiaTriLoi

logger = logging.getLogger(__name__)
MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")
SO_DONG_MAC_DINH = 50
SO_DONG_TOI_DA = 200

NHAN_HANH_DONG = {
    "gan_xe": "Gán xe",
    "doi_xe": "Đổi xe",
    "go_xe": "Gỡ xe",
    "xe_chay_thay": "Cho xe chạy thay",
    "tra_xe_goc": "Trả về xe gốc",
    "bao_hoan": "Báo hoãn",
    "bo_hoan": "Bỏ hoãn",
    "xac_nhan_xe_chay_duoc": "Xác nhận xe chạy được",
    "cho_chay_tiep": "Cho chạy tiếp",
    "doi_nguyen_nhan": "Đổi nguyên nhân sự cố",
    "cap_nhat_tinh_hinh": "Cập nhật tình hình",
    "xe_thay_giua_duong": "Điều xe thay giữa đường",
    "huy_chuyen_quay_ve": "Hủy chuyến, xe quay về",
    "huy_truoc_gio_chay": "Hủy chuyến bất khả kháng",
}


def ghi_an_toan(nguoi_id: str | None, hanh_dong: str, chuyen_ids, noi_dung: str, chi_tiet: dict | None = None) -> None:
    try:
        repo.ghi(str(nguoi_id) if nguoi_id else None, hanh_dong, [str(c) for c in chuyen_ids], noi_dung, chi_tiet)
    except Exception:  # noqa: BLE001
        logger.error("KHÔNG GHI ĐƯỢC NHẬT KÝ ĐIỀU ĐỘ %s (người %s, chuyến %s): %s", hanh_dong, nguoi_id, list(chuyen_ids), noi_dung,
                     exc_info=True)


def anh_chup_huy(anh: dict, hoan: list[dict], ly_do: str, kieu: str) -> dict:
    """Chi tiết lưu kèm thao tác hủy chuyến: ai bị ảnh hưởng, hoàn bao nhiêu, hoàn VNPay ngay hay để kế toán.
    `anh` = su_co_giua_duong_repository.anh_chup_truoc_khi_huy (chụp TRƯỚC khi hủy); `hoan` = vé vừa tạo yêu cầu hoàn
    (sau _thu_hoan_vnpay, có cờ `da_hoan_vnpay`)."""
    theo_ma = {v["ma_ve"]: v for v in anh.get("ve", [])}
    ve_hoan = []
    for v in hoan:
        a = theo_ma.get(v.get("ma_ve"), {})
        ve_hoan.append({
            "ma_ve": v.get("ma_ve"), "so_ghe": a.get("so_ghe"), "ho_ten": a.get("ho_ten"), "so_dien_thoai": a.get("so_dien_thoai"),
            "trang_thai_truoc": a.get("trang_thai"), "gia": float(v.get("gia") or 0),
            "phuong_thuc_thanh_toan": v.get("phuong_thuc_thanh_toan"),
            "cach_hoan": "vnpay_tu_dong" if v.get("da_hoan_vnpay") else "cho_ke_toan",
        })
    ma_hoan = {v["ma_ve"] for v in ve_hoan}
    return {
        "kieu": kieu,
        "ly_do": ly_do,
        "ve_hoan": ve_hoan,
        "tong_tien_hoan": sum(v["gia"] for v in ve_hoan),
        "so_hoan_vnpay": sum(1 for v in ve_hoan if v["cach_hoan"] == "vnpay_tu_dong"),
        "ve_huy_khong_hoan": [
            {"ma_ve": v["ma_ve"], "so_ghe": v.get("so_ghe"), "ho_ten": v.get("ho_ten"), "so_dien_thoai": v.get("so_dien_thoai"),
             "trang_thai_truoc": v.get("trang_thai")}
            for v in anh.get("ve", []) if v["ma_ve"] not in ma_hoan
        ],
        "don_hang": [
            {"ma_van_don": d["ma_van_don"], "ten_diem_gui": d.get("ten_diem_gui"), "ten_diem_nhan": d.get("ten_diem_nhan")}
            for d in anh.get("don", [])
        ],
    }


def _pham_vi(actor_id: str, vai_tro: str, nguoi_id: str | None) -> str | None:
    if vai_tro == "dieu_do_vien":
        return str(actor_id)  # điều độ viên luôn bị ép về dòng của chính mình
    if vai_tro == "quan_ly":
        return str(nguoi_id) if nguoi_id else None
    raise CamTruyCap("Không đủ quyền xem nhật ký điều độ")


def xem(actor_id: str, vai_tro: str, tu_ngay: date | None = None, den_ngay: date | None = None, hanh_dong: str | None = None,
        tim: str | None = None, nguoi_id: str | None = None, trang: int = 1, so_dong: int = SO_DONG_MAC_DINH) -> dict:
    nguoi = _pham_vi(actor_id, vai_tro, nguoi_id)
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise GiaTriLoi("Từ ngày không được sau đến ngày")
    tu = datetime.combine(tu_ngay, time.min, tzinfo=MUI_GIO_VN) if tu_ngay else None
    den = datetime.combine(den_ngay + timedelta(days=1), time.min, tzinfo=MUI_GIO_VN) if den_ngay else None
    dong, tong = repo.tim(nguoi, tu, den, (hanh_dong or "").strip() or None, (tim or "").strip()[:100] or None, trang, so_dong)
    return {
        "items": [{**d, "nhan_hanh_dong": NHAN_HANH_DONG.get(d["hanh_dong"], d["hanh_dong"])} for d in dong],
        "tong": tong, "trang": trang, "so_dong": so_dong, "so_trang": (tong + so_dong - 1) // so_dong,
    }


def tuy_chon_loc(vai_tro: str) -> dict:
    return {
        "hanh_dong": [{"gia_tri": k, "nhan": v} for k, v in NHAN_HANH_DONG.items()],
        "nguoi_thuc_hien": repo.danh_sach_nguoi() if vai_tro == "quan_ly" else [],
    }
