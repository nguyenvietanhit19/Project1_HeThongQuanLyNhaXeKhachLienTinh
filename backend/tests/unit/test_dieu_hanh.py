"""Tab Điều hành của điều độ viên, gỡ xe, báo / bỏ hoãn (chốt 29/11/2026) — services/dieu_do_service.py."""

import datetime

import pytest

from app.middleware.auth_middleware import NguoiDungHienTai
from app.services import dieu_do_service as dd
from app.utils.loi import CamTruyCap, GiaTriLoi

UTC = datetime.timezone.utc
BAY_GIO = datetime.datetime(2030, 1, 10, 3, 0, tzinfo=UTC)  # 10:00 giờ VN
DU_NHAN_SU = {"xe-1": (2, 1), "xe-2": (2, 1)}


def ddv():
    return NguoiDungHienTai(id="ddv-1", vai_tro="dieu_do_vien")


def c(**k):
    goc = {"id": "c1", "ma": "T1-DI", "chu_trinh_id": "ct-1", "tuyen_id": "t1", "ma_tuyen": "T1", "ten_tuyen": "A - B", "chieu": "xuoi",
           "gio_khoi_hanh": BAY_GIO + datetime.timedelta(hours=1), "gio_ket_thuc": BAY_GIO + datetime.timedelta(hours=5),
           "ten_diem_di": "A", "ten_diem_den": "B", "trang_thai": "chua_khoi_hanh", "dang_hoan": False,
           "xe_id": "xe-1", "bien_so_xe": "29A-1", "trang_thai_xe": "hoat_dong", "xe_thuc_te_id": None, "bien_so_xe_thuc_te": None,
           "trang_thai_xe_thuc_te": None, "loai_xe_id": "lx-1", "ten_loai_xe": "Limousine", "co_canh_bao_xung_dot_vi_tri": False, "gio_xac_nhan_xuat_phat": None,
           "gio_hoan_thanh": None, "dang_di_chuyen": False, "loai_su_co": None, "ly_do_su_co": None}
    goc.update(k)
    return goc


def ma(vd):
    return [v["ma"] for v in vd]


# ---------- Phân cột ----------
def test_chuyen_on_sap_chay_vao_cot_cho_xuat_phat():
    x = c()
    vd = dd.van_de_chuyen(x, BAY_GIO, DU_NHAN_SU)
    assert vd == [] and dd.cot_dieu_hanh(x, vd) == "cho_xuat_phat"


def test_qua_gio_duoi_30_phut_van_cho_xuat_phat_tren_30_phut_can_xu_ly():
    tre_10 = c(gio_khoi_hanh=BAY_GIO - datetime.timedelta(minutes=10))
    assert dd.cot_dieu_hanh(tre_10, dd.van_de_chuyen(tre_10, BAY_GIO, DU_NHAN_SU)) == "cho_xuat_phat"
    tre_45 = c(gio_khoi_hanh=BAY_GIO - datetime.timedelta(minutes=45))
    vd = dd.van_de_chuyen(tre_45, BAY_GIO, DU_NHAN_SU)
    assert ma(vd) == ["qua_gio"] and "45 phút" in vd[0]["noi_dung"] and dd.cot_dieu_hanh(tre_45, vd) == "can_xu_ly"


def test_chuyen_qua_gio_vua_gan_xe_khong_bien_mat():
    """Chuyến từng hoãn (quá giờ, chưa có xe) vừa được gán xe: hết hoãn nhưng vẫn ở bảng, cột Cần xử lý vì quá giờ chưa xuất phát."""
    x = c(gio_khoi_hanh=BAY_GIO - datetime.timedelta(hours=2), dang_hoan=False)
    vd = dd.van_de_chuyen(x, BAY_GIO, DU_NHAN_SU)
    assert "qua_gio" in ma(vd) and dd.cot_dieu_hanh(x, vd) == "can_xu_ly"


def test_cac_van_de_cua_chuyen_chua_xuat_phat():
    assert ma(dd.van_de_chuyen(c(xe_id=None, bien_so_xe=None), BAY_GIO, DU_NHAN_SU)) == ["chua_co_xe"]
    assert ma(dd.van_de_chuyen(c(xe_id=None, dang_hoan=True), BAY_GIO, DU_NHAN_SU)) == ["dang_hoan"]
    assert ma(dd.van_de_chuyen(c(trang_thai_xe="bao_tri"), BAY_GIO, DU_NHAN_SU)) == ["xe_hong"]
    # xe chạy thay hỏng → xét xe chạy thay, không xét xe gốc
    x = c(trang_thai_xe="bao_tri", xe_thuc_te_id="xe-2", bien_so_xe_thuc_te="30B-2", trang_thai_xe_thuc_te="hoat_dong")
    assert dd.van_de_chuyen(x, BAY_GIO, DU_NHAN_SU) == []
    assert ma(dd.van_de_chuyen(c(), BAY_GIO, {"xe-1": (1, 0)})) == ["thieu_nhan_su"]
    # đang hoãn thì không báo thêm "quá giờ" (đã nêu bằng hoãn)
    assert ma(dd.van_de_chuyen(c(dang_hoan=True, gio_khoi_hanh=BAY_GIO - datetime.timedelta(hours=3)), BAY_GIO, DU_NHAN_SU)) == ["dang_hoan"]


def test_cot_theo_trang_thai_chuyen():
    assert dd.cot_dieu_hanh(c(trang_thai="dang_chay"), []) == "dang_chay"
    assert dd.cot_dieu_hanh(c(trang_thai="gap_su_co"), []) == "can_xu_ly"
    assert dd.cot_dieu_hanh(c(trang_thai="hoan_thanh"), []) == "da_xong"
    assert dd.cot_dieu_hanh(c(trang_thai="da_huy"), []) == "da_xong"


# ---------- Gỡ xe, báo / bỏ hoãn ----------
@pytest.fixture
def gia(monkeypatch):
    kq = {"chu_trinh": [c(), c(id="c2", ma="T1-VE", chieu="nguoc", gio_khoi_hanh=BAY_GIO + datetime.timedelta(hours=7))],
          "bao": [], "chuyen": c(), "dat": []}
    monkeypatch.setattr(dd, "_bay_gio", lambda: BAY_GIO)
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t1", "ma": "T1", "ten": "A - B"}])
    monkeypatch.setattr(dd.repo, "lay_chu_trinh", lambda _id: kq["chu_trinh"])

    def go(chu_trinh_id, kiem_tra):
        kiem_tra([dict(x) for x in kq["chu_trinh"]])
        for x in kq["chu_trinh"]:  # như UPDATE thật: đọc lại sau đó thấy trạng thái mới
            x.update(xe_id=None, bien_so_xe=None, dang_hoan=x["gio_khoi_hanh"] <= BAY_GIO)
        return [dict(x) for x in kq["chu_trinh"]]

    monkeypatch.setattr(dd.repo, "go_xe_cho_chu_trinh", go)
    monkeypatch.setattr(dd.repo, "lay_chuyen", lambda cid: next((x for x in kq["chu_trinh"] if x["id"] == cid), kq["chuyen"]))
    monkeypatch.setattr(dd.repo, "dat_dang_hoan", lambda cid, v, ly_do=None: kq["dat"].append((cid, v, ly_do)) or True)
    monkeypatch.setattr(dd.ve_repo, "tim_khach_hang_dang_hoat_dong_theo_chuyen", lambda cid: [{"khach_hang_id": f"kh-{cid}"}])
    monkeypatch.setattr(dd.thong_bao, "gui", lambda nguoi, nd, **k: kq["bao"].append((nguoi, nd)))
    return kq


def test_go_xe_ca_chu_trinh_va_bao_khach(gia):
    kq = dd.go_xe(ddv(), "ct-1")
    assert kq["trang_thai_gan"] == "chua_gan"
    assert [b[0] for b in gia["bao"]] == ["kh-c1", "kh-c2"] and "bố trí lại xe" in gia["bao"][0][1]


def test_go_xe_chuyen_da_qua_gio_thanh_dang_hoan_va_bao_khach_quyen_huy(gia):
    gia["chu_trinh"][0]["gio_khoi_hanh"] = BAY_GIO - datetime.timedelta(minutes=20)
    dd.go_xe(ddv(), "ct-1")
    assert "đang hoãn" in gia["bao"][0][1] and "hoàn 100%" in gia["bao"][0][1]


def test_go_xe_bi_chan_khi_dang_co_xe_chay_thay_hoac_chua_co_xe(gia):
    gia["chu_trinh"][0]["xe_thuc_te_id"] = "xe-2"
    with pytest.raises(GiaTriLoi, match="trả về xe gốc trước"):
        dd.go_xe(ddv(), "ct-1")
    for x in gia["chu_trinh"]:
        x.update(xe_id=None, xe_thuc_te_id=None)
    with pytest.raises(GiaTriLoi, match="không có chuyến nào"):
        dd.go_xe(ddv(), "ct-1")


def test_go_xe_ngoai_tuyen_phu_trach_bi_chan(gia, monkeypatch):
    monkeypatch.setattr(dd.phan_cong_repo, "danh_sach_tuyen_cua_dieu_do_vien", lambda _id: [{"id": "t9", "ma": "T9", "ten": "X"}])
    with pytest.raises(CamTruyCap):
        dd.go_xe(ddv(), "ct-1")


def test_bao_hoan_va_bo_hoan(gia):
    dd.bao_hoan(ddv(), "c1", "xe thủng lốp")
    assert gia["dat"] == [("c1", True, "xe thủng lốp")] and "thủng lốp" in gia["bao"][0][1] and "hoàn 100%" in gia["bao"][0][1]
    gia["chu_trinh"][0]["dang_hoan"] = True
    dd.bo_hoan(ddv(), "c1")
    assert gia["dat"][-1] == ("c1", False, None) and "29A-1" in gia["bao"][-1][1]


def test_bao_hoan_bo_hoan_cac_truong_hop_khong_duoc(gia):
    gia["chu_trinh"][0]["trang_thai"] = "dang_chay"
    with pytest.raises(GiaTriLoi, match="chưa xuất phát"):
        dd.bao_hoan(ddv(), "c1")
    gia["chu_trinh"][0].update(trang_thai="chua_khoi_hanh", dang_hoan=True)
    with pytest.raises(GiaTriLoi, match="đang hoãn rồi"):
        dd.bao_hoan(ddv(), "c1")
    gia["chu_trinh"][0].update(xe_id=None)
    with pytest.raises(GiaTriLoi, match="chưa có xe"):
        dd.bo_hoan(ddv(), "c1")
    gia["chu_trinh"][0].update(xe_id="xe-1", trang_thai_xe="bao_tri")
    with pytest.raises(GiaTriLoi, match="không hoạt động"):
        dd.bo_hoan(ddv(), "c1")
