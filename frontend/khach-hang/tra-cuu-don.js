/* tra-cuu-don.js — Trang tra cứu đơn gửi hàng cho khách (mở bằng QR trên biên nhận / nhãn: ?ma=DH-...).
   Gọi API công khai GET /gui-hang/tra-cuu/{ma}: hành trình, xe, các điểm dừng, mốc — không có tên / SĐT / cước.
   Hành trình chi tiết (chốt 13/12/2026): 5 chặng, chặng "Đang vận chuyển" liệt kê từng điểm dừng giữa điểm gửi và điểm nhận
   (giờ xe đã qua / dự kiến), cập nhật real-time theo chủ đề "chuyen:<id>". */

const TCD_TRANG_THAI = {
  cho_van_chuyen: { ten: "Chờ xếp xe", mau: "cho" },
  da_len_xe: { ten: "Đang vận chuyển", mau: "di" },
  cho_lay: { ten: "Mời nhận hàng", mau: "toi" },
  qua_han_luu_kho: { ten: "Đang lưu kho", mau: "canh" },
  da_giao: { ten: "Đã giao", mau: "xong" },
  da_huy: { ten: "Đơn đã hủy", mau: "huy" },
};

// Giờ Việt Nam tự ghép (Intl "vi-VN" cho ngày–tháng dạng "13-12")
const tcdP2 = (n) => String(n).padStart(2, "0");
const tcdVN = (iso) => new Date(new Date(iso).getTime() + 7 * 3600000);
/** "14:05 13/12" — ngày ngắn để đọc nhanh trên điện thoại. */
const tcdGio = (iso) => {
  if (!iso) return "";
  const d = tcdVN(iso);
  return `${tcdP2(d.getUTCHours())}:${tcdP2(d.getUTCMinutes())} ${tcdP2(d.getUTCDate())}/${tcdP2(d.getUTCMonth() + 1)}`;
};
const tcdNgay = (iso) => {
  if (!iso) return "";
  const d = tcdVN(iso);
  return `${tcdP2(d.getUTCDate())}/${tcdP2(d.getUTCMonth() + 1)}/${d.getUTCFullYear()}`;
};

/** Máy quét / người dùng có thể dán cả đường dẫn — lấy riêng mã vận đơn. */
function tcdLayMa(s) {
  const m = String(s ?? "").toUpperCase().match(/DH-\d{8}-[0-9A-F]{6}/);
  return m ? m[0] : String(s ?? "").trim().toUpperCase();
}

/** Các điểm dừng của chặng vận chuyển: điểm xe đã qua (giờ thực tế), điểm kế tiếp (đang tới), còn lại dự kiến. */
function tcdVeDiem(d) {
  const ds = d.cac_diem || [];
  if (!ds.length) return "";
  const dangChay = d.trang_thai === "da_len_xe" && d.xe_dang_di_chuyen;
  const iToi = dangChay ? ds.findIndex((x) => !x.gio_thuc_te) : -1;
  return `<ol class="tcd-diem">${ds.map((x, i) => {
    const cls = x.gio_thuc_te ? " is-qua" : i === iToi ? " is-toi" : "";
    const vaiTro = x.vai_tro === "gui" ? "Điểm gửi" : x.vai_tro === "nhan" ? "Điểm nhận" : "";
    const gio = x.gio_thuc_te
      ? `${x.vai_tro === "gui" ? "Xuất phát" : "Đã qua"} ${tcdGio(x.gio_thuc_te)}`
      : `${i === iToi ? "Đang tới · " : ""}dự kiến khoảng ${tcdGio(x.gio_du_kien)}`;
    return `<li class="tcd-diem__muc${cls}${x.vai_tro ? " is-moc" : ""}">
        <div class="tcd-diem__ten">${esc(x.ten)}${vaiTro ? ` <span class="tcd-diem__vai">${vaiTro}</span>` : ""}</div>
        <div class="tcd-diem__phu">${x.ten_khu_vuc ? `${esc(x.ten_khu_vuc)} · ` : ""}${esc(gio)}</div>
      </li>`;
  }).join("")}</ol>`;
}

/** 5 chặng. Mỗi chặng: xong | hien_tai | loi | cho (chưa tới). */
function tcdChang(d) {
  const tt = d.trang_thai;
  const huyChuyen = tt === "da_len_xe" && d.trang_thai_chuyen === "da_huy";
  const suCo = tt === "da_len_xe" && d.trang_thai_chuyen === "gap_su_co";
  const toiNoi = ["cho_lay", "qua_han_luu_kho", "da_giao"].includes(tt);
  const xe = d.bien_so_xe ? `Xe ${d.bien_so_xe}` : "";

  if (tt === "da_huy") {
    return [
      { ten: `Nhận gửi tại ${d.ten_diem_gui || "văn phòng gửi"}`, luc: d.ngay_tao, tinh: "xong" },
      { ten: "Đơn đã hủy", luc: d.thoi_gian_huy, tinh: "loi" },
    ];
  }
  const chuaChay = tt === "da_len_xe" && !d.gio_xuat_phat && !huyChuyen;
  return [
    { ten: `Nhận gửi tại ${d.ten_diem_gui || "văn phòng gửi"}`, luc: d.ngay_tao, tinh: "xong" },
    {
      ten: "Chất hàng lên xe",
      luc: tt === "cho_van_chuyen" ? null : d.thoi_gian_len_xe,
      phu: tt === "cho_van_chuyen"
        ? "Đang chờ xếp vào chuyến xe phù hợp"
        : [xe, d.gio_khoi_hanh ? `chuyến khởi hành ${tcdGio(d.gio_khoi_hanh)}` : ""].filter(Boolean).join(" · ")
          + (chuaChay && d.chuyen_dang_hoan ? " · chuyến đang hoãn" : ""),
      tinh: tt === "cho_van_chuyen" ? "hien_tai" : chuaChay ? "hien_tai" : "xong",
    },
    {
      ten: huyChuyen ? "Chuyến bị hủy — hàng đang được chở về văn phòng gửi"
        : suCo ? "Xe tạm dừng do sự cố" : "Đang vận chuyển",
      luc: null,
      phu: tt === "da_len_xe" && !chuaChay && xe ? xe : "",
      diem: tt === "cho_van_chuyen" || huyChuyen ? "" : tcdVeDiem(d),
      tinh: huyChuyen || suCo ? "loi" : toiNoi ? "xong" : tt === "da_len_xe" && !chuaChay ? "hien_tai" : "cho",
    },
    {
      ten: `Tới ${d.ten_diem_nhan || "văn phòng nhận"}`,
      luc: d.thoi_gian_den_diem_nhan,
      phu: d.han_giu_hang
        ? (tt === "qua_han_luu_kho" ? "Đã quá hạn giữ hàng — vui lòng liên hệ văn phòng" : `Giữ hàng miễn phí tới ${tcdNgay(d.han_giu_hang)}`)
        : "",
      tinh: tt === "da_giao" ? "xong" : tt === "qua_han_luu_kho" ? "canh" : tt === "cho_lay" ? "hien_tai" : "cho",
    },
    { ten: "Đã giao cho người nhận", luc: d.ngay_giao, tinh: tt === "da_giao" ? "xong" : "cho" },
  ];
}

function tcdVe(d) {
  const tt = TCD_TRANG_THAI[d.trang_thai] || { ten: d.trang_thai, mau: "cho" };
  const chang = tcdChang(d);
  const hang = [d.ten_loai_hang, d.so_kien > 1 ? `${d.so_kien} kiện` : ""].filter(Boolean).join(" · ");
  const coTheNhan = d.trang_thai === "cho_lay" || d.trang_thai === "qua_han_luu_kho";
  // Ưu tiên hotline văn phòng nhận; văn phòng không có số thì hotline chung (data-hotline: tự đổi khi tải xong số mới)
  const so = d.sdt_diem_nhan || soHotline();
  const hotline = `<a class="tcd-so"${d.sdt_diem_nhan ? "" : " data-hotline"} href="tel:${esc(so)}">${esc(so)}</a>`;
  const moc = [...(d.moc || [])].reverse();

  return `
    <article class="tcd-the">
      <header class="tcd-the__dau">
        <div>
          <div class="tcd-nhan">Mã vận đơn</div>
          <div class="tcd-ma">${esc(d.ma_van_don)}</div>
        </div>
        <span class="tcd-trang-thai tcd-trang-thai--${tt.mau}">${esc(tt.ten)}</span>
      </header>
      ${d.mo_ta_trang_thai ? `<div class="tcd-mo-ta tcd-mo-ta--${tt.mau}">${esc(d.mo_ta_trang_thai)}</div>` : ""}

      <div class="tcd-lo-trinh">
        <div><div class="tcd-nhan">Gửi từ</div><strong>${esc(d.ten_diem_gui || "—")}</strong></div>
        <div class="tcd-mui" aria-hidden="true">➜</div>
        <div><div class="tcd-nhan">Nhận tại</div><strong>${esc(d.ten_diem_nhan || "—")}</strong></div>
      </div>
      ${hang || d.ten_tuyen ? `<div class="tcd-hang">${esc([d.ten_tuyen, hang].filter(Boolean).join(" · "))}</div>` : ""}

      <ol class="tcd-buoc">
        ${chang.map((c) => `
          <li class="tcd-buoc__muc is-${c.tinh}">
            <div class="tcd-buoc__ten">${esc(c.ten)}</div>
            ${c.luc ? `<div class="tcd-buoc__luc">${esc(tcdGio(c.luc))}</div>` : ""}
            ${c.phu ? `<div class="tcd-buoc__noi">${esc(c.phu)}</div>` : ""}
            ${c.diem || ""}
          </li>`).join("")}
      </ol>

      ${moc.length ? `
      <details class="tcd-moc"${d.trang_thai === "da_len_xe" ? " open" : ""}>
        <summary>Cập nhật hành trình (${moc.length})</summary>
        <ul>
          ${moc.map((m) => `<li class="tcd-moc__muc is-${esc(m.muc)}">
              <span class="tcd-moc__luc">${esc(tcdGio(m.thoi_gian))}</span>
              <span>${esc(m.noi_dung)}</span>
            </li>`).join("")}
        </ul>
      </details>` : ""}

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

async function tcdTraCuu(ma, { im = false } = {}) {
  const ketQua = document.getElementById("tcdKetQua");
  if (!ma) {
    ketQua.innerHTML = "";
    if (window.ThoiGianThuc) ThoiGianThuc.boTheoDoi("tcd");
    return;
  }
  if (!im) ketQua.innerHTML = '<div class="tcd-the tcd-the--cho">Đang tra cứu...</div>';
  try {
    const d = await apiGet(`/gui-hang/tra-cuu/${encodeURIComponent(ma)}`);
    const moMoc = ketQua.querySelector(".tcd-moc")?.open;
    ketQua.innerHTML = tcdVe(d);
    if (im && moMoc !== undefined) {
      const el = ketQua.querySelector(".tcd-moc");
      if (el) el.open = moMoc;
    }
    // Đơn còn đang đi thì theo dõi chuyến: phụ xe xác nhận điểm / dỡ hàng / báo sự cố → trang tự cập nhật
    if (window.ThoiGianThuc) {
      const conDi = d.chuyen_id && ["cho_van_chuyen", "da_len_xe"].includes(d.trang_thai);
      if (conDi) ThoiGianThuc.theoDoi("tcd", [`chuyen:${d.chuyen_id}`], () => tcdTraCuu(ma, { im: true }));
      else ThoiGianThuc.boTheoDoi("tcd");
    }
  } catch (err) {
    if (im) return;
    ketQua.innerHTML = `<div class="tcd-the tcd-the--loi">
        <strong>Không tìm thấy đơn ${esc(ma)}</strong>
        <div>Kiểm tra lại mã trên biên nhận, hoặc gọi hotline <a class="tcd-so" data-hotline href="tel:${esc(soHotline())}">${esc(soHotline())}</a>.</div>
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
