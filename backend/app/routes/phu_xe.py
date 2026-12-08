"""Giao diện di động của phụ xe — UC-12,13,15,16,17,26,27,28 (NGHIEP_VU.md
mục 8.2). Route chỉ mỏng: nhận request, gọi service, trả response — không
tự viết logic (CONTRIBUTING.md mục 2 phần "người 3": chỉ gọi hàm có sẵn từ
chuyen_xe_service/ve_service/gui_hang_service).
"""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.schemas.chuyen_xe_schema import (
    BatDauDiChuyenRequest,
    BienCheCuaToiResponse,
    ChiTietChuyenPhuXeResponse,
    BaoSuCoRequest,
    BaoTreRequest,
    TinhHinhPhuXeRequest,
    BaoXeHongRequest,
    ChiTietDonHangResponse,
    ChuyenDaChayResponse,
    ChuyenPhuXeResponse,
    ThongKePhuXeResponse,
    TongQuanChuyenResponse,
    XacNhanToiDiemRequest,
    XacNhanToiDiemResponse,
)
from app.schemas.don_hang_schema import (
    BaoSuCoHangRequest,
    DonHangChoChatResponse,
    DonHangChoDoResponse,
    DonHangHoanTacResponse,
    XacNhanChatHangRequest,
)
from app.services import (
    cap_nhat_truc_tiep_service,
    chuyen_xe_service,
    di_chuyen_service,
    gui_hang_service,
    phu_xe_chi_tiet_service,
    su_co_giua_duong_service,
    ve_service,
)


def _bao_dieu_do_khi_chuyen_doi(request: Request):
    """Sau MỌI thao tác ghi thành công trên 1 chuyến (route có {chuyen_id}, không phải GET) → báo trang Điều hành của điều độ viên tải lại
    ngay (chốt 07/12/2026). Thao tác lỗi thì ngoại lệ đi qua `yield` nên không báo."""
    yield
    chuyen_id = request.path_params.get("chuyen_id")
    if chuyen_id and request.method != "GET":
        cap_nhat_truc_tiep_service.bao_chuyen_thay_doi(chuyen_id)


router = APIRouter(prefix="/phu-xe", tags=["phu_xe"], dependencies=[Depends(_bao_dieu_do_khi_chuyen_doi)])

_phu_xe = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("phu_xe"))]


@router.get("/chuyen-cua-toi", response_model=list[ChuyenPhuXeResponse])
def chuyen_cua_toi(nguoi_dung: _phu_xe):
    return chuyen_xe_service.danh_sach_chuyen_cua_toi(nguoi_dung.id)


@router.get("/bien-che-cua-toi", response_model=BienCheCuaToiResponse)
def bien_che_cua_toi(nguoi_dung: _phu_xe):
    """Xe mình đang thuộc biên chế, tuyến của xe và người đi cùng xe."""
    return phu_xe_chi_tiet_service.bien_che_cua_toi(nguoi_dung.id)


@router.get("/thong-ke", response_model=ThongKePhuXeResponse)
def thong_ke(nguoi_dung: _phu_xe, tu_ngay: date, den_ngay: date):
    # den_ngay người dùng chọn là bao gồm cả ngày đó — cộng thêm 1 ngày để
    # thành mốc loại trừ (exclusive) khi so sánh với gio_khoi_hanh (TIMESTAMPTZ).
    return chuyen_xe_service.thong_ke_cua_toi(nguoi_dung.id, tu_ngay, den_ngay + timedelta(days=1))


@router.get("/chuyen-da-chay", response_model=list[ChuyenDaChayResponse])
def chuyen_da_chay(nguoi_dung: _phu_xe, tu_ngay: date, den_ngay: date):
    # den_ngay người dùng chọn là bao gồm cả ngày đó — cộng 1 ngày thành mốc loại trừ (như /thong-ke)
    return phu_xe_chi_tiet_service.chuyen_da_chay(nguoi_dung.id, tu_ngay, den_ngay + timedelta(days=1))


@router.get("/chuyen/{chuyen_id}/tong-quan", response_model=TongQuanChuyenResponse)
def tong_quan_chuyen(chuyen_id: str, nguoi_dung: _phu_xe):
    """Xem lại 1 chuyến (kể cả đã hoàn thành): hành khách + trạng thái lên/xuống, hàng hóa, hành trình."""
    return phu_xe_chi_tiet_service.tong_quan_chuyen(chuyen_id, nguoi_dung.id)


@router.get("/don-hang/{don_hang_id}/chi-tiet", response_model=ChiTietDonHangResponse)
def chi_tiet_don_hang(don_hang_id: str, nguoi_dung: _phu_xe):
    """Thông tin đơn hàng + các mốc đổi trạng thái + báo cáo thất lạc/hư hỏng."""
    return phu_xe_chi_tiet_service.chi_tiet_don_hang(don_hang_id, nguoi_dung.id)


@router.get("/chuyen/{chuyen_id}", response_model=ChiTietChuyenPhuXeResponse)
def chi_tiet_chuyen(chuyen_id: str, nguoi_dung: _phu_xe):
    """Không lọc theo trạng thái (khác /chuyen-cua-toi) — cần để giao diện
    vẫn tải được header ngay sau khi chuyến vừa chuyển hoan_thanh."""
    return chuyen_xe_service.chi_tiet_cho_phu_xe(chuyen_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/bat-dau-di-chuyen")
def bat_dau_di_chuyen(chuyen_id: str, du_lieu: BatDauDiChuyenRequest, nguoi_dung: _phu_xe):
    kq = di_chuyen_service.bat_dau_di_chuyen(chuyen_id, du_lieu.bo_qua_canh_bao, nguoi_dung.id)
    ghi_chu = f" — {kq['so_khach_khong_den']} khách được ghi \"Không đến\"" if kq["so_khach_khong_den"] else ""
    return {"thong_bao": f"Xe bắt đầu di chuyển tới {kq['diem_ke_tiep']}{ghi_chu}", **kq}


@router.post("/chuyen/{chuyen_id}/toi-diem", response_model=XacNhanToiDiemResponse)
def xac_nhan_toi_diem(chuyen_id: str, du_lieu: XacNhanToiDiemRequest, nguoi_dung: _phu_xe):
    da_hoan_thanh = chuyen_xe_service.xac_nhan_toi_diem(chuyen_id, du_lieu.diem_don_tra_id, nguoi_dung.id)
    return XacNhanToiDiemResponse(da_hoan_thanh=da_hoan_thanh)


@router.post("/chuyen/{chuyen_id}/bao-su-co")
def bao_su_co(chuyen_id: str, du_lieu: BaoSuCoRequest, nguoi_dung: _phu_xe):
    chuyen_xe_service.bao_su_co(chuyen_id, du_lieu.loai_su_co, du_lieu.ly_do, nguoi_dung.id, du_lieu.gio_bat_dau)
    return {"thong_bao": "Đã ghi nhận sự cố, điều độ viên sẽ xử lý"}


@router.post("/chuyen/{chuyen_id}/chay-tiep")
def chay_tiep_sau_su_co(chuyen_id: str, nguoi_dung: _phu_xe):
    """Đường thông lại / xe sửa được / xe thay đã tới → chuyến chạy tiếp, điều độ viên được báo."""
    su_co_giua_duong_service.phu_xe_cho_chay_tiep(chuyen_id, nguoi_dung.id)
    return {"thong_bao": "Chuyến đã chạy tiếp, điều độ viên đã được báo"}


@router.post("/chuyen/{chuyen_id}/tinh-hinh")
def phu_xe_bao_tinh_hinh(chuyen_id: str, du_lieu: TinhHinhPhuXeRequest, nguoi_dung: _phu_xe):
    """Đang gặp sự cố: gửi thêm tin từ hiện trường cho điều độ viên."""
    su_co_giua_duong_service.phu_xe_bao_tinh_hinh(chuyen_id, du_lieu.noi_dung, nguoi_dung.id)
    return {"thong_bao": "Đã gửi tình hình cho điều độ viên"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/xuong-giua-duong")
def khach_xuong_giua_duong(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    """Đang gặp sự cố: khách tự xuống (không hoàn tiền)."""
    return su_co_giua_duong_service.phu_xe_khach_xuong_giua_duong(chuyen_id, ve_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/huy-hoan-tien")
def khach_huy_hoan_tien(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    """Lỗi nhà xe, xe dừng đủ 2 tiếng: hủy vé tại chỗ, hoàn 100%."""
    return su_co_giua_duong_service.phu_xe_huy_ve_hoan_tien(chuyen_id, ve_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/tra-khach-quay-ve")
def tra_khach_quay_ve(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    """Chuyến đã hủy, xe quay về: trả khách tại điểm đã lên."""
    return su_co_giua_duong_service.phu_xe_tra_khach_quay_ve(chuyen_id, ve_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/don-hang/{don_hang_id}/tra-hang-quay-ve")
def tra_hang_quay_ve(chuyen_id: str, don_hang_id: str, nguoi_dung: _phu_xe):
    """Chuyến đã hủy, xe quay về: trả hàng gửi về văn phòng gửi."""
    return su_co_giua_duong_service.phu_xe_tra_hang_quay_ve(chuyen_id, don_hang_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/quay-ve-xong")
def quay_ve_xong(chuyen_id: str, nguoi_dung: _phu_xe):
    return su_co_giua_duong_service.phu_xe_quay_ve_xong(chuyen_id, nguoi_dung.id)


@router.post("/chuyen/{chuyen_id}/bao-tre")
def bao_tre(chuyen_id: str, du_lieu: BaoTreRequest, nguoi_dung: _phu_xe):
    """Sự cố nhỏ tự xử lý được: báo khách + điều độ viên xe trễ, không đổi trạng thái chuyến."""
    su_co_giua_duong_service.bao_tre(chuyen_id, du_lieu.so_phut, du_lieu.ghi_chu, nguoi_dung.id)
    return {"thong_bao": "Đã báo trễ cho khách và điều độ viên"}


@router.post("/chuyen/{chuyen_id}/bao-xe-hong")
def bao_xe_hong(chuyen_id: str, du_lieu: BaoXeHongRequest, nguoi_dung: _phu_xe):
    """Xe hỏng trước giờ chạy: báo điều độ viên phụ trách tuyến; chưa cho xuất phát tới khi đóng báo."""
    chuyen_xe_service.bao_xe_hong(chuyen_id, du_lieu.mo_ta, nguoi_dung.id)
    return {"thong_bao": "Đã báo điều độ viên, chờ điều độ viên xử lý"}


@router.delete("/chuyen/{chuyen_id}/bao-xe-hong")
def xe_da_sua_xong(chuyen_id: str, nguoi_dung: _phu_xe):
    chuyen_xe_service.xe_da_sua_xong(chuyen_id, nguoi_dung.id)
    return {"thong_bao": "Đã báo điều độ viên xe đã sửa xong"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/len-xe")
def xac_nhan_len_xe(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    ve_service.xac_nhan_len_xe(chuyen_id, ve_id, nguoi_dung.id)
    return {"thong_bao": "Đã xác nhận khách lên xe"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/xuong-xe")
def xac_nhan_xuong_xe(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    ve_service.xac_nhan_xuong_xe(chuyen_id, ve_id, nguoi_dung.id)
    return {"thong_bao": "Đã xác nhận khách xuống xe"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/hoan-tac-len-xe")
def hoan_tac_len_xe(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    ve_service.hoan_tac_len_xe(chuyen_id, ve_id, nguoi_dung.id)
    return {"thong_bao": "Đã hoàn tác, khách quay về trạng thái chờ lên xe"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/hoan-tac-khong-den")
def hoan_tac_khong_den(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    di_chuyen_service.hoan_tac_khong_den(chuyen_id, ve_id, nguoi_dung.id)
    return {"thong_bao": "Đã hoàn tác, khách được ghi nhận đã lên xe"}


@router.post("/chuyen/{chuyen_id}/ve/{ve_id}/hoan-tac-xuong-xe")
def hoan_tac_xuong_xe(chuyen_id: str, ve_id: str, nguoi_dung: _phu_xe):
    ve_service.hoan_tac_xuong_xe(chuyen_id, ve_id, nguoi_dung.id)
    return {"thong_bao": "Đã hoàn tác, khách quay về trạng thái đang trên xe"}


@router.get("/chuyen/{chuyen_id}/hang-cho-chat", response_model=list[DonHangChoChatResponse])
def hang_cho_chat(chuyen_id: str, nguoi_dung: _phu_xe):
    return gui_hang_service.danh_sach_cho_chat(chuyen_id, nguoi_dung.id)


@router.get("/chuyen/{chuyen_id}/hang-cho-do", response_model=list[DonHangChoDoResponse])
def hang_cho_do(chuyen_id: str, nguoi_dung: _phu_xe):
    return gui_hang_service.danh_sach_cho_do(chuyen_id, nguoi_dung.id)


@router.post("/don-hang/{don_hang_id}/chat-len-xe")
def xac_nhan_chat_hang(don_hang_id: str, du_lieu: XacNhanChatHangRequest, nguoi_dung: _phu_xe):
    gui_hang_service.xac_nhan_chat_hang(don_hang_id, du_lieu.chuyen_id, nguoi_dung.id)
    return {"thong_bao": "Đã xác nhận chất hàng lên xe"}


@router.post("/don-hang/{don_hang_id}/do-hang")
def xac_nhan_do_hang(don_hang_id: str, nguoi_dung: _phu_xe):
    gui_hang_service.xac_nhan_do_hang(don_hang_id, nguoi_dung.id)
    return {"thong_bao": "Đã xác nhận dỡ hàng khỏi xe"}


@router.get("/chuyen/{chuyen_id}/hang-co-the-hoan-tac", response_model=list[DonHangHoanTacResponse])
def hang_co_the_hoan_tac(chuyen_id: str, nguoi_dung: _phu_xe):
    return gui_hang_service.danh_sach_hoan_tac(chuyen_id, nguoi_dung.id)


@router.post("/don-hang/{don_hang_id}/hoan-tac-chat-len-xe")
def hoan_tac_chat_hang(don_hang_id: str, du_lieu: XacNhanChatHangRequest, nguoi_dung: _phu_xe):
    gui_hang_service.hoan_tac_chat_hang(don_hang_id, du_lieu.chuyen_id, nguoi_dung.id)
    return {"thong_bao": "Đã hoàn tác, đơn quay về danh sách chờ chất"}


@router.post("/don-hang/{don_hang_id}/hoan-tac-do-hang")
def hoan_tac_do_hang(don_hang_id: str, du_lieu: XacNhanChatHangRequest, nguoi_dung: _phu_xe):
    gui_hang_service.hoan_tac_do_hang(don_hang_id, du_lieu.chuyen_id, nguoi_dung.id)
    return {"thong_bao": "Đã hoàn tác, đơn quay lại trên xe"}


@router.post("/don-hang/{don_hang_id}/bao-su-co-hang")
def bao_su_co_hang(don_hang_id: str, du_lieu: BaoSuCoHangRequest, nguoi_dung: _phu_xe):
    gui_hang_service.bao_su_co_hang(don_hang_id, du_lieu.mo_ta, nguoi_dung.id, du_lieu.loai)
    return {"thong_bao": "Đã ghi nhận báo cáo"}
