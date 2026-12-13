/* bien-ban.js — hàm phụ trợ để trang kế toán dùng lại gui-hang/bien-ban-khieu-nai.js (dungBienBanKhieuNai).
 * Các hàm dưới đây giống gui-hang/core.js + api-client.js; sửa bên đó thì sửa cả đây.
 * Nạp file này TRƯỚC /nhan-vien/gui-hang/bien-ban-khieu-nai.js.
 */
function escapeHtml(giaTri) {
  if (giaTri === null || giaTri === undefined) return "";
  return String(giaTri).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function dinhDangThoiGian(iso) {
  if (!iso) return "--";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "--";
  const p = n => String(n).padStart(2, "0");
  return `${p(d.getHours())}:${p(d.getMinutes())} ${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`;
}
function dinhDangTien(so) { return `${Number(so || 0).toLocaleString("vi-VN")} đ`; }
function dinhDangKg(so) { return `${Number(so || 0).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} kg`; }
function laCod(d) { return d.phuong_thuc_thanh_toan === "cod_nguoi_nhan_tra"; }
function kichThuocHang(d) { return d.dai_cm && d.rong_cm && d.cao_cm ? ` (${d.dai_cm}×${d.rong_cm}×${d.cao_cm} cm)` : ""; }
function soKien(d) { return Number(d.so_kien) > 1 ? Number(d.so_kien) : 1; }
function tenHang(d) { const loai = d.ten_loai_hang || "Hàng hóa"; return d.mo_ta_hang ? `${loai}: ${d.mo_ta_hang}` : loai; }
function moTaHang(d) { return `${tenHang(d)} — ${dinhDangKg(d.can_nang_kg)}${kichThuocHang(d)}${soKien(d) > 1 ? ` · ${soKien(d)} kiện` : ""}`; }
const SO_HOTLINE_NHA_XE = "0123459999";

/** In biên bản trong một iframe ẩn (chỉ có biên bản + CSS biên bản), rồi gỡ iframe. */
function inBienBanKeToan(don, bb) {
  const khung = document.createElement("iframe");
  khung.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0;";
  khung.srcdoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><title>Biên bản ${escapeHtml(bb.so_bien_ban)}</title>
    <link rel="stylesheet" href="/nhan-vien/ke-toan/bien-ban.css"></head>
    <body><div class="bb-in">${dungBienBanKhieuNai(don, bb)}</div></body></html>`;
  khung.onload = () => {
    const w = khung.contentWindow;
    w.addEventListener("afterprint", () => setTimeout(() => khung.remove(), 0));
    setTimeout(() => w.print(), 200);
  };
  document.body.appendChild(khung);
}
