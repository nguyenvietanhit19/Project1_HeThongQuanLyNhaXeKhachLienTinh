"""Xử lý sự cố GIỮA ĐƯỜNG — UC-19 (chốt 30/11/2026, sửa 07/12/2026; NGHIEP_VU.md mục 7, mục 8.2 điểm 7, mục 8.6 điểm 4).

Nguyên tắc đã chốt với Vanh:
- Phụ xe CHỈ báo sự cố khi xe không tự đi tiếp được (cần điều độ viên); sự cố nhỏ sửa được tại chỗ thì không báo, có thể "Báo trễ".
- Khi báo, phụ xe nhập "xe dừng từ lúc" (mặc định lúc báo) — mốc tính 2 tiếng.
- LỖI NHÀ XE: xe dừng đủ 2 tiếng → khách (đang trên xe hoặc đang chờ ở điểm sau) được HỦY vé nhận hoàn 100% — phụ xe thao tác tại chỗ
  (hoặc quầy). Chưa đủ 2 tiếng, khách muốn xuống là quyền của họ nhưng KHÔNG hoàn. Khách chờ tiếp thì không hoàn gì (bỏ hoàn 3 tiếng).
- KHÁCH QUAN: không hoàn; khách tự xuống là quyền của họ. Không thể đi tiếp → điều độ viên "Hủy chuyến, quay về": hoàn 100% vé chưa tới
  nơi ngay; xe chạy ngược lộ trình trả khách về đúng điểm đã lên, trả hàng gửi về đúng văn phòng gửi; phụ xe xác nhận quay về xong.
- Xe thay giữa đường: hệ thống KHÔNG chặn khác loại xe (điều độ viên tự quyết, giao diện cảnh báo); xe hỏng tự chuyển "bảo trì";
  xe thay nhận chuyến đang sự cố + các chuyến chưa chạy của xe hỏng. Khách, hàng gửi và phụ xe chuyển sang xe mới (đơn vẫn thuộc chuyến).
Mọi thao tác ghi diễn biến (su_kien_chuyen) và báo những người liên quan; lỗi gửi thông báo chỉ ghi log.
"""

import datetime
import logging

from app.config import VNPAY_CHE_DO
from app.middleware.auth_middleware import NguoiDungHienTai
from app.repositories import dieu_do_repository as dieu_do_repo
from app.repositories import lich_su_hoan_tien_repository as hoan_tien_repo
from app.repositories import su_co_giua_duong_repository as repo
from app.repositories import su_kien_chuyen_repository as su_kien_repo
from app.repositories import ve_repository as ve_repo
from app.services import nhat_ky_dieu_do_service as nhat_ky
from app.services import thong_bao_khach_service as thong_bao
from app.services import vnpay_service
from app.utils.loi import GiaTriLoi, KhongTimThay

logger = logging.getLogger(__name__)

SO_GIO_DUOC_HUY_HOAN = 2  # lỗi nhà xe: xe dừng từ ngần này giờ trở lên thì khách được hủy vé nhận hoàn 100%
LOAI_SU_CO = {"loi_nha_xe": "lỗi nhà xe", "loi_khach_quan": "lỗi khách quan"}
DUONG_DAN_DIEU_HANH = "/nhan-vien/dieu-do/dieu-hanh.html"
DUONG_DAN_PHU_XE = "/nhan-vien/phu-xe/chuyen-dang-chay.html"
SO_PHUT_TRE_TOI_THIEU, SO_PHUT_TRE_TOI_DA = 5, 720


def _bay_gio() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _gio(thoi_diem: datetime.datetime) -> str:
    from app.services.dieu_do_service import _gio_vn
    return _gio_vn(thoi_diem)


def _tien(so) -> str:
    return f"{int(so):,}".replace(",", ".") + "đ"


def _ten(c: dict) -> str:
    return f"Chuyến {c['ma']} ({_gio(c['gio_khoi_hanh'])})"


# ---------------------------------------------------------------- thông báo
def _ghi(chuyen_ids, loai: str, noi_dung: str, nguoi_id: str | None, chi_tiet: dict | None = None) -> None:
    """Diễn biến của chuyến + nhật ký điều độ (chỉ ghi khi người làm là điều độ viên — nhat_ky_dieu_do_repository.ghi tự lọc)."""
    try:
        su_kien_repo.ghi([str(x) for x in chuyen_ids], loai, noi_dung, nguoi_id)
    except Exception:  # noqa: BLE001
        logger.exception("Không ghi được diễn biến %s", loai)
    nhat_ky.ghi_an_toan(nguoi_id, loai, chuyen_ids, noi_dung, chi_tiet)


def _bao_khach(chuyen_id: str, noi_dung: str) -> None:
    try:
        for k in ve_repo.tim_khach_hang_dang_hoat_dong_theo_chuyen(str(chuyen_id)):
            thong_bao.gui(k["khach_hang_id"], noi_dung)
    except Exception:  # noqa: BLE001
        logger.exception("Không báo được khách chuyến %s", chuyen_id)


def _bao_phu_xe(xe_ids, chuyen_id: str, noi_dung: str) -> None:
    """Phụ xe thuộc biên chế các xe (phụ xe đi theo khách nên luôn gồm xe gốc của chuyến)."""
    try:
        nguoi = {n for x in {str(i) for i in xe_ids if i} for n in su_kien_repo.id_tai_khoan_phu_xe_cua_xe(x)}
        for n in sorted(nguoi):
            thong_bao.gui(n, noi_dung, duong_dan=f"{DUONG_DAN_PHU_XE}?chuyen_id={chuyen_id}")
    except Exception:  # noqa: BLE001
        logger.exception("Không báo được phụ xe chuyến %s", chuyen_id)


def _bao_dieu_do(c: dict, noi_dung: str) -> None:
    from app.services.dieu_do_service import nguoi_nhan_thong_bao_cua_tuyen
    try:
        for n in nguoi_nhan_thong_bao_cua_tuyen(str(c["tuyen_id"])):
            thong_bao.gui(n, noi_dung, duong_dan=f"{DUONG_DAN_DIEU_HANH}?chuyen={c['id']}")
    except Exception:  # noqa: BLE001
        logger.exception("Không báo được điều độ viên chuyến %s", c["id"])


def _thu_hoan_vnpay(ds: list[dict], nguoi_id: str) -> int:
    """Vé trả qua VNPay (sandbox) thì thử hoàn ngay như UC-41 ở quầy; không được thì để kế toán (UC-22). Trả số vé đã hoàn tự động."""
    so = 0
    for v in ds:
        if not (v.get("phuong_thuc_thanh_toan") == "chuyen_khoan" and v.get("ma_tham_chieu_vnpay") and v.get("ma_giao_dich_cong_thanh_toan")
                and vnpay_service.la_giao_dich_cua_ve(v["ma_tham_chieu_vnpay"]) and VNPAY_CHE_DO == "sandbox"):
            continue
        try:
            kq = vnpay_service.hoan_tien_toan_phan(v["ma_tham_chieu_vnpay"], int(v["gia"]), v["ma_giao_dich_cong_thanh_toan"], str(nguoi_id))
            if kq and kq.get("vnp_ResponseCode") == "00" and kq.get("vnp_TransactionStatus") == "00":
                hoan_tien_repo.cap_nhat_da_hoan_tu_dong(str(v["hoan_tien_id"]), str(kq.get("vnp_TransactionNo", "")))
                v["da_hoan_vnpay"] = True  # để nhật ký điều độ ghi vé nào đã hoàn ngay
                so += 1
        except Exception:  # noqa: BLE001
            logger.exception("Hoàn VNPay vé %s lỗi — để kế toán xử lý", v.get("ma_ve"))
    return so


# ---------------------------------------------------------------- chung
def gio_dung(c: dict) -> datetime.datetime | None:
    """Mốc xe dừng của sự cố: giờ phụ xe nhập; chuyến báo trước khi có cột này thì lấy giờ ghi diễn biến báo sự cố gần nhất."""
    if c.get("gio_bat_dau_su_co"):
        return c["gio_bat_dau_su_co"]
    ds = [d for d in su_kien_repo.theo_chuyen(str(c["id"])) if d["loai"] == "bao_su_co"]
    return ds[-1]["thoi_gian"] if ds else None


def du_gio_hoan(c: dict, bay_gio: datetime.datetime | None = None) -> bool:
    """Lỗi nhà xe và xe đã dừng đủ 2 tiếng → khách được hủy vé nhận hoàn 100%."""
    moc = c.get("gio_bat_dau_su_co")
    return bool(moc) and c.get("loai_su_co") == "loi_nha_xe" and (bay_gio or _bay_gio()) - moc >= datetime.timedelta(hours=SO_GIO_DUOC_HUY_HOAN)


def dang_quay_ve(c: dict) -> bool:
    """Chuyến đã hủy vì sự cố khách quan, xe đang chạy ngược lộ trình trả khách / hàng (chưa xác nhận quay về xong)."""
    return c.get("trang_thai") == "da_huy" and bool(c.get("quay_ve_tu_luc")) and not c.get("quay_ve_xong_luc")


def _chuyen_su_co(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    from app.services.dieu_do_service import _chuyen_trong_pham_vi
    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    if c["trang_thai"] != "gap_su_co":
        raise GiaTriLoi("Chuyến không còn ở trạng thái gặp sự cố")
    return c


def _cho_chay_tiep(c: dict, nguoi_id: str, ai: str) -> str:
    if not repo.cho_chay_tiep(str(c["id"])):
        raise GiaTriLoi("Chuyến không còn ở trạng thái gặp sự cố, vui lòng tải lại")
    xe = c.get("bien_so_xe_thuc_te") or c.get("bien_so_xe") or ""
    _ghi([c["id"]], "cho_chay_tiep", f"Cho chạy tiếp{f' bằng xe {xe}' if xe else ''} ({ai})", nguoi_id)
    _bao_khach(c["id"], f"{_ten(c)} đã khắc phục xong sự cố và tiếp tục hành trình.")
    return xe


# ---------------------------------------------------------------- phụ xe
def phu_xe_cho_chay_tiep(chuyen_id: str, nguoi_dung_id: str) -> None:
    """Phụ xe ở hiện trường: đường thông lại / xe sửa được / xe thay đã tới → chạy tiếp; điều độ viên được báo."""
    from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
    from app.repositories import dieu_do_repository
    goc = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if goc["trang_thai"] != "gap_su_co":
        raise GiaTriLoi("Chuyến không ở trạng thái gặp sự cố")
    c = dieu_do_repository.lay_chuyen(chuyen_id) or goc
    _cho_chay_tiep(c, nguoi_dung_id, "phụ xe xác nhận")
    _bao_dieu_do(c, f"{_ten(c)}: phụ xe xác nhận xe đã chạy tiếp sau sự cố.")


def bao_tre(chuyen_id: str, so_phut: int, ghi_chu: str | None, nguoi_dung_id: str) -> None:
    """Sự cố nhỏ tự xử lý được (không báo sự cố): báo khách + điều độ viên xe trễ khoảng bao lâu. Không đổi trạng thái chuyến."""
    from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
    if not (SO_PHUT_TRE_TOI_THIEU <= int(so_phut) <= SO_PHUT_TRE_TOI_DA):
        raise GiaTriLoi(f"Số phút trễ từ {SO_PHUT_TRE_TOI_THIEU} đến {SO_PHUT_TRE_TOI_DA}")
    c = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if c["trang_thai"] != "dang_chay":
        raise GiaTriLoi("Chỉ báo trễ được khi chuyến đang chạy")
    ghi_chu = (ghi_chu or "").strip()[:200]
    cau = f"dự kiến trễ khoảng {so_phut} phút" + (f" ({ghi_chu})" if ghi_chu else "")
    _ghi([chuyen_id], "bao_tre", f"Báo trễ: {cau}", nguoi_dung_id)
    _bao_khach(chuyen_id, f"{_ten(c)} {cau}. Mong quý khách thông cảm.")
    _bao_dieu_do(c, f"{_ten(c)}: phụ xe báo {cau}.")


def phu_xe_bao_tinh_hinh(chuyen_id: str, noi_dung: str, nguoi_dung_id: str) -> None:
    """Đang gặp sự cố: phụ xe gửi thêm tin từ hiện trường cho điều độ viên (ghi diễn biến). Không đổi trạng thái."""
    from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
    noi_dung = (noi_dung or "").strip()[:300]
    if not noi_dung:
        raise GiaTriLoi("Nhập nội dung tình hình")
    c = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if c["trang_thai"] != "gap_su_co":
        raise GiaTriLoi("Chuyến không ở trạng thái gặp sự cố")
    _ghi([chuyen_id], "phu_xe_bao_tinh_hinh", noi_dung, nguoi_dung_id)
    _bao_dieu_do(c, f"{_ten(c)} — phụ xe báo tình hình: {noi_dung}")


# ---------------------------------------------------------------- điều độ viên
def cho_chay_tiep(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    _cho_chay_tiep(c, nguoi_dung.id, "điều độ viên")
    _bao_phu_xe([c["xe_id"]], chuyen_id, f"Điều độ viên — {_ten(c)}: cho xe chạy tiếp.")
    return {"thong_bao": f"Chuyến {c['ma']} đã chạy tiếp; phụ xe và khách đã được báo."}


def doi_nguyen_nhan(nguoi_dung: NguoiDungHienTai, chuyen_id: str, loai_su_co: str) -> dict:
    if loai_su_co not in LOAI_SU_CO:
        raise GiaTriLoi("Nguyên nhân sự cố không hợp lệ")
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    if c["loai_su_co"] == loai_su_co:
        raise GiaTriLoi(f"Sự cố đã là {LOAI_SU_CO[loai_su_co]}")
    if repo.so_ve_da_hoan_vi_su_co(chuyen_id):
        raise GiaTriLoi("Đã có khách được hủy vé hoàn tiền vì sự cố này — không đổi nguyên nhân được nữa")
    if not repo.doi_nguyen_nhan(chuyen_id, loai_su_co):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    nd = f"Đổi nguyên nhân sự cố: {LOAI_SU_CO.get(c['loai_su_co'], 'chưa rõ')} → {LOAI_SU_CO[loai_su_co]}"
    _ghi([chuyen_id], "doi_nguyen_nhan", nd, nguoi_dung.id)
    _bao_phu_xe([c["xe_id"]], chuyen_id, f"Điều độ viên — {_ten(c)}: {nd}.")
    return {"thong_bao": nd}


def cap_nhat_tinh_hinh(nguoi_dung: NguoiDungHienTai, chuyen_id: str, noi_dung: str, du_kien_chay_lai: datetime.datetime | None) -> dict:
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    noi_dung = (noi_dung or "").strip()[:300]
    if not noi_dung and not du_kien_chay_lai:
        raise GiaTriLoi("Nhập tình hình hoặc giờ dự kiến chạy lại")
    cau = noi_dung + (f"{'. ' if noi_dung else ''}Dự kiến chạy lại lúc {_gio(du_kien_chay_lai)}" if du_kien_chay_lai else "")
    _ghi([chuyen_id], "cap_nhat_tinh_hinh", cau, nguoi_dung.id)
    _bao_khach(chuyen_id, f"{_ten(c)} đang xử lý sự cố: {cau}.")
    _bao_phu_xe([c["xe_id"]], chuyen_id, f"Điều độ viên — {_ten(c)}: {cau}.")
    return {"thong_bao": "Đã gửi tình hình cho khách và phụ xe."}


def _chuyen_se_nhan(c: dict) -> tuple[str, list[dict]]:
    """(xe hỏng, các chuyến chưa chạy của xe hỏng sẽ chuyển sang xe thay)."""
    xe_hong = str(c["xe_thuc_te_id"] or c["xe_id"])
    return xe_hong, repo.chuyen_chua_chay_cua_xe(xe_hong, str(c["id"]))


def _danh_gia_xe_thay(c: dict, ds_xe: list[dict], tuong_lai: list[dict], xe_hong: str) -> list[dict]:
    """Mỗi xe: chặn (`ly_do`) nếu không hoạt động / đang ở chuyến khác / trùng lịch với chuyến sắp nhận; CẢNH BÁO (không chặn) nếu khác
    loại xe hoặc chưa đủ nhân sự. Khung chiếm xe của chuyến đang sự cố: từ bây giờ tới giờ kết thúc dự kiến + thời gian đã dừng."""
    from app.services.dieu_do_service import KHOANG_NGHI_TOI_THIEU_PHUT
    from app.utils import bien_che
    bay_gio = _bay_gio()
    nghi = datetime.timedelta(minutes=KHOANG_NGHI_TOI_THIEU_PHUT)
    dung = bay_gio - (c.get("gio_bat_dau_su_co") or bay_gio)
    khung = [(bay_gio, max(c["gio_ket_thuc"] or bay_gio, bay_gio) + dung, c["ma"])]
    khung += [(t["gio_khoi_hanh"] - nghi, t["gio_ket_thuc"] + nghi, t["ma"]) for t in tuong_lai]
    nhan_ids = {str(c["id"]), *(str(t["id"]) for t in tuong_lai)}
    lich = {}
    for l in repo.lich_cac_xe([x["id"] for x in ds_xe], bay_gio):
        if str(l["id"]) not in nhan_ids:
            lich.setdefault(str(l["xe_chay_id"]), []).append(l)
    vi_tri = repo.vi_tri_cac_xe([x["id"] for x in ds_xe if str(x["id"]) != xe_hong], bay_gio, str(c["tuyen_id"]))
    ket_qua = []
    for x in ds_xe:
        if str(x["id"]) == xe_hong:
            continue
        nhan = []  # mỗi xe có thể mang nhiều trạng thái cùng lúc: (mã, nội dung, chặn?)
        if x["trang_thai"] != "hoat_dong":
            nhan.append(("khong_hoat_dong", "Xe không ở trạng thái hoạt động", True))
        for l in lich.get(str(x["id"]), []):
            if l["trang_thai"] in ("dang_chay", "gap_su_co"):
                nhan.append(("dang_o_chuyen_khac", f"Đang ở chuyến {l['ma']} ({'gặp sự cố' if l['trang_thai'] == 'gap_su_co' else 'đang chạy'})", True))
            elif any(l["gio_khoi_hanh"] < den and l["gio_ket_thuc"] > tu for tu, den, _ in khung):
                nhan.append(("trung_lich", f"Trùng lịch với chuyến {l['ma']} ({_gio(l['gio_khoi_hanh'])})", True))
        vt = vi_tri.get(str(x["id"]))
        if vt and not vt["tren_tuyen"]:
            nhan.append(("xa_tuyen", f"Xe đang ở {vt['ten_diem']} ({vt['ten_khu_vuc']}), không nằm trên tuyến {c.get('ten_tuyen') or c['ma']} — không tới nơi kịp", True))
        if x.get("tuyen_id") and str(x["tuyen_id"]) != str(c["tuyen_id"]):
            nhan.append(("tuyen_co_dinh", f"Xe cố định tuyến khác ({x.get('ma_tuyen_co_dinh') or ''})", False))
        if str(x["loai_xe_id"]) != str(c["loai_xe_id"]):
            nhan.append(("khac_loai", f"Khác loại xe: {x['ten_loai_xe']} (chuyến dùng {c['ten_loai_xe']}) — sơ đồ ghế có thể không khớp", False))
        if not bien_che.du_nhan_su(x["so_tai_xe_hieu_luc"], x["so_phu_xe_hieu_luc"]):
            nhan.append(("thieu_nhan_su", f"Xe {bien_che.mo_ta_thieu(x['so_tai_xe_hieu_luc'], x['so_phu_xe_hieu_luc'])}", False))
        ly_do = [nd for _, nd, chan in nhan if chan]
        ket_qua.append({
            "xe_id": x["id"], "bien_so": x["bien_so"], "ten_loai_xe": x["ten_loai_xe"], "so_ghe": x["so_ghe"],
            "dung_loai": str(x["loai_xe_id"]) == str(c["loai_xe_id"]), "ten_diem_goc": x.get("ten_diem_goc"),
            "xe_du_phong": not x.get("tuyen_id"),
            "vi_tri": {k: vt.get(k) for k in ("ten_diem", "ten_khu_vuc", "dia_chi", "tren_tuyen")} if vt else None,
            "hop_le": not ly_do, "ly_do": ly_do, "canh_bao": [nd for _, nd, chan in nhan if not chan],
            "trang_thai": [{"ma": m, "noi_dung": nd, "chan": chan} for m, nd, chan in nhan],
        })
    return sorted(ket_qua, key=lambda x: (not x["hop_le"], not x["dung_loai"], len(x["canh_bao"]), x["bien_so"]))


def _chua_dieu_xe_thay(c: dict, xe_thay_hong: bool = False) -> None:
    """Mỗi sự cố chỉ điều xe thay 1 lần: đã điều thì chờ xe tới rồi "Cho chạy tiếp" (điều thêm sẽ coi nhầm xe thay là xe hỏng) — trừ khi
    xe thay đang tới lại HỎNG trên đường (`xe_thay_hong`, chốt 13/12/2026): khi đó xe hỏng là chính xe thay đó, điều xe khác như lần đầu."""
    if xe_thay_hong:
        if not c.get("gio_dieu_xe_thay"):
            raise GiaTriLoi("Chuyến chưa điều xe thay nào đang tới")
        return
    if c.get("gio_dieu_xe_thay"):
        xe = c.get("bien_so_xe_thuc_te") or c.get("bien_so_xe") or ""
        raise GiaTriLoi(f"Đã điều xe {xe} tới thay lúc {_gio(c['gio_dieu_xe_thay'])} — chờ xe tới rồi bấm \"Cho chạy tiếp\"")


def danh_sach_xe_thay(nguoi_dung: NguoiDungHienTai, chuyen_id: str, xe_thay_hong: bool = False) -> dict:
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    _chua_dieu_xe_thay(c, xe_thay_hong)
    xe_hong, tuong_lai = _chuyen_se_nhan(c)
    return {
        "xe_hong": {"xe_id": xe_hong, "bien_so": c["bien_so_xe_thuc_te"] or c["bien_so_xe"]},
        "chuyen_se_nhan": [{"ma": t["ma"], "gio_khoi_hanh": t["gio_khoi_hanh"]} for t in tuong_lai],
        "cac_xe": _danh_gia_xe_thay(c, dieu_do_repo.danh_sach_xe_de_chon(), tuong_lai, xe_hong),
    }


def thay_xe_giua_duong(nguoi_dung: NguoiDungHienTai, chuyen_id: str, xe_id: str, ly_do: str | None = None, xe_thay_hong: bool = False) -> dict:
    """Điều xe `xe_id` tới thay xe đang chạy chuyến gặp sự cố (xe gốc, hoặc xe đang chạy thay — chốt 13/12/2026 xe hỏng luôn là xe ĐANG
    chạy). `xe_thay_hong`: xe thay đã điều tới lại hỏng trên đường → xe đó chuyển bảo trì, điều xe khác. Xe mới nhận luôn mọi chuyến chưa
    chạy của xe hỏng (phải rảnh cho tất cả)."""
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    _chua_dieu_xe_thay(c, xe_thay_hong)
    xe_hong, tuong_lai = _chuyen_se_nhan(c)
    if str(xe_id) == xe_hong:
        raise GiaTriLoi("Đây chính là xe đang gặp sự cố")
    ds_xe = [x for x in dieu_do_repo.danh_sach_xe_de_chon() if str(x["id"]) in (str(xe_id), xe_hong)]
    xe = next((x for x in ds_xe if str(x["id"]) == str(xe_id)), None)
    if xe is None:
        raise KhongTimThay("Không tìm thấy xe")

    def kiem_tra() -> None:  # đọc lại trong giao dịch đã khóa xe + chuyến
        danh_gia = _danh_gia_xe_thay(c, ds_xe, tuong_lai, xe_hong)
        x = next(d for d in danh_gia if str(d["xe_id"]) == str(xe_id))
        if not x["hop_le"]:
            raise GiaTriLoi(f"Không điều xe {xe['bien_so']} được: " + "; ".join(x["ly_do"]))

    repo.thay_xe_giua_duong(str(chuyen_id), str(xe_id), xe_hong, [str(t["id"]) for t in tuong_lai], kiem_tra, xe_thay_hong=xe_thay_hong)
    bien_hong = c["bien_so_xe_thuc_te"] or c["bien_so_xe"]
    ly_do = (ly_do or "").strip()[:200]
    khac_loai = str(xe["loai_xe_id"]) != str(c["loai_xe_id"])
    nd = ((f"Xe thay {bien_hong} đang tới thì gặp sự cố trên đường (xe {bien_hong} chuyển bảo trì) — điều xe {xe['bien_so']} tới thay"
           if xe_thay_hong else f"Điều xe {xe['bien_so']} tới thay xe {bien_hong} (xe {bien_hong} chuyển bảo trì)")
          + (f"; xe thay khác loại ({xe['ten_loai_xe']})" if khac_loai else "") + (f". Lý do: {ly_do}" if ly_do else ""))
    _ghi([chuyen_id], "xe_thay_giua_duong", nd, nguoi_dung.id)
    for t in tuong_lai:
        # chuyến của xe khác mà xe hỏng đang chạy thay: nói rõ xe gốc, để lịch sử chuyến đọc lại không nhầm
        nd_t = (f"Xe {xe['bien_so']} chạy thay xe gốc {t['bien_so_xe']} (thay xe chạy thay {bien_hong} bị hỏng ở chuyến {c['ma']})"
                if str(t["xe_id"]) != xe_hong else f"Xe {xe['bien_so']} chạy thay xe {bien_hong} (xe hỏng ở chuyến {c['ma']})")
        _ghi([t["id"]], "xe_chay_thay", nd_t, nguoi_dung.id)
    _bao_khach(chuyen_id, f"{_ten(c)}: xe {bien_hong} đang tới thay gặp sự cố trên đường, nhà xe đã điều xe {xe['bien_so']} tới thay." if xe_thay_hong
               else f"{_ten(c)}: nhà xe đã điều xe {xe['bien_so']} tới thay, quý khách và hành lý sẽ chuyển sang xe mới.")
    for t in tuong_lai:
        _bao_khach(t["id"], f"Chuyến {t['ma']} ({_gio(t['gio_khoi_hanh'])}) đổi sang xe biển số {xe['bien_so']}.")
    _bao_phu_xe([c["xe_id"], xe_hong, xe_id], chuyen_id,
                f"Điều độ viên — {_ten(c)}: xe {xe['bien_so']} đang tới thay xe {bien_hong}. Chuyển khách và hàng sang xe mới, tới nơi thì bấm \"Chạy tiếp\".")
    return {"thong_bao": f"Đã điều xe {xe['bien_so']} tới thay; xe {bien_hong} chuyển bảo trì"
                         + (f"; {len(tuong_lai)} chuyến sau của xe hỏng cũng chuyển sang xe {xe['bien_so']}" if tuong_lai else "") + "."}


def huy_chuyen_quay_ve(nguoi_dung: NguoiDungHienTai, chuyen_id: str, ly_do: str) -> dict:
    """Sự cố khách quan không thể đi tiếp: hủy chuyến, hoàn 100% vé chưa tới nơi ngay, xe quay về theo lộ trình trả khách / hàng."""
    c = _chuyen_su_co(nguoi_dung, chuyen_id)
    if c["loai_su_co"] != "loi_khach_quan":
        raise GiaTriLoi("Chỉ hủy chuyến quay về khi sự cố do khách quan — lỗi nhà xe phải điều xe thay thế")
    ly_do = (ly_do or "").strip()[:300]
    if not ly_do:
        raise GiaTriLoi("Vui lòng ghi lý do không thể tiếp tục chuyến")
    anh = repo.anh_chup_truoc_khi_huy(chuyen_id)
    hoan, so_ve_huy, so_tren_xe = repo.huy_chuyen_quay_ve(chuyen_id)
    so_vnpay = _thu_hoan_vnpay(hoan, nguoi_dung.id)
    tom_tat = (f"hoàn 100% cho {len(hoan)} vé chưa tới nơi; {so_ve_huy} vé chưa lên xe bị hủy"
               + (f"; {so_tren_xe} khách trên xe được chở về đúng điểm đã lên" if so_tren_xe else ""))
    _ghi([chuyen_id], "huy_chuyen_quay_ve", f"Hủy chuyến, xe quay về: {ly_do}. {tom_tat[0].upper() + tom_tat[1:]}", nguoi_dung.id,
         nhat_ky.anh_chup_huy(anh, hoan, ly_do, "huy_chuyen_quay_ve"))
    for v in hoan:
        if v.get("khach_hang_id"):
            thong_bao.gui(v["khach_hang_id"], f"{_ten(c)} không thể tiếp tục do {ly_do} và đã bị hủy. Vé {v['ma_ve']} được hoàn 100% "
                          f"({_tien(v['gia'])}). Quý khách đang trên xe sẽ được đưa về đúng điểm đã lên.")
    _bao_phu_xe([c["xe_id"], c.get("xe_thuc_te_id")], chuyen_id,
                f"Điều độ viên — {_ten(c)}: HỦY CHUYẾN ({ly_do}). Cho xe quay về theo lộ trình, trả khách về đúng điểm đã lên, "
                "trả hàng gửi về văn phòng gửi, xong thì bấm \"Đã quay về xong\".")
    bao_cac_vai_tro_khi_huy(c, nguoi_dung.id, True, ly_do, anh, hoan, so_vnpay)
    return {"thong_bao": f"Đã hủy chuyến {c['ma']}; {tom_tat}"
                         + (f"; {so_vnpay}/{len(hoan)} vé hoàn ngay qua VNPay, còn lại kế toán xử lý" if hoan else "") + "."}


# ---------------------------------------------------------------- báo các vai trò khi hủy chuyến (12/12/2026, Vanh chọn)
DUONG_DAN_QUAN_LY_CHUYEN = "/nhan-vien/quan-ly/chuyen.html"
DUONG_DAN_QUAY_VE = "/nhan-vien/quay-ve/index.html"
DUONG_DAN_GUI_HANG = "/nhan-vien/gui-hang/index.html"
SO_KHACH_LIET_KE_TOI_DA = 30  # thông báo cho quầy liệt kê tối đa ngần này khách vãng lai, còn lại ghi "và N khách khác"


def _gui_an_toan(nguoi_nhan_ids, noi_dung: str, duong_dan: str | None = None) -> None:
    for n in sorted({str(x) for x in nguoi_nhan_ids if x}):
        try:
            thong_bao.gui(n, noi_dung, duong_dan=duong_dan)
        except Exception:  # noqa: BLE001
            logger.exception("Không gửi được thông báo hủy chuyến tới %s", n)


def _dong_khach(v: dict) -> str:
    tinh = "đã trả tiền — hoàn 100%" if v["trang_thai"] in ("da_thanh_toan", "da_len_xe") else "giữ chỗ chưa trả — vé đã hủy"
    return f"{v.get('ho_ten') or 'Khách'} – {v.get('so_dien_thoai') or 'không có SĐT'} – ghế {v['so_ghe']} – vé {v.get('ma_ve') or '?'} ({tinh})"


def bao_cac_vai_tro_khi_huy(c: dict, nguoi_huy_id: str, quay_ve: bool, ly_do: str, anh: dict, hoan: list[dict], so_vnpay: int) -> None:
    """Ngoài khách có tài khoản và phụ xe (đã báo riêng), báo thêm:
    - nhân viên QUẦY VÉ ở từng điểm đón có khách: chuyến hủy + danh sách khách vãng lai (không tài khoản, không nhận được thông báo) để gọi;
      điểm đón không có quầy thì báo quầy của văn phòng đã thu tiền vé; không có ai thì ghi vào thông báo cho quản lý;
    - QUẢN LÝ: tóm tắt (lý do, người hủy, vé hoàn + tổng tiền, hàng); - KẾ TOÁN: các vé chưa hoàn tự động được, chờ chuyển khoản;
    - NHÂN VIÊN GỬI HÀNG VĂN PHÒNG NHẬN của đơn đang trên xe: đơn sẽ không tới; hủy giữa đường thì báo cả văn phòng gửi (hàng được chở về);
    - ĐIỀU ĐỘ VIÊN KHÁC cùng phụ trách tuyến: chuyến đã bị hủy (tránh xử lý trùng). Lỗi gửi chỉ ghi log, không làm hỏng thao tác hủy."""
    from app.repositories import nguoi_dung_repository as nguoi_dung_repo
    from app.services.dieu_do_service import nguoi_nhan_thong_bao_cua_tuyen
    try:
        ten_chuyen = _ten(c)
        kieu = "hủy giữa đường, xe quay về theo lộ trình" if quay_ve else "hủy trước giờ chạy"
        nguoi_huy = (nguoi_dung_repo.tim_theo_id(nguoi_huy_id) or {}).get("ho_ten", "điều độ viên")
        dau = f"{ten_chuyen} đã bị HỦY ({kieu}) do {ly_do}."

        # 1) Quầy vé theo điểm đón
        ve = anh.get("ve") or []
        theo_diem: dict[str, list[dict]] = {}
        for v in ve:
            theo_diem.setdefault(str(v["diem_don_id"]), []).append(v)
        quay = repo.nhan_vien_theo_vai_tro_tai_diem("nhan_vien_quay_ve", list(theo_diem) + [str(v["van_phong_thu_id"]) for v in ve if v.get("van_phong_thu_id")])
        chua_ai_goi: list[dict] = []
        for diem_id, ds in theo_diem.items():
            vang_lai = [v for v in ds if not v.get("khach_hang_id")]
            nguoi_nhan = quay.get(diem_id) or sorted({n for v in ds if v.get("van_phong_thu_id") for n in quay.get(str(v["van_phong_thu_id"]), [])})
            if not nguoi_nhan:
                chua_ai_goi.extend(vang_lai)
                continue
            phan_goi = ("Khách KHÔNG có tài khoản (không nhận được thông báo) — cần gọi báo: "
                        + "; ".join(_dong_khach(v) for v in vang_lai[:SO_KHACH_LIET_KE_TOI_DA])
                        + (f"; và {len(vang_lai) - SO_KHACH_LIET_KE_TOI_DA} khách khác" if len(vang_lai) > SO_KHACH_LIET_KE_TOI_DA else "") + "."
                        ) if vang_lai else "Khách đều có tài khoản và đã được báo trên ứng dụng."
            _gui_an_toan(nguoi_nhan, f"{dau} Điểm đón {ds[0]['ten_diem_don']}: {len(ds)} vé. {phan_goi}", DUONG_DAN_QUAY_VE)

        # 2) Quản lý
        tong_hoan = sum(int(v.get("gia") or 0) for v in hoan)
        so_giu_cho = sum(1 for v in ve if v["trang_thai"] == "giu_cho")
        don = anh.get("don") or []
        tom = [f"người hủy: {nguoi_huy}",
               f"hoàn 100% cho {len(hoan)} vé, tổng {_tien(tong_hoan)}" + (f" ({so_vnpay} vé hoàn ngay qua VNPay, {len(hoan) - so_vnpay} vé chờ kế toán)" if hoan else "") if hoan else "không có vé đã trả tiền",
               f"hủy {so_giu_cho} vé giữ chỗ" if so_giu_cho else "",
               (f"{len(don)} đơn hàng đang trên xe " + ("được chở về văn phòng gửi" if quay_ve else "trả về văn phòng gửi")) if don else ""]
        nd_ql = f"{dau} " + "; ".join(t for t in tom if t) + "."
        if chua_ai_goi:
            nd_ql += (" Chưa có quầy vé nào phụ trách gọi các khách không có tài khoản sau: "
                      + "; ".join(_dong_khach(v) for v in chua_ai_goi[:SO_KHACH_LIET_KE_TOI_DA]) + ".")
        _gui_an_toan(nguoi_dung_repo.danh_sach_id_theo_vai_tro("quan_ly", chi_dang_hoat_dong=True), nd_ql, DUONG_DAN_QUAN_LY_CHUYEN)

        # 3) Kế toán: vé chưa hoàn tự động được
        cho_ke_toan = len(hoan) - so_vnpay
        if cho_ke_toan > 0:
            tien_cho = sum(int(v.get("gia") or 0) for v in hoan)
            _gui_an_toan(nguoi_dung_repo.danh_sach_id_theo_vai_tro("ke_toan", chi_dang_hoat_dong=True),
                         f"{ten_chuyen} bị hủy do bất khả kháng ({ly_do}): {cho_ke_toan} vé chờ hoàn tiền thủ công"
                         f"{'' if so_vnpay else f', tổng {_tien(tien_cho)}'} — lý do hoàn: bất khả kháng không hoàn thành chuyến.",
                         "/nhan-vien/ke-toan/hoan-tien.html")

        # 4) Gửi hàng: văn phòng NHẬN (đơn sẽ không tới); hủy giữa đường thì cả văn phòng GỬI (hàng được chở về)
        if don:
            gui_hang = repo.nhan_vien_theo_vai_tro_tai_diem(
                "nhan_vien_gui_hang", list({str(d["diem_nhan_id"]) for d in don} | ({str(d["diem_gui_id"]) for d in don} if quay_ve else set())))
            for diem_id in {str(d["diem_nhan_id"]) for d in don}:
                ma = ", ".join(d["ma_van_don"] for d in don if str(d["diem_nhan_id"]) == diem_id)
                _gui_an_toan(gui_hang.get(diem_id, []), f"{dau} Đơn {ma} gửi tới văn phòng sẽ KHÔNG tới — hàng trả về văn phòng gửi chờ chuyến sau. "
                             "Nếu đã hẹn người nhận thì gọi báo lại.", DUONG_DAN_GUI_HANG)
            if quay_ve:
                for diem_id in {str(d["diem_gui_id"]) for d in don}:
                    ma = ", ".join(d["ma_van_don"] for d in don if str(d["diem_gui_id"]) == diem_id)
                    _gui_an_toan(gui_hang.get(diem_id, []), f"{dau} Đơn {ma} đang trên xe sẽ được phụ xe chở về trả lại văn phòng — "
                                 "nhận lại hàng, đơn về \"chờ xếp xe\" để đi chuyến sau.", DUONG_DAN_GUI_HANG)

        # 5) Điều độ viên khác cùng phụ trách tuyến
        khac = [n for n in nguoi_nhan_thong_bao_cua_tuyen(str(c["tuyen_id"])) if str(n) != str(nguoi_huy_id)]
        _gui_an_toan(khac, f"{ten_chuyen} đã bị hủy ({kieu}) do {ly_do} — người hủy: {nguoi_huy}.", f"{DUONG_DAN_DIEU_HANH}?chuyen={c['id']}")
    except Exception:  # noqa: BLE001
        logger.exception("Lỗi khi báo các vai trò về việc hủy chuyến %s", c.get("id"))


def huy_truoc_gio_chay(nguoi_dung: NguoiDungHienTai, chuyen_id: str, ly_do: str) -> dict:
    """Hủy chuyến CHƯA KHỞI HÀNH do bất khả kháng (VD thiên tai chặn đường, chốt 12/12/2026): chỉ điều độ viên, bắt buộc lý do.
    Hoàn 100% vé đã trả tiền, hủy vé giữ chỗ, đơn đã chất lên xe trả về "chờ xếp xe" ở văn phòng gửi. Báo khách, phụ xe, văn phòng gửi.
    Không tự hủy dây chuyền các chuyến khác — chuyến nào không chạy được thì điều độ viên hủy từng chuyến."""
    from app.services.dieu_do_service import _chuyen_trong_pham_vi
    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    if c["trang_thai"] != "chua_khoi_hanh":
        raise GiaTriLoi("Chỉ hủy được chuyến chưa khởi hành — chuyến đã chạy mà gặp sự cố thì dùng \"Hủy chuyến, xe quay về\"")
    ly_do = (ly_do or "").strip()[:300]
    if not ly_do:
        raise GiaTriLoi("Vui lòng ghi lý do hủy chuyến (VD: sạt lở đèo, đường không đi được)")
    try:
        khach_truoc = {str(k["khach_hang_id"]) for k in ve_repo.tim_khach_hang_dang_hoat_dong_theo_chuyen(chuyen_id)}
    except Exception:  # noqa: BLE001
        logger.exception("Không lấy được khách của chuyến %s", chuyen_id)
        khach_truoc = set()
    anh = repo.anh_chup_truoc_khi_huy(chuyen_id)
    hoan, so_giu_cho, don_tra_ve = repo.huy_truoc_gio_chay(chuyen_id, ly_do, nguoi_dung.id)
    so_vnpay = _thu_hoan_vnpay(hoan, nguoi_dung.id)
    phan = [f"hoàn 100% cho {len(hoan)} vé đã trả tiền" if hoan else "", f"hủy {so_giu_cho} vé giữ chỗ chưa trả tiền" if so_giu_cho else "",
            f"{len(don_tra_ve)} đơn hàng đã chất lên xe trả về văn phòng gửi chờ chuyến sau" if don_tra_ve else ""]
    tom_tat = "; ".join(p for p in phan if p) or "chuyến chưa có vé hay hàng nào"
    _ghi([chuyen_id], "huy_truoc_gio_chay", f"Hủy chuyến trước giờ chạy do bất khả kháng: {ly_do}. {tom_tat[0].upper() + tom_tat[1:]}",
         nguoi_dung.id, nhat_ky.anh_chup_huy(anh, hoan, ly_do, "huy_truoc_gio_chay"))

    da_bao = set()
    for v in hoan:
        if v.get("khach_hang_id"):
            da_bao.add(str(v["khach_hang_id"]))
            thong_bao.gui(v["khach_hang_id"], f"{_ten(c)} bị hủy do {ly_do}. Vé {v['ma_ve']} được hoàn 100% ({_tien(v['gia'])}). "
                          "Mong quý khách thông cảm.")
    for kh in khach_truoc - da_bao:
        try:
            thong_bao.gui(kh, f"{_ten(c)} bị hủy do {ly_do}. Vé giữ chỗ của quý khách trên chuyến này đã được hủy (chưa thanh toán nên không phát sinh tiền).")
        except Exception:  # noqa: BLE001
            logger.exception("Không báo được khách %s", kh)
    _bao_phu_xe([c["xe_id"], c.get("xe_thuc_te_id")], chuyen_id,
                f"Điều độ viên — {_ten(c)}: HỦY CHUYẾN trước giờ chạy ({ly_do}). Không xuất phát"
                + (f"; dỡ {len(don_tra_ve)} đơn hàng đã chất trả lại văn phòng gửi." if don_tra_ve else "."))
    if don_tra_ve:
        from app.repositories import don_hang_repository as don_hang_repo
        for diem_id in {str(d["diem_gui_id"]) for d in don_tra_ve}:
            ma = ", ".join(d["ma_van_don"] for d in don_tra_ve if str(d["diem_gui_id"]) == diem_id)
            try:
                for nv in don_hang_repo.danh_sach_nhan_vien_gui_hang_tai_diem(diem_id):
                    thong_bao.gui(nv, f"{_ten(c)} bị hủy do {ly_do}. Đơn {ma} trả về kho văn phòng (chờ xếp xe chuyến sau) — nhận lại hàng từ phụ xe.")
            except Exception:  # noqa: BLE001
                logger.exception("Không báo được văn phòng gửi %s", diem_id)
    bao_cac_vai_tro_khi_huy(c, nguoi_dung.id, False, ly_do, anh, hoan, so_vnpay)
    return {"thong_bao": f"Đã hủy chuyến {c['ma']}; {tom_tat}"
                         + (f"; {so_vnpay}/{len(hoan)} vé hoàn ngay qua VNPay, còn lại kế toán xử lý" if hoan else "") + "."}


# ---------------------------------------------------------------- phụ xe: khách xuống / hủy nhận hoàn khi đang sự cố
def _chuyen_su_co_cua_phu_xe(chuyen_id: str, nguoi_dung_id: str) -> dict:
    from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
    c = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if c["trang_thai"] != "gap_su_co":
        raise GiaTriLoi("Chuyến không ở trạng thái gặp sự cố")
    return c


def _chuyen_day_du(c: dict) -> dict:
    """Bản ghi chuyến có mã / tuyến / giờ để soạn thông báo."""
    return dieu_do_repo.lay_chuyen(str(c["id"])) or c


def phu_xe_khach_xuong_giua_duong(chuyen_id: str, ve_id: str, nguoi_dung_id: str) -> dict:
    """Khách tự xuống khi xe đang dừng vì sự cố — quyền của khách, KHÔNG hoàn tiền. Lỗi nhà xe đã đủ 2 tiếng thì khách được hủy nhận
    hoàn 100% nên không cho ghi "xuống không hoàn" (tránh thiệt cho khách) — dùng "Khách hủy, hoàn 100%"."""
    c = _chuyen_su_co_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if du_gio_hoan(c):
        raise GiaTriLoi(f"Xe đã dừng đủ {SO_GIO_DUOC_HUY_HOAN} tiếng do lỗi nhà xe — khách được hủy vé nhận hoàn 100%, "
                        "hãy dùng \"Khách hủy, hoàn 100%\"")
    v = repo.khach_xuong_giua_duong(chuyen_id, ve_id)
    if v is None:
        raise GiaTriLoi("Khách không còn ở trên xe, vui lòng tải lại")
    _ghi([chuyen_id], "khach_xuong_giua_duong", f"Khách vé {v['ma_ve']} (ghế {v['so_ghe']}) tự xuống giữa đường khi xe dừng vì sự cố — không hoàn tiền",
         nguoi_dung_id)
    return {"thong_bao": f"Đã ghi nhận khách ghế {v['so_ghe']} xuống giữa đường (không hoàn tiền)."}


def phu_xe_huy_ve_hoan_tien(chuyen_id: str, ve_id: str, nguoi_dung_id: str) -> dict:
    """Lỗi nhà xe, xe dừng đủ 2 tiếng: khách (đang trên xe hoặc đang chờ ở điểm sau) không muốn chờ → phụ xe hủy vé tại chỗ, hoàn 100%."""
    c = _chuyen_su_co_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if c.get("loai_su_co") != "loi_nha_xe":
        raise GiaTriLoi("Sự cố khách quan không hoàn tiền — khách muốn xuống thì ghi \"Khách xuống giữa đường\"")
    if not du_gio_hoan(c):
        raise GiaTriLoi(f"Chưa đủ {SO_GIO_DUOC_HUY_HOAN} tiếng kể từ lúc xe dừng — khách chưa được hủy nhận hoàn")
    v = repo.huy_ve_hoan_tien_su_co(chuyen_id, ve_id, SO_GIO_DUOC_HUY_HOAN)
    so_vnpay = _thu_hoan_vnpay([v], nguoi_dung_id)
    _ghi([chuyen_id], "khach_huy_hoan_tien",
         f"Khách vé {v['ma_ve']} (ghế {v['so_ghe']}) hủy vé vì xe dừng quá {SO_GIO_DUOC_HUY_HOAN} tiếng — hoàn 100% ({_tien(v['gia'])})", nguoi_dung_id)
    cd = _chuyen_day_du(c)
    if v.get("khach_hang_id"):
        thong_bao.gui(v["khach_hang_id"], f"{_ten(cd)}: vé {v['ma_ve']} đã được hủy theo yêu cầu, nhà xe hoàn 100% ({_tien(v['gia'])}).")
    _bao_dieu_do(cd, f"{_ten(cd)}: khách ghế {v['so_ghe']} hủy vé nhận hoàn 100% (xe dừng quá {SO_GIO_DUOC_HUY_HOAN} tiếng).")
    return {"thong_bao": f"Đã hủy vé ghế {v['so_ghe']}, hoàn 100% {_tien(v['gia'])}"
                         + (" — đã hoàn ngay qua VNPay." if so_vnpay else " — kế toán sẽ hoàn cho khách.")}


# ---------------------------------------------------------------- phụ xe: quay về sau khi hủy chuyến
def _chuyen_quay_ve_cua_phu_xe(chuyen_id: str, nguoi_dung_id: str) -> dict:
    from app.services.chuyen_xe_service import lay_chuyen_cua_phu_xe
    c = lay_chuyen_cua_phu_xe(chuyen_id, nguoi_dung_id)
    if not dang_quay_ve(c):
        raise GiaTriLoi("Chuyến không ở trạng thái đang quay về")
    return c


def phu_xe_tra_khach_quay_ve(chuyen_id: str, ve_id: str, nguoi_dung_id: str) -> dict:
    _chuyen_quay_ve_cua_phu_xe(chuyen_id, nguoi_dung_id)
    v = repo.tra_khach_quay_ve(chuyen_id, ve_id)
    if v is None:
        raise GiaTriLoi("Khách không còn ở trên xe, vui lòng tải lại")
    _ghi([chuyen_id], "tra_khach_quay_ve", f"Trả khách vé {v['ma_ve']} (ghế {v['so_ghe']}) khi xe quay về", nguoi_dung_id)
    return {"thong_bao": f"Đã trả khách ghế {v['so_ghe']}."}


def phu_xe_tra_hang_quay_ve(chuyen_id: str, don_hang_id: str, nguoi_dung_id: str) -> dict:
    _chuyen_quay_ve_cua_phu_xe(chuyen_id, nguoi_dung_id)
    ma = repo.tra_hang_quay_ve(chuyen_id, don_hang_id, nguoi_dung_id)
    if ma is None:
        raise GiaTriLoi("Đơn không còn ở trên xe, vui lòng tải lại")
    _ghi([chuyen_id], "tra_hang_quay_ve", f"Trả đơn {ma} về văn phòng gửi khi xe quay về", nguoi_dung_id)
    return {"thong_bao": f"Đã trả đơn {ma} về văn phòng gửi."}


def phu_xe_quay_ve_xong(chuyen_id: str, nguoi_dung_id: str) -> dict:
    c = _chuyen_quay_ve_cua_phu_xe(chuyen_id, nguoi_dung_id)
    xong, so_khach, so_don = repo.quay_ve_xong(chuyen_id)
    if not xong:
        con = ", ".join(x for x in (f"{so_khach} khách" if so_khach else "", f"{so_don} đơn hàng" if so_don else "") if x)
        raise GiaTriLoi(f"Còn {con} trên xe — trả hết rồi mới xác nhận quay về xong")
    _ghi([chuyen_id], "quay_ve_xong", "Phụ xe xác nhận đã quay về xong, trả hết khách và hàng", nguoi_dung_id)
    cd = _chuyen_day_du(c)
    _bao_dieu_do(cd, f"{_ten(cd)} (đã hủy): phụ xe xác nhận đã quay về xong, trả hết khách và hàng.")
    return {"thong_bao": "Đã xác nhận quay về xong."}
