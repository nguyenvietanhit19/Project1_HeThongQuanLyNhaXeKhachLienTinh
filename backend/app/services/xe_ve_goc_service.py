"""Xe chạy thay về văn phòng gốc (chốt 13/12/2026, hệ thống tự quyết).

Khi một xe THÔI chạy thay — điều độ viên "Trả về xe gốc", hoặc xe hoàn thành chuyến chạy thay cuối cùng của nó:
- còn chuyến chưa khởi hành được gán cho xe ⇒ xe ở lại chạy tiếp (vị trí vẫn tính theo lịch như cũ);
- không còn ⇒ xe chạy rỗng về văn phòng gốc: rời điểm cuối lúc xong chuyến cuối (không sớm hơn bây giờ), tới sau thời gian chạy giữa 2 điểm
  trên tuyến của chuyến cuối (không cùng tuyến thì lấy thời gian cả tuyến) — ghi mốc `xe.co_mat_o_goc_tu` (xem dieu_do_service.vi_tri_xe).
"""

import datetime
import logging

from app.repositories import dieu_do_repository as repo

logger = logging.getLogger(__name__)


def sau_khi_thoi_chay_thay(xe_id: str, loai_tru_ids: list[str], bay_gio: datetime.datetime) -> dict:
    """Xe `xe_id` sau khi thôi chạy các chuyến `loai_tru_ids` (chưa ghi gì): {xe_id, bien_so, ten_diem_goc, ve_goc, tu_diem, toi_luc,
    chuyen_ke_tiep}."""
    xe = repo.lay_xe(xe_id) or {}
    kq = {"xe_id": xe_id, "bien_so": xe.get("bien_so"), "ten_diem_goc": xe.get("ten_diem_goc"), "ve_goc": False,
          "tu_diem": None, "toi_luc": None, "chuyen_ke_tiep": None}
    ds = repo.chuyen_cua_xe_ngoai(xe_id, loai_tru_ids)
    if ds["ke_tiep"]:
        k = ds["ke_tiep"]
        kq["chuyen_ke_tiep"] = {"ma": k["ma"], "gio_khoi_hanh": k["gio_khoi_hanh"], "ten_diem_di": k["ten_diem_di"]}
        return kq
    kq["ve_goc"] = True
    cuoi = ds["cuoi"]
    if not cuoi:
        kq["toi_luc"] = bay_gio
        return kq
    roi_luc = max(cuoi.get("gio_hoan_thanh") or cuoi["gio_ket_thuc"], bay_gio)
    phut = 0
    if str(cuoi["diem_den_id"]) != str(xe.get("diem_goc_id")):
        phut = repo.phut_giua_hai_diem(str(cuoi["tuyen_id"]), str(cuoi["diem_den_id"]), str(xe.get("diem_goc_id")))
        if phut is None:
            phut = cuoi["tong_phut"] or 0
        kq["tu_diem"] = cuoi["ten_diem_den"]
    kq["toi_luc"] = roi_luc + datetime.timedelta(minutes=phut)
    return kq


def ghi_neu_ve_goc(kq: dict) -> None:
    if kq["ve_goc"]:
        repo.dat_co_mat_o_goc(kq["xe_id"], kq["toi_luc"])


def sau_khi_hoan_thanh_chuyen(chuyen: dict) -> None:
    """Chuyến vừa hoàn thành mà do xe chạy thay chạy: xe đó hết chuyến được gán thì tự chạy về văn phòng gốc. Lỗi chỉ ghi log — không
    làm hỏng việc phụ xe xác nhận tới điểm cuối."""
    xe_id = chuyen.get("xe_thuc_te_id")
    if not xe_id or str(xe_id) == str(chuyen.get("xe_id")):
        return
    try:
        ghi_neu_ve_goc(sau_khi_thoi_chay_thay(str(xe_id), [], datetime.datetime.now(datetime.timezone.utc)))
    except Exception:
        logger.exception("Không ghi được mốc xe chạy thay về văn phòng gốc (chuyến %s)", chuyen.get("id"))
