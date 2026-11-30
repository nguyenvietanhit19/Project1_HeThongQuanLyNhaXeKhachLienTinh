/*
 * Tab "Tra cứu chuyến" của điều độ viên (chốt 29/11/2026): mọi chuyến (cả đã chạy) của tuyến phụ trách theo khoảng ngày; tìm theo mã,
 * biển số, tuyến, điểm, lý do sự cố; bấm 1 dòng xem chi tiết + hành trình từng điểm (giờ dự kiến / thực tế).
 */
const nguoiDung = yeuCauVaiTro("dieu_do_vien");
if (nguoiDung) {
  renderSidebar(document.getElementById("nv-sidebar"), "/nhan-vien/dieu-do/tra-cuu.html", menuDieuDoCho(nguoiDung.vaiTro), "Điều độ");
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ngayVN = (cong = 0) => new Date(Date.now() + cong * 86400000).toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
const NHANH = [["hom_nay", "Hôm nay", 0, 0], ["7_ngay", "7 ngày qua", -6, 0], ["30_ngay", "30 ngày qua", -29, 0], ["7_ngay_toi", "7 ngày tới", 0, 6]];
const oTu = document.getElementById("tc-tu");
const oDen = document.getElementById("tc-den");
const oTim = document.getElementById("tc-tim");
let henTim = null;

function hienThongBao(noiDung) {
  const el = document.getElementById("tc-thong-bao");
  el.textContent = noiDung;
  el.hidden = false;
  clearTimeout(hienThongBao.hen);
  hienThongBao.hen = setTimeout(() => (el.hidden = true), 6000);
}

function veNhanh() {
  const o = document.getElementById("tc-nhanh");
  o.innerHTML = NHANH.map(([k, nhan, a, b]) => `<button type="button" class="dd-chip${oTu.value === ngayVN(a) && oDen.value === ngayVN(b) ? " is-active" : ""}" data-nhanh="${k}">${nhan}</button>`).join("");
  o.querySelectorAll("[data-nhanh]").forEach((b) => b.addEventListener("click", () => {
    const [, , a, c] = NHANH.find((x) => x[0] === b.dataset.nhanh);
    oTu.value = ngayVN(a);
    oDen.value = ngayVN(c);
    tai();
  }));
}

function dong(c) {
  const vanDe = c.van_de.map((v) => v.noi_dung).join(" · ");
  return `<tr data-chuyen-id="${esc(c.id)}" tabindex="0">
      <td><strong>${DdChuyen.gioNgay(c.gio_khoi_hanh)}</strong><div class="dd-ma">${esc(c.ma)}</div></td>
      <td>${esc(c.ten_diem_di)} → ${esc(c.ten_diem_den)}<div class="dd-phu">${esc(c.ma_tuyen)} · ${c.chieu === "xuoi" ? "Chiều đi" : "Chiều về"}</div></td>
      <td>${DdChuyen.xeHienThi(c)}</td>
      <td><span class="pill pill--nho ${DdChuyen.LOP_TRANG_THAI[c.trang_thai]}">${DdChuyen.NHAN_TRANG_THAI[c.trang_thai]}</span>${c.dang_hoan ? ' <span class="pill pill--nho pill--do">Đang hoãn</span>' : ""}</td>
      <td>${c.so_ve}</td>
      <td>${vanDe ? `<span class="dd-tre">${esc(vanDe)}</span>` : '<span class="dd-phu">—</span>'}</td>
    </tr>`;
}

async function tai() {
  veNhanh();
  const ds = document.getElementById("tc-ds");
  const q = new URLSearchParams({ tu_ngay: oTu.value, den_ngay: oDen.value });
  const tuyen = document.getElementById("tc-tuyen").value;
  const trangThai = document.getElementById("tc-trang-thai").value;
  if (tuyen) q.set("tuyen_id", tuyen);
  if (trangThai) q.set("trang_thai", trangThai);
  if (oTim.value.trim()) q.set("tu_khoa", oTim.value.trim());
  ds.innerHTML = '<div class="dd-trong">Đang tải...</div>';
  try {
    const kq = await apiGet(`/dieu-do/tra-cuu?${q}`);
    document.getElementById("tc-ket-qua").textContent = `${kq.cac_chuyen.length} chuyến` + (kq.con_nua ? " (chỉ hiện 500 chuyến mới nhất — thu hẹp khoảng ngày)" : "");
    if (!kq.cac_chuyen.length) {
      ds.innerHTML = '<div class="kv-trong">Không có chuyến nào khớp.</div>';
      return;
    }
    ds.innerHTML = `<div class="dd-cuon"><table class="dd-bang-tc">
        <thead><tr><th>Khởi hành</th><th>Tuyến</th><th>Xe</th><th>Trạng thái</th><th>Vé</th><th>Vấn đề / sự cố</th></tr></thead>
        <tbody>${kq.cac_chuyen.map(dong).join("")}</tbody></table></div>`;
    ds.querySelectorAll("tr[data-chuyen-id]").forEach((tr) => {
      const mo = () => DdChuyen.moChiTiet(tr.dataset.chuyenId);
      tr.addEventListener("click", mo);
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter") mo(); });
    });
  } catch (err) {
    ds.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
  }
}

async function napTuyen() {
  try {
    const ds = await apiGet("/dieu-do/tuyen");
    if (ds.length < 2) return;
    const o = document.getElementById("tc-tuyen");
    o.innerHTML = '<option value="">Tất cả tuyến</option>' + ds.map((t) => `<option value="${esc(t.id)}">${esc(t.ma)} · ${esc(t.ten)}</option>`).join("");
    o.hidden = false;
  } catch (_) { /* bỏ qua */ }
}

DdChuyen.datKhiThayDoi((thongBao) => { if (thongBao) hienThongBao(thongBao); tai(); });
oTim.addEventListener("input", () => { clearTimeout(henTim); henTim = setTimeout(tai, 350); });
[oTu, oDen, document.getElementById("tc-tuyen"), document.getElementById("tc-trang-thai")].forEach((el) => el.addEventListener("change", tai));

if (nguoiDung) {
  oTu.value = ngayVN(-6);
  oDen.value = ngayVN(0);
  napTuyen().then(tai);
}
