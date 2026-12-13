"""Tuyến phổ biến trên trang chủ khách hàng.

- router_quan_ly: /quan-ly/tuyen-pho-bien/... — trang "Giao diện khách hàng" của quản lý (vai_tro = quan_ly).
- router_cong_khai: GET /chuyen/tuyen-pho-bien — trang chủ khách hàng, không cần đăng nhập.
Thêm / sửa nhận form-data (có file ảnh, field "file"); route chỉ đọc tối đa 5MB + 1 byte rồi giao cho service.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.middleware.auth_middleware import yeu_cau_vai_tro
from app.schemas.tuyen_pho_bien_schema import (
    DatHienRequest,
    DoiThuTuRequest,
    GoiYGiaResponse,
    TuyenLuaChon,
    TuyenPhoBienCongKhai,
    TuyenPhoBienResponse,
)
from app.services import tuyen_pho_bien_service as service
from app.utils.kiem_tra_anh import KICH_THUOC_TOI_DA_BYTE

router_quan_ly = APIRouter(prefix="/quan-ly/tuyen-pho-bien", tags=["giao-dien-khach-hang"],
                           dependencies=[Depends(yeu_cau_vai_tro("quan_ly"))])
router_cong_khai = APIRouter(prefix="/chuyen", tags=["chuyen"])


async def _doc_anh(file: UploadFile | None) -> bytes | None:
    if file is None or not file.filename:
        return None
    return await file.read(KICH_THUOC_TOI_DA_BYTE + 1)


@router_quan_ly.get("", response_model=list[TuyenPhoBienResponse])
def danh_sach():
    return service.danh_sach()


@router_quan_ly.get("/lua-chon-tuyen", response_model=list[TuyenLuaChon])
def lua_chon_tuyen():
    """Tuyến có sẵn + khu vực trên từng tuyến (theo thứ tự đi) để chọn chặng."""
    return service.lua_chon_tuyen()


@router_quan_ly.get("/goi-y-gia", response_model=GoiYGiaResponse | None)
def goi_y_gia(tuyen_id: UUID, khu_vuc_di_id: UUID, khu_vuc_den_id: UUID):
    """Giá gốc của chặng trong bộ giá hiện hành (null nếu tuyến chưa có giá cho chặng này)."""
    return service.goi_y_gia(str(tuyen_id), str(khu_vuc_di_id), str(khu_vuc_den_id))


@router_quan_ly.post("", response_model=TuyenPhoBienResponse, status_code=201)
async def tao(
    tuyen_id: UUID = Form(...),
    khu_vuc_di_id: UUID = Form(...),
    khu_vuc_den_id: UUID = Form(...),
    gia_tu: int = Form(...),
    gia_goc_gach: int | None = Form(None),
    file: UploadFile | None = File(None),
):
    du_lieu_anh = await _doc_anh(file)
    return service.tao(str(tuyen_id), str(khu_vuc_di_id), str(khu_vuc_den_id), gia_tu, gia_goc_gach, du_lieu_anh)


@router_quan_ly.put("/{the_id}", response_model=TuyenPhoBienResponse)
async def sua(
    the_id: UUID,
    gia_tu: int = Form(...),
    gia_goc_gach: int | None = Form(None),
    file: UploadFile | None = File(None),
):
    """Sửa giá từ / giá gạch ngang; có file thì thay ảnh (ảnh cũ bị xóa)."""
    du_lieu_anh = await _doc_anh(file)
    return service.sua(str(the_id), gia_tu, gia_goc_gach, du_lieu_anh)


@router_quan_ly.patch("/{the_id}/hien", response_model=TuyenPhoBienResponse)
def dat_hien(the_id: UUID, du_lieu: DatHienRequest):
    return service.dat_hien(str(the_id), du_lieu.dang_hien)


@router_quan_ly.post("/{the_id}/doi-thu-tu", response_model=list[TuyenPhoBienResponse])
def doi_thu_tu(the_id: UUID, du_lieu: DoiThuTuRequest):
    return service.doi_thu_tu(str(the_id), du_lieu.huong)


@router_quan_ly.delete("/{the_id}")
def xoa(the_id: UUID):
    service.xoa(str(the_id))
    return {"thong_bao": "Đã xóa tuyến phổ biến"}


@router_cong_khai.get("/tuyen-pho-bien", response_model=list[TuyenPhoBienCongKhai])
def tuyen_pho_bien_cong_khai():
    """Thẻ tuyến phổ biến đang hiện và còn hợp lệ, theo thứ tự quản lý đã xếp."""
    return service.danh_sach_cong_khai()
