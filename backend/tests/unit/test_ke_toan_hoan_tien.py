"""Trang Hoàn tiền vé của kế toán (UC-22): ghi cuộc gọi, đánh dấu đã chuyển khoản, thử hoàn qua VNPay."""

import datetime

import pytest

from app.services import ke_toan_hoan_tien_service as s
from app.utils.loi import GiaTriLoi, KhongTimThay, XungDot

BAY_GIO = datetime.datetime(2026, 12, 14, 3, 0, tzinfo=datetime.timezone.utc)


def _khoan(**them):
    k = {"id": "h1", "ma_ve": "VE1", "so_tien": 300000, "trang_thai": "cho_xu_ly", "ma_tham_chieu_vnpay": "VE1-20261214100000",
         "ma_giao_dich_cong": "1234", "tong_tien_giao_dich": 300000, "cuoc_goi_ket_qua": None, "cuoc_goi_hen_luc": None}
    k.update(them)
    return k


@pytest.fixture
def kho(monkeypatch):
    ghi = {"khoan": _khoan(), "goi": [], "ck": [], "vnpay": [], "ket_qua_khoa": None, "phan_hoi": {"vnp_ResponseCode": "00", "vnp_TransactionNo": "HT1"}}
    monkeypatch.setattr(s, "VNPAY_CHE_DO", "sandbox")
    monkeypatch.setattr(s, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(s.repo, "lay", lambda i: dict(ghi["khoan"]) if ghi["khoan"] else None)
    monkeypatch.setattr(s.repo, "cac_cuoc_goi", lambda i: [])
    monkeypatch.setattr(s.repo, "them_cuoc_goi", lambda *a: ghi["goi"].append(a) or True)
    monkeypatch.setattr(s.repo, "danh_dau_da_chuyen_khoan", lambda *a: ghi["ck"].append(a) or True)
    monkeypatch.setattr(s.repo, "luu_tai_khoan", lambda *a: ghi.setdefault("tk", []).append(a) or True)
    monkeypatch.setattr(s.repo, "bat_dau_chuyen_khoan", lambda *a: ghi.setdefault("bd", []).append(a) or True)
    monkeypatch.setattr(s.repo, "thoi_chuyen_khoan", lambda *a: ghi.setdefault("thoi", []).append(a) or True)

    def hoan(ref, tien, gd, nguoi, mot_phan=False):
        ghi["vnpay"].append((ref, tien, gd, mot_phan))
        return ghi["phan_hoi"]
    monkeypatch.setattr(s.vnpay_service, "hoan_tien_toan_phan", hoan)

    def khoa(i, nguoi, goi_cong):
        if ghi["ket_qua_khoa"]:
            return ghi["ket_qua_khoa"]
        return "da_hoan" if goi_cong() else "that_bai"
    monkeypatch.setattr(s.repo, "khoa_va_hoan", khoa)
    return ghi


def test_hen_goi_lai_bat_buoc_gio_trong_tuong_lai(kho):
    with pytest.raises(GiaTriLoi):
        s.ghi_cuoc_goi("h1", "kt", "hen_goi_lai", None, None)
    with pytest.raises(GiaTriLoi):
        s.ghi_cuoc_goi("h1", "kt", "hen_goi_lai", BAY_GIO - datetime.timedelta(minutes=1), None)
    s.ghi_cuoc_goi("h1", "kt", "hen_goi_lai", BAY_GIO + datetime.timedelta(hours=1), "  ban hop  ")
    assert kho["goi"] == [("h1", "kt", "hen_goi_lai", BAY_GIO + datetime.timedelta(hours=1), "ban hop")]


def test_ket_qua_khac_bo_gio_hen(kho):
    s.ghi_cuoc_goi("h1", "kt", "khong_nghe_may", BAY_GIO + datetime.timedelta(hours=1), "   ")
    assert kho["goi"] == [("h1", "kt", "khong_nghe_may", None, None)]
    with pytest.raises(GiaTriLoi):
        s.ghi_cuoc_goi("h1", "kt", "abc", None, None)


def test_khoan_da_xong_khong_ghi_cuoc_goi_khong_chuyen_khoan(kho):
    kho["khoan"] = _khoan(trang_thai="da_hoan_tu_dong")
    with pytest.raises(XungDot):
        s.ghi_cuoc_goi("h1", "kt", "khong_nghe_may", None, None)
    with pytest.raises(XungDot):
        s.da_chuyen_khoan("h1", "kt", "FT1")
    with pytest.raises(XungDot):
        s.luu_tai_khoan("h1", "kt", "0123", "VCB", "AN")
    with pytest.raises(XungDot):
        s.bat_dau_chuyen_khoan("h1", "kt")
    kho["khoan"] = None
    with pytest.raises(KhongTimThay):
        s.chi_tiet("h1")


CO_TK = {"so_tai_khoan_nhan": "0123", "ten_ngan_hang_nhan": "VCB", "ten_chu_tai_khoan_nhan": "AN"}


def test_luu_tai_khoan_truoc_bat_buoc_du_3_truong_va_gon_khoang_trang(kho):
    with pytest.raises(GiaTriLoi):
        s.luu_tai_khoan("h1", "kt", "0123", "  ", "AN")
    s.luu_tai_khoan("h1", "kt", " 0123 ", "Vietcom  bank", "NGUYEN  AN")
    assert kho["tk"] == [("h1", "kt", "0123", "Vietcom bank", "NGUYEN AN")]


def test_dang_chuyen_khoan_thi_khong_sua_tai_khoan(kho):
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(XungDot, match="Thôi, chưa chuyển"):
        s.luu_tai_khoan("h1", "kt", "9999", "ACB", "B")
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt2", ten_nguoi_dang_chuyen="Lê Kế Toán", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(XungDot, match="Lê Kế Toán đang chuyển khoản .*10:00 14/12"):
        s.luu_tai_khoan("h1", "kt", "9999", "ACB", "B")
    assert "tk" not in kho


def test_bat_dau_chuyen_khoan_can_tai_khoan_va_chan_nguoi_khac_tru_khi_nhan_thay(kho):
    with pytest.raises(GiaTriLoi, match="Lưu tài khoản"):
        s.bat_dau_chuyen_khoan("h1", "kt")
    kho["khoan"] = _khoan(**CO_TK)
    s.bat_dau_chuyen_khoan("h1", "kt")
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt2", ten_nguoi_dang_chuyen="Lê Kế Toán", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(XungDot, match="Lê Kế Toán"):
        s.bat_dau_chuyen_khoan("h1", "kt")
    s.bat_dau_chuyen_khoan("h1", "kt", nhan_thay=True)
    assert kho["bd"] == [("h1", "kt", False), ("h1", "kt", True)]


def test_xac_nhan_chi_khi_chinh_minh_dang_chuyen_va_bat_buoc_ma_giao_dich(kho):
    kho["khoan"] = _khoan(**CO_TK)
    with pytest.raises(GiaTriLoi, match="Bắt đầu chuyển khoản"):
        s.da_chuyen_khoan("h1", "kt", "FT1")
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt2", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(XungDot):
        s.da_chuyen_khoan("h1", "kt", "FT1")
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(GiaTriLoi):
        s.da_chuyen_khoan("h1", "kt", "  ")
    kq = s.da_chuyen_khoan("h1", "kt", " FT1 ")
    assert kho["ck"] == [("h1", "kt", "FT1")] and kq["toi_dang_chuyen"] is True


def test_thoi_chuyen_khoan_chi_nguoi_dang_chuyen(kho):
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt2", dang_chuyen_khoan_luc=BAY_GIO)
    with pytest.raises(XungDot):
        s.thoi_chuyen_khoan("h1", "kt")
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt", dang_chuyen_khoan_luc=BAY_GIO)
    s.thoi_chuyen_khoan("h1", "kt")
    assert kho["thoi"] == [("h1", "kt")]


def test_dang_chuyen_khoan_tay_thi_khong_hoan_vnpay(kho):
    kho["khoan"] = _khoan(**CO_TK, dang_chuyen_khoan_boi="kt2", ten_nguoi_dang_chuyen="Lê Kế Toán", dang_chuyen_khoan_luc=BAY_GIO)
    assert s.chi_tiet("h1", "kt")["co_the_hoan_vnpay"] is False
    with pytest.raises(XungDot, match="Lê Kế Toán"):
        s.thu_hoan_vnpay("h1", "kt")
    assert kho["vnpay"] == []
    kho["khoan"] = _khoan()
    kho["ket_qua_khoa"] = "dang_chuyen_khoan"
    with pytest.raises(XungDot):
        s.thu_hoan_vnpay("h1", "kt")


def test_ve_la_ca_giao_dich_hoan_toan_phan(kho):
    kq = s.thu_hoan_vnpay("h1", "kt")
    assert kq["da_hoan"] is True
    assert kho["vnpay"] == [("VE1-20261214100000", 300000, "1234", False)]


def test_ve_trong_giao_dich_ca_luot_hoan_mot_phan(kho):
    kho["khoan"] = _khoan(ma_tham_chieu_vnpay="DC1-20261214100000", tong_tien_giao_dich=900000)
    s.thu_hoan_vnpay("h1", "kt")
    assert kho["vnpay"][0][3] is True


def test_vnpay_tu_choi_giu_cho_xu_ly_va_bao_ly_do(kho):
    kho["phan_hoi"] = {"vnp_ResponseCode": "91"}
    kq = s.thu_hoan_vnpay("h1", "kt")
    assert kq["da_hoan"] is False and "không tìm thấy giao dịch" in kq["ly_do"]
    kho["phan_hoi"] = None
    assert "phản hồi hợp lệ" in s.thu_hoan_vnpay("h1", "kt")["ly_do"]


def test_khong_tra_vnpay_hoac_khong_ket_noi_vnpay_bi_chan(kho, monkeypatch):
    kho["khoan"] = _khoan(ma_tham_chieu_vnpay=None, ma_giao_dich_cong=None)
    with pytest.raises(GiaTriLoi):
        s.thu_hoan_vnpay("h1", "kt")
    assert s.chi_tiet("h1")["co_the_hoan_vnpay"] is False
    kho["khoan"] = _khoan()
    monkeypatch.setattr(s, "VNPAY_CHE_DO", "gia_lap")
    with pytest.raises(GiaTriLoi):
        s.thu_hoan_vnpay("h1", "kt")
    assert not kho["vnpay"]


def test_nguoi_khac_dang_hoan_hoac_da_xong(kho):
    kho["ket_qua_khoa"] = "dang_xu_ly"
    with pytest.raises(XungDot):
        s.thu_hoan_vnpay("h1", "kt")
    kho["ket_qua_khoa"] = "khong_con_cho"
    with pytest.raises(XungDot):
        s.thu_hoan_vnpay("h1", "kt")


def test_vnpay_da_nhan_nhung_luu_loi_canh_bao_khong_chuyen_khoan_them(kho, monkeypatch):
    def khoa(i, nguoi, goi_cong):
        goi_cong()
        raise RuntimeError("db")
    monkeypatch.setattr(s.repo, "khoa_va_hoan", khoa)
    with pytest.raises(GiaTriLoi, match="đừng chuyển khoản thêm"):
        s.thu_hoan_vnpay("h1", "kt")


def test_toi_gio_hen(kho):
    kho["khoan"] = _khoan(cuoc_goi_ket_qua="hen_goi_lai", cuoc_goi_hen_luc=BAY_GIO - datetime.timedelta(minutes=5))
    assert s.chi_tiet("h1")["toi_gio_hen"] is True
    kho["khoan"] = _khoan(cuoc_goi_ket_qua="hen_goi_lai", cuoc_goi_hen_luc=BAY_GIO + datetime.timedelta(minutes=5))
    assert s.chi_tiet("h1")["toi_gio_hen"] is False


# ---------------------------------------------------------------- lịch sử chi tiền
def _dong(**them):
    d = {"loai": "hoan_ve", "id": "h1", "ma": "VE1", "ma_phu": "DC1", "ly_do": "loi_nha_xe_giua_duong", "so_tien": 300000,
         "cach": "chuyen_khoan", "ma_giao_dich": "FT1", "ten_khach": "An", "sdt_khach": "0900", "so_tai_khoan": "0123",
         "ngan_hang": "VCB", "chu_tai_khoan": "AN", "nguoi_xu_ly_id": "kt", "ten_nguoi_xu_ly": "Kế", "thoi_gian": BAY_GIO}
    d.update(them)
    return d


@pytest.fixture
def so_chi(monkeypatch):
    goi = []
    def lich_su(*a):
        goi.append(a)
        return {"items": [_dong(), _dong(loai="khieu_nai", ma="KN-1", ly_do="thieu_ben_trong", cach="chuyen_khoan", ten_nguoi_xu_ly=None)],
                "tong": 51, "tong_tien": 600000}
    monkeypatch.setattr(s.repo, "lich_su", lich_su)
    return goi


def test_lich_su_phan_trang_va_nhan(so_chi):
    kq = s.lich_su(trang=2, so_dong=25, tim="  ve1 ")
    assert so_chi[0][5:] == ("ve1", 25, 25)
    assert kq["so_trang"] == 3 and kq["trang"] == 2
    assert kq["items"][0]["nhan_loai"] == "Hoàn vé" and kq["items"][1]["nhan_ly_do"] == "Thiếu hàng bên trong"


def test_lich_su_loc_sai_bi_chan(so_chi):
    import datetime as dt
    with pytest.raises(GiaTriLoi):
        s.lich_su(tu_ngay=dt.date(2026, 12, 10), den_ngay=dt.date(2026, 12, 1))
    with pytest.raises(GiaTriLoi):
        s.lich_su(loai="abc")
    with pytest.raises(GiaTriLoi):
        s.xuat_csv(cach="tien_mat")
    assert not so_chi


def test_xuat_csv_co_bom_gio_viet_nam_va_dong_tong(so_chi):
    noi_dung = s.xuat_csv()
    assert noi_dung.startswith("﻿")
    dong = noi_dung.lstrip("﻿").splitlines()
    assert dong[1].startswith("14/12/2026 10:00,Hoàn vé,VE1")
    assert dong[2].endswith(",Tự động")
    assert dong[-1].startswith("Tổng,51 khoản") and dong[-1].endswith("600000")
    assert so_chi[0][6:] == (s.SO_DONG_XUAT_TOI_DA, 0)


# ---------------------------------------------------------------- tổng quan
def test_tong_quan_viec_can_lam_va_so_thang(monkeypatch):
    import datetime as dt
    from app.repositories import khieu_nai_repository as kn_repo
    monkeypatch.setattr(s, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(s, "VNPAY_CHE_DO", "sandbox")
    cu = BAY_GIO - dt.timedelta(days=5)
    monkeypatch.setattr(s.repo, "danh_sach", lambda tt: [
        _khoan(id="a", ma_ve="VEA", thoi_gian_xac_dinh=cu, cuoc_goi_ket_qua="hen_goi_lai", cuoc_goi_hen_luc=BAY_GIO + dt.timedelta(hours=1)),
        _khoan(id="b", ma_ve="VEB", thoi_gian_xac_dinh=cu, cuoc_goi_ket_qua="hen_goi_lai", cuoc_goi_hen_luc=BAY_GIO - dt.timedelta(hours=1)),
        _khoan(id="c", ma_ve="VEC", thoi_gian_xac_dinh=cu - dt.timedelta(days=1)),
    ])
    monkeypatch.setattr(kn_repo, "danh_sach", lambda tt: [
        {"id": "k1", "so_bien_ban": "KN-1", "ten_chu_tai_khoan": "AN", "tien_hoan_cuoc": 50000, "tien_den_bu": 10000, "thoi_gian_lap": cu}])
    monkeypatch.setattr(s.repo, "chi_theo_ngay", lambda tu, den: [
        {"ngay": dt.date(2026, 12, 2), "nhom": "vnpay", "so": 2, "tien": 600000},
        {"ngay": dt.date(2026, 12, 2), "nhom": "khieu_nai", "so": 1, "tien": 60000}])
    monkeypatch.setattr(s.repo, "lich_su", lambda *a: {"items": [], "tong": 0, "tong_tien": 0})
    d = s.tong_quan()
    assert [v["ma"] for v in d["viec_can_lam"]] == ["VEB", "VEC", "KN-1"]  # tới giờ hẹn lên đầu, hẹn chưa tới giờ không tính
    assert d["hoan_ve"]["so"] == 3 and d["hoan_ve"]["toi_gio_hen"] == 1 and d["hoan_ve"]["cho_lau_nhat_ngay"] == 6
    assert d["khieu_nai"] == {"so": 1, "tien": 60000, "cho_lau_nhat_ngay": 5}
    ng = d["thang_nay"]["theo_ngay"]
    assert len(ng) == 14 and ng[1] == {"ngay": dt.date(2026, 12, 2), "vnpay": 600000, "chuyen_khoan": 0, "khieu_nai": 60000}
    assert d["thang_nay"]["tong"]["vnpay"] == {"so": 2, "tien": 600000}
