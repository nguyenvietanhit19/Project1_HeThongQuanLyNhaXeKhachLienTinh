"""Cấu hình chung do quản lý sửa (bảng cau_hinh_he_thong, chốt 15/12/2026).

Hiện có 1 khóa:
- `hotline`: hotline CHUNG của nhà xe — trang khách hàng (thanh trên, tra cứu đơn), biên nhận gửi hàng, biên bản khiếu nại.
  Hotline riêng từng văn phòng vẫn là diem_don_tra.sdt_lien_he. Cùng quy tắc với hotline văn phòng: 8–11 chữ số
  (di động, số bàn có mã vùng, 1900xxxx); khoảng trắng / dấu chấm / gạch được bỏ.
Thiếu dòng trong DB thì dùng giá trị mặc định (trang khách không bao giờ trống hotline).
"""

import re

from app.repositories import cau_hinh_repository as repo
from app.utils.loi import GiaTriLoi

MAC_DINH = {"hotline": "0123459999"}


def _chuan_hoa_hotline(so: str) -> str:
    gon = re.sub(r"[\s.\-]", "", so or "")
    if not gon:
        raise GiaTriLoi("Vui lòng nhập số hotline")
    if not re.fullmatch(r"[0-9]{8,11}", gon):
        raise GiaTriLoi("Số hotline gồm 8–11 chữ số, VD 0912345678 hoặc 19001234")
    return gon


def doc_cong_khai() -> dict:
    """Giá trị công khai (không lộ ai sửa)."""
    gia_tri = {r["khoa"]: r["gia_tri"] for r in repo.doc_tat_ca()}
    return {k: gia_tri.get(k, v) for k, v in MAC_DINH.items()}


def doc_quan_ly() -> dict:
    """Từng khóa kèm người sửa / lúc sửa lần cuối (None nếu đang dùng mặc định)."""
    dong = {r["khoa"]: r for r in repo.doc_tat_ca()}
    return {
        k: {
            "gia_tri": dong[k]["gia_tri"] if k in dong else v,
            "ten_nguoi_sua": dong[k]["ten_nguoi_sua"] if k in dong else None,
            "thoi_gian_sua": dong[k]["thoi_gian_sua"] if k in dong else None,
        }
        for k, v in MAC_DINH.items()
    }


def sua_hotline(so: str, nguoi_id: str) -> dict:
    repo.ghi("hotline", _chuan_hoa_hotline(so), nguoi_id)
    return doc_quan_ly()
