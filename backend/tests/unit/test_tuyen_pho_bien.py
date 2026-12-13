"""Tuyến phổ biến trên trang chủ khách hàng: kiểm tra chặng, giá, ảnh (thứ tự tải → lưu → xóa ảnh cũ), danh sách công khai."""

import psycopg2
import pytest

from app.services import tuyen_pho_bien_service as s
from app.utils.loi import GiaTriLoi, KhongTimThay, LoiHeThong, XungDot

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100

KV = [  # tuyến Vinh - Hà Nội - SaPa
    {"id": "vinh", "ma": "KV1", "ten": "TP Vinh", "tinh_thanh": "Nghệ An", "co_van_phong": True},
    {"id": "hn", "ma": "KV2", "ten": "TP. Hà Nội", "tinh_thanh": "Hà Nội", "co_van_phong": True},
    {"id": "hn2", "ma": "KV4", "ten": "Gia Lâm", "tinh_thanh": "Hà Nội", "co_van_phong": True},
    {"id": "sapa", "ma": "KV3", "ten": "SaPa", "tinh_thanh": "Lào Cai", "co_van_phong": False},
]


def _dong(**them):
    r = {"id": "p1", "tuyen_id": "t1", "ma_tuyen": "T001", "ten_tuyen": "Vinh - HN - SaPa", "khu_vuc_di_id": "hn", "ma_di": "KV2",
         "ten_di": "TP. Hà Nội", "khu_vuc_den_id": "sapa", "ma_den": "KV3", "ten_den": "SaPa", "gia_tu": 300000, "gia_goc_gach": None,
         "anh_public_id": "anh/cu", "thu_tu": 1, "dang_hien": True, "con_hop_le": True}
    r.update(them)
    return r


@pytest.fixture
def kho(monkeypatch):
    ghi = {"tai": [], "xoa": [], "tao": [], "sua": [], "loi_tao": None, "sua_kq": {"anh_cu": None}, "tim": _dong()}
    monkeypatch.setattr(s.repo, "khu_vuc_theo_tuyen", lambda t=None: [dict(k, tuyen_id="t1", ma_tuyen="T001", ten_tuyen="X") for k in KV] if t in (None, "t1") else [])
    monkeypatch.setattr(s.repo, "tim", lambda i: dict(ghi["tim"]) if ghi["tim"] else None)

    def tao(*a):
        if ghi["loi_tao"]:
            raise ghi["loi_tao"]
        ghi["tao"].append(a)
        return "p1"
    monkeypatch.setattr(s.repo, "tao", tao)
    monkeypatch.setattr(s.repo, "sua", lambda *a: ghi["sua"].append(a) or ghi["sua_kq"])
    monkeypatch.setattr(s.anh, "tai_anh_cong_khai_len", lambda du_lieu, thu_muc: ghi["tai"].append(thu_muc) or ghi.get("public_id_moi", "anh/moi"))
    monkeypatch.setattr(s.anh, "xoa_anh_cong_khai", lambda p: ghi["xoa"].append(p) or True)
    monkeypatch.setattr(s.anh, "url_anh_cong_khai", lambda p: f"https://anh/{p}")
    return ghi


def test_chang_con_va_chieu_nguoc_deu_duoc(kho):
    s.tao("t1", "hn", "vinh", 320000, None, PNG)  # chiều ngược của tuyến
    s.tao("t1", "vinh", "sapa", 590000, 650000, PNG)  # cả tuyến
    assert [a[1:3] for a in kho["tao"]] == [("hn", "vinh"), ("vinh", "sapa")]


@pytest.mark.parametrize("di, den, chu", [
    ("hn", "hn", "khác nhau"),
    ("hn", "dn", "nằm trên tuyến"),
    ("sapa", "hn", "không có văn phòng"),
    ("hn", "hn2", "hai tỉnh/thành khác nhau"),
])
def test_chang_khong_hop_le(kho, di, den, chu):
    with pytest.raises(GiaTriLoi, match=chu):
        s.tao("t1", di, den, 300000, None, PNG)
    assert kho["tai"] == [] and kho["tao"] == []


def test_tuyen_khong_ton_tai(kho):
    with pytest.raises(GiaTriLoi, match="Tuyến không tồn tại"):
        s.tao("t9", "hn", "sapa", 300000, None, PNG)


@pytest.mark.parametrize("gia_tu, gach", [(0, None), (-1, None), (10_000_001, None), (300000, 300000), (300000, 200000)])
def test_gia_khong_hop_le(kho, gia_tu, gach):
    with pytest.raises(GiaTriLoi):
        s.tao("t1", "hn", "sapa", gia_tu, gach, PNG)
    assert kho["tai"] == []


def test_tao_bat_buoc_anh_va_dung_dinh_dang(kho):
    with pytest.raises(GiaTriLoi, match="Chọn ảnh"):
        s.tao("t1", "hn", "sapa", 300000, None, None)
    with pytest.raises(GiaTriLoi, match="JPEG, PNG"):
        s.tao("t1", "hn", "sapa", 300000, None, b"GIF89a" + b"0" * 10)
    assert kho["tai"] == []


def test_tao_thanh_cong_tra_url_anh(kho):
    the = s.tao("t1", "hn", "sapa", 300000, 350000, PNG)
    assert kho["tai"] == [s.anh.THU_MUC_ANH_TUYEN_PHO_BIEN]
    assert kho["tao"] == [("t1", "hn", "sapa", 300000, 350000, "anh/moi")]
    assert the["anh_url"] == "https://anh/anh/cu" and "anh_public_id" not in the


def test_tao_trung_chang_xoa_anh_vua_tai(kho):
    kho["loi_tao"] = psycopg2.errors.UniqueViolation()
    with pytest.raises(XungDot):
        s.tao("t1", "hn", "sapa", 300000, None, PNG)
    assert kho["xoa"] == ["anh/moi"]


def test_tao_loi_db_khac_cung_xoa_anh_vua_tai(kho):
    kho["loi_tao"] = RuntimeError("db")
    with pytest.raises(RuntimeError):
        s.tao("t1", "hn", "sapa", 300000, None, PNG)
    assert kho["xoa"] == ["anh/moi"]


def test_tai_anh_loi(kho, monkeypatch):
    monkeypatch.setattr(s.anh, "tai_anh_cong_khai_len", lambda *a: None)
    with pytest.raises(LoiHeThong):
        s.tao("t1", "hn", "sapa", 300000, None, PNG)
    assert kho["tao"] == []


def test_sua_chi_gia_khong_dung_anh(kho):
    s.sua("p1", 280000, None, None)
    assert kho["sua"] == [("p1", 280000, None, None)] and kho["tai"] == [] and kho["xoa"] == []


def test_sua_doi_anh_xoa_anh_cu_sau_khi_luu(kho):
    kho["sua_kq"] = {"anh_cu": "anh/cu"}
    s.sua("p1", 280000, None, PNG)
    assert kho["sua"] == [("p1", 280000, None, "anh/moi")] and kho["xoa"] == ["anh/cu"]


def test_sua_the_vua_bi_xoa_thi_don_anh_moi(kho):
    kho["sua_kq"] = None
    with pytest.raises(KhongTimThay):
        s.sua("p1", 280000, None, PNG)
    assert kho["xoa"] == ["anh/moi"]


def test_sua_khong_co_the(kho):
    kho["tim"] = None
    with pytest.raises(KhongTimThay):
        s.sua("p1", 280000, None, PNG)
    assert kho["tai"] == []


def test_xoa_the_xoa_anh(kho, monkeypatch):
    monkeypatch.setattr(s.repo, "xoa", lambda i: "anh/cu" if i == "p1" else None)
    s.xoa("p1")
    assert kho["xoa"] == ["anh/cu"]
    with pytest.raises(KhongTimThay):
        s.xoa("p9")


def test_doi_thu_tu(kho, monkeypatch):
    monkeypatch.setattr(s.repo, "doi_thu_tu", lambda i, h: "khong_co" if i == "p9" else "o_bien")
    monkeypatch.setattr(s.repo, "danh_sach", lambda: [_dong()])
    assert len(s.doi_thu_tu("p1", "len")) == 1  # đứng đầu rồi: không lỗi, trả danh sách
    with pytest.raises(KhongTimThay):
        s.doi_thu_tu("p9", "len")
    with pytest.raises(GiaTriLoi):
        s.doi_thu_tu("p1", "ngang")


def test_cong_khai_chi_the_dang_hien_va_hop_le(kho, monkeypatch):
    monkeypatch.setattr(s.repo, "danh_sach", lambda: [
        _dong(id="a"), _dong(id="b", dang_hien=False), _dong(id="c", con_hop_le=False), _dong(id="d", gia_goc_gach=400000)])
    ds = s.danh_sach_cong_khai()
    assert [t["id"] for t in ds] == ["a", "d"]
    assert set(ds[0]) == {"id", "ma_di", "ten_di", "ma_den", "ten_den", "gia_tu", "gia_goc_gach", "anh_url"}
    assert ds[1]["gia_goc_gach"] == 400000


def test_lua_chon_tuyen_gom_khu_vuc_theo_tuyen(kho):
    ds = s.lua_chon_tuyen()
    assert len(ds) == 1 and [k["id"] for k in ds[0]["khu_vuc"]] == ["vinh", "hn", "hn2", "sapa"]


def test_goi_y_gia(kho, monkeypatch):
    import datetime
    monkeypatch.setattr(s.repo, "gia_goc_hien_hanh", lambda *a: {"gia_goc": 300000, "ap_dung_tu": datetime.date(2026, 12, 1), "ap_dung_den": datetime.date(2026, 12, 31)})
    assert s.goi_y_gia("t1", "hn", "sapa")["gia_goc"] == 300000
    monkeypatch.setattr(s.repo, "gia_goc_hien_hanh", lambda *a: None)
    assert s.goi_y_gia("t1", "hn", "sapa") is None
