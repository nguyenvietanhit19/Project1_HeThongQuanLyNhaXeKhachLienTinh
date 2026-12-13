/*
 * Hotline CHUNG của nhà xe — quản lý sửa ở trang "Giao diện khách hàng" (bảng cau_hinh_he_thong, GET /cau-hinh/cong-khai).
 * Dùng chung cho trang khách hàng (thanh trên, tra cứu đơn), biên nhận gửi hàng, biên bản khiếu nại (gửi hàng + kế toán).
 * Hotline riêng từng văn phòng KHÔNG ở đây (lấy từ điểm đón / trả).
 *
 * Cách dùng:
 *   - soHotline(): số hiện tại (dùng ngay khi dựng HTML / in).
 *   - Phần tử có thuộc tính data-hotline tự được cập nhật chữ (và href="tel:" nếu là <a>) khi tải xong số mới.
 * Số được nhớ trong localStorage để lần sau hiện đúng ngay; chưa tải được thì dùng số mặc định — không bao giờ trống.
 * Nạp SAU api-client.js của trang (cần API_BASE_URL).
 */
(function () {
  const KHOA_NHO = "hotline_chung";
  const MAC_DINH = "0123459999";
  let so = MAC_DINH;
  try {
    so = localStorage.getItem(KHOA_NHO) || MAC_DINH;
  } catch (e) {
    /* trình duyệt chặn lưu trữ — dùng mặc định */
  }

  function apVaoTrang() {
    document.querySelectorAll("[data-hotline]").forEach((el) => {
      el.textContent = so;
      if (el.tagName === "A") el.href = `tel:${so}`;
    });
  }

  window.soHotline = () => so;
  window.apHotlineVaoTrang = apVaoTrang;

  window.taiHotline = fetch(`${API_BASE_URL}/cau-hinh/cong-khai`)
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => {
      if (!d || !d.hotline) return so;
      so = d.hotline;
      try {
        localStorage.setItem(KHOA_NHO, so);
      } catch (e) {
        /* bỏ qua */
      }
      apVaoTrang();
      return so;
    })
    .catch(() => so);
})();
