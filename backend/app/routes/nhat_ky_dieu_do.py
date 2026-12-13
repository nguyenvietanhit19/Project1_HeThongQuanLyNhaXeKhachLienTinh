"""Xem nhật ký thao tác của điều độ viên (chốt 13/12/2026). Hai đường dẫn dùng chung service:
- GET /dieu-do/nhat-ky — điều độ viên xem thao tác của chính mình;
- GET /quan-ly/nhat-ky-dieu-do — quản lý xem toàn bộ, lọc thêm theo điều độ viên.
Route chỉ mỏng (ARCHITECTURE.md mục 2); phạm vi xem do service quyết định."""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.services import nhat_ky_dieu_do_service as service

router = APIRouter(tags=["nhat-ky-dieu-do"])

DieuDoVien = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("dieu_do_vien"))]
QuanLy = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("quan_ly"))]


class NhatKyDieuDoItem(BaseModel):
    id: UUID
    nguoi_id: UUID
    ten_nguoi: str
    ma_nguoi: str | None = None
    hanh_dong: str
    nhan_hanh_dong: str
    chuyen_id: UUID | None = None
    ma_chuyen: str | None = None
    ma_tuyen: str | None = None
    ten_tuyen: str | None = None
    gio_khoi_hanh: datetime | None = None
    bien_so_xe: str | None = None
    noi_dung: str
    chi_tiet: dict | None = None  # ảnh chụp chi tiết khi hủy chuyến
    thoi_gian: datetime


class NhatKyDieuDoTrang(BaseModel):
    items: list[NhatKyDieuDoItem]
    tong: int
    trang: int
    so_dong: int
    so_trang: int


class TuyChonLocNhatKyDieuDo(BaseModel):
    hanh_dong: list[dict]
    nguoi_thuc_hien: list[dict]


def _xem(nd: NguoiDungHienTai, tu_ngay, den_ngay, hanh_dong, tim, nguoi_id, trang, so_dong):
    return service.xem(nd.id, nd.vai_tro, tu_ngay, den_ngay, hanh_dong, tim, str(nguoi_id) if nguoi_id else None, trang, so_dong)


_Trang = Annotated[int, Query(ge=1)]
_SoDong = Annotated[int, Query(ge=1, le=service.SO_DONG_TOI_DA)]
_Chuoi = Annotated[str | None, Query(max_length=100)]


@router.get("/dieu-do/nhat-ky", response_model=NhatKyDieuDoTrang)
def nhat_ky_cua_toi(nguoi_dung: DieuDoVien, tu_ngay: date | None = None, den_ngay: date | None = None, hanh_dong: _Chuoi = None,
                    tim: _Chuoi = None, trang: _Trang = 1, so_dong: _SoDong = service.SO_DONG_MAC_DINH):
    return _xem(nguoi_dung, tu_ngay, den_ngay, hanh_dong, tim, None, trang, so_dong)


@router.get("/dieu-do/nhat-ky/tuy-chon-loc", response_model=TuyChonLocNhatKyDieuDo)
def tuy_chon_loc_cua_toi(nguoi_dung: DieuDoVien):
    return service.tuy_chon_loc(nguoi_dung.vai_tro)


@router.get("/quan-ly/nhat-ky-dieu-do", response_model=NhatKyDieuDoTrang)
def nhat_ky_toan_bo(nguoi_dung: QuanLy, tu_ngay: date | None = None, den_ngay: date | None = None, hanh_dong: _Chuoi = None,
                    tim: _Chuoi = None, nguoi_id: UUID | None = None, trang: _Trang = 1, so_dong: _SoDong = service.SO_DONG_MAC_DINH):
    return _xem(nguoi_dung, tu_ngay, den_ngay, hanh_dong, tim, nguoi_id, trang, so_dong)


@router.get("/quan-ly/nhat-ky-dieu-do/tuy-chon-loc", response_model=TuyChonLocNhatKyDieuDo)
def tuy_chon_loc_toan_bo(nguoi_dung: QuanLy):
    return service.tuy_chon_loc(nguoi_dung.vai_tro)
