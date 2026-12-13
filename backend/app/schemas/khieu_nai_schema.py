"""Schema Pydantic cho khiếu nại hàng thiếu / hỏng bên trong kiện — KHIEU_NAI_DON_HANG_GUI.md."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.don_hang_schema import CUOC_TOI_DA, HoTen, SoDienThoai

LoaiKhieuNai = Literal["thieu_ben_trong", "hu_hong_ben_trong"]
TrangThaiKhieuNai = Literal["cho_chi", "hoan_tat"]
HanhDongKhieuNai = Literal["khong_du_dieu_kien", "lap", "da_chi"]

_CHUOI = lambda toi_thieu, toi_da: Annotated[  # noqa: E731
    str, StringConstraints(strip_whitespace=True, min_length=toi_thieu, max_length=toi_da)
]
MoTaKhieuNai = _CHUOI(5, 1000)
TenNganHang = _CHUOI(2, 100)
SoTaiKhoan = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{6,20}$")]
SoGiayTo = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^([0-9]{9}|[0-9]{12})$")]  # CMND 9 số / CCCD 12 số


class LapKhieuNaiRequest(BaseModel):
    """Nhân viên gửi hàng (văn phòng nhận) lập biên bản — chỉ khi đã xem ĐỦ cả 2 video VÀ vụ việc đã giải quyết bên ngoài:
    quản lý đã đồng ý, nhà xe nhận lỗi. Lập xong là chốt: hoàn 100% cước (hệ thống tự lấy từ đơn) + đền bù thêm nhập ở đây."""

    loai: LoaiKhieuNai
    mo_ta: MoTaKhieuNai = Field(..., description="Món nào thiếu / hỏng, thiếu bao nhiêu")
    da_xem_video_dong_hang: bool
    da_xem_video_mo_hang: bool
    ghi_chu_bang_chung: _CHUOI(0, 500) | None = Field(None, description="Kênh nhận video (Zalo, email...)")
    ten_nguoi_khieu_nai: HoTen
    sdt_nguoi_khieu_nai: SoDienThoai
    so_giay_to_nguoi_khieu_nai: SoGiayTo = Field(..., description="Số CCCD (12 số) hoặc CMND (9 số) của người đến khiếu nại, ghi vào biên bản")
    ngan_hang: TenNganHang
    so_tai_khoan: SoTaiKhoan
    ten_chu_tai_khoan: TenNganHang
    tien_den_bu: int = Field(..., ge=0, le=CUOC_TOI_DA, description="Đền bù thêm (VNĐ) đã thống nhất bên ngoài, có thể bằng 0")

    @model_validator(mode="after")
    def _phai_xem_du_hai_video(self):
        if not (self.da_xem_video_dong_hang and self.da_xem_video_mo_hang):
            raise ValueError("Phải xem đủ cả video đóng hàng và video mở hàng mới lập được biên bản khiếu nại")
        return self


class KhongDuDieuKienRequest(BaseModel):
    ghi_chu: _CHUOI(0, 500) | None = None


class DaChiKhieuNaiRequest(BaseModel):
    ma_giao_dich: _CHUOI(3, 100)


class KhieuNaiResponse(BaseModel):
    id: str
    so_bien_ban: str
    don_hang_id: str
    ma_van_don: str
    ten_diem_nhan: str | None = None
    cuoc_don: int
    loai: LoaiKhieuNai
    mo_ta: str
    da_xem_video_dong_hang: bool
    da_xem_video_mo_hang: bool
    ghi_chu_bang_chung: str | None = None
    ten_nguoi_khieu_nai: str
    sdt_nguoi_khieu_nai: str
    so_giay_to_nguoi_khieu_nai: str | None = None  # biên bản lập trước khi có trường này thì để trống
    ngan_hang: str
    so_tai_khoan: str
    ten_chu_tai_khoan: str
    nhan_vien_lap_id: str
    ten_nhan_vien_lap: str | None = None
    thoi_gian_lap: datetime
    trang_thai: TrangThaiKhieuNai
    tien_hoan_cuoc: int = Field(..., description="Hoàn 100% cước — chụp lại don_hang.gia_cuoc lúc lập")
    tien_den_bu: int = 0
    tong_tien_chi: int = Field(..., description="Hoàn cước + đền bù thêm = số tiền kế toán chuyển khoản")
    ke_toan_chi_id: str | None = None
    ten_ke_toan_chi: str | None = None
    thoi_gian_chi: datetime | None = None
    ma_giao_dich_chi: str | None = None
    dang_chuyen_khoan_boi: str | None = None  # kế toán đã bấm "Bắt đầu chuyển khoản" (chưa xác nhận đã chi)
    dang_chuyen_khoan_luc: datetime | None = None
    ten_nguoi_dang_chuyen: str | None = None


class BatDauChuyenKhoanRequest(BaseModel):
    nhan_thay: bool = False  # người khác đang chuyển mà mình nhận làm thay (đã hỏi lại người đó)


class LichSuKhieuNaiResponse(BaseModel):
    id: str
    hanh_dong: HanhDongKhieuNai
    ghi_chu: str | None = None
    ten_nguoi_thuc_hien: str | None = None
    thoi_gian: datetime


class KhieuNaiDonResponse(BaseModel):
    """Mọi thứ hộp Chi tiết đơn cần để vẽ khối "Khiếu nại" của 1 đơn."""

    bien_ban: KhieuNaiResponse | None = Field(None, description="Biên bản của đơn (mỗi đơn tối đa 1); chưa lập thì None")
    lich_su: list[LichSuKhieuNaiResponse]
    co_the_lap: bool = Field(..., description="Người đang xem có lập được biên bản mới cho đơn này không")
    ly_do_khong_the_lap: str | None = None
    han_khieu_nai_den: datetime | None = Field(None, description="Giờ giao + 72 giờ")
