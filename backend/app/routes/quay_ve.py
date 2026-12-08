from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from app.middleware.auth_middleware import NguoiDungHienTai, yeu_cau_vai_tro
from app.schemas.quay_ve_schema import BanVeRequest, DoiDiemVeRequest, HuyGiuChoRequest, HuyVeRequest, TaoLinkThanhToanRequest, ThanhToanQuayRequest, XacNhanKetQuaVnpayQuayRequest
from app.services import quay_ve_service as service
from app.services import thong_ke_quay_service

router = APIRouter(prefix="/quay-ve", tags=["quay-ve"])
NhanVienQuayVe = Annotated[NguoiDungHienTai, Depends(yeu_cau_vai_tro("nhan_vien_quay_ve"))]


@router.get("/van-phong-cua-toi")
def van_phong_cua_toi(nguoi_dung: NhanVienQuayVe):
    return service.lay_van_phong(nguoi_dung)


@router.get("/khu-vuc")
def khu_vuc(nguoi_dung: NhanVienQuayVe, kenh: Literal["tai_quay", "hotline"] = "tai_quay"):
    vp = service.lay_van_phong(nguoi_dung)
    from app.repositories import quay_ve_repository as repo
    return repo.khu_vuc_tat_ca_van_phong() if kenh == "hotline" else repo.khu_vuc_co_van_phong(str(vp["id"]))


@router.get("/tim-chuyen")
def tim_chuyen(
    nguoi_dung: NhanVienQuayVe,
    diem_di_id: UUID,
    diem_den_id: UUID,
    ngay: date,
    kenh: Literal["tai_quay", "hotline"] = "tai_quay",
):
    return service.tim_chuyen(nguoi_dung, str(diem_di_id), str(diem_den_id), ngay, kenh)


@router.get("/chuyen/{chuyen_id}/so-do-ghe")
def so_do_ghe(chuyen_id: UUID, diem_den_id: UUID, diem_tra_id: UUID, nguoi_dung: NhanVienQuayVe,
              kenh: Literal["tai_quay", "hotline"] = "tai_quay", diem_don_id: UUID | None = None):
    return service.so_do_ghe(nguoi_dung, str(chuyen_id), str(diem_den_id), str(diem_tra_id), kenh,
                             str(diem_don_id) if diem_don_id else None)


@router.get("/chuyen/{chuyen_id}/diem-tra")
def diem_tra(chuyen_id: UUID, diem_den_id: UUID, nguoi_dung: NhanVienQuayVe,
             kenh: Literal["tai_quay", "hotline"] = "tai_quay", diem_don_id: UUID | None = None):
    return service.diem_tra(nguoi_dung, str(chuyen_id), str(diem_den_id), kenh, str(diem_don_id) if diem_don_id else None)


@router.get("/chuyen/{chuyen_id}/diem-don")
def diem_don_hotline(chuyen_id: UUID, diem_di_id: UUID, diem_den_id: UUID, nguoi_dung: NhanVienQuayVe):
    return service.diem_don_hotline(nguoi_dung, str(chuyen_id), str(diem_di_id), str(diem_den_id))


@router.post("/ban-ve", status_code=201)
def ban_ve(body: BanVeRequest, nguoi_dung: NhanVienQuayVe):
    return service.ban_ve(nguoi_dung, body)


@router.get("/khach-hang")
def tim_khach_hang(nguoi_dung: NhanVienQuayVe, sdt: str = Query(..., min_length=10, max_length=16)):
    return service.tim_khach_hang(sdt)


@router.get("/tra-cuu")
def tra_cuu(
    nguoi_dung: NhanVienQuayVe,
    ma_dat_cho: str | None = Query(None, min_length=4, max_length=32),
    sdt: str | None = Query(None, min_length=10, max_length=16),
):
    return service.tra_cuu(nguoi_dung, ma_dat_cho, sdt)


@router.get("/luot-ve")
def danh_sach_luot(
    nguoi_dung: NhanVienQuayVe,
    tu_khoa: str | None = Query(None, max_length=60),
    loai_ngay: Literal["dat", "khoi_hanh"] = "dat",
    tu_ngay: date | None = None,
    den_ngay: date | None = None,
    trang_thai: Literal["cho_thanh_toan", "da_thanh_toan", "da_di", "khong_den", "da_huy", "het_han"] | None = None,
    kenh: Literal["online", "tai_quay", "hotline"] | None = None,
    phuong_thuc: Literal["tien_mat", "chuyen_khoan", "vnpay"] | None = None,
    trang: int = Query(1, ge=1),
    kich_thuoc_trang: int = Query(10, ge=1, le=50),
    pham_vi: Literal["van_phong", "tat_ca"] = "van_phong",
):
    return service.danh_sach_luot(nguoi_dung, tu_khoa, loai_ngay, tu_ngay, den_ngay, trang_thai, kenh, phuong_thuc,
                                  trang, kich_thuoc_trang, pham_vi)


# Thống kê quầy vé (chốt 08/12/2026): /thong-ke/khoan-thu khai báo trước /thong-ke/{tab}
@router.get("/thong-ke/khoan-thu")
def thong_ke_khoan_thu(
    nguoi_dung: NhanVienQuayVe,
    tu_ngay: date,
    den_ngay: date,
    trang: int = Query(1, ge=1),
    kich_thuoc_trang: int = Query(20, ge=1, le=5000),
    pham_vi: Literal["van_phong", "cua_toi"] = "van_phong",
):
    return thong_ke_quay_service.khoan_thu(nguoi_dung, tu_ngay, den_ngay, trang, kich_thuoc_trang, pham_vi)


@router.get("/thong-ke/{tab}")
def thong_ke(
    tab: Literal["tong-quan", "thu-tien", "ban-ve"],
    nguoi_dung: NhanVienQuayVe,
    tu_ngay: date,
    den_ngay: date,
    so_sanh_tu: date | None = None,
    so_sanh_den: date | None = None,
    pham_vi: Literal["van_phong", "cua_toi"] = "van_phong",
):
    return thong_ke_quay_service.thong_ke(nguoi_dung, tab, tu_ngay, den_ngay, so_sanh_tu, so_sanh_den, pham_vi)


@router.post("/dat-cho/{ma_dat_cho}/thanh-toan")
def thu_tien(ma_dat_cho: str, body: ThanhToanQuayRequest, nguoi_dung: NhanVienQuayVe):
    return service.thu_tien(nguoi_dung, ma_dat_cho, body.phuong_thuc)


@router.post("/ve/{ve_id}/duong-dan-thanh-toan")
def tao_link_thanh_toan(ve_id: UUID, body: TaoLinkThanhToanRequest, nguoi_dung: NhanVienQuayVe, request: Request):
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "127.0.0.1")).split(",")[0].strip()
    return {"duong_dan_thanh_toan": service.tao_link_thanh_toan(nguoi_dung, str(ve_id), body.frontend_origin, ip)}


@router.post("/dat-cho/{ma_dat_cho}/duong-dan-thanh-toan")
def tao_link_thanh_toan_dat_cho(ma_dat_cho: str, body: TaoLinkThanhToanRequest,
                                nguoi_dung: NhanVienQuayVe, request: Request):
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "127.0.0.1")).split(",")[0].strip()
    return {"duong_dan_thanh_toan": service.tao_link_thanh_toan_dat_cho(
        nguoi_dung, ma_dat_cho, body.frontend_origin, ip)}


@router.post("/xac-nhan-vnpay-sandbox")
def xac_nhan_vnpay_sandbox(body: XacNhanKetQuaVnpayQuayRequest, nguoi_dung: NhanVienQuayVe):
    return service.xac_nhan_vnpay_sandbox(nguoi_dung, body.tham_so)


@router.post("/dat-cho/{ma_dat_cho}/huy")
def huy_dat_cho(ma_dat_cho: str, nguoi_dung: NhanVienQuayVe, body: HuyGiuChoRequest | None = None):
    return service.huy_dat_cho(nguoi_dung, ma_dat_cho, [str(x) for x in body.ve_ids] if body and body.ve_ids else None)


@router.get("/ve/{ve_id}/diem-co-the-doi")
def diem_co_the_doi(ve_id: UUID, nguoi_dung: NhanVienQuayVe):
    return service.diem_co_the_doi(nguoi_dung, ve_id)


@router.post("/ve/{ve_id}/doi-diem")
def doi_diem_ve(ve_id: UUID, body: DoiDiemVeRequest, nguoi_dung: NhanVienQuayVe):
    return service.doi_diem_ve(nguoi_dung, ve_id, body.diem_don_id, body.diem_tra_id)


@router.get("/ve/{ve_id}/lich-su-doi-diem")
def lich_su_doi_diem(ve_id: UUID, nguoi_dung: NhanVienQuayVe):
    return service.lich_su_doi_diem(nguoi_dung, ve_id)


@router.post("/ve/{ve_id}/huy-hoan-tien")
def huy_ve_hoan_tien(ve_id: UUID, body: HuyVeRequest, nguoi_dung: NhanVienQuayVe):
    return service.huy_ve_hoan_tien(nguoi_dung, str(ve_id), body.ly_do)


@router.get("/hoan-tien")
def tra_cuu_hoan_tien(
    nguoi_dung: NhanVienQuayVe,
    ma_dat_cho: str | None = Query(None, max_length=32),
    sdt: str | None = Query(None, min_length=10, max_length=16),
):
    return service.tra_cuu_hoan_tien(nguoi_dung, ma_dat_cho, sdt)


@router.get("/ve/{ve_id}/in")
def du_lieu_in_ve(ve_id: UUID, nguoi_dung: NhanVienQuayVe):
    from app.utils.loi import GiaTriLoi, KhongTimThay
    vp = service.lay_van_phong(nguoi_dung)
    from app.repositories import quay_ve_repository as repo
    ve = repo.ve_va_chuyen(str(ve_id), str(vp["id"]))
    if not ve:
        raise KhongTimThay("Không tìm thấy vé thuộc văn phòng này")
    da_thu_tien = ve["trang_thai"] in ("da_thanh_toan", "da_len_xe", "da_xuong_xe") or (ve["trang_thai"] == "khong_den" and ve.get("gio_thanh_toan"))
    if not da_thu_tien:
        raise GiaTriLoi("Chỉ được in vé đã thanh toán")
    return ve
