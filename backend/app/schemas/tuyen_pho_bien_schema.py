"""Schema thẻ "Tuyến phổ biến" (trang Giao diện khách hàng của quản lý + trang chủ khách hàng)."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class KhuVucTrenTuyen(BaseModel):
    id: UUID
    ma: str
    ten: str
    tinh_thanh: str | None
    co_van_phong: bool


class TuyenLuaChon(BaseModel):
    id: UUID
    ma: str
    ten: str
    khu_vuc: list[KhuVucTrenTuyen]


class GoiYGiaResponse(BaseModel):
    gia_goc: int
    ap_dung_tu: date
    ap_dung_den: date


class TuyenPhoBienResponse(BaseModel):
    id: UUID
    tuyen_id: UUID
    ma_tuyen: str
    ten_tuyen: str
    khu_vuc_di_id: UUID
    ma_di: str
    ten_di: str
    khu_vuc_den_id: UUID
    ma_den: str
    ten_den: str
    gia_tu: int
    gia_goc_gach: int | None
    anh_url: str
    thu_tu: int
    dang_hien: bool
    con_hop_le: bool


class TuyenPhoBienCongKhai(BaseModel):
    id: UUID
    ma_di: str
    ten_di: str
    ma_den: str
    ten_den: str
    gia_tu: int
    gia_goc_gach: int | None
    anh_url: str


class DatHienRequest(BaseModel):
    dang_hien: bool


class DoiThuTuRequest(BaseModel):
    huong: Literal["len", "xuong"]
