"""Quản lý giám sát, không làm thay điều độ viên (chốt 29/11/2026): nút "Nhắc điều độ viên phụ trách" + phân quyền."""

import datetime
import uuid

import pytest
from fastapi import HTTPException

from app.middleware.auth_middleware import NguoiDungHienTai
from app.routes import dieu_do as dieu_do_route
from app.services import chuyen_service as svc
from app.utils.loi import GiaTriLoi

GIO = datetime.datetime(2026, 11, 29, 3, 30, tzinfo=datetime.timezone.utc)  # 10:30 giờ VN


def _chuyen(**k):
    c = {"id": "c1", "ma": "T002-LX005-261129-1030-DI", "tuyen_id": "t1", "ma_tuyen": "T002", "ten_tuyen": "Hà Nội - Bắc Hà",
         "gio_khoi_hanh": GIO, "trang_thai": "chua_khoi_hanh", "xe_id": None, "dang_hoan": False, "chu_trinh_id": "ct-1"}
    c.update(k)
    return c


@pytest.fixture
def gia(monkeypatch):
    kq = {"gui": [], "nhat_ky": [], "chuyen": _chuyen(), "ddv": [{"id": "d1", "ho_ten": "An"}, {"id": "d2", "ho_ten": "Bình"}]}
    monkeypatch.setattr(svc.repo, "tim_chuyen_theo_id_ql", lambda _id: kq["chuyen"])
    monkeypatch.setattr(svc.phan_cong_repo, "danh_sach_dieu_do_vien_cua_tuyen", lambda _t: kq["ddv"])
    monkeypatch.setattr(svc.thong_bao, "gui", lambda nguoi, nd, duong_dan=None: kq["gui"].append((nguoi, nd, duong_dan)))
    monkeypatch.setattr(svc.nhat_ky_admin_repo, "ghi", lambda *a: kq["nhat_ky"].append(a))
    return kq


def test_nhac_gui_dung_dieu_do_vien_phu_trach_kem_duong_dan_chu_trinh(gia):
    kq = svc.nhac_dieu_do_vien("c1", "ql-1", "  gọi xe thuê ngoài  ")
    assert kq == {"nguoi_nhan": ["An", "Bình"]}
    assert [g[0] for g in gia["gui"]] == ["d1", "d2"]
    nd = gia["gui"][0][1]
    assert "chưa được gán xe" in nd and "10:30 29/11" in nd and "Ghi chú: gọi xe thuê ngoài" in nd
    assert gia["gui"][0][2] == "/nhan-vien/dieu-do/gan-xe.html?chu_trinh=ct-1"
    assert gia["nhat_ky"][0][:4] == ("ql-1", "nhac_dieu_do_vien", "chuyen_xe", "c1")


@pytest.mark.parametrize("sua, ly_do", [
    ({"dang_hoan": True}, "đang hoãn"),
    ({"trang_thai": "gap_su_co", "xe_id": "x"}, "đang gặp sự cố"),
])
def test_ly_do_theo_tinh_trang_chuyen(gia, sua, ly_do):
    gia["chuyen"] = _chuyen(**sua)
    svc.nhac_dieu_do_vien("c1", "ql-1", None)
    assert ly_do in gia["gui"][0][1] and "Ghi chú" not in gia["gui"][0][1]


def test_tuyen_chua_co_dieu_do_vien_thi_bao_phan_cong(gia):
    gia["ddv"] = []
    with pytest.raises(GiaTriLoi, match="chưa có điều độ viên phụ trách"):
        svc.nhac_dieu_do_vien("c1", "ql-1", None)
    assert not gia["gui"] and not gia["nhat_ky"]


def test_chuyen_da_ket_thuc_khong_nhac(gia):
    gia["chuyen"] = _chuyen(trang_thai="hoan_thanh")
    with pytest.raises(GiaTriLoi):
        svc.nhac_dieu_do_vien("c1", "ql-1", None)


def test_duong_dan_cho_quan_ly_la_trang_chuyen_cua_quan_ly():
    assert svc.duong_dan_chuyen_quan_ly("ct-9") == "/nhan-vien/quan-ly/chuyen.html?chu_trinh=ct-9"
    assert svc.duong_dan_chuyen_quan_ly(None) == "/nhan-vien/quan-ly/chuyen.html"


def test_api_dieu_do_chi_cho_dieu_do_vien():
    """Quản lý không còn gọi được API của trang Gán xe (gán / đổi xe) — chỉ điều độ viên."""
    kiem_tra = dieu_do_route.NguoiGan.__metadata__[0].dependency
    nguoi = lambda vt: NguoiDungHienTai(id=str(uuid.uuid4()), vai_tro=vt)  # noqa: E731
    assert kiem_tra(nguoi("dieu_do_vien")).vai_tro == "dieu_do_vien"
    for vt in ("quan_ly", "quan_ly_nhan_su", "phu_xe"):
        with pytest.raises(HTTPException) as loi:
            kiem_tra(nguoi(vt))
        assert loi.value.status_code == 403
