"""Hủy chuyến chưa khởi hành do bất khả kháng + cảnh báo khẩn khi xe đã quay về sai điểm (chốt 12/12/2026)."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.services import dieu_do_service as dd
from app.services import su_co_giua_duong_service as svc
from app.utils.loi import GiaTriLoi

HN, BH = "diem-ha-noi", "diem-bac-ha"


def _chuyen(**ghi_de):
    c = {"id": "c-ve", "ma": "T002-VE", "trang_thai": "chua_khoi_hanh", "diem_di_id": BH, "ten_diem_di": "Bắc Hà",
         "bien_so_xe": "24B3-13333", "bien_so_xe_thuc_te": None, "ma_chuyen_quay_ve_truoc": "T002-DI",
         "diem_quay_ve_id": HN, "ten_diem_quay_ve": "Hà Nội"}
    c.update(ghi_de)
    return c


# ---------------------------------------------------------------- cảnh báo khẩn: xe quay về sai điểm
def test_xe_quay_ve_ha_noi_khong_chay_duoc_chuyen_tu_bac_ha():
    c = _chuyen()
    assert dd.xe_da_quay_ve_sai_diem(c)
    nd = dd.noi_dung_xe_quay_ve(c)
    assert "24B3-13333" in nd and "Hà Nội" in nd and "Bắc Hà" in nd and "T002-DI" in nd


def test_xe_quay_ve_dung_diem_xuat_phat_thi_khong_canh_bao():
    assert not dd.xe_da_quay_ve_sai_diem(_chuyen(diem_di_id=HN))


def test_chuyen_truoc_khong_phai_quay_ve_thi_khong_canh_bao():
    assert not dd.xe_da_quay_ve_sai_diem(_chuyen(ma_chuyen_quay_ve_truoc=None, diem_quay_ve_id=None))


@pytest.mark.parametrize("trang_thai", ["dang_chay", "hoan_thanh", "da_huy"])
def test_chi_xet_chuyen_chua_khoi_hanh(trang_thai):
    assert not dd.xe_da_quay_ve_sai_diem(_chuyen(trang_thai=trang_thai))


# ---------------------------------------------------------------- hủy trước giờ chạy: điều kiện
NGUOI = SimpleNamespace(id="dd-1", vai_tro="dieu_do_vien")


def _huy(chuyen, ly_do="Sạt lở đèo"):
    with patch.object(dd, "_chuyen_trong_pham_vi", return_value=chuyen), \
         patch.object(svc.repo, "huy_truoc_gio_chay", return_value=([], 0, [])) as huy, \
         patch.object(svc.repo, "anh_chup_truoc_khi_huy", return_value={"ve": [], "don": []}), \
         patch.object(svc, "bao_cac_vai_tro_khi_huy"), \
         patch.object(svc.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", return_value=[]), \
         patch.object(svc, "_bao_phu_xe"), patch.object(svc, "_ghi"):
        return svc.huy_truoc_gio_chay(NGUOI, "c-ve", ly_do), huy


@pytest.mark.parametrize("trang_thai", ["dang_chay", "gap_su_co", "hoan_thanh", "da_huy"])
def test_chi_huy_duoc_chuyen_chua_khoi_hanh(trang_thai):
    with pytest.raises(GiaTriLoi, match="chưa khởi hành"):
        _huy(_chuyen(trang_thai=trang_thai, xe_id="x1", gio_khoi_hanh=None))


@pytest.mark.parametrize("ly_do", ["", "   ", None])
def test_bat_buoc_ly_do(ly_do):
    with pytest.raises(GiaTriLoi, match="lý do"):
        _huy(_chuyen(xe_id="x1"), ly_do)


def test_huy_hop_le_goi_repo_voi_ly_do_da_cat_khoang_trang():
    import datetime
    kq, huy = _huy(_chuyen(xe_id="x1", gio_khoi_hanh=datetime.datetime(2026, 12, 13, 6, tzinfo=datetime.timezone.utc)), "  Sạt lở đèo  ")
    huy.assert_called_once_with("c-ve", "Sạt lở đèo", "dd-1")
    assert "Đã hủy chuyến T002-VE" in kq["thong_bao"]


# ---------------------------------------------------------------- báo các vai trò khi hủy (12/12/2026)
def _bao(quay_ve, ve, don, hoan, so_vnpay=0, quay=None, gui_hang=None, dd_tuyen=("dd-1", "dd-2")):
    da_gui = []
    with patch.object(svc, "_gui_an_toan", lambda ids, nd, duong_dan=None: da_gui.append((sorted(map(str, ids)), nd))), \
         patch.object(svc.repo, "nhan_vien_theo_vai_tro_tai_diem",
                      lambda vt, ds: (quay or {}) if vt == "nhan_vien_quay_ve" else (gui_hang or {})), \
         patch("app.repositories.nguoi_dung_repository.tim_theo_id", return_value={"ho_ten": "Điều độ A"}), \
         patch("app.repositories.nguoi_dung_repository.danh_sach_id_theo_vai_tro", lambda vt, chi_dang_hoat_dong=False: [f"{vt}-1"]), \
         patch("app.services.dieu_do_service.nguoi_nhan_thong_bao_cua_tuyen", lambda t: list(dd_tuyen)):
        import datetime
        c = {"id": "c1", "ma": "T002-VE", "tuyen_id": "t1", "gio_khoi_hanh": datetime.datetime(2026, 12, 13, tzinfo=datetime.timezone.utc)}
        svc.bao_cac_vai_tro_khi_huy(c, "dd-1", quay_ve, "Sạt lở", {"ve": ve, "don": don}, hoan, so_vnpay)
    return da_gui


VE_VANG_LAI = {"ma_ve": "V2", "so_ghe": 2, "trang_thai": "da_thanh_toan", "gia": 400000, "khach_hang_id": None, "diem_don_id": "vp-bh",
               "ten_diem_don": "Bắc Hà", "van_phong_thu_id": None, "ho_ten": "Vãng Lai", "so_dien_thoai": "0911222333"}
DON = {"ma_van_don": "DH-1", "diem_gui_id": "vp-hn", "diem_nhan_id": "vp-bh", "ten_diem_nhan": "Bắc Hà", "ten_diem_gui": "Hà Nội"}


def test_quay_ve_bao_ca_van_phong_gui_va_nhan_cua_don_tren_xe():
    gui = _bao(True, [], [DON], [], gui_hang={"vp-bh": ["gh-nhan"], "vp-hn": ["gh-gui"]})
    nd = {tuple(ids): n for ids, n in gui}
    assert "KHÔNG tới" in nd[("gh-nhan",)] and "chở về" in nd[("gh-gui",)]


def test_huy_truoc_gio_chi_bao_van_phong_nhan_cua_don():
    gui = _bao(False, [], [DON], [], gui_hang={"vp-bh": ["gh-nhan"], "vp-hn": ["gh-gui"]})
    assert not any(ids == ["gh-gui"] for ids, _ in gui)


def test_quay_ve_diem_don_nhan_danh_sach_khach_vang_lai():
    gui = _bao(False, [VE_VANG_LAI], [], [VE_VANG_LAI], quay={"vp-bh": ["qv-1"]})
    nd = dict((tuple(ids), n) for ids, n in gui)[("qv-1",)]
    assert "0911222333" in nd and "ghế 2" in nd and "hoàn 100%" in nd


def test_khong_co_quay_ve_thi_khach_vang_lai_vao_thong_bao_quan_ly():
    gui = _bao(False, [VE_VANG_LAI], [], [VE_VANG_LAI], quay={})
    ql = dict((tuple(ids), n) for ids, n in gui)[("quan_ly-1",)]
    assert "0911222333" in ql and "người hủy: Điều độ A" in ql and "800" not in ql


def test_ke_toan_chi_nhan_khi_con_ve_cho_hoan_thu_cong():
    assert any(ids == ["ke_toan-1"] for ids, _ in _bao(False, [VE_VANG_LAI], [], [VE_VANG_LAI], so_vnpay=0))
    assert not any(ids == ["ke_toan-1"] for ids, _ in _bao(False, [VE_VANG_LAI], [], [VE_VANG_LAI], so_vnpay=1))


def test_bao_dieu_do_khac_tru_nguoi_huy():
    gui = _bao(False, [], [], [])
    assert any(ids == ["dd-2"] for ids, _ in gui) and not any("dd-1" in ids for ids, _ in gui)
