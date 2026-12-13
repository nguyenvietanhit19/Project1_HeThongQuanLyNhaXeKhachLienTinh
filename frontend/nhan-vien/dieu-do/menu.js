/*
 * Menu sidebar của khu Điều độ viên — dùng chung cho các trang. Nạp SAU nav.js, TRƯỚC script của trang.
 * 4 tab (chốt 29/11/2026): Tổng quan (nhìn nhanh) · Điều hành (việc đang diễn ra, xử lý sự cố) · Gán xe (lên kế hoạch những ngày tới)
 * · Tra cứu chuyến (xem lại chuyến đã qua).
 */
const MENU_DIEU_DO = [
  {
    label: "Tổng quan",
    href: "/nhan-vien/dieu-do/thong-ke.html",
    icon: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  },
  {
    label: "Điều hành",
    href: "/nhan-vien/dieu-do/dieu-hanh.html",
    icon: '<rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="11" rx="1.5"/><rect x="17" y="4" width="4" height="7" rx="1.5"/>',
  },
  {
    label: "Gán xe",
    href: "/nhan-vien/dieu-do/gan-xe.html",
    icon: '<rect x="3" y="5" width="18" height="11" rx="2.5"/><path d="M3 11h18M7 16v3M17 16v3"/><circle cx="7.5" cy="13.5" r="0.8"/><circle cx="16.5" cy="13.5" r="0.8"/>',
  },
  {
    label: "Tra cứu chuyến",
    href: "/nhan-vien/dieu-do/tra-cuu.html",
    icon: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/><path d="M8 11h6M11 8v6"/>',
  },
  {
    label: "Nhật ký của tôi",
    href: "/nhan-vien/dieu-do/nhat-ky.html",
    icon: '<path d="M8 6h12M8 12h12M8 18h12"/><path d="M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',
  },
];

// Chỉ điều độ viên dùng các trang này (quản lý giám sát ở trang của mình — chốt 29/11/2026); giữ tên hàm cho các trang đang gọi
const menuDieuDoCho = () => MENU_DIEU_DO;


/*
 * Khối "mã nhân viên + tuyến phụ trách" ngay trên nút tài khoản ở sidebar — mọi trang điều độ đều thấy (nav.js gọi sau khi vẽ sidebar).
 * Thu gọn sidebar thì khối này ẩn (CSS ở quan-ly/style.css); xem đầy đủ ở "Tài khoản của tôi".
 */
window.sauKhiVeSidebar = async function (sidebar) {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const khoiTk = sidebar.querySelector(".nv-sidebar__tai-khoan");
  if (!khoiTk) return;
  const khoi = document.createElement("div");
  khoi.className = "nv-phu-trach";
  khoi.hidden = true;
  khoiTk.before(khoi);
  try {
    const toi = await apiGet("/auth/toi");
    const tuyen = toi.tuyen_phu_trach || [];
    khoi.innerHTML = `
      ${toi.ma ? `<div class="nv-phu-trach__ma"><span>Mã nhân viên</span><b>${esc(toi.ma)}</b></div>` : ""}
      <div class="nv-phu-trach__tieu-de">Tuyến phụ trách${tuyen.length ? ` (${tuyen.length})` : ""}</div>
      ${tuyen.length
        ? `<ul>${tuyen.map((t) => `<li title="${esc(`${t.ma} · ${t.ten}`)}"><b>${esc(t.ma)}</b><span>${esc(t.ten)}</span></li>`).join("")}</ul>`
        : '<p class="nv-phu-trach__trong">Chưa được phân công — liên hệ quản lý.</p>'}`;
    khoi.hidden = false;
    const vaiTro = sidebar.querySelector("#topbar-vai-tro");
    if (vaiTro && toi.ma) vaiTro.textContent = `Điều độ viên · ${toi.ma}`;
  } catch (_) {
    khoi.remove(); // không tải được thì bỏ khối, trang vẫn dùng bình thường
  }
};
