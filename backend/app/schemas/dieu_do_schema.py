"""Pydantic schemas cho điều độ viên gán xe theo chu trình — UC-44, DIEU_DO_VIEN_THIET_KE_MOI.md mục 8."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ChuyenTrongChuTrinh(BaseModel):
    id: UUID
    ma: str
    chieu: str  # xuoi (chuyến đi) | nguoc (chuyến về)
    gio_khoi_hanh: datetime
    gio_ket_thuc: datetime  # dự kiến = giờ khởi hành + thời gian chạy cả tuyến
    ten_diem_di: str
    ten_diem_den: str
    trang_thai: str
    xe_id: UUID | None = None
    bien_so_xe: str | None = None
    xe_thuc_te_id: UUID | None = None  # xe đang chạy thay xe gốc (UC-20); None = chạy bằng xe gốc
    bien_so_xe_thuc_te: str | None = None
    dang_hoan: bool = False  # đã quá giờ khởi hành mà chưa có xe (UC-44 ⏱)


class CanChuY(BaseModel):
    """Một việc điều độ viên cần xử lý ở chu trình."""

    ma: Literal["dang_hoan", "chua_gan_sap_toi", "xe_hong", "xe_thieu_nhan_su", "xe_goc_san_sang", "canh_bao_vi_tri", "xe_dang_su_co",
              "xe_quay_ve_sai_diem"]
    muc_do: Literal["khan", "canh_bao", "thong_tin"]
    noi_dung: str
    ma_chuyen: str | None = None  # chuyến liên quan
    gio_khoi_hanh: datetime | None = None  # giờ khởi hành của chuyến đó — giao diện tự tính thời gian còn lại / đã quá


class ChuTrinhResponse(BaseModel):
    chu_trinh_id: UUID
    tuyen_id: UUID
    ma_tuyen: str
    ten_tuyen: str
    loai_xe_id: UUID
    ten_loai_xe: str
    trang_thai_gan: Literal["chua_gan", "mot_phan", "da_gan"]
    can_chu_y: list[CanChuY] = []
    cac_chuyen: list[ChuyenTrongChuTrinh]
    con_chuyen_chua_chay: bool = True  # False = mọi chuyến đã xuất phát / xong / hủy — chỉ để quan sát (trang Gán xe, 12/12/2026)


class ViecCanChuY(CanChuY):
    """1 việc ở mục "Cần chú ý" của trang Gán xe, kèm chu trình / chuyến để bấm tới."""

    chu_trinh_id: UUID
    ten_tuyen: str
    chuyen_id: UUID | None = None


class LoaiXeLoc(BaseModel):
    id: UUID
    ten: str


class TrangChuTrinhResponse(BaseModel):
    """GET /dieu-do/danh-sach-chu-trinh: 1 trang chu trình theo đoạn ngày + số đếm từng chip + việc cần chú ý của cả khoảng."""

    cac_chu_trinh: list[ChuTrinhResponse]
    tong: int
    trang: int
    so_dong: int
    dem_tinh_trang: dict[str, int]
    so_chua_gan: int
    loai_xe: list[LoaiXeLoc]
    viec_can_chu_y: list[ViecCanChuY]
    tu_ngay: date
    den_ngay: date | None = None


class SuCoDangXayRa(BaseModel):
    chuyen_id: UUID
    chu_trinh_id: UUID | None = None
    ma: str
    ma_tuyen: str
    ten_tuyen: str
    gio_khoi_hanh: datetime
    bien_so_xe: str | None = None
    loai_su_co: str | None = None  # loi_nha_xe | loi_khach_quan
    ly_do_su_co: str | None = None


class TuyenPhuTrachResponse(BaseModel):
    id: UUID
    ma: str
    ten: str


class LoaiXeTomTat(BaseModel):
    id: UUID
    ma: str
    ten: str
    so_ghe: int
    so_tang: int


class GheTrenSoDo(BaseModel):
    ma_ghe: str
    tang: int
    x: float
    y: float


class LoaiXeChiTietResponse(LoaiXeTomTat):
    so_do_ghe: list[GheTrenSoDo]


class ViTriXe(BaseModel):
    """Vị trí DỰ KIẾN của xe lúc chuyến đầu khởi hành (suy ra từ lịch, không phải GPS)."""

    diem_id: UUID
    ten_diem: str
    ten_khu_vuc: str | None = None
    dia_chi: str | None = None
    nguon: Literal["diem_goc", "sau_chuyen", "ve_goc", "dang_ve_goc"]  # ve_goc / dang_ve_goc: đã / đang về văn phòng gốc (sửa xong, thôi chạy thay)
    chuyen_ma: str | None = None  # chuyến gần nhất đưa xe tới đây (nguon = sau_chuyen)
    tu_luc: datetime | None = None  # giờ xe tới đây
    dung_diem_xuat_phat: bool


class ChuyenKeTiepCuaXe(BaseModel):
    ma: str
    gio_khoi_hanh: datetime
    ten_diem_di: str
    ten_diem_den: str


class ChuyenChiemLichXe(BaseModel):
    ma: str
    gio_khoi_hanh: datetime
    gio_ket_thuc: datetime


class TuyenCoDinhCuaXe(BaseModel):
    ma: str
    ten: str


class NhanSuXe(BaseModel):
    """Nhân sự đang hoạt động của xe: cần 2 tài xế + ≥1 phụ xe mới gán chuyến được."""

    tai_xe: int
    phu_xe: int
    du: bool


class XeChoChuTrinhResponse(BaseModel):
    xe_id: UUID
    bien_so: str
    hop_le: bool
    ly_do: list[str]  # mọi lý do không gán được (rỗng khi hop_le)
    ma_ly_do: list[str]  # song song ly_do: khong_hoat_dong | thieu_nhan_su | khac_loai | tuyen_co_dinh | trung_lich | sai_vi_tri | hong_chuyen_ke_tiep
    dang_gan: bool  # xe đang được gán cho chu trình này
    trang_thai_xe: str  # hoat_dong | bao_tri
    nhan_su: NhanSuXe
    loai_xe: LoaiXeTomTat
    dung_loai: bool  # đúng loại xe cam kết của chu trình
    tuyen_co_dinh: TuyenCoDinhCuaXe | None = None
    vi_tri: ViTriXe
    chuyen_ke_tiep: ChuyenKeTiepCuaXe | None = None  # chuyến sớm nhất của xe sau chu trình
    chuyen_trung: list[ChuyenChiemLichXe] = []  # chuyến đang chiếm lịch xe, chồng với chu trình


class DiemLoTrinh(BaseModel):
    diem_don_tra_id: UUID
    ten: str
    ten_khu_vuc: str
    loai: Literal["van_phong", "diem_dung"]
    gio_den: datetime  # dự kiến


class ChuyenLoTrinh(BaseModel):
    id: UUID
    ma: str
    chieu: str
    trang_thai: str
    gio_khoi_hanh: datetime
    gio_ket_thuc: datetime
    diem: list[DiemLoTrinh]  # theo đúng thứ tự xe đi qua của chiều này


class LoTrinhChuTrinhResponse(BaseModel):
    chu_trinh_id: UUID
    tuyen: TuyenPhuTrachResponse
    loai_xe_cam_ket: LoaiXeTomTat
    cac_chuyen: list[ChuyenLoTrinh]


class NhomGanXe(BaseModel):
    """Đếm chu trình theo tình trạng gán xe; mỗi chu trình thuộc đúng một nhóm (đang hoãn > đã gán > chưa gán, gồm gán một phần)."""

    so_chu_trinh: int
    da_gan: int
    chua_gan: int
    dang_hoan: int


class TongQuanTong(NhomGanXe):
    so_chuyen: int
    dang_chay_thay: int  # chu trình đang có xe chạy thay
    viec_khan: int  # chu trình có ít nhất 1 việc mức khẩn
    viec_can_chu_y: int  # tổng số việc cần chú ý
    su_co_dang_xay_ra: int


class TongQuanTheoTuyen(NhomGanXe):
    tuyen_id: UUID
    ma_tuyen: str
    ten_tuyen: str


class TongQuanTheoNgay(NhomGanXe):
    ngay: date  # ngày khởi hành của chuyến đầu, giờ Việt Nam


class TongQuanDoiXe(BaseModel):
    hoat_dong: int
    bao_tri: int
    du_phong: int  # xe hoạt động không cố định tuyến
    co_dinh_tuyen: int
    ranh: int  # xe hoạt động chưa có chuyến nào trong khoảng đang xem
    dang_chay_thay: int  # số xe đang chạy thay trong các chu trình đang xem


class TongQuanChuyenGanDay(BaseModel):
    so_ngay: int
    hoan_thanh: int
    dang_chay: int
    gap_su_co: int
    da_huy: int


class TongQuanResponse(BaseModel):
    so_ngay: int
    tong: TongQuanTong
    theo_tuyen: list[TongQuanTheoTuyen]
    theo_ngay: list[TongQuanTheoNgay]
    doi_xe: TongQuanDoiXe
    chuyen_gan_day: TongQuanChuyenGanDay


class GanXeRequest(BaseModel):
    xe_id: UUID


class KiemTraTraXeGocResponse(BaseModel):
    """Xem trước "Trả về xe gốc" (dieu_do_service.kiem_tra_tra_xe_goc) — chưa thay đổi gì."""

    co_the_tra: bool
    xe_goc: dict  # bien_so, trang_thai, ten_diem_goc, co_mat_o_goc_tu, du_nhan_su
    chan: list[dict]  # {ma, noi_dung} của chu trình được chọn — có thì không trả chu trình nào
    canh_bao: list[dict]
    # chu trình được chọn rồi các chu trình sau còn chạy thay, theo giờ: chu_trinh_id, duoc_chon, tra_duoc, chan, canh_bao,
    # vi_tri (như ViTriXe + ten_diem_xuat_phat, gio_xuat_phat, ma_chuyen_dau), cac_chuyen (ma, chieu, gio_khoi_hanh, ten_diem_di/den,
    # bien_so_xe_thuc_te, so_ve, so_don)
    cac_chu_trinh: list[dict]
    to_lai: list[dict]  # biên chế đang hoạt động của xe gốc
    xe_thay: list[dict]  # bien_so, ve_goc, ten_diem_goc, tu_diem, toi_luc, chuyen_ke_tiep
    chu_trinh_truoc: list[dict]  # chu trình TRƯỚC của xe gốc vẫn chạy thay (không đụng tới): chu_trinh_id, ma, gio_khoi_hanh, ten_diem_di


class ThayXeRequest(BaseModel):
    xe_id: UUID
    ly_do: str | None = Field(default=None, max_length=200)  # kèm vào thông báo cho khách


# ---------------------------------------------------------
# Tab "Điều hành" / "Tra cứu chuyến" (chốt 29/11/2026)
# ---------------------------------------------------------
class VanDeChuyen(BaseModel):
    ma: str  # dang_hoan | chua_co_xe | xe_hong | thieu_nhan_su | qua_gio | canh_bao_vi_tri | su_co
    muc_do: Literal["khan", "canh_bao", "thong_tin"]
    noi_dung: str


class DiemCuoiDaToi(BaseModel):
    ten: str
    gio_thuc_te: datetime
    so_diem: int  # số điểm phụ xe đã xác nhận tới


class PhuXeNgan(BaseModel):
    ho_ten: str
    so_dien_thoai: str


class TheChuyenDieuHanh(BaseModel):
    id: UUID
    ma: str
    chu_trinh_id: UUID | None = None
    tuyen_id: UUID
    ma_tuyen: str
    ten_tuyen: str
    chieu: str
    gio_khoi_hanh: datetime
    gio_ket_thuc: datetime | None = None
    ten_diem_di: str
    ten_diem_den: str
    trang_thai: str
    dang_hoan: bool = False
    xe_id: UUID | None = None
    bien_so_xe: str | None = None
    trang_thai_xe: str | None = None
    xe_thuc_te_id: UUID | None = None
    bien_so_xe_thuc_te: str | None = None
    ten_loai_xe: str
    gio_xac_nhan_xuat_phat: datetime | None = None
    gio_hoan_thanh: datetime | None = None
    dang_di_chuyen: bool = False
    loai_su_co: str | None = None
    ly_do_su_co: str | None = None
    ly_do_hoan: str | None = None
    gio_bat_dau_su_co: datetime | None = None  # gặp sự cố: xe dừng từ lúc
    gio_dieu_xe_thay: datetime | None = None  # gặp sự cố: đã điều xe thay lúc (xe thay đang tới) — không điều thêm
    du_gio_hoan: bool = False  # lỗi nhà xe, xe dừng ≥ 2 tiếng → khách được hủy vé nhận hoàn 100%
    quay_ve_tu_luc: datetime | None = None  # chuyến đã hủy (khách quan), xe đang quay về trả khách / hàng
    huy_truoc_gio_chay_luc: datetime | None = None  # chuyến bị hủy TRƯỚC giờ chạy do bất khả kháng (12/12/2026)
    ly_do_huy_truoc_gio_chay: str | None = None
    quay_ve_xong_luc: datetime | None = None
    bao_xe_hong_luc: datetime | None = None  # phụ xe đang báo xe hỏng (chưa xuất phát)
    bao_xe_hong_mo_ta: str | None = None
    cot: Literal["can_xu_ly", "cho_xuat_phat", "dang_chay", "da_xong"]
    van_de: list[VanDeChuyen] = []
    so_ve: int = 0
    so_khach_tren_xe: int = 0
    diem_cuoi: DiemCuoiDaToi | None = None
    phu_xe: list[PhuXeNgan] = []


class BangDieuHanhResponse(BaseModel):
    bay_gio: datetime
    cac_chuyen: list[TheChuyenDieuHanh]


class TraCuuChuyenResponse(BaseModel):
    cac_chuyen: list[TheChuyenDieuHanh]
    con_nua: bool = False  # còn chuyến ngoài giới hạn hiển thị — thu hẹp khoảng ngày / bộ lọc


class DiemHanhTrinh(BaseModel):
    diem_don_tra_id: UUID
    ten: str
    ten_khu_vuc: str | None = None
    loai: str | None = None
    gio_du_kien: datetime
    gio_thuc_te: datetime | None = None


class DienBienChuyen(BaseModel):
    loai: str
    noi_dung: str
    thoi_gian: datetime
    nguoi: str | None = None
    vai_tro: str | None = None


class HanhTrinhChuyenResponse(TheChuyenDieuHanh):
    diem: list[DiemHanhTrinh]
    dien_bien: list[DienBienChuyen] = []


class DoiNguyenNhanRequest(BaseModel):
    loai_su_co: Literal["loi_nha_xe", "loi_khach_quan"]


class TinhHinhRequest(BaseModel):
    noi_dung: str = Field(default="", max_length=300)
    du_kien_chay_lai: datetime | None = None


class XeThayGiuaDuongRequest(BaseModel):
    xe_id: UUID
    ly_do: str | None = Field(default=None, max_length=200)
    xe_thay_hong: bool = False  # xe thay đang tới lại hỏng trên đường → điều xe khác thay chính xe đó


class HuyChuyenQuayVeRequest(BaseModel):
    ly_do: str = Field(min_length=1, max_length=300)


class XeThayGiuaDuongItem(BaseModel):
    xe_id: UUID
    bien_so: str
    ten_loai_xe: str
    so_ghe: int
    dung_loai: bool
    ten_diem_goc: str | None = None
    hop_le: bool
    ly_do: list[str]  # chặn
    canh_bao: list[str]  # không chặn (khác loại xe, thiếu nhân sự, tuyến khác)
    xe_du_phong: bool = False
    vi_tri: dict | None = None  # {ten_diem, ten_khu_vuc, dia_chi, tren_tuyen}
    trang_thai: list[dict] = []  # mọi trạng thái của xe: {ma, noi_dung, chan}


class DsXeThayGiuaDuongResponse(BaseModel):
    xe_hong: dict
    chuyen_se_nhan: list[dict]  # các chuyến chưa chạy của xe hỏng cũng chuyển sang xe thay
    cac_xe: list[XeThayGiuaDuongItem]


class BaoHoanRequest(BaseModel):
    ly_do: str | None = Field(default=None, max_length=200)
