"""Xe chạy thay tự về văn phòng gốc khi xong chuyến chạy thay cuối cùng (chốt 13/12/2026) — xe_ve_goc_service."""

import datetime

from app.services import xe_ve_goc_service as svc

UTC = datetime.timezone.utc
A, B = "diem-a", "diem-b"


def _gia_lap(monkeypatch, ke_tiep=None, cuoi=None, phut=None):
    ghi = []
    monkeypatch.setattr(svc.repo, "lay_xe", lambda _id: {"id": _id, "bien_so": "29B-2", "diem_goc_id": B, "ten_diem_goc": "Sapa"})
    monkeypatch.setattr(svc.repo, "chuyen_cua_xe_ngoai", lambda _id, loai_tru: {"ke_tiep": ke_tiep, "cuoi": cuoi})
    monkeypatch.setattr(svc.repo, "phut_giua_hai_diem", lambda t, a, b: phut)
    monkeypatch.setattr(svc.repo, "dat_co_mat_o_goc", lambda _id, luc: ghi.append((_id, luc)))
    return ghi


def _cuoi(ket_thuc, den=A, hoan_thanh=None):
    return {"ma": "C", "gio_ket_thuc": ket_thuc, "gio_hoan_thanh": hoan_thanh, "diem_den_id": den, "ten_diem_den": "Hà Nội",
            "tuyen_id": "t-1", "tong_phut": 360}


def test_hoan_thanh_chuyen_chay_thay_cuoi_thi_tu_ve_goc(monkeypatch):
    xong = datetime.datetime.now(UTC) + datetime.timedelta(minutes=5)  # hoàn thành (ghi sớm hơn giờ dự kiến không quan trọng: lấy max với bây giờ)
    ghi = _gia_lap(monkeypatch, cuoi=_cuoi(xong - datetime.timedelta(hours=1), hoan_thanh=xong), phut=300)
    svc.sau_khi_hoan_thanh_chuyen({"id": "c1", "xe_id": "xe-goc", "xe_thuc_te_id": "xe-2"})
    assert ghi == [("xe-2", xong + datetime.timedelta(minutes=300))]


def test_hoan_thanh_nhung_con_chuyen_duoc_gan_thi_o_lai(monkeypatch):
    ghi = _gia_lap(monkeypatch, ke_tiep={"ma": "K", "gio_khoi_hanh": None, "ten_diem_di": "Hà Nội"})
    svc.sau_khi_hoan_thanh_chuyen({"id": "c1", "xe_id": "xe-goc", "xe_thuc_te_id": "xe-2"})
    assert ghi == []


def test_chuyen_cua_xe_goc_khong_ghi_moc(monkeypatch):
    ghi = _gia_lap(monkeypatch, cuoi=_cuoi(datetime.datetime.now(UTC)))
    svc.sau_khi_hoan_thanh_chuyen({"id": "c1", "xe_id": "xe-goc", "xe_thuc_te_id": None})
    assert ghi == []


def test_chuyen_cuoi_ket_thuc_o_goc_thi_co_mat_ngay(monkeypatch):
    xong = datetime.datetime.now(UTC) + datetime.timedelta(minutes=5)
    ghi = _gia_lap(monkeypatch, cuoi=_cuoi(xong, den=B, hoan_thanh=xong), phut=999)
    svc.sau_khi_hoan_thanh_chuyen({"id": "c1", "xe_id": "xe-goc", "xe_thuc_te_id": "xe-2"})
    assert ghi == [("xe-2", xong)]


def test_loi_khong_lam_hong_xac_nhan(monkeypatch):
    def hong(_id):
        raise RuntimeError("db")

    monkeypatch.setattr(svc.repo, "lay_xe", hong)
    svc.sau_khi_hoan_thanh_chuyen({"id": "c1", "xe_id": "xe-goc", "xe_thuc_te_id": "xe-2"})  # không ném
