"""Trang Thống kê của nhân viên quầy vé (NGHIEP_VU.md mục 8.4, chốt 08/12/2026) — thay trang Tổng quan + Thống kê cũ.

3 tab, mỗi tab 1 lần gọi API: Tổng quan (việc cần xử lý hôm nay + số chính của kỳ), Thu tiền & đối soát (chốt ca), Bán vé.
Phạm vi: "van_phong" (cả văn phòng) hoặc "cua_toi" (việc chính mình làm). Kỳ + kỳ so sánh dùng chung quy ước với trang thống kê
của quản lý. Quy ước tính: xem đầu file repositories/thong_ke_quay_repository.py.
"""

from datetime import date

from app.repositories import thong_ke_quay_repository as repo
from app.services.quay_ve_service import lay_van_phong
from app.services.thong_ke_quan_ly_service import xac_dinh_ky
from app.utils.loi import GiaTriLoi

CAC_TAB = ("tong-quan", "thu-tien", "ban-ve")
CAC_PHAM_VI = ("van_phong", "cua_toi")
KHOAN_THU_MOI_TRANG = 20
KHOAN_THU_TOI_DA = 5000  # xuất Excel cả kỳ


def _chuan_bi(nguoi_dung, pham_vi: str, tu_ngay: date, den_ngay: date, so_sanh_tu: date | None, so_sanh_den: date | None):
    if pham_vi not in CAC_PHAM_VI:
        raise GiaTriLoi("Phạm vi không hợp lệ")
    vp = lay_van_phong(nguoi_dung)
    ky = xac_dinh_ky(tu_ngay, den_ngay, so_sanh_tu, so_sanh_den)
    nv = str(nguoi_dung.id) if pham_vi == "cua_toi" else None
    p = {"tu": ky["tu_ngay"], "den": ky["den_ngay"], "vp": str(vp["id"]), "nv": nv}
    truoc = {**p, "tu": ky["so_sanh_tu"], "den": ky["so_sanh_den"]}
    return vp, ky, p, truoc


def thong_ke(nguoi_dung, tab: str, tu_ngay: date, den_ngay: date, so_sanh_tu: date | None = None,
             so_sanh_den: date | None = None, pham_vi: str = "van_phong") -> dict:
    if tab not in CAC_TAB:
        raise GiaTriLoi("Nhóm thống kê không hợp lệ")
    vp, ky, p, truoc = _chuan_bi(nguoi_dung, pham_vi, tu_ngay, den_ngay, so_sanh_tu, so_sanh_den)
    chung = {"ky": ky, "pham_vi": pham_vi, "van_phong": {"id": str(vp["id"]), "ten": vp.get("ten")}}
    if tab == "tong-quan":
        return {
            **chung,
            "thu": {"hien_tai": repo.tong_thu(p), "truoc": repo.tong_thu(truoc)},
            "ban": {"hien_tai": repo.tong_ban(p), "truoc": repo.tong_ban(truoc)},
            "dang_cho": repo.tong_dang_cho(p),
            "cho_thu_hom_nay": repo.cho_thu_hom_nay(p),
            "chuyen_hom_nay": repo.chuyen_hom_nay(p),
            "chuoi_thu": repo.chuoi_thu(p, ky["don_vi"]),
        }
    if tab == "thu-tien":
        return {
            **chung,
            "thu": {"hien_tai": repo.tong_thu(p), "truoc": repo.tong_thu(truoc)},
            "chuoi_thu": repo.chuoi_thu(p, ky["don_vi"]),
            "theo_nhan_vien": repo.thu_theo_nhan_vien(p),
            "khoan_thu": repo.khoan_thu(p, 1, KHOAN_THU_MOI_TRANG),
        }
    return {
        **chung,
        "ban": {"hien_tai": repo.tong_ban(p), "truoc": repo.tong_ban(truoc)},
        "theo_kenh": repo.ban_theo_kenh(p),
        "theo_gio": repo.ban_theo_gio(p),
        "theo_tuyen": repo.ban_theo_tuyen(p),
        "theo_nhan_vien": repo.ban_theo_nhan_vien(p),
    }


def khoan_thu(nguoi_dung, tu_ngay: date, den_ngay: date, trang: int = 1, kich_thuoc_trang: int = KHOAN_THU_MOI_TRANG,
              pham_vi: str = "van_phong") -> dict:
    """Từng lượt thu tiền trong kỳ (phân trang; xuất Excel lấy tối đa KHOAN_THU_TOI_DA dòng)."""
    if trang < 1 or not 1 <= kich_thuoc_trang <= KHOAN_THU_TOI_DA:
        raise GiaTriLoi("Phân trang không hợp lệ")
    _, ky, p, _ = _chuan_bi(nguoi_dung, pham_vi, tu_ngay, den_ngay, None, None)
    return {**repo.khoan_thu(p, trang, kich_thuoc_trang), "trang": trang, "kich_thuoc_trang": kich_thuoc_trang}
