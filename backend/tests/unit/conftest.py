"""Fixture dùng chung cho unit test.

`da_gui_thong_bao`: thay thế hàm gửi thông báo cho khách bằng 1 danh sách ghi lại các lần gọi (người nhận, nội dung, ve_id) —
tự áp dụng cho MỌI test (autouse) để không test nào vô tình ghi vào DB thật hoặc đẩy WebSocket. Test cần kiểm tra thông báo thì
nhận fixture này làm tham số và đọc danh sách.
"""

import pytest

from app.repositories import chuyen_xe_repository, nhat_ky_dieu_do_repository, su_kien_chuyen_repository
from app.services import thong_bao_khach_service


@pytest.fixture(autouse=True)
def da_gui_thong_bao(monkeypatch):
    da_gui: list[tuple] = []
    monkeypatch.setattr(thong_bao_khach_service, "gui", lambda nguoi_nhan_id, noi_dung, ve_id=None, duong_dan=None: da_gui.append((nguoi_nhan_id, noi_dung, ve_id)))
    return da_gui


@pytest.fixture(autouse=True)
def dien_bien(monkeypatch):
    """Diễn biến chuyến (su_kien_chuyen) không ghi DB thật: `dien_bien["ghi"]` = các lần ghi (chuyen_ids, loai, noi_dung, nguoi_id);
    test cần thì đặt `dien_bien["phu_xe_cua_xe"][xe_id] = [id tài khoản]` / `dien_bien["dieu_do_vien"]`."""
    kq = {"ghi": [], "phu_xe_cua_xe": {}, "dieu_do_vien": []}
    monkeypatch.setattr(su_kien_chuyen_repository, "ghi", lambda ids, loai, nd, nguoi: kq["ghi"].append((list(ids), loai, nd, nguoi)))
    monkeypatch.setattr(su_kien_chuyen_repository, "theo_chuyen", lambda cid: [])
    monkeypatch.setattr(su_kien_chuyen_repository, "dieu_do_vien_lien_he", lambda tuyen_id: kq["dieu_do_vien"])
    monkeypatch.setattr(su_kien_chuyen_repository, "id_tai_khoan_phu_xe_cua_xe", lambda xe_id: kq["phu_xe_cua_xe"].get(str(xe_id), []))
    return kq


@pytest.fixture(autouse=True)
def xe_dang_ban(monkeypatch):
    """Chuyến khác đang giữ xe (đang chạy / gặp sự cố) — mặc định không có (xe rảnh). Test cần thì thêm dict vào danh sách trả về."""
    ds: list[dict] = []
    monkeypatch.setattr(chuyen_xe_repository, "chuyen_khac_dang_giu_xe",
                        lambda xe_ids, bo_qua=None: [b for b in ds if str(b.get("xe_chay_id")) in {str(x) for x in xe_ids} and str(b["id"]) != str(bo_qua)])
    return ds


@pytest.fixture(autouse=True)
def nhat_ky_dieu_do(monkeypatch):
    """Nhật ký điều độ không ghi DB thật: danh sách các lần ghi (nguoi_id, hanh_dong, chuyen_ids, noi_dung, chi_tiet)."""
    ds: list[tuple] = []
    monkeypatch.setattr(nhat_ky_dieu_do_repository, "ghi", lambda nguoi, hd, ids, nd, ct=None: ds.append((nguoi, hd, list(ids), nd, ct)) or len(ids))
    return ds
