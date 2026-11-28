"""Trang Tổng quan của quản lý nhân sự — services/tong_quan_nhan_su_service.py."""

import datetime
import uuid

from app.services import tong_quan_nhan_su_service as svc

HOM_NAY = datetime.date(2026, 11, 29)
D = datetime.date


def _ns(chuc_danh="tai_xe", trang_thai="dang_lam", vao=D(2024, 1, 10), sinh=D(1990, 5, 1), nghi=None, co_tk=False, co_xe=True, ten="A"):
    return {"id": uuid.uuid4(), "ma": None, "ho_ten": ten, "chuc_danh": chuc_danh, "trang_thai": trang_thai, "ngay_sinh": sinh,
            "ngay_vao_lam": vao, "ngay_nghi_viec": nghi, "co_tai_khoan": co_tk, "co_xe": co_xe}


def _chay(monkeypatch, ho_so, giay_to=(), tai_khoan=()):
    monkeypatch.setattr(svc.repo, "ho_so_tom_tat", lambda: ho_so)
    monkeypatch.setattr(svc.repo, "giay_to_tat_ca", lambda: list(giay_to))
    monkeypatch.setattr(svc.repo, "dem_tai_khoan_theo_vai_tro", lambda: list(tai_khoan))
    return svc.tong_quan(HOM_NAY)


def test_quy_mo_va_bien_che(monkeypatch):
    kq = _chay(monkeypatch, [
        _ns(), _ns(co_xe=False), _ns("phu_xe", co_tk=True), _ns("phu_xe", co_xe=False),
        _ns(trang_thai="da_nghi_viec", nghi=D(2026, 10, 3)),
    ])
    assert kq["quy_mo"]["dang_lam"] == 4 and kq["quy_mo"]["tai_xe"] == 2 and kq["quy_mo"]["phu_xe"] == 2
    assert kq["quy_mo"]["da_nghi_viec"] == 1 and kq["quy_mo"]["nghi_12_thang"] == 1
    assert kq["bien_che"] == {"tai_xe_chua_co_xe": 1, "phu_xe_chua_co_xe": 1}
    assert kq["phu_xe_chua_co_tai_khoan"] == 1


def test_giay_to_het_han_sap_het_han_va_thieu(monkeypatch):
    a, b, c, nghi = _ns(ten="A"), _ns(ten="B"), _ns("phu_xe", ten="C"), _ns(trang_thai="da_nghi_viec", ten="N")
    giay_to = [
        {"nhan_su_van_hanh_id": a["id"], "loai": "bang_lai", "hang": "e", "ngay_het_han": D(2026, 11, 20)},  # đã hết
        {"nhan_su_van_hanh_id": a["id"], "loai": "giay_kham_suc_khoe", "hang": None, "ngay_het_han": D(2026, 12, 20)},  # còn 21 ngày
        {"nhan_su_van_hanh_id": b["id"], "loai": "giay_kham_suc_khoe", "hang": None, "ngay_het_han": D(2028, 1, 1)},  # còn hạn, B thiếu bằng lái
        {"nhan_su_van_hanh_id": nghi["id"], "loai": "bang_lai", "hang": "D", "ngay_het_han": D(2020, 1, 1)},  # người đã nghỉ: bỏ qua
    ]
    kq = _chay(monkeypatch, [a, b, c, nghi], giay_to)["giay_to"]
    assert kq["het_han"] == 1 and kq["sap_het_han"] == 1 and kq["tong_can_xu_ly"] == 2
    assert kq["tai_xe_thieu_bang_lai"] == 1 and kq["tai_xe_thieu_kham_suc_khoe"] == 0  # phụ xe C không bị tính thiếu
    assert [g["so_ngay_con"] for g in kq["danh_sach"]] == [-9, 21]  # sắp theo ngày hết hạn


def test_bien_dong_12_thang_va_co_cau(monkeypatch):
    kq = _chay(monkeypatch, [
        _ns(vao=D(2026, 11, 2), sinh=D(2000, 12, 1)),  # vào tháng này; 25 tuổi (chưa tới sinh nhật)
        _ns("phu_xe", vao=D(2025, 12, 1), sinh=D(1976, 1, 1)),  # tháng đầu của 12 tháng; 50 tuổi
        _ns(vao=D(2025, 11, 30), sinh=None),  # ngoài 12 tháng; tuổi chưa rõ; thâm niên 11 tháng 29 ngày = dưới 1 năm
        _ns(vao=D(2019, 1, 1), trang_thai="da_nghi_viec", nghi=D(2026, 3, 15)),
    ])
    bd = kq["bien_dong"]
    assert len(bd) == 12 and bd[0]["thang"] == "2025-12" and bd[-1]["thang"] == "2026-11"
    assert bd[-1]["vao_tai_xe"] == 1 and bd[0]["vao_phu_xe"] == 1 and sum(x["nghi_viec"] for x in bd) == 1
    tn = {x["nhom"]: x for x in kq["tham_nien"]}
    assert tn["Dưới 1 năm"]["tai_xe"] == 2 and tn["Dưới 1 năm"]["phu_xe"] == 1
    tuoi = {x["nhom"]: x for x in kq["do_tuoi"]}
    assert tuoi["Dưới 30"]["tai_xe"] == 1 and tuoi["Từ 50"]["phu_xe"] == 1 and tuoi["Chưa rõ"]["tai_xe"] == 1


def test_hang_bang_lai_va_tai_khoan(monkeypatch):
    a, b, c = _ns(), _ns(), _ns()
    giay_to = [
        {"nhan_su_van_hanh_id": a["id"], "loai": "bang_lai", "hang": "e", "ngay_het_han": D(2030, 1, 1)},
        {"nhan_su_van_hanh_id": b["id"], "loai": "bang_lai", "hang": "E", "ngay_het_han": D(2030, 1, 1)},
    ]
    kq = _chay(monkeypatch, [a, b, c], giay_to, [{"vai_tro": "phu_xe", "hoat_dong": 5, "bi_khoa": 1}])
    assert kq["hang_bang_lai"] == [{"hang": "E", "so": 2}, {"hang": "Chưa có bằng lái", "so": 1}]
    assert kq["tai_khoan"][0] == {"vai_tro": "phu_xe", "hoat_dong": 5, "bi_khoa": 1}
    assert {t["vai_tro"] for t in kq["tai_khoan"]} == {"phu_xe", "nhan_vien_quay_ve", "nhan_vien_gui_hang", "dieu_do_vien"}
