/*
 * Trang "Giao diện khách hàng" của quản lý — hiện có mục Tuyến phổ biến (thẻ trên trang chủ khách hàng).
 * Thêm: chọn tuyến → chọn điểm đi / đến trên tuyến (chặng con, chiều nào cũng được) → giá từ (có gợi ý giá gốc của bộ giá
 * hiện hành) → ảnh. Thẻ đã tạo: sửa giá / đổi ảnh, ẩn / hiện, lên / xuống, xóa.
 * API: /quan-ly/tuyen-pho-bien (backend/app/routes/tuyen_pho_bien.py).
 */

const nguoiDung = yeuCauVaiTro("quan_ly");
if (nguoiDung) renderSidebar(document.getElementById("nv-sidebar"), "/nhan-vien/quan-ly/giao-dien-khach-hang.html");

const API = "/quan-ly/tuyen-pho-bien";
const ANH_TOI_DA = 5 * 1024 * 1024;
const LOAI_ANH = ["image/jpeg", "image/png", "image/webp"];

const oLuoi = document.getElementById("tpb-luoi");
const modal = document.getElementById("modal-tpb");
const form = document.getElementById("form-tpb");
const oTuyen = document.getElementById("tpb-tuyen");
const oDi = document.getElementById("tpb-di");
const oDen = document.getElementById("tpb-den");
const oGiaTu = document.getElementById("tpb-gia-tu");
const oGiaGach = document.getElementById("tpb-gia-gach");
const oAnh = document.getElementById("tpb-anh");
const oGoiY = document.getElementById("tpb-goi-y");
const oLoi = document.getElementById("tpb-loi");
const btnLuu = document.getElementById("btn-luu");

let dsThe = [];
let dsTuyen = [];
let dangSua = null; // thẻ đang sửa (null = thêm mới)
let anhMoi = null; // { file, url } ảnh vừa chọn
let lanGoiY = 0;

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tien = (n) => `${Number(n).toLocaleString("vi-VN")}đ`;
const docSo = (s) => {
  const chu = String(s || "").replace(/\D/g, "");
  return chu ? Number(chu) : null;
};
const ddmm = (iso) => String(iso).slice(0, 10).split("-").reverse().join("/");

// Gửi form-data (có file) — apiFetch luôn đặt Content-Type JSON nên không dùng được cho trường hợp này
async function guiForm(method, duongDan, duLieu) {
  const token = localStorage.getItem("token");
  const res = await fetch(`${API_BASE_URL}${duongDan}`, { method, body: duLieu, headers: token ? { Authorization: `Bearer ${token}` } : {} });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const chiTiet = Array.isArray(data.detail) ? "Dữ liệu chưa hợp lệ" : data.detail;
    throw new Error(data.loi || chiTiet || "Có lỗi xảy ra, thử lại sau");
  }
  return data;
}

// ---------------------------------------------------------------------------------------------------------------
// Thẻ (dùng chung cho lưới quản lý và xem trước trong modal — giống thẻ trên trang chủ khách hàng)
// ---------------------------------------------------------------------------------------------------------------
function htmlThe({ anh_url, ten_di, ten_den, gia_tu, gia_goc_gach }) {
  const anh = anh_url ? `<img src="${esc(anh_url)}" alt="" loading="lazy" />` : '<span class="gd-the__chua-anh">Chưa chọn ảnh</span>';
  const gia = gia_tu ? `Từ ${tien(gia_tu)}` : "Từ …";
  const gach = gia_goc_gach && gia_tu && gia_goc_gach > gia_tu ? ` <s>${tien(gia_goc_gach)}</s>` : "";
  return `<div class="gd-the">
      <div class="gd-the__anh">${anh}</div>
      <div class="gd-the__chu">
        <strong>${esc(ten_di || "Điểm đi")} - ${esc(ten_den || "Điểm đến")}</strong>
        <span>${gia}${gach}</span>
      </div>
    </div>`;
}

function veLuoi() {
  const soHien = dsThe.filter((t) => t.dang_hien && t.con_hop_le).length;
  document.getElementById("tpb-tom-tat").textContent = dsThe.length
    ? `${dsThe.length} tuyến · ${soHien} đang hiện cho khách`
    : "";
  if (!dsThe.length) {
    oLuoi.innerHTML = '<div class="gd-trong">Chưa có tuyến phổ biến nào — bấm "+ Thêm tuyến phổ biến" để tạo thẻ đầu tiên.</div>';
    return;
  }
  oLuoi.innerHTML = `<div class="gd-luoi">${dsThe
    .map((t, i) => {
      const nhan = !t.con_hop_le
        ? '<span class="gd-nhan gd-nhan--nguy" title="Tuyến đã bỏ điểm đi / đến hoặc văn phòng của chặng này — khách không thấy thẻ">Tuyến không còn chặng này</span>'
        : !t.dang_hien ? '<span class="gd-nhan">Đang ẩn</span>' : "";
      return `<article class="gd-o${t.dang_hien && t.con_hop_le ? "" : " gd-o--an"}">
          <div class="gd-o__the">${htmlThe(t)}${nhan}</div>
          <div class="gd-o__phu">${esc(t.ma_tuyen)} · ${esc(t.ten_tuyen)}</div>
          <div class="gd-o__nut">
            <button type="button" class="gd-nut-icon" data-act="len" data-id="${t.id}" ${i === 0 ? "disabled" : ""} aria-label="Lên trước" title="Lên trước">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>
            </button>
            <button type="button" class="gd-nut-icon" data-act="xuong" data-id="${t.id}" ${i === dsThe.length - 1 ? "disabled" : ""} aria-label="Xuống sau" title="Xuống sau">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18l6-6-6-6"/></svg>
            </button>
            <label class="gd-cong-tac" title="${t.dang_hien ? "Đang hiện — bấm để ẩn" : "Đang ẩn — bấm để hiện"}">
              <input type="checkbox" data-act="hien" data-id="${t.id}" ${t.dang_hien ? "checked" : ""} />
              <span class="gd-cong-tac__nen"></span>
              <span>${t.dang_hien ? "Hiện" : "Ẩn"}</span>
            </label>
            <span class="gd-o__gian"></span>
            <button type="button" class="nv-btn-sua" data-act="sua" data-id="${t.id}">Sửa</button>
            <button type="button" class="nv-btn-xoa" data-act="xoa" data-id="${t.id}">Xóa</button>
          </div>
        </article>`;
    })
    .join("")}</div>`;
}

async function taiDanhSach() {
  try {
    dsThe = await apiGet(API);
    veLuoi();
  } catch (err) {
    oLuoi.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
  }
}

oLuoi.addEventListener("click", async (e) => {
  const nut = e.target.closest("button[data-act]");
  if (!nut) return;
  const the = dsThe.find((t) => t.id === nut.dataset.id);
  if (!the) return;
  try {
    if (nut.dataset.act === "len" || nut.dataset.act === "xuong") {
      nut.disabled = true;
      dsThe = await apiPost(`${API}/${the.id}/doi-thu-tu`, { huong: nut.dataset.act });
      veLuoi();
    } else if (nut.dataset.act === "sua") {
      moModal(the);
    } else if (nut.dataset.act === "xoa") {
      if (!confirm(`Xóa tuyến phổ biến "${the.ten_di} - ${the.ten_den}"? Ảnh của thẻ cũng bị xóa, không thể hoàn tác.`)) return;
      await apiDelete(`${API}/${the.id}`);
      await taiDanhSach();
    }
  } catch (err) {
    alert(err.message);
    taiDanhSach();
  }
});

oLuoi.addEventListener("change", async (e) => {
  const o = e.target.closest("input[data-act='hien']");
  if (!o) return;
  o.disabled = true;
  try {
    const moi = await apiPatch(`${API}/${o.dataset.id}/hien`, { dang_hien: o.checked });
    dsThe = dsThe.map((t) => (t.id === moi.id ? moi : t));
    veLuoi();
  } catch (err) {
    alert(err.message);
    taiDanhSach();
  }
});

// ---------------------------------------------------------------------------------------------------------------
// Modal thêm / sửa
// ---------------------------------------------------------------------------------------------------------------
const tuyenDangChon = () => dsTuyen.find((t) => t.id === oTuyen.value);
const khuVuc = (id) => tuyenDangChon()?.khu_vuc.find((k) => k.id === id);

function veChonDiem(giuDi, giuDen) {
  const t = tuyenDangChon();
  if (!t) {
    oDi.innerHTML = oDen.innerHTML = "";
    return;
  }
  const kv = t.khu_vuc;
  oDi.innerHTML = kv
    .map((k) => `<option value="${k.id}" ${k.co_van_phong ? "" : "disabled"}>${esc(k.ten)}${k.co_van_phong ? "" : " (không có văn phòng)"}</option>`)
    .join("");
  const diMacDinh = kv.find((k) => k.co_van_phong)?.id;
  oDi.value = kv.some((k) => k.id === giuDi && k.co_van_phong) ? giuDi : diMacDinh || "";
  veChonDen(giuDen);
}

function veChonDen(giuDen) {
  const kv = tuyenDangChon()?.khu_vuc || [];
  const di = khuVuc(oDi.value);
  const hopLe = (k) => k.id !== oDi.value && (!di || !di.tinh_thanh || k.tinh_thanh !== di.tinh_thanh);
  oDen.innerHTML = kv
    .filter((k) => k.id !== oDi.value)
    .map((k) => `<option value="${k.id}" ${hopLe(k) ? "" : "disabled"}>${esc(k.ten)}${hopLe(k) ? "" : " (cùng tỉnh)"}</option>`)
    .join("");
  const cuoi = [...kv].reverse().find(hopLe)?.id;
  oDen.value = kv.some((k) => k.id === giuDen && hopLe(k)) ? giuDen : cuoi || "";
}

function changTrung() {
  return dsThe.find((t) => t.khu_vuc_di_id === oDi.value && t.khu_vuc_den_id === oDen.value && t.id !== dangSua?.id);
}

async function capNhatGoiY() {
  if (dangSua) return;
  const lan = ++lanGoiY;
  const trung = changTrung();
  if (trung) {
    oGoiY.innerHTML = `<span class="gd-goi-y__loi">Chặng này đã có trong danh sách tuyến phổ biến.</span>`;
    veXemTruoc();
    return;
  }
  if (!oTuyen.value || !oDi.value || !oDen.value) {
    oGoiY.innerHTML = "";
    return;
  }
  oGoiY.textContent = "Đang tìm giá gợi ý…";
  try {
    const g = await apiGet(`${API}/goi-y-gia?tuyen_id=${oTuyen.value}&khu_vuc_di_id=${oDi.value}&khu_vuc_den_id=${oDen.value}`);
    if (lan !== lanGoiY) return;
    oGoiY.innerHTML = g
      ? `Giá gốc bộ giá ${ddmm(g.ap_dung_tu)} – ${ddmm(g.ap_dung_den)}: <button type="button" class="gd-goi-y__nut" data-gia="${g.gia_goc}">${tien(g.gia_goc)}</button>`
      : "Tuyến chưa có giá cho chặng này.";
  } catch (err) {
    if (lan === lanGoiY) oGoiY.textContent = "";
  }
  veXemTruoc();
}

oGoiY.addEventListener("click", (e) => {
  const nut = e.target.closest("[data-gia]");
  if (!nut) return;
  oGiaTu.value = Number(nut.dataset.gia).toLocaleString("vi-VN");
  veXemTruoc();
});

function veXemTruoc() {
  const di = dangSua ? { ten: dangSua.ten_di } : khuVuc(oDi.value);
  const den = dangSua ? { ten: dangSua.ten_den } : khuVuc(oDen.value);
  document.getElementById("tpb-xem-truoc").innerHTML = htmlThe({
    anh_url: anhMoi?.url || dangSua?.anh_url,
    ten_di: di?.ten,
    ten_den: den?.ten,
    gia_tu: docSo(oGiaTu.value),
    gia_goc_gach: docSo(oGiaGach.value),
  });
}

// Ô tiền: tự thêm dấu chấm ngăn cách hàng nghìn khi gõ
[oGiaTu, oGiaGach].forEach((o) =>
  o.addEventListener("input", () => {
    const so = docSo(o.value);
    o.value = so === null ? "" : so.toLocaleString("vi-VN");
    veXemTruoc();
  })
);

oTuyen.addEventListener("change", () => {
  veChonDiem();
  capNhatGoiY();
});
oDi.addEventListener("change", () => {
  veChonDen(oDen.value);
  capNhatGoiY();
});
oDen.addEventListener("change", capNhatGoiY);
document.getElementById("tpb-doi-chieu").addEventListener("click", () => {
  const di = oDi.value, den = oDen.value;
  if (!khuVuc(den)?.co_van_phong) {
    baoLoi(`${khuVuc(den)?.ten || "Điểm đến"} không có văn phòng trên tuyến này nên không làm điểm đi được.`);
    return;
  }
  baoLoi("");
  oDi.value = den;
  veChonDen(di);
  capNhatGoiY();
});

oAnh.addEventListener("change", () => {
  const f = oAnh.files[0];
  baoLoi("");
  if (anhMoi) URL.revokeObjectURL(anhMoi.url);
  anhMoi = null;
  if (f) {
    if (!LOAI_ANH.includes(f.type)) {
      oAnh.value = "";
      baoLoi("Chỉ nhận ảnh JPEG, PNG hoặc WebP.");
    } else if (f.size > ANH_TOI_DA) {
      oAnh.value = "";
      baoLoi("Ảnh quá lớn, tối đa 5MB.");
    } else {
      anhMoi = { file: f, url: URL.createObjectURL(f) };
    }
  }
  document.getElementById("tpb-ten-anh").textContent = anhMoi
    ? anhMoi.file.name
    : dangSua ? "Giữ ảnh hiện tại — chọn ảnh khác để thay" : "Chọn ảnh JPEG / PNG / WebP, tối đa 5MB";
  veXemTruoc();
});

function baoLoi(chu) {
  oLoi.textContent = chu;
  oLoi.hidden = !chu;
}

async function moModal(the = null) {
  dangSua = the;
  anhMoi = null;
  form.reset();
  baoLoi("");
  oGoiY.innerHTML = "";
  document.getElementById("tpb-tieu-de").textContent = the ? "Sửa tuyến phổ biến" : "Thêm tuyến phổ biến";
  document.getElementById("tpb-chon-chang").hidden = !!the;
  const coDinh = document.getElementById("tpb-chang-co-dinh");
  coDinh.hidden = !the;
  document.getElementById("tpb-ten-anh").textContent = the ? "Giữ ảnh hiện tại — chọn ảnh khác để thay" : "Chọn ảnh JPEG / PNG / WebP, tối đa 5MB";
  if (the) {
    coDinh.innerHTML = `<strong>${esc(the.ten_di)} - ${esc(the.ten_den)}</strong><span>${esc(the.ma_tuyen)} · ${esc(the.ten_tuyen)}</span>`;
    oGiaTu.value = the.gia_tu.toLocaleString("vi-VN");
    oGiaGach.value = the.gia_goc_gach ? the.gia_goc_gach.toLocaleString("vi-VN") : "";
  }
  modal.hidden = false;
  veXemTruoc();
  if (!the) {
    if (!dsTuyen.length) {
      try {
        dsTuyen = await apiGet(`${API}/lua-chon-tuyen`);
      } catch (err) {
        baoLoi(err.message);
        return;
      }
    }
    oTuyen.innerHTML = dsTuyen.map((t) => `<option value="${t.id}">${esc(t.ma)} · ${esc(t.ten)}</option>`).join("");
    veChonDiem();
    capNhatGoiY();
  }
}

function coThayDoi() {
  if (anhMoi) return true;
  if (dangSua) return docSo(oGiaTu.value) !== dangSua.gia_tu || docSo(oGiaGach.value) !== (dangSua.gia_goc_gach || null);
  return !!(oGiaTu.value || oGiaGach.value);
}

function dongModal(hoi = true) {
  if (hoi && coThayDoi() && !confirm("Thông tin vừa nhập chưa được lưu. Vẫn đóng?")) return;
  modal.hidden = true;
  if (anhMoi) URL.revokeObjectURL(anhMoi.url);
  anhMoi = null;
  dangSua = null;
}

document.getElementById("btn-them").addEventListener("click", () => moModal());
document.getElementById("btn-huy").addEventListener("click", () => dongModal());
modal.addEventListener("click", (e) => {
  if (e.target === modal) dongModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !modal.hidden) dongModal();
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  baoLoi("");
  const giaTu = docSo(oGiaTu.value);
  const giaGach = docSo(oGiaGach.value);
  if (!dangSua) {
    if (!oTuyen.value || !oDi.value || !oDen.value) return baoLoi("Chọn tuyến, điểm đi và điểm đến.");
    if (changTrung()) return baoLoi("Chặng này đã có trong danh sách tuyến phổ biến.");
    if (!anhMoi) return baoLoi("Chọn ảnh cho tuyến phổ biến.");
  }
  if (!giaTu) return baoLoi("Nhập giá từ.");
  if (giaGach !== null && giaGach <= giaTu) return baoLoi("Giá gạch ngang phải lớn hơn giá từ.");

  const duLieu = new FormData();
  duLieu.append("gia_tu", giaTu);
  if (giaGach !== null) duLieu.append("gia_goc_gach", giaGach);
  if (anhMoi) duLieu.append("file", anhMoi.file);
  if (!dangSua) {
    duLieu.append("tuyen_id", oTuyen.value);
    duLieu.append("khu_vuc_di_id", oDi.value);
    duLieu.append("khu_vuc_den_id", oDen.value);
  }
  btnLuu.classList.add("is-loading");
  btnLuu.disabled = true;
  try {
    if (dangSua) await guiForm("PUT", `${API}/${dangSua.id}`, duLieu);
    else await guiForm("POST", API, duLieu);
    dongModal(false);
    await taiDanhSach();
  } catch (err) {
    baoLoi(err.message);
  } finally {
    btnLuu.classList.remove("is-loading");
    btnLuu.disabled = false;
  }
});

// ---------------------------------------------------------------------------------------------------------------
// Thông tin liên hệ — hotline chung (PUT /quan-ly/cau-hinh/hotline)
// ---------------------------------------------------------------------------------------------------------------
const formHotline = document.getElementById("form-hotline");
const oHotline = document.getElementById("o-hotline");
const btnLuuHotline = document.getElementById("btn-luu-hotline");
const oLoiHotline = document.getElementById("hotline-loi");
let hotlineDaLuu = "";

const gonSo = (s) => String(s || "").replace(/[\s.\-]/g, "");

function veHotline(ch) {
  const h = ch.hotline;
  hotlineDaLuu = h.gia_tri;
  oHotline.value = h.gia_tri;
  btnLuuHotline.disabled = true;
  document.getElementById("hotline-phu").textContent = h.thoi_gian_sua
    ? `Sửa lần cuối${h.ten_nguoi_sua ? ` bởi ${h.ten_nguoi_sua}` : ""} lúc ${new Date(h.thoi_gian_sua).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" })}`
    : "";
}

function baoLoiHotline(chu) {
  oLoiHotline.textContent = chu;
  oLoiHotline.hidden = !chu;
}

oHotline.addEventListener("input", () => {
  baoLoiHotline("");
  btnLuuHotline.disabled = gonSo(oHotline.value) === hotlineDaLuu;
});

formHotline.addEventListener("submit", async (e) => {
  e.preventDefault();
  const so = gonSo(oHotline.value);
  if (!/^[0-9]{8,11}$/.test(so)) return baoLoiHotline("Số hotline gồm 8–11 chữ số, VD 0912345678 hoặc 19001234.");
  if (!confirm(`Đổi hotline chung thành ${so}? Trang khách hàng, biên nhận và biên bản in sau đó sẽ dùng số mới.`)) return;
  btnLuuHotline.classList.add("is-loading");
  btnLuuHotline.disabled = true;
  try {
    veHotline(await apiPut("/quan-ly/cau-hinh/hotline", { hotline: so }));
  } catch (err) {
    baoLoiHotline(err.message);
    btnLuuHotline.disabled = false;
  } finally {
    btnLuuHotline.classList.remove("is-loading");
  }
});

async function taiHotlineQuanLy() {
  try {
    veHotline(await apiGet("/quan-ly/cau-hinh"));
  } catch (err) {
    baoLoiHotline(err.message);
  }
}

if (nguoiDung) {
  taiHotlineQuanLy();
  taiDanhSach();
}
