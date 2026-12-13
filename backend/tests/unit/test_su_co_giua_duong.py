"""Xử lý sự cố giữa đường (UC-19, chốt 30/11/2026, sửa 07/12/2026) — services/su_co_giua_duong_service.py."""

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
def gia(monkeypatch, da_gui_thong_bao, dien_bien, nhat_ky_dieu_do):
    kq = {"chuyen": c(), "goi": [], "bao": da_gui_thong_bao, "dien_bien": dien_bien, "nhat_ky": nhat_ky_dieu_do}
    monkeypatch.setattr(sc, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t1", "ma": "T1", "ten": "A - B"}])
    monkeypatch.setattr(dd.repo, "lay_chuyen", lambda cid: kq["chuyen"])
    monkeypatch.setattr(sc.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [{"khach_hang_id": f"kh-{cid}"}])
    monkeypatch.setattr(sc.repo, "so_ve_da_hoan_vi_su_co", lambda cid: 0)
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


def test_du_gio_huy_hoan_la_2_tieng_va_chi_loi_nha_xe(gia):
    """Chốt 07/12/2026: bỏ hoàn 3 tiếng; lỗi nhà xe, xe dừng đủ 2 tiếng → khách được hủy nhận hoàn."""
    ch = gia["chuyen"]
    ch["gio_bat_dau_su_co"] = BAY_GIO - datetime.timedelta(hours=1, minutes=59)
    assert not sc.du_gio_hoan(ch, BAY_GIO)
    ch["gio_bat_dau_su_co"] = BAY_GIO - datetime.timedelta(hours=2)
    assert sc.du_gio_hoan(ch, BAY_GIO)
    ch["loai_su_co"] = "loi_khach_quan"
    assert not sc.du_gio_hoan(ch, BAY_GIO)
    assert not hasattr(sc, "hoan_tien_cho_lau") and not hasattr(sc, "huy_phan_con_lai")


def test_huy_chuyen_quay_ve_chi_su_co_khach_quan_va_bat_buoc_ly_do(gia, monkeypatch):
    goi = []
    hoan = [{"ve_id": "v1", "ma_ve": "VE1", "gia": 300000, "khach_hang_id": "kh-9", "hoan_tien_id": "h1"}]
    monkeypatch.setattr(sc.repo, "huy_chuyen_quay_ve", lambda cid: goi.append(cid) or (hoan, 2, 3))
    monkeypatch.setattr(sc.repo, "anh_chup_truoc_khi_huy", lambda cid: {"ve": [], "don": []})
    bao_vai_tro = []
    monkeypatch.setattr(sc, "bao_cac_vai_tro_khi_huy", lambda *a: bao_vai_tro.append(a))
    with pytest.raises(GiaTriLoi, match="khách quan"):
        sc.huy_chuyen_quay_ve(ddv(), "c1", "sạt lở")
    gia["chuyen"]["loai_su_co"] = "loi_khach_quan"
    with pytest.raises(GiaTriLoi, match="lý do"):
        sc.huy_chuyen_quay_ve(ddv(), "c1", "  ")
    kq = sc.huy_chuyen_quay_ve(ddv(), "c1", "Sạt lở km 45")
    assert goi == ["c1"] and gia["dien_bien"]["ghi"][-1][1] == "huy_chuyen_quay_ve"
    assert len(bao_vai_tro) == 1 and bao_vai_tro[0][2] is True  # báo các vai trò, nhánh "quay về"
    assert "3 khách trên xe" in kq["thong_bao"] and "hoàn 100% cho 1 vé" in kq["thong_bao"]
    assert any(b[0] == "kh-9" and "300.000đ" in b[1] and "đúng điểm đã lên" in b[1] for b in gia["bao"])
    assert any(b[0] == "tk-px1" and "Đã quay về xong" in b[1] for b in gia["bao"])
    nk = gia["nhat_ky"][-1]  # nhật ký điều độ: người hủy + ảnh chụp chi tiết vé hoàn
    assert nk[0] == "ddv-1" and nk[1] == "huy_chuyen_quay_ve" and nk[4]["ly_do"] == "Sạt lở km 45"
    assert nk[4]["ve_hoan"][0]["ma_ve"] == "VE1" and nk[4]["tong_tien_hoan"] == 300000


def test_doi_nguyen_nhan_bi_chan_khi_da_co_khach_huy_hoan(gia, monkeypatch):
    monkeypatch.setattr(sc.repo, "doi_nguyen_nhan", lambda cid, loai: True)
    sc.doi_nguyen_nhan(ddv(), "c1", "loi_khach_quan")
    assert "lỗi nhà xe → lỗi khách quan" in gia["dien_bien"]["ghi"][-1][2]
    monkeypatch.setattr(sc.repo, "so_ve_da_hoan_vi_su_co", lambda cid: 3)
    with pytest.raises(GiaTriLoi, match="hủy vé hoàn tiền"):
        sc.doi_nguyen_nhan(ddv(), "c1", "loi_khach_quan")


# ---------------------------------------------------------------- phụ xe xử lý khách khi đang sự cố (chốt 07/12/2026)
@pytest.fixture
def phu_xe(monkeypatch, da_gui_thong_bao, dien_bien):
    from app.repositories import dieu_do_repository
    from app.services import chuyen_xe_service as px
    kq = {"chuyen": c(), "bao": da_gui_thong_bao, "dien_bien": dien_bien}
    monkeypatch.setattr(sc, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(px, "lay_chuyen_cua_phu_xe", lambda cid, nid: kq["chuyen"])
    monkeypatch.setattr(dieu_do_repository, "lay_chuyen", lambda cid: kq["chuyen"])
    monkeypatch.setattr(dd, "nguoi_nhan_thong_bao_cua_tuyen", lambda tid: ["ddv-1"])
    return kq


def test_khach_xuong_giua_duong_khong_hoan(phu_xe, monkeypatch):
    monkeypatch.setattr(sc.repo, "khach_xuong_giua_duong", lambda cid, vid: {"ma_ve": "VE1", "so_ghe": "A01"})
    kq = sc.phu_xe_khach_xuong_giua_duong("c1", "v1", "px-1")  # lỗi nhà xe mới dừng 1 tiếng
    assert "A01" in kq["thong_bao"] and phu_xe["dien_bien"]["ghi"][-1][1] == "khach_xuong_giua_duong"
    assert "không hoàn" in phu_xe["dien_bien"]["ghi"][-1][2]
    phu_xe["chuyen"]["loai_su_co"] = "loi_khach_quan"
    phu_xe["chuyen"]["gio_bat_dau_su_co"] = BAY_GIO - datetime.timedelta(hours=5)
    sc.phu_xe_khach_xuong_giua_duong("c1", "v1", "px-1")  # khách quan: bao lâu cũng chỉ xuống, không hoàn
    # lỗi nhà xe đủ 2 tiếng: không cho ghi "xuống không hoàn" (khách được hoàn)
    phu_xe["chuyen"]["loai_su_co"] = "loi_nha_xe"
    with pytest.raises(GiaTriLoi, match="hoàn 100%"):
        sc.phu_xe_khach_xuong_giua_duong("c1", "v1", "px-1")
    monkeypatch.setattr(sc.repo, "khach_xuong_giua_duong", lambda cid, vid: None)
    phu_xe["chuyen"]["gio_bat_dau_su_co"] = BAY_GIO
    with pytest.raises(GiaTriLoi, match="không còn ở trên xe"):
        sc.phu_xe_khach_xuong_giua_duong("c1", "v1", "px-1")
    phu_xe["chuyen"]["trang_thai"] = "dang_chay"
    with pytest.raises(GiaTriLoi, match="gặp sự cố"):
        sc.phu_xe_khach_xuong_giua_duong("c1", "v1", "px-1")


def test_huy_ve_hoan_tien_chi_loi_nha_xe_du_2_tieng(phu_xe, monkeypatch):
    goi = []
    v = {"ve_id": "v1", "ma_ve": "VE1", "gia": 250000, "khach_hang_id": "kh-1", "hoan_tien_id": "h1", "so_ghe": "B02"}
    monkeypatch.setattr(sc.repo, "huy_ve_hoan_tien_su_co", lambda cid, vid, gio: goi.append((cid, vid, gio)) or v)
    with pytest.raises(GiaTriLoi, match="Chưa đủ 2 tiếng"):
        sc.phu_xe_huy_ve_hoan_tien("c1", "v1", "px-1")
    phu_xe["chuyen"]["gio_bat_dau_su_co"] = BAY_GIO - datetime.timedelta(hours=2, minutes=5)
    kq = sc.phu_xe_huy_ve_hoan_tien("c1", "v1", "px-1")
    assert goi == [("c1", "v1", 2)] and "250.000đ" in kq["thong_bao"]
    assert phu_xe["dien_bien"]["ghi"][-1][1] == "khach_huy_hoan_tien"
    assert {b[0] for b in phu_xe["bao"]} == {"kh-1", "ddv-1"}
    phu_xe["chuyen"]["loai_su_co"] = "loi_khach_quan"
    with pytest.raises(GiaTriLoi, match="khách quan không hoàn"):
        sc.phu_xe_huy_ve_hoan_tien("c1", "v1", "px-1")


def test_quay_ve_tra_khach_tra_hang_va_xac_nhan_xong(phu_xe, monkeypatch):
    ch = phu_xe["chuyen"]
    with pytest.raises(GiaTriLoi, match="đang quay về"):
        sc.phu_xe_tra_khach_quay_ve("c1", "v1", "px-1")
    ch.update(trang_thai="da_huy", loai_su_co="loi_khach_quan", quay_ve_tu_luc=BAY_GIO, quay_ve_xong_luc=None)
    assert sc.dang_quay_ve(ch)
    monkeypatch.setattr(sc.repo, "tra_khach_quay_ve", lambda cid, vid: {"ma_ve": "VE1", "so_ghe": "A01"})
    monkeypatch.setattr(sc.repo, "tra_hang_quay_ve", lambda cid, did, nid: "VD001")
    assert "A01" in sc.phu_xe_tra_khach_quay_ve("c1", "v1", "px-1")["thong_bao"]
    assert "VD001" in sc.phu_xe_tra_hang_quay_ve("c1", "d1", "px-1")["thong_bao"]
    assert [g[1] for g in phu_xe["dien_bien"]["ghi"]] == ["tra_khach_quay_ve", "tra_hang_quay_ve"]
    monkeypatch.setattr(sc.repo, "quay_ve_xong", lambda cid: (False, 2, 1))
    with pytest.raises(GiaTriLoi, match="Còn 2 khách, 1 đơn hàng"):
        sc.phu_xe_quay_ve_xong("c1", "px-1")
    monkeypatch.setattr(sc.repo, "quay_ve_xong", lambda cid: (True, 0, 0))
    sc.phu_xe_quay_ve_xong("c1", "px-1")
    assert phu_xe["dien_bien"]["ghi"][-1][1] == "quay_ve_xong" and [b[0] for b in phu_xe["bao"]] == ["ddv-1"]
    ch["quay_ve_xong_luc"] = BAY_GIO
    assert not sc.dang_quay_ve(ch)
    with pytest.raises(GiaTriLoi, match="đang quay về"):
        sc.phu_xe_quay_ve_xong("c1", "px-1")


def test_bang_dieu_hanh_chuyen_dang_quay_ve_o_cot_dang_chay():
    ch = c(trang_thai="da_huy", loai_su_co="loi_khach_quan", quay_ve_tu_luc=BAY_GIO, quay_ve_xong_luc=None)
    assert dd.cot_dieu_hanh(ch, []) == "dang_chay"
    ch["quay_ve_xong_luc"] = BAY_GIO
    assert dd.cot_dieu_hanh(ch, []) == "da_xong"
    assert dd.cot_dieu_hanh(c(trang_thai="da_huy"), []) == "da_xong"


def test_quay_huy_hoan_loi_nha_xe_can_du_2_tieng_ke_ca_khach_tren_xe():
    from app.services import quay_ve_service as qv
    v = {"trang_thai": "da_len_xe", "trang_thai_chuyen": "gap_su_co", "loai_su_co": "loi_nha_xe", "dang_hoan": False,
         "gio_bat_dau_su_co": datetime.datetime.now(UTC) - datetime.timedelta(minutes=90)}
    assert not qv._duoc_huy_hoan(v)
    v["gio_bat_dau_su_co"] = datetime.datetime.now(UTC) - datetime.timedelta(hours=2, minutes=1)
    assert qv._duoc_huy_hoan(v)
    assert qv._duoc_huy_hoan({**v, "trang_thai": "da_thanh_toan"})
    assert not qv._duoc_huy_hoan({**v, "trang_thai": "da_xuong_xe"})
    assert not qv._duoc_huy_hoan({**v, "loai_su_co": "loi_khach_quan"})
    # chuyến hoãn: như cũ, chỉ vé chưa lên xe
    assert qv._duoc_huy_hoan({"trang_thai": "da_thanh_toan", "trang_thai_chuyen": "chua_khoi_hanh", "dang_hoan": True})
    assert not qv._duoc_huy_hoan({"trang_thai": "da_thanh_toan", "trang_thai_chuyen": "chua_khoi_hanh", "dang_hoan": False})


def test_danh_gia_xe_thay_khac_loai_chi_canh_bao_xe_ban_va_trung_lich_bi_chan(gia, monkeypatch):
    tuong_lai = [{"id": "c2", "ma": "T1-VE", "xe_id": "xe-1", "bien_so_xe": "29A-1", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=6),
                  "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=11)}]
    lich = [
        {"xe_chay_id": "xe-ban", "id": "k1", "ma": "K1", "trang_thai": "dang_chay", "gio_khoi_hanh": BAY_GIO, "gio_ket_thuc": BAY_GIO},
        {"xe_chay_id": "xe-trung", "id": "k2", "ma": "K2", "trang_thai": "chua_khoi_hanh",
         "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=7), "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=9)},
    ]
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: lich)
    monkeypatch.setattr(sc.repo, "vi_tri_cac_xe", lambda ids, tu, t: {})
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
    tuong_lai = [{"id": "c2", "ma": "T1-VE", "xe_id": "xe-1", "bien_so_xe": "29A-1", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=6),
                  "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=11)}]
    monkeypatch.setattr(sc.repo, "chuyen_chua_chay_cua_xe", lambda xe_id, bo_qua: tuong_lai)
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: [])
    monkeypatch.setattr(sc.repo, "vi_tri_cac_xe", lambda ids, tu, t: {})
    monkeypatch.setattr(sc.dieu_do_repo, "danh_sach_xe_de_chon", lambda: [xe("xe-1"), xe("xe-2", loai_xe_id="lx-2", ten_loai_xe="Giường nằm")])
    goi = {}

    def thay(cid, moi, hong, ids, kiem_tra, xe_thay_hong=False):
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


def _gia_lap_xe_y_dang_chay_thay(gia, monkeypatch, **chuyen):
    """X (xe-1, 29A-1) là xe gốc; Y (xe-2, 51H1) đang chạy thay; Z (xe-3) rảnh. Y còn 1 chuyến chạy thay cho X + 1 chuyến của chính Y."""
    gia["chuyen"].update(xe_thuc_te_id="xe-2", bien_so_xe_thuc_te="51H1", **chuyen)
    tuong_lai = [
        {"id": "c2", "ma": "T1-VE", "xe_id": "xe-1", "bien_so_xe": "29A-1", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=6),
         "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=11)},
        {"id": "c3", "ma": "T1-Y", "xe_id": "xe-2", "bien_so_xe": "51H1", "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=20),
         "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=25)},
    ]
    hoi = []
    monkeypatch.setattr(sc.repo, "chuyen_chua_chay_cua_xe", lambda xe_id, bo_qua: hoi.append(xe_id) or tuong_lai)
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: [])
    monkeypatch.setattr(sc.repo, "vi_tri_cac_xe", lambda ids, tu, t: {})
    monkeypatch.setattr(sc.dieu_do_repo, "danh_sach_xe_de_chon", lambda: [xe("xe-1", trang_thai="bao_tri"), xe("xe-2"), xe("xe-3")])
    goi = {}

    def thay(cid, moi, hong, ids, kiem_tra, xe_thay_hong=False):
        kiem_tra()
        goi.update(moi=moi, hong=hong, ids=ids, xe_thay_hong=xe_thay_hong)

    monkeypatch.setattr(sc.repo, "thay_xe_giua_duong", thay)
    return goi, hoi


def test_xe_chay_thay_lai_hong_thi_xe_hong_la_xe_chay_thay(gia, monkeypatch):
    """Trường hợp 1 (13/12/2026): Y chạy thay X rồi Y hỏng → xe hỏng là Y; Z nhận mọi chuyến chưa chạy của Y; diễn biến nói rõ xe gốc."""
    goi, hoi = _gia_lap_xe_y_dang_chay_thay(gia, monkeypatch)
    ds = sc.danh_sach_xe_thay(ddv(), "c1")
    assert ds["xe_hong"] == {"xe_id": "xe-2", "bien_so": "51H1"} and [x["xe_id"] for x in ds["cac_xe"] if x["hop_le"]] == ["xe-3"]
    sc.thay_xe_giua_duong(ddv(), "c1", "xe-3")
    assert goi == {"moi": "xe-3", "hong": "xe-2", "ids": ["c2", "c3"], "xe_thay_hong": False} and set(hoi) == {"xe-2"}
    ghi = {g[0][0] if isinstance(g[0], list) else g[0]: g[2] for g in gia["dien_bien"]["ghi"] if g[1] == "xe_chay_thay"}
    assert "chạy thay xe gốc 29A-1 (thay xe chạy thay 51H1 bị hỏng ở chuyến T1-DI)" in ghi["c2"]
    assert "chạy thay xe 51H1 (xe hỏng ở chuyến T1-DI)" in ghi["c3"]


def test_xe_thay_dang_toi_hong_tren_duong_dieu_xe_khac(gia, monkeypatch):
    """Trường hợp 2 (13/12/2026): Y đã được điều tới (đang tới) thì hỏng → điều Z thay chính Y, Y bảo trì."""
    goi, _ = _gia_lap_xe_y_dang_chay_thay(gia, monkeypatch, gio_dieu_xe_thay=BAY_GIO - datetime.timedelta(minutes=30))
    with pytest.raises(GiaTriLoi, match="Đã điều xe 51H1"):  # nút thường vẫn bị chặn
        sc.thay_xe_giua_duong(ddv(), "c1", "xe-3")
    assert sc.danh_sach_xe_thay(ddv(), "c1", xe_thay_hong=True)["xe_hong"]["xe_id"] == "xe-2"
    sc.thay_xe_giua_duong(ddv(), "c1", "xe-3", xe_thay_hong=True)
    assert goi == {"moi": "xe-3", "hong": "xe-2", "ids": ["c2", "c3"], "xe_thay_hong": True}
    dau = gia["dien_bien"]["ghi"][0]
    assert dau[1] == "xe_thay_giua_duong" and "Xe thay 51H1 đang tới thì gặp sự cố trên đường" in dau[2]
    assert any(b[0] == "kh-c1" and "đang tới thay gặp sự cố" in b[1] for b in gia["bao"])


def test_bao_xe_thay_hong_khi_chua_dieu_xe_thay_bi_chan(gia, monkeypatch):
    _gia_lap_xe_y_dang_chay_thay(gia, monkeypatch)
    with pytest.raises(GiaTriLoi, match="chưa điều xe thay nào đang tới"):
        sc.thay_xe_giua_duong(ddv(), "c1", "xe-3", xe_thay_hong=True)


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



def test_danh_gia_xe_thay_xe_xa_tuyen_bi_chan_va_xe_nhieu_trang_thai_hien_du(gia, monkeypatch):
    monkeypatch.setattr(sc.repo, "lich_cac_xe", lambda ids, tu: [])
    monkeypatch.setattr(sc.repo, "vi_tri_cac_xe", lambda ids, tu, t: {
        "xe-xa": {"ten_diem": "VP số 5", "ten_khu_vuc": "Vinh", "dia_chi": "Trần Hưng Đạo", "tren_tuyen": False},
        "xe-gan": {"ten_diem": "Mỹ Đình", "ten_khu_vuc": "Hà Nội", "dia_chi": "x", "tren_tuyen": True},
    })
    ds = [xe("xe-1"), xe("xe-xa", so_tai_xe_hieu_luc=0, so_phu_xe_hieu_luc=0, loai_xe_id="lx-2", ten_loai_xe="Giường nằm"), xe("xe-gan")]
    kq = {x["xe_id"]: x for x in sc._danh_gia_xe_thay(gia["chuyen"], ds, [], "xe-1")}
    xa = kq["xe-xa"]
    assert not xa["hop_le"] and [t["ma"] for t in xa["trang_thai"]] == ["xa_tuyen", "khac_loai", "thieu_nhan_su"]
    assert [t["chan"] for t in xa["trang_thai"]] == [True, False, False] and xa["vi_tri"]["ten_khu_vuc"] == "Vinh"
    assert kq["xe-gan"]["hop_le"] and kq["xe-gan"]["trang_thai"] == []
