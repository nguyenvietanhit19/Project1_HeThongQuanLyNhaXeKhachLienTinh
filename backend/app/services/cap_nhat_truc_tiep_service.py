"""Cập nhật TRỰC TIẾP cho giao diện điều độ viên (chốt 07/12/2026): mỗi khi phụ xe đổi trạng thái hành trình của 1 chuyến (xuất phát,
bắt đầu di chuyển, tới điểm, khách lên / xuống, báo sự cố, chạy tiếp, báo trễ...) → gửi tín hiệu "chuyen_cap_nhat" qua WebSocket cho
điều độ viên phụ trách tuyến để trang Điều hành tải lại ngay, không đợi lượt tự làm mới 30 giây.
Chỉ là tín hiệu (không lưu thông báo, không hiện ở chuông). Lỗi gửi chỉ ghi log — không làm hỏng thao tác của phụ xe.
"""

import logging

from app.repositories import chuyen_xe_repository as chuyen_xe_repo
from app.repositories import nguoi_dung_repository as nguoi_dung_repo
from app.repositories import phan_cong_dieu_do_repository as phan_cong_repo
from app.services.websocket_manager import gui_su_kien_sync

logger = logging.getLogger(__name__)


def bao_chuyen_thay_doi(chuyen_id: str) -> None:
    try:
        c = chuyen_xe_repo.tim_theo_id(str(chuyen_id))
        if not c:
            return
        nguoi_nhan = phan_cong_repo.danh_sach_id_dieu_do_vien_cua_tuyen(str(c["tuyen_id"]))
        if not nguoi_nhan:  # tuyến chưa có ai phụ trách → mọi điều độ viên (như thông báo sự cố)
            nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("dieu_do_vien", chi_dang_hoat_dong=True)
        tin = {"loai": "chuyen_cap_nhat", "chuyen_id": str(c["id"]), "trang_thai": c["trang_thai"]}
        for nguoi_id in nguoi_nhan:
            gui_su_kien_sync(str(nguoi_id), tin)
    except Exception:  # noqa: BLE001
        logger.exception("Không gửi được tín hiệu cập nhật chuyến %s", chuyen_id)
