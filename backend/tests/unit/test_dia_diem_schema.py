"""Hotline văn phòng (09/12/2026): văn phòng bắt buộc có số hotline 8–11 chữ số; điểm dừng không lưu hotline."""
import pytest
from pydantic import ValidationError

from app.schemas.dia_diem_schema import DiemDonTraRequest

KV = "00000000-0000-0000-0000-000000000001"


def _req(**kw):
    du_lieu = {"khu_vuc_id": KV, "ten": "VP Mỹ Đình", "dia_chi": "20 Phạm Hùng", "loai": "van_phong"}
    du_lieu.update(kw)
    return DiemDonTraRequest(**du_lieu)


def test_van_phong_thieu_hotline_bi_tu_choi():
    with pytest.raises(ValidationError, match="hotline"):
        _req()
    with pytest.raises(ValidationError, match="hotline"):
        _req(sdt_lien_he="   ")


@pytest.mark.parametrize("sdt", ["0912345678", "02412345678", "19001234", "0912 345 678", "024.1234.5678", "1900-1234"])
def test_van_phong_hotline_hop_le_duoc_chuan_hoa(sdt):
    r = _req(sdt_lien_he=sdt)
    assert r.sdt_lien_he.isdigit() and 8 <= len(r.sdt_lien_he) <= 11


@pytest.mark.parametrize("sdt", ["1234567", "091234567890", "09a2345678", "+84912345678"])
def test_van_phong_hotline_sai_dinh_dang(sdt):
    with pytest.raises(ValidationError, match="8–11 chữ số"):
        _req(sdt_lien_he=sdt)


def test_diem_dung_bo_qua_hotline():
    assert _req(loai="diem_dung").sdt_lien_he is None
    assert _req(loai="diem_dung", sdt_lien_he="0912345678").sdt_lien_he is None
