"""Khiếu nại hàng thiếu / hỏng bên trong kiện — KHIEU_NAI_DON_HANG_GUI.md (điều kiện lập, hạn 72 giờ, vòng đời biên bản, thông báo)."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.repositories import khieu_nai_repository as repo
from app.schemas.khieu_nai_schema import LapKhieuNaiRequest
from app.services import khieu_nai_service as svc
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongTimThay

_BAO_THAT = svc._bao  # lấy bản thật trước khi fixture tự động thay bằng bản ghi lại

VP_NHAN = str(uuid4())
VP_GUI = str(uuid4())
BAY_GIO = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)


def _don(**ghi_de):
    don = {
        "id": str(uuid4()), "ma_van_don": "DH-20261209-ABC123", "trang_thai": "da_giao", "diem_nhan_id": VP_NHAN, "diem_gui_id": VP_GUI,
        "ngay_giao": BAY_GIO - timedelta(hours=10), "gia_cuoc": 50000,
    }
    don.update(ghi_de)
    return don


def _yeu_cau(**ghi_de):
    du_lieu = {
        "loai": "hu_hong_ben_trong", "mo_ta": "2 chai thủy tinh bị vỡ", "da_xem_video_dong_hang": True, "da_xem_video_mo_hang": True,
        "ten_nguoi_khieu_nai": "Trần Thị B", "sdt_nguoi_khieu_nai": "0987654321", "so_giay_to_nguoi_khieu_nai": "001203004567", "ngan_hang": "Vietcombank",
        "so_tai_khoan": "0123456789", "ten_chu_tai_khoan": "TRAN THI B", "tien_den_bu": 300000,
    }
    du_lieu.update(ghi_de)
    return LapKhieuNaiRequest(**du_lieu)


def _bien_ban(trang_thai="cho_chi", **ghi_de):
    bb = {
        "id": str(uuid4()), "don_hang_id": str(uuid4()), "ma_van_don": "DH-20261209-ABC123", "trang_thai": trang_thai, "cuoc_don": 50000,
        "tien_hoan_cuoc": 50000, "tien_den_bu": 300000, "nhan_vien_lap_id": str(uuid4()), "ten_nguoi_khieu_nai": "Trần Thị B",
        "ngan_hang": "Vietcombank", "so_tai_khoan": "0123456789", "ten_chu_tai_khoan": "TRAN THI B", "so_bien_ban": "KN-20261209-0001",
    }
    bb.update(ghi_de)
    return bb


@pytest.fixture(autouse=True)
def co_dinh_gio_va_thong_bao():
    """Giờ cố định; thông báo không ghi DB — `thong_bao.append((danh sách người nhận, nội dung))`."""
    da_gui: list[tuple] = []
    with patch.object(svc, "_bay_gio", return_value=BAY_GIO), \
         patch.object(svc, "_bao", lambda ids, nd, don_id, ma, co_duong_dan=True, duong_dan_rieng=None: da_gui.append((list(ids), nd))), \
         patch("app.repositories.nguoi_dung_repository.danh_sach_id_theo_vai_tro", lambda vt, chi_dang_hoat_dong=False: [f"{vt}-1", f"{vt}-2"]), \
         patch("app.repositories.nguoi_dung_repository.tim_theo_id", lambda nid: {"ho_ten": "Nguyễn Gửi Hàng"}):
        yield da_gui


# ---------------------------------------------------------------- schema: phải xem đủ 2 video
def test_schema_thieu_video_mo_hang_bi_chan():
    with pytest.raises(ValidationError, match="video"):
        _yeu_cau(da_xem_video_mo_hang=False)


def test_schema_thieu_video_dong_hang_bi_chan():
    with pytest.raises(ValidationError, match="video"):
        _yeu_cau(da_xem_video_dong_hang=False)


@pytest.mark.parametrize("ghi_de", [{"so_tai_khoan": "12ab"}, {"mo_ta": "ngắn"}, {"sdt_nguoi_khieu_nai": "123"}, {"ngan_hang": ""},
                                     {"tien_den_bu": -1}, {"tien_den_bu": 10**12}])
def test_schema_chan_du_lieu_sai(ghi_de):
    with pytest.raises(ValidationError):
        _yeu_cau(**ghi_de)


# ---------------------------------------------------------------- điều kiện lập biên bản
def _lap(don, bien_ban_hieu_luc=None, van_phong=VP_NHAN, **tao_kq):
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don), \
         patch.object(repo, "tim_theo_don", return_value=bien_ban_hieu_luc), \
         patch.object(repo, "tao", return_value=_bien_ban(**tao_kq)) as tao:
        kq = svc.lap_bien_ban(don["id"], "nv-1", van_phong, _yeu_cau())
        return kq, tao


def test_lap_la_chot_luon_cho_ke_toan_chi_khong_cho_quan_ly(co_dinh_gio_va_thong_bao):
    """Lập biên bản = quản lý đã đồng ý bên ngoài, nhà xe nhận lỗi → thẳng 'chờ chi', đền bù nhập ngay, báo kế toán (không báo quản lý)."""
    kq, tao = _lap(_don())
    assert kq["trang_thai"] == "cho_chi" and kq["tong_tien_chi"] == 350000
    ghi = tao.call_args.args[0]
    assert ghi["nhan_vien_lap_id"] == "nv-1" and ghi["loai"] == "hu_hong_ben_trong" and ghi["tien_den_bu"] == 300000
    assert "50.000 đ" in ghi["ghi_chu_lich_su"] and "300.000 đ" in ghi["ghi_chu_lich_su"]
    assert len(co_dinh_gio_va_thong_bao) == 1
    nguoi_nhan, noi_dung = co_dinh_gio_va_thong_bao[0]
    assert nguoi_nhan == ["ke_toan-1", "ke_toan-2"] and "350.000 đ" in noi_dung and "Vietcombank 0123456789" in noi_dung
    assert "KN-20261209-0001" in noi_dung


def test_lap_den_bu_bang_0_van_hop_le():
    assert _yeu_cau(tien_den_bu=0).tien_den_bu == 0


def test_lap_thieu_den_bu_bi_tu_choi():
    du_lieu = _yeu_cau().model_dump()
    del du_lieu["tien_den_bu"]
    with pytest.raises(ValidationError):
        LapKhieuNaiRequest(**du_lieu)


def test_lap_chan_van_phong_khac():
    with pytest.raises(CamTruyCap, match="văn phòng nhận"):
        _lap(_don(), van_phong=VP_GUI)


def test_lap_chan_nhan_vien_chua_gan_van_phong():
    with pytest.raises(CamTruyCap):
        _lap(_don(), van_phong=None)


@pytest.mark.parametrize("trang_thai", ["cho_van_chuyen", "da_len_xe", "cho_lay", "qua_han_luu_kho", "da_huy"])
def test_lap_chi_cho_don_da_giao(trang_thai):
    with pytest.raises(GiaTriLoi, match="đã giao"):
        _lap(_don(trang_thai=trang_thai))


def test_lap_trong_han_72_gio_van_duoc():
    kq, _ = _lap(_don(ngay_giao=BAY_GIO - timedelta(hours=71, minutes=59)))
    assert kq["trang_thai"] == "cho_chi"


def test_lap_qua_72_gio_bi_chan():
    with pytest.raises(GiaTriLoi, match="quá hạn"):
        _lap(_don(ngay_giao=BAY_GIO - timedelta(hours=72, minutes=1)))


def test_lap_chan_khi_don_da_co_bien_ban():
    with pytest.raises(GiaTriLoi, match="đã có biên bản"):
        _lap(_don(), bien_ban_hieu_luc=_bien_ban())


def test_lap_chan_khi_hai_nguoi_lap_cung_luc():
    """Kiểm tra ở service lọt (cả hai cùng thấy chưa có biên bản) → chỉ mục duy nhất của DB chặn người thứ hai."""
    don = _don()
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don), \
         patch.object(repo, "tim_theo_don", return_value=None), \
         patch.object(repo, "tao", side_effect=repo.DonDaCoBienBan()):
        with pytest.raises(GiaTriLoi, match="đã có biên bản"):
            svc.lap_bien_ban(don["id"], "nv-1", VP_NHAN, _yeu_cau())


def test_lap_don_khong_ton_tai():
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=None):
        with pytest.raises(KhongTimThay):
            svc.lap_bien_ban(str(uuid4()), "nv-1", VP_NHAN, _yeu_cau())


# ---------------------------------------------------------------- xem khối Khiếu nại của đơn
def _xem(don, bien_ban=None, vai_tro="nhan_vien_gui_hang", van_phong=VP_NHAN):
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don), \
         patch.object(repo, "tim_theo_don", return_value=bien_ban), \
         patch.object(repo, "lich_su_theo_don", return_value=[]):
        return svc.lay_thong_tin_don(don["id"], vai_tro, van_phong)


def test_xem_nhan_vien_van_phong_nhan_lap_duoc():
    kq = _xem(_don())
    assert kq["co_the_lap"] is True and kq["ly_do_khong_the_lap"] is None
    assert kq["han_khieu_nai_den"] == BAY_GIO - timedelta(hours=10) + timedelta(hours=72)


def test_xem_qua_han_khong_lap_duoc_kem_ly_do():
    kq = _xem(_don(ngay_giao=BAY_GIO - timedelta(days=5)))
    assert kq["co_the_lap"] is False and "quá hạn" in kq["ly_do_khong_the_lap"]


def test_xem_da_co_bien_ban_hien_bien_ban_va_khong_lap_them():
    kq = _xem(_don(), bien_ban=_bien_ban())
    assert kq["bien_ban"]["trang_thai"] == "cho_chi" and kq["co_the_lap"] is False


def test_xem_nhan_vien_van_phong_gui_xem_duoc_nhung_khong_lap():
    kq = _xem(_don(), van_phong=VP_GUI)
    assert kq["co_the_lap"] is False


def test_xem_nhan_vien_van_phong_la_bi_chan():
    with pytest.raises(CamTruyCap):
        _xem(_don(), van_phong=str(uuid4()))


def test_xem_quan_ly_khong_lap_duoc_nhung_xem_duoc():
    kq = _xem(_don(), vai_tro="quan_ly", van_phong=None)
    assert kq["co_the_lap"] is False and "nhân viên gửi hàng" in kq["ly_do_khong_the_lap"]


# ---------------------------------------------------------------- vòng đời: chờ chi → đã chi (không có bước quản lý xác nhận)
def test_khong_con_api_quan_ly_xac_nhan():
    assert not hasattr(svc, "xac_nhan") and not hasattr(svc, "khong_xac_nhan")
    assert not hasattr(repo, "xac_nhan") and not hasattr(repo, "khong_xac_nhan")


def test_da_chi_hoan_tat_va_bao_nhan_vien(co_dinh_gio_va_thong_bao):
    cho = _bien_ban("cho_chi", tien_hoan_cuoc=50000, tien_den_bu=100000, dang_chuyen_khoan_boi="kt-1")
    xong = _bien_ban("hoan_tat", id=cho["id"], tien_hoan_cuoc=50000, tien_den_bu=100000)
    with patch.object(repo, "tim_theo_id", return_value=cho), patch.object(repo, "da_chi", return_value=xong) as chi:
        kq = svc.da_chi(cho["id"], "kt-1", "FT2612091234")
    chi.assert_called_once_with(cho["id"], "kt-1", "FT2612091234")
    assert kq["tong_tien_chi"] == 150000
    assert "FT2612091234" in co_dinh_gio_va_thong_bao[0][1] and "150.000 đ" in co_dinh_gio_va_thong_bao[0][1]


def test_da_chi_lan_hai_bi_chan():
    with patch.object(repo, "tim_theo_id", return_value=_bien_ban("hoan_tat")), patch.object(repo, "da_chi", return_value=None):
        with pytest.raises(GiaTriLoi, match="chuyển khoản xong"):
            svc.da_chi(str(uuid4()), "kt-1", "FT1")


def test_chi_tiet_bien_ban_kem_don_va_nhat_ky_chi_lo_cot_can_thiet():
    bb = _bien_ban()
    don = _don(id=uuid4(), ten_nguoi_gui="Ngô Minh C", ma_xac_nhan_nhan_hang="BI-MAT", sdt_nguoi_nhan="0911222333")
    nhat_ky = [{"id": uuid4(), "hanh_dong": "lap", "ghi_chu": None, "thoi_gian": BAY_GIO, "ten_nguoi_thuc_hien": "NV"}]
    with patch.object(repo, "tim_theo_id", return_value=bb), \
         patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don) as tim_don, \
         patch.object(repo, "lich_su_theo_don", return_value=nhat_ky) as tim_nk:
        kq = svc.chi_tiet_bien_ban(bb["id"])
    tim_don.assert_called_once_with(bb["don_hang_id"])
    tim_nk.assert_called_once_with(bb["don_hang_id"])
    assert kq["bien_ban"]["tong_tien_chi"] == 350000
    assert kq["don"]["ten_nguoi_gui"] == "Ngô Minh C" and kq["don"]["sdt_nguoi_nhan"] == "0911222333"
    assert isinstance(kq["don"]["id"], str) and "ma_xac_nhan_nhan_hang" not in kq["don"]
    assert kq["lich_su"][0]["hanh_dong"] == "lap" and isinstance(kq["lich_su"][0]["id"], str)


def test_chi_tiet_bien_ban_khong_ton_tai():
    with patch.object(repo, "tim_theo_id", return_value=None), pytest.raises(KhongTimThay):
        svc.chi_tiet_bien_ban(str(uuid4()))


def test_da_chi_phai_bat_dau_chuyen_khoan_truoc_va_chan_nguoi_khac():
    with patch.object(repo, "tim_theo_id", return_value=_bien_ban()), patch.object(repo, "da_chi") as chi:
        with pytest.raises(GiaTriLoi, match="Bắt đầu chuyển khoản"):
            svc.da_chi(str(uuid4()), "kt-1", "FT1")
    chi.assert_not_called()
    khac = _bien_ban(dang_chuyen_khoan_boi="kt-2", ten_nguoi_dang_chuyen="Lê Kế Toán", dang_chuyen_khoan_luc=BAY_GIO)
    with patch.object(repo, "tim_theo_id", return_value=khac), patch.object(repo, "da_chi") as chi:
        with pytest.raises(GiaTriLoi, match="Lê Kế Toán đang chuyển khoản .*17:00 09/12"):
            svc.da_chi(str(uuid4()), "kt-1", "FT1")
    chi.assert_not_called()


def test_bat_dau_chuyen_khoan_chan_nguoi_khac_tru_khi_nhan_thay():
    khac = _bien_ban(dang_chuyen_khoan_boi="kt-2", ten_nguoi_dang_chuyen="Lê Kế Toán", dang_chuyen_khoan_luc=BAY_GIO)
    with patch.object(repo, "tim_theo_id", return_value=khac), patch.object(repo, "bat_dau_chuyen_khoan", return_value=True) as bd:
        with pytest.raises(GiaTriLoi, match="Lê Kế Toán"):
            svc.bat_dau_chuyen_khoan(khac["id"], "kt-1")
        svc.bat_dau_chuyen_khoan(khac["id"], "kt-1", nhan_thay=True)
    bd.assert_called_once_with(khac["id"], "kt-1", True)
    with patch.object(repo, "tim_theo_id", return_value=_bien_ban("hoan_tat")), pytest.raises(GiaTriLoi, match="chuyển khoản xong"):
        svc.bat_dau_chuyen_khoan(str(uuid4()), "kt-1")


def test_thoi_chuyen_khoan_chi_nguoi_dang_chuyen():
    khac = _bien_ban(dang_chuyen_khoan_boi="kt-2", dang_chuyen_khoan_luc=BAY_GIO)
    with patch.object(repo, "tim_theo_id", return_value=khac), patch.object(repo, "thoi_chuyen_khoan", return_value=True) as thoi:
        with pytest.raises(GiaTriLoi):
            svc.thoi_chuyen_khoan(khac["id"], "kt-1")
        svc.thoi_chuyen_khoan(khac["id"], "kt-2")
    thoi.assert_called_once_with(khac["id"], "kt-2")


def test_tong_tien_luon_co_ngay_tu_luc_lap():
    assert svc._chuan_hoa(_bien_ban(tien_hoan_cuoc=50000, tien_den_bu=0))["tong_tien_chi"] == 50000


# ---------------------------------------------------------------- chưa đủ điều kiện: chỉ ghi lịch sử, không lập biên bản
def test_khong_du_dieu_kien_chi_ghi_lich_su():
    don = _don()
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don), \
         patch.object(repo, "ghi_khong_du_dieu_kien") as ghi, patch.object(repo, "tao") as tao:
        svc.ghi_khong_du_dieu_kien(don["id"], "nv-1", VP_NHAN, "Chỉ có video mở hàng")
    ghi.assert_called_once_with(don["id"], "nv-1", "Chỉ có video mở hàng")
    tao.assert_not_called()


def test_khong_du_dieu_kien_mac_dinh_co_cau_chu():
    don = _don()
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=don), patch.object(repo, "ghi_khong_du_dieu_kien") as ghi:
        svc.ghi_khong_du_dieu_kien(don["id"], "nv-1", VP_NHAN, None)
    assert "chưa đủ điều kiện" in ghi.call_args.args[2]


def test_khong_du_dieu_kien_chi_van_phong_nhan():
    with patch("app.repositories.don_hang_repository.tim_theo_id", return_value=_don()):
        with pytest.raises(CamTruyCap):
            svc.ghi_khong_du_dieu_kien("x", "nv-1", VP_GUI, None)


# ---------------------------------------------------------------- thông báo: bấm vào mở đúng đơn
def test_thong_bao_kem_duong_dan_mo_don_va_ke_toan_mo_trang_rieng():
    """Thông báo cho nhân viên / quản lý kèm đường dẫn mở thẳng đơn; kế toán mở trang Chi bồi thường khiếu nại."""
    da_tao = []
    with patch("app.repositories.thong_bao_repository.tao", lambda nid, nd, don_hang_id=None, duong_dan=None: da_tao.append((nid, duong_dan))),          patch.object(svc, "broadcast_sync", lambda *a: None):
        _BAO_THAT(["ql-1"], "x", "don-1", "DH-20261209-ABC123")
        _BAO_THAT(["kt-1"], "y", "don-1", "DH-20261209-ABC123", co_duong_dan=False)
        _BAO_THAT(["kt-2"], "z", "don-1", "DH-20261209-ABC123", co_duong_dan=False, duong_dan_rieng=svc.DUONG_DAN_KE_TOAN)
    assert da_tao == [("ql-1", "/nhan-vien/gui-hang/index.html?don=DH-20261209-ABC123"), ("kt-1", None),
                      ("kt-2", "/nhan-vien/ke-toan/chi-khieu-nai.html")]


def test_thong_bao_loi_khong_lam_hong_thao_tac_chinh():
    with patch("app.repositories.thong_bao_repository.tao", side_effect=RuntimeError("DB lỗi")), patch.object(svc, "broadcast_sync"):
        _BAO_THAT(["ql-1", "ql-2"], "x", "don-1", "DH-1")  # không ném lỗi


@pytest.mark.parametrize("so_giay_to", ["001203004567", "123456789"])
def test_so_giay_to_hop_le_cccd_12_so_hoac_cmnd_9_so(so_giay_to):
    assert _yeu_cau(so_giay_to_nguoi_khieu_nai=so_giay_to).so_giay_to_nguoi_khieu_nai == so_giay_to


@pytest.mark.parametrize("so_giay_to", ["", "12345678", "1234567890", "12345678901", "00120300456a", "0012030045678"])
def test_so_giay_to_sai_do_dai_hoac_co_chu_bi_tu_choi(so_giay_to):
    with pytest.raises(ValueError):
        _yeu_cau(so_giay_to_nguoi_khieu_nai=so_giay_to)


def test_thieu_so_giay_to_bi_tu_choi():
    du_lieu = _yeu_cau().model_dump()
    del du_lieu["so_giay_to_nguoi_khieu_nai"]
    with pytest.raises(ValueError):
        LapKhieuNaiRequest(**du_lieu)
