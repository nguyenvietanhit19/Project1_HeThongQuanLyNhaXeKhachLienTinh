"""Nhóm A xử lý sự cố (chốt 29/11/2026): phụ xe báo xe hỏng trước giờ chạy, điều độ viên xác nhận xe chạy được, lý do hoãn,
diễn biến chuyến + báo phụ xe khi điều độ viên quyết định — chuyen_xe_service + dieu_do_service."""

import datetime

import pytest

from app.middleware.auth_middleware import NguoiDungHienTai
from app.services import chuyen_xe_service as svc
from app.services import dieu_do_service as dd
from app.utils.loi import GiaTriLoi

UTC = datetime.timezone.utc
BAY_GIO = datetime.datetime(2030, 1, 10, 3, 0, tzinfo=UTC)  # 10:00 giờ VN
DU_NHAN_SU = {"xe-1": (2, 1)}


def chuyen_px(**k):
    goc = {"id": "c1", "ma": "T1-DI", "tuyen_id": "t1", "xe_id": "xe-1", "xe_thuc_te_id": None, "trang_thai": "chua_khoi_hanh",
           "dang_hoan": False, "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=1), "bao_xe_hong_luc": None, "bao_xe_hong_mo_ta": None}
    goc.update(k)
    return goc


@pytest.fixture
def phu_xe(monkeypatch):
    kq = {"chuyen": chuyen_px(), "dat": [], "xoa": [], "bao_ddv": []}
    monkeypatch.setattr(svc, "lay_chuyen_cua_phu_xe", lambda cid, nid: kq["chuyen"])
    monkeypatch.setattr(svc.chuyen_xe_repo, "dat_bao_xe_hong", lambda cid, mo_ta: kq["dat"].append((cid, mo_ta)) or True)
    monkeypatch.setattr(svc.chuyen_xe_repo, "xoa_bao_xe_hong", lambda cid: kq["xoa"].append(cid) or True)
    monkeypatch.setattr(svc.chuyen_xe_repo, "lay_ten_tuyen_va_bien_so", lambda tuyen_id, xe_id: {"tuyen_ten": "A - B", "bien_so": "29A-1"})
    monkeypatch.setattr(svc.nguoi_dung_repo, "tim_theo_id", lambda nid: {"ho_ten": "Phụ Xe An"})
    monkeypatch.setattr(svc.phan_cong_repo, "danh_sach_id_dieu_do_vien_cua_tuyen", lambda tuyen_id: ["ddv-1"])
    monkeypatch.setattr(svc.thong_bao_repo, "tao", lambda nguoi, nd, duong_dan=None, **k: kq["bao_ddv"].append((nguoi, nd, duong_dan)))
    monkeypatch.setattr(svc, "broadcast_sync", lambda nguoi, nd: None)
    return kq


# ---------- Phụ xe báo xe hỏng ----------
def test_phu_xe_bao_xe_hong_ghi_dien_bien_va_bao_dieu_do_vien_dung_chuyen(phu_xe, dien_bien):
    svc.bao_xe_hong("c1", "  Thủng lốp sau  ", "px-1")
    assert phu_xe["dat"] == [("c1", "Thủng lốp sau")]
    assert dien_bien["ghi"] == [(["c1"], "bao_xe_hong", "Báo xe hỏng trước giờ chạy: Thủng lốp sau", "px-1")]
    nguoi, nd, duong_dan = phu_xe["bao_ddv"][0]
    assert nguoi == "ddv-1" and "Phụ Xe An" in nd and "29A-1" in nd and "Thủng lốp sau" in nd
    assert duong_dan == "/nhan-vien/dieu-do/dieu-hanh.html?chuyen=c1"


@pytest.mark.parametrize("mo_ta", ["", "   ", "x" * 301])
def test_phu_xe_bao_xe_hong_mo_ta_khong_hop_le(phu_xe, mo_ta):
    with pytest.raises(GiaTriLoi):
        svc.bao_xe_hong("c1", mo_ta, "px-1")
    assert phu_xe["dat"] == []


@pytest.mark.parametrize("trang_thai", ["dang_chay", "gap_su_co", "hoan_thanh", "da_huy"])
def test_phu_xe_chi_bao_xe_hong_khi_chua_xuat_phat(phu_xe, trang_thai):
    phu_xe["chuyen"]["trang_thai"] = trang_thai
    with pytest.raises(GiaTriLoi, match="trước khi xuất phát"):
        svc.bao_xe_hong("c1", "hỏng", "px-1")
    assert phu_xe["dat"] == []


def test_phu_xe_khong_bao_trung_va_chuyen_vua_doi_thi_bao_loi(phu_xe, monkeypatch, dien_bien):
    phu_xe["chuyen"]["bao_xe_hong_luc"] = BAY_GIO
    with pytest.raises(GiaTriLoi, match="đã được báo"):
        svc.bao_xe_hong("c1", "hỏng", "px-1")
    phu_xe["chuyen"]["bao_xe_hong_luc"] = None
    monkeypatch.setattr(svc.chuyen_xe_repo, "dat_bao_xe_hong", lambda cid, mo_ta: False)
    with pytest.raises(GiaTriLoi, match="tải lại"):
        svc.bao_xe_hong("c1", "hỏng", "px-1")
    assert dien_bien["ghi"] == [] and phu_xe["bao_ddv"] == []


def test_xe_dang_bao_hong_thi_chua_xuat_phat_duoc(monkeypatch):
    monkeypatch.setattr(svc, "_bay_gio", lambda: BAY_GIO + datetime.timedelta(hours=2))
    with pytest.raises(GiaTriLoi, match="báo hỏng"):
        svc.kiem_tra_co_the_xuat_phat(chuyen_px(bao_xe_hong_luc=BAY_GIO, bao_xe_hong_mo_ta="hỏng"))
    svc.kiem_tra_co_the_xuat_phat(chuyen_px())  # hết báo thì xuất phát được


def test_phu_xe_bao_xe_da_sua_xong(phu_xe, dien_bien):
    with pytest.raises(GiaTriLoi, match="không có báo"):
        svc.xe_da_sua_xong("c1", "px-1")
    phu_xe["chuyen"].update(bao_xe_hong_luc=BAY_GIO, bao_xe_hong_mo_ta="hỏng", dang_hoan=True)
    svc.xe_da_sua_xong("c1", "px-1")
    assert phu_xe["xoa"] == ["c1"] and dien_bien["ghi"][-1][1] == "xe_da_sua_xong"
    assert "đã sửa xong" in phu_xe["bao_ddv"][-1][1] and "cần bỏ hoãn" in phu_xe["bao_ddv"][-1][1]


def test_bao_su_co_tren_duong_cung_ghi_dien_bien(monkeypatch, dien_bien):
    monkeypatch.setattr(svc, "lay_chuyen_cua_phu_xe", lambda cid, nid: chuyen_px(trang_thai="dang_chay"))
    monkeypatch.setattr(svc.chuyen_xe_repo, "cap_nhat_gap_su_co", lambda cid, loai, ly_do, *a: True)
    monkeypatch.setattr(svc.chuyen_xe_repo, "gan_co_xung_dot_vi_tri_cho_chuyen_tuong_lai", lambda xe_id, cid: None)
    monkeypatch.setattr(svc.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [])
    monkeypatch.setattr(svc.phan_cong_repo, "danh_sach_id_dieu_do_vien_cua_tuyen", lambda tuyen_id: [])
    monkeypatch.setattr(svc.nguoi_dung_repo, "danh_sach_id_theo_vai_tro", lambda vai_tro, chi_dang_hoat_dong=False: [])
    svc.bao_su_co("c1", "loi_nha_xe", "Nổ lốp", "px-1")
    assert dien_bien["ghi"] == [(["c1"], "bao_su_co", "Báo xe không đi tiếp được (lỗi nhà xe): Nổ lốp", "px-1")]


# ---------- Điều độ viên ----------
def ddv():
    return NguoiDungHienTai(id="ddv-1", vai_tro="dieu_do_vien")


def c_dd(**k):
    goc = {"id": "c1", "ma": "T1-DI", "chu_trinh_id": "ct-1", "tuyen_id": "t1", "ma_tuyen": "T1", "ten_tuyen": "A - B", "chieu": "xuoi",
           "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=1), "trang_thai": "chua_khoi_hanh", "dang_hoan": False,
           "xe_id": "xe-1", "bien_so_xe": "29A-1", "trang_thai_xe": "hoat_dong", "xe_thuc_te_id": None, "bien_so_xe_thuc_te": None,
           "trang_thai_xe_thuc_te": None, "co_canh_bao_xung_dot_vi_tri": False, "ly_do_hoan": None, "bao_xe_hong_luc": None, "bao_xe_hong_mo_ta": None}
    goc.update(k)
    return goc


def test_van_de_hien_bao_xe_hong_va_ly_do_hoan():
    vd = dd.van_de_chuyen(c_dd(bao_xe_hong_luc=BAY_GIO, bao_xe_hong_mo_ta="Thủng lốp"), BAY_GIO, DU_NHAN_SU)
    assert [v["ma"] for v in vd] == ["phu_xe_bao_hong"] and vd[0]["muc_do"] == "khan"
    assert vd[0]["noi_dung"] == "Phụ xe báo xe hỏng lúc 10:00 10/01: Thủng lốp"
    vd = dd.van_de_chuyen(c_dd(dang_hoan=True, ly_do_hoan="chờ xe thay"), BAY_GIO, DU_NHAN_SU)
    assert vd[0]["noi_dung"] == "Đang hoãn (chờ xe thay)"


@pytest.fixture
def dieu_do(monkeypatch, dien_bien, da_gui_thong_bao):
    from app.repositories import chuyen_xe_repository

    kq = {"chuyen": c_dd(), "xoa": [], "dat": []}
    monkeypatch.setattr(dd, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t1", "ma": "T1", "ten": "A - B"}])
    monkeypatch.setattr(dd.repo, "lay_chuyen", lambda cid: kq["chuyen"])
    monkeypatch.setattr(dd.repo, "dat_dang_hoan", lambda cid, v, ly_do=None: kq["dat"].append((cid, v, ly_do)) or True)
    monkeypatch.setattr(dd.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [])
    monkeypatch.setattr(chuyen_xe_repository, "xoa_bao_xe_hong", lambda cid: kq["xoa"].append(cid) or True)
    dien_bien["phu_xe_cua_xe"]["xe-1"] = ["tk-px-1"]
    kq["bao"] = da_gui_thong_bao
    return kq


def test_bao_hoan_luu_ly_do_ghi_dien_bien_va_bao_phu_xe(dieu_do, dien_bien):
    dd.bao_hoan(ddv(), "c1", "  chờ xe thay  ")
    assert dieu_do["dat"] == [("c1", True, "chờ xe thay")]
    assert dien_bien["ghi"] == [(["c1"], "bao_hoan", "Báo hoãn chuyến. Lý do: chờ xe thay", "ddv-1")]
    px = [b for b in dieu_do["bao"] if b[0] == "tk-px-1"]
    assert len(px) == 1 and "T1-DI" in px[0][1] and "chờ xe thay" in px[0][1]


def test_dieu_do_vien_xac_nhan_xe_chay_duoc(dieu_do, dien_bien):
    with pytest.raises(GiaTriLoi, match="không có báo"):
        dd.xac_nhan_xe_chay_duoc(ddv(), "c1")
    dieu_do["chuyen"].update(bao_xe_hong_luc=BAY_GIO, bao_xe_hong_mo_ta="hỏng")
    dd.xac_nhan_xe_chay_duoc(ddv(), "c1")
    assert dieu_do["xoa"] == ["c1"]
    assert dien_bien["ghi"][-1][1] == "xac_nhan_xe_chay_duoc" and [b[0] for b in dieu_do["bao"]] == ["tk-px-1"]


def test_gan_xe_ghi_gan_hoac_doi_xe_va_bao_phu_xe_ca_hai_xe(monkeypatch, dien_bien, da_gui_thong_bao):
    chu_trinh = [c_dd(xe_id=None, bien_so_xe=None), c_dd(id="c2", ma="T1-VE", chieu="nguoc")]
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t1", "ma": "T1", "ten": "A - B"}])
    monkeypatch.setattr(dd, "danh_gia_xe", lambda chuyen_xet, xe, lich: [])
    monkeypatch.setattr(dd, "_khung_chu_trinh", lambda chuyen_xet: (None, None, None))

    def gan(chu_trinh_id, xe_id, kiem_tra):
        kiem_tra([dict(x) for x in chu_trinh], {"id": xe_id, "bien_so": "30B-2"}, lambda *a: {})
        return [{**x, "xe_id": xe_id, "bien_so_xe": "30B-2"} for x in chu_trinh]

    monkeypatch.setattr(dd.repo, "gan_xe_cho_chu_trinh", gan)
    monkeypatch.setattr(dd, "_dung_chu_trinh", lambda chuyen, *a: {"cac_chuyen": chuyen})
    dien_bien["phu_xe_cua_xe"].update({"xe-1": ["tk-cu"], "xe-2": ["tk-moi"]})
    dd.gan_xe(ddv(), "ct-1", "xe-2")
    assert [(g[0], g[1], g[2]) for g in dien_bien["ghi"]] == [(["c2"], "doi_xe", "Đổi xe 29A-1 sang xe 30B-2"), (["c1"], "gan_xe", "Gán xe 30B-2")]
    # đổi xe: báo phụ xe cả xe cũ lẫn xe mới; gán mới: chỉ xe mới
    assert sorted(b[0] for b in da_gui_thong_bao) == ["tk-cu", "tk-moi", "tk-moi"]


# ---------- Xe còn kẹt ở chuyến khác (gặp sự cố / đang chạy) thì không xuất phát được (chốt 30/11/2026) ----------
def test_xe_dang_gap_su_co_o_chuyen_khac_thi_chua_xuat_phat_duoc(monkeypatch, xe_dang_ban):
    monkeypatch.setattr(svc, "_bay_gio", lambda: BAY_GIO + datetime.timedelta(hours=2))
    xe_dang_ban.append({"xe_chay_id": "xe-1", "id": "c0", "ma": "T1-DI-TRUOC", "trang_thai": "gap_su_co", "gio_khoi_hanh": BAY_GIO})
    with pytest.raises(GiaTriLoi, match="gặp sự cố ở chuyến T1-DI-TRUOC"):
        svc.kiem_tra_co_the_xuat_phat(chuyen_px())
    xe_dang_ban[0].update(trang_thai="dang_chay")
    with pytest.raises(GiaTriLoi, match="đang chạy chuyến T1-DI-TRUOC"):
        svc.kiem_tra_co_the_xuat_phat(chuyen_px())
    # đã cho xe khác chạy thay → xét xe chạy thay, xe gốc bận không còn chặn
    svc.kiem_tra_co_the_xuat_phat(chuyen_px(xe_thuc_te_id="xe-2"))


def test_danh_sach_chuyen_cua_toi_gan_xe_dang_ban(monkeypatch, xe_dang_ban):
    monkeypatch.setattr(svc.nhan_su_repo, "tim_theo_nguoi_dung_id", lambda nid: {"id": "ns-1", "chuc_danh": "phu_xe"})
    monkeypatch.setattr(svc.nhan_su_repo, "tim_xe_dang_gan", lambda nsid: "xe-1")
    di = chuyen_px(id="c0", trang_thai="gap_su_co", xe_chay_id="xe-1", gio_khoi_hanh=BAY_GIO - datetime.timedelta(hours=3))
    ve = chuyen_px(id="c1", xe_chay_id="xe-1")
    monkeypatch.setattr(svc.chuyen_xe_repo, "tim_chuyen_cua_xe", lambda xe_id: [di, ve])
    xe_dang_ban.append({"xe_chay_id": "xe-1", "id": "c0", "ma": "T1-DI", "trang_thai": "gap_su_co", "gio_khoi_hanh": di["gio_khoi_hanh"]})
    kq = {c["id"]: c for c in svc.danh_sach_chuyen_cua_toi("px-1")}
    assert kq["c0"]["xe_dang_ban"] is None  # chính chuyến gặp sự cố
    assert kq["c1"]["xe_dang_ban"]["ma"] == "T1-DI"


def test_dieu_do_thay_van_de_xe_dang_su_co():
    vd = dd.van_de_chuyen(c_dd(ma_chuyen_su_co_cua_xe="T1-DI-TRUOC", co_canh_bao_xung_dot_vi_tri=True), BAY_GIO, DU_NHAN_SU)
    assert [v["ma"] for v in vd] == ["xe_dang_su_co"] and vd[0]["muc_do"] == "khan" and "T1-DI-TRUOC" in vd[0]["noi_dung"]
