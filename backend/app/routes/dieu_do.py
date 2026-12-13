"""Điều độ viên gán xe theo chu trình (UC-44) — DIEU_DO_VIEN_THIET_KE_MOI.md. Route chỉ mỏng: nhận request, gọi service,
trả response (ARCHITECTURE.md mục 2). Chỉ điều độ viên, giới hạn ở các tuyến được phân công."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.schemas.dieu_do_schema import (
    BangDieuHanhResponse,
    BaoHoanRequest,
    DoiNguyenNhanRequest,
    DsXeThayGiuaDuongResponse,
    HuyChuyenQuayVeRequest,
    TinhHinhRequest,
    XeThayGiuaDuongRequest,
    ChuTrinhResponse,
    HanhTrinhChuyenResponse,
    TraCuuChuyenResponse,
    TrangChuTrinhResponse,
    GanXeRequest,
    LoaiXeChiTietResponse,
    LoTrinhChuTrinhResponse,
    SuCoDangXayRa,
    KiemTraTraXeGocResponse,
    ThayXeRequest,
    TongQuanResponse,
    TuyenPhuTrachResponse,
    XeChoChuTrinhResponse,
)
from app.services import dieu_do_service, su_co_giua_duong_service

router = APIRouter(prefix="/dieu-do", tags=["dieu-do"])

# Chỉ điều độ viên (chốt 29/11/2026): quản lý giám sát ở trang của mình và "nhắc điều độ viên phụ trách", không gán / đổi xe thay
NguoiGan = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("dieu_do_vien"))]


@router.get("/tuyen", response_model=list[TuyenPhuTrachResponse])
def danh_sach_tuyen_phu_trach(nguoi_dung: NguoiGan):
    return dieu_do_service.danh_sach_tuyen_phu_trach(nguoi_dung)


@router.get("/chu-trinh", response_model=list[ChuTrinhResponse])
def danh_sach_chu_trinh(nguoi_dung: NguoiGan, so_ngay: int = dieu_do_service.CUA_SO_MAC_DINH_NGAY):
    return dieu_do_service.danh_sach_chu_trinh(nguoi_dung, so_ngay)


@router.get("/danh-sach-chu-trinh", response_model=TrangChuTrinhResponse)
def danh_sach_chu_trinh_trang(
    nguoi_dung: NguoiGan,
    tu_ngay: date | None = None,
    den_ngay: date | None = None,
    tuyen_id: UUID | None = None,
    loai_xe_id: UUID | None = None,
    tinh_trang: str = "tat_ca",
    tu_khoa: str | None = None,
    trang: int = 1,
    so_dong: int = 10,
):
    """Trang Gán xe: chu trình theo đoạn ngày khởi hành (mặc định từ hôm nay về sau), cả chu trình đã qua giờ; lọc + phân trang."""
    return dieu_do_service.danh_sach_chu_trinh_trang(nguoi_dung, tu_ngay, den_ngay, str(tuyen_id) if tuyen_id else None,
                                                      str(loai_xe_id) if loai_xe_id else None, tinh_trang, tu_khoa, trang, so_dong)


@router.get("/chu-trinh/{chu_trinh_id}/lo-trinh", response_model=LoTrinhChuTrinhResponse)
def lo_trinh_chu_trinh(chu_trinh_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.chi_tiet_chu_trinh(nguoi_dung, str(chu_trinh_id))


@router.get("/loai-xe/{loai_xe_id}", response_model=LoaiXeChiTietResponse)
def chi_tiet_loai_xe(loai_xe_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.chi_tiet_loai_xe(str(loai_xe_id))


@router.get("/chu-trinh/{chu_trinh_id}/xe", response_model=list[XeChoChuTrinhResponse])
def danh_sach_xe_cho_chu_trinh(chu_trinh_id: UUID, nguoi_dung: NguoiGan, che_do: str = "gan"):
    """`che_do=gan` (mặc định): chọn xe gán/đổi xe gốc; `che_do=thay`: chọn xe chạy thay khi xe gốc hỏng (UC-20)."""
    return dieu_do_service.danh_sach_xe_cho_chu_trinh(nguoi_dung, str(chu_trinh_id), che_do)


@router.get("/thong-ke", response_model=TongQuanResponse)
def thong_ke_tong_quan(nguoi_dung: NguoiGan, so_ngay: int = dieu_do_service.CUA_SO_MAC_DINH_NGAY):
    return dieu_do_service.thong_ke_tong_quan(nguoi_dung, so_ngay)


@router.get("/su-co", response_model=list[SuCoDangXayRa])
def danh_sach_su_co(nguoi_dung: NguoiGan):
    return dieu_do_service.danh_sach_su_co(nguoi_dung)


@router.put("/chu-trinh/{chu_trinh_id}/xe-thay-the", response_model=ChuTrinhResponse)
def thay_xe(chu_trinh_id: UUID, du_lieu: ThayXeRequest, nguoi_dung: NguoiGan):
    return dieu_do_service.thay_xe(nguoi_dung, str(chu_trinh_id), str(du_lieu.xe_id), du_lieu.ly_do)


@router.get("/chu-trinh/{chu_trinh_id}/xe-thay-the/kiem-tra", response_model=KiemTraTraXeGocResponse)
def kiem_tra_tra_xe_goc(chu_trinh_id: UUID, nguoi_dung: NguoiGan):
    """Xem trước khi trả về xe gốc: điều kiện chặn, các chuyến sẽ đổi, tổ lái, xe chạy thay sau đó ở đâu."""
    return dieu_do_service.kiem_tra_tra_xe_goc(nguoi_dung, str(chu_trinh_id))


@router.delete("/chu-trinh/{chu_trinh_id}/xe-thay-the", response_model=ChuTrinhResponse)
def tra_xe_goc(chu_trinh_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.tra_xe_goc(nguoi_dung, str(chu_trinh_id))


@router.put("/chu-trinh/{chu_trinh_id}/xe", response_model=ChuTrinhResponse)
def gan_xe(chu_trinh_id: UUID, du_lieu: GanXeRequest, nguoi_dung: NguoiGan):
    return dieu_do_service.gan_xe(nguoi_dung, str(chu_trinh_id), str(du_lieu.xe_id))


# ---------------------------------------------------------
# Tab "Điều hành", "Tra cứu chuyến"; gỡ xe; báo / bỏ hoãn (chốt 29/11/2026)
# ---------------------------------------------------------
@router.get("/dieu-hanh", response_model=BangDieuHanhResponse)
def bang_dieu_hanh(nguoi_dung: NguoiGan):
    return dieu_do_service.bang_dieu_hanh(nguoi_dung)


@router.get("/tra-cuu", response_model=TraCuuChuyenResponse)
def tra_cuu_chuyen(
    nguoi_dung: NguoiGan,
    tu_ngay: date,
    den_ngay: date,
    tuyen_id: UUID | None = None,
    trang_thai: Literal["chua_khoi_hanh", "dang_chay", "gap_su_co", "hoan_thanh", "da_huy", "dang_hoan"] | None = None,
    tu_khoa: str | None = None,
):
    return dieu_do_service.tra_cuu(nguoi_dung, tu_ngay, den_ngay, str(tuyen_id) if tuyen_id else None, trang_thai, tu_khoa)


@router.get("/chuyen/{chuyen_id}/hanh-trinh", response_model=HanhTrinhChuyenResponse)
def hanh_trinh_chuyen(chuyen_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.hanh_trinh_chuyen(nguoi_dung, str(chuyen_id))


@router.get("/chu-trinh/{chu_trinh_id}", response_model=ChuTrinhResponse)
def chu_trinh_theo_id(chu_trinh_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.chu_trinh_theo_id(nguoi_dung, str(chu_trinh_id))


@router.delete("/chu-trinh/{chu_trinh_id}/xe", response_model=ChuTrinhResponse)
def go_xe(chu_trinh_id: UUID, nguoi_dung: NguoiGan):
    return dieu_do_service.go_xe(nguoi_dung, str(chu_trinh_id))


@router.post("/chuyen/{chuyen_id}/bao-hoan")
def bao_hoan(chuyen_id: UUID, nguoi_dung: NguoiGan, du_lieu: BaoHoanRequest | None = None):
    c = dieu_do_service.bao_hoan(nguoi_dung, str(chuyen_id), du_lieu.ly_do if du_lieu else None)
    return {"thong_bao": f"Đã báo hoãn chuyến {c['ma']}, khách có vé đã được báo"}


# ---------- Sự cố giữa đường (UC-19, chốt 30/11/2026) ----------
@router.post("/chuyen/{chuyen_id}/cho-chay-tiep")
def cho_chay_tiep(chuyen_id: UUID, nguoi_dung: NguoiGan):
    return su_co_giua_duong_service.cho_chay_tiep(nguoi_dung, str(chuyen_id))


@router.put("/chuyen/{chuyen_id}/nguyen-nhan")
def doi_nguyen_nhan(chuyen_id: UUID, du_lieu: DoiNguyenNhanRequest, nguoi_dung: NguoiGan):
    return su_co_giua_duong_service.doi_nguyen_nhan(nguoi_dung, str(chuyen_id), du_lieu.loai_su_co)


@router.post("/chuyen/{chuyen_id}/tinh-hinh")
def cap_nhat_tinh_hinh(chuyen_id: UUID, du_lieu: TinhHinhRequest, nguoi_dung: NguoiGan):
    return su_co_giua_duong_service.cap_nhat_tinh_hinh(nguoi_dung, str(chuyen_id), du_lieu.noi_dung, du_lieu.du_kien_chay_lai)


@router.get("/chuyen/{chuyen_id}/xe-thay-giua-duong", response_model=DsXeThayGiuaDuongResponse)
def ds_xe_thay_giua_duong(chuyen_id: UUID, nguoi_dung: NguoiGan, xe_thay_hong: bool = False):
    """`xe_thay_hong=true`: xe thay đang tới lại hỏng trên đường — chọn xe khác thay chính xe đó."""
    return su_co_giua_duong_service.danh_sach_xe_thay(nguoi_dung, str(chuyen_id), xe_thay_hong)


@router.post("/chuyen/{chuyen_id}/xe-thay-giua-duong")
def thay_xe_giua_duong(chuyen_id: UUID, du_lieu: XeThayGiuaDuongRequest, nguoi_dung: NguoiGan):
    return su_co_giua_duong_service.thay_xe_giua_duong(nguoi_dung, str(chuyen_id), str(du_lieu.xe_id), du_lieu.ly_do, du_lieu.xe_thay_hong)


@router.post("/chuyen/{chuyen_id}/huy-chuyen-quay-ve")
def huy_chuyen_quay_ve(chuyen_id: UUID, du_lieu: HuyChuyenQuayVeRequest, nguoi_dung: NguoiGan):
    """Sự cố khách quan không thể đi tiếp: hủy chuyến (hoàn 100% vé chưa tới nơi), xe quay về trả khách / hàng."""
    return su_co_giua_duong_service.huy_chuyen_quay_ve(nguoi_dung, str(chuyen_id), du_lieu.ly_do)


@router.post("/chuyen/{chuyen_id}/huy-truoc-gio-chay")
def huy_truoc_gio_chay(chuyen_id: UUID, du_lieu: HuyChuyenQuayVeRequest, nguoi_dung: NguoiGan):
    """Bất khả kháng (VD thiên tai chặn đường) làm chuyến CHƯA KHỞI HÀNH không thể chạy: hủy chuyến, hoàn 100% vé đã trả tiền,
    hủy vé giữ chỗ, đơn đã chất lên xe trả về văn phòng gửi. Chỉ điều độ viên."""
    return su_co_giua_duong_service.huy_truoc_gio_chay(nguoi_dung, str(chuyen_id), du_lieu.ly_do)


@router.delete("/chuyen/{chuyen_id}/bao-xe-hong")
def xac_nhan_xe_chay_duoc(chuyen_id: UUID, nguoi_dung: NguoiGan):
    """Phụ xe báo xe hỏng nhưng xe vẫn chạy được → đóng báo, phụ xe xuất phát được."""
    dieu_do_service.xac_nhan_xe_chay_duoc(nguoi_dung, str(chuyen_id))
    return {"thong_bao": "Đã xác nhận xe chạy được, phụ xe đã được báo."}


@router.delete("/chuyen/{chuyen_id}/bao-hoan")
def bo_hoan(chuyen_id: UUID, nguoi_dung: NguoiGan):
    c = dieu_do_service.bo_hoan(nguoi_dung, str(chuyen_id))
    return {"thong_bao": f"Đã bỏ hoãn chuyến {c['ma']}, phụ xe cho xe xuất phát được"}
