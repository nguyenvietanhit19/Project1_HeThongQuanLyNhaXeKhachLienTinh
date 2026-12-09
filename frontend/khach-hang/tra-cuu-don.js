/* tra-cuu-don.js — Trang tra cứu đơn gửi hàng cho khách (mở bằng QR trên biên nhận / nhãn: ?ma=DH-...).
   Gọi API công khai GET /gui-hang/tra-cuu/{ma}: chỉ có hành trình, văn phòng, hotline — không có tên / SĐT / cước. */

const TCD_TRANG_THAI = {
  cho_van_chuyen: { ten: "Đã nhận gửi, đang chờ xếp xe", mau: "cho" },
  da_len_xe: { ten: "Đang trên đường vận chuyển", mau: "di" },
  cho_lay: { ten: "Đã tới văn phòng nhận — mời nhận hàng", mau: "toi" },
  qua_han_luu_kho: { ten: "Đang lưu tại văn phòng nhận quá hạn", mau: "canh" },
  da_giao: { ten: "Đã giao thành công", mau: "xong" },
  da_huy: { ten: "Đơn đã hủy", mau: "huy" },
};

const tcdGio = (iso) => (iso
  ? new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric", hour12: false }).format(new Date(iso))
  : "");

/** Máy quét / người dùng có thể dán cả đường dẫn — lấy riêng mã vận đơn. */
function tcdLayMa(s) {
  const m = String(s ?? "").toUpperCase().match(/DH-\d{8}-[0-9A-F]{6}/);
  return m ? m[0] : String(s ?? "").trim().toUpperCase();
}

function tcdBuoc(d) {
  const huy = d.trang_thai === "da_huy";
  const buoc = [
    { ten: "Nhận gửi tại văn phòng", noi: d.ten_diem_gui, luc: d.ngay_tao },
    { ten: "Hàng lên xe, đang vận chuyển", noi: d.ten_tuyen, luc: d.thoi_gian_len_xe },
    { ten: "Tới văn phòng nhận", noi: d.ten_diem_nhan, luc: d.thoi_gian_den_diem_nhan },
    { ten: "Đã giao cho người nhận", noi: "", luc: d.ngay_giao },
  ];
  if (huy) return [buoc[0], { ten: "Đơn đã hủy tại văn phòng gửi", noi: "", luc: d.thoi_gian_huy, huy: true }];
  return buoc;
}

function tcdVe(d) {
  const tt = TCD_TRANG_THAI[d.trang_thai] || { ten: d.trang_thai, mau: "cho" };
  const buoc = tcdBuoc(d);
  // Bước hiện tại = bước cuối cùng đã có mốc giờ
  const hienTai = buoc.reduce((k, b, i) => (b.luc ? i : k), 0);
  const hang = [d.ten_loai_hang, d.so_kien > 1 ? `${d.so_kien} kiện` : ""].filter(Boolean).join(" · ");
  const coTheNhan = d.trang_thai === "cho_lay" || d.trang_thai === "qua_han_luu_kho";
  const hotline = d.sdt_diem_nhan
    ? `<a class="tcd-so" href="tel:${esc(d.sdt_diem_nhan)}">${esc(d.sdt_diem_nhan)}</a>`
    : `<a class="tcd-so" href="tel:${SO_HOTLINE}">${SO_HOTLINE}</a>`;

  return `
    <article class="tcd-the">
      <header class="tcd-the__dau">
        <div>
          <div class="tcd-nhan">Mã vận đơn</div>
          <div class="tcd-ma">${esc(d.ma_van_don)}</div>
        </div>
        <span class="tcd-trang-thai tcd-trang-thai--${tt.mau}">${esc(tt.ten)}</span>
      </header>

      <div class="tcd-lo-trinh">
        <div><div class="tcd-nhan">Gửi từ</div><strong>${esc(d.ten_diem_gui || "—")}</strong></div>
        <div class="tcd-mui" aria-hidden="true">➜</div>
        <div><div class="tcd-nhan">Nhận tại</div><strong>${esc(d.ten_diem_nhan || "—")}</strong></div>
      </div>
      ${hang ? `<div class="tcd-hang">${esc(hang)}</div>` : ""}

      <ol class="tcd-buoc">
        ${buoc.map((b, i) => `
          <li class="tcd-buoc__muc${b.luc ? " is-xong" : ""}${i === hienTai ? " is-hien-tai" : ""}${b.huy ? " is-huy" : ""}">
            <div class="tcd-buoc__ten">${esc(b.ten)}</div>
            ${b.noi ? `<div class="tcd-buoc__noi">${esc(b.noi)}</div>` : ""}
            ${b.luc ? `<div class="tcd-buoc__luc">${esc(tcdGio(b.luc))}</div>` : ""}
          </li>`).join("")}
      </ol>

      ${d.trang_thai !== "da_huy" ? `
      <div class="tcd-nhan-hang${coTheNhan ? " is-noi-bat" : ""}">
        <div class="tcd-nhan">Nơi nhận hàng</div>
        <strong>${esc(d.ten_diem_nhan || "—")}</strong>
        ${d.dia_chi_diem_nhan ? `<div>${esc(d.dia_chi_diem_nhan)}</div>` : ""}
        <div>Điện thoại văn phòng: ${hotline}</div>
        ${coTheNhan ? '<div class="tcd-nhac">Người nhận mang theo mã vận đơn (hoặc số điện thoại đã đăng ký) tới văn phòng để nhận hàng.</div>' : ""}
      </div>` : ""}
    </article>`;
}

async function tcdTraCuu(ma) {
  const ketQua = document.getElementById("tcdKetQua");
  if (!ma) {
    ketQua.innerHTML = "";
    return;
  }
  ketQua.innerHTML = '<div class="tcd-the tcd-the--cho">Đang tra cứu...</div>';
  try {
    const d = await apiGet(`/gui-hang/tra-cuu/${encodeURIComponent(ma)}`);
    ketQua.innerHTML = tcdVe(d);
  } catch (err) {
    ketQua.innerHTML = `<div class="tcd-the tcd-the--loi">
        <strong>Không tìm thấy đơn ${esc(ma)}</strong>
        <div>Kiểm tra lại mã trên biên nhận, hoặc gọi hotline <a class="tcd-so" href="tel:${SO_HOTLINE}">${SO_HOTLINE}</a>.</div>
      </div>`;
  }
}

(function khoiTao() {
  const o = document.getElementById("tcdMa");
  const ma = tcdLayMa(new URLSearchParams(location.search).get("ma") || "");
  o.value = ma;
  tcdTraCuu(ma);
  document.getElementById("tcdForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const moi = tcdLayMa(o.value);
    o.value = moi;
    history.replaceState(null, "", moi ? `?ma=${encodeURIComponent(moi)}` : location.pathname);
    tcdTraCuu(moi);
  });
})();
