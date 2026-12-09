from decimal import Decimal
from uuid import uuid4
import pytest
from pydantic import ValidationError

from app.schemas.don_hang_schema import (
    CapNhatLienHeRequest, GiaoHangRequest, HuyDonRequest, SuaThongTinLienHeRequest, TaoDonHangRequest,
)
from app.schemas.hoan_tien_schema import XacNhanChuyenKhoanRequest


def test_tao_don_hang_schema_hop_le():
    data = {
        "tuyen_id": uuid4(),
        "diem_gui_id": uuid4(),
        "diem_nhan_id": uuid4(),
        "loai_hang_id": uuid4(),
        "mo_ta_hang": "2 thùng quần áo",
        "can_nang_kg": Decimal("10.5"),
        "gia_cuoc": 150000,
        "ten_nguoi_gui": "Nguyen Van A",
        "sdt_nguoi_gui": "0912345678",
        "ten_nguoi_nhan": "Tran Thi B",
        "sdt_nguoi_nhan": "0987654321",
        "phuong_thuc_thanh_toan": "nguoi_gui_tra_truoc",
    }
    req = TaoDonHangRequest(**data)
    assert req.can_nang_kg == Decimal("10.5")
    assert req.gia_cuoc == 150000
    assert req.phuong_thuc_thanh_toan == "nguoi_gui_tra_truoc"


def test_tao_don_hang_schema_can_nang_am_loi():
    data = {
        "tuyen_id": uuid4(),
        "diem_gui_id": uuid4(),
        "diem_nhan_id": uuid4(),
        "loai_hang_id": uuid4(),
        "mo_ta_hang": "2 thùng quần áo",
        "can_nang_kg": Decimal("-5.0"),  # Sai: phải > 0
        "gia_cuoc": 100000,
        "ten_nguoi_gui": "A",
        "sdt_nguoi_gui": "0912345678",
        "ten_nguoi_nhan": "B",
        "sdt_nguoi_nhan": "0987654321",
        "phuong_thuc_thanh_toan": "cod_nguoi_nhan_tra",
    }
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**data)


def test_xac_nhan_chuyen_khoan_schema():
    data = {
        "so_tai_khoan_nhan": "1903456789",
        "ten_ngan_hang_nhan": "Techcombank",
        "ten_chu_tai_khoan_nhan": "NGUYEN VAN A",
    }
    req = XacNhanChuyenKhoanRequest(**data)
    assert req.so_tai_khoan_nhan == "1903456789"


def _du_lieu_tao_don(**ghi_de):
    data = {
        "tuyen_id": uuid4(),
        "diem_gui_id": uuid4(),
        "diem_nhan_id": uuid4(),
        "loai_hang_id": uuid4(),
        "mo_ta_hang": "2 thùng quần áo",
        "can_nang_kg": Decimal("2"),
        "gia_cuoc": 50000,
        "ten_nguoi_gui": "Nguyen Van A",
        "sdt_nguoi_gui": "0912345678",
        "ten_nguoi_nhan": "Tran Thi B",
        "sdt_nguoi_nhan": "0987654321",
        "phuong_thuc_thanh_toan": "cod_nguoi_nhan_tra",
    }
    data.update(ghi_de)
    return data


def test_tao_don_hang_schema_cat_khoang_trang_ten():
    req = TaoDonHangRequest(**_du_lieu_tao_don(ten_nguoi_gui="  Nguyen Van A  "))
    assert req.ten_nguoi_gui == "Nguyen Van A"


def test_tao_don_hang_schema_chan_ten_chi_co_khoang_trang():
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**_du_lieu_tao_don(ten_nguoi_nhan="   "))


def test_tao_don_hang_schema_chan_vuot_kieu_cot_db():
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**_du_lieu_tao_don(can_nang_kg=Decimal("1000000")))
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**_du_lieu_tao_don(can_nang_kg=Decimal("1.234")))


def test_giao_hang_schema_chuan_hoa_ma_van_don():
    assert GiaoHangRequest(ma_van_don="  dh-20261001-abc123 ").ma_van_don == "DH-20261001-ABC123"


@pytest.mark.parametrize("doi_tuong,ket_qua", [
    ("nguoi_nhan", "da_lien_he"),
    ("nguoi_nhan", "khong_lien_he_duoc"),
    ("nguoi_gui", "da_lien_he"),
    ("quan_ly", "da_bao_quan_ly"),
])
def test_cap_nhat_lien_he_to_hop_hop_le(doi_tuong, ket_qua):
    req = CapNhatLienHeRequest(doi_tuong=doi_tuong, ket_qua=ket_qua, ghi_chu="  ")
    assert req.ghi_chu is None


@pytest.mark.parametrize("doi_tuong,ket_qua", [
    ("quan_ly", "da_lien_he"),
    ("nguoi_nhan", "da_bao_quan_ly"),
])
def test_cap_nhat_lien_he_chan_to_hop_vo_ly(doi_tuong, ket_qua):
    with pytest.raises(ValidationError):
        CapNhatLienHeRequest(doi_tuong=doi_tuong, ket_qua=ket_qua)



# ---------------------------------------------------------------------
# Sửa thông tin liên hệ của đơn
# ---------------------------------------------------------------------

def test_sua_lien_he_chi_nhan_truong_can_sua_va_strip():
    req = SuaThongTinLienHeRequest(sdt_nguoi_nhan=" 0987654321 ", ten_nguoi_nhan="  Trần Thị B  ")
    assert req.sdt_nguoi_nhan == "0987654321"
    assert req.ten_nguoi_nhan == "Trần Thị B"
    assert req.ten_nguoi_gui is None and req.sdt_nguoi_gui is None


def test_sua_lien_he_phai_co_it_nhat_mot_truong():
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest()
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest(ly_do="chỉ có lý do")


@pytest.mark.parametrize("sdt", ["123", "09876543210123", "abcdefghij", "098 765 4321"])
def test_sua_lien_he_chan_sdt_sai_dinh_dang(sdt):
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest(sdt_nguoi_nhan=sdt)


def test_sua_lien_he_chan_ten_rong_va_ly_do_qua_dai():
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest(ten_nguoi_gui="   ")
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest(ten_nguoi_gui="An", ly_do="x" * 201)


def test_sua_lien_he_ly_do_rong_thanh_none():
    assert SuaThongTinLienHeRequest(ten_nguoi_gui="An", ly_do="   ").ly_do is None


@pytest.mark.parametrize("ly_do", ["khach_doi_y", "nhap_sai_thong_tin", "hang_khong_du_dieu_kien"])
def test_huy_don_ly_do_co_san_khong_bat_buoc_ghi_chu(ly_do):
    yeu_cau = HuyDonRequest(ly_do=ly_do, ghi_chu="   ")
    assert yeu_cau.ly_do == ly_do and yeu_cau.ghi_chu is None


def test_huy_don_ly_do_khac_bat_buoc_ghi_chu():
    with pytest.raises(ValidationError):
        HuyDonRequest(ly_do="khac")
    with pytest.raises(ValidationError):
        HuyDonRequest(ly_do="khac", ghi_chu="   ")
    assert HuyDonRequest(ly_do="khac", ghi_chu=" Người gửi đổi địa chỉ nhận ").ghi_chu == "Người gửi đổi địa chỉ nhận"


def test_huy_don_chan_ly_do_la_va_ghi_chu_qua_dai():
    with pytest.raises(ValidationError):
        HuyDonRequest(ly_do="khong_thich")
    with pytest.raises(ValidationError):
        HuyDonRequest(ly_do="khac", ghi_chu="x" * 201)


# Chi tiết hàng (chốt 09/12/2026): bắt buộc khi tạo đơn, cắt khoảng trắng, 2–200 ký tự; sửa được qua API sửa đơn
def _don_mau(**ghi_de):
    data = {
        "tuyen_id": uuid4(), "diem_gui_id": uuid4(), "diem_nhan_id": uuid4(), "loai_hang_id": uuid4(),
        "mo_ta_hang": "2 thùng quần áo", "can_nang_kg": Decimal("3"), "gia_cuoc": 50000,
        "ten_nguoi_gui": "An", "sdt_nguoi_gui": "0912345678", "ten_nguoi_nhan": "Bình", "sdt_nguoi_nhan": "0987654321",
        "phuong_thuc_thanh_toan": "cod_nguoi_nhan_tra",
    }
    data.update(ghi_de)
    return data


def test_tao_don_cat_khoang_trang_chi_tiet_hang():
    assert TaoDonHangRequest(**_don_mau(mo_ta_hang="  Quần áo, giày dép  ")).mo_ta_hang == "Quần áo, giày dép"


@pytest.mark.parametrize("mo_ta", [None, "", "   ", "a", "x" * 201])
def test_tao_don_chan_chi_tiet_hang_thieu_hoac_sai_do_dai(mo_ta):
    data = _don_mau()
    if mo_ta is None:
        data.pop("mo_ta_hang")
    else:
        data["mo_ta_hang"] = mo_ta
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**data)


def test_sua_don_nhan_rieng_chi_tiet_hang():
    req = SuaThongTinLienHeRequest(mo_ta_hang="  1 đôi giày  ")
    assert req.mo_ta_hang == "1 đôi giày" and req.sdt_nguoi_nhan is None
    with pytest.raises(ValidationError):
        SuaThongTinLienHeRequest(mo_ta_hang=" ")


# Số kiện (chốt 09/12/2026): mặc định 1, 1–99
def test_tao_don_so_kien_mac_dinh_1_va_nhan_gia_tri_hop_le():
    assert TaoDonHangRequest(**_don_mau()).so_kien == 1
    assert TaoDonHangRequest(**_don_mau(so_kien=3)).so_kien == 3


@pytest.mark.parametrize("so_kien", [0, -1, 100, 2.5])
def test_tao_don_chan_so_kien_sai(so_kien):
    with pytest.raises(ValidationError):
        TaoDonHangRequest(**_don_mau(so_kien=so_kien))


# ---- Tra cứu công khai (khách quét QR): không bao giờ lộ thông tin cá nhân / tiền
def _don_day_du():
    from datetime import datetime, timezone
    now = datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc)
    return {
        "ma_van_don": "DH-20261209-ABC123", "ten_tuyen": "TP. Hà Nội - Bắc Hà", "ten_diem_gui": "Bến xe Mỹ Đình",
        "ten_diem_nhan": "Thị Trấn Bắc Hà", "dia_chi_diem_nhan": "Bắc Hà, Lào Cai", "sdt_diem_nhan": "0377777777",
        "trang_thai": "cho_lay", "ngay_tao": now, "thoi_gian_len_xe": now, "thoi_gian_den_diem_nhan": now,
        "ten_loai_hang": "Hàng thông thường", "so_kien": 2,
        "ten_nguoi_gui": "Nguyễn Văn A", "sdt_nguoi_gui": "0911111111", "ten_nguoi_nhan": "Trần Thị B",
        "sdt_nguoi_nhan": "0922222222", "gia_cuoc": 50000, "mo_ta_hang": "2 thùng quần áo", "nhan_vien_gui_id": str(uuid4()),
    }


def test_tra_cuu_cong_khai_khong_lo_thong_tin_ca_nhan():
    from app.schemas.don_hang_schema import DonHangTraCuuCongKhaiResponse
    du_lieu = DonHangTraCuuCongKhaiResponse.model_validate(_don_day_du()).model_dump()
    cam = {"ten_nguoi_gui", "sdt_nguoi_gui", "ten_nguoi_nhan", "sdt_nguoi_nhan", "gia_cuoc", "mo_ta_hang", "nhan_vien_gui_id"}
    assert not cam & set(du_lieu)
    assert not cam & set(DonHangTraCuuCongKhaiResponse.model_fields)


def test_tra_cuu_cong_khai_co_du_moc_hanh_trinh_va_hotline():
    from app.schemas.don_hang_schema import DonHangTraCuuCongKhaiResponse
    du_lieu = DonHangTraCuuCongKhaiResponse.model_validate(_don_day_du()).model_dump()
    assert du_lieu["thoi_gian_len_xe"] and du_lieu["thoi_gian_den_diem_nhan"]
    assert du_lieu["sdt_diem_nhan"] == "0377777777"
    assert du_lieu["so_kien"] == 2 and du_lieu["ten_loai_hang"] == "Hàng thông thường"
