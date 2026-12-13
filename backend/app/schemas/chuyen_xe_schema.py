from datetime import datetime

from pydantic import BaseModel, Field, computed_field

from app.utils.trang_thai_don import mo_ta_trang_thai as _mo_ta_trang_thai

from app.schemas.xe_schema import BienCheHienTai


class HanhTrinhDiemResponse(BaseModel):
    """1 điểm trong toàn bộ lộ trình của chuyến — mục 8.2 điểm 5."""

    diem_don_tra_id: str
    ten_diem: str
    thu_tu: int
    da_toi: bool
    gio_thuc_te: datetime | None = None
    gio_du_kien: datetime | None = None
    loai: str | None = None  # van_phong | diem_dung
    ten_khu_vuc: str | None = None


class XeDangBan(BaseModel):
    """Chuyến khác đang giữ xe (đang chạy / gặp sự cố) — chuyến này chưa xuất phát được."""

    ma: str
    trang_thai: str
    gio_khoi_hanh: datetime


class ChuyenPhuXeResponse(BaseModel):
    """1 dòng trong danh sách 'chuyến của tôi' — NGHIEP_VU.md mục 8.2 điểm 1."""

    id: str
    ma: str | None = None
    chu_trinh_id: str | None = None
    chieu: str | None = None  # xuoi | nguoc
    ma_tuyen: str | None = None
    ten_diem_di: str | None = None
    ten_diem_den: str | None = None
    xe_chay_thay: bool = False
    bao_xe_hong_luc: datetime | None = None
    xe_dang_ban: XeDangBan | None = None
    quay_ve_tu_luc: datetime | None = None  # chuyến đã hủy, xe đang quay về trả khách / hàng (chốt 07/12/2026)
    tuyen_ten: str
    bien_so: str
    gio_khoi_hanh: datetime
    trang_thai: str
    dang_hoan: bool
    dang_di_chuyen: bool = False  # xe đã rời điểm dừng, chưa tới điểm kế tiếp
    gio_roi_diem: datetime | None = None
    gio_mo_ben: datetime | None = None  # chuyến chưa khởi hành: từ giờ này mới cho khách lên xe / chất hàng


class DieuDoVienLienHe(BaseModel):
    ho_ten: str
    so_dien_thoai: str


class DienBienChuyen(BaseModel):
    """1 dòng diễn biến của chuyến (bảng su_kien_chuyen): ai làm gì, lúc nào."""

    loai: str
    noi_dung: str
    thoi_gian: datetime
    nguoi: str | None = None  # None = hệ thống
    vai_tro: str | None = None


class ChiTietChuyenPhuXeResponse(ChuyenPhuXeResponse):
    """GET /phu-xe/chuyen/{id}: thêm lý do hoãn, báo xe hỏng đang mở, sự cố, điều độ viên để gọi, diễn biến xử lý."""

    ly_do_hoan: str | None = None
    bao_xe_hong_luc: datetime | None = None
    bao_xe_hong_mo_ta: str | None = None
    loai_su_co: str | None = None
    ly_do_su_co: str | None = None
    gio_bat_dau_su_co: datetime | None = None
    gio_dieu_xe_thay: datetime | None = None  # đã điều xe thay lúc (xe thay đang tới)
    xe_chay_thay: bool = False  # biển số đầu trang là xe thay thế, không phải xe gốc
    bien_so_xe_goc: str | None = None
    quay_ve_xong_luc: datetime | None = None  # phụ xe đã xác nhận trả hết khách / hàng khi quay về
    du_gio_huy_hoan: bool = False  # lỗi nhà xe, xe dừng đủ 2 tiếng → khách được hủy vé nhận hoàn 100%
    dieu_do_vien: list[DieuDoVienLienHe] = []
    dien_bien: list[DienBienChuyen] = []


class BaoXeHongRequest(BaseModel):
    mo_ta: str = Field(min_length=1, max_length=300)


class KhachTaiDiemResponse(BaseModel):
    ve_id: str
    so_ghe: str
    ho_ten: str
    so_dien_thoai: str
    ma_dat_cho: str


class DiemHienTaiResponse(BaseModel):
    """Danh sách khách cần lên/xuống tại điểm phụ xe đang đứng — mục 8.2 điểm 1."""

    diem_don_tra_id: str
    ten_diem: str
    dang_di_chuyen: bool = False
    khach_can_len: list[KhachTaiDiemResponse]
    khach_can_xuong: list[KhachTaiDiemResponse]


class BatDauDiChuyenRequest(BaseModel):
    """`bo_qua_canh_bao` = phụ xe đã xem cảnh báo (còn khách chưa lên / hàng chưa chất) và vẫn muốn rời điểm."""

    bo_qua_canh_bao: bool = False


class XacNhanToiDiemRequest(BaseModel):
    diem_don_tra_id: str


class XacNhanToiDiemResponse(BaseModel):
    da_hoan_thanh: bool


class BaoSuCoRequest(BaseModel):
    loai_su_co: str
    ly_do: str
    gio_bat_dau: datetime | None = None  # xe dừng từ lúc (mặc định lúc báo)


class TinhHinhPhuXeRequest(BaseModel):
    noi_dung: str = Field(min_length=1, max_length=300)


class BaoTreRequest(BaseModel):
    so_phut: int = Field(ge=5, le=720)
    ghi_chu: str | None = Field(default=None, max_length=200)


class ThongKePhuXeResponse(BaseModel):
    """UC-39 — chỉ tính các chuyến thuộc xe của phụ xe đang xem."""

    so_chuyen: int
    doanh_thu: float
    ty_le_lap_day_trung_binh: float
    so_chuyen_su_co: int
    so_chuyen_huy: int


# ---------------------------------------------------------------- Tổng quan chuyến (phụ xe xem lại)
class HanhKhachResponse(BaseModel):
    """1 hành khách (1 vé) trên chuyến — kèm trạng thái lên/xuống xe."""

    ve_id: str
    so_ghe: str
    ho_ten: str
    so_dien_thoai: str
    ma_dat_cho: str
    trang_thai: str
    diem_don_id: str
    diem_tra_id: str
    ten_diem_don: str
    ten_diem_tra: str
    gia: float
    loai_hinh_thanh_toan: str
    gio_len_xe: datetime | None = None
    gio_xuong_xe: datetime | None = None
    da_hoan_tac: bool = False  # phụ xe đã tự tay hoàn tác trên vé này
    da_tra_tien: bool = False  # đã thu tiền — chỉ vé này mới hoàn tác được "Không đến"


class HangHoaResponse(BaseModel):
    """1 đơn hàng đã xếp lên chuyến."""

    id: str
    ma_van_don: str
    trang_thai: str
    can_nang_kg: float
    ten_nguoi_gui: str
    sdt_nguoi_gui: str
    ten_nguoi_nhan: str
    sdt_nguoi_nhan: str
    ten_diem_gui: str
    ten_diem_nhan: str
    ten_loai_hang: str | None = None
    mo_ta_hang: str | None = None
    so_kien: int = 1
    ngay_tao: datetime | None = None
    diem_gui_id: str | None = None
    diem_nhan_id: str | None = None
    thoi_gian_den_diem_nhan: datetime | None = None
    ngay_giao: datetime | None = None
    bien_so_xe: str | None = None
    gio_khoi_hanh: datetime | None = None
    trang_thai_chuyen: str | None = None
    chuyen_dang_hoan: bool | None = None

    @computed_field
    @property
    def mo_ta_trang_thai(self) -> str:
        return _mo_ta_trang_thai(self.__dict__)


class ThongTinChuyenResponse(BaseModel):
    id: str
    ma: str | None = None
    tuyen_ten: str
    chieu: str
    bien_so: str | None = None
    gio_khoi_hanh: datetime
    gio_xac_nhan_xuat_phat: datetime | None = None
    gio_hoan_thanh: datetime | None = None
    trang_thai: str
    dang_hoan: bool
    dang_di_chuyen: bool = False
    gio_roi_diem: datetime | None = None
    loai_su_co: str | None = None
    ly_do_su_co: str | None = None
    xe_chay_thay: bool = False
    bien_so_xe_goc: str | None = None  # có khi xe khác đang chạy thay xe gốc


class GheSoDoResponse(BaseModel):
    """1 ghế trên sơ đồ xe: vị trí tự do (px) trên tầng 1/2 — dùng vẽ sơ đồ cho phụ xe."""

    ma_ghe: str
    tang: int
    x: float
    y: float


class TongQuanChuyenResponse(BaseModel):
    chuyen: ThongTinChuyenResponse
    hanh_trinh: list[HanhTrinhDiemResponse]
    hanh_khach: list[HanhKhachResponse]
    hang_hoa: list[HangHoaResponse]
    so_do_ghe: list[GheSoDoResponse] = []
    dien_bien: list[DienBienChuyen] = []


class ChuyenDaChayResponse(BaseModel):
    """1 dòng trong danh sách chuyến đã chạy (trang thống kê)."""

    id: str
    ma: str | None = None
    tuyen_ten: str
    ma_tuyen: str | None = None
    chieu: str
    chu_trinh_id: str | None = None
    ten_diem_di: str | None = None
    ten_diem_den: str | None = None
    bien_so: str | None = None  # xe thực tế chạy chuyến
    xe_chay_thay: bool = False
    bien_so_xe_goc: str | None = None
    gio_khoi_hanh: datetime
    trang_thai: str
    tong_ghe: int | None = None
    so_ve_ban: int
    doanh_thu: float
    so_don_hang: int


class LichSuTrangThaiDonResponse(BaseModel):
    tu_trang_thai: str | None = None
    den_trang_thai: str
    thoi_gian: datetime
    ten_nguoi_thuc_hien: str | None = None  # None = hệ thống tự chuyển
    mo_ta: str | None = None  # câu rõ nghĩa cho mốc (app/utils/trang_thai_don.cau_moc_don)
    muc: str | None = None  # thuong | canh_bao | loi


class ChiTietDonHangResponse(BaseModel):
    """Thông tin đầy đủ 1 đơn hàng + các mốc đổi trạng thái."""

    id: str
    ma_van_don: str
    trang_thai: str
    mo_ta_trang_thai: str | None = None
    can_nang_kg: float
    ten_loai_hang: str | None = None
    mo_ta_hang: str | None = None
    so_kien: int = 1
    ten_tuyen: str | None = None
    ten_nguoi_gui: str
    sdt_nguoi_gui: str
    ten_nguoi_nhan: str
    sdt_nguoi_nhan: str
    ten_diem_gui: str | None = None
    ten_diem_nhan: str | None = None
    gia_cuoc: float
    phuong_thuc_thanh_toan: str
    ma_chuyen: str | None = None
    bien_so_xe: str | None = None
    thoi_gian_den_diem_nhan: datetime | None = None
    lich_su_trang_thai: list[LichSuTrangThaiDonResponse]
    hanh_trinh: dict | None = None  # hành trình chi tiết như nhân viên gửi hàng (theo_doi_don_service.hanh_trinh_noi_bo)


class DongNghiepResponse(BaseModel):
    """Người khác đang hoạt động trong biên chế cùng xe (tài xế / phụ xe) — để phụ xe biết đi cùng ai."""

    ho_ten: str
    chuc_danh: str  # tai_xe | phu_xe
    so_dien_thoai: str
    loai: str  # co_dinh | tam_thoi


class BienCheCuaToiItem(BienCheHienTai):
    dong_nghiep: list[DongNghiepResponse] = []
    dieu_do_vien: list[DieuDoVienLienHe] = []  # điều độ viên phụ trách tuyến của xe — để gọi khi xe hỏng / có sự cố


class BienCheCuaToiResponse(BaseModel):
    """Xe (kèm tuyến) mà phụ xe đang/đã thuộc biên chế; rỗng = chưa được xếp vào xe nào."""

    bien_che: list[BienCheCuaToiItem]
