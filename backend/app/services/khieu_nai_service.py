"""Quy tắc nghiệp vụ khiếu nại hàng thiếu / hỏng BÊN TRONG kiện — KHIEU_NAI_DON_HANG_GUI.md (chốt 09/12/2026).

Luồng: nhân viên gửi hàng (văn phòng nhận) lập biên bản khi người nhận xuất trình ĐỦ video đóng hàng + mở hàng, trong 72 giờ kể từ
lúc giao, VÀ vụ việc đã giải quyết bên ngoài (quản lý đã đồng ý, nhà xe nhận lỗi) — lập biên bản là chốt luôn: hoàn 100% cước
(tự lấy từ đơn) + đền bù thêm (nhập lúc lập), KHÔNG có bước quản lý xác nhận trong hệ thống → kế toán chuyển khoản MỘT khoản gộp,
bấm "đã chi". Hệ thống chỉ ghi nhận; không lưu file video, không đụng két quầy.
"""

import logging
from datetime import datetime, timedelta, timezone

from app.repositories import don_hang_repository as don_hang_repo
from app.repositories import khieu_nai_repository as khieu_nai_repo
from app.repositories import nguoi_dung_repository as nguoi_dung_repo
from app.schemas.khieu_nai_schema import LapKhieuNaiRequest
from app.repositories import thong_bao_repository as thong_bao_repo
from app.services.gui_hang_service import _kiem_tra_don_thuoc_van_phong
from app.services.websocket_manager import broadcast_sync
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongTimThay

logger = logging.getLogger(__name__)

HAN_KHIEU_NAI = timedelta(hours=72)  # 3 ngày kể từ lúc giao (chốt 09/12/2026)


def _bay_gio() -> datetime:
    return datetime.now(timezone.utc)


DUONG_DAN_KE_TOAN = "/nhan-vien/ke-toan/chi-khieu-nai.html"  # trang Chi bồi thường khiếu nại của kế toán (14/12/2026)


def _bao(nguoi_nhan_ids: list[str], noi_dung: str, don_hang_id: str, ma_van_don: str, co_duong_dan: bool = True,
         duong_dan_rieng: str | None = None) -> None:
    """Thông báo là phần phụ của thao tác chính (đã commit): lỗi gửi chỉ ghi log. Có đường dẫn thì bấm thông báo ở trang nào của
    nhân viên cũng mở thẳng đơn (gui-hang/index.html?don=...); `duong_dan_rieng` (VD trang của kế toán) thay cho đường dẫn đó."""
    duong_dan = duong_dan_rieng or (f"/nhan-vien/gui-hang/index.html?don={ma_van_don}" if co_duong_dan else None)
    for nguoi_nhan_id in nguoi_nhan_ids:
        try:
            thong_bao_repo.tao(nguoi_nhan_id, noi_dung, don_hang_id=str(don_hang_id), duong_dan=duong_dan)
            broadcast_sync(nguoi_nhan_id, noi_dung)
        except Exception:  # noqa: BLE001
            logger.exception("Không gửi được thông báo khiếu nại %s tới %s", ma_van_don, nguoi_nhan_id)


def _dinh_dang_tien(so: int | None) -> str:
    return f"{int(so or 0):,}".replace(",", ".") + " đ"


def _tong_tien_chi(bien_ban: dict) -> int:
    return int(bien_ban.get("tien_hoan_cuoc") or 0) + int(bien_ban.get("tien_den_bu") or 0)


def _chuan_hoa(bien_ban: dict | None) -> dict | None:
    """Thêm tong_tien_chi, đổi các cột tiền (Decimal) về số nguyên và UUID về chuỗi cho response."""
    if not bien_ban:
        return None
    kq = dict(bien_ban)
    for cot in ("id", "don_hang_id", "nhan_vien_lap_id", "ke_toan_chi_id", "dang_chuyen_khoan_boi"):
        if kq.get(cot) is not None:
            kq[cot] = str(kq[cot])
    for cot in ("tien_hoan_cuoc", "tien_den_bu", "cuoc_don"):
        if kq.get(cot) is not None:
            kq[cot] = int(kq[cot])
    kq["tong_tien_chi"] = _tong_tien_chi(kq)
    return kq


def _lay_don(don_hang_id: str) -> dict:
    don = don_hang_repo.tim_theo_id(don_hang_id)
    if not don:
        raise KhongTimThay("Đơn hàng không tồn tại")
    return don


def _han_den(don: dict) -> datetime | None:
    return don["ngay_giao"] + HAN_KHIEU_NAI if don.get("ngay_giao") else None


def _kiem_tra_co_the_lap(don: dict, van_phong_id: str | None, co_bien_ban_hieu_luc: bool) -> None:
    """Điều kiện lập biên bản (mục 3 của đặc tả). Ném CamTruyCap / GiaTriLoi kèm lý do để hiện cho nhân viên."""
    if not van_phong_id or str(don["diem_nhan_id"]) != str(van_phong_id):
        raise CamTruyCap("Chỉ văn phòng nhận của đơn mới lập được biên bản khiếu nại")
    if don["trang_thai"] != "da_giao" or not don.get("ngay_giao"):
        raise GiaTriLoi("Chỉ lập biên bản khiếu nại cho đơn đã giao")
    if _bay_gio() > _han_den(don):
        raise GiaTriLoi("Đã quá hạn khiếu nại 3 ngày kể từ lúc giao hàng")
    if co_bien_ban_hieu_luc:
        raise GiaTriLoi("Đơn này đã có biên bản khiếu nại")


def lay_thong_tin_don(don_hang_id: str, vai_tro: str, van_phong_id: str | None) -> dict:
    """Dữ liệu cho khối "Khiếu nại" của hộp Chi tiết đơn. Nhân viên chỉ xem đơn có điểm gửi / nhận là văn phòng mình."""
    don = _lay_don(don_hang_id)
    if vai_tro == "nhan_vien_gui_hang":
        _kiem_tra_don_thuoc_van_phong(don, van_phong_id)
    bien_ban = khieu_nai_repo.tim_theo_don(don_hang_id)
    ly_do = None
    if vai_tro != "nhan_vien_gui_hang":
        ly_do = "Chỉ nhân viên gửi hàng của văn phòng nhận mới lập được biên bản"
    else:
        try:
            _kiem_tra_co_the_lap(don, van_phong_id, bien_ban is not None)
        except (CamTruyCap, GiaTriLoi) as loi:
            ly_do = str(loi)
    return {
        "bien_ban": _chuan_hoa(bien_ban),
        "lich_su": [{**m, "id": str(m["id"])} for m in khieu_nai_repo.lich_su_theo_don(don_hang_id)],
        "co_the_lap": ly_do is None,
        "ly_do_khong_the_lap": ly_do,
        "han_khieu_nai_den": _han_den(don),
    }


def lap_bien_ban(don_hang_id: str, nhan_vien_id: str, van_phong_id: str | None, du_lieu: LapKhieuNaiRequest) -> dict:
    don = _lay_don(don_hang_id)
    _kiem_tra_co_the_lap(don, van_phong_id, khieu_nai_repo.tim_theo_don(don_hang_id) is not None)
    try:
        bien_ban = khieu_nai_repo.tao({
            **du_lieu.model_dump(), "don_hang_id": don_hang_id, "nhan_vien_lap_id": nhan_vien_id,
            "ghi_chu_lich_su": f"{du_lieu.mo_ta} — hoàn 100% cước {_dinh_dang_tien(don.get('gia_cuoc'))} + đền bù thêm {_dinh_dang_tien(du_lieu.tien_den_bu)}",
        })
    except khieu_nai_repo.DonDaCoBienBan:
        raise GiaTriLoi("Đơn này đã có biên bản khiếu nại") from None
    bien_ban = _chuan_hoa(bien_ban)
    _bao(
        nguoi_dung_repo.danh_sach_id_theo_vai_tro("ke_toan", chi_dang_hoat_dong=True),
        f"Biên bản khiếu nại {bien_ban['so_bien_ban']} (đơn {don['ma_van_don']}): chờ chuyển khoản {_dinh_dang_tien(bien_ban['tong_tien_chi'])} "
        f"cho {bien_ban['ten_chu_tai_khoan']} ({bien_ban['ngan_hang']} {bien_ban['so_tai_khoan']}).",
        don_hang_id, don["ma_van_don"], co_duong_dan=False, duong_dan_rieng=f"{DUONG_DAN_KE_TOAN}?bien_ban={bien_ban['so_bien_ban']}",
    )
    return bien_ban


def ghi_khong_du_dieu_kien(don_hang_id: str, nhan_vien_id: str, van_phong_id: str | None, ghi_chu: str | None) -> dict:
    """Khách phản ánh nhưng chưa đủ video → KHÔNG lập biên bản, chỉ ghi 1 dòng lịch sử để bảo vệ nhân viên khi tranh chấp."""
    don = _lay_don(don_hang_id)
    if not van_phong_id or str(don["diem_nhan_id"]) != str(van_phong_id):
        raise CamTruyCap("Chỉ văn phòng nhận của đơn mới ghi được")
    if don["trang_thai"] != "da_giao":
        raise GiaTriLoi("Chỉ ghi nhận cho đơn đã giao")
    khieu_nai_repo.ghi_khong_du_dieu_kien(don_hang_id, nhan_vien_id, ghi_chu or "Khách phản ánh, chưa đủ điều kiện tiếp nhận, đã giải thích")
    return {"da_ghi": True}


def _lay_bien_ban(khieu_nai_id: str) -> dict:
    bien_ban = khieu_nai_repo.tim_theo_id(khieu_nai_id)
    if not bien_ban:
        raise KhongTimThay("Biên bản khiếu nại không tồn tại")
    return bien_ban


def _loi_da_xu_ly(bien_ban: dict) -> GiaTriLoi:
    if bien_ban["trang_thai"] == "hoan_tat":
        return GiaTriLoi("Biên bản này đã chuyển khoản xong")
    return GiaTriLoi("Biên bản không còn ở bước chờ chi")


def _gio_vn(t) -> str:
    return t.astimezone(timezone(timedelta(hours=7))).strftime("%H:%M %d/%m") if t else ""


def _nguoi_khac_dang_chuyen(bien_ban: dict, ke_toan_id: str) -> str | None:
    boi = bien_ban.get("dang_chuyen_khoan_boi")
    if boi is None or str(boi) == str(ke_toan_id):
        return None
    return f"{bien_ban.get('ten_nguoi_dang_chuyen') or 'Kế toán khác'} đang chuyển khoản biên bản này (từ {_gio_vn(bien_ban.get('dang_chuyen_khoan_luc'))})"


def _lay_bien_ban_cho_chi(khieu_nai_id: str) -> dict:
    bien_ban = _lay_bien_ban(khieu_nai_id)
    if bien_ban["trang_thai"] != "cho_chi":
        raise _loi_da_xu_ly(bien_ban)
    return bien_ban


def _loi_sau_khi_khong_khop(khieu_nai_id: str, ke_toan_id: str, mac_dinh: str) -> GiaTriLoi:
    """UPDATE có điều kiện không khớp (có người vừa thao tác) → đọc lại để báo đúng lý do."""
    bien_ban = _lay_bien_ban(khieu_nai_id)
    if bien_ban["trang_thai"] != "cho_chi":
        return _loi_da_xu_ly(bien_ban)
    return GiaTriLoi(_nguoi_khac_dang_chuyen(bien_ban, ke_toan_id) or mac_dinh)


def bat_dau_chuyen_khoan(khieu_nai_id: str, ke_toan_id: str, nhan_thay: bool = False) -> dict:
    """Kế toán bấm "Bắt đầu chuyển khoản" trước khi chuyển tiền: 2 kế toán không cùng chuyển 1 biên bản."""
    bien_ban = _lay_bien_ban_cho_chi(khieu_nai_id)
    khac = _nguoi_khac_dang_chuyen(bien_ban, ke_toan_id)
    if khac and not nhan_thay:
        raise GiaTriLoi(khac)
    if not khieu_nai_repo.bat_dau_chuyen_khoan(khieu_nai_id, ke_toan_id, nhan_thay):
        raise _loi_sau_khi_khong_khop(khieu_nai_id, ke_toan_id, "Không bắt đầu chuyển khoản được, tải lại rồi thử lại")
    return _chuan_hoa(_lay_bien_ban(khieu_nai_id))


def thoi_chuyen_khoan(khieu_nai_id: str, ke_toan_id: str) -> dict:
    bien_ban = _lay_bien_ban_cho_chi(khieu_nai_id)
    if bien_ban.get("dang_chuyen_khoan_boi") is None:
        return _chuan_hoa(bien_ban)
    khac = _nguoi_khac_dang_chuyen(bien_ban, ke_toan_id)
    if khac:
        raise GiaTriLoi(khac)
    if not khieu_nai_repo.thoi_chuyen_khoan(khieu_nai_id, ke_toan_id):
        raise _loi_sau_khi_khong_khop(khieu_nai_id, ke_toan_id, "Bạn không còn là người đang chuyển khoản biên bản này")
    return _chuan_hoa(_lay_bien_ban(khieu_nai_id))


def da_chi(khieu_nai_id: str, ke_toan_id: str, ma_giao_dich: str) -> dict:
    bien_ban = _lay_bien_ban(khieu_nai_id)
    if bien_ban["trang_thai"] == "cho_chi":
        khac = _nguoi_khac_dang_chuyen(bien_ban, ke_toan_id)
        if khac:
            raise GiaTriLoi(khac)
        if bien_ban.get("dang_chuyen_khoan_boi") is None:
            raise GiaTriLoi('Bấm "Bắt đầu chuyển khoản" trước khi chuyển tiền')
    ket_qua = khieu_nai_repo.da_chi(khieu_nai_id, ke_toan_id, ma_giao_dich)
    if not ket_qua:
        raise _loi_sau_khi_khong_khop(khieu_nai_id, ke_toan_id, "Bạn không còn là người đang chuyển khoản biên bản này")
    ket_qua = _chuan_hoa(ket_qua)
    _bao(
        [ket_qua["nhan_vien_lap_id"]],
        f"Kế toán đã chuyển khoản {_dinh_dang_tien(ket_qua['tong_tien_chi'])} cho biên bản khiếu nại đơn {ket_qua['ma_van_don']} (mã giao dịch {ma_giao_dich}).",
        ket_qua["don_hang_id"], ket_qua["ma_van_don"],
    )
    return ket_qua


# Thông tin đơn cần để kế toán / quản lý xem lại và in biên bản (bien-ban-khieu-nai.js) — chỉ lấy đúng các trường này
_COT_DON_BIEN_BAN = (
    "id", "ma_van_don", "ten_tuyen", "ma_chuyen", "bien_so_xe", "ten_diem_gui", "ten_diem_nhan", "dia_chi_diem_nhan", "sdt_diem_nhan",
    "ngay_tao", "ngay_giao", "ten_nguoi_gui", "sdt_nguoi_gui", "ten_nguoi_nhan", "sdt_nguoi_nhan", "ten_loai_hang", "mo_ta_hang",
    "can_nang_kg", "dai_cm", "rong_cm", "cao_cm", "so_kien", "gia_cuoc", "phuong_thuc_thanh_toan",
)


def chi_tiet_bien_ban(khieu_nai_id: str, nguoi_id: str | None = None) -> dict:
    """Kế toán / quản lý xem 1 biên bản: biên bản + thông tin đơn (để xem / in biên bản) + nhật ký khiếu nại của đơn.
    `toi_dang_chuyen`: người đang xem là người đã bấm "Bắt đầu chuyển khoản"."""
    bien_ban = _chuan_hoa(_lay_bien_ban(khieu_nai_id))
    bien_ban["toi_dang_chuyen"] = nguoi_id is not None and bien_ban.get("dang_chuyen_khoan_boi") == str(nguoi_id)
    don = don_hang_repo.tim_theo_id(str(bien_ban["don_hang_id"])) or {}
    return {
        "bien_ban": bien_ban,
        "don": {k: (str(don[k]) if k == "id" and don.get(k) else don.get(k)) for k in _COT_DON_BIEN_BAN},
        "lich_su": [{**m, "id": str(m["id"])} for m in khieu_nai_repo.lich_su_theo_don(str(bien_ban["don_hang_id"]))],
    }


def danh_sach(trang_thai: str | None) -> list[dict]:
    return [_chuan_hoa(b) for b in khieu_nai_repo.danh_sach(trang_thai)]


def danh_sach_da_giao(vai_tro: str, van_phong_id: str | None, diem_id: str | None,
                      tu_ngay=None, den_ngay=None) -> list[dict]:
    """Mọi đơn đã giao tại văn phòng nhận (chip "Đã giao" ở tab Hàng đến), lọc được theo ngày giao. Nhân viên chỉ thấy
    văn phòng mình; quản lý thấy toàn hệ thống hoặc 1 văn phòng tùy chọn. Hết hạn khiếu nại vẫn xem lại được."""
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise GiaTriLoi("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")
    if vai_tro == "nhan_vien_gui_hang":
        if not van_phong_id:
            raise CamTruyCap("Tài khoản chưa được gán văn phòng phụ trách")
        pham_vi = str(van_phong_id)
    else:
        pham_vi = str(diem_id) if diem_id else None
    return don_hang_repo.lay_hang_da_giao(pham_vi, tu_ngay, den_ngay)
