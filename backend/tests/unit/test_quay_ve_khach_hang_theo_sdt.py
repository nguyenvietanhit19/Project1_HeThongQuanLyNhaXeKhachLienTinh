"""Tên người mua tại quầy được cố định theo số điện thoại đã lưu."""

from types import SimpleNamespace
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.schemas.quay_ve_schema import BanVeRequest
from app.services import quay_ve_service as service
from app.utils.loi import GiaTriLoi


PHONE = "0912345678"


@pytest.fixture(autouse=True)
def _diem_cua_chuyen(monkeypatch):
    # Lộ trình giả: văn phòng của nhân viên (khu vực đi) → điểm trả (khu vực đến)
    monkeypatch.setattr(service.lock_repo, "tim_diem_cua_chuyen", lambda *_: [
        {"diem_id": "office-1", "ten": "VP", "loai": "van_phong", "khu_vuc_id": "area-1", "hl": 1},
        {"diem_id": "drop-1", "ten": "Điểm trả", "loai": "diem_dung", "khu_vuc_id": "area-2", "hl": 2},
    ])


def test_tra_cuu_uu_tien_tai_khoan(monkeypatch):
    account = {"id": "account-1", "ho_ten": "Nguyễn An", "so_dien_thoai": PHONE}
    monkeypatch.setattr(service.repo, "khach_hang_theo_sdt", lambda phone: account)
    monkeypatch.setattr(service.repo, "khach_vang_lai_theo_sdt", lambda phone: pytest.fail("Không tra vé cũ"))

    assert service.tim_khach_hang(PHONE) == {**account, "nguon": "tai_khoan"}


def test_tra_cuu_lay_khach_tu_ve_cu(monkeypatch):
    monkeypatch.setattr(service.repo, "khach_hang_theo_sdt", lambda phone: None)
    monkeypatch.setattr(service.repo, "khach_vang_lai_theo_sdt", lambda phone: {"ho_ten": "Trần Bình"})

    assert service.tim_khach_hang(PHONE) == {"id": None, "ho_ten": "Trần Bình", "nguon": "lich_su"}


@pytest.mark.parametrize(
    ("account", "guest", "entered", "expected_name", "expected_id"),
    [
        ({"id": "account-1", "ho_ten": "Nguyễn An"}, None, "Tên khác", "Nguyễn An", "account-1"),
        (None, {"ho_ten": "Trần Bình"}, "Tên khác", "Trần Bình", None),
        (None, None, "  Lê   Cường  ", "Lê Cường", None),
    ],
)
def test_ban_ve_luon_dung_ten_da_luu(monkeypatch, account, guest, entered, expected_name, expected_id):
    user = SimpleNamespace(id="staff-1", van_phong_id="office-1")
    data = SimpleNamespace(
        diem_di_id="area-1", diem_den_id="area-2", diem_don_id="office-1", diem_tra_id="drop-1", chuyen_id="trip-1",
        danh_sach_ghe=["A1"], sdt_khach=PHONE, ten_khach=entered, khach_hang_id=None,
        kenh_ban="tai_quay", phuong_thuc="tien_mat",
    )
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1", "khu_vuc_id": "area-1"})
    monkeypatch.setattr(service.repo, "diem_tra_thuoc_khu_vuc", lambda *_: True)
    monkeypatch.setattr(service.repo, "diem_hop_le", lambda *_: True)
    monkeypatch.setattr(service.repo, "khach_hang_theo_sdt", lambda _: account)
    monkeypatch.setattr(service.repo, "khach_vang_lai_theo_sdt", lambda _: guest)
    monkeypatch.setattr(service.tim_kiem_chuyen_service, "so_do_ghe_chuyen", lambda *_: {"so_do_ghe": [{"ma_ghe": "A1", "gia": 100000}]})
    calls = []

    def create(*args):
        calls.append(args)
        return [{"gia": 100000, "trang_thai": "da_thanh_toan", "ten_khach_vang_lai": args[8]}]

    monkeypatch.setattr(service.lock_repo, "tao_ve_quay", create)
    result = service.ban_ve(user, data)

    assert calls[0][7:10] == (expected_id, expected_name, PHONE)
    assert result["ten_khach"] == expected_name


def test_khach_moi_phai_nhap_ten(monkeypatch):
    user = SimpleNamespace(id="staff-1", van_phong_id="office-1")
    data = SimpleNamespace(
        diem_di_id="area-1", diem_den_id="area-2", diem_don_id="office-1", diem_tra_id="drop-1", chuyen_id="trip-1",
        danh_sach_ghe=["A1"], sdt_khach=PHONE, ten_khach=None, khach_hang_id=None,
        kenh_ban="tai_quay", phuong_thuc="tien_mat",
    )
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1", "khu_vuc_id": "area-1"})
    monkeypatch.setattr(service.repo, "diem_tra_thuoc_khu_vuc", lambda *_: True)
    monkeypatch.setattr(service.repo, "diem_hop_le", lambda *_: True)
    monkeypatch.setattr(service.repo, "khach_hang_theo_sdt", lambda _: None)
    monkeypatch.setattr(service.repo, "khach_vang_lai_theo_sdt", lambda _: None)

    with pytest.raises(GiaTriLoi, match="Khách mới cần nhập họ tên"):
        service.ban_ve(user, data)


def test_request_cho_phep_bo_ten_khi_da_co_sdt():
    from uuid import uuid4

    payload = {
        "kenh_ban": "tai_quay", "chuyen_id": uuid4(), "diem_di_id": uuid4(),
        "diem_den_id": uuid4(), "diem_don_id": uuid4(), "diem_tra_id": uuid4(),
        "danh_sach_ghe": ["A1"], "sdt_khach": PHONE, "phuong_thuc": "tien_mat",
    }
    assert BanVeRequest(**payload).ten_khach is None


def test_truy_van_lich_su_uu_tien_ve_da_thanh_toan(monkeypatch):
    cur = MagicMock()
    cur.description = [("ho_ten",)]
    cur.fetchall.return_value = [("Trần Bình",)]
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    monkeypatch.setattr(service.repo, "get_connection", lambda: conn)
    monkeypatch.setattr(service.repo, "release_connection", lambda _: None)

    assert service.repo.khach_vang_lai_theo_sdt(PHONE) == {"ho_ten": "Trần Bình"}
    query, params = cur.execute.call_args.args
    assert "v.sdt_khach_vang_lai = %s" in query
    assert "v.gio_thanh_toan IS NOT NULL THEN 0 ELSE 1" in query
    assert params == (PHONE,)


def test_tao_ve_khoa_sdt_va_lay_lai_ten_trong_transaction(monkeypatch):
    lock = service.lock_repo
    cur = MagicMock()
    cur.description = [(key,) for key in (
        "id", "ma_ve", "ma_dat_cho", "so_ghe", "gia", "trang_thai", "ten_khach_vang_lai",
    )]
    cur.fetchone.side_effect = [
        ("trip-1",),
        ("chua_khoi_hanh", datetime(2099, 1, 1, tzinfo=timezone.utc)),
        ("Tên đã lưu",),
        ("ticket-1", "VE000001", "DC000001", "A1", 100000, "da_thanh_toan", "Tên đã lưu"),
    ]
    cur.fetchall.return_value = []
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    monkeypatch.setattr(lock, "get_connection", lambda: conn)
    monkeypatch.setattr(lock, "release_connection", lambda _: None)
    monkeypatch.setattr(lock, "_hl_cua_diem", lambda *_: {"office-1": 1, "drop-1": 2})
    monkeypatch.setattr(lock.ma_repository, "so_tiep_theo", lambda *_: 1)

    result = lock.tao_ve_quay(
        "trip-1", ["A1"], "office-1", "drop-1", {"A1": 100000},
        "DC000001", "staff-1", None, "Tên mới", PHONE, "tai_quay", "tien_mat",
    )

    queries = [call.args[0] for call in cur.execute.call_args_list]
    assert any("pg_advisory_xact_lock" in query for query in queries)
    insert_call = next(call for call in cur.execute.call_args_list if "INSERT INTO ve" in call.args[0])
    params = insert_call.args[1]
    assert params[9:11] == ("Tên đã lưu", PHONE)
    assert params[8] == "da_thanh_toan" and params[-4:-1] == ("tai_quay", "tien_mat", True)
    assert params[-1] == "office-1"  # bán tại quầy: ghi văn phòng thu = văn phòng đón
    assert result[0]["ten_khach_vang_lai"] == "Tên đã lưu"
    conn.commit.assert_called_once()


def _ban_ve(monkeypatch, kenh_ban, phuong_thuc, ghe=("A1", "A2", "A3")):
    user = SimpleNamespace(id="staff-1", van_phong_id="office-1")
    data = SimpleNamespace(
        diem_di_id="area-1", diem_den_id="area-2", diem_don_id="office-1", diem_tra_id="drop-1", chuyen_id="trip-1",
        danh_sach_ghe=list(ghe), sdt_khach=PHONE, ten_khach="Khách Hotline", khach_hang_id=None,
        kenh_ban=kenh_ban, phuong_thuc=phuong_thuc,
    )
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1", "khu_vuc_id": "area-1"})
    monkeypatch.setattr(service.repo, "diem_tra_thuoc_khu_vuc", lambda *_: True)
    monkeypatch.setattr(service.repo, "diem_hop_le", lambda *_: True)
    monkeypatch.setattr(service.repo, "khach_hang_theo_sdt", lambda _: None)
    monkeypatch.setattr(service.repo, "khach_vang_lai_theo_sdt", lambda _: None)
    monkeypatch.setattr(service.tim_kiem_chuyen_service, "so_do_ghe_chuyen",
                        lambda *_: {"so_do_ghe": [{"ma_ghe": g, "gia": 400000} for g in ghe]})
    calls = []
    monkeypatch.setattr(service.lock_repo, "tao_ve_quay",
                        lambda *a: calls.append(a) or [{"gia": 400000, "trang_thai": "giu_cho", "ten_khach_vang_lai": a[8]} for _ in ghe])
    return calls, lambda: service.ban_ve(user, data)


def test_hotline_nhieu_ve_gia_cao_khong_bat_coc(monkeypatch):
    # 3 vé × 400.000đ: hotline chỉ giữ chỗ trả tại quầy, không cọc, không link VNPay (nhận hay không do nhân viên quyết định)
    calls, ban = _ban_ve(monkeypatch, "hotline", "thanh_toan_tai_quay")
    kq = ban()
    assert calls[0][10:] == ("hotline", "thanh_toan_tai_quay")
    assert "can_dat_coc" not in kq and kq["tong_tien"] == 1200000


@pytest.mark.parametrize("phuong_thuc", ["chuyen_khoan", "tien_mat"])
def test_hotline_khong_nhan_thu_tien_hay_link(monkeypatch, phuong_thuc):
    calls, ban = _ban_ve(monkeypatch, "hotline", phuong_thuc)
    with pytest.raises(GiaTriLoi, match="khách thanh toán khi đến quầy"):
        ban()
    assert calls == []


@pytest.mark.parametrize("phuong_thuc", ["tien_mat", "chuyen_khoan"])
def test_ban_tai_quay_thu_tien_mat_hoac_chuyen_khoan(monkeypatch, phuong_thuc):
    calls, ban = _ban_ve(monkeypatch, "tai_quay", phuong_thuc)
    ban()
    assert calls[0][10:] == ("tai_quay", phuong_thuc)


def test_ban_tai_quay_khong_cho_tra_sau(monkeypatch):
    calls, ban = _ban_ve(monkeypatch, "tai_quay", "thanh_toan_tai_quay")
    with pytest.raises(GiaTriLoi, match="tiền mặt hoặc chuyển khoản"):
        ban()
    assert calls == []


@pytest.mark.parametrize("kenh,phuong_thuc", [("tai_quay", "thanh_toan_tai_quay"), ("hotline", "chuyen_khoan")])
def test_repo_tao_ve_chan_to_hop_khong_hop_le(kenh, phuong_thuc):
    with pytest.raises(GiaTriLoi, match="không hợp lệ"):
        service.lock_repo.tao_ve_quay("trip-1", ["A1"], "office-1", "drop-1", {"A1": 1}, "DC1", "staff-1",
                                      None, "Tên", PHONE, kenh, phuong_thuc)


def _thu_tien(monkeypatch, ve):
    user = SimpleNamespace(id="staff-1", van_phong_id="office-1")
    monkeypatch.setattr(service, "lay_van_phong", lambda _: {"id": "office-1"})
    monkeypatch.setattr(service.repo, "tra_cuu", lambda *a, **k: ve)
    monkeypatch.setattr(service.thong_bao, "don_nhac_quay_ve", lambda *_: None)
    goi = []
    monkeypatch.setattr(service.lock_repo, "thanh_toan_ve_quay", lambda *a: goi.append(a) or len(ve))
    return user, goi


def _ve_tra_tai_quay(**them):
    return {"ma_dat_cho": "DC1", "trang_thai": "giu_cho", "loai_hinh_thanh_toan": "thanh_toan_tai_quay",
            "la_ve_dat_coc": False, "han_giu_cho_den": None, "trang_thai_chuyen": "chua_khoi_hanh", **them}


@pytest.mark.parametrize("phuong_thuc", ["tien_mat", "chuyen_khoan"])
def test_quay_thu_ve_online_tra_tai_quay_bang_tien_mat_hoac_chuyen_khoan(monkeypatch, phuong_thuc):
    user, goi = _thu_tien(monkeypatch, [_ve_tra_tai_quay(kenh_ban=None), _ve_tra_tai_quay(kenh_ban=None)])
    assert service.thu_tien(user, "DC1", phuong_thuc)["so_ve_da_thanh_toan"] == 2
    assert goi[0][3] == phuong_thuc


@pytest.mark.parametrize("trang_thai_chuyen", ["dang_chay", "gap_su_co"])
def test_quay_van_thu_duoc_khi_qua_gio_chuyen_chua_ket_thuc(monkeypatch, trang_thai_chuyen):
    # xe trễ / đang chạy tới điểm đón: vé còn giữ chỗ thì vẫn thu được, không chặn theo giờ khởi hành trên lịch
    user, goi = _thu_tien(monkeypatch, [_ve_tra_tai_quay(trang_thai_chuyen=trang_thai_chuyen,
                                                         gio_khoi_hanh=datetime(2000, 1, 1, tzinfo=timezone.utc))])
    assert service.thu_tien(user, "DC1", "chuyen_khoan")["so_ve_da_thanh_toan"] == 1


@pytest.mark.parametrize("trang_thai_chuyen", ["hoan_thanh", "da_huy"])
def test_quay_khong_thu_khi_chuyen_da_ket_thuc(monkeypatch, trang_thai_chuyen):
    user, goi = _thu_tien(monkeypatch, [_ve_tra_tai_quay(trang_thai_chuyen=trang_thai_chuyen)])
    with pytest.raises(GiaTriLoi, match="kết thúc hoặc đã hủy"):
        service.thu_tien(user, "DC1", "tien_mat")
    assert goi == []


def test_quay_khong_thu_ve_khach_dang_tra_vnpay(monkeypatch):
    user, goi = _thu_tien(monkeypatch, [_ve_tra_tai_quay(loai_hinh_thanh_toan="thanh_toan_ngay")])
    with pytest.raises(GiaTriLoi, match="VNPay trực tuyến"):
        service.thu_tien(user, "DC1", "chuyen_khoan")


def test_quay_thu_phuong_thuc_la_bi_chan(monkeypatch):
    user, goi = _thu_tien(monkeypatch, [_ve_tra_tai_quay()])
    with pytest.raises(GiaTriLoi, match="không hợp lệ"):
        service.thu_tien(user, "DC1", "vnpay_qr")
