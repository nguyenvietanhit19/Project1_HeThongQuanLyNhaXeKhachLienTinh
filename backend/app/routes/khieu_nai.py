"""API Router khiếu nại hàng thiếu / hỏng bên trong kiện — KHIEU_NAI_DON_HANG_GUI.md.

Route mỏng: kiểm tra quyền qua yeu_cau_vai_tro rồi gọi khieu_nai_service.
- nhan_vien_gui_hang (văn phòng nhận của đơn): xem, lập biên bản, ghi "chưa đủ điều kiện".
- quan_ly: chỉ xem (đã đồng ý BÊN NGOÀI trước khi nhân viên lập — không có bước xác nhận trong hệ thống).
- ke_toan: xem khoản chờ chi, bấm "đã chi" (trang riêng của kế toán làm ở đợt 3; đợt 1 chỉ có API).
"""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.schemas.don_hang_schema import DonHangResponse
from app.schemas.khieu_nai_schema import (
    BatDauChuyenKhoanRequest,
    DaChiKhieuNaiRequest,
    KhieuNaiDonResponse,
    KhieuNaiResponse,
    KhongDuDieuKienRequest,
    LapKhieuNaiRequest,
    TrangThaiKhieuNai,
)
from app.services import khieu_nai_service

router = APIRouter(prefix="/gui-hang", tags=["khieu-nai"])

QuyenLapKhieuNai = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("nhan_vien_gui_hang"))]
QuyenXemKhieuNai = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("nhan_vien_gui_hang", "quan_ly"))]
QuyenKeToan = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("ke_toan"))]
QuyenXemDanhSach = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("quan_ly", "ke_toan"))]


@router.get("/hang-da-giao", response_model=list[DonHangResponse])
def hang_da_giao(
    nguoi_dung: QuyenXemKhieuNai,
    diem_id: Annotated[UUID | None, Query(description="Chỉ quản lý: văn phòng cần xem")] = None,
    tu_ngay: Annotated[date | None, Query(description="Ngày giao từ (giờ VN)")] = None,
    den_ngay: Annotated[date | None, Query(description="Ngày giao đến (giờ VN)")] = None,
):
    """Chip "Đã giao" ở tab Hàng đến: đơn đã giao tại văn phòng nhận, lưu toàn bộ để xem lại (tối đa 500 đơn mới nhất)."""
    return khieu_nai_service.danh_sach_da_giao(nguoi_dung.vai_tro, nguoi_dung.van_phong_id, diem_id, tu_ngay, den_ngay)


@router.get("/don-hang/{don_hang_id}/khieu-nai", response_model=KhieuNaiDonResponse)
def xem_khieu_nai_cua_don(don_hang_id: UUID, nguoi_dung: QuyenXemKhieuNai):
    """Biên bản đang hiệu lực + nhật ký + việc người đang xem có lập được biên bản mới không (kèm lý do nếu không)."""
    return khieu_nai_service.lay_thong_tin_don(str(don_hang_id), nguoi_dung.vai_tro, nguoi_dung.van_phong_id)


@router.post("/don-hang/{don_hang_id}/khieu-nai", response_model=KhieuNaiResponse, status_code=status.HTTP_201_CREATED)
def lap_bien_ban(don_hang_id: UUID, du_lieu: LapKhieuNaiRequest, nguoi_dung: QuyenLapKhieuNai):
    return khieu_nai_service.lap_bien_ban(str(don_hang_id), nguoi_dung.id, nguoi_dung.van_phong_id, du_lieu)


@router.post("/don-hang/{don_hang_id}/khieu-nai/khong-du-dieu-kien")
def ghi_khong_du_dieu_kien(don_hang_id: UUID, du_lieu: KhongDuDieuKienRequest, nguoi_dung: QuyenLapKhieuNai):
    return khieu_nai_service.ghi_khong_du_dieu_kien(str(don_hang_id), nguoi_dung.id, nguoi_dung.van_phong_id, du_lieu.ghi_chu)


@router.get("/khieu-nai", response_model=list[KhieuNaiResponse])
def danh_sach_khieu_nai(nguoi_dung: QuyenXemDanhSach, trang_thai: Annotated[TrangThaiKhieuNai | None, Query()] = None):
    return khieu_nai_service.danh_sach(trang_thai)


@router.get("/khieu-nai/{khieu_nai_id}/chi-tiet")
def chi_tiet_bien_ban(khieu_nai_id: UUID, nguoi_dung: QuyenXemDanhSach):
    """Biên bản + thông tin đơn (xem / in biên bản) + nhật ký khiếu nại của đơn — trang Chi bồi thường của kế toán."""
    return khieu_nai_service.chi_tiet_bien_ban(str(khieu_nai_id), nguoi_dung.id)


@router.post("/khieu-nai/{khieu_nai_id}/bat-dau-chuyen-khoan", response_model=KhieuNaiResponse)
def bat_dau_chuyen_khoan(khieu_nai_id: UUID, du_lieu: BatDauChuyenKhoanRequest, nguoi_dung: QuyenKeToan):
    """Kế toán đánh dấu mình đang chuyển khoản biên bản này (trước khi tự chuyển tiền ngoài hệ thống)."""
    return khieu_nai_service.bat_dau_chuyen_khoan(str(khieu_nai_id), nguoi_dung.id, du_lieu.nhan_thay)


@router.post("/khieu-nai/{khieu_nai_id}/thoi-chuyen-khoan", response_model=KhieuNaiResponse)
def thoi_chuyen_khoan(khieu_nai_id: UUID, nguoi_dung: QuyenKeToan):
    return khieu_nai_service.thoi_chuyen_khoan(str(khieu_nai_id), nguoi_dung.id)


@router.post("/khieu-nai/{khieu_nai_id}/da-chi", response_model=KhieuNaiResponse)
def da_chi(khieu_nai_id: UUID, du_lieu: DaChiKhieuNaiRequest, nguoi_dung: QuyenKeToan):
    return khieu_nai_service.da_chi(str(khieu_nai_id), nguoi_dung.id, du_lieu.ma_giao_dich)
