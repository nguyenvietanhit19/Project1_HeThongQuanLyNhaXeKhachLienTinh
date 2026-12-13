"""Câu mô tả trạng thái đơn gửi hàng cho nhân viên (chốt 13/12/2026): thay nhãn chung chung "Chờ chất / Đang trên xe / Đã dỡ" bằng 1 câu
nói rõ đơn đang ở đâu, chờ gì. Hàm thuần (không đụng DB) — schema DonHangResponse / HangHoaResponse gọi qua computed_field."""

from datetime import datetime
from zoneinfo import ZoneInfo

MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")


def _gio(t: datetime | None) -> str:
    return t.astimezone(MUI_GIO_VN).strftime("%H:%M %d/%m") if t else ""


def mo_ta_trang_thai(d: dict) -> str:
    """1 câu mô tả trạng thái đơn cho nhân viên — hàm thuần, thiếu trường nào thì bỏ phần đó."""
    tt = d.get("trang_thai")
    xe = f" {d['bien_so_xe']}" if d.get("bien_so_xe") else ""
    gui, nhan = d.get("ten_diem_gui") or "văn phòng gửi", d.get("ten_diem_nhan") or "văn phòng nhận"
    if tt == "cho_van_chuyen":
        return f"Chờ xếp xe tại {gui}"
    if tt == "da_len_xe":
        tt_chuyen = d.get("trang_thai_chuyen")
        if tt_chuyen == "chua_khoi_hanh":
            cau = f"Đã chất lên xe{xe} · chờ xuất phát {_gio(d.get('gio_khoi_hanh'))}".rstrip(" ·")
            return cau + (" · chuyến đang hoãn" if d.get("chuyen_dang_hoan") else "")
        if tt_chuyen == "gap_su_co":
            return f"Trên xe{xe} · xe đang dừng do sự cố"
        if tt_chuyen == "da_huy":
            return f"Trên xe{xe} · chuyến đã hủy, đang chở về {gui}"
        return f"Đang trên xe{xe}, sẽ dỡ tại {nhan}"
    if tt == "cho_lay":
        luc = _gio(d.get("thoi_gian_den_diem_nhan"))
        return f"Đã dỡ tại {nhan}{f' lúc {luc}' if luc else ''} · chờ người nhận"
    if tt == "qua_han_luu_kho":
        tu = d.get("thoi_gian_den_diem_nhan")
        return f"Hàng tồn tại {nhan}" + (f" (tới từ {tu.astimezone(MUI_GIO_VN).strftime('%d/%m')})" if tu else "")
    if tt == "da_giao":
        luc = _gio(d.get("ngay_giao"))
        return f"Đã giao cho người nhận{f' lúc {luc}' if luc else ''}"
    if tt == "da_huy":
        return "Đơn đã hủy"
    return tt or ""


def cau_moc_don(tu: str | None, den: str, d: dict) -> tuple[str, str] | None:
    """Câu cho 1 mốc đổi trạng thái của đơn + mức (thuong | canh_bao | loi). Dùng chung cho trang khách (QR) và timeline nhân viên."""
    gui, nhan = d.get("ten_diem_gui") or "văn phòng gửi", d.get("ten_diem_nhan") or "văn phòng nhận"
    if tu is None:
        return f"Nhận gửi tại {gui}", "thuong"
    if den == "da_len_xe" and tu == "cho_van_chuyen":
        return "Hàng đã được chất lên xe", "thuong"
    if den == "cho_van_chuyen" and tu == "da_len_xe":
        return f"Hàng được dỡ lại tại {gui}, chờ xếp chuyến khác", "canh_bao"
    if den == "cho_van_chuyen":
        return f"Hàng được nhận lại tại {gui}, chờ xếp chuyến khác", "canh_bao"
    if den == "cho_lay":
        return f"Đã dỡ hàng tại {nhan}", "thuong"
    if den == "qua_han_luu_kho":
        return f"Quá hạn giữ hàng — hàng đang lưu kho tại {nhan}", "canh_bao"
    if den == "da_giao":
        return "Đã giao cho người nhận", "thuong"
    if den == "da_huy":
        return "Đơn đã hủy", "loi"
    return None


def gan_mo_ta_moc(ds: list[dict], d: dict) -> list[dict]:
    """Thêm `mo_ta` + `muc` vào từng mốc lịch sử trạng thái (timeline nhân viên)."""
    for m in ds:
        cau = cau_moc_don(m.get("tu_trang_thai"), m["den_trang_thai"], d)
        m["mo_ta"], m["muc"] = cau if cau else (None, None)
    return ds
