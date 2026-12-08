"""Thống kê quầy vé (chốt 08/12/2026): phạm vi văn phòng / của tôi, kỳ so sánh, 3 tab, khoản thu phân trang."""

from datetime import date
from types import SimpleNamespace

import pytest

from app.repositories import thong_ke_quay_repository as repo
from app.services import thong_ke_quay_service as service
from app.utils.loi import GiaTriLoi

NV = SimpleNamespace(id="staff-1", van_phong_id="office-1")
NGAY = date(2026, 12, 8)


@pytest.fixture
def goi(monkeypatch):
    """Thay mọi hàm repo bằng hàm ghi lại tham số p được truyền vào."""
    ghi = []
    monkeypatch.setattr(service, "lay_van_phong", lambda nd: {"id": "office-1", "ten": "Bến xe Mỹ Đình"})
    for ten in ("tong_thu", "tong_ban", "tong_dang_cho", "cho_thu_hom_nay", "chuyen_hom_nay", "thu_theo_nhan_vien",
                "ban_theo_kenh", "ban_theo_gio", "ban_theo_tuyen", "ban_theo_nhan_vien"):
        monkeypatch.setattr(repo, ten, lambda p, _t=ten: ghi.append((_t, dict(p))) or {"ham": _t})
    monkeypatch.setattr(repo, "chuoi_thu", lambda p, dv: ghi.append(("chuoi_thu", dict(p), dv)) or [])
    monkeypatch.setattr(repo, "khoan_thu", lambda p, t, k: ghi.append(("khoan_thu", dict(p), t, k)) or {"tong_so": 0, "ds": []})
    return ghi


def test_pham_vi_van_phong_va_cua_toi(goi):
    service.thong_ke(NV, "thu-tien", NGAY, NGAY)
    assert goi[0][1] == {"tu": NGAY, "den": NGAY, "vp": "office-1", "nv": None}
    goi.clear()
    service.thong_ke(NV, "thu-tien", NGAY, NGAY, pham_vi="cua_toi")
    assert goi[0][1]["nv"] == "staff-1" and goi[0][1]["vp"] == "office-1"


def test_ky_so_sanh_mac_dinh_la_doan_lien_truoc(goi):
    kq = service.thong_ke(NV, "ban-ve", date(2026, 12, 1), date(2026, 12, 7))
    hien_tai, truoc = [x[1] for x in goi if x[0] == "tong_ban"]
    assert (hien_tai["tu"], hien_tai["den"]) == (date(2026, 12, 1), date(2026, 12, 7))
    assert (truoc["tu"], truoc["den"]) == (date(2026, 11, 24), date(2026, 11, 30))
    assert kq["ky"]["don_vi"] == "ngay" and kq["pham_vi"] == "van_phong"


def test_mot_ngay_chuoi_theo_gio(goi):
    service.thong_ke(NV, "tong-quan", NGAY, NGAY)
    assert next(x for x in goi if x[0] == "chuoi_thu")[2] == "gio"


@pytest.mark.parametrize("tab, khoa", [
    ("tong-quan", {"thu", "ban", "dang_cho", "cho_thu_hom_nay", "chuyen_hom_nay", "chuoi_thu"}),
    ("thu-tien", {"thu", "chuoi_thu", "theo_nhan_vien", "khoan_thu"}),
    ("ban-ve", {"ban", "theo_kenh", "theo_gio", "theo_tuyen", "theo_nhan_vien"}),
])
def test_moi_tab_tra_du_khoi(goi, tab, khoa):
    kq = service.thong_ke(NV, tab, NGAY, NGAY)
    assert khoa <= set(kq) and kq["van_phong"]["ten"] == "Bến xe Mỹ Đình"


@pytest.mark.parametrize("tham_so", [
    {"tab": "xyz"},
    {"pham_vi": "ca_he_thong"},
    {"tu_ngay": date(2025, 1, 1)},  # quá 1 năm
    {"tu_ngay": date(2026, 12, 9)},  # bắt đầu sau kết thúc
])
def test_tham_so_sai(goi, tham_so):
    d = {"tab": "tong-quan", "tu_ngay": date(2026, 12, 1), "den_ngay": NGAY, **tham_so}
    with pytest.raises(GiaTriLoi):
        service.thong_ke(NV, d["tab"], d["tu_ngay"], d["den_ngay"], pham_vi=d.get("pham_vi", "van_phong"))


def test_khoan_thu_phan_trang(goi):
    kq = service.khoan_thu(NV, NGAY, NGAY, trang=3, kich_thuoc_trang=50, pham_vi="cua_toi")
    assert goi[-1][2:] == (3, 50) and goi[-1][1]["nv"] == "staff-1"
    assert kq["trang"] == 3 and kq["kich_thuoc_trang"] == 50
    with pytest.raises(GiaTriLoi):
        service.khoan_thu(NV, NGAY, NGAY, kich_thuoc_trang=5001)


def test_sql_tien_quay_theo_van_phong_thu_khong_theo_diem_don():
    # Đổi điểm đón sau khi thu không được làm tiền "chuyển két": phạm vi văn phòng lọc theo van_phong_thu_id
    assert "v.van_phong_thu_id = %(vp)s::uuid" in repo.PHAM_VI_THU
    assert "diem_don_id" not in repo.PHAM_VI_THU
    assert "v.nhan_vien_thu_id = %(nv)s::uuid" in repo.PHAM_VI_THU
