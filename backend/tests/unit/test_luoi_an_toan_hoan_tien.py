"""Lưới an toàn hoàn tiền: VNPay đã trừ tiền nhưng vé không ghi nhận được (hết hạn giữ chỗ / đã bị hủy)
→ tạo khoản hoàn `cho_xu_ly` (lý do thanh_toan_khong_ghi_nhan) cho kế toán, báo kế toán + khách, chỉ 1 lần."""

import pytest

from app.services import thanh_toan_service as tt
from app.services import vnpay_service as vp

KHOA = "KHOA_BI_MAT_TEST"
MA_GD_LO = "DCAB12-20261010150000"
MA_GD_VE = "VEAB12X1-20261010150000"


@pytest.fixture(autouse=True)
def cau_hinh(monkeypatch):
    monkeypatch.setattr(vp, "VNPAY_HASH_SECRET", KHOA)


def _ve(so_ghe, gia, trang_thai="giu_cho", loai="thanh_toan_ngay", ref=MA_GD_LO, kenh=None, khach="kh1"):
    return {"id": f"v{so_ghe}", "ma_ve": f"VE{so_ghe}", "so_ghe": so_ghe, "ma_dat_cho": "DCAB12", "gia": gia,
            "trang_thai": trang_thai, "loai_hinh_thanh_toan": loai, "han_giu_cho_den": None,
            "kenh_ban": kenh, "ma_tham_chieu_vnpay": ref, "khach_hang_id": khach}


def _ipn(so_tien, ma_gd=MA_GD_LO, ma_phan_hoi="00", trang_thai="00"):
    p = {"vnp_TmnCode": "DEMO", "vnp_Amount": str(so_tien * 100), "vnp_ResponseCode": ma_phan_hoi,
         "vnp_TransactionStatus": trang_thai, "vnp_TxnRef": ma_gd, "vnp_TransactionNo": "99887766"}
    p["vnp_SecureHash"] = vp.ky(p)
    return p


@pytest.fixture
def kho(monkeypatch):
    ghi = {"ve": [], "ve_le": None, "hoan": [], "da_co": set(), "gui": [], "ghi_nhan": 0}

    def tao_hoan(ids, ref, gd):
        moi = []
        for i in ids:
            v = next(x for x in ghi["ve"] + ([ghi["ve_le"]] if ghi["ve_le"] else []) if x["id"] == i)
            if i in ghi["da_co"] or v["trang_thai"] == "da_thanh_toan":
                continue
            ghi["da_co"].add(i)
            moi.append({"ve_id": i, "so_tien": v["gia"]})
        ghi["hoan"].append((tuple(ids), ref, gd))
        return moi

    monkeypatch.setattr(tt.repo, "lay_ve_cua_dat_cho", lambda ma: ghi["ve"])
    monkeypatch.setattr(tt.repo, "lay_ve_theo_ma_ve", lambda ma: ghi["ve_le"])
    monkeypatch.setattr(tt.repo, "ghi_nhan_thanh_toan_ngay", lambda *a: ghi["ghi_nhan"])
    monkeypatch.setattr(tt.repo, "ghi_nhan_thanh_toan_ve_le", lambda *a: ghi["ghi_nhan"])
    monkeypatch.setattr(tt.repo, "huy_thanh_toan_ngay", lambda *a: 0)
    monkeypatch.setattr(tt.hoan_tien_repo, "tao_hoan_thanh_toan_khong_ghi_nhan", tao_hoan)
    monkeypatch.setattr(tt.nguoi_dung_repo, "danh_sach_id_theo_vai_tro", lambda vt, **_: ["kt1", "kt2"] if vt == "ke_toan" else [])
    monkeypatch.setattr(tt.thong_bao, "gui", lambda nguoi, nd, **_: ghi["gui"].append((nguoi, nd)))
    monkeypatch.setattr(tt.thong_bao, "don_nhac_quay_ve", lambda *_: None)
    return ghi


def test_lo_het_han_giu_cho_tao_khoan_hoan_va_bao_ke_toan_khach(kho):
    kho["ve"] = [_ve("A1", 200000), _ve("A2", 200000)]
    kq = tt.xu_ly_ipn(_ipn(400000))
    assert kq == {"RspCode": "02", "Message": tt.THONG_DIEP_CHO_HOAN}
    assert kho["hoan"] == [(("vA1", "vA2"), MA_GD_LO, "99887766")]
    nguoi = [n for n, _ in kho["gui"]]
    assert nguoi == ["kt1", "kt2", "kh1"]
    assert "400.000đ" in kho["gui"][0][1] and "99887766" in kho["gui"][0][1] and "hết hạn" in kho["gui"][0][1]
    assert "hoàn lại toàn bộ" in kho["gui"][2][1]


def test_lo_ve_da_bi_huy_vi_huy_chuyen_van_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy"), _ve("A2", 200000, "da_huy")]
    kq = tt.xu_ly_ipn(_ipn(400000))
    assert kq["RspCode"] == "02" and kq["Message"] == tt.THONG_DIEP_CHO_HOAN
    assert kho["hoan"][0][0] == ("vA1", "vA2")
    assert "bị hủy" in kho["gui"][0][1]


def test_cong_goi_lai_chi_tao_va_bao_mot_lan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    tt.xu_ly_ipn(_ipn(200000))
    tt.xu_ly_ipn(_ipn(200000))
    assert len(kho["da_co"]) == 1 and len(kho["gui"]) == 3  # 2 kế toán + 1 khách, lần gọi lại không báo nữa
    assert tt.xu_ly_ipn(_ipn(200000))["Message"] == tt.THONG_DIEP_CHO_HOAN


def test_ve_huy_nhung_giao_dich_that_bai_khong_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    assert tt.xu_ly_ipn(_ipn(200000, ma_phan_hoi="24", trang_thai="02"))["RspCode"] == "01"
    assert not kho["hoan"] and not kho["gui"]


def test_ve_huy_sai_so_tien_khong_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    assert tt.xu_ly_ipn(_ipn(150000))["RspCode"] == "01"
    assert not kho["hoan"]


def test_ve_huy_cua_giao_dich_khac_khong_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy", ref="DCAB12-20261010140000")]
    assert tt.xu_ly_ipn(_ipn(200000))["RspCode"] == "01"
    assert not kho["hoan"]


def test_sai_chu_ky_khong_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    p = _ipn(200000)
    p["vnp_TransactionNo"] = "1"
    assert tt.xu_ly_ipn(p)["RspCode"] == "97"
    assert not kho["hoan"]


def test_ghi_nhan_duoc_thi_khong_tao_khoan_hoan(kho):
    kho["ve"] = [_ve("A1", 200000)]
    kho["ghi_nhan"] = 1
    assert tt.xu_ly_ipn(_ipn(200000))["RspCode"] == "00"
    assert not kho["hoan"]


def test_ve_le_bi_huy_trong_luc_thanh_toan_tao_khoan_hoan(kho):
    kho["ve_le"] = _ve("B3", 300000, "da_huy", loai="thanh_toan_tai_quay", ref=MA_GD_VE)
    kq = tt.xu_ly_ipn(_ipn(300000, ma_gd=MA_GD_VE))
    assert kq["Message"] == tt.THONG_DIEP_CHO_HOAN
    assert kho["hoan"] == [(("vB3",), MA_GD_VE, "99887766")]
    assert "vé VEAB12X1" in kho["gui"][0][1]


def test_loi_khi_tao_khoan_hoan_khong_lam_hong_ipn(kho, monkeypatch):
    kho["ve"] = [_ve("A1", 200000)]
    def loi(*_):
        raise RuntimeError("db")
    monkeypatch.setattr(tt.hoan_tien_repo, "tao_hoan_thanh_toan_khong_ghi_nhan", loi)
    assert tt.xu_ly_ipn(_ipn(200000)) == {"RspCode": "02", "Message": "Order expired"}


def test_return_khach_hang_bao_cho_hoan_tien(kho, monkeypatch):
    monkeypatch.setattr(tt, "VNPAY_TMN_CODE", "DEMO")
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    kq = tt.xac_nhan_return_khach_hang(_ipn(200000))
    assert kq == {"xac_nhan": False, "ly_do": "cho_hoan_tien", "ma_dat_cho": "DCAB12"}


def test_truy_van_ve_da_huy_van_hoi_vnpay_va_tao_khoan_hoan(kho, monkeypatch):
    monkeypatch.setattr(tt, "VNPAY_CHE_DO", "sandbox")
    kho["ve"] = [_ve("A1", 200000, "da_huy")]
    monkeypatch.setattr(tt.vnpay_service, "truy_van_giao_dich", lambda ma: {
        "vnp_ResponseCode": "00", "vnp_TxnRef": MA_GD_LO, "vnp_TransactionStatus": "00",
        "vnp_Amount": "20000000", "vnp_TransactionNo": "99887766"})
    assert tt.xac_nhan_qua_truy_van(MA_GD_LO) == {"trang_thai": "cho_hoan_tien"}
    assert kho["hoan"]
