"""Nhật ký thao tác điều độ viên (chốt 13/12/2026): ghi kèm mọi thao tác điều độ, ảnh chụp chi tiết khi hủy chuyến, phạm vi xem."""

import pytest

from app.middleware.auth_middleware import NguoiDungHienTai
from app.services import nhat_ky_dieu_do_service as nk
from app.services import su_co_giua_duong_service as sc
from app.utils.loi import CamTruyCap


def test_anh_chup_huy_tach_ve_hoan_vnpay_ke_toan_va_ve_huy_khong_hoan():
    anh = {
        "ve": [
            {"ma_ve": "V1", "so_ghe": "A1", "trang_thai": "da_thanh_toan", "ho_ten": "An", "so_dien_thoai": "0901"},
            {"ma_ve": "V2", "so_ghe": "A2", "trang_thai": "da_len_xe", "ho_ten": "Bình", "so_dien_thoai": "0902"},
            {"ma_ve": "V3", "so_ghe": "A3", "trang_thai": "giu_cho", "ho_ten": "Chi", "so_dien_thoai": "0903"},
        ],
        "don": [{"ma_van_don": "D1", "ten_diem_gui": "Mỹ Đình", "ten_diem_nhan": "Bắc Hà"}],
    }
    hoan = [{"ma_ve": "V1", "gia": 300000, "phuong_thuc_thanh_toan": "chuyen_khoan", "da_hoan_vnpay": True},
            {"ma_ve": "V2", "gia": 250000, "phuong_thuc_thanh_toan": "tien_mat"}]
    ct = nk.anh_chup_huy(anh, hoan, "Sạt lở", "huy_truoc_gio_chay")
    assert ct["ly_do"] == "Sạt lở" and ct["tong_tien_hoan"] == 550000 and ct["so_hoan_vnpay"] == 1
    assert [(v["ma_ve"], v["cach_hoan"], v["ho_ten"]) for v in ct["ve_hoan"]] == [("V1", "vnpay_tu_dong", "An"), ("V2", "cho_ke_toan", "Bình")]
    assert [v["ma_ve"] for v in ct["ve_huy_khong_hoan"]] == ["V3"]
    assert ct["don_hang"][0]["ma_van_don"] == "D1"


def test_ghi_an_toan_khong_lam_hong_thao_tac_khi_loi(monkeypatch):
    def loi(*a):
        raise RuntimeError("db hỏng")
    monkeypatch.setattr(nk.repo, "ghi", loi)
    nk.ghi_an_toan("u1", "gan_xe", ["c1"], "Gán xe")  # không ném lỗi ra ngoài


def test_ghi_dien_bien_su_co_cung_ghi_nhat_ky_kem_chi_tiet(nhat_ky_dieu_do):
    sc._ghi(["c1"], "huy_truoc_gio_chay", "Hủy", "u1", {"ly_do": "x"})
    assert nhat_ky_dieu_do == [("u1", "huy_truoc_gio_chay", ["c1"], "Hủy", {"ly_do": "x"})]


def test_pham_vi_xem(monkeypatch):
    goi = {}
    monkeypatch.setattr(nk.repo, "tim", lambda nguoi, *a: goi.setdefault("nguoi", []).append(nguoi) or ([], 0))
    nk.xem("ddv-1", "dieu_do_vien", nguoi_id="nguoi-khac")  # điều độ viên bị ép về chính mình
    nk.xem("ql-1", "quan_ly", nguoi_id="ddv-2")
    nk.xem("ql-1", "quan_ly")
    assert goi["nguoi"] == ["ddv-1", "ddv-2", None]
    with pytest.raises(CamTruyCap):
        nk.xem("px", "phu_xe")
