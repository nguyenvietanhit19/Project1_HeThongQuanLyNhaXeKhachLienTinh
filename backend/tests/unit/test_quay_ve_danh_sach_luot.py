"""Trang Tra cứu của quầy: danh sách lượt vé (mã đặt chỗ) mới đặt nhất trước, phân trang, bộ lọc."""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.repositories import quay_ve_repository as repo_module
from app.services import quay_ve_service as service
from app.utils.loi import GiaTriLoi

USER = SimpleNamespace(id="staff-1", van_phong_id="office-1")
SAU = datetime.now(timezone.utc) + timedelta(days=1)


def _ve(ma_ve, ma_dat_cho, so_ghe, trang_thai="da_thanh_toan", **k):
    return {
        "id": ma_ve, "ma_ve": ma_ve, "ma_dat_cho": ma_dat_cho, "so_ghe": so_ghe, "gia": 100000, "trang_thai": trang_thai,
        "gio_khoi_hanh": SAU, "gio_don_du_kien": SAU, "han_giu_cho_den": None, "la_ve_dat_coc": False,
        "loai_hinh_thanh_toan": "thanh_toan_tai_quay", "trang_thai_chuyen": "chua_khoi_hanh", "dang_hoan": False,
        "kenh_ban": None, "ten_khach": "Lê Cường", "sdt_khach": "0911000003", "diem_don_id": "office-1", **k,
    }


@pytest.fixture
def setup(monkeypatch):
    goi = {}
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1"})

    def danh_sach(*args):
        goi["repo"] = args
        return {"tong_so": 12, "dem_trang_thai": {"tat_ca": 12},
                "cac_luot": [{"ma_dat_cho": "DC_MOI", "dat_luc": "t2"}, {"ma_dat_cho": "DC_CU", "dat_luc": "t1"}]}

    def ve_cua_cac_luot(vp, cac_ma):
        goi["ve"] = (vp, cac_ma)
        return [
            _ve("V3", "DC_CU", "A1", kenh_ban="hotline"),
            _ve("V2", "DC_MOI", "B10", "giu_cho"),
            _ve("V1", "DC_MOI", "B9", "giu_cho"),
            _ve("V0", "DC_MOI", "B2"),
        ]

    monkeypatch.setattr(service.repo, "danh_sach_luot", danh_sach)
    monkeypatch.setattr(service.repo, "ve_cua_cac_luot", ve_cua_cac_luot)
    return goi


def test_nhom_theo_luot_giu_thu_tu_va_tinh_can_thu(setup):
    kq = service.danh_sach_luot(USER, tu_khoa="  cuong ", trang=2, kich_thuoc_trang=10)

    assert setup["repo"][1] == "cuong" and setup["repo"][-2:] == (2, 10)
    assert setup["ve"] == ("office-1", ["DC_MOI", "DC_CU"])
    assert kq["tong_so"] == 12 and kq["trang"] == 2
    assert [l["ma_dat_cho"] for l in kq["luot"]] == ["DC_MOI", "DC_CU"]
    moi, cu = kq["luot"]
    assert [v["so_ghe"] for v in moi["ve"]] == ["B2", "B9", "B10"]  # xếp ghế theo số tự nhiên
    assert moi["so_ve"] == 3 and moi["tong_tien"] == 300000
    assert moi["so_ve_can_thu"] == 2 and moi["tong_can_thu"] == 200000 and moi["co_the_in"]
    assert cu["kenh_ban"] == "hotline" and cu["so_ve_can_thu"] == 0


def test_tu_khoa_rong_thanh_none(setup):
    service.danh_sach_luot(USER, tu_khoa="   ")
    assert setup["repo"][1] is None


def test_chan_khoang_ngay_nguoc(setup):
    with pytest.raises(GiaTriLoi):
        service.danh_sach_luot(USER, tu_ngay=date(2026, 12, 9), den_ngay=date(2026, 12, 1))


def test_bo_dau_tim_ten():
    assert repo_module.bo_dau("Lê Văn CƯỜNG Đạt") == "le van cuong dat"
    assert len(repo_module._CO_DAU) == len(repo_module._KHONG_DAU)


# ---- Hủy giữ chỗ: chọn vé nào hủy vé đó ----

@pytest.fixture
def huy(monkeypatch):
    goi = {}
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1"})
    monkeypatch.setattr(service.dat_ve_service, "con_truoc_moc_chot", lambda *_: True)
    monkeypatch.setattr(service.repo, "tra_cuu", lambda vp, ma_dat_cho=None, sdt=None: [
        _ve("V1", "DC1", "A1", "giu_cho"), _ve("V2", "DC1", "A2", "giu_cho"), _ve("V3", "DC1", "A3", "giu_cho"),
        _ve("V4", "DC1", "A4"),  # đã thanh toán, phải giữ nguyên
    ])

    def huy_ve_quay(ma, vp, so_ve, ids):
        goi["huy"] = (ma, vp, so_ve, ids)
        return so_ve

    monkeypatch.setattr(service.lock_repo, "huy_ve_quay", huy_ve_quay)
    return goi


def test_huy_chi_cac_ve_da_chon(huy):
    kq = service.huy_dat_cho(USER, "DC1", ["V1", "V3"])
    assert huy["huy"] == ("DC1", None, 2, ["V1", "V3"])  # hủy từ xa: không giới hạn văn phòng
    assert kq == {"ma_dat_cho": "DC1", "so_ve_da_huy": 2, "ghe_da_huy": ["A1", "A3"]}


def test_huy_khong_chon_thi_huy_moi_ve_giu_cho_va_khong_dung_ve_da_tra(huy):
    service.huy_dat_cho(USER, "DC1")
    assert huy["huy"][3] == ["V1", "V2", "V3"]


@pytest.mark.parametrize("ids", [["V4"], ["V1", "KHONG_CO"]])
def test_chan_chon_ve_khong_con_giu_cho(huy, ids):
    with pytest.raises(GiaTriLoi):
        service.huy_dat_cho(USER, "DC1", ids)
    assert "huy" not in huy


def test_chan_khi_qua_moc_huy(huy, monkeypatch):
    monkeypatch.setattr(service.dat_ve_service, "con_truoc_moc_chot", lambda *_: False)
    with pytest.raises(GiaTriLoi, match="Đã qua thời điểm"):
        service.huy_dat_cho(USER, "DC1", ["V1"])


# ---- Đổi điểm đón / trả ----

@pytest.mark.parametrize(("trang_thai", "chuyen", "han", "duoc"), [
    ("da_thanh_toan", "chua_khoi_hanh", None, True),
    ("giu_cho", "chua_khoi_hanh", None, True),
    ("giu_cho", "chua_khoi_hanh", "qua_han", False),
    ("da_thanh_toan", "dang_chay", None, False),
    ("da_len_xe", "dang_chay", None, False),
    ("da_huy", "chua_khoi_hanh", None, False),
])
def test_co_the_doi_diem(trang_thai, chuyen, han, duoc):
    han_giu = datetime.now(timezone.utc) - timedelta(minutes=1) if han else None
    v = service._dung_ve(_ve("V1", "DC1", "A1", trang_thai, trang_thai_chuyen=chuyen, han_giu_cho_den=han_giu,
                             gio_thanh_toan=None, gio_huy=None, ma_tham_chieu_vnpay=None))
    assert v["co_the_doi_diem"] is duoc


def test_doi_diem_goi_dung_nhan_vien(monkeypatch):
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1"})
    goi = {}
    monkeypatch.setattr(service.lock_repo, "doi_diem_ve", lambda *a: goi.setdefault("a", a) and {"ok": True})
    service.doi_diem_ve(USER, "ve-1", "don-2", "tra-2")
    assert goi["a"] == ("ve-1", None, "staff-1", "don-2", "tra-2")  # đổi điểm từ xa: mọi văn phòng
