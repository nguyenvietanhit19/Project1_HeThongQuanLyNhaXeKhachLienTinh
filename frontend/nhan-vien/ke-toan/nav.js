/*
 * Menu điều hướng cho các trang Kế toán. Khung sidebar dùng chung với Quản lý: nạp
 * frontend/nhan-vien/quan-ly/nav.js và tai-khoan.js TRƯỚC file này, rồi gọi
 *   renderSidebar(el, href, MENU_KE_TOAN, "Kế toán");
 * Thêm mục khi có trang mới.
 */

const MENU_KE_TOAN = [
  {
    label: "Tổng quan",
    href: "/nhan-vien/ke-toan/tong-quan.html",
    icon: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  },
  {
    label: "Hoàn tiền vé",
    href: "/nhan-vien/ke-toan/hoan-tien.html",
    icon: '<path d="M3 10h18M5 6h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z"/><path d="M9 14l-2 2 2 2M7 16h6"/>',
  },
  {
    label: "Chi bồi thường khiếu nại",
    href: "/nhan-vien/ke-toan/chi-khieu-nai.html",
    icon: '<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
  },
  {
    label: "Lịch sử chi tiền",
    href: "/nhan-vien/ke-toan/lich-su.html",
    icon: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
  },
];
