"""Theo dõi hành trình đơn gửi hàng (chốt 13/12/2026) — hai phần dùng chung một cách diễn đạt:

1. `mo_ta_trang_thai(don)` / `cau_moc_don(...)` (app/utils/trang_thai_don.py): 1 câu nói rõ đơn đang ở đâu / chờ gì, dùng cả ở màn
   nhân viên (gửi hàng, phụ xe, quản lý) thay cho nhãn chung chung "Chờ chất / Đang trên xe / Đã dỡ".
2. `hanh_trinh_cong_khai(ma)`: dữ liệu cho trang khách tra cứu bằng QR — các điểm dừng từ điểm gửi tới điểm nhận (giờ dự kiến / thực tế),
   các mốc của đơn và các tình huống của chuyến (hoãn, sự cố, xe thay...) diễn đạt bằng CÂU SOẠN SẴN.

Trang công khai: KHÔNG đưa tên / SĐT người gửi, người nhận, cước, tên nhân viên, và KHÔNG đưa nguyên văn diễn biến nội bộ (phụ xe / điều độ
viên tự gõ) ra ngoài — chỉ dùng loại sự kiện để chọn câu.
"""

from datetime import timedelta

from app.repositories import chuyen_xe_repository as chuyen_xe_repo
from app.repositories import don_hang_repository as don_hang_repo
from app.repositories import nhan_su_van_hanh_repository as nhan_su_repo
from app.repositories import su_kien_chuyen_repository as su_kien_repo
from app.services.chuyen_xe_service import diem_theo_chieu, gio_du_kien_tai_diem
from app.utils.loi import KhongTimThay
from app.utils.trang_thai_don import cau_moc_don, mo_ta_trang_thai

SO_NGAY_GIU_HANG = 14  # quá mốc này hàng chuyển "hàng tồn" (job quet_hang_ton, UC-46)


# Loại diễn biến của chuyến → câu cho khách + mức (thuong | canh_bao | loi). Loại không có ở đây (gán / đổi xe, tình hình phụ xe tự gõ, ...)
# KHÔNG hiện cho khách.
_SU_KIEN_CONG_KHAI = {
    "bao_hoan": ("Chuyến bị hoãn, nhà xe đang sắp xếp xe", "canh_bao"),
    "bo_hoan": ("Chuyến hết hoãn, chuẩn bị xuất phát", "thuong"),
    "bao_xe_hong": ("Xe gặp trục trặc trước giờ chạy, nhà xe đang xử lý", "canh_bao"),
    "xe_da_sua_xong": ("Xe đã khắc phục xong, sẵn sàng chạy", "thuong"),
    "xac_nhan_xe_chay_duoc": ("Xe sẵn sàng chạy", "thuong"),
    "xe_chay_thay": ("Chuyến chuyển sang xe khác chạy thay", "canh_bao"),
    "bao_tre": ("Xe chạy chậm hơn dự kiến", "canh_bao"),
    "bao_su_co": ("Xe tạm dừng do sự cố, nhà xe đang xử lý", "loi"),
    "xe_thay_giua_duong": ("Nhà xe điều xe khác tới, hàng chuyển sang xe mới", "canh_bao"),
    "cho_chay_tiep": ("Xe tiếp tục hành trình", "thuong"),
    "huy_chuyen_quay_ve": ("Chuyến bị hủy giữa đường, hàng được chở về văn phòng gửi", "loi"),
}

def _cac_diem(chuyen: dict, d: dict) -> list[dict]:
    """Điểm dừng từ điểm gửi tới điểm nhận theo hướng xe chạy, kèm giờ thực tế (phụ xe xác nhận) / dự kiến. Giờ dự kiến của các điểm chưa
    tới được dời theo độ trễ ở điểm gần nhất đã tới (chỉ dời muộn hơn, không kéo sớm)."""
    ds = diem_theo_chieu(chuyen)
    ids = [str(x["diem_don_tra_id"]) for x in ds]
    i_gui = ids.index(str(d["diem_gui_id"])) if str(d["diem_gui_id"]) in ids else 0
    i_nhan = ids.index(str(d["diem_nhan_id"])) if str(d["diem_nhan_id"]) in ids else len(ds) - 1
    da_toi = {str(x["diem_don_tra_id"]): x["gio_thuc_te"] for x in chuyen_xe_repo.lay_diem_da_xac_nhan(str(chuyen["id"]))}
    if chuyen.get("gio_xac_nhan_xuat_phat") and ids and ids[0] not in da_toi:
        da_toi[ids[0]] = chuyen["gio_xac_nhan_xuat_phat"]
    tre = timedelta(0)
    kq = []
    for i, x in enumerate(ds):
        du_kien = gio_du_kien_tai_diem(chuyen, ds, x)
        thuc_te = da_toi.get(ids[i])
        if thuc_te:
            tre = max(timedelta(0), thuc_te - du_kien)
        lech = round((thuc_te - du_kien).total_seconds() / 60) if thuc_te else None
        if i_gui <= i <= i_nhan:
            kq.append({
                "ten": x["ten"], "ten_khu_vuc": x.get("ten_khu_vuc"), "loai": x.get("loai"),
                "gio_du_kien": du_kien + (tre if not thuc_te else timedelta(0)), "gio_thuc_te": thuc_te,
                "vai_tro": "gui" if i == i_gui else "nhan" if i == i_nhan else None,
                "tre_phut": lech,  # thực tế - dự kiến (phút, âm = sớm); None = chưa tới
            })
    return kq


_VAI_TRO = {"phu_xe": "Phụ xe", "dieu_do_vien": "Điều độ viên", "quan_ly": "Quản lý", "nhan_vien_gui_hang": "NV gửi hàng",
            "nhan_vien_quay_ve": "NV quầy vé", "ke_toan": "Kế toán"}
_CHUC_DANH = {"tai_xe": "Tài xế", "phu_xe": "Phụ xe"}


def _tim_don(ma_van_don: str) -> dict:
    d = don_hang_repo.tim_theo_ma_van_don(ma_van_don.strip().upper())
    if not d:
        raise KhongTimThay(f"Không tìm thấy đơn hàng với mã vận đơn: {ma_van_don}")
    return d


def _hanh_trinh(d: dict, noi_bo: bool) -> dict:
    """Lõi chung. noi_bo=False (khách): chỉ câu soạn sẵn. noi_bo=True (nhân viên): thêm người làm, nguyên văn diễn biến của chuyến,
    cả các diễn biến không hiện cho khách (gán / đổi xe...)."""
    moc = []
    for m in don_hang_repo.lay_lich_su_trang_thai(str(d["id"])):
        cau = cau_moc_don(m["tu_trang_thai"], m["den_trang_thai"], d)
        if not cau or (not noi_bo and not m["tu_trang_thai"]):  # khách: mốc tạo đơn đã là chặng "Nhận gửi"
            continue
        x = {"loai": f"don:{m['den_trang_thai']}", "thoi_gian": m["thoi_gian"], "noi_dung": cau[0], "muc": cau[1]}
        if noi_bo:
            x.update(nguon="don", nguoi=m.get("ten_nguoi_thuc_hien") or "Hệ thống tự động")
        moc.append(x)

    chuyen = chuyen_xe_repo.tim_theo_id(str(d["chuyen_id"])) if d.get("chuyen_id") else None
    cac_diem = []
    if chuyen:
        cac_diem = _cac_diem(chuyen, d)
        het = d.get("thoi_gian_den_diem_nhan")  # hàng đã dỡ thì chuyện của chuyến sau đó không còn liên quan
        if chuyen.get("gio_xac_nhan_xuat_phat"):
            x = {"loai": "chuyen:xuat_phat", "thoi_gian": chuyen["gio_xac_nhan_xuat_phat"], "noi_dung": "Xe xuất phát", "muc": "thuong"}
            if noi_bo:
                x.update(nguon="chuyen", nguoi="Phụ xe xác nhận")
            moc.append(x)
        for s in su_kien_repo.theo_chuyen(str(chuyen["id"])):
            if het and s["thoi_gian"] > het:
                continue
            cau = _SU_KIEN_CONG_KHAI.get(s["loai"])
            if noi_bo:
                nguoi = s.get("nguoi")
                moc.append({
                    "loai": f"chuyen:{s['loai']}", "thoi_gian": s["thoi_gian"], "noi_dung": s.get("noi_dung") or (cau[0] if cau else s["loai"]),
                    "muc": cau[1] if cau else "thuong", "nguon": "chuyen",
                    "nguoi": f"{nguoi} · {_VAI_TRO.get(s.get('vai_tro'), s.get('vai_tro') or '')}".rstrip(" ·") if nguoi else "Hệ thống tự động",
                })
            elif cau:
                moc.append({"loai": f"chuyen:{s['loai']}", "thoi_gian": s["thoi_gian"], "noi_dung": cau[0], "muc": cau[1]})
    moc.sort(key=lambda m: m["thoi_gian"])

    den = d.get("thoi_gian_den_diem_nhan")
    return {
        "mo_ta_trang_thai": mo_ta_trang_thai(d),
        "gio_xuat_phat": chuyen.get("gio_xac_nhan_xuat_phat") if chuyen else None,
        "xe_dang_di_chuyen": bool(chuyen and chuyen.get("dang_di_chuyen")),
        "han_giu_hang": den + timedelta(days=SO_NGAY_GIU_HANG) if den and d["trang_thai"] in ("cho_lay", "qua_han_luu_kho") else None,
        "cac_diem": cac_diem,
        "moc": moc,
        "_chuyen": chuyen,
    }


def hanh_trinh_cong_khai(ma_van_don: str) -> dict:
    d = _tim_don(ma_van_don)
    h = _hanh_trinh(d, noi_bo=False)
    h.pop("_chuyen")
    return {**d, **h}


def hanh_trinh_noi_bo(d: dict) -> dict:
    """Hành trình cho nhân viên (gửi hàng, quản lý) — chi tiết hơn trang khách: chuyến + xe gốc / xe chạy thay, độ trễ, liên hệ tổ lái và
    điều độ viên tuyến, giờ dự kiến và thực tế ở từng điểm, mọi diễn biến kèm người làm. Gọi SAU khi đã kiểm tra quyền xem đơn."""
    h = _hanh_trinh(d, noi_bo=True)
    c = h.pop("_chuyen")
    chuyen, lien_he = None, []
    if c:
        tre = [x["tre_phut"] for x in h["cac_diem"] if x.get("tre_phut") is not None]
        chuyen = {
            "ma_chuyen": d.get("ma_chuyen"), "trang_thai": c.get("trang_thai"), "dang_hoan": bool(c.get("dang_hoan")),
            "dang_di_chuyen": bool(c.get("dang_di_chuyen")), "gio_khoi_hanh": c.get("gio_khoi_hanh"),
            "bien_so_xe": d.get("bien_so_xe"),
            "bien_so_xe_goc": chuyen_xe_repo.lay_ten_tuyen_va_bien_so(c["tuyen_id"], c["xe_id"])["bien_so"] if c.get("xe_thuc_te_id") else None,
            "tre_phut": tre[-1] if tre else None,  # so với giờ dự kiến ở điểm gần nhất xe đã qua
        }
        # Tổ lái theo biên chế xe gốc (xe hỏng giữa đường thì tổ lái chuyển sang xe thay) + điều độ viên tuyến
        for b in nhan_su_repo.danh_sach_bien_che_theo_xe(str(c["xe_id"])):
            if b.get("trang_thai") == "dang_hoat_dong" and b.get("so_dien_thoai"):
                lien_he.append({"vai_tro": _CHUC_DANH.get(b.get("chuc_danh"), b.get("chuc_danh")), "ho_ten": b["ho_ten"], "so_dien_thoai": b["so_dien_thoai"]})
        for n in su_kien_repo.dieu_do_vien_lien_he(str(c["tuyen_id"])):
            if n.get("so_dien_thoai"):
                lien_he.append({"vai_tro": "Điều độ viên", "ho_ten": n["ho_ten"], "so_dien_thoai": n["so_dien_thoai"]})
    return {**h, "trang_thai": d["trang_thai"], "ten_diem_gui": d.get("ten_diem_gui"), "ten_diem_nhan": d.get("ten_diem_nhan"),
            "chuyen": chuyen, "lien_he": lien_he}
