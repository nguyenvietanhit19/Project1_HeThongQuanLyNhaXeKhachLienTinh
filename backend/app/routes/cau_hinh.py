"""Cấu hình chung (bảng cau_hinh_he_thong).

- GET /cau-hinh/cong-khai: không cần đăng nhập — trang khách hàng, trang in biên nhận / biên bản đọc hotline chung.
- GET /quan-ly/cau-hinh, PUT /quan-ly/cau-hinh/hotline: chỉ quan_ly (trang Giao diện khách hàng).
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.services import cau_hinh_service as service

router_cong_khai = APIRouter(prefix="/cau-hinh", tags=["cau-hinh"])
router_quan_ly = APIRouter(prefix="/quan-ly/cau-hinh", tags=["cau-hinh"])

QuyenQuanLy = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("quan_ly"))]


class CauHinhCongKhai(BaseModel):
    hotline: str


class MucCauHinh(BaseModel):
    gia_tri: str
    ten_nguoi_sua: str | None
    thoi_gian_sua: datetime | None


class CauHinhQuanLy(BaseModel):
    hotline: MucCauHinh


class SuaHotlineRequest(BaseModel):
    hotline: str = Field(..., max_length=30)


@router_cong_khai.get("/cong-khai", response_model=CauHinhCongKhai)
def doc_cong_khai():
    return service.doc_cong_khai()


@router_quan_ly.get("", response_model=CauHinhQuanLy)
def doc_quan_ly(nguoi_dung: QuyenQuanLy):
    return service.doc_quan_ly()


@router_quan_ly.put("/hotline", response_model=CauHinhQuanLy)
def sua_hotline(du_lieu: SuaHotlineRequest, nguoi_dung: QuyenQuanLy):
    return service.sua_hotline(du_lieu.hotline, nguoi_dung.id)
