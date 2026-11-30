"""Xử lý sự cố giữa đường (UC-19, chốt 30/11/2026) — services/su_co_giua_duong_service.py."""

import datetime

import pytest

from app.middleware.auth_middleware import NguoiDungHienTai
from app.services import dieu_do_service as dd
from app.services import su_co_giua_duong_service as sc
from app.utils.loi import GiaTriLoi

UTC = datetime.timezone.utc
BAY_GIO = datetime.datetime(2030, 1, 10, 3, 0, tzinfo=UTC)


def ddv():
    return NguoiDungHienTai(id="ddv-1", vai_tro="dieu_do_vien")


def c(**k):
    goc = {"id": "c1", "ma": "T1-DI", "tuyen_id": "t1", "trang_thai": "gap_su_co", "loai_su_co": "loi_nha_xe", "ly_do_su_co": "Nổ lốp",
           "gio_khoi_hanh": BAY_GIO - datetime.timedelta(hours=5), "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=1),
           "gio_bat_dau_su_co": BAY_GIO - datetime.timedelta(hours=1), "xe_id": "xe-1", "xe_thuc_te_id": None,
           "bien_so_xe": "29A-1", "bien_so_xe_thuc_te": None, "loai_xe_id": "lx-1", "ten_loai_xe": "Limousine"}
    goc.update(k)
    return goc


def xe(id_, **k):
    goc = {"id": id_, "bien_so": f"BS-{id_}", "loai_xe_id": "lx-1", "ten_loai_xe": "Limousine", "so_ghe": 22, "trang_thai": "hoat_dong",
           "so_tai_xe_hieu_luc": 2, "so_phu_xe_hieu_luc": 1, "ten_diem_goc": "A"}
    goc.update(k)
    return goc


@pytest.fixture
def gia(monkeypatch, da_gui_thong_bao, dien_bien):
    kq = {"chuyen": c(), "goi": [], "bao": da_gui_thong_bao, "dien_bien": dien_bien}
    monkeypatch.setattr(sc, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t1", "ma": "T1", "ten": "A - B"}])
    monkeypatch.setattr(dd.repo, "lay_chuyen", lambda cid: kq["chuyen"])
    monkeypatch.setattr(sc.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [{"khach_hang_id": f"kh-{cid}"}])
    monkeypatch.setattr(sc.repo, "so_ve_da_hoan_cho_lau", lambda cid: 0)
    dien_bien["phu_xe_cua_xe"]["xe-1"] = ["tk-px1"]
    return kq


def test_mot_thao_tac_chi_cho_chuyen_dang_gap_su_co(gia):
    gia["chuyen"]["trang_thai"] = "dang_chay"
    with pytest.raises(GiaTriLoi, match="không còn ở trạng thái gặp sự cố"):
        sc.cho_chay_tiep(ddv(), "c1")


def test_cho_chay_tiep_bao_khach_va_phu_xe(gia, monkeypatch):
    monkeypatch.setattr(sc.repo, "cho_chay_tiep", lambda cid: gia["goi"].append(cid) or True)
    sc.cho_chay_tiep(ddv(), "c1")
    assert gia["goi"] == ["c1"] and gia["dien_bien"]["ghi"][-1][1] == "cho_chay_tiep"
    assert {b[0] for b in gia["bao"]} == {"kh-c1", "tk-px1"}


def test_hoan_tien_chi_khi_loi_nha_xe_va_du_3_tieng(gia, monkeypatch):
    monkeypatch.setattr(sc.repo, "hoan_tien_cho_lau", lambda cid: [{"ve_id": "v1", "ma_ve": "VE1", "gia": 300000, "khach_hang_id": "kh-9", "hoan_tien_id": "h1"}])
    with pytest.raises(GiaTriLoi, match="Chưa đủ 3 tiếng"):
        sc.hoan_tien_cho_lau(ddv(), "c1")
    gia["chuyen"]["gio_bat_dau_su_co"] = BAY_GIO - datetime.timedelta(hours=3, minutes=1)
    assert sc.du_gio_hoan(gia["chuyen"], BAY_GIO)
    kq = sc.hoan_tien_cho_lau(ddv(), "c1")
    assert "1 vé" in kq["thong_bao"] and gia["dien_bien"]["ghi"][-1][1] == "hoan_tien_cho_lau"
    assert any(b[0] == "kh-9" and "300.000đ" in b[1] and "chở tiếp" in b[1] for b in gia["bao"])
    gia["chuyen"]["loai_su_co"] = "loi_khach_quan"
    with pytest.raises(GiaTriLoi, match="lỗi nhà xe"):
        sc.hoan_tien_cho_lau(ddv(), "c1")


def test_huy_phan_con_lai_chi_su_co_khach_quan_va_bat_buoc_ly_do(gia, monkeypatch):
    goi = []
    monkeypatch.setattr(sc.repo, "huy_phan_con_lai", lambda cid: goi.append(cid) or ([], 0))
    with pytest.raises(GiaTriLoi, match="khách quan"):
        sc.huy_phan_con_lai(ddv(), "c1", "sạt lở")
    gia["chuyen"]["loai_su_co"] = "loi_khach_quan"
    with pytest.raises(GiaTriLoi, match="lý do"):
        sc.huy_phan_con_lai(ddv(), "c1", "  ")
    sc.huy_phan_con_lai(ddv(), "c1", "Sạt lở km 45")
    assert goi == ["c1"] and gia["dien_bien"]["ghi"][-1][1] == "huy_phan_con_lai"


def test_doi_nguyen_nhan_bi_chan_khi_da_hoan_vi_cho_lau(gia, monkeypatch):
    monkeypatch.setattr(sc.repo, "doi_nguyen_nhan", lambda cid, loai: True)
    sc.doi_nguyen_nhan(ddv(), "c1", "loi_khach_quan")
    assert "lỗi nhà xe → lỗi khách quan" in gia["dien_bien"]["ghi"][-1][2]
    monkeypatch.setattr(sc.repo, "so_ve_da_hoan_cho_lau", lambda cid: 3)
    with pytest.raises(GiaTriLoi, match="Đã hoàn tiền"):
        sc.doi_nguyen_nhan(ddv(), "c1", "loi_khach_quan")


def test_danh_gia_xe_thay_khac_loai_chi_canh_bao_xe_ban_va_trung_lich_bi_chan(gia, monkeypatch):
    tuong_lai = [{"id": "c2", "ma": "T1-VE", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=6),
                  "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=11)}]
    lich = [
        {"xe_chay_id": "xe-ban", "id": "k1", "ma": "K1", "trang_thai": "dang_chay", "gio_khoi_hanh": BAY_GIO, "gio_ket_thuc": BAY_GIO},
        {"xe_chay_id": "xe-trung", "id": "k2", "ma": "K2", "trang_thai": "chua_khoi_hanh",
         "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=7), "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=9)},
    ]
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: lich)
    ds = [xe("xe-1"), xe("xe-ok"), xe("xe-khac", loai_xe_id="lx-2", ten_loai_xe="Giường nằm", so_ghe=40), xe("xe-ban"), xe("xe-trung"),
          xe("xe-bt", trang_thai="bao_tri")]
    kq = {x["xe_id"]: x for x in sc._danh_gia_xe_thay(gia["chuyen"], ds, tuong_lai, "xe-1")}
    assert "xe-1" not in kq  # chính xe hỏng
    assert kq["xe-ok"]["hop_le"] and not kq["xe-ok"]["canh_bao"]
    assert kq["xe-khac"]["hop_le"] and "Khác loại xe" in kq["xe-khac"]["canh_bao"][0]
    assert not kq["xe-ban"]["hop_le"] and "Đang ở chuyến K1" in kq["xe-ban"]["ly_do"][0]
    assert not kq["xe-trung"]["hop_le"] and "Trùng lịch với chuyến K2" in kq["xe-trung"]["ly_do"][0]
    assert not kq["xe-bt"]["hop_le"]


def test_thay_xe_giua_duong_chuyen_ca_chuyen_sau_cua_xe_hong_va_bao_moi_nguoi(gia, monkeypatch):
    tuong_lai = [{"id": "c2", "ma": "T1-VE", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=6),
                  "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=11)}]
    monkeypatch.setattr(sc.repo, "chuyen_chua_chay_cua_xe", lambda xe_id, bo_qua: tuong_lai)
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: [])
    monkeypatch.setattr(sc.dieu_do_repo, "danh_sach_xe_de_chon", lambda: [xe("xe-1"), xe("xe-2", loai_xe_id="lx-2", ten_loai_xe="Giường nằm")])
    goi = {}

    def thay(cid, moi, hong, ids, kiem_tra):
        kiem_tra()
        goi.update(cid=cid, moi=moi, hong=hong, ids=ids)

    monkeypatch.setattr(sc.repo, "thay_xe_giua_duong", thay)
    gia["dien_bien"]["phu_xe_cua_xe"]["xe-2"] = ["tk-px2"]
    kq = sc.thay_xe_giua_duong(ddv(), "c1", "xe-2", "hỏng hộp số")
    assert goi == {"cid": "c1", "moi": "xe-2", "hong": "xe-1", "ids": ["c2"]}
    loai = [g[1] for g in gia["dien_bien"]["ghi"]]
    assert loai == ["xe_thay_giua_duong", "xe_chay_thay"] and "khác loại" in gia["dien_bien"]["ghi"][0][2]
    nhan = {b[0] for b in gia["bao"]}
    assert {"kh-c1", "kh-c2", "tk-px1", "tk-px2"} <= nhan and "1 chuyến sau" in kq["thong_bao"]
    with pytest.raises(GiaTriLoi, match="chính là xe đang gặp sự cố"):
        sc.thay_xe_giua_duong(ddv(), "c1", "xe-1")


def test_phu_xe_bao_tre_va_cho_chay_tiep(monkeypatch, da_gui_thong_bao, dien_bien):
    from app.services import chuyen_xe_service as px
    chuyen = c(trang_thai="dang_chay")
    monkeypatch.setattr(px, "lay_chuyen_cua_phu_xe", lambda cid, nid: chuyen)
    monkeypatch.setattr(sc.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [{"khach_hang_id": "kh-1"}])
    monkeypatch.setattr(dd, "nguoi_nhan_thong_bao_cua_tuyen", lambda tid: ["ddv-1"])
    with pytest.raises(GiaTriLoi):
        sc.bao_tre("c1", 3, None, "px-1")
    sc.bao_tre("c1", 20, "thủng lốp", "px-1")
    assert dien_bien["ghi"][-1][1] == "bao_tre" and {b[0] for b in da_gui_thong_bao} == {"kh-1", "ddv-1"}
    with pytest.raises(GiaTriLoi, match="gặp sự cố"):
        sc.phu_xe_cho_chay_tiep("c1", "px-1")
    chuyen["trang_thai"] = "gap_su_co"
    from app.repositories import dieu_do_repository
    monkeypatch.setattr(dieu_do_repository, "lay_chuyen", lambda cid: chuyen)
    monkeypatch.setattr(sc.repo, "cho_chay_tiep", lambda cid: True)
    sc.phu_xe_cho_chay_tiep("c1", "px-1")
    assert dien_bien["ghi"][-1][1] == "cho_chay_tiep" and "phụ xe" in dien_bien["ghi"][-1][2]


def test_da_dieu_xe_thay_thi_khong_dieu_them(gia, monkeypatch):
    """Chốt 30/11/2026: mỗi sự cố chỉ điều xe thay 1 lần — điều thêm sẽ coi nhầm xe thay là xe hỏng."""
    gia["chuyen"].update(gio_dieu_xe_thay=BAY_GIO, xe_thuc_te_id="xe-2", bien_so_xe_thuc_te="51H1")
    with pytest.raises(GiaTriLoi, match="Đã điều xe 51H1"):
        sc.thay_xe_giua_duong(ddv(), "c1", "xe-3")
    with pytest.raises(GiaTriLoi, match="Đã điều xe 51H1"):
        sc.danh_sach_xe_thay(ddv(), "c1")


def test_phu_xe_gui_tinh_hinh(monkeypatch, da_gui_thong_bao, dien_bien):
    from app.services import chuyen_xe_service as px
    chuyen = c()
    monkeypatch.setattr(px, "lay_chuyen_cua_phu_xe", lambda cid, nid: chuyen)
    monkeypatch.setattr(dd, "nguoi_nhan_thong_bao_cua_tuyen", lambda tid: ["ddv-1"])
    with pytest.raises(GiaTriLoi):
        sc.phu_xe_bao_tinh_hinh("c1", "  ", "px-1")
    sc.phu_xe_bao_tinh_hinh("c1", "Khách ổn", "px-1")
    assert dien_bien["ghi"][-1][1:3] == ("phu_xe_bao_tinh_hinh", "Khách ổn") and [b[0] for b in da_gui_thong_bao] == ["ddv-1"]
    chuyen["trang_thai"] = "dang_chay"
    with pytest.raises(GiaTriLoi, match="gặp sự cố"):
        sc.phu_xe_bao_tinh_hinh("c1", "x", "px-1")

