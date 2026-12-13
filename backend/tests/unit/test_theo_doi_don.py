"""Hành trình đơn gửi hàng chi tiết (chốt 13/12/2026): câu mô tả trạng thái cho nhân viên + trang khách tra cứu QR."""

from datetime import datetime, timedelta, timezone

import pytest

from app.schemas.don_hang_schema import DonHangTraCuuCongKhaiResponse
from app.services import theo_doi_don_service as svc
from app.utils.trang_thai_don import cau_moc_don, gan_mo_ta_moc, mo_ta_trang_thai
from app.utils.loi import KhongTimThay

T0 = datetime(2026, 12, 13, 1, 0, tzinfo=timezone.utc)  # 08:00 13/12 giờ VN


def _don(**kw):
    d = {
        "id": "d1", "ma_van_don": "DH-20261213-ABC123", "trang_thai": "da_len_xe", "chuyen_id": "c1",
        "diem_gui_id": "g", "diem_nhan_id": "n", "ten_diem_gui": "Bến xe Mỹ Đình", "ten_diem_nhan": "Thị Trấn Bắc Hà",
        "ten_tuyen": "Hà Nội - Bắc Hà", "bien_so_xe": "29K1-77777", "gio_khoi_hanh": T0, "trang_thai_chuyen": "dang_chay",
        "chuyen_dang_hoan": False, "ngay_tao": T0 - timedelta(hours=3), "thoi_gian_len_xe": T0 - timedelta(minutes=30),
        "thoi_gian_den_diem_nhan": None, "ngay_giao": None, "thoi_gian_huy": None, "so_kien": 1,
        "ten_nguoi_gui": "Nguyễn Văn A", "sdt_nguoi_gui": "0911111111", "ten_nguoi_nhan": "Trần Thị B", "sdt_nguoi_nhan": "0922222222",
        "gia_cuoc": 50000, "sdt_diem_nhan": "0377777777",
    }
    d.update(kw)
    return d


# ---------- Câu mô tả trạng thái ----------
@pytest.mark.parametrize("kw, mong", [
    ({"trang_thai": "cho_van_chuyen"}, "Chờ xếp xe tại Bến xe Mỹ Đình"),
    ({"trang_thai_chuyen": "chua_khoi_hanh"}, "Đã chất lên xe 29K1-77777 · chờ xuất phát 08:00 13/12"),
    ({"trang_thai_chuyen": "chua_khoi_hanh", "chuyen_dang_hoan": True}, "Đã chất lên xe 29K1-77777 · chờ xuất phát 08:00 13/12 · chuyến đang hoãn"),
    ({"trang_thai_chuyen": "gap_su_co"}, "Trên xe 29K1-77777 · xe đang dừng do sự cố"),
    ({"trang_thai_chuyen": "da_huy"}, "Trên xe 29K1-77777 · chuyến đã hủy, đang chở về Bến xe Mỹ Đình"),
    ({}, "Đang trên xe 29K1-77777, sẽ dỡ tại Thị Trấn Bắc Hà"),
    ({"trang_thai": "cho_lay", "thoi_gian_den_diem_nhan": T0}, "Đã dỡ tại Thị Trấn Bắc Hà lúc 08:00 13/12 · chờ người nhận"),
    ({"trang_thai": "qua_han_luu_kho", "thoi_gian_den_diem_nhan": T0}, "Hàng tồn tại Thị Trấn Bắc Hà (tới từ 13/12)"),
    ({"trang_thai": "da_giao", "ngay_giao": T0}, "Đã giao cho người nhận lúc 08:00 13/12"),
    ({"trang_thai": "da_huy"}, "Đơn đã hủy"),
])
def test_mo_ta_trang_thai(kw, mong):
    assert mo_ta_trang_thai(_don(**kw)) == mong


def test_mo_ta_trang_thai_thieu_truong_khong_loi():
    assert mo_ta_trang_thai({"trang_thai": "da_len_xe"}) == "Đang trên xe, sẽ dỡ tại văn phòng nhận"
    assert mo_ta_trang_thai({"trang_thai": "cho_lay"}) == "Đã dỡ tại văn phòng nhận · chờ người nhận"


def test_cau_moc_don_va_gan_vao_lich_su():
    d = _don()
    assert cau_moc_don(None, "cho_van_chuyen", d) == ("Nhận gửi tại Bến xe Mỹ Đình", "thuong")
    assert cau_moc_don("da_len_xe", "cho_van_chuyen", d)[1] == "canh_bao"  # dỡ lại tại VP gửi
    assert cau_moc_don("cho_van_chuyen", "da_huy", d) == ("Đơn đã hủy", "loi")
    ds = gan_mo_ta_moc([{"tu_trang_thai": "da_len_xe", "den_trang_thai": "cho_lay"}, {"tu_trang_thai": "x", "den_trang_thai": "la"}], d)
    assert ds[0]["mo_ta"] == "Đã dỡ hàng tại Thị Trấn Bắc Hà" and ds[1]["mo_ta"] is None


# ---------- Hành trình công khai (QR) ----------
def _diem(i, loai="diem_dung"):
    return {"diem_don_tra_id": f"p{i}", "ten": f"Điểm {i}", "ten_khu_vuc": "KV", "loai": loai}


@pytest.fixture
def gia(monkeypatch):
    ds = [_diem(0), {**_diem(1), "diem_don_tra_id": "g"}, _diem(2), {**_diem(3), "diem_don_tra_id": "n"}, _diem(4)]
    chuyen = {"id": "c1", "gio_xac_nhan_xuat_phat": T0 + timedelta(minutes=5), "dang_di_chuyen": True}
    monkeypatch.setattr(svc.chuyen_xe_repo, "tim_theo_id", lambda cid: chuyen)
    monkeypatch.setattr(svc, "diem_theo_chieu", lambda c: ds)
    gio = {"p0": 0, "g": 30, "p2": 60, "n": 90, "p4": 120}
    monkeypatch.setattr(svc, "gio_du_kien_tai_diem", lambda c, l, x: T0 + timedelta(minutes=gio[x["diem_don_tra_id"]]))
    # xe qua điểm gửi trễ 20 phút
    monkeypatch.setattr(svc.chuyen_xe_repo, "lay_diem_da_xac_nhan", lambda cid: [{"diem_don_tra_id": "g", "gio_thuc_te": T0 + timedelta(minutes=50)}])
    monkeypatch.setattr(svc.don_hang_repo, "lay_lich_su_trang_thai", lambda did: [
        {"tu_trang_thai": None, "den_trang_thai": "cho_van_chuyen", "thoi_gian": T0 - timedelta(hours=3)},
        {"tu_trang_thai": "cho_van_chuyen", "den_trang_thai": "da_len_xe", "thoi_gian": T0 - timedelta(minutes=30)},
    ])
    monkeypatch.setattr(svc.su_kien_repo, "theo_chuyen", lambda cid: [
        {"loai": "bao_tre", "thoi_gian": T0 + timedelta(minutes=10), "noi_dung": "Tắc ở cầu Thăng Long, tài xế Hùng báo"},
        {"loai": "gan_xe", "thoi_gian": T0 - timedelta(hours=5), "noi_dung": "nội bộ"},
    ])
    return {"don": _don()}


def test_hanh_trinh_cong_khai_diem_dung_giua_gui_va_nhan(monkeypatch, gia):
    monkeypatch.setattr(svc.don_hang_repo, "tim_theo_ma_van_don", lambda ma: gia["don"])
    kq = svc.hanh_trinh_cong_khai("dh-20261213-abc123 ")
    assert [x["ten"] for x in kq["cac_diem"]] == ["Điểm 1", "Điểm 2", "Điểm 3"]
    assert [x["vai_tro"] for x in kq["cac_diem"]] == ["gui", None, "nhan"]
    assert kq["cac_diem"][0]["gio_thuc_te"] == T0 + timedelta(minutes=50)
    assert kq["cac_diem"][1]["gio_du_kien"] == T0 + timedelta(minutes=80)  # dời theo độ trễ 20 phút
    assert kq["xe_dang_di_chuyen"] is True and kq["han_giu_hang"] is None
    assert [m["loai"] for m in kq["moc"]] == ["don:da_len_xe", "chuyen:xuat_phat", "chuyen:bao_tre"]
    assert kq["moc"][-1]["noi_dung"] == "Xe chạy chậm hơn dự kiến"


def test_hanh_trinh_cong_khai_khong_lo_thong_tin_noi_bo(monkeypatch, gia):
    gia["don"]["chuyen_id"] = "11111111-1111-1111-1111-111111111111"
    monkeypatch.setattr(svc.don_hang_repo, "tim_theo_ma_van_don", lambda ma: gia["don"])
    ra = DonHangTraCuuCongKhaiResponse.model_validate(svc.hanh_trinh_cong_khai("DH-20261213-ABC123")).model_dump_json()
    for bi_mat in ("Nguyễn Văn A", "0911111111", "Trần Thị B", "0922222222", "50000", "Tắc ở cầu", "Hùng", "nội bộ"):
        assert bi_mat not in ra
    assert "29K1-77777" in ra and "0377777777" in ra  # biển số xe + hotline văn phòng nhận được hiện


def test_hanh_trinh_cong_khai_bo_su_kien_sau_khi_da_do_hang(monkeypatch, gia):
    gia["don"].update(trang_thai="cho_lay", thoi_gian_den_diem_nhan=T0 + timedelta(minutes=5))
    monkeypatch.setattr(svc.don_hang_repo, "tim_theo_ma_van_don", lambda ma: gia["don"])
    kq = svc.hanh_trinh_cong_khai("DH-20261213-ABC123")
    assert "chuyen:bao_tre" not in [m["loai"] for m in kq["moc"]]
    assert kq["han_giu_hang"] == T0 + timedelta(minutes=5, days=14)


def test_hanh_trinh_cong_khai_khong_thay(monkeypatch):
    monkeypatch.setattr(svc.don_hang_repo, "tim_theo_ma_van_don", lambda ma: None)
    with pytest.raises(KhongTimThay):
        svc.hanh_trinh_cong_khai("DH-X")


# ---------- Hành trình nội bộ (nhân viên) ----------
def test_hanh_trinh_noi_bo_chi_tiet_hon_khach(monkeypatch, gia):
    gia["don"]["ma_chuyen"] = "T002-X"
    monkeypatch.setattr(svc.chuyen_xe_repo, "tim_theo_id", lambda cid: {
        "id": "c1", "tuyen_id": "t1", "xe_id": "xg", "xe_thuc_te_id": "xt", "trang_thai": "dang_chay",
        "gio_khoi_hanh": T0, "gio_xac_nhan_xuat_phat": T0 + timedelta(minutes=5), "dang_di_chuyen": True})
    monkeypatch.setattr(svc.chuyen_xe_repo, "lay_ten_tuyen_va_bien_so", lambda t, x: {"bien_so": "24B3-13333"})
    monkeypatch.setattr(svc.nhan_su_repo, "danh_sach_bien_che_theo_xe", lambda x: [
        {"chuc_danh": "phu_xe", "ho_ten": "Phụ Xe A", "so_dien_thoai": "0901", "trang_thai": "dang_hoat_dong"},
        {"chuc_danh": "tai_xe", "ho_ten": "Tài Xế Cũ", "so_dien_thoai": "0902", "trang_thai": "da_ket_thuc"},
    ])
    monkeypatch.setattr(svc.su_kien_repo, "dieu_do_vien_lien_he", lambda t: [{"ho_ten": "ĐĐV", "so_dien_thoai": "0903"}])
    monkeypatch.setattr(svc.su_kien_repo, "theo_chuyen", lambda cid: [
        {"loai": "gan_xe", "thoi_gian": T0 - timedelta(hours=5), "noi_dung": "Gán xe 24B3", "nguoi": "ĐĐV", "vai_tro": "dieu_do_vien"},
        {"loai": "bao_tre", "thoi_gian": T0 + timedelta(minutes=10), "noi_dung": "Tắc ở cầu", "nguoi": "Phụ Xe A", "vai_tro": "phu_xe"},
    ])
    h = svc.hanh_trinh_noi_bo(gia["don"])
    assert h["chuyen"]["bien_so_xe_goc"] == "24B3-13333" and h["chuyen"]["tre_phut"] == 20
    assert [n["ho_ten"] for n in h["lien_he"]] == ["Phụ Xe A", "ĐĐV"]  # bỏ người đã rời biên chế
    loai = [m["loai"] for m in h["moc"]]
    assert loai[:2] == ["chuyen:gan_xe", "don:cho_van_chuyen"]  # khách không thấy 2 mốc này; xếp theo thời gian
    tre = next(m for m in h["moc"] if m["loai"] == "chuyen:bao_tre")
    assert tre["noi_dung"] == "Tắc ở cầu" and tre["nguoi"] == "Phụ Xe A · Phụ xe" and tre["muc"] == "canh_bao" and tre["nguon"] == "chuyen"
    assert h["cac_diem"][0]["tre_phut"] == 20 and h["cac_diem"][1]["tre_phut"] is None


def test_hanh_trinh_don_kiem_tra_van_phong(monkeypatch):
    from app.services import gui_hang_service
    from app.utils.loi import CamTruyCap
    monkeypatch.setattr(gui_hang_service.don_hang_repo, "tim_theo_id", lambda i: _don())
    with pytest.raises(CamTruyCap):
        gui_hang_service.hanh_trinh_don("d1", "vp-khac")
