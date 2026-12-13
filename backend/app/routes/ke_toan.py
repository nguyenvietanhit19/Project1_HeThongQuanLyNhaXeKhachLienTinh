"""API trang Hoàn tiền vé của kế toán (UC-22) — chốt 14/12/2026. Route mỏng, nghiệp vụ ở ke_toan_hoan_tien_service."""

from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.services import ke_toan_hoan_tien_service as service

router = APIRouter(prefix="/ke-toan", tags=["ke-toan"])

KeToan = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("ke_toan"))]


class CuocGoiRequest(BaseModel):
    ket_qua: Literal["khong_nghe_may", "hen_goi_lai", "da_lay_tai_khoan"]
    hen_goi_lai_luc: datetime | None = None
    noi_dung: str | None = Field(default=None, max_length=1000)


class TaiKhoanNhanRequest(BaseModel):
    so_tai_khoan: str = Field(min_length=4, max_length=40)
    ten_ngan_hang: str = Field(min_length=2, max_length=100)
    ten_chu_tai_khoan: str = Field(min_length=2, max_length=100)


class BatDauChuyenKhoanRequest(BaseModel):
    nhan_thay: bool = False  # người khác đang chuyển mà mình nhận làm thay (đã hỏi lại người đó)


class DaChuyenKhoanRequest(BaseModel):
    ma_giao_dich: str = Field(min_length=3, max_length=100)


@router.get("/hoan-tien")
def danh_sach_hoan_tien(
    nguoi_dung: KeToan,
    trang_thai: Annotated[Literal["cho_xu_ly", "da_hoan_tu_dong", "da_hoan_chuyen_khoan_thu_cong"], Query()] = "cho_xu_ly",
):
    return service.danh_sach(trang_thai, nguoi_dung.id)


@router.get("/hoan-tien/{hoan_tien_id}")
def chi_tiet_hoan_tien(hoan_tien_id: UUID, nguoi_dung: KeToan):
    return service.chi_tiet(str(hoan_tien_id), nguoi_dung.id)


@router.post("/hoan-tien/{hoan_tien_id}/cuoc-goi")
def ghi_cuoc_goi(hoan_tien_id: UUID, du_lieu: CuocGoiRequest, nguoi_dung: KeToan):
    return service.ghi_cuoc_goi(str(hoan_tien_id), nguoi_dung.id, du_lieu.ket_qua, du_lieu.hen_goi_lai_luc, du_lieu.noi_dung)


@router.put("/hoan-tien/{hoan_tien_id}/tai-khoan")
def luu_tai_khoan(hoan_tien_id: UUID, du_lieu: TaiKhoanNhanRequest, nguoi_dung: KeToan):
    """Lưu trước tài khoản nhận khách đọc qua điện thoại (sửa được tới khi có người bắt đầu chuyển khoản)."""
    return service.luu_tai_khoan(str(hoan_tien_id), nguoi_dung.id, du_lieu.so_tai_khoan, du_lieu.ten_ngan_hang,
                                 du_lieu.ten_chu_tai_khoan)


@router.post("/hoan-tien/{hoan_tien_id}/bat-dau-chuyen-khoan")
def bat_dau_chuyen_khoan(hoan_tien_id: UUID, du_lieu: BatDauChuyenKhoanRequest, nguoi_dung: KeToan):
    return service.bat_dau_chuyen_khoan(str(hoan_tien_id), nguoi_dung.id, du_lieu.nhan_thay)


@router.post("/hoan-tien/{hoan_tien_id}/thoi-chuyen-khoan")
def thoi_chuyen_khoan(hoan_tien_id: UUID, nguoi_dung: KeToan):
    return service.thoi_chuyen_khoan(str(hoan_tien_id), nguoi_dung.id)


@router.post("/hoan-tien/{hoan_tien_id}/da-chuyen-khoan")
def da_chuyen_khoan(hoan_tien_id: UUID, du_lieu: DaChuyenKhoanRequest, nguoi_dung: KeToan):
    """Người đang chuyển khoản xác nhận đã chuyển vào tài khoản đã lưu, kèm mã giao dịch ngân hàng."""
    return service.da_chuyen_khoan(str(hoan_tien_id), nguoi_dung.id, du_lieu.ma_giao_dich)


@router.post("/hoan-tien/{hoan_tien_id}/thu-hoan-vnpay")
def thu_hoan_vnpay(hoan_tien_id: UUID, nguoi_dung: KeToan):
    return service.thu_hoan_vnpay(str(hoan_tien_id), nguoi_dung.id)


_Loai = Annotated[Literal["hoan_ve", "khieu_nai"] | None, Query()]
_Cach = Annotated[Literal["vnpay", "chuyen_khoan"] | None, Query()]
_Chuoi = Annotated[str | None, Query(max_length=100)]


@router.get("/lich-su")
def lich_su(nguoi_dung: KeToan, tu_ngay: date | None = None, den_ngay: date | None = None, loai: _Loai = None, cach: _Cach = None,
            nguoi_id: _Chuoi = None, tim: _Chuoi = None, trang: Annotated[int, Query(ge=1)] = 1,
            so_dong: Annotated[int, Query(ge=1, le=service.SO_DONG_TOI_DA)] = service.SO_DONG_MAC_DINH):
    """Sổ chi tiền: hoàn vé đã xong (VNPay / chuyển khoản) + bồi thường khiếu nại đã chi, mới nhất trước."""
    return service.lich_su(tu_ngay, den_ngay, loai, cach, nguoi_id, tim, trang, so_dong)


@router.get("/lich-su/tuy-chon-loc")
def tuy_chon_loc_lich_su(nguoi_dung: KeToan):
    return service.tuy_chon_loc_lich_su()


@router.get("/lich-su/xuat-csv")
def xuat_csv_lich_su(nguoi_dung: KeToan, tu_ngay: date | None = None, den_ngay: date | None = None, loai: _Loai = None,
                     cach: _Cach = None, nguoi_id: _Chuoi = None, tim: _Chuoi = None):
    noi_dung = service.xuat_csv(tu_ngay, den_ngay, loai, cach, nguoi_id, tim)
    return Response(noi_dung.encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="so-chi-tien.csv"'})


@router.get("/tong-quan")
def tong_quan(nguoi_dung: KeToan):
    """Trang chủ kế toán: việc đang chờ, số đã chi trong tháng theo ngày, các khoản chi gần nhất."""
    return service.tong_quan()
