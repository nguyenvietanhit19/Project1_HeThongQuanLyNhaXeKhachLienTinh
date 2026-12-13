"""Điều độ viên gán xe theo CHU TRÌNH (chuyến đi + chuyến về cùng `chu_trinh_id`) — UC-44, DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md.

Phạm vi: chu trình thuộc điều độ viên được `quan_ly` phân công phụ trách TUYẾN đó (bảng dieu_do_vien_tuyen); nhánh "quản lý = mọi tuyến" bên dưới không còn dùng tới vì routes/dieu_do.py chỉ cho `dieu_do_vien` (chốt 29/11/2026: quản lý giám sát, không gán xe thay — dùng "Nhắc điều độ viên phụ trách" ở chuyen_service).
Gán xe cho chu trình thì cả hai chuyến nhận cùng xe trong 1 giao dịch. Cửa sổ làm việc mặc định 3 ngày tới.
Kiểm tra mọi quy tắc (loại xe, trạng thái xe, tuyến cố định, trùng lịch, đúng vị trí, chuyến kế tiếp) nằm ở `danh_gia_xe` —
dùng chung cho danh sách xe gợi ý (hiện mọi lý do) và lúc gán thật (chặn nếu còn lý do nào).
"""

import datetime
import logging
from zoneinfo import ZoneInfo

from app.middleware.auth_middleware import NguoiDungHienTai
from app.repositories import dia_diem_repository as dia_diem_repo
from app.repositories import dieu_do_repository as repo
from app.repositories import nguoi_dung_repository as nguoi_dung_repo
from app.repositories import nhan_su_van_hanh_repository as nhan_su_repo
from app.repositories import phan_cong_dieu_do_repository as phan_cong_repo
from app.repositories import su_kien_chuyen_repository as su_kien_repo
from app.repositories import ve_repository as ve_repo
from app.repositories import xe_repository as xe_repo
from app.services import nhat_ky_dieu_do_service as nhat_ky
from app.services import su_co_giua_duong_service
from app.services import thong_bao_khach_service as thong_bao
from app.services import xe_ve_goc_service
from app.services.lich_chay_service import KHOANG_NGHI_TOI_THIEU_PHUT
from app.utils import bien_che
from app.utils.loi import CamTruyCap, GiaTriLoi, KhongTimThay

logger = logging.getLogger(__name__)
MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")
DUONG_DAN_GAN_XE = "/nhan-vien/dieu-do/gan-xe.html"
NGUONG_NHAC_CHUA_GAN_XE_GIO = 48  # NGHIEP_VU.md mục 3.5: chuyến còn ≤48 tiếng mà chưa gán xe thì nhắc
NGUONG_KHAN_CHUA_GAN_XE_GIO = 6  # còn ≤6 tiếng: mức khẩn (nhắc thêm một lần nữa, hiện đỏ)
CUA_SO_MAC_DINH_NGAY = 3  # tạm thời: điều độ viên làm việc với chu trình khởi hành trong 3 ngày tới
CUA_SO_TOI_DA_NGAY = 7


def _bay_gio() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _gio_vn(thoi_diem: datetime.datetime) -> str:
    return thoi_diem.astimezone(MUI_GIO_VN).strftime("%H:%M %d/%m")


def _pham_vi_tuyen(nguoi_dung: NguoiDungHienTai) -> list[str] | None:
    """None = mọi tuyến (quản lý thay điều độ viên); điều độ viên = các tuyến được phân công (có thể rỗng: chưa được phân công thì
    không thấy chu trình nào, giao diện nhắc liên hệ quản lý)."""
    if nguoi_dung.vai_tro == "quan_ly":
        return None
    return [str(t["id"]) for t in phan_cong_repo.danh_sach_tuyen_cua_dieu_do_vien(nguoi_dung.id)]


def _kiem_tra_thuoc_pham_vi(chuyen: list[dict], tuyen_ids: list[str] | None) -> None:
    if tuyen_ids is not None and str(chuyen[0]["tuyen_id"]) not in tuyen_ids:
        raise CamTruyCap(f"Chu trình này thuộc tuyến {chuyen[0]['ten_tuyen']}, bạn chưa được phân công phụ trách tuyến này")


def danh_sach_tuyen_phu_trach(nguoi_dung: NguoiDungHienTai) -> list[dict]:
    """Tuyến người gọi làm việc được (id, ma, ten): điều độ viên = tuyến được phân công; quản lý = mọi tuyến."""
    if nguoi_dung.vai_tro == "quan_ly":
        return [{"id": t["id"], "ma": t["ma"], "ten": t["ten"]} for t in dia_diem_repo.danh_sach_tuyen()]
    return phan_cong_repo.danh_sach_tuyen_cua_dieu_do_vien(nguoi_dung.id)


def con_lai_dang_chu(khoang: datetime.timedelta) -> str:
    """Thời gian còn lại dạng dễ đọc: từ 1 ngày trở lên tính theo ngày ("1 ngày 13 giờ", "2 ngày"), dưới 1 ngày theo giờ phút
    ("17 giờ 21 phút", "6 giờ", "45 phút") — không để số giờ lớn như "37 giờ"."""
    phut = max(int(khoang.total_seconds() // 60), 0)
    gio, le = divmod(phut, 60)
    ngay, gio = divmod(gio, 24)
    if ngay:
        return f"{ngay} ngày" + (f" {gio} giờ" if gio else "")
    if gio:
        return f"{gio} giờ" + (f" {le:02d} phút" if le else "")
    return f"{le} phút"


def duong_dan_chu_trinh(chu_trinh_id) -> str:
    """Đường dẫn của thông báo: mở trang Gán xe và nhảy tới đúng thẻ chu trình (không có chu trình thì chỉ mở trang)."""
    return f"{DUONG_DAN_GAN_XE}?chu_trinh={chu_trinh_id}" if chu_trinh_id else DUONG_DAN_GAN_XE


def can_chu_y_chu_trinh(chuyen: list[dict], bay_gio: datetime.datetime, nhan_su_xe: dict[str, tuple[int, int]] | None = None) -> list[dict]:
    """Những việc điều độ viên cần xử lý ở 1 chu trình (`chuyen` đã sắp theo giờ), mỗi việc {ma, muc_do, noi_dung, ma_chuyen, gio_khoi_hanh}
    (chuyến liên quan và giờ khởi hành của nó — giao diện tự tính "còn bao lâu"), nặng nhất trước.
    `nhan_su_xe`: {xe_id: (số tài xế, số phụ xe) đang hoạt động}; có thì thêm việc "xe thiếu nhân sự" cho xe đang chạy chuyến (xe thay nếu có).
    Chỉ xét chuyến còn `chua_khoi_hanh`. Mức độ: khan (làm ngay) > canh_bao > thong_tin. Hàm thuần, không đụng DB."""
    ket_qua: list[dict] = []
    da_co: set[str] = set()
    # Chuyến chạy thay sớm nhất của chu trình — "Trả về xe gốc" xét vị trí xe gốc ở chuyến này
    dau_thay = next((c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh" and c["xe_thuc_te_id"]), None)

    for c in chuyen:
        if c["trang_thai"] != "chua_khoi_hanh":
            continue

        def them(ma: str, muc_do: str, noi_dung: str, c=c) -> None:
            if ma not in da_co:  # mỗi loại việc chỉ nêu 1 lần cho cả chu trình (chuyến sớm nhất gặp trước)
                da_co.add(ma)
                ket_qua.append({"ma": ma, "muc_do": muc_do, "noi_dung": noi_dung, "ma_chuyen": c["ma"], "gio_khoi_hanh": c["gio_khoi_hanh"]})

        if not c["xe_id"]:
            if c["dang_hoan"]:
                them("dang_hoan", "khan", f"Chuyến {c['ma']} đang hoãn: đã quá giờ khởi hành mà chưa có xe — gán xe ngay")
            else:
                con = c["gio_khoi_hanh"] - bay_gio
                if con <= datetime.timedelta(hours=NGUONG_NHAC_CHUA_GAN_XE_GIO):
                    khan = con <= datetime.timedelta(hours=NGUONG_KHAN_CHUA_GAN_XE_GIO)
                    them("chua_gan_sap_toi", "khan" if khan else "canh_bao", f"Chưa gán xe cho chuyến {c['ma']}")
            continue
        if c["xe_thuc_te_id"]:
            if c["trang_thai_xe_thuc_te"] != "hoat_dong":
                them("xe_hong", "khan", f"Xe chạy thay {c['bien_so_xe_thuc_te']} không còn hoạt động — cần thay xe khác")
            elif c is dau_thay and xe_goc_tra_ve_duoc(c):
                them("xe_goc_san_sang", "canh_bao", f"Xe gốc {c['bien_so_xe']} đã sửa xong, đang ở {c.get('ten_diem_goc_xe') or 'văn phòng gốc'} — "
                     f"trả chu trình về xe gốc để giải phóng xe {c['bien_so_xe_thuc_te']}")
        elif c["trang_thai_xe"] != "hoat_dong":
            them("xe_hong", "khan", f"Xe {c['bien_so_xe']} đang không hoạt động (bảo trì) — cần thay xe cho chu trình")
        if nhan_su_xe is not None:
            xe_chay = str(c["xe_thuc_te_id"] or c["xe_id"])
            tai_xe, phu_xe = nhan_su_xe.get(xe_chay, (0, 0))
            if not bien_che.du_nhan_su(tai_xe, phu_xe):
                bien_so = c["bien_so_xe_thuc_te"] if c["xe_thuc_te_id"] else c["bien_so_xe"]
                them("xe_thieu_nhan_su", "canh_bao", f"Xe {bien_so} đang {bien_che.mo_ta_thieu(tai_xe, phu_xe)} — báo quản lý bổ sung biên chế hoặc đổi xe")
        if xe_da_quay_ve_sai_diem(c):
            them("xe_quay_ve_sai_diem", "khan", noi_dung_xe_quay_ve(c))
        elif c.get("ma_chuyen_su_co_cua_xe"):
            them("xe_dang_su_co", "khan", f"Xe còn đang gặp sự cố ở chuyến {c['ma_chuyen_su_co_cua_xe']} — chuyến {c['ma']} chưa xuất phát được, cần xe chạy thay")
        elif c["co_canh_bao_xung_dot_vi_tri"]:
            them("canh_bao_vi_tri", "canh_bao", f"Chuyến trước của xe gặp sự cố, xe có thể không kịp tới điểm xuất phát của chuyến {c['ma']} — kiểm tra lại")
    thu_tu = {"khan": 0, "canh_bao": 1, "thong_tin": 2}
    return sorted(ket_qua, key=lambda v: thu_tu[v["muc_do"]])


def xe_goc_tra_ve_duoc(c: dict) -> bool:
    """Nhắc "xe gốc đã sửa xong" (13/12/2026): xe gốc đã được quản lý bật Hoạt động lại (có mốc có mặt ở văn phòng gốc — mốc bị xóa khi xe bị
    thay) và chuyến chạy thay đầu tiên của chu trình xuất phát đúng văn phòng gốc đó, sau mốc ấy. Chu trình xuất phát nơi khác thì không
    nhắc (xe gốc không có mặt ở đó)."""
    moc = c.get("co_mat_o_goc_tu_xe")
    return (c.get("trang_thai_xe") == "hoat_dong" and bool(moc) and str(c.get("diem_goc_xe_id")) == str(c.get("diem_di_id"))
            and c["gio_khoi_hanh"] >= moc)


def xe_da_quay_ve_sai_diem(c: dict) -> bool:
    """Chuyến chưa chạy mà chuyến ngay trước của cùng xe đã bị hủy giữa đường cho xe quay về, và điểm xe quay về KHÁC điểm xuất phát
    của chuyến này (VD hủy chuyến xuôi Hà Nội → Bắc Hà vì sạt lở, xe về lại Hà Nội, không thể chạy chuyến ngược từ Bắc Hà) — 12/12/2026."""
    return (c.get("trang_thai") == "chua_khoi_hanh" and bool(c.get("ma_chuyen_quay_ve_truoc"))
            and str(c.get("diem_quay_ve_id")) != str(c.get("diem_di_id")))


def noi_dung_xe_quay_ve(c: dict) -> str:
    bien_so = c.get("bien_so_xe_thuc_te") or c.get("bien_so_xe") or ""
    return (f"Xe {bien_so} đã quay về {c.get('ten_diem_quay_ve')} sau khi hủy chuyến {c['ma_chuyen_quay_ve_truoc']} — không chạy được "
            f"chuyến {c['ma']} từ {c.get('ten_diem_di')}: đổi xe, báo hoãn hoặc hủy chuyến")


def _dung_chu_trinh(chuyen: list[dict], bay_gio: datetime.datetime | None = None, nhan_su_xe: dict[str, tuple[int, int]] | None = None) -> dict:
    """Gom các chuyến của 1 chu trình (đã sắp theo giờ) thành dòng hiển thị."""
    dau = chuyen[0]
    so_co_xe = sum(1 for c in chuyen if c["xe_id"])
    return {
        "chu_trinh_id": dau["chu_trinh_id"],
        "tuyen_id": dau["tuyen_id"],
        "ma_tuyen": dau["ma_tuyen"],
        "ten_tuyen": dau["ten_tuyen"],
        "loai_xe_id": dau["loai_xe_id"],
        "ten_loai_xe": dau["ten_loai_xe"],
        "trang_thai_gan": "da_gan" if so_co_xe == len(chuyen) else ("mot_phan" if so_co_xe else "chua_gan"),
        "can_chu_y": can_chu_y_chu_trinh(chuyen, bay_gio or _bay_gio(), nhan_su_xe),
        "cac_chuyen": chuyen,
    }


def danh_sach_chu_trinh(nguoi_dung: NguoiDungHienTai, so_ngay: int = CUA_SO_MAC_DINH_NGAY) -> list[dict]:
    """Chu trình có chuyến đầu khởi hành trong `so_ngay` ngày tới (kể từ bây giờ) thuộc phạm vi người gọi, theo giờ khởi hành."""
    if not 1 <= so_ngay <= CUA_SO_TOI_DA_NGAY:
        raise GiaTriLoi(f"Cửa sổ làm việc phải từ 1 đến {CUA_SO_TOI_DA_NGAY} ngày")
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    bay_gio = _bay_gio()
    theo_chu_trinh: dict = {}
    for c in repo.danh_sach_chuyen_trong_cua_so(bay_gio, bay_gio + datetime.timedelta(days=so_ngay), tuyen_ids):
        theo_chu_trinh.setdefault(str(c["chu_trinh_id"]), []).append(c)
    xe_ids = {str(c["xe_thuc_te_id"] or c["xe_id"]) for ds in theo_chu_trinh.values() for c in ds if c["xe_thuc_te_id"] or c["xe_id"]}
    nhan_su_xe = nhan_su_repo.dem_hieu_luc_theo_xe(sorted(xe_ids))
    return [_dung_chu_trinh(cac_chuyen, bay_gio, nhan_su_xe) for cac_chuyen in theo_chu_trinh.values()]


def _khung_chu_trinh(chuyen_xet: list[dict]) -> tuple:
    """(tu_khung, den_khung, moc_truoc): cả chu trình chiếm xe từ chuyến đầu khởi hành đến chuyến cuối kết thúc, cộng khoảng
    nghỉ tối thiểu ở hai đầu; moc_truoc là giờ chuyến đầu khởi hành (xe phải đang ở điểm xuất phát từ lúc này)."""
    nghi = datetime.timedelta(minutes=KHOANG_NGHI_TOI_THIEU_PHUT)
    dau = chuyen_xet[0]["gio_khoi_hanh"]
    cuoi = max(c["gio_ket_thuc"] for c in chuyen_xet)
    return dau - nghi, cuoi + nghi, dau


def danh_gia_xe_chi_tiet(chuyen_xet: list[dict], xe: dict, lich: dict) -> list[dict]:
    """Mọi lý do xe này KHÔNG gán được cho chu trình, mỗi lý do kèm mã (`ma`) để giao diện gom nhóm/tô màu:
    khong_hoat_dong, thieu_nhan_su, khac_loai, tuyen_co_dinh, trung_lich, sai_vi_tri, hong_chuyen_ke_tiep. Rỗng = gán được.
    Xe chưa đủ nhân sự (2 tài xế + ≥1 phụ xe đang hoạt động, app/utils/bien_che.py) KHÔNG gán được chuyến — kể cả xe dự phòng.
    `chuyen_xet`: các chuyến cần gán, theo giờ; `lich`: kết quả repo._lich_xe của xe. Hàm thuần, không đụng DB."""
    ket_qua: list[dict] = []

    def them(ma: str, noi_dung: str) -> None:
        ket_qua.append({"ma": ma, "noi_dung": noi_dung})

    dau, cuoi = chuyen_xet[0], chuyen_xet[-1]
    if xe["trang_thai"] != "hoat_dong":
        them("khong_hoat_dong", "Xe không ở trạng thái hoạt động")
    if not bien_che.du_nhan_su(xe["so_tai_xe_hieu_luc"], xe["so_phu_xe_hieu_luc"]):
        them(
            "thieu_nhan_su",
            f"Xe chưa đủ nhân sự ({bien_che.mo_ta_thieu(xe['so_tai_xe_hieu_luc'], xe['so_phu_xe_hieu_luc'])}) — nhờ quản lý bổ sung biên chế",
        )
    if str(xe["loai_xe_id"]) != str(dau["loai_xe_id"]):
        them("khac_loai", f"Khác loại xe (chuyến cam kết {dau['ten_loai_xe']})")
    if xe["tuyen_id"] and str(xe["tuyen_id"]) != str(dau["tuyen_id"]):
        them("tuyen_co_dinh", f"Xe chỉ chạy cố định một tuyến khác, không chạy tuyến {dau['ten_tuyen']}")

    for c in lich["trong_khoang"]:
        them(
            "trung_lich",
            f"Trùng lịch với chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])} – {_gio_vn(c['gio_ket_thuc'])}); "
            f"hai chuyến liên tiếp cần cách nhau tối thiểu {KHOANG_NGHI_TOI_THIEU_PHUT} phút",
        )

    vi_tri = vi_tri_xe(dau, xe, lich)
    if not vi_tri["dung_diem_xuat_phat"]:
        if vi_tri["nguon"] == "dang_ve_goc":
            them(
                "sai_vi_tri",
                f"Xe đang chạy về văn phòng gốc {vi_tri['ten_diem']}, tới khoảng {_gio_vn(vi_tri['tu_luc'])} — chưa có mặt ở "
                f"{dau['ten_diem_di']} lúc {_gio_vn(dau['gio_khoi_hanh'])} chuyến {dau['ma']} xuất phát",
            )
        else:
            nguon = {"sau_chuyen": f"sau chuyến {vi_tri['chuyen_ma']}", "ve_goc": "văn phòng gốc — xe đã về sau sửa chữa / thôi chạy thay"}.get(
                vi_tri["nguon"], "điểm gốc của xe")
            them(
                "sai_vi_tri",
                f"Lúc {_gio_vn(dau['gio_khoi_hanh'])} xe sẽ ở {vi_tri['ten_diem']} ({nguon}), không phải {dau['ten_diem_di']} "
                f"nơi chuyến {dau['ma']} xuất phát",
            )

    if lich["sau"] and str(lich["sau"]["diem_di_id"]) != str(cuoi["diem_den_id"]):
        them(
            "hong_chuyen_ke_tiep",
            f"Sau chu trình này xe sẽ ở {cuoi['ten_diem_den']}, nhưng chuyến {lich['sau']['ma']} của xe lúc "
            f"{_gio_vn(lich['sau']['gio_khoi_hanh'])} lại xuất phát từ {lich['sau']['ten_diem_di']}",
        )
    return ket_qua


# Lý do CHỈ CẢNH BÁO, không chặn gán: khác loại xe (chốt 30/11/2026 — điều độ viên tự quyết, cần linh động; giao diện hỏi lại trước khi gán)
MA_CANH_BAO = {"khac_loai"}


def danh_gia_xe(chuyen_xet: list[dict], xe: dict, lich: dict) -> list[str]:
    """Các lý do CHẶN gán (rỗng = gán được) — bỏ qua lý do chỉ cảnh báo (MA_CANH_BAO)."""
    return [ly_do["noi_dung"] for ly_do in danh_gia_xe_chi_tiet(chuyen_xet, xe, lich) if ly_do["ma"] not in MA_CANH_BAO]


def vi_tri_xe(chuyen_dau: dict, xe: dict, lich: dict) -> dict:
    """Vị trí DỰ KIẾN của xe lúc chuyến đầu của chu trình khởi hành, suy ra từ lịch (không phải GPS): điểm đến của chuyến gần nhất
    đã gán cho xe và kết thúc trước giờ đó, chưa có thì điểm gốc của xe (NGHIEP_VU.md mục 3.3). `dung_diem_xuat_phat` = trùng điểm
    xuất phát của chuyến đầu.
    Mốc `co_mat_o_goc_tu` (chốt 13/12/2026: xe sửa xong / thôi chạy thay thì về văn phòng gốc) mới hơn chuyến gần nhất ⇒ xe ở văn phòng gốc
    (`ve_goc`); mốc còn sau giờ chuyến đầu khởi hành ⇒ xe đang chạy về, chưa có mặt (`dang_ve_goc`, luôn sai vị trí)."""
    moc_goc = xe.get("co_mat_o_goc_tu")
    if moc_goc and (not lich["truoc"] or lich["truoc"]["gio_ket_thuc"] <= moc_goc):
        dang_ve = moc_goc > chuyen_dau["gio_khoi_hanh"]
        return {
            "diem_id": xe["diem_goc_id"],
            "ten_diem": xe["ten_diem_goc"],
            "nguon": "dang_ve_goc" if dang_ve else "ve_goc",
            "chuyen_ma": None,
            "tu_luc": moc_goc,
            "dung_diem_xuat_phat": not dang_ve and str(xe["diem_goc_id"]) == str(chuyen_dau["diem_di_id"]),
        }
    if lich["truoc"]:
        truoc = lich["truoc"]
        diem_id, ten_diem = truoc["diem_den_id"], truoc["ten_diem_den"]
        nguon, chuyen_ma, tu_luc = "sau_chuyen", truoc["ma"], truoc["gio_ket_thuc"]
    else:
        diem_id, ten_diem = xe["diem_goc_id"], xe["ten_diem_goc"]
        nguon, chuyen_ma, tu_luc = "diem_goc", None, None
    return {
        "diem_id": diem_id,
        "ten_diem": ten_diem,
        "nguon": nguon,
        "chuyen_ma": chuyen_ma,
        "tu_luc": tu_luc,
        "dung_diem_xuat_phat": str(diem_id) == str(chuyen_dau["diem_di_id"]),
    }


def _chuyen_can_gan(chuyen: list[dict]) -> list[dict]:
    """Các chuyến còn gán được của chu trình (chưa khởi hành); báo lỗi nếu không còn chuyến nào."""
    chuyen_xet = [c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh"]
    if not chuyen_xet:
        raise GiaTriLoi("Chu trình này đã khởi hành hoặc đã hủy hết, không gán xe được nữa")
    return chuyen_xet


def _tom_tat_loai_xe(id_, ma: str, ten: str, so_ghe: int, so_tang: int) -> dict:
    return {"id": id_, "ma": ma, "ten": ten, "so_ghe": so_ghe, "so_tang": so_tang}


def _chuyen_can_thay_xe(chuyen: list[dict]) -> list[dict]:
    """Các chuyến của chu trình mà xe chạy thay (UC-20) áp dụng: còn chưa khởi hành VÀ đã có xe gốc. Báo lỗi nếu không có chuyến nào."""
    chuyen_xet = [c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh" and c["xe_id"]]
    if not chuyen_xet:
        raise GiaTriLoi("Chu trình chưa có xe gốc hoặc đã khởi hành hết — không có chuyến nào để thay xe (chưa có xe thì dùng Gán xe)")
    return chuyen_xet


def danh_sach_xe_cho_chu_trinh(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str, che_do: str = "gan") -> list[dict]:
    """MỌI xe còn dùng (kể cả xe không phù hợp) kèm loại xe, vị trí dự kiến lúc khởi hành, chuyến kế tiếp, chuyến đang chiếm lịch và mọi
    lý do nếu không gán được (`ma_ly_do` song song `ly_do`). Xe gán được xếp trước, rồi xe ít lý do nhất.
    `che_do` = "gan" (gán/đổi xe gốc) hoặc "thay" (chọn xe chạy thay khi xe gốc hỏng, UC-20: xe gốc không nằm trong danh sách, và
    `dang_gan` đánh dấu xe đang chạy thay)."""
    if che_do not in ("gan", "thay"):
        raise GiaTriLoi("Chế độ chọn xe không hợp lệ")
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    chuyen = repo.lay_chu_trinh(chu_trinh_id)
    if not chuyen:
        raise KhongTimThay("Không tìm thấy chu trình")
    _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
    chuyen_xet = _chuyen_can_gan(chuyen) if che_do == "gan" else _chuyen_can_thay_xe(chuyen)
    dau = chuyen_xet[0]

    tu_khung, den_khung, moc_truoc = _khung_chu_trinh(chuyen_xet)
    ds_xe = repo.danh_sach_xe_de_chon()
    if che_do == "thay":
        xe_goc = {str(c["xe_id"]) for c in chuyen_xet}
        ds_xe = [x for x in ds_xe if str(x["id"]) not in xe_goc]
        xe_hien_tai = {str(c["xe_thuc_te_id"]) for c in chuyen_xet if c["xe_thuc_te_id"]}
    else:
        xe_hien_tai = {str(c["xe_id"]) for c in chuyen_xet if c["xe_id"]}
    lich_theo_xe = repo.lich_cac_xe([x["id"] for x in ds_xe], tu_khung, den_khung, moc_truoc, [str(c["id"]) for c in chuyen])
    ket_qua = []
    vi_tri_theo_xe = {str(xe["id"]): vi_tri_xe(dau, xe, lich_theo_xe[str(xe["id"])]) for xe in ds_xe}
    thong_tin_diem = repo.thong_tin_diem(list({str(v["diem_id"]) for v in vi_tri_theo_xe.values()}))
    for xe in ds_xe:
        lich = lich_theo_xe[str(xe["id"])]
        ly_do = danh_gia_xe_chi_tiet(chuyen_xet, xe, lich)
        vi_tri = vi_tri_theo_xe[str(xe["id"])]
        vi_tri.update({k: (thong_tin_diem.get(str(vi_tri["diem_id"])) or {}).get(k) for k in ("ten_khu_vuc", "dia_chi")})
        sau = lich["sau"]
        ket_qua.append({
            "xe_id": xe["id"],
            "bien_so": xe["bien_so"],
            "hop_le": not [l for l in ly_do if l["ma"] not in MA_CANH_BAO],
            "ly_do": [l["noi_dung"] for l in ly_do],
            "ma_ly_do": [l["ma"] for l in ly_do],
            "dang_gan": str(xe["id"]) in xe_hien_tai,
            "trang_thai_xe": xe["trang_thai"],
            "nhan_su": {"tai_xe": xe["so_tai_xe_hieu_luc"], "phu_xe": xe["so_phu_xe_hieu_luc"], "du": bien_che.du_nhan_su(xe["so_tai_xe_hieu_luc"], xe["so_phu_xe_hieu_luc"])},
            "loai_xe": _tom_tat_loai_xe(xe["loai_xe_id"], xe["ma_loai_xe"], xe["ten_loai_xe"], xe["so_ghe"], xe["so_tang"]),
            "dung_loai": str(xe["loai_xe_id"]) == str(dau["loai_xe_id"]),
            "tuyen_co_dinh": {"ma": xe["ma_tuyen_co_dinh"], "ten": xe["ten_tuyen_co_dinh"]} if xe["tuyen_id"] else None,
            "vi_tri": vi_tri,
            "chuyen_ke_tiep": (
                {"ma": sau["ma"], "gio_khoi_hanh": sau["gio_khoi_hanh"], "ten_diem_di": sau["ten_diem_di"], "ten_diem_den": sau["ten_diem_den"]}
                if sau else None
            ),
            "chuyen_trung": [{"ma": c["ma"], "gio_khoi_hanh": c["gio_khoi_hanh"], "gio_ket_thuc": c["gio_ket_thuc"]} for c in lich["trong_khoang"]],
        })
    return sorted(ket_qua, key=lambda x: (not x["hop_le"], len(x["ly_do"]), x["bien_so"]))


def _so_do_va_tang(loai: dict) -> tuple[list[dict], int]:
    so_do = loai.get("so_do_ghe") or []
    return so_do, max((g["tang"] for g in so_do), default=1)


def chi_tiet_chu_trinh(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str) -> dict:
    """Lộ trình của từng chuyến trong chu trình kèm giờ đến dự kiến ở từng điểm (chuyến về đi ngược các điểm, thời gian giữa 2 điểm
    liền kề giữ nguyên — đối xứng 2 chiều, NGHIEP_VU.md mục 3.1) và loại xe cam kết."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    chuyen = repo.lay_chu_trinh(chu_trinh_id)
    if not chuyen:
        raise KhongTimThay("Không tìm thấy chu trình")
    _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
    dau = chuyen[0]
    diem = sorted(dia_diem_repo.danh_sach_diem_theo_tuyen(str(dau["tuyen_id"])), key=lambda d: d["thu_tu"])
    tong_phut = diem[-1]["thoi_gian_du_kien_phut"] if diem else 0

    cac_chuyen = []
    for c in chuyen:
        xuoi = c["chieu"] == "xuoi"
        thu_tu_diem = diem if xuoi else list(reversed(diem))
        cac_chuyen.append({
            "id": c["id"], "ma": c["ma"], "chieu": c["chieu"], "trang_thai": c["trang_thai"],
            "gio_khoi_hanh": c["gio_khoi_hanh"], "gio_ket_thuc": c["gio_ket_thuc"],
            "diem": [
                {
                    "diem_don_tra_id": d["diem_don_tra_id"], "ten": d["ten"], "ten_khu_vuc": d["ten_khu_vuc"], "loai": d["loai"],
                    "gio_den": c["gio_khoi_hanh"] + datetime.timedelta(minutes=d["thoi_gian_du_kien_phut"] if xuoi else tong_phut - d["thoi_gian_du_kien_phut"]),
                }
                for d in thu_tu_diem
            ],
        })

    loai = xe_repo.tim_loai_xe_theo_id(str(dau["loai_xe_id"])) or {}
    so_do, so_tang = _so_do_va_tang(loai)
    return {
        "chu_trinh_id": dau["chu_trinh_id"],
        "tuyen": {"id": dau["tuyen_id"], "ma": dau["ma_tuyen"], "ten": dau["ten_tuyen"]},
        "loai_xe_cam_ket": _tom_tat_loai_xe(dau["loai_xe_id"], loai.get("ma", ""), dau["ten_loai_xe"], len(so_do), so_tang),
        "cac_chuyen": cac_chuyen,
    }


def chi_tiet_loai_xe(loai_xe_id: str) -> dict:
    """Sơ đồ ghế của một loại xe — giao diện nạp khi điều độ viên bấm "Xem sơ đồ ghế" (mỗi loại chỉ nạp một lần)."""
    loai = xe_repo.tim_loai_xe_theo_id(loai_xe_id)
    if not loai:
        raise KhongTimThay("Không tìm thấy loại xe")
    so_do, so_tang = _so_do_va_tang(loai)
    return {**_tom_tat_loai_xe(loai["id"], loai["ma"], loai["ten"], len(so_do), so_tang), "so_do_ghe": so_do}


def gan_xe(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str, xe_id: str) -> dict:
    """Gán (hoặc đổi) xe cho cả chu trình. Mọi chuyến chưa khởi hành của chu trình nhận cùng xe; vi phạm quy tắc nào thì
    không chuyến nào được gán."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    truoc: dict[str, dict] = {}  # các chuyến chưa xuất phát TRƯỚC khi gán (đọc trong giao dịch đã khóa) — để ghi diễn biến gán / đổi

    def kiem_tra(chuyen: list[dict], xe: dict | None, lich_xe) -> None:
        if not chuyen:
            raise KhongTimThay("Không tìm thấy chu trình")
        _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
        truoc.update({str(c["id"]): c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh"})
        chuyen_xet = _chuyen_can_gan(chuyen)
        if xe is None:
            raise KhongTimThay("Không tìm thấy xe")
        # Quá giờ khởi hành nhưng chưa xuất phát vẫn gán / đổi được (chốt 29/11/2026) — chỉ chuyến `chua_khoi_hanh` được xét
        for c in chuyen_xet:
            if c["xe_thuc_te_id"]:
                raise GiaTriLoi(f"Chuyến {c['ma']} đang có xe chạy thay — hãy trả về xe gốc trước rồi mới đổi xe gốc")
        tu_khung, den_khung, moc_truoc = _khung_chu_trinh(chuyen_xet)
        lich = lich_xe(tu_khung, den_khung, moc_truoc, [str(c["id"]) for c in chuyen])
        ly_do = danh_gia_xe(chuyen_xet, xe, lich)
        if ly_do:
            raise GiaTriLoi(f"Không gán được xe {xe['bien_so']}: " + "; ".join(ly_do))

    chuyen = repo.gan_xe_cho_chu_trinh(chu_trinh_id, xe_id, kiem_tra)
    sau = [c for c in chuyen if str(c["id"]) in truoc]
    if sau:
        bien_so = sau[0]["bien_so_xe"]
        co_xe_cu = [c for c in sau if truoc[str(c["id"])]["xe_id"] and str(truoc[str(c["id"])]["xe_id"]) != str(xe_id)]
        moi = [c for c in sau if not truoc[str(c["id"])]["xe_id"]]  # đã đúng xe này từ trước thì không ghi gì
        if co_xe_cu:
            _dien_bien_va_bao_phu_xe(co_xe_cu, "doi_xe", lambda c: f"Đổi xe {truoc[str(c['id'])]['bien_so_xe']} sang xe {bien_so}", nguoi_dung,
                                     xe_bao=[truoc[str(c["id"])]["xe_id"] for c in co_xe_cu] + [xe_id])
        if moi:
            _dien_bien_va_bao_phu_xe(moi, "gan_xe", lambda c: f"Gán xe {bien_so}", nguoi_dung, xe_bao=[xe_id])
    return _dung_chu_trinh(chuyen)


# ---------------------------------------------------------
# UC-20: xe hỏng → xe khác chạy thay; sửa xong thì trả về xe gốc
# ---------------------------------------------------------
def _bao_khach_doi_xe(chuyen: list[dict], noi_dung_theo_chuyen) -> None:
    """Báo từng khách có vé còn hiệu lực trên các chuyến vừa đổi xe. Lỗi gửi không làm hỏng thao tác (đã ghi DB)."""
    for c in chuyen:
        try:
            for khach in ve_repo.tim_khach_hang_dang_hoat_dong_theo_chuyen(str(c["id"])):
                thong_bao.gui(khach["khach_hang_id"], noi_dung_theo_chuyen(c))
        except Exception:  # noqa: BLE001
            logger.exception("Không báo được khách về việc đổi xe chuyến %s", c["id"])


def thay_xe(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str, xe_id: str, ly_do: str | None = None) -> dict:
    """UC-20: cho `xe_id` chạy thay các chuyến chưa khởi hành (đã có xe gốc) của chu trình. Xe gốc giữ nguyên để sau trả lại được.
    Vi phạm quy tắc nào (cùng `danh_gia_xe` như lúc gán) thì không chuyến nào được đổi. Khách có vé được báo biển số xe mới."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    ly_do = (ly_do or "").strip()[:200]

    def kiem_tra(chuyen: list[dict], xe: dict | None, lich_xe) -> None:
        if not chuyen:
            raise KhongTimThay("Không tìm thấy chu trình")
        _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
        chuyen_xet = _chuyen_can_thay_xe(chuyen)
        if xe is None:
            raise KhongTimThay("Không tìm thấy xe")
        if str(xe["id"]) in {str(c["xe_id"]) for c in chuyen_xet}:
            raise GiaTriLoi("Đây chính là xe gốc của chu trình — muốn dùng lại xe gốc thì chọn Trả về xe gốc")
        tu_khung, den_khung, moc_truoc = _khung_chu_trinh(chuyen_xet)
        lich = lich_xe(tu_khung, den_khung, moc_truoc, [str(c["id"]) for c in chuyen])
        vi_pham = danh_gia_xe(chuyen_xet, xe, lich)
        if vi_pham:
            raise GiaTriLoi(f"Không cho xe {xe['bien_so']} chạy thay được: " + "; ".join(vi_pham))

    chuyen = repo.thay_xe_cho_chu_trinh(chu_trinh_id, xe_id, kiem_tra)
    da_doi = [c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh" and c["xe_thuc_te_id"]]
    bien_so_moi = da_doi[0]["bien_so_xe_thuc_te"] if da_doi else ""
    _dien_bien_va_bao_phu_xe(da_doi, "xe_chay_thay", lambda c: f"Cho xe {bien_so_moi} chạy thay xe {c['bien_so_xe']}" + (f". Lý do: {ly_do}" if ly_do else ""),
                             nguoi_dung, xe_bao=[c["xe_id"] for c in da_doi] + [xe_id])
    _bao_khach_doi_xe(
        da_doi,
        lambda c: f"Chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])}) đổi sang xe biển số {bien_so_moi}" + (f". Lý do: {ly_do}" if ly_do else ""),
    )
    return _dung_chu_trinh(chuyen)


def _ly_do_tra_xe_goc(chuyen_xet: list[dict], xe_goc: dict, lich: dict) -> tuple[list[dict], list[dict]]:
    """(chặn, cảnh báo) khi trả chu trình về xe gốc — cùng quy tắc như gán mới, câu "không hoạt động" nói rõ xe chưa sửa xong."""
    chan, canh_bao = [], []
    for ly_do in danh_gia_xe_chi_tiet(chuyen_xet, xe_goc, lich):
        if ly_do["ma"] == "khong_hoat_dong":
            ly_do = {"ma": "khong_hoat_dong", "noi_dung": (
                f"Xe {xe_goc['bien_so']} chưa sửa xong (đang bảo trì) — chờ quản lý chuyển xe sang Hoạt động" if xe_goc["trang_thai"] == "bao_tri"
                else f"Xe {xe_goc['bien_so']} đã ngừng sử dụng — không trả về được")}
        (canh_bao if ly_do["ma"] in MA_CANH_BAO else chan).append(ly_do)
    return chan, canh_bao


def _ke_hoach_tra_xe_goc(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str, ghi: bool) -> tuple[dict, list[dict], list[dict]]:
    """Trả về xe gốc từ chu trình được chọn ĐẾN HẾT các chu trình sau của xe gốc còn đang chạy thay (chốt 13/12/2026), xét lần lượt
    trong 1 giao dịch (`repo.tra_xe_goc_nhieu_chu_trinh`):
    - chu trình được chọn bị chặn ⇒ không trả chu trình nào;
    - chu trình sau bị chặn (trùng lịch, sai vị trí...) ⇒ bỏ qua, giữ xe chạy thay, vẫn trả các chu trình hợp lệ còn lại (cách b).
    Trả (xe_goc, [kết quả từng chu trình theo giờ: tra_duoc, chuyen_xet, chan, canh_bao, vi_tri, chuyen_sau], [chu trình TRƯỚC đó còn
    đang chạy thay — không đụng tới]). `ghi=False` = xem trước, không đổi gì."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    chuyen = repo.lay_chu_trinh(chu_trinh_id)
    if not chuyen:
        raise KhongTimThay("Không tìm thấy chu trình")
    _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
    chuyen_xet = [c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh" and c["xe_thuc_te_id"] and c["xe_id"]]
    if not chuyen_xet:
        raise GiaTriLoi("Chu trình này không có xe nào đang chạy thay")
    dau = chuyen_xet[0]
    xe_goc_id = str(dau["xe_id"])
    khac = repo.chu_trinh_khac_dang_chay_thay(xe_goc_id, chu_trinh_id)
    truoc = [c for c in khac if c["gio_khoi_hanh"] < dau["gio_khoi_hanh"]]
    ids = [chu_trinh_id] + [str(c["chu_trinh_id"]) for c in khac if c["gio_khoi_hanh"] >= dau["gio_khoi_hanh"]]

    def xet(thu_tu: int, ct: str, ds: list[dict], xe_goc: dict | None, lich_xe) -> dict:
        cx = [c for c in ds if c["trang_thai"] == "chua_khoi_hanh" and c["xe_thuc_te_id"] and str(c["xe_id"]) == xe_goc_id]
        if not cx or xe_goc is None:
            if thu_tu == 0:
                raise GiaTriLoi("Chu trình này không có xe nào đang chạy thay")
            return {"tra_duoc": False, "bo_qua": True}
        if tuyen_ids is not None and str(cx[0]["tuyen_id"]) not in tuyen_ids:  # chỉ xảy ra với chu trình sau (chu trình chọn đã xét)
            return {"tra_duoc": False, "chuyen_xet": cx, "canh_bao": [], "vi_tri": None, "chan": [
                {"ma": "ngoai_pham_vi", "noi_dung": f"Chu trình thuộc tuyến {cx[0]['ten_tuyen']}, bạn chưa được phân công phụ trách tuyến này"}]}
        tu_khung, den_khung, moc_truoc = _khung_chu_trinh(cx)
        lich = lich_xe(tu_khung, den_khung, moc_truoc, [str(c["id"]) for c in ds])
        chan, canh_bao = _ly_do_tra_xe_goc(cx, xe_goc, lich)
        return {"tra_duoc": not chan, "chuyen_xet": cx, "chan": chan, "canh_bao": canh_bao, "vi_tri": vi_tri_xe(cx[0], xe_goc, lich)}

    kq = [k for k in repo.tra_xe_goc_nhieu_chu_trinh(xe_goc_id, ids, xet, ghi) if not k.get("bo_qua")]
    return repo.lay_xe(xe_goc_id), kq, truoc


def _xe_thay_sau_khi_tra(ket_qua: list[dict], bay_gio: datetime.datetime) -> list[dict]:
    """Mỗi xe chạy thay của các chu trình trả được: ở lại (còn chuyến được gán, kể cả chu trình bị chặn) hay chạy về văn phòng gốc."""
    da_tra = [c for k in ket_qua if k["tra_duoc"] for c in k["chuyen_xet"]]
    loai_tru = [str(c["id"]) for c in da_tra]
    return [xe_ve_goc_service.sau_khi_thoi_chay_thay(x, loai_tru, bay_gio) for x in dict.fromkeys(str(c["xe_thuc_te_id"]) for c in da_tra)]


def kiem_tra_tra_xe_goc(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str) -> dict:
    """Xem trước "Trả về xe gốc" (chốt 13/12/2026, chưa thay đổi gì): từng chu trình sẽ trả (chu trình được chọn + các chu trình sau còn
    chạy thay) với điều kiện chặn / cảnh báo / vị trí / các chuyến kèm số vé, đơn; tổ lái xe gốc; xe chạy thay sau đó ở lại hay về gốc."""
    xe_goc, kq, truoc = _ke_hoach_tra_xe_goc(nguoi_dung, chu_trinh_id, ghi=False)
    xet_ids = [str(c["id"]) for k in kq for c in k["chuyen_xet"]]
    them = repo.thong_tin_them_cua_chuyen(xet_ids, [])
    so_don = repo.dem_don_tren_chuyen(xet_ids)
    to_lai = [{"chuc_danh": b.get("chuc_danh"), "ho_ten": b["ho_ten"], "so_dien_thoai": b.get("so_dien_thoai")}
              for b in nhan_su_repo.danh_sach_bien_che_theo_xe(str(xe_goc["id"])) if b.get("trang_thai") == "dang_hoat_dong"]
    chon = kq[0]

    def mot(k: dict) -> dict:
        d = k["chuyen_xet"][0]
        return {
            "chu_trinh_id": k["chu_trinh_id"], "duoc_chon": k is chon, "tra_duoc": k["tra_duoc"], "chan": k["chan"], "canh_bao": k["canh_bao"],
            "vi_tri": {**k["vi_tri"], "ten_diem_xuat_phat": d["ten_diem_di"], "gio_xuat_phat": d["gio_khoi_hanh"], "ma_chuyen_dau": d["ma"]}
            if k["vi_tri"] else None,
            "cac_chuyen": [{"ma": c["ma"], "chieu": c["chieu"], "gio_khoi_hanh": c["gio_khoi_hanh"], "ten_diem_di": c["ten_diem_di"],
                            "ten_diem_den": c["ten_diem_den"], "bien_so_xe_thuc_te": c["bien_so_xe_thuc_te"],
                            "so_ve": them["so_ve"].get(str(c["id"]), 0), "so_don": so_don.get(str(c["id"]), 0)} for c in k["chuyen_xet"]],
        }

    return {
        "co_the_tra": chon["tra_duoc"],
        "xe_goc": {"bien_so": xe_goc["bien_so"], "trang_thai": xe_goc["trang_thai"], "ten_diem_goc": xe_goc["ten_diem_goc"],
                   "co_mat_o_goc_tu": xe_goc.get("co_mat_o_goc_tu"),
                   "du_nhan_su": bien_che.du_nhan_su(xe_goc["so_tai_xe_hieu_luc"], xe_goc["so_phu_xe_hieu_luc"])},
        "chan": chon["chan"],
        "canh_bao": chon["canh_bao"],
        "cac_chu_trinh": [mot(k) for k in kq],
        "to_lai": to_lai,
        "xe_thay": _xe_thay_sau_khi_tra(kq, _bay_gio()) if chon["tra_duoc"] else [],
        "chu_trinh_truoc": [{"chu_trinh_id": c["chu_trinh_id"], "ma": c["ma"], "gio_khoi_hanh": c["gio_khoi_hanh"], "ten_diem_di": c["ten_diem_di"],
                             "bien_so_xe_thuc_te": c["bien_so_xe_thuc_te"]} for c in truoc],
    }


def tra_xe_goc(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str) -> dict:
    """UC-20 (gán lại xe gốc): bỏ xe chạy thay ở chu trình được chọn và các chu trình sau của xe gốc còn chạy thay (`_ke_hoach_tra_xe_goc`,
    cùng quy tắc với `kiem_tra_tra_xe_goc`). Xe chạy thay: còn chuyến được gán thì ở lại, không thì ghi mốc tới văn phòng gốc. Trả về
    chu trình được chọn."""
    xe_goc, kq, _ = _ke_hoach_tra_xe_goc(nguoi_dung, chu_trinh_id, ghi=True)
    chon = kq[0]
    if not chon["tra_duoc"]:
        raise GiaTriLoi(f"Chưa trả về xe gốc {xe_goc['bien_so']} được: " + "; ".join(l["noi_dung"] for l in chon["chan"]))
    bay_gio = _bay_gio()
    sau_do = []
    for xt in _xe_thay_sau_khi_tra(kq, bay_gio):
        if xt["ve_goc"]:
            xe_ve_goc_service.ghi_neu_ve_goc(xt)
            sau_do.append(f"xe {xt['bien_so']} chạy về văn phòng gốc {xt['ten_diem_goc']}, tới khoảng {_gio_vn(xt['toi_luc'])}")
        else:
            sau_do.append(f"xe {xt['bien_so']} ở lại chạy chuyến {xt['chuyen_ke_tiep']['ma']}")
    bien_so_goc = xe_goc["bien_so"]
    for k in kq:
        if not k["tra_duoc"]:
            continue
        xet = {str(c["id"]): c for c in k["chuyen_xet"]}
        da_doi = [c for c in k["chuyen_sau"] if str(c["id"]) in xet]
        _dien_bien_va_bao_phu_xe(da_doi, "tra_xe_goc",
                                 lambda c: f"Trả về xe gốc {bien_so_goc} (thôi dùng xe chạy thay)" + (f"; {'; '.join(sau_do)}" if sau_do else ""),
                                 nguoi_dung, xe_bao=[c["xe_id"] for c in xet.values()] + [c["xe_thuc_te_id"] for c in xet.values()])
        _bao_khach_doi_xe(da_doi, lambda c: f"Chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])}) chạy lại bằng xe biển số {bien_so_goc}")
    return _dung_chu_trinh(chon["chuyen_sau"])


# ---------------------------------------------------------
# Thống kê tổng quan
# ---------------------------------------------------------
SO_NGAY_QUA_THONG_KE = 7  # "chuyến gần đây" tính 7 ngày vừa qua


def _tinh_gan(ct: dict) -> str:
    """Một chu trình rơi vào đúng MỘT nhóm: dang_hoan (có chuyến đang hoãn) > da_gan > chua_gan (gồm gán một phần)."""
    if any(c["dang_hoan"] for c in ct["cac_chuyen"]):
        return "dang_hoan"
    return "da_gan" if ct["trang_thai_gan"] == "da_gan" else "chua_gan"


def _dem_nhom(cac_chu_trinh: list[dict]) -> dict:
    kq = {"so_chu_trinh": len(cac_chu_trinh), "da_gan": 0, "chua_gan": 0, "dang_hoan": 0}
    for ct in cac_chu_trinh:
        kq[_tinh_gan(ct)] += 1
    return kq


def thong_ke_tong_quan(nguoi_dung: NguoiDungHienTai, so_ngay: int = CUA_SO_MAC_DINH_NGAY) -> dict:
    """Tổng quan cho điều độ viên trong `so_ngay` ngày tới: tình trạng gán xe (tổng, theo tuyến, theo ngày), việc cần chú ý, đội xe và
    chuyến 7 ngày qua. Số liệu chu trình lấy từ đúng danh sách của trang Gán xe nên luôn khớp với trang đó; đội xe là toàn hệ thống
    (xe dùng chung), còn lại chỉ tính phạm vi tuyến của người gọi."""
    cac_chu_trinh = danh_sach_chu_trinh(nguoi_dung, so_ngay)
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    bay_gio = _bay_gio()
    den = bay_gio + datetime.timedelta(days=so_ngay)

    tong = _dem_nhom(cac_chu_trinh)
    tong.update({
        "so_chuyen": sum(len(ct["cac_chuyen"]) for ct in cac_chu_trinh),
        "dang_chay_thay": sum(1 for ct in cac_chu_trinh if any(c["xe_thuc_te_id"] for c in ct["cac_chuyen"])),
        "viec_khan": sum(1 for ct in cac_chu_trinh if any(v["muc_do"] == "khan" for v in ct["can_chu_y"])),
        "viec_can_chu_y": sum(len(ct["can_chu_y"]) for ct in cac_chu_trinh),
        "su_co_dang_xay_ra": len(repo.danh_sach_chuyen_gap_su_co(tuyen_ids)),
    })

    theo_tuyen = []
    for t in danh_sach_tuyen_phu_trach(nguoi_dung):  # tuyến chưa có chu trình nào vẫn hiện (số 0) để thấy đủ phạm vi phụ trách
        nhom = [ct for ct in cac_chu_trinh if str(ct["tuyen_id"]) == str(t["id"])]
        theo_tuyen.append({"tuyen_id": t["id"], "ma_tuyen": t["ma"], "ten_tuyen": t["ten"], **_dem_nhom(nhom)})
    theo_tuyen.sort(key=lambda x: (-(x["chua_gan"] + x["dang_hoan"]), x["ma_tuyen"]))

    theo_ngay_map: dict = {}
    for ct in cac_chu_trinh:
        p = ct["cac_chuyen"][0]["gio_khoi_hanh"].astimezone(MUI_GIO_VN).date()
        theo_ngay_map.setdefault(p, []).append(ct)
    theo_ngay = [{"ngay": ngay, **_dem_nhom(ds)} for ngay, ds in sorted(theo_ngay_map.items())]

    xe_thay = {str(c["xe_thuc_te_id"]) for ct in cac_chu_trinh for c in ct["cac_chuyen"] if c["xe_thuc_te_id"]}
    doi_xe = {**repo.thong_ke_doi_xe(bay_gio, den), "dang_chay_thay": len(xe_thay)}

    gan_day = repo.dem_chuyen_theo_trang_thai(bay_gio - datetime.timedelta(days=SO_NGAY_QUA_THONG_KE), bay_gio, tuyen_ids)
    chuyen_gan_day = {
        "so_ngay": SO_NGAY_QUA_THONG_KE,
        "hoan_thanh": gan_day.get("hoan_thanh", 0),
        "dang_chay": gan_day.get("dang_chay", 0),
        "gap_su_co": gan_day.get("gap_su_co", 0),
        "da_huy": gan_day.get("da_huy", 0),
    }
    return {"so_ngay": so_ngay, "tong": tong, "theo_tuyen": theo_tuyen, "theo_ngay": theo_ngay, "doi_xe": doi_xe, "chuyen_gan_day": chuyen_gan_day}


# ---------------------------------------------------------
# Sự cố đang xảy ra + người nhận thông báo của tuyến
# ---------------------------------------------------------
def danh_sach_su_co(nguoi_dung: NguoiDungHienTai) -> list[dict]:
    """Chuyến đang gặp sự cố (xe còn dọc đường, chưa xử lý xong) thuộc phạm vi người gọi — để hiện ở "Cần chú ý"."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    return [
        {
            "chuyen_id": c["id"], "chu_trinh_id": c["chu_trinh_id"], "ma": c["ma"], "ma_tuyen": c["ma_tuyen"], "ten_tuyen": c["ten_tuyen"],
            "gio_khoi_hanh": c["gio_khoi_hanh"], "bien_so_xe": c["bien_so_xe_thuc_te"] or c["bien_so_xe"],
            "loai_su_co": c["loai_su_co"], "ly_do_su_co": c["ly_do_su_co"],
        }
        for c in repo.danh_sach_chuyen_gap_su_co(tuyen_ids)
    ]


def nguoi_nhan_thong_bao_cua_tuyen(tuyen_id: str) -> list[str]:
    """Điều độ viên phụ trách tuyến; tuyến chưa có ai thì mọi điều độ viên đang hoạt động; không có điều độ viên nào thì quản lý —
    để thông báo không bị bỏ sót (cùng quy tắc với báo sự cố, chuyen_xe_service._bao_dieu_do_vien_su_co)."""
    nguoi_nhan = phan_cong_repo.danh_sach_id_dieu_do_vien_cua_tuyen(tuyen_id)
    if not nguoi_nhan:
        nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("dieu_do_vien", chi_dang_hoat_dong=True)
    if not nguoi_nhan:
        nguoi_nhan = nguoi_dung_repo.danh_sach_id_theo_vai_tro("quan_ly", chi_dang_hoat_dong=True)
    return nguoi_nhan


# ---------------------------------------------------------
# Gỡ xe, báo hoãn / bỏ hoãn (chốt 29/11/2026)
# ---------------------------------------------------------
def _bao_khach(chuyen_ids: list, noi_dung) -> None:
    """Báo mọi khách có vé còn hiệu lực trên các chuyến; `noi_dung(c)` sinh câu theo chuyến. Lỗi gửi chỉ ghi log."""
    for cid in chuyen_ids:
        try:
            c = repo.lay_chuyen(str(cid))
            if not c:
                continue
            for khach in ve_repo.tim_khach_hang_dang_hoat_dong_theo_chuyen(str(cid)):
                thong_bao.gui(khach["khach_hang_id"], noi_dung(c))
        except Exception:  # noqa: BLE001
            logger.exception("Không báo được khách chuyến %s", cid)


CAU_HOAN_CHO_KHACH = "Bạn có thể hủy vé nhận hoàn 100% hoặc chờ chuyến chạy khi nhà xe bố trí được xe."


def chu_trinh_theo_id(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str) -> dict:
    """1 chu trình dạng dòng của trang Gán xe — để tab Điều hành mở hộp chọn xe cho đúng chu trình."""
    chuyen = repo.lay_chu_trinh(chu_trinh_id)
    if not chuyen:
        raise KhongTimThay("Không tìm thấy chu trình")
    _kiem_tra_thuoc_pham_vi(chuyen, _pham_vi_tuyen(nguoi_dung))
    xe_ids = sorted({str(c["xe_thuc_te_id"] or c["xe_id"]) for c in chuyen if c["xe_thuc_te_id"] or c["xe_id"]})
    return _dung_chu_trinh(chuyen, _bay_gio(), nhan_su_repo.dem_hieu_luc_theo_xe(xe_ids))


def go_xe(nguoi_dung: NguoiDungHienTai, chu_trinh_id: str) -> dict:
    """Gỡ xe gốc khỏi các chuyến chưa xuất phát của chu trình (gán nhầm, muốn chọn xe khác từ đầu). Không gỡ khi đang có xe chạy thay
    (trả về xe gốc trước). Chuyến đã quá giờ thì thành "đang hoãn"; khách có vé được báo."""
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)

    def kiem_tra(chuyen: list[dict]) -> None:
        if not chuyen:
            raise KhongTimThay("Không tìm thấy chu trình")
        _kiem_tra_thuoc_pham_vi(chuyen, tuyen_ids)
        chuyen_xet = [c for c in chuyen if c["trang_thai"] == "chua_khoi_hanh" and c["xe_id"]]
        if not chuyen_xet:
            raise GiaTriLoi("Chu trình không có chuyến nào chưa xuất phát đang gán xe để gỡ")
        if any(c["xe_thuc_te_id"] for c in chuyen_xet):
            raise GiaTriLoi("Chu trình đang có xe chạy thay — hãy trả về xe gốc trước rồi mới gỡ xe")

    truoc = {str(c["id"]): c for c in repo.lay_chu_trinh(chu_trinh_id) if c["trang_thai"] == "chua_khoi_hanh" and c["xe_id"]}
    chuyen = repo.go_xe_cho_chu_trinh(chu_trinh_id, kiem_tra)
    bi_go = [c for c in chuyen if str(c["id"]) in truoc]
    _dien_bien_va_bao_phu_xe(bi_go, "go_xe", lambda c: f"Gỡ xe {truoc[str(c['id'])]['bien_so_xe']} khỏi chuyến" + (" — chuyến chuyển sang đang hoãn" if c["dang_hoan"] else ""),
                             nguoi_dung, xe_bao=[truoc[str(c["id"])]["xe_id"] for c in bi_go])
    _bao_khach(
        [c["id"] for c in bi_go],
        lambda c: (f"Chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])}) đang hoãn do nhà xe đang bố trí lại xe. " + CAU_HOAN_CHO_KHACH)
        if c["dang_hoan"] else f"Chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])}): nhà xe đang bố trí lại xe, biển số sẽ được báo lại sau.",
    )
    return _dung_chu_trinh(chuyen)


def _chuyen_trong_pham_vi(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    c = repo.lay_chuyen(chuyen_id)
    if not c:
        raise KhongTimThay("Không tìm thấy chuyến")
    _kiem_tra_thuoc_pham_vi([c], _pham_vi_tuyen(nguoi_dung))
    return c


def bao_hoan(nguoi_dung: NguoiDungHienTai, chuyen_id: str, ly_do: str | None = None) -> dict:
    """Báo hoãn 1 chuyến chưa xuất phát (VD xe hỏng mà chưa có xe thay): phụ xe chưa cho xuất phát được, khách được báo và có quyền hủy
    nhận hoàn 100%. Không đổi giờ chạy (không có "dời giờ"). Hết hoãn khi gán / đổi / cho xe chạy thay, hoặc bấm Bỏ hoãn."""
    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    if c["trang_thai"] != "chua_khoi_hanh":
        raise GiaTriLoi("Chỉ báo hoãn được chuyến chưa xuất phát")
    if c["dang_hoan"]:
        raise GiaTriLoi("Chuyến đang hoãn rồi")
    ly_do = (ly_do or "").strip()[:200]
    if not repo.dat_dang_hoan(chuyen_id, True, ly_do):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    _dien_bien_va_bao_phu_xe([c], "bao_hoan", lambda x: "Báo hoãn chuyến" + (f". Lý do: {ly_do}" if ly_do else ""), nguoi_dung)
    _bao_khach([chuyen_id], lambda x: f"Chuyến {x['ma']} ({_gio_vn(x['gio_khoi_hanh'])}) đang hoãn"
               + (f" ({ly_do})" if ly_do else "") + ". " + CAU_HOAN_CHO_KHACH)
    return repo.lay_chuyen(chuyen_id)


def bo_hoan(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    """Bỏ hoãn khi xe đã sẵn sàng (VD xe sửa nhanh xong) — chỉ khi chuyến có xe đang hoạt động để chạy."""
    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    if c["trang_thai"] != "chua_khoi_hanh" or not c["dang_hoan"]:
        raise GiaTriLoi("Chuyến không ở trạng thái đang hoãn")
    if not (c["xe_thuc_te_id"] or c["xe_id"]):
        raise GiaTriLoi("Chuyến chưa có xe — hãy gán xe (gán xong sẽ tự hết hoãn)")
    trang_thai_xe = c["trang_thai_xe_thuc_te"] if c["xe_thuc_te_id"] else c["trang_thai_xe"]
    if trang_thai_xe != "hoat_dong":
        raise GiaTriLoi("Xe của chuyến đang không hoạt động (bảo trì) — cho xe khác chạy thay thay vì bỏ hoãn")
    if not repo.dat_dang_hoan(chuyen_id, False):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    bien_so = c["bien_so_xe_thuc_te"] or c["bien_so_xe"]
    _dien_bien_va_bao_phu_xe([c], "bo_hoan", lambda x: f"Bỏ hoãn — xe {bien_so} sẵn sàng, cho xuất phát"
                             + (" (phụ xe vẫn đang báo xe hỏng)" if c.get("bao_xe_hong_luc") else ""), nguoi_dung)
    _bao_khach([chuyen_id], lambda x: f"Chuyến {x['ma']} ({_gio_vn(x['gio_khoi_hanh'])}) đã có xe {bien_so}, sẽ khởi hành sớm nhất có thể.")
    return repo.lay_chuyen(chuyen_id)


def xac_nhan_xe_chay_duoc(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    """Phụ xe báo xe hỏng, điều độ viên kiểm tra thấy xe vẫn chạy được (VD lỗi nhẹ đã khắc phục) → đóng báo, phụ xe xuất phát được.
    Muốn đổi xe thì dùng "Xe hỏng — xe khác chạy thay" (đổi xe cũng tự đóng báo)."""
    from app.repositories import chuyen_xe_repository as chuyen_xe_repo

    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    if not c.get("bao_xe_hong_luc"):
        raise GiaTriLoi("Chuyến này không có báo xe hỏng nào đang mở")
    if not chuyen_xe_repo.xoa_bao_xe_hong(chuyen_id):
        raise GiaTriLoi("Chuyến vừa thay đổi, vui lòng tải lại")
    _dien_bien_va_bao_phu_xe([c], "xac_nhan_xe_chay_duoc", lambda x: "Xác nhận xe vẫn chạy được, cho xuất phát"
                             + (" khi bỏ hoãn" if c["dang_hoan"] else ""), nguoi_dung)
    return repo.lay_chuyen(chuyen_id)


def _dien_bien_va_bao_phu_xe(chuyen: list[dict], loai: str, noi_dung, nguoi_dung: NguoiDungHienTai, xe_bao: list | None = None) -> None:
    """Ghi diễn biến cho từng chuyến (`noi_dung(c)`) rồi báo tài khoản phụ xe của các xe liên quan (mặc định: xe đang chạy chuyến đó) —
    để phụ xe biết điều độ viên đã quyết định gì. Thao tác chính đã ghi DB nên lỗi ở đây chỉ ghi log."""
    for c in chuyen:
        try:
            nd = noi_dung(c)
            nhat_ky.ghi_an_toan(nguoi_dung.id, loai, [c["id"]], nd)  # trước diễn biến: lỗi diễn biến không làm mất nhật ký
            su_kien_repo.ghi([str(c["id"])], loai, nd, nguoi_dung.id)
            xe_ids = {str(x) for x in (xe_bao if xe_bao is not None else [c.get("xe_thuc_te_id") or c.get("xe_id")]) if x}
            nguoi_nhan = {n for x in sorted(xe_ids) for n in su_kien_repo.id_tai_khoan_phu_xe_cua_xe(x)}
            cau = f"Điều độ viên — chuyến {c['ma']} ({_gio_vn(c['gio_khoi_hanh'])}): {nd}"
            for n in sorted(nguoi_nhan):
                thong_bao.gui(n, cau, duong_dan=f"/nhan-vien/phu-xe/chuyen-dang-chay.html?chuyen_id={c['id']}")
        except Exception:  # noqa: BLE001
            logger.exception("Không ghi được diễn biến %s chuyến %s", loai, c.get("id"))


# ---------------------------------------------------------
# Tab "Điều hành": chuyến đang diễn ra, chia cột theo trạng thái
# ---------------------------------------------------------
SO_GIO_SAP_XUAT_PHAT = 3  # cột "Chờ xuất phát": chuyến khởi hành trong 3 giờ tới
SO_GIO_QUA_GIO_TOI_DA = 24  # chuyến quá giờ chưa xuất phát hơn ngần này (mà không hoãn) coi là dữ liệu cũ, không hiện
PHUT_QUA_GIO_CANH_BAO = 30  # quá giờ khởi hành hơn 30 phút mà chưa xuất phát → cần xử lý (NGHIEP_VU.md mục 3.3 điểm 8)


def van_de_chuyen(c: dict, bay_gio: datetime.datetime, nhan_su_xe: dict[str, tuple[int, int]]) -> list[dict]:
    """Các vấn đề của 1 chuyến CHƯA XUẤT PHÁT cần điều độ viên xử lý, nặng nhất trước. Mỗi vấn đề {ma, muc_do, noi_dung}. Hàm thuần."""
    ds: list[dict] = []
    tre = int((bay_gio - c["gio_khoi_hanh"]).total_seconds() // 60)
    co_xe = c["xe_thuc_te_id"] or c["xe_id"]
    if c.get("bao_xe_hong_luc"):
        ds.append({"ma": "phu_xe_bao_hong", "muc_do": "khan",
                   "noi_dung": f"Phụ xe báo xe hỏng lúc {_gio_vn(c['bao_xe_hong_luc'])}" + (f": {c['bao_xe_hong_mo_ta']}" if c.get("bao_xe_hong_mo_ta") else "")})
    if c["dang_hoan"]:
        ds.append({"ma": "dang_hoan", "muc_do": "khan", "noi_dung": "Đang hoãn" + ("" if co_xe else " — chưa có xe")
                   + (f" ({c['ly_do_hoan']})" if c.get("ly_do_hoan") else "")})
    elif not co_xe:
        ds.append({"ma": "chua_co_xe", "muc_do": "khan", "noi_dung": "Chưa gán xe"})
    if co_xe:
        trang_thai_xe = c["trang_thai_xe_thuc_te"] if c["xe_thuc_te_id"] else c["trang_thai_xe"]
        bien_so = c["bien_so_xe_thuc_te"] if c["xe_thuc_te_id"] else c["bien_so_xe"]
        if trang_thai_xe != "hoat_dong":
            ds.append({"ma": "xe_hong", "muc_do": "khan", "noi_dung": f"Xe {bien_so} đang bảo trì — cần xe chạy thay"})
        tai_xe, phu_xe = nhan_su_xe.get(str(co_xe), (0, 0))
        if not bien_che.du_nhan_su(tai_xe, phu_xe):
            ds.append({"ma": "thieu_nhan_su", "muc_do": "canh_bao", "noi_dung": f"Xe {bien_so} {bien_che.mo_ta_thieu(tai_xe, phu_xe)}"})
    if tre > PHUT_QUA_GIO_CANH_BAO and not c["dang_hoan"]:
        ds.append({"ma": "qua_gio", "muc_do": "khan", "noi_dung": f"Quá giờ {con_lai_dang_chu(bay_gio - c['gio_khoi_hanh'])} chưa xuất phát"})
    if xe_da_quay_ve_sai_diem(c):
        ds.append({"ma": "xe_quay_ve_sai_diem", "muc_do": "khan", "noi_dung": noi_dung_xe_quay_ve(c)})
    elif c.get("ma_chuyen_su_co_cua_xe"):
        ds.append({"ma": "xe_dang_su_co", "muc_do": "khan",
                   "noi_dung": f"Xe đang gặp sự cố ở chuyến {c['ma_chuyen_su_co_cua_xe']} — chưa xuất phát được, cần xe chạy thay"})
    elif c["co_canh_bao_xung_dot_vi_tri"]:
        ds.append({"ma": "canh_bao_vi_tri", "muc_do": "canh_bao", "noi_dung": "Chuyến trước của xe gặp sự cố — xe có thể không kịp tới"})
    return ds


def cot_dieu_hanh(c: dict, van_de: list[dict]) -> str:
    if c["trang_thai"] == "gap_su_co":
        return "can_xu_ly"
    if c["trang_thai"] == "dang_chay" or su_co_giua_duong_service.dang_quay_ve(c):
        return "dang_chay"
    if c["trang_thai"] in ("hoan_thanh", "da_huy"):
        return "da_xong"
    return "can_xu_ly" if van_de else "cho_xuat_phat"


def _the_chuyen(c: dict, bay_gio, nhan_su_xe: dict, them: dict) -> dict:
    van_de = van_de_chuyen(c, bay_gio, nhan_su_xe) if c["trang_thai"] == "chua_khoi_hanh" else []
    if c["trang_thai"] == "gap_su_co":
        van_de = [{"ma": "su_co", "muc_do": "khan",
                   "noi_dung": "Gặp sự cố" + (f" ({'lỗi nhà xe' if c['loai_su_co'] == 'loi_nha_xe' else 'lỗi khách quan'})" if c["loai_su_co"] else "")
                   + (f": {c['ly_do_su_co']}" if c["ly_do_su_co"] else "")}]
        if c.get("gio_bat_dau_su_co"):
            van_de.append({"ma": "su_co_thoi_gian", "muc_do": "canh_bao",
                           "noi_dung": f"Xe dừng từ {_gio_vn(c['gio_bat_dau_su_co'])} — đã {con_lai_dang_chu(bay_gio - c['gio_bat_dau_su_co'])}"})
        if c.get("gio_dieu_xe_thay"):
            van_de.append({"ma": "cho_xe_thay", "muc_do": "canh_bao",
                           "noi_dung": f"Xe thay {c['bien_so_xe_thuc_te'] or c['bien_so_xe']} đang tới (điều lúc {_gio_vn(c['gio_dieu_xe_thay'])}) — tới nơi thì cho chạy tiếp"})
        if su_co_giua_duong_service.du_gio_hoan(c, bay_gio):
            van_de.append({"ma": "du_2_tieng", "muc_do": "khan",
                           "noi_dung": f"Xe dừng đủ {su_co_giua_duong_service.SO_GIO_DUOC_HUY_HOAN} tiếng do lỗi nhà xe — khách được hủy vé nhận hoàn 100%"})
    elif su_co_giua_duong_service.dang_quay_ve(c):
        van_de = [{"ma": "dang_quay_ve", "muc_do": "canh_bao",
                   "noi_dung": f"Đã hủy chuyến lúc {_gio_vn(c['quay_ve_tu_luc'])} — xe đang quay về trả khách / hàng"}]
    xe_chay = c["xe_thuc_te_id"] or c["xe_id"]
    cid = str(c["id"])
    return {
        **{k: c[k] for k in ("id", "ma", "chu_trinh_id", "tuyen_id", "ma_tuyen", "ten_tuyen", "chieu", "gio_khoi_hanh", "gio_ket_thuc",
                             "ten_diem_di", "ten_diem_den", "trang_thai", "dang_hoan", "xe_id", "bien_so_xe", "trang_thai_xe",
                             "xe_thuc_te_id", "bien_so_xe_thuc_te", "ten_loai_xe", "gio_xac_nhan_xuat_phat", "gio_hoan_thanh",
                             "dang_di_chuyen", "loai_su_co", "ly_do_su_co")},
        "ly_do_hoan": c.get("ly_do_hoan"),
        "gio_bat_dau_su_co": c.get("gio_bat_dau_su_co"),
        "gio_dieu_xe_thay": c.get("gio_dieu_xe_thay"),
        "du_gio_hoan": su_co_giua_duong_service.du_gio_hoan(c, bay_gio) if c["trang_thai"] == "gap_su_co" else False,
        "quay_ve_tu_luc": c.get("quay_ve_tu_luc"),
        "quay_ve_xong_luc": c.get("quay_ve_xong_luc"),
        "huy_truoc_gio_chay_luc": c.get("huy_truoc_gio_chay_luc"),
        "ly_do_huy_truoc_gio_chay": c.get("ly_do_huy_truoc_gio_chay"),
        "bao_xe_hong_luc": c.get("bao_xe_hong_luc"),
        "bao_xe_hong_mo_ta": c.get("bao_xe_hong_mo_ta"),
        "cot": cot_dieu_hanh(c, van_de),
        "van_de": van_de,
        "so_ve": them["so_ve"].get(cid, 0),
        "so_khach_tren_xe": them["so_khach_tren_xe"].get(cid, 0),
        "diem_cuoi": them["diem_cuoi"].get(cid),
        "phu_xe": them["phu_xe"].get(str(xe_chay), []) if xe_chay else [],
    }


def _them_cho_ds(ds: list[dict]) -> tuple[dict, dict]:
    xe_ids = sorted({str(c["xe_thuc_te_id"] or c["xe_id"]) for c in ds if c["xe_thuc_te_id"] or c["xe_id"]})
    return repo.thong_tin_them_cua_chuyen([str(c["id"]) for c in ds], xe_ids), nhan_su_repo.dem_hieu_luc_theo_xe(xe_ids)


def bang_dieu_hanh(nguoi_dung: NguoiDungHienTai) -> dict:
    """Chuyến đang diễn ra trong phạm vi người gọi, mỗi chuyến kèm cột: can_xu_ly (đang hoãn, chưa có xe, xe hỏng, quá giờ > 30 phút
    chưa xuất phát, gặp sự cố…) · cho_xuat_phat (trong 3 giờ tới, ổn) · dang_chay · da_xong (trong hôm nay). Chuyến quá giờ mà vừa gán
    xe vẫn ở bảng (cột Chờ xuất phát / Cần xử lý) cho tới khi phụ xe cho xe chạy."""
    bay_gio = _bay_gio()
    dau_ngay = datetime.datetime.combine(bay_gio.astimezone(MUI_GIO_VN).date(), datetime.time.min, tzinfo=MUI_GIO_VN)
    ds = repo.danh_sach_dieu_hanh(
        bay_gio, bay_gio + datetime.timedelta(hours=SO_GIO_SAP_XUAT_PHAT), bay_gio - datetime.timedelta(hours=SO_GIO_QUA_GIO_TOI_DA),
        dau_ngay, _pham_vi_tuyen(nguoi_dung),
    )
    them, nhan_su_xe = _them_cho_ds(ds)
    return {"bay_gio": bay_gio, "cac_chuyen": [_the_chuyen(c, bay_gio, nhan_su_xe, them) for c in ds]}


# ---------------------------------------------------------
# Tab "Tra cứu chuyến"
# ---------------------------------------------------------
SO_NGAY_TRA_CUU_TOI_DA = 92
GIOI_HAN_TRA_CUU = 500


def _bo_dau(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s or "").replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()


def tra_cuu(nguoi_dung: NguoiDungHienTai, tu_ngay: datetime.date, den_ngay: datetime.date, tuyen_id: str | None = None,
            trang_thai: str | None = None, tu_khoa: str | None = None) -> dict:
    """Chuyến khởi hành trong [tu_ngay, den_ngay] (giờ VN, gồm 2 đầu) thuộc tuyến phụ trách — mọi trạng thái, mới nhất trước. Từ khóa tìm
    trong mã chuyến, biển số (xe gốc + xe chạy thay, bỏ qua dấu cách / gạch), tuyến, điểm, lý do sự cố."""
    if den_ngay < tu_ngay:
        raise GiaTriLoi("Ngày kết thúc phải sau ngày bắt đầu")
    if (den_ngay - tu_ngay).days > SO_NGAY_TRA_CUU_TOI_DA:
        raise GiaTriLoi(f"Chỉ tra cứu tối đa {SO_NGAY_TRA_CUU_TOI_DA} ngày một lần")
    tu = datetime.datetime.combine(tu_ngay, datetime.time.min, tzinfo=MUI_GIO_VN)
    den = datetime.datetime.combine(den_ngay + datetime.timedelta(days=1), datetime.time.min, tzinfo=MUI_GIO_VN)
    ds = repo.tra_cuu_chuyen(tu, den, _pham_vi_tuyen(nguoi_dung), tuyen_id, trang_thai, GIOI_HAN_TRA_CUU + 1)
    con_nua = len(ds) > GIOI_HAN_TRA_CUU
    ds = ds[:GIOI_HAN_TRA_CUU]
    cac_tu = [t for t in _bo_dau((tu_khoa or "").strip()).split() if t]
    if cac_tu:
        def khop(c: dict) -> bool:
            chu = _bo_dau(" ".join(str(c.get(k) or "") for k in ("ma", "bien_so_xe", "bien_so_xe_thuc_te", "ma_tuyen", "ten_tuyen",
                                                                 "ten_diem_di", "ten_diem_den", "ly_do_su_co")))
            gon = "".join(ch for ch in chu if ch.isalnum())
            return all(t in chu or (len(t) >= 3 and "".join(ch for ch in t if ch.isalnum()) in gon) for t in cac_tu)
        ds = [c for c in ds if khop(c)]
    them, nhan_su_xe = _them_cho_ds(ds)
    bay_gio = _bay_gio()
    return {"cac_chuyen": [_the_chuyen(c, bay_gio, nhan_su_xe, them) for c in ds], "con_nua": con_nua}


def hanh_trinh_chuyen(nguoi_dung: NguoiDungHienTai, chuyen_id: str) -> dict:
    """Thông tin 1 chuyến + từng điểm theo đúng chiều chạy: giờ dự kiến, giờ phụ xe xác nhận tới (nếu đã tới) — cho hộp chi tiết ở tab
    Điều hành / Tra cứu."""
    from app.repositories import chuyen_xe_repository as chuyen_xe_repo
    from app.services import chuyen_xe_service

    c = _chuyen_trong_pham_vi(nguoi_dung, chuyen_id)
    chuyen_day_du = chuyen_xe_repo.tim_theo_id(chuyen_id)
    diem = chuyen_xe_service.diem_theo_chieu(chuyen_day_du)
    da_toi = {str(d["diem_don_tra_id"]): d["gio_thuc_te"] for d in chuyen_xe_repo.lay_diem_da_xac_nhan(chuyen_id)}
    them, nhan_su_xe = _them_cho_ds([c])
    return {
        **_the_chuyen(c, _bay_gio(), nhan_su_xe, them),
        "dien_bien": su_kien_repo.theo_chuyen(chuyen_id),
        "diem": [
            {
                "diem_don_tra_id": d["diem_don_tra_id"], "ten": d["ten"], "ten_khu_vuc": d.get("ten_khu_vuc"), "loai": d.get("loai"),
                "gio_du_kien": chuyen_xe_service.gio_du_kien_tai_diem(chuyen_day_du, diem, d),
                # điểm xuất phát không có dòng "đã tới" — giờ thực tế là lúc phụ xe xác nhận xuất phát
                "gio_thuc_te": da_toi.get(str(d["diem_don_tra_id"])) or (c["gio_xac_nhan_xuat_phat"] if i == 0 else None),
            }
            for i, d in enumerate(diem)
        ],
    }


# ---------------------------------------------------------------- trang Gán xe: theo đoạn ngày + phân trang (12/12/2026)
SO_DONG_CHU_TRINH_TOI_DA = 50

# Lọc theo tình trạng (chip). 1 chu trình có thể thuộc nhiều nhóm. "da_qua" = không còn chuyến nào chưa khởi hành (chỉ để quan sát).
_TINH_TRANG_CHU_TRINH = {
    "tat_ca": lambda ct: True,
    "can_chu_y": lambda ct: any(v["muc_do"] != "thong_tin" for v in ct["can_chu_y"]),
    "chua_gan": lambda ct: ct["con_chuyen_chua_chay"] and ct["trang_thai_gan"] != "da_gan",
    "dang_hoan": lambda ct: any(c["dang_hoan"] and c["trang_thai"] == "chua_khoi_hanh" for c in ct["cac_chuyen"]),
    "da_gan": lambda ct: ct["con_chuyen_chua_chay"] and ct["trang_thai_gan"] == "da_gan",
    "xe_thay": lambda ct: any(c["xe_thuc_te_id"] and c["trang_thai"] == "chua_khoi_hanh" for c in ct["cac_chuyen"]),
    "da_qua": lambda ct: not ct["con_chuyen_chua_chay"],
}


def _khop_tu_khoa_chu_trinh(ct: dict, tu_khoa: str | None) -> bool:
    cac_tu = [t for t in _bo_dau((tu_khoa or "").strip()).split() if t]
    if not cac_tu:
        return True
    chu = _bo_dau(" ".join(str(x or "") for x in [ct["ten_tuyen"], ct["ma_tuyen"], ct["ten_loai_xe"]]
                           + [c.get(k) for c in ct["cac_chuyen"] for k in ("ma", "bien_so_xe", "bien_so_xe_thuc_te", "ten_diem_di", "ten_diem_den")]))
    gon = "".join(ch for ch in chu if ch.isalnum())
    return all(t in chu or (len(t) >= 3 and "".join(ch for ch in t if ch.isalnum()) in gon) for t in cac_tu)


def danh_sach_chu_trinh_trang(nguoi_dung: NguoiDungHienTai, tu_ngay: datetime.date | None, den_ngay: datetime.date | None,
                              tuyen_id: str | None = None, loai_xe_id: str | None = None, tinh_trang: str = "tat_ca",
                              tu_khoa: str | None = None, trang: int = 1, so_dong: int = 10) -> dict:
    """Trang Gán xe: chu trình có chuyến đầu khởi hành trong [tu_ngay, den_ngay] (giờ VN; mặc định từ hôm nay, không giới hạn về sau)
    — gồm cả chu trình đã qua giờ / đã chạy để quan sát. Lọc + phân trang ở máy chủ; số đếm từng chip, loại xe và việc "Cần chú ý"
    tính trên cả khoảng (trước khi lọc chip / phân trang)."""
    if tinh_trang not in _TINH_TRANG_CHU_TRINH:
        raise GiaTriLoi("Tình trạng lọc không hợp lệ")
    if not 1 <= so_dong <= SO_DONG_CHU_TRINH_TOI_DA:
        raise GiaTriLoi(f"Số chu trình mỗi trang từ 1 đến {SO_DONG_CHU_TRINH_TOI_DA}")
    bay_gio = _bay_gio()
    tu_ngay = tu_ngay or bay_gio.astimezone(MUI_GIO_VN).date()
    if den_ngay and den_ngay < tu_ngay:
        raise GiaTriLoi("Ngày kết thúc phải từ ngày bắt đầu trở đi")
    tu = datetime.datetime.combine(tu_ngay, datetime.time.min, tzinfo=MUI_GIO_VN)
    den = datetime.datetime.combine(den_ngay + datetime.timedelta(days=1), datetime.time.min, tzinfo=MUI_GIO_VN) if den_ngay else None
    tuyen_ids = _pham_vi_tuyen(nguoi_dung)
    if tuyen_id:
        if tuyen_ids is not None and tuyen_id not in tuyen_ids:
            raise CamTruyCap("Tuyến này không thuộc phạm vi bạn phụ trách")
        tuyen_ids = [tuyen_id]

    theo_chu_trinh: dict = {}
    for c in repo.danh_sach_chuyen_theo_khoang(tu, den, tuyen_ids):
        theo_chu_trinh.setdefault(str(c["chu_trinh_id"]), []).append(c)
    xe_ids = {str(c["xe_thuc_te_id"] or c["xe_id"]) for ds in theo_chu_trinh.values() for c in ds if c["xe_thuc_te_id"] or c["xe_id"]}
    nhan_su_xe = nhan_su_repo.dem_hieu_luc_theo_xe(sorted(xe_ids))
    tat_ca = []
    for cac_chuyen in theo_chu_trinh.values():
        ct = _dung_chu_trinh(cac_chuyen, bay_gio, nhan_su_xe)
        ct["con_chuyen_chua_chay"] = any(c["trang_thai"] == "chua_khoi_hanh" for c in cac_chuyen)
        tat_ca.append(ct)

    loai_xe = sorted({(str(ct["loai_xe_id"]), ct["ten_loai_xe"]) for ct in tat_ca}, key=lambda x: x[1])
    nen = [ct for ct in tat_ca if (not loai_xe_id or str(ct["loai_xe_id"]) == str(loai_xe_id)) and _khop_tu_khoa_chu_trinh(ct, tu_khoa)]
    dem = {k: sum(1 for ct in nen if f(ct)) for k, f in _TINH_TRANG_CHU_TRINH.items()}
    viec = [
        {**v, "chu_trinh_id": ct["chu_trinh_id"], "ten_tuyen": ct["ten_tuyen"],
         "gio_khoi_hanh": v.get("gio_khoi_hanh") or ct["cac_chuyen"][0]["gio_khoi_hanh"],
         "chuyen_id": next((c["id"] for c in ct["cac_chuyen"] if c["ma"] == v.get("ma_chuyen")), None)}
        for ct in nen for v in ct["can_chu_y"]
    ]
    loc = [ct for ct in nen if _TINH_TRANG_CHU_TRINH[tinh_trang](ct)]
    tong = len(loc)
    trang = max(1, trang)
    return {
        "cac_chu_trinh": loc[(trang - 1) * so_dong: trang * so_dong],
        "tong": tong, "trang": trang, "so_dong": so_dong,
        "dem_tinh_trang": dem,
        "so_chua_gan": sum(1 for ct in tat_ca if _TINH_TRANG_CHU_TRINH["chua_gan"](ct)),
        "loai_xe": [{"id": i, "ten": t} for i, t in loai_xe],
        "viec_can_chu_y": viec,
        "tu_ngay": tu_ngay, "den_ngay": den_ngay,
    }
