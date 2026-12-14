"""Vòng đời chuyến — phần dùng bởi phụ xe (UC-15, UC-16, UC-17), NGHIEP_VU.md
mục 3.2/3.3/4/8.2.

Gán xe cho chuyến (UC-44), đổi xe khi hỏng (UC-19/20/40), sinh chuyến định
kỳ (UC-18) thuộc điều độ viên/quản lý — chưa cài đặt ở đây (CONTRIBUTING.md
mục 5.6 liệt kê các hàm này do "người 4" cung cấp cho "người 3"; ở đây gộp
chung 1 file vì cùng đang xây tuần tự).

Đọc danh sách điểm/thứ tự của 1 tuyến qua `dia_diem_repository` (vanh, UC-29
đến 31, #7) thay vì tự viết repository riêng — tránh trùng lặp với domain
"quản lý danh mục" đã có sẵn.
"""

import logging
from datetime import datetime, timedelta, timezone

from app.repositories import chuyen_xe_repository as chuyen_xe_repo
from app.repositories import dia_diem_repository as dia_diem_repo
from app.repositories import nguoi_dung_repository as nguoi_dung_repo
from app.repositories import nhan_su_van_hanh_repository as nhan_su_repo
from app.repositories import phan_cong_dieu_do_repository as phan_cong_repo
from app.repositories import su_kien_chuyen_repository as su_kien_repo
from app.repositories import thong_bao_repository as thong_bao_repo
from app.repositories import ve_repository as ve_repo
from app.services.websocket_manager import broadcast_sync
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongDuQuyen

logger = logging.getLogger(__name__)

LOAI_SU_CO_HOP_LE = ("loi_nha_xe", "loi_khach_quan")
GIO_VIET_NAM = timezone(timedelta(hours=7))
PHUT_MO_BEN_TRUOC_GIO = 15  # chuyến chưa khởi hành: cho khách lên xe / chất hàng từ ngần này phút trước giờ chạy


def _bay_gio() -> datetime:
    return datetime.now(timezone.utc)


def _gui_thong_bao(nguoi_nhan_id: str, noi_dung: str) -> None:
    """Ghi vào DB TRƯỚC (khách offline vẫn đọc lại được sau,
    DATABASE.md mục 6.1) rồi mới đẩy real-time — đúng thứ tự
    websocket_manager.py yêu cầu."""
    thong_bao_repo.tao(nguoi_nhan_id, noi_dung)
    broadcast_sync(nguoi_nhan_id, noi_dung)


def lay_chuyen_cua_phu_xe(chuyen_id: str, nguoi_dung_id: str) -> dict:
    """Kiểm tra chuyến tồn tại VÀ thuộc đúng phụ xe đang thao tác — suy ra
    live qua biên chế xe (mục 3.2), không có bảng gán riêng theo chuyến.

    Dùng chung cho mọi service cần xác thực quyền phụ xe trên 1 chuyến cụ
    thể (ve_service khi soát vé, gui_hang_service khi chất/dỡ hàng) —
    không viết lại logic này ở nơi khác."""
    chuyen = chuyen_xe_repo.tim_theo_id(chuyen_id)
    if not chuyen:
        raise GiaTriLoi("Không tìm thấy chuyến")

    nhan_su = nhan_su_repo.tim_theo_nguoi_dung_id(nguoi_dung_id)
    if not nhan_su or nhan_su["chuc_danh"] != "phu_xe":
        raise KhongDuQuyen("Tài khoản không phải phụ xe")

    xe_id_cua_toi = nhan_su_repo.tim_xe_dang_gan(nhan_su["id"])
    if not xe_id_cua_toi or chuyen["xe_id"] != xe_id_cua_toi:
        # 403 (không phải 401): phụ xe vẫn đăng nhập hợp lệ — thường do điều độ viên vừa đổi / gỡ xe của chuyến
        raise CamTruyCap("Chuyến này không thuộc xe bạn đang phụ trách (có thể điều độ viên vừa đổi hoặc gỡ xe)")

    return chuyen


def diem_theo_chieu(chuyen: dict) -> list[dict]:
    """Các điểm của tuyến theo ĐÚNG HƯỚNG xe chạy: điểm xuất phát đứng đầu,
    điểm cuối đứng cuối.

    `tuyen_diem_don_tra.thu_tu` luôn lưu theo chiều xuôi; chuyến `nguoc` đi
    theo `thu_tu` giảm dần (DATABASE.md mục 2.4). Mọi nơi cần
    "điểm đầu / điểm cuối / điểm kế tiếp / điểm phía sau" phải lấy từ danh
    sách này, không tự giả định `thu_tu` tăng = hướng xe đi. Giá trị `thu_tu`
    gốc trong từng phần tử được giữ nguyên (dùng cho truy vấn SQL)."""
    diem_list = sorted(dia_diem_repo.danh_sach_diem_theo_tuyen(chuyen["tuyen_id"]), key=lambda d: d["thu_tu"])
    if chuyen["chieu"] == "nguoc":
        diem_list.reverse()
    return diem_list


class XeDangDiChuyen(GiaTriLoi):
    """Xe đã rời điểm dừng và chưa tới điểm kế tiếp — không thể lên/xuống xe hay chất/dỡ hàng."""

    def __init__(self) -> None:
        super().__init__("Xe đang di chuyển tới điểm kế tiếp — chờ xe tới nơi rồi mới thao tác được")


def gio_du_kien_tai_diem(chuyen: dict, diem_list: list[dict], diem: dict) -> datetime:
    """Giờ dự kiến xe tới 1 điểm: chiều xuôi = giờ khởi hành + mốc của điểm; chiều ngược = + (mốc cuối tuyến − mốc của điểm)."""
    phut = diem["thoi_gian_du_kien_phut"]
    if chuyen["chieu"] != "xuoi":
        phut = max(d["thoi_gian_du_kien_phut"] for d in diem_list) - phut
    return chuyen["gio_khoi_hanh"] + timedelta(minutes=phut)


def diem_hien_tai(chuyen: dict) -> dict:
    """Điểm phụ xe đang ĐỨNG: điểm cuối cùng đã xác nhận đến, hoặc điểm đầu
    tuyến nếu chưa xác nhận điểm nào (mục 8.2 điểm 1/5).

    Dùng chung cho mọi thao tác tại điểm (lên/xuống xe, chất/dỡ hàng) — nên
    xe đang di chuyển giữa 2 điểm thì báo lỗi `XeDangDiChuyen` ở đây, không
    phải kiểm tra lặp lại ở từng nơi."""
    if chuyen.get("dang_di_chuyen"):
        raise XeDangDiChuyen()
    return diem_xe_vua_roi_hoac_dung(chuyen)


def diem_xe_vua_roi_hoac_dung(chuyen: dict) -> dict:
    """Điểm cuối cùng xe đã tới (kể cả khi xe vừa rời điểm đó và đang di chuyển)."""
    diem_list = diem_theo_chieu(chuyen)
    if not diem_list:
        raise GiaTriLoi("Tuyến chưa có điểm đón/trả nào")

    da_xac_nhan_ids = {d["diem_don_tra_id"] for d in chuyen_xe_repo.lay_diem_da_xac_nhan(chuyen["id"])}
    if not da_xac_nhan_ids:
        return diem_list[0]

    # Điểm hiện tại = điểm xa nhất THEO HƯỚNG ĐI trong số các điểm đã xác nhận đến.
    diem_da_toi = [d for d in diem_list if d["diem_don_tra_id"] in da_xac_nhan_ids]
    if not diem_da_toi:
        raise GiaTriLoi("Dữ liệu điểm dừng không nhất quán với tuyến")
    return diem_da_toi[-1]


def chi_tiet_cho_phu_xe(chuyen_id: str, nguoi_dung_id: str) -> dict:
    """Thông tin hiển thị đầu trang (tuyến, biển số, giờ, trạng thái) cho
    ĐÚNG 1 chuyến, không lọc theo trạng thái như danh_sach_chuyen_cua_toi()
    — cần để giao diện chuyen-dang-chay.html vẫn tải được header ngay sau
    khi chuyến vừa chuyển hoan_thanh (không còn nằm trong danh sách
    'chuyến của tôi' nữa, nhưng phụ xe vẫn đang xử lý nốt khách/hàng)."""
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    xe_id_hien_thi = chuyen["xe_thuc_te_id"] or chuyen["xe_id"]
    ten_tuyen_va_xe = chuyen_xe_repo.lay_ten_tuyen_va_bien_so(chuyen["tuyen_id"], xe_id_hien_thi)
    return {
        "id": chuyen["id"],
        "tuyen_ten": ten_tuyen_va_xe["tuyen_ten"],
        "bien_so": ten_tuyen_va_xe["bien_so"],
        "gio_khoi_hanh": chuyen["gio_khoi_hanh"],
        "trang_thai": chuyen["trang_thai"],
        "dang_hoan": chuyen["dang_hoan"],
        "dang_di_chuyen": bool(chuyen.get("dang_di_chuyen")),
        "gio_roi_diem": chuyen.get("gio_roi_diem"),
        "gio_mo_ben": gio_mo_ben(chuyen),
        "ly_do_hoan": chuyen.get("ly_do_hoan"),
        "bao_xe_hong_luc": chuyen.get("bao_xe_hong_luc"),
        "bao_xe_hong_mo_ta": chuyen.get("bao_xe_hong_mo_ta"),
        "loai_su_co": chuyen.get("loai_su_co"),
        "ly_do_su_co": chuyen.get("ly_do_su_co"),
        "dieu_do_vien": su_kien_repo.dieu_do_vien_lien_he(str(chuyen["tuyen_id"])),
        "dien_bien": su_kien_repo.theo_chuyen(chuyen_id),
        "xe_dang_ban": xe_dang_ban(chuyen) if chuyen["trang_thai"] == "chua_khoi_hanh" else None,
        "gio_bat_dau_su_co": chuyen.get("gio_bat_dau_su_co"),
        "gio_dieu_xe_thay": chuyen.get("gio_dieu_xe_thay"),
        "xe_chay_thay": bool(chuyen["xe_thuc_te_id"]),
        "bien_so_xe_goc": chuyen_xe_repo.lay_ten_tuyen_va_bien_so(chuyen["tuyen_id"], chuyen["xe_id"])["bien_so"] if chuyen["xe_thuc_te_id"] else None,
        "quay_ve_tu_luc": chuyen.get("quay_ve_tu_luc"),
        "quay_ve_xong_luc": chuyen.get("quay_ve_xong_luc"),
        "du_gio_huy_hoan": _du_gio_huy_hoan(chuyen),
    }


def danh_sach_chuyen_cua_toi(nguoi_dung_id: str) -> list[dict]:
    nhan_su = nhan_su_repo.tim_theo_nguoi_dung_id(nguoi_dung_id)
    if not nhan_su or nhan_su["chuc_danh"] != "phu_xe":
        raise KhongDuQuyen("Tài khoản không phải phụ xe")

    xe_id = nhan_su_repo.tim_xe_dang_gan(nhan_su["id"])
    if not xe_id:
        return []  # chưa được biên chế vào xe nào (mục 3.2)

    ds = chuyen_xe_repo.tim_chuyen_cua_xe(xe_id)
    # Chuyến chưa chạy mà xe của nó còn kẹt ở chuyến khác (gặp sự cố / đang chạy) → gắn để giao diện báo, không hiện "Đến giờ chạy"
    ban = {}
    for b in chuyen_xe_repo.chuyen_khac_dang_giu_xe(sorted({str(c["xe_chay_id"]) for c in ds if c.get("xe_chay_id")})):
        ban.setdefault(str(b["xe_chay_id"]), []).append(b)
    def ban_cua(c):
        if c["trang_thai"] != "chua_khoi_hanh":
            return None
        return next((b for b in ban.get(str(c.get("xe_chay_id")), []) if str(b["id"]) != str(c["id"])), None)
    return [{**c, "gio_mo_ben": gio_mo_ben(c), "xe_dang_ban": ban_cua(c)} for c in ds]


def thong_ke_cua_toi(nguoi_dung_id: str, tu_ngay, den_ngay) -> dict:
    """UC-39 — phụ xe chỉ xem thống kê các chuyến của xe mình (mục 8.2/8.7
    'switch theo actor' trong UML_DIAGRAMS.md AD_UC31_ThongKe). `den_ngay`
    là mốc loại trừ (exclusive) — Route cộng thêm 1 ngày trước khi gọi
    xuống đây để bao trọn ngày kết thúc theo lựa chọn của người dùng."""
    if tu_ngay >= den_ngay:
        raise GiaTriLoi("Ngày bắt đầu phải trước ngày kết thúc")

    nhan_su = nhan_su_repo.tim_theo_nguoi_dung_id(nguoi_dung_id)
    if not nhan_su or nhan_su["chuc_danh"] != "phu_xe":
        raise KhongDuQuyen("Tài khoản không phải phụ xe")

    xe_id = nhan_su_repo.tim_xe_dang_gan(nhan_su["id"])
    if not xe_id:
        return {"so_chuyen": 0, "doanh_thu": 0, "ty_le_lap_day_trung_binh": 0, "so_chuyen_su_co": 0, "so_chuyen_huy": 0}

    chuyen_list = chuyen_xe_repo.thong_ke_theo_xe(xe_id, tu_ngay, den_ngay)
    if not chuyen_list:
        return {"so_chuyen": 0, "doanh_thu": 0, "ty_le_lap_day_trung_binh": 0, "so_chuyen_su_co": 0, "so_chuyen_huy": 0}

    # Chuyến đã hủy không tính vào tỷ lệ lấp đầy (không chạy nên không có "ghế bán được" để so).
    ty_le_lap_day = [c["so_ve_ban"] / c["tong_ghe"] for c in chuyen_list if c["tong_ghe"] and c["trang_thai"] != "da_huy"]

    return {
        "so_chuyen": len(chuyen_list),
        "doanh_thu": sum(c["doanh_thu"] for c in chuyen_list),
        "ty_le_lap_day_trung_binh": sum(ty_le_lap_day) / len(ty_le_lap_day) if ty_le_lap_day else 0,
        "so_chuyen_su_co": sum(1 for c in chuyen_list if c["trang_thai"] == "gap_su_co"),
        "so_chuyen_huy": sum(1 for c in chuyen_list if c["trang_thai"] == "da_huy"),
    }


def khach_tai_diem_hien_tai(chuyen_id: str, nguoi_dung_id: str) -> dict:
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if chuyen["trang_thai"] not in ("chua_khoi_hanh", "dang_chay", "hoan_thanh"):
        raise GiaTriLoi("Chuyến không ở trạng thái đang phục vụ khách")
    # Cho phép cả 'hoan_thanh' — xác nhận đến điểm CUỐI cùng lúc chuyển
    # chuyến sang hoan_thanh (mục 8.2 điểm 8), nhưng phụ xe vẫn cần xử lý
    # nốt khách xuống xe/hàng dỡ tại đúng điểm cuối đó ngay sau đó — không
    # thể chặn chỉ vì chuyến đã "xong" theo nghĩa xe đã tới đích.

    diem = diem_xe_vua_roi_hoac_dung(chuyen)
    dang_di_chuyen = bool(chuyen.get("dang_di_chuyen"))
    return {
        "diem_don_tra_id": diem["diem_don_tra_id"],
        "ten_diem": diem["ten"],
        "dang_di_chuyen": dang_di_chuyen,
        # Đang di chuyển thì chưa có ai để lên/xuống — danh sách chỉ có nghĩa khi xe đang đứng
        "khach_can_len": [] if dang_di_chuyen else ve_repo.tim_ve_can_len_xe_tai_diem(chuyen_id, diem["diem_don_tra_id"]),
        "khach_can_xuong": [] if dang_di_chuyen else ve_repo.tim_ve_can_xuong_xe_tai_diem(chuyen_id, diem["diem_don_tra_id"]),
    }


def gio_mo_ben(chuyen: dict) -> datetime:
    return chuyen["gio_khoi_hanh"] - timedelta(minutes=PHUT_MO_BEN_TRUOC_GIO)


def kiem_tra_ben_da_mo(chuyen: dict) -> None:
    """Chuyến chưa khởi hành chỉ cho khách lên xe / chất hàng khi bến đã mở (15 phút trước giờ chạy).
    Chuyến đang chạy thì luôn qua."""
    if chuyen["trang_thai"] != "chua_khoi_hanh" or not chuyen.get("gio_khoi_hanh"):
        return
    if _bay_gio() < gio_mo_ben(chuyen):
        gio_vn = gio_mo_ben(chuyen).astimezone(GIO_VIET_NAM).strftime("%H:%M")
        raise GiaTriLoi(f"Bến chưa mở — từ {gio_vn} ({PHUT_MO_BEN_TRUOC_GIO} phút trước giờ chạy) mới cho khách lên xe và chất hàng")


def _du_gio_huy_hoan(chuyen: dict) -> bool:
    from app.services import su_co_giua_duong_service  # import muộn: tránh vòng import
    return chuyen["trang_thai"] == "gap_su_co" and su_co_giua_duong_service.du_gio_hoan(chuyen)


def xe_dang_ban(chuyen: dict) -> dict | None:
    """Chuyến khác đang giữ xe chạy chuyến này (đang chạy / gặp sự cố), None nếu xe rảnh."""
    xe = chuyen.get("xe_thuc_te_id") or chuyen.get("xe_id")
    if not xe:
        return None
    ds = chuyen_xe_repo.chuyen_khac_dang_giu_xe([str(xe)], str(chuyen["id"]))
    return ds[0] if ds else None


def cau_xe_dang_ban(ban: dict) -> str:
    gio = ban["gio_khoi_hanh"].astimezone(GIO_VIET_NAM).strftime("%H:%M %d/%m")
    if ban["trang_thai"] == "gap_su_co":
        return f"Xe đang gặp sự cố ở chuyến {ban['ma']} ({gio}) — chưa xuất phát được, chờ điều độ viên xử lý"
    if ban["trang_thai"] == "dang_quay_ve":
        return f"Xe đang quay về trả khách / hàng của chuyến đã hủy {ban['ma']} ({gio}) — chưa xuất phát được chuyến này"
    return f"Xe đang chạy chuyến {ban['ma']} ({gio}), chưa hoàn thành — chưa xuất phát được chuyến này"


def kiem_tra_co_the_xuat_phat(chuyen: dict) -> None:
    if chuyen["trang_thai"] != "chua_khoi_hanh":
        raise GiaTriLoi("Chuyến không ở trạng thái chưa khởi hành")
    # Mục 3.3 điểm 9: chuyến đang "hoãn" (chưa có xe thay thế) chưa được chạy — chờ điều độ viên tắt cờ hoãn.
    if chuyen.get("dang_hoan"):
        raise GiaTriLoi("Chuyến đang hoãn, chưa thể xuất phát — chờ điều độ viên xử lý")
    # Xe còn đang ở chuyến khác (gặp sự cố / chưa chạy xong) thì không thể xuất phát chuyến này (chốt 30/11/2026) —
    # chờ điều độ viên cho xe khác chạy thay, hoặc chuyến kia xong.
    ban = xe_dang_ban(chuyen)
    if ban:
        raise GiaTriLoi(cau_xe_dang_ban(ban))
    # Phụ xe đã báo xe hỏng mà chưa ai đóng báo → chưa cho chạy (bấm "Xe đã sửa xong" hoặc chờ điều độ viên).
    if chuyen.get("bao_xe_hong_luc"):
        raise GiaTriLoi("Xe đang được báo hỏng — bấm \"Xe đã sửa xong\" nếu xe chạy được, hoặc chờ điều độ viên xử lý")
    # UC-15: chỉ được xuất phát đúng giờ hoặc muộn hơn, không xuất phát sớm.
    # (Repository kiểm lại ngay trong UPDATE bằng now() của DB.)
    if _bay_gio() < chuyen["gio_khoi_hanh"]:
        gio_vn = chuyen["gio_khoi_hanh"].astimezone(GIO_VIET_NAM).strftime("%H:%M %d/%m/%Y")
        raise GiaTriLoi(f"Chưa đến giờ khởi hành ({gio_vn}), không thể xuất phát sớm")


def xac_nhan_xuat_phat(chuyen_id: str, nguoi_dung_id: str) -> None:
    """Không còn route riêng — xuất phát là bước đầu của "Bắt đầu di chuyển" tại điểm xuất phát (di_chuyen_service)."""
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    kiem_tra_co_the_xuat_phat(chuyen)

    if not chuyen_xe_repo.cap_nhat_xac_nhan_xuat_phat(chuyen_id):
        raise GiaTriLoi("Chuyến vừa được xác nhận xuất phát hoặc đổi trạng thái, vui lòng tải lại")


def hanh_trinh(chuyen_id: str, nguoi_dung_id: str) -> list[dict]:
    """Toàn bộ điểm của tuyến, kèm cờ đã xác nhận đến hay chưa — dùng để
    giao diện hiển thị hành trình và biết điểm tiếp theo cần xác nhận
    (mục 8.2 điểm 5)."""
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    diem_list = diem_theo_chieu(chuyen)
    da_xac_nhan = {d["diem_don_tra_id"]: d["gio_thuc_te"] for d in chuyen_xe_repo.lay_diem_da_xac_nhan(chuyen_id)}
    return [
        {
            "diem_don_tra_id": diem["diem_don_tra_id"],
            "ten_diem": diem["ten"],
            "thu_tu": vi_tri,  # thứ tự THEO HƯỚNG ĐI (1 = điểm xuất phát), không phải thu_tu gốc của tuyến
            "da_toi": diem["diem_don_tra_id"] in da_xac_nhan,
            "gio_thuc_te": da_xac_nhan.get(diem["diem_don_tra_id"]),
            "gio_du_kien": gio_du_kien_tai_diem(chuyen, diem_list, diem),
            "loai": diem.get("loai"),  # van_phong | diem_dung
            "ten_khu_vuc": diem.get("ten_khu_vuc"),
        }
        for vi_tri, diem in enumerate(diem_list, start=1)
    ]


def xac_nhan_toi_diem(chuyen_id: str, diem_don_tra_id: str, nguoi_dung_id: str) -> bool:
    """Trả về True nếu đây là điểm cuối tuyến (chuyến chuyển hoan_thanh)."""
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if chuyen["trang_thai"] != "dang_chay":
        raise GiaTriLoi("Chuyến chưa xuất phát")
    if not chuyen.get("dang_di_chuyen"):
        raise GiaTriLoi("Xe chưa bắt đầu di chuyển — bấm \"Bắt đầu di chuyển\" ở điểm hiện tại trước, tới nơi mới xác nhận đã đến")

    diem_list = diem_theo_chieu(chuyen)
    diem_muc_tieu = next((d for d in diem_list if d["diem_don_tra_id"] == diem_don_tra_id), None)
    if diem_muc_tieu is None:
        raise GiaTriLoi("Điểm này không thuộc tuyến của chuyến")

    da_xac_nhan_ids = {d["diem_don_tra_id"] for d in chuyen_xe_repo.lay_diem_da_xac_nhan(chuyen_id)}
    if diem_don_tra_id in da_xac_nhan_ids:
        raise GiaTriLoi("Điểm này đã được xác nhận đến trước đó")

    # Điểm đầu theo hướng đi (xuôi: thu_tu nhỏ nhất, ngược: lớn nhất) là nơi xe xuất phát (UC-15), không
    # phải điểm "đến" — các điểm còn lại phải xác nhận đúng thứ tự, không
    # được nhảy cóc bỏ qua 1 điểm giữa đường.
    con_lai = [d for d in diem_list[1:] if d["diem_don_tra_id"] not in da_xac_nhan_ids]
    if not con_lai or diem_muc_tieu["diem_don_tra_id"] != con_lai[0]["diem_don_tra_id"]:
        raise GiaTriLoi("Phải xác nhận lần lượt theo đúng thứ tự các điểm trên tuyến")

    if not chuyen_xe_repo.them_lich_su_diem_dung(chuyen_id, diem_don_tra_id):
        raise GiaTriLoi("Điểm này đã được xác nhận đến trước đó")

    diem_cuoi_tuyen = diem_list[-1]["diem_don_tra_id"]
    da_hoan_thanh = diem_don_tra_id == diem_cuoi_tuyen
    if da_hoan_thanh:
        chuyen_xe_repo.cap_nhat_hoan_thanh(chuyen_id)
        # Xe chạy thay xong chuyến chạy thay cuối cùng, không còn chuyến được gán → tự chạy về văn phòng gốc (13/12/2026)
        from app.services import xe_ve_goc_service  # import muộn: xe_ve_goc_service → dieu_do_repository, tránh nạp vòng
        xe_ve_goc_service.sau_khi_hoan_thanh_chuyen(chuyen)

    # mục 8.2 điểm 5 — cập nhật ETA cho khách đang chờ đón ở các điểm PHÍA
    # SAU điểm vừa xác nhận (không phải toàn bộ khách trên chuyến).
    if not da_hoan_thanh:
        noi_dung = f"Xe vừa đến {diem_muc_tieu['ten']} — cập nhật giờ dự kiến đón bạn"
        for khach in ve_repo.tim_khach_cho_don_sau_diem(chuyen_id, diem_muc_tieu["thu_tu"]):
            _gui_thong_bao(khach["khach_hang_id"], noi_dung)

    return da_hoan_thanh


def bao_su_co(chuyen_id: str, loai_su_co: str, ly_do: str, nguoi_dung_id: str, gio_bat_dau: datetime | None = None) -> None:
    """UC-17. Phụ xe chỉ báo khi xe KHÔNG tự đi tiếp được (chốt 30/11/2026 — sự cố nhỏ sửa được tại chỗ thì không báo, có thể "Báo trễ").
    Chọn nguyên nhân theo thông tin tài xế; `gio_bat_dau` = xe dừng từ lúc (mặc định lúc báo, chỉnh lùi được, không sớm hơn lúc xuất
    phát) — mốc tính 2 tiếng để khách được hủy vé nhận hoàn 100% với lỗi nhà xe (phụ xe / quầy vé thao tác, chốt 07/12/2026)."""
    if loai_su_co not in LOAI_SU_CO_HOP_LE:
        raise GiaTriLoi("Nguyên nhân sự cố không hợp lệ")
    if not ly_do.strip():
        raise GiaTriLoi("Vui lòng nhập mô tả sự cố")

    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if chuyen["trang_thai"] != "dang_chay":
        raise GiaTriLoi("Chỉ báo được sự cố khi chuyến đang chạy")
    if gio_bat_dau is not None:
        if gio_bat_dau.tzinfo is None:
            gio_bat_dau = gio_bat_dau.replace(tzinfo=GIO_VIET_NAM)
        if gio_bat_dau > _bay_gio() + timedelta(minutes=2):
            raise GiaTriLoi("Giờ xe dừng không được ở tương lai")
        if chuyen.get("gio_xac_nhan_xuat_phat") and gio_bat_dau < chuyen["gio_xac_nhan_xuat_phat"]:
            raise GiaTriLoi("Giờ xe dừng không được trước lúc xe xuất phát")

    if not chuyen_xe_repo.cap_nhat_gap_su_co(chuyen_id, loai_su_co, ly_do, gio_bat_dau):
        raise GiaTriLoi("Chuyến vừa được báo sự cố hoặc đổi trạng thái, vui lòng tải lại")
    chuyen_xe_repo.gan_co_xung_dot_vi_tri_cho_chuyen_tuong_lai(chuyen["xe_id"], chuyen_id)

    # mục 8.1 điểm 4 — báo khách đang có vé active trên chuyến này.
    noi_dung = "Chuyến bạn đang đi gặp sự cố dọc đường, nhà xe đang xử lý"
    for khach in ve_repo.tim_khach_hang_dang_hoat_dong_theo_chuyen(chuyen_id):
        _gui_thong_bao(khach["khach_hang_id"], noi_dung)

    _ghi_dien_bien([chuyen_id], "bao_su_co",
                   f"Báo xe không đi tiếp được ({'lỗi nhà xe' if loai_su_co == 'loi_nha_xe' else 'lỗi khách quan'}): {ly_do.strip()}"
                   + (f" — xe dừng từ {gio_bat_dau.astimezone(GIO_VIET_NAM):%H:%M}" if gio_bat_dau else ""), nguoi_dung_id)
    _bao_dieu_do_vien_su_co(chuyen, loai_su_co, ly_do)


DUONG_DAN_DIEU_HANH = "/nhan-vien/dieu-do/dieu-hanh.html"
DO_DAI_MO_TA_XE_HONG_TOI_DA = 300


def _ghi_dien_bien(chuyen_ids: list[str], loai: str, noi_dung: str, nguoi_id: str | None) -> None:
    """Ghi diễn biến (su_kien_chuyen). Thao tác chính đã ghi DB nên lỗi ở đây chỉ ghi log."""
    try:
        su_kien_repo.ghi([str(c) for c in chuyen_ids], loai, noi_dung, nguoi_id)
    except Exception:  # noqa: BLE001
        logger.exception("Không ghi được diễn biến %s cho chuyến %s", loai, chuyen_ids)


def _bao_dieu_do_vien(chuyen: dict, noi_dung: str) -> None:
    """Báo điều độ viên phụ trách tuyến (không có ai thì mọi điều độ viên, rồi quản lý — như báo sự cố); bấm thông báo mở tab Điều hành
    đúng chuyến. Lỗi gửi chỉ ghi log."""
    try:
        nguoi_nhan = phan_cong_repo.danh_sach_id_dieu_do_vien_cua_tuyen(str(chuyen["tuyen_id"]))
        if not nguoi_nhan:
            nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("dieu_do_vien", chi_dang_hoat_dong=True)
        if not nguoi_nhan:
            nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("quan_ly", chi_dang_hoat_dong=True)
        for nguoi_id in nguoi_nhan:
            thong_bao_repo.tao(str(nguoi_id), noi_dung, duong_dan=f"{DUONG_DAN_DIEU_HANH}?chuyen={chuyen['id']}")
            broadcast_sync(str(nguoi_id), noi_dung)
    except Exception:  # noqa: BLE001
        logger.exception("Không báo được điều độ viên về chuyến %s", chuyen["id"])


def _ten_phu_xe(nguoi_dung_id: str) -> str:
    nd = nguoi_dung_repo.tim_theo_id(nguoi_dung_id)
    return nd["ho_ten"] if nd else "Phụ xe"


def bao_xe_hong(chuyen_id: str, mo_ta: str, nguoi_dung_id: str) -> None:
    """Phụ xe báo XE HỎNG TRƯỚC GIỜ CHẠY (chuyến chưa xuất phát, chốt 29/11/2026). Không tự hoãn / đổi trạng thái chuyến — điều độ viên
    quyết định (cho xe khác chạy thay, báo hoãn, hoặc xác nhận xe vẫn chạy được). Trong lúc còn báo, chuyến chưa xuất phát được."""
    mo_ta = (mo_ta or "").strip()
    if not mo_ta:
        raise GiaTriLoi("Vui lòng mô tả xe hỏng thế nào")
    if len(mo_ta) > DO_DAI_MO_TA_XE_HONG_TOI_DA:
        raise GiaTriLoi(f"Mô tả tối đa {DO_DAI_MO_TA_XE_HONG_TOI_DA} ký tự")
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if chuyen["trang_thai"] != "chua_khoi_hanh":
        raise GiaTriLoi("Chỉ báo xe hỏng trước khi xuất phát — xe đang chạy thì dùng \"Báo xe gặp sự cố dọc đường\"")
    if chuyen.get("bao_xe_hong_luc"):
        raise GiaTriLoi("Chuyến này đã được báo xe hỏng, đang chờ điều độ viên xử lý")
    if not chuyen_xe_repo.dat_bao_xe_hong(chuyen_id, mo_ta):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    _ghi_dien_bien([chuyen_id], "bao_xe_hong", f"Báo xe hỏng trước giờ chạy: {mo_ta}", nguoi_dung_id)
    xe = chuyen_xe_repo.lay_ten_tuyen_va_bien_so(chuyen["tuyen_id"], chuyen["xe_thuc_te_id"] or chuyen["xe_id"])
    gio = chuyen["gio_khoi_hanh"].astimezone(GIO_VIET_NAM).strftime("%H:%M %d/%m")
    _bao_dieu_do_vien(chuyen, f"Phụ xe {_ten_phu_xe(nguoi_dung_id)} báo xe {xe['bien_so']} hỏng — chuyến {chuyen['ma']} ({gio}): {mo_ta}")


def xe_da_sua_xong(chuyen_id: str, nguoi_dung_id: str) -> None:
    """Phụ xe đóng báo xe hỏng của mình khi xe đã sửa xong, chạy được. Chuyến đang hoãn thì vẫn chờ điều độ viên bỏ hoãn."""
    chuyen = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if not chuyen.get("bao_xe_hong_luc"):
        raise GiaTriLoi("Chuyến này không có báo xe hỏng nào đang mở")
    if not chuyen_xe_repo.xoa_bao_xe_hong(chuyen_id):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    _ghi_dien_bien([chuyen_id], "xe_da_sua_xong", "Xe đã sửa xong, chạy được", nguoi_dung_id)
    gio = chuyen["gio_khoi_hanh"].astimezone(GIO_VIET_NAM).strftime("%H:%M %d/%m")
    _bao_dieu_do_vien(chuyen, f"Phụ xe {_ten_phu_xe(nguoi_dung_id)} báo xe đã sửa xong — chuyến {chuyen['ma']} ({gio})"
                      + (" vẫn đang hoãn, cần bỏ hoãn" if chuyen.get("dang_hoan") else ""))


def _bao_dieu_do_vien_su_co(chuyen: dict, loai_su_co: str, ly_do: str) -> None:
    """UC-17 bước 4 (mục 8.2 điểm 7): điều độ viên nhận cảnh báo ngay. Người nhận là điều độ viên
    phụ trách TUYẾN của chuyến (cả chiều đi lẫn chiều về cùng một người, NGHIEP_VU.md mục 8.6);
    tuyến chưa có ai phụ trách thì báo toàn bộ điều độ viên đang hoạt động, và không có điều độ viên nào
    thì báo quản lý — để cảnh báo không bị bỏ sót. Sự cố đã được ghi (commit) nên lỗi gửi thông báo chỉ
    ghi log, không làm hỏng thao tác."""
    try:
        nguoi_nhan = phan_cong_repo.danh_sach_id_dieu_do_vien_cua_tuyen(str(chuyen["tuyen_id"]))
        if not nguoi_nhan:
            nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("dieu_do_vien", chi_dang_hoat_dong=True)
        if not nguoi_nhan:
            nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("quan_ly", chi_dang_hoat_dong=True)
        nguyen_nhan = "lỗi nhà xe" if loai_su_co == "loi_nha_xe" else "lỗi khách quan"
        noi_dung = f"Chuyến {chuyen.get('ma') or chuyen['id']} gặp sự cố ({nguyen_nhan}): {ly_do.strip()}"
        for nguoi_id in nguoi_nhan:
            _gui_thong_bao(nguoi_id, noi_dung)
    except Exception:  # noqa: BLE001
        logger.exception("Không báo được điều độ viên về sự cố chuyến %s", chuyen["id"])
