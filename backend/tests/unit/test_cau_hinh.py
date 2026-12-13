"""Cấu hình chung — hotline chung của nhà xe (bảng cau_hinh_he_thong)."""

import datetime

import pytest

from app.services import cau_hinh_service as s
from app.utils.loi import GiaTriLoi


@pytest.fixture
def kho(monkeypatch):
    ghi = {"dong": [], "ghi": []}
    monkeypatch.setattr(s.repo, "doc_tat_ca", lambda: list(ghi["dong"]))

    def ghi_vao(khoa, gia_tri, nguoi):
        ghi["ghi"].append((khoa, gia_tri, nguoi))
        ghi["dong"] = [{"khoa": khoa, "gia_tri": gia_tri, "ten_nguoi_sua": "Quản lý A",
                        "thoi_gian_sua": datetime.datetime(2026, 12, 15, 3, 0, tzinfo=datetime.timezone.utc)}]
    monkeypatch.setattr(s.repo, "ghi", ghi_vao)
    return ghi


def test_chua_co_dong_thi_dung_mac_dinh(kho):
    assert s.doc_cong_khai() == {"hotline": "0123459999"}
    assert s.doc_quan_ly()["hotline"] == {"gia_tri": "0123459999", "ten_nguoi_sua": None, "thoi_gian_sua": None}


@pytest.mark.parametrize("nhap, luu", [
    ("0912345678", "0912345678"),
    ("0912 345 678", "0912345678"),
    ("1900.1234", "19001234"),
    ("024-3825-1234", "02438251234"),
])
def test_sua_hotline_chuan_hoa(kho, nhap, luu):
    kq = s.sua_hotline(nhap, "ql-1")
    assert kho["ghi"] == [("hotline", luu, "ql-1")]
    assert kq["hotline"]["gia_tri"] == luu and kq["hotline"]["ten_nguoi_sua"] == "Quản lý A"
    assert s.doc_cong_khai() == {"hotline": luu}


@pytest.mark.parametrize("nhap", ["", "   ", "1234567", "012345678901", "09123abc78", "+84912345678"])
def test_sua_hotline_khong_hop_le(kho, nhap):
    with pytest.raises(GiaTriLoi):
        s.sua_hotline(nhap, "ql-1")
    assert kho["ghi"] == []


def test_cong_khai_khong_lo_nguoi_sua(kho):
    s.sua_hotline("0912345678", "ql-1")
    assert set(s.doc_cong_khai()) == {"hotline"}
