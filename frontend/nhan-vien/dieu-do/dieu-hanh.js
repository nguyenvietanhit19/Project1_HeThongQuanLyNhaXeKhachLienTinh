/*
 * Tab "Điều hành" của điều độ viên (chốt 29/11/2026): chuyến đang diễn ra chia 4 cột — Cần xử lý ngay · Chờ xuất phát (3 giờ tới) ·
 * Đang chạy · Đã xong hôm nay. Chuyến quá giờ mà vừa gán xe không biến mất: nó chuyển cột (Cần xử lý → Chờ xuất phát → Đang chạy)
 * cho tới khi phụ xe cho xe chạy. Tự làm mới mỗi 30 giây; thẻ vừa đổi cột nháy sáng.
 */
const nguoiDung = yeuCauVaiTro("dieu_do_vien");
if (nguoiDung) {
  renderSidebar(document.getElementById("nv-sidebar"), "/nhan-vien/dieu-do/dieu-hanh.html", menuDieuDoCho(nguoiDung.vaiTro), "Điều độ");
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const khongDau = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const chiChuSo = (s) => khongDau(s).replace(/[^a-z0-9]/g, "");
const COT = ["can_xu_ly", "cho_xuat_phat", "dang_chay", "da_xong"];
const MUC = { khan: 0, canh_bao: 1, thong_tin: 2 };
const CHU_TRONG = {
  can_xu_ly: "Không có việc cần xử lý",
  cho_xuat_phat: "Không có chuyến nào trong 3 giờ tới",
  dang_chay: "Không có chuyến nào đang chạy",
  da_xong: "Chưa có chuyến nào xong hôm nay",
};

let dsChuyen = [];
let cotTruoc = new Map(); // id -> "cột|trạng thái" lần tải trước, để nháy thẻ vừa đổi
let lanDau = true;

function hienThongBao(noiDung) {
  const el = document.getElementById("dh-thong-bao");
  el.textContent = noiDung;
  el.hidden = false;
  clearTimeout(hienThongBao.hen);
  hienThongBao.hen = setTimeout(() => (el.hidden = true), 6000);
}

function khopTim(c, tuKhoa) {
  const tu = khongDau(tuKhoa).split(/\s+/).filter(Boolean);
  if (!tu.length) return true;
  const chu = khongDau([c.ma, c.bien_so_xe, c.bien_so_xe_thuc_te, c.ma_tuyen, c.ten_tuyen, c.ten_diem_di, c.ten_diem_den].join(" "));
  const so = chiChuSo(chu);
  return tu.every((t) => chu.includes(t) || (chiChuSo(t).length >= 3 && so.includes(chiChuSo(t))));
}

function sapXep(cot, ds) {
  const gio = (c) => new Date(c.gio_khoi_hanh).getTime();
  if (cot === "can_xu_ly") {
    const nang = (c) => Math.min(...c.van_de.map((v) => MUC[v.muc_do] ?? 2), 3);
    return ds.sort((a, b) => nang(a) - nang(b) || gio(a) - gio(b));
  }
  if (cot === "da_xong") return ds.sort((a, b) => gio(b) - gio(a));
  return ds.sort((a, b) => gio(a) - gio(b));
}

function ve() {
  const tuKhoa = document.getElementById("dh-tim").value;
  const tuyen = document.getElementById("dh-tuyen").value;
  const loc = dsChuyen.filter((c) => (!tuyen || String(c.tuyen_id) === tuyen) && khopTim(c, tuKhoa));
  const moi = new Set();
  COT.forEach((cot) => {
    const ds = sapXep(cot, loc.filter((c) => c.cot === cot));
    document.getElementById(`dh-so-${cot}`).textContent = ds.length || "";
    const khung = document.getElementById(`dh-cot-${cot}`);
    khung.innerHTML = ds.length ? ds.map(DdChuyen.htmlThe).join("") : `<div class="dd-trong">${CHU_TRONG[cot]}</div>`;
    ds.forEach((c) => {
      const khoa = `${c.cot}|${c.trang_thai}|${c.dang_hoan}|${c.xe_id}|${c.xe_thuc_te_id}|${c.bao_xe_hong_luc}`;
      if (!lanDau && cotTruoc.get(String(c.id)) !== khoa) moi.add(String(c.id));
    });
    DdChuyen.ganNut(khung);
  });
  document.querySelectorAll("#dh-bang [data-chuyen-id]").forEach((the) => {
    if (moi.has(the.dataset.chuyenId)) the.classList.add("is-moi");
    const mo = () => DdChuyen.moChiTiet(the.dataset.chuyenId);
    the.addEventListener("click", mo);
    the.addEventListener("keydown", (e) => { if (e.key === "Enter") mo(); });
  });
}

let chuyenCanMo = new URLSearchParams(location.search).get("chuyen");

async function tai() {
  try {
    const kq = await apiGet("/dieu-do/dieu-hanh");
    dsChuyen = kq.cac_chuyen;
    ve();
    cotTruoc = new Map(dsChuyen.map((c) => [String(c.id), `${c.cot}|${c.trang_thai}|${c.dang_hoan}|${c.xe_id}|${c.xe_thuc_te_id}|${c.bao_xe_hong_luc}`]));
    // Mở từ thông báo (VD phụ xe báo xe hỏng): ?chuyen=<id> → mở hộp chi tiết đúng chuyến, 1 lần
    if (lanDau && chuyenCanMo) { DdChuyen.moChiTiet(chuyenCanMo); chuyenCanMo = null; }
    lanDau = false;
    document.getElementById("dh-cap-nhat").textContent = `Cập nhật ${new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`;
  } catch (err) {
    document.getElementById("dh-cot-can_xu_ly").innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
  }
}

async function napTuyen() {
  try {
    const ds = await apiGet("/dieu-do/tuyen");
    const o = document.getElementById("dh-tuyen");
    if (ds.length < 2) return;
    o.innerHTML = '<option value="">Tất cả tuyến</option>' + ds.map((t) => `<option value="${esc(t.id)}">${esc(t.ma)} · ${esc(t.ten)}</option>`).join("");
    o.hidden = false;
  } catch (_) { /* không có ô tuyến thì vẫn dùng được */ }
}

DdChuyen.datKhiThayDoi((thongBao) => { if (thongBao) hienThongBao(thongBao); tai(); });

// Real-time: phụ xe vừa đổi trạng thái hành trình → máy chủ gửi tín hiệu qua WebSocket (chuông thông báo nhận và chuyển cho trang)
// → tải lại bảng ngay (gom nhiều tín hiệu liền nhau thành 1 lần tải), và làm mới hộp chi tiết nếu đang mở đúng chuyến đó.
let henTaiNgay = null;
window.addEventListener("nv-tin-hieu", (e) => {
  if (e.detail?.loai !== "chuyen_cap_nhat") return;
  clearTimeout(henTaiNgay);
  henTaiNgay = setTimeout(() => { tai(); DdChuyen.lamMoiNeuDangMo(e.detail.chuyen_id); }, 400);
});
document.getElementById("dh-tim").addEventListener("input", ve);
document.getElementById("dh-tim").addEventListener("keydown", (e) => { if (e.key === "Escape") { e.target.value = ""; ve(); } });
document.getElementById("dh-tuyen").addEventListener("change", ve);
document.getElementById("dh-tai-lai").addEventListener("click", tai);

if (nguoiDung) {
  napTuyen();
  tai();
  setInterval(() => { if (document.visibilityState === "visible") tai(); }, 30000);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") tai(); });
}
