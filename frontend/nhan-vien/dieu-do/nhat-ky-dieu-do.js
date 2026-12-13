/*
 * Nhật ký thao tác điều độ (chốt 13/12/2026) — dùng chung cho 2 trang:
 * - /nhan-vien/dieu-do/nhat-ky.html: điều độ viên xem thao tác của chính mình (GET /dieu-do/nhat-ky)
 * - /nhan-vien/quan-ly/nhat-ky-dieu-do.html: quản lý xem toàn bộ, lọc theo điều độ viên (GET /quan-ly/nhat-ky-dieu-do)
 * Chỉ xem: không sửa / xóa được dòng nào (DB chặn bằng trigger). Dòng hủy chuyến bấm vào để xem ảnh chụp chi tiết lúc hủy.
 *
 *   NhatKyDieuDo.gan(gocEl, { duongDan: "/dieu-do/nhat-ky", laQuanLy: false })
 */
const NhatKyDieuDo = (() => {
  const SO_DONG = 50;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const gio = (iso, giay) => (iso ? new Date(iso).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", ...(giay ? { second: "2-digit" } : {}) }) : "");
  const tien = (n) => `${Number(n || 0).toLocaleString("vi-VN")}đ`;
  const MAU = {
    huy_truoc_gio_chay: "pill--do", huy_chuyen_quay_ve: "pill--do", go_xe: "pill--do",
    gan_xe: "pill--success", doi_xe: "pill--diem-dung", xe_chay_thay: "pill--diem-dung", xe_thay_giua_duong: "pill--diem-dung", tra_xe_goc: "pill--khu-vuc",
    bao_hoan: "pill--gia-vinh-vien", bo_hoan: "pill--khu-vuc",
  };
  const NHAN_PT = { tien_mat: "tiền mặt", chuyen_khoan: "chuyển khoản" };
  const NHAN_TT = { da_thanh_toan: "đã trả tiền", da_len_xe: "đã lên xe", giu_cho: "giữ chỗ chưa trả" };

  function htmlChiTiet(ct) {
    const bangVe = (ds, coTien) => `
      <table class="nkdd-bang">
        <thead><tr><th>Vé</th><th>Ghế</th><th>Khách</th><th>SĐT</th><th>Trước khi hủy</th>${coTien ? "<th>Số tiền</th><th>Hoàn</th>" : ""}</tr></thead>
        <tbody>${ds.map((v) => `<tr><td><b>${esc(v.ma_ve)}</b></td><td>${esc(v.so_ghe || "")}</td><td>${esc(v.ho_ten || "")}</td><td>${esc(v.so_dien_thoai || "")}</td>
          <td>${esc(NHAN_TT[v.trang_thai_truoc] || v.trang_thai_truoc || "")}</td>
          ${coTien ? `<td>${tien(v.gia)} <span class="nv-text-phu">${esc(NHAN_PT[v.phuong_thuc_thanh_toan] || "")}</span></td>
          <td>${v.cach_hoan === "vnpay_tu_dong" ? '<span class="pill pill--success">VNPay tự động</span>' : '<span class="pill pill--xam">Chờ kế toán</span>'}</td>` : ""}</tr>`).join("")}</tbody>
      </table>`;
    return `
      <div class="nkdd-ct">
        <p><b>Lý do:</b> ${esc(ct.ly_do || "")}</p>
        <p><b>Vé hoàn 100%:</b> ${(ct.ve_hoan || []).length} vé · tổng ${tien(ct.tong_tien_hoan)} · ${ct.so_hoan_vnpay || 0} vé hoàn ngay qua VNPay, còn lại chờ kế toán</p>
        ${(ct.ve_hoan || []).length ? bangVe(ct.ve_hoan, true) : ""}
        ${(ct.ve_huy_khong_hoan || []).length ? `<p><b>Vé bị hủy không phát sinh hoàn:</b> ${ct.ve_huy_khong_hoan.length} vé</p>${bangVe(ct.ve_huy_khong_hoan, false)}` : ""}
        ${(ct.don_hang || []).length ? `<p><b>Đơn hàng đang trên xe lúc hủy:</b> ${ct.don_hang.map((d) => `${esc(d.ma_van_don)} (${esc(d.ten_diem_gui || "")} → ${esc(d.ten_diem_nhan || "")})`).join(", ")}</p>` : ""}
      </div>`;
  }

  function gan(goc, { duongDan, laQuanLy }) {
    goc.innerHTML = `
      <div class="cy-loc nkdd-loc">
        <div class="cy-loc__truong"><label class="nv-label" for="nkdd-tim">Tìm</label>
          <input class="input-field" type="search" id="nkdd-tim" placeholder="Mã chuyến, tuyến, biển số, nội dung..." autocomplete="off" /></div>
        <div class="cy-loc__truong"><label class="nv-label" for="nkdd-tu">Từ ngày</label><input class="input-field" type="date" id="nkdd-tu" /></div>
        <div class="cy-loc__truong"><label class="nv-label" for="nkdd-den">Đến ngày</label><input class="input-field" type="date" id="nkdd-den" /></div>
        <div class="cy-loc__truong"><label class="nv-label" for="nkdd-hd">Hành động</label><select class="input-field" id="nkdd-hd"><option value="">Tất cả</option></select></div>
        ${laQuanLy ? '<div class="cy-loc__truong"><label class="nv-label" for="nkdd-nguoi">Điều độ viên</label><select class="input-field" id="nkdd-nguoi"><option value="">Tất cả</option></select></div>' : ""}
        <button class="nv-btn-secondary cy-loc__xoa" id="nkdd-xoa" type="button">Xóa lọc</button>
      </div>
      <div class="text-error" id="nkdd-loi" hidden></div>
      <div id="nkdd-bang">Đang tải...</div>
      <div class="nkdd-phan-trang" id="nkdd-pt" hidden>
        <span class="nv-text-phu" id="nkdd-pt-tt"></span>
        <span><button class="nv-btn-secondary" id="nkdd-truoc" type="button">❮ Trước</button>
        <span class="nv-text-phu" id="nkdd-pt-so"></span>
        <button class="nv-btn-secondary" id="nkdd-sau" type="button">Tiếp ❯</button></span>
      </div>`;
    const $ = (id) => goc.querySelector("#" + id);
    const o = { tim: $("nkdd-tim"), tu: $("nkdd-tu"), den: $("nkdd-den"), hd: $("nkdd-hd"), nguoi: $("nkdd-nguoi") };
    let trang = 1, soTrang = 1, dsHienTai = [], henTim = null;
    const mo = new Set();

    apiGet(`${duongDan}/tuy-chon-loc`).then((tc) => {
      o.hd.innerHTML = '<option value="">Tất cả</option>' + tc.hanh_dong.map((h) => `<option value="${esc(h.gia_tri)}">${esc(h.nhan)}</option>`).join("");
      if (o.nguoi) o.nguoi.innerHTML = '<option value="">Tất cả</option>' + tc.nguoi_thuc_hien.map((n) => `<option value="${esc(n.id)}">${esc(n.ma ? `${n.ma} — ` : "")}${esc(n.ho_ten)}</option>`).join("");
    }).catch(() => {});

    function veBang() {
      const bang = $("nkdd-bang");
      if (!dsHienTai.length) { bang.innerHTML = '<div class="nv-table__empty">Không có thao tác nào khớp bộ lọc.</div>'; return; }
      bang.innerHTML = `
        <div class="nv-table-wrap"><table class="nv-table nkdd-table">
          <thead><tr><th>Thời gian</th>${laQuanLy ? "<th>Điều độ viên</th>" : ""}<th>Hành động</th><th>Chuyến</th><th>Nội dung</th></tr></thead>
          <tbody>${dsHienTai.map((r) => `
            <tr data-id="${esc(r.id)}"${r.chi_tiet ? ' class="nkdd-co-ct" tabindex="0" title="Bấm để xem chi tiết lúc hủy"' : ""}>
              <td class="nkdd-gio">${esc(gio(r.thoi_gian, true))}</td>
              ${laQuanLy ? `<td><strong>${esc(r.ten_nguoi)}</strong>${r.ma_nguoi ? `<br><span class="nv-text-phu">${esc(r.ma_nguoi)}</span>` : ""}</td>` : ""}
              <td><span class="pill ${MAU[r.hanh_dong] || "pill--xam"}">${esc(r.nhan_hanh_dong)}</span></td>
              <td>${r.ma_chuyen ? `<b class="nkdd-ma">${esc(r.ma_chuyen)}</b><br>` : ""}<span class="nv-text-phu">${esc([r.ma_tuyen, r.gio_khoi_hanh ? `chạy ${gio(r.gio_khoi_hanh)}` : "", r.bien_so_xe ? `xe ${r.bien_so_xe}` : ""].filter(Boolean).join(" · "))}</span></td>
              <td class="nkdd-nd">${esc(r.noi_dung)}${r.chi_tiet ? `<br><span class="nkdd-xem">${mo.has(String(r.id)) ? "▾ Ẩn chi tiết" : "▸ Xem chi tiết lúc hủy"}</span>` : ""}</td>
            </tr>
            ${r.chi_tiet && mo.has(String(r.id)) ? `<tr class="nv-table__hang-chi-tiet"><td colspan="${laQuanLy ? 5 : 4}">${htmlChiTiet(r.chi_tiet)}</td></tr>` : ""}`).join("")}
          </tbody></table></div>`;
    }

    async function tai() {
      $("nkdd-loi").hidden = true;
      const p = new URLSearchParams({ trang, so_dong: SO_DONG });
      if (o.tim.value.trim()) p.set("tim", o.tim.value.trim());
      if (o.tu.value) p.set("tu_ngay", o.tu.value);
      if (o.den.value) p.set("den_ngay", o.den.value);
      if (o.hd.value) p.set("hanh_dong", o.hd.value);
      if (o.nguoi && o.nguoi.value) p.set("nguoi_id", o.nguoi.value);
      try {
        const kq = await apiGet(`${duongDan}?${p}`);
        dsHienTai = kq.items;
        soTrang = kq.so_trang;
        const so = document.getElementById("stat-so-luong");
        if (so) so.textContent = kq.tong;
        veBang();
        const pt = $("nkdd-pt");
        pt.hidden = kq.tong === 0;
        $("nkdd-pt-tt").textContent = kq.tong ? `Hiển thị ${(kq.trang - 1) * kq.so_dong + 1}–${Math.min(kq.trang * kq.so_dong, kq.tong)} / ${kq.tong} dòng` : "";
        $("nkdd-pt-so").textContent = `Trang ${kq.trang}/${Math.max(kq.so_trang, 1)}`;
        $("nkdd-truoc").disabled = kq.trang <= 1;
        $("nkdd-sau").disabled = kq.trang >= kq.so_trang;
      } catch (err) {
        $("nkdd-bang").innerHTML = "";
        $("nkdd-loi").textContent = err.message;
        $("nkdd-loi").hidden = false;
      }
    }

    const locLai = () => { trang = 1; tai(); };
    [o.tu, o.den, o.hd, o.nguoi].filter(Boolean).forEach((x) => x.addEventListener("change", locLai));
    o.tim.addEventListener("input", () => { clearTimeout(henTim); henTim = setTimeout(locLai, 350); });
    $("nkdd-xoa").addEventListener("click", () => { Object.values(o).filter(Boolean).forEach((x) => { x.value = ""; }); locLai(); });
    $("nkdd-truoc").addEventListener("click", () => { if (trang > 1) { trang--; tai(); } });
    $("nkdd-sau").addEventListener("click", () => { if (trang < soTrang) { trang++; tai(); } });
    const batTat = (tr) => {
      if (!tr || !tr.classList.contains("nkdd-co-ct")) return;
      const id = tr.dataset.id;
      mo.has(id) ? mo.delete(id) : mo.add(id);
      veBang();
    };
    $("nkdd-bang").addEventListener("click", (e) => batTat(e.target.closest("tr[data-id]")));
    $("nkdd-bang").addEventListener("keydown", (e) => { if (e.key === "Enter") batTat(e.target.closest("tr[data-id]")); });
    tai();
  }

  return { gan };
})();
