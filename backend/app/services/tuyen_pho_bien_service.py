"""Tuyến phổ biến trên trang chủ khách hàng — quản lý cấu hình ở trang "Giao diện khách hàng" (chốt 15/12/2026).

Quy tắc:
- Chặng lấy từ tuyến có sẵn: khu vực đi và đến đều nằm trên tuyến đã chọn (chặng con, chiều nào cũng được), khác nhau,
  khác tỉnh (xe liên tỉnh), khu vực đi có văn phòng trên tuyến (điểm đón luôn là văn phòng — NGHIEP_VU.md mục 3.1).
- Mỗi cặp khu vực đi -> đến chỉ 1 thẻ.
- "Giá từ" do quản lý nhập; gợi ý = giá gốc của chặng trong bộ giá hiện hành (chưa nhân hệ số giá / hệ số ghế).
  Giá gạch ngang (không bắt buộc) phải lớn hơn giá từ.
- Ảnh bắt buộc khi tạo, ảnh công khai trên Cloudinary (JPEG / PNG / WebP ≤ 5MB). Đổi ảnh / xóa thẻ thì xóa ảnh cũ SAU KHI
  DB đã lưu; ảnh vừa tải mà lưu DB lỗi thì xóa ảnh vừa tải.
- Khách chỉ thấy thẻ đang hiện và còn hợp lệ (tuyến vẫn còn chặng đó).
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import psycopg2

from app.repositories import tuyen_pho_bien_repository as repo
from app.services import luu_tru_anh_service as anh
from app.utils.kiem_tra_anh import kiem_tra_file_anh
from app.utils.loi import GiaTriLoi, KhongTimThay, LoiHeThong, XungDot

MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")
GIA_TOI_DA = 10_000_000


def _hom_nay():
    return datetime.now(MUI_GIO_VN).date()


def _dung_the(r: dict) -> dict:
    return {
        **{k: r[k] for k in ("id", "tuyen_id", "ma_tuyen", "ten_tuyen", "khu_vuc_di_id", "ma_di", "ten_di",
                             "khu_vuc_den_id", "ma_den", "ten_den", "thu_tu", "dang_hien", "con_hop_le")},
        "gia_tu": int(r["gia_tu"]),
        "gia_goc_gach": int(r["gia_goc_gach"]) if r["gia_goc_gach"] is not None else None,
        "anh_url": anh.url_anh_cong_khai(r["anh_public_id"]),
    }


# ---------------------------------------------------------
# Lựa chọn khi thêm thẻ
# ---------------------------------------------------------
def lua_chon_tuyen() -> list[dict]:
    """Mỗi tuyến kèm các khu vực trên tuyến theo thứ tự đi."""
    tuyen: dict[str, dict] = {}
    for r in repo.khu_vuc_theo_tuyen():
        t = tuyen.setdefault(str(r["tuyen_id"]), {"id": r["tuyen_id"], "ma": r["ma_tuyen"], "ten": r["ten_tuyen"], "khu_vuc": []})
        t["khu_vuc"].append({k: r[k] for k in ("id", "ma", "ten", "tinh_thanh", "co_van_phong")})
    return list(tuyen.values())


def goi_y_gia(tuyen_id: str, khu_vuc_di_id: str, khu_vuc_den_id: str) -> dict | None:
    g = repo.gia_goc_hien_hanh(tuyen_id, khu_vuc_di_id, khu_vuc_den_id, _hom_nay())
    if not g:
        return None
    return {"gia_goc": int(g["gia_goc"]), "ap_dung_tu": g["ap_dung_tu"], "ap_dung_den": g["ap_dung_den"]}


# ---------------------------------------------------------
# Kiểm tra
# ---------------------------------------------------------
def _kiem_tra_chang(tuyen_id: str, khu_vuc_di_id: str, khu_vuc_den_id: str) -> None:
    if str(khu_vuc_di_id) == str(khu_vuc_den_id):
        raise GiaTriLoi("Điểm đi và điểm đến phải khác nhau")
    tren_tuyen = {str(r["id"]): r for r in repo.khu_vuc_theo_tuyen(tuyen_id)}
    if not tren_tuyen:
        raise GiaTriLoi("Tuyến không tồn tại hoặc chưa có điểm đón / trả nào")
    di, den = tren_tuyen.get(str(khu_vuc_di_id)), tren_tuyen.get(str(khu_vuc_den_id))
    if not di or not den:
        raise GiaTriLoi("Điểm đi và điểm đến phải là khu vực nằm trên tuyến đã chọn")
    if not di["co_van_phong"]:
        raise GiaTriLoi(f"{di['ten']} không có văn phòng trên tuyến này nên không làm điểm đi được")
    if di["tinh_thanh"] and di["tinh_thanh"] == den["tinh_thanh"]:
        raise GiaTriLoi("Xe liên tỉnh: điểm đi và điểm đến phải ở hai tỉnh/thành khác nhau")


def _kiem_tra_gia(gia_tu: int, gia_goc_gach: int | None) -> None:
    if gia_tu <= 0 or gia_tu > GIA_TOI_DA:
        raise GiaTriLoi("Giá từ phải lớn hơn 0 và không quá 10.000.000đ")
    if gia_goc_gach is not None and (gia_goc_gach <= gia_tu or gia_goc_gach > GIA_TOI_DA):
        raise GiaTriLoi("Giá gạch ngang phải lớn hơn giá từ (và không quá 10.000.000đ)")


def _tai_anh(du_lieu_anh: bytes) -> str:
    kiem_tra_file_anh(du_lieu_anh)
    public_id = anh.tai_anh_cong_khai_len(du_lieu_anh, anh.THU_MUC_ANH_TUYEN_PHO_BIEN)
    if not public_id:
        raise LoiHeThong("Không tải được ảnh lên, thử lại sau")
    return public_id


# ---------------------------------------------------------
# Quản lý
# ---------------------------------------------------------
def danh_sach() -> list[dict]:
    return [_dung_the(r) for r in repo.danh_sach()]


def tao(tuyen_id: str, khu_vuc_di_id: str, khu_vuc_den_id: str, gia_tu: int, gia_goc_gach: int | None, du_lieu_anh: bytes | None) -> dict:
    _kiem_tra_chang(tuyen_id, khu_vuc_di_id, khu_vuc_den_id)
    _kiem_tra_gia(gia_tu, gia_goc_gach)
    if not du_lieu_anh:
        raise GiaTriLoi("Chọn ảnh cho tuyến phổ biến")
    public_id = _tai_anh(du_lieu_anh)
    try:
        the_id = repo.tao(tuyen_id, khu_vuc_di_id, khu_vuc_den_id, gia_tu, gia_goc_gach, public_id)
    except psycopg2.errors.UniqueViolation:
        anh.xoa_anh_cong_khai(public_id)
        raise XungDot("Chặng này đã có trong danh sách tuyến phổ biến")
    except Exception:
        anh.xoa_anh_cong_khai(public_id)
        raise
    return _dung_the(repo.tim(the_id))


def sua(the_id: str, gia_tu: int, gia_goc_gach: int | None, du_lieu_anh: bytes | None) -> dict:
    if not repo.tim(the_id):
        raise KhongTimThay("Không tìm thấy tuyến phổ biến")
    _kiem_tra_gia(gia_tu, gia_goc_gach)
    public_id_moi = _tai_anh(du_lieu_anh) if du_lieu_anh else None
    try:
        kq = repo.sua(the_id, gia_tu, gia_goc_gach, public_id_moi)
    except Exception:
        if public_id_moi:
            anh.xoa_anh_cong_khai(public_id_moi)
        raise
    if kq is None:  # vừa bị người khác xóa
        if public_id_moi:
            anh.xoa_anh_cong_khai(public_id_moi)
        raise KhongTimThay("Không tìm thấy tuyến phổ biến")
    if kq["anh_cu"]:
        anh.xoa_anh_cong_khai(kq["anh_cu"])
    return _dung_the(repo.tim(the_id))


def dat_hien(the_id: str, dang_hien: bool) -> dict:
    if not repo.dat_hien(the_id, dang_hien):
        raise KhongTimThay("Không tìm thấy tuyến phổ biến")
    return _dung_the(repo.tim(the_id))


def doi_thu_tu(the_id: str, huong: str) -> list[dict]:
    if huong not in ("len", "xuong"):
        raise GiaTriLoi("Hướng đổi thứ tự không hợp lệ")
    kq = repo.doi_thu_tu(the_id, huong)
    if kq == "khong_co":
        raise KhongTimThay("Không tìm thấy tuyến phổ biến")
    return danh_sach()


def xoa(the_id: str) -> None:
    public_id = repo.xoa(the_id)
    if public_id is None:
        raise KhongTimThay("Không tìm thấy tuyến phổ biến")
    anh.xoa_anh_cong_khai(public_id)


# ---------------------------------------------------------
# Công khai (trang chủ khách hàng)
# ---------------------------------------------------------
def danh_sach_cong_khai() -> list[dict]:
    return [
        {k: t[k] for k in ("id", "ma_di", "ten_di", "ma_den", "ten_den", "gia_tu", "gia_goc_gach", "anh_url")}
        for t in danh_sach()
        if t["dang_hien"] and t["con_hop_le"]
    ]
