/*
 * hanh-trinh-don.js — Hành trình chi tiết 1 đơn gửi hàng cho NHÂN VIÊN (gửi hàng, quản lý) — chốt 13/12/2026.
 * Chi tiết hơn trang khách tra cứu QR: chuyến + xe gốc / xe chạy thay, độ trễ, liên hệ tổ lái + điều độ viên,
 * giờ dự kiến VÀ thực tế ở từng điểm dừng, mọi diễn biến (của đơn và của chuyến) kèm người làm, lọc theo nguồn.
 *
 *   HanhTrinhDon.gan(el, h)   // h = GET /gui-hang/don-hang/{id}/hanh-trinh
 *
 * CSS: /shared/hanh-trinh-don.css (tiền tố htd-).
 */
const HanhTrinhDon = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const p2 = (n) => String(n).padStart(2, "0");
  // Giờ Việt Nam, dạng "14:05 13/12"
  function gio(iso) {
    if (!iso) return "";
    const d = new Date(new Date(iso).getTime() + 7 * 3600000);
    return `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())} ${p2(d.getUTCDate())}/${p2(d.getUTCMonth() + 1)}`;
  }
  function lech(phut) {
    if (phut === null || phut === undefined) return "";
    if (Math.abs(phut) <= 2) return '<span class="htd-lech htd-lech--dung">đúng giờ</span>';
    const h = Math.floor(Math.abs(phut) / 60), m = Math.abs(phut) % 60;
    const chu = h ? `${h} giờ${m ? ` ${m} phút` : ""}` : `${m} phút`;
    return phut > 0 ? `<span class="htd-lech htd-lech--tre">trễ ${chu}</span>` : `<span class="htd-lech htd-lech--som">sớm ${chu}</span>`;
  }
  const TRANG_THAI_CHUYEN = {
    chua_khoi_hanh: ["Chưa khởi hành", "xam"], dang_chay: ["Đang chạy", "tim"], gap_su_co: ["Gặp sự cố", "do"],
    hoan_thanh: ["Hoàn thành", "xanh"], da_huy: ["Đã hủy", "do"],
  };

  function veChuyen(h) {
    const c = h.chuyen;
    if (!c) return '<div class="htd-chuyen htd-chuyen--trong">Đơn chưa được xếp lên chuyến nào.</div>';
    const [ttTen, ttMau] = TRANG_THAI_CHUYEN[c.trang_thai] || [c.trang_thai, "xam"];
    const chip = [
      `<span class="htd-chip htd-chip--${ttMau}">${esc(ttTen)}</span>`,
      c.dang_hoan ? '<span class="htd-chip htd-chip--cam">Đang hoãn</span>' : "",
      c.trang_thai === "dang_chay" ? `<span class="htd-chip">${c.dang_di_chuyen ? "Xe đang di chuyển" : "Xe đang dừng"}</span>` : "",
    ].join("");
    const lienHe = (h.lien_he || []).map((n) => `
      <a class="htd-lh" href="tel:${esc(n.so_dien_thoai)}">
        <span class="htd-lh__vai">${esc(n.vai_tro)}</span>
        <span class="htd-lh__ten">${esc(n.ho_ten)}</span>
        <span class="htd-lh__so">${esc(n.so_dien_thoai)}</span>
      </a>`).join("");
    return `
      <div class="htd-chuyen">
        <div class="htd-chuyen__dau"><span class="htd-ma">${esc(c.ma_chuyen || "")}</span>${chip}</div>
        <dl class="htd-tt">
          <dt>Xe</dt><dd><b>${esc(c.bien_so_xe || "—")}</b>${c.bien_so_xe_goc ? ` <span class="htd-chip htd-chip--cam">chạy thay cho ${esc(c.bien_so_xe_goc)}</span>` : ""}</dd>
          <dt>Khởi hành</dt><dd>dự kiến ${esc(gio(c.gio_khoi_hanh))}${h.gio_xuat_phat ? ` · thực tế ${esc(gio(h.gio_xuat_phat))}` : ""}</dd>
          ${c.tre_phut !== null && c.tre_phut !== undefined ? `<dt>Tiến độ</dt><dd>${lech(c.tre_phut)} <span class="htd-phu">so với giờ dự kiến ở điểm gần nhất</span></dd>` : ""}
          ${h.han_giu_hang ? `<dt>Giữ hàng tới</dt><dd>${esc(gio(h.han_giu_hang))}</dd>` : ""}
        </dl>
        ${lienHe ? `<div class="htd-lhs">${lienHe}</div>` : ""}
      </div>`;
  }

  function veDiem(h) {
    const ds = h.cac_diem || [];
    if (!ds.length) return "";
    const iToi = h.trang_thai === "da_len_xe" && h.xe_dang_di_chuyen ? ds.findIndex((x) => !x.gio_thuc_te) : -1;
    return `
      <h5 class="htd-tieu-de">Các điểm dừng (${ds.length})</h5>
      <ol class="htd-diem">${ds.map((x, i) => {
        const cls = x.gio_thuc_te ? " is-qua" : i === iToi ? " is-toi" : "";
        const vai = x.vai_tro === "gui" ? '<span class="htd-vai">Điểm gửi</span>' : x.vai_tro === "nhan" ? '<span class="htd-vai">Điểm nhận</span>' : "";
        return `<li class="htd-diem__muc${cls}">
          <div class="htd-diem__ten">${esc(x.ten)} ${vai}${i === iToi ? ' <span class="htd-vai htd-vai--toi">Đang tới</span>' : ""}</div>
          <div class="htd-diem__gio">
            <span>${esc(x.ten_khu_vuc || "")}</span>
            <span>Dự kiến ${esc(gio(x.gio_du_kien))}</span>
            ${x.gio_thuc_te ? `<span><b>Thực tế ${esc(gio(x.gio_thuc_te))}</b> ${lech(x.tre_phut)}</span>` : ""}
          </div>
        </li>`;
      }).join("")}</ol>`;
  }

  function veMoc(h, loc) {
    const ds = (h.moc || []).filter((m) => loc === "tat_ca" || m.nguon === loc).slice().reverse();
    const dem = (k) => (h.moc || []).filter((m) => k === "tat_ca" || m.nguon === k).length;
    const chips = [["tat_ca", "Tất cả"], ["don", "Của đơn"], ["chuyen", "Của chuyến"]]
      .map(([k, t]) => `<button type="button" class="htd-loc${k === loc ? " is-chon" : ""}" data-htd-loc="${k}">${t} <b>${dem(k)}</b></button>`).join("");
    return `
      <h5 class="htd-tieu-de">Diễn biến <span class="htd-locs">${chips}</span></h5>
      ${ds.length ? `<ul class="htd-moc">${ds.map((m) => `
        <li class="htd-moc__muc is-${esc(m.muc)}">
          <div class="htd-moc__luc">${esc(gio(m.thoi_gian))}</div>
          <div>
            <div class="htd-moc__nd"><span class="htd-nguon htd-nguon--${esc(m.nguon)}">${m.nguon === "don" ? "Đơn" : "Chuyến"}</span>${esc(m.noi_dung)}</div>
            <div class="htd-phu">${esc(m.nguoi || "")}</div>
          </div>
        </li>`).join("")}</ul>` : '<p class="htd-phu">Chưa có diễn biến.</p>'}`;
  }

  function gan(el, h) {
    let loc = "tat_ca";
    const ve = () => {
      el.innerHTML = `<div class="htd">
        ${h.mo_ta_trang_thai ? `<div class="htd-mo-ta">${esc(h.mo_ta_trang_thai)}</div>` : ""}
        ${veChuyen(h)}${veDiem(h)}<div data-htd-moc>${veMoc(h, loc)}</div>
      </div>`;
    };
    ve();
    el.onclick = (e) => {
      const nut = e.target.closest("[data-htd-loc]");
      if (!nut) return;
      loc = nut.dataset.htdLoc;
      el.querySelector("[data-htd-moc]").innerHTML = veMoc(h, loc);
    };
  }

  return { gan, gio };
})();
