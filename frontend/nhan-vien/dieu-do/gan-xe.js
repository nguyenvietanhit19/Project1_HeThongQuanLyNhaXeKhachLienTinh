/*
 * Trang "Gán xe" của điều độ viên (UC-44, DIEU_DO_VIEN_THIET_KE_MOI.md): danh sách chu trình (chuyến đi + chuyến về) theo ngày,
 * bấm "Gán xe" / "Đổi xe" để chọn xe cho cả chu trình. Sửa 12/12/2026: lọc theo đoạn ngày (mặc định từ hôm nay về sau), hiện cả chu
 * trình đã qua giờ để quan sát, lọc + phân trang ở máy chủ (GET /dieu-do/danh-sach-chu-trinh); bấm 1 chuyến → hộp chi tiết
 * (dd-chuyen.js, có nút báo hoãn / hủy chuyến...). Dùng chung khung sidebar/CSS/api-client với trang Quản lý.
 * Cần nạp SAU api-client.js, auth-check.js, nav.js, tai-khoan.js, menu.js (MENU_DIEU_DO dùng chung với trang Tổng quan).
 */

const MUI_GIO = "Asia/Ho_Chi_Minh";
const TEN_THU_DAY_DU = ["Chủ nhật", "Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy"];
const NHAN_TRANG_THAI_GAN = { chua_gan: "Chưa gán xe", mot_phan: "Gán một phần", da_gan: "Đã gán xe" };

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad2 = (n) => String(n).padStart(2, "0");

// ---------- Giờ theo múi giờ Việt Nam (không phụ thuộc múi giờ của máy đang mở trang) ----------
function phanGioVN(iso) {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat("en-GB", { timeZone: MUI_GIO, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
      .formatToParts(new Date(iso))
      .map((x) => [x.type, x.value])
  );
  return { nam: Number(p.year), thang: Number(p.month), ngay: Number(p.day), gio: Number(p.hour), phut: Number(p.minute) };
}
const gioPhut = (iso) => { const p = phanGioVN(iso); return `${pad2(p.gio)}:${pad2(p.phut)}`; };
// Số ngày giờ kết thúc dự kiến lệch sau ngày khởi hành (0 = cùng ngày), theo giờ Việt Nam
function soNgayLech(batDau, ketThuc) {
  const [y1, m1, d1] = khoaNgay(batDau).split("-").map(Number);
  const [y2, m2, d2] = khoaNgay(ketThuc).split("-").map(Number);
  return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 86400000);
}
// "08:00 → 14:00" hoặc "20:00 → 02:00⁺¹" (dấu +1 dạng mũ như trang Lịch chạy, lớp .qua-ngay của style.css); chưa có giờ kết thúc thì chỉ giờ khởi hành
function khoangGio(c) {
  if (!c.gio_ket_thuc) return gioPhut(c.gio_khoi_hanh);
  const lech = soNgayLech(c.gio_khoi_hanh, c.gio_ket_thuc);
  return `${gioPhut(c.gio_khoi_hanh)} → ${gioPhut(c.gio_ket_thuc)}${lech > 0 ? `<em class="qua-ngay">+${lech}</em>` : ""}`;
}
const ngayThang = (iso) => { const p = phanGioVN(iso); return `${pad2(p.ngay)}/${pad2(p.thang)}`; };
const khoaNgay = (iso) => { const p = phanGioVN(iso); return `${p.nam}-${pad2(p.thang)}-${pad2(p.ngay)}`; };

// ---------- Trạng thái trang ----------
let dsChuTrinh = []; // chu trình của TRANG đang xem (máy chủ đã lọc + phân trang)
let ketQua = { tong: 0, dem_tinh_trang: {}, so_chua_gan: 0, loai_xe: [], viec_can_chu_y: [] };
let dsSuCo = []; // chuyến đang gặp sự cố thuộc phạm vi của tôi (GET /dieu-do/su-co)
let dsTuyen = []; // tuyến người đăng nhập làm việc được (điều độ viên: tuyến được phân công; quản lý: mọi tuyến)
// Lọc theo tình trạng (chip) — máy chủ đếm và lọc. 1 chu trình có thể thuộc nhiều nhóm (VD vừa "Đang hoãn" vừa "Chưa gán xe").
const LOC_TINH_TRANG = [
  { khoa: "tat_ca", nhan: "Tất cả" },
  { khoa: "can_chu_y", nhan: "Cần chú ý" },
  { khoa: "chua_gan", nhan: "Chưa gán xe" },
  { khoa: "dang_hoan", nhan: "Đang hoãn" },
  { khoa: "da_gan", nhan: "Đã gán xe" },
  { khoa: "xe_thay", nhan: "Xe chạy thay" },
  { khoa: "da_qua", nhan: "Đã qua giờ" },
];
const SO_DONG_MOI_TRANG = 10;

const ttTrang = TrangThaiTrang.doc();
const chuoi = (v) => (typeof v === "string" ? v : "");
const homNayISO = () => khoaNgay(new Date().toISOString());
let locTuyen = chuoi(ttTrang.tuyen); // "" = tất cả tuyến của tôi
let locLoaiXe = chuoi(ttTrang.loaiXe);
let tuKhoa = chuoi(ttTrang.tuKhoa);
let locTinhTrang = LOC_TINH_TRANG.some((l) => l.khoa === ttTrang.tinhTrang) ? ttTrang.tinhTrang : "tat_ca";
// Đoạn ngày KHÔNG nhớ giữa các lần mở trang: mặc định luôn từ hôm nay về sau
let tuNgay = homNayISO();
let denNgay = "";
let trang = 1;

function luuBoLoc() {
  TrangThaiTrang.luu({ tuyen: locTuyen, loaiXe: locLoaiXe, tuKhoa, tinhTrang: locTinhTrang });
}

const gxDs = document.getElementById("gx-ds");

function hienThongBao(noiDung) {
  const el = document.getElementById("gx-thong-bao");
  el.textContent = noiDung;
  el.hidden = false;
  clearTimeout(hienThongBao.hen);
  hienThongBao.hen = setTimeout(() => (el.hidden = true), 5000);
}

// ---------- Tìm kiếm & lọc ----------
// Bỏ dấu tiếng Việt, chữ thường: "Bắc Hà" khớp "bac ha"
const khongDau = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const chiChuSo = (s) => khongDau(s).replace(/[^a-z0-9]/g, "");

// Mọi từ gõ vào đều phải khớp. So thêm bản chỉ còn chữ + số để "29k177777" khớp biển "29K1 - 77777", "t0020800" khớp mã chuyến.
function khopTuKhoa(vanBan) {
  const tu = khongDau(tuKhoa).split(/\s+/).filter(Boolean);
  if (!tu.length) return true;
  const thuong = vanBan.map(khongDau).join(" | ");
  const gon = vanBan.map(chiChuSo).join("|");
  const caCum = chiChuSo(tuKhoa);
  return (caCum.length >= 4 && gon.includes(caCum)) || tu.every((t) => thuong.includes(t) || (chiChuSo(t) && gon.includes(chiChuSo(t))));
}

const coLocPhu = () => Boolean(tuKhoa.trim() || locTuyen || locLoaiXe || tuNgay !== homNayISO() || denNgay);
const coLoc = () => coLocPhu() || locTinhTrang !== "tat_ca";

function xoaLoc() {
  tuKhoa = "";
  locTuyen = "";
  locLoaiXe = "";
  locTinhTrang = "tat_ca";
  tuNgay = homNayISO();
  denNgay = "";
  trang = 1;
  document.getElementById("loc-tim").value = "";
  document.getElementById("loc-tuyen").value = "";
  document.getElementById("loc-tu-ngay").value = tuNgay;
  document.getElementById("loc-den-ngay").value = "";
  luuBoLoc();
}

// Ô loại xe lấy lựa chọn từ máy chủ (loại xe có trong đoạn ngày đang xem). Giá trị đang chọn không còn trong danh sách thì vẫn giữ.
function renderOLoc() {
  const oLoai = document.getElementById("loc-loai-xe");
  const ds = [...ketQua.loai_xe];
  if (locLoaiXe && !ds.some((l) => String(l.id) === locLoaiXe)) ds.push({ id: locLoaiXe, ten: "Loại xe đang chọn" });
  oLoai.innerHTML = '<option value="">Mọi loại xe</option>' + ds.map((l) => `<option value="${esc(l.id)}">${esc(l.ten)}</option>`).join("");
  oLoai.value = locLoaiXe;
}

function renderChips() {
  const o = document.getElementById("loc-chips");
  o.innerHTML = LOC_TINH_TRANG.map((l) => {
    const dem = ketQua.dem_tinh_trang[l.khoa] || 0;
    return `<button type="button" class="dd-chip${locTinhTrang === l.khoa ? " is-active" : ""}${dem ? "" : " gx-chip--rong"}" data-tinh-trang="${l.khoa}">${l.nhan} <span>${dem}</span></button>`;
  }).join("");
  o.querySelectorAll("[data-tinh-trang]").forEach((b) =>
    b.addEventListener("click", () => {
      locTinhTrang = b.dataset.tinhTrang;
      trang = 1;
      luuBoLoc();
      taiDanhSach();
    })
  );
  document.getElementById("loc-xoa").hidden = !coLoc();
  document.getElementById("stat-chua-gan").textContent = ketQua.so_chua_gan;
}

function tieuDeNgay(khoa, soChuTrinh, soChuaGan) {
  const [y, m, d] = khoa.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  const homNay = phanGioVN(new Date().toISOString());
  const chenh = Math.round((dt - Date.UTC(homNay.nam, homNay.thang - 1, homNay.ngay)) / 86400000);
  const nhanPhu = chenh === 0 ? "Hôm nay" : chenh === 1 ? "Ngày mai" : "";
  return `
    <div class="cyn-ngay__dau${chenh === 0 ? " cyn-ngay__dau--nay" : ""}">
      <span class="cyn-ngay__so"><b>${pad2(d)}</b><small>Th${m}</small></span>
      <span class="cyn-ngay__ten"><strong>${TEN_THU_DAY_DU[dt.getUTCDay()]}</strong><span>${nhanPhu ? nhanPhu + " · " : ""}${pad2(d)}/${pad2(m)}/${y}</span></span>
      <span class="cyn-ngay__dem">${soChuTrinh} chu trình</span>
      ${soChuaGan ? `<span class="pill pill--nho pill--gia-thoi-han">${soChuaGan} chờ gán xe</span>` : ""}
    </div>`;
}

// Trạng thái của chuyến đã qua giờ / đã chạy (chuyến chưa khởi hành không cần nhãn — đã có nhãn gán xe)
const NHAN_TRANG_THAI_CHUYEN = { dang_chay: ["Đang chạy", "gx-tt--chay"], gap_su_co: ["Gặp sự cố", "gx-tt--su-co"],
  hoan_thanh: ["Hoàn thành", "gx-tt--xong"], da_huy: ["Đã hủy", "gx-tt--huy"] };

// Bấm cả dòng → hộp chi tiết chuyến (dd-chuyen.js): xe, phụ xe, hành trình, và các nút thao tác (báo hoãn, hủy chuyến...)
function dongChuyen(c) {
  const laDi = c.chieu === "xuoi";
  const tt = NHAN_TRANG_THAI_CHUYEN[c.trang_thai];
  return `
    <div class="gx-chuyen gx-chuyen--bam${c.trang_thai === "chua_khoi_hanh" ? "" : " gx-chuyen--qua"}" data-mo-chuyen="${esc(c.id)}" role="button" tabindex="0" title="Bấm để xem chi tiết và thao tác">
      <span class="gx-chieu ${laDi ? "gx-chieu--di" : "gx-chieu--ve"}">${laDi ? "Đi" : "Về"}</span>
      <span class="gx-chuyen__gio"><b>${khoangGio(c)}</b><small>${ngayThang(c.gio_khoi_hanh)}</small></span>
      <span class="gx-chuyen__hanh-trinh">${esc(c.ten_diem_di)} <i aria-hidden="true">→</i> ${esc(c.ten_diem_den)}<small class="gx-chuyen__ma">${htmlMa(esc(c.ma))}</small></span>
      <span class="gx-chuyen__xe">${tt ? `<span class="gx-tt ${tt[1]}">${tt[0]}</span>` : htmlXeCuaChuyen(c)}</span>
    </div>`;
}

// Biển số xe của chuyến: có xe chạy thay thì hiện xe thay (kèm xe gốc mờ bên dưới), không thì xe gốc, chưa có thì "Chưa gán xe"
function htmlXeCuaChuyen(c) {
  if (c.bien_so_xe_thuc_te) {
    return `<span class="gx-xe-thay"><span class="xe-bien-so gx-bien-so">${esc(c.bien_so_xe_thuc_te)}</span><small>chạy thay ${esc(c.bien_so_xe || "xe gốc")}</small></span>`;
  }
  if (c.bien_so_xe) return `<span class="xe-bien-so gx-bien-so">${esc(c.bien_so_xe)}</span>`;
  return `<span class="cyn-chua-gan${c.dang_hoan ? " cyn-chua-gan--hoan" : ""}">${c.dang_hoan ? "Đang hoãn" : "Chưa gán xe"}</span>`;
}

const NHAN_MUC_DO = { khan: "Khẩn", canh_bao: "Cảnh báo", thong_tin: "Gợi ý" };

// Thời gian còn lại tới giờ khởi hành, dễ đọc: từ 1 ngày trở lên tính theo ngày ("1 ngày 13 giờ"), dưới 1 ngày theo giờ phút ("17 giờ 21 phút").
// Đã quá giờ thì trả { qua: true, chu: "1 giờ 20 phút" } (khoảng đã quá).
function thoiGianConLai(iso) {
  const phutTong = Math.round((new Date(iso).getTime() - Date.now()) / 60000);
  const phut = Math.abs(phutTong);
  const ngay = Math.floor(phut / 1440);
  const gio = Math.floor((phut % 1440) / 60);
  const le = phut % 60;
  let chu;
  if (ngay) chu = `${ngay} ngày${gio ? ` ${gio} giờ` : ""}`;
  else if (gio) chu = `${gio} giờ${le ? ` ${pad2(le)} phút` : ""}`;
  else chu = `${le} phút`;
  return { qua: phutTong < 0, chu };
}

// Dấu đếm nổi bật: "còn 17 giờ 21 phút" / "đã quá 1 giờ 20 phút". Phần tử mang data-han để bộ đếm tự cập nhật không cần tải lại.
function htmlConLai(iso, lop = "") {
  const t = thoiGianConLai(iso);
  return `<span class="gx-han ${t.qua ? "gx-han--qua" : ""} ${lop}" data-han="${esc(iso)}"><small>${t.qua ? "đã quá" : "còn"}</small><b>${t.chu}</b></span>`;
}

function capNhatDemNguoc() {
  document.querySelectorAll("[data-han]").forEach((el) => {
    const t = thoiGianConLai(el.dataset.han);
    el.classList.toggle("gx-han--qua", t.qua);
    el.innerHTML = `<small>${t.qua ? "đã quá" : "còn"}</small><b>${t.chu}</b>`;
  });
}

function htmlCanChuYTrongThe(ct) {
  if (!ct.can_chu_y.length) return "";
  return `<ul class="gx-cc-the">${ct.can_chu_y
    .map((v) => `<li class="gx-cc-the__dong gx-cc-the__dong--${v.muc_do}">${v.gio_khoi_hanh ? htmlConLai(v.gio_khoi_hanh, "gx-han--nho") : ""}<span>${esc(v.noi_dung)}</span></li>`)
    .join("")}</ul>`;
}

// Nút ở chân thẻ theo tình trạng xe của chu trình: chưa gán → Gán xe; có xe gốc → Đổi xe + Thay xe hỏng; đang có xe chạy thay → Đổi xe chạy thay + Trả xe gốc.
// Chu trình đã qua giờ hết (không còn chuyến chưa khởi hành) chỉ để quan sát — không có nút.
function htmlNutChuTrinh(ct) {
  if (!ct.con_chuyen_chua_chay) return "";
  const id = esc(ct.chu_trinh_id);
  const coXeGoc = ct.cac_chuyen.some((c) => c.xe_id);
  const coXeThay = ct.cac_chuyen.some((c) => c.xe_thuc_te_id);
  const nut = (hanhDong, nhan, lop) => `<button type="button" class="${lop} gx-nut-gan" data-chu-trinh="${id}" data-hanh-dong="${hanhDong}">${nhan}</button>`;
  if (ct.trang_thai_gan !== "da_gan") return nut("gan", "Gán xe", "btn-primary");
  if (coXeThay) return nut("tra", "Trả về xe gốc", "nv-btn-secondary") + nut("thay", "Đổi xe chạy thay", "nv-btn-secondary");
  return nut("thay", coXeGoc ? "Xe hỏng — xe khác chạy thay" : "Thay xe", "nv-btn-secondary") + nut("gan", "Đổi xe", "nv-btn-secondary")
    + nut("go", "Gỡ xe", "nv-btn-secondary");
}

function theChuTrinh(ct) {
  return `
    <article class="gx-ct gx-ct--${ct.con_chuyen_chua_chay ? ct.trang_thai_gan : "da-qua"}${ct.can_chu_y.some((v) => v.muc_do === "khan") ? " gx-ct--khan" : ""}" data-the="${esc(ct.chu_trinh_id)}">
      <header class="gx-ct__dau">
        <span class="gx-ct__tuyen"><strong>${esc(ct.ten_tuyen)}</strong>${htmlMa(esc(ct.ma_tuyen))}<span class="gx-ct__loai">${esc(ct.ten_loai_xe)}</span></span>
        ${ct.con_chuyen_chua_chay
          ? `<span class="pill pill--nho ${ct.trang_thai_gan === "da_gan" ? "pill--gia-vinh-vien" : "pill--gia-thoi-han"}">${NHAN_TRANG_THAI_GAN[ct.trang_thai_gan]}</span>`
          : '<span class="pill pill--nho pill--xam">Đã qua giờ</span>'}
      </header>
      ${htmlCanChuYTrongThe(ct)}
      <div class="gx-ct__chuyen">${ct.cac_chuyen.map(dongChuyen).join("")}</div>
      ${ct.con_chuyen_chua_chay ? `<footer class="gx-ct__chan">${htmlNutChuTrinh(ct)}</footer>` : ""}
    </article>`;
}

// ---------- Cần chú ý ----------
// Gom việc cần xử lý của mọi chu trình đang xem (theo bộ lọc tuyến) + sự cố đang xảy ra, khẩn nhất trước.
// Mỗi việc kèm nút hành động ứng với việc đó: thiếu xe → Gán xe; xe hỏng/cảnh báo vị trí → xe khác chạy thay; xe gốc đã sửa → trả về xe gốc.
const HANH_DONG_THEO_VIEC = {
  dang_hoan: ["gan", "Gán xe"],
  chua_gan_sap_toi: ["gan", "Gán xe"],
  xe_hong: ["thay", "Chọn xe thay"],
  xe_thieu_nhan_su: ["thay", "Chọn xe thay"],
  canh_bao_vi_tri: ["thay", "Xem và đổi xe"],
  xe_dang_su_co: ["thay", "Chọn xe thay"],
  xe_quay_ve_sai_diem: ["thay", "Chọn xe thay"],
  xe_goc_san_sang: ["tra", "Trả về xe gốc"],
};
const THU_TU_MUC_DO = { khan: 0, canh_bao: 1, thong_tin: 2 };

function gomViecCanChuY() {
  const viec = ketQua.viec_can_chu_y.map((v) => ({ muc_do: v.muc_do, ma: v.ma, noi_dung: v.noi_dung, chu_trinh_id: v.chu_trinh_id,
    tuyen: v.ten_tuyen, gio: v.gio_khoi_hanh, ma_chuyen: v.ma_chuyen ? [v.ma_chuyen] : [] }));
  const trongKhoang = new Set(ketQua.viec_can_chu_y.map((v) => String(v.chu_trinh_id)));
  const maTuyenDangChon = dsTuyen.find((t) => String(t.id) === locTuyen)?.ma;
  const ngaySuCo = (s) => khoaNgay(s.gio_khoi_hanh);
  // Chuyến gặp sự cố: lọc riêng theo tuyến, đoạn ngày và từ khóa
  dsSuCo
    .filter(
      (s) =>
        trongKhoang.has(String(s.chu_trinh_id)) ||
        ((!locTuyen || s.ma_tuyen === maTuyenDangChon) && !locLoaiXe && ngaySuCo(s) >= tuNgay && (!denNgay || ngaySuCo(s) <= denNgay) &&
          khopTuKhoa([s.ma, s.ma_tuyen, s.ten_tuyen, s.bien_so_xe].filter(Boolean)))
    )
    .forEach((s) =>
      viec.push({
        muc_do: "khan",
        ma: "su_co",
        noi_dung: `Chuyến ${s.ma}${s.bien_so_xe ? ` (xe ${s.bien_so_xe})` : ""} đang gặp sự cố${s.loai_su_co === "loi_nha_xe" ? " — lỗi nhà xe" : s.loai_su_co === "loi_khach_quan" ? " — lỗi khách quan" : ""}${s.ly_do_su_co ? `: ${s.ly_do_su_co}` : ""}`,
        chu_trinh_id: s.chu_trinh_id && trongHienTai.has(String(s.chu_trinh_id)) ? s.chu_trinh_id : null,
        tuyen: s.ten_tuyen,
        gio: s.gio_khoi_hanh,
        ma_chuyen: [s.ma],
      })
    );
  return viec.sort((a, b) => THU_TU_MUC_DO[a.muc_do] - THU_TU_MUC_DO[b.muc_do] || new Date(a.gio) - new Date(b.gio));
}

function renderCanChuY() {
  const o = document.getElementById("gx-can-chu-y");
  const viec = gomViecCanChuY();
  o.hidden = !viec.length;
  if (!viec.length) {
    o.innerHTML = "";
    return;
  }
  const soKhan = viec.filter((v) => v.muc_do === "khan").length;
  o.innerHTML = `
    <div class="gx-cc__dau"><strong>Cần chú ý</strong><span class="pill pill--nho ${soKhan ? "pill--gia-het-han" : "pill--gia-thoi-han"}">${viec.length} việc${soKhan ? ` · ${soKhan} khẩn` : ""}</span></div>
    <ul class="gx-cc__ds">
      ${viec
        .map((v) => {
          const hd = v.chu_trinh_id && HANH_DONG_THEO_VIEC[v.ma];
          return `<li class="gx-cc__muc gx-cc__muc--${v.muc_do}${v.chu_trinh_id ? " gx-cc__muc--bam-duoc" : ""}"${v.chu_trinh_id ? ` data-nhay="${esc(v.chu_trinh_id)}" tabindex="0" role="link" title="Bấm để chuyển tới chu trình này"` : ""}>
            <span class="gx-cc__nhan">${NHAN_MUC_DO[v.muc_do]}</span>
            <span class="gx-cc__nd">${esc(v.noi_dung)}<small>${esc(v.tuyen)} · khởi hành ${gioPhut(v.gio)} ${ngayThang(v.gio)} · mã chuyến ${v.ma_chuyen.map((m) => htmlMa(esc(m))).join(" ")}</small></span>
            ${v.ma === "su_co" ? "" : htmlConLai(v.gio, `gx-han--${v.muc_do}`)}
            ${hd ? `<button type="button" class="nv-btn-secondary gx-cc__nut" data-chu-trinh="${esc(v.chu_trinh_id)}" data-hanh-dong="${hd[0]}">${hd[1]}</button>` : ""}
          </li>`;
        })
        .join("")}
    </ul>`;
  o.querySelectorAll("[data-chu-trinh]").forEach((b) =>
    b.addEventListener("click", (e) => {
      e.stopPropagation(); // nút hành động không kích hoạt cả hàng (nhảy tới chu trình)
      lamHanhDong(b.dataset.chuTrinh, b.dataset.hanhDong);
    })
  );
  o.querySelectorAll("[data-nhay]").forEach((hang) => {
    hang.addEventListener("click", () => nhayToiChuTrinh(hang.dataset.nhay));
    hang.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); nhayToiChuTrinh(hang.dataset.nhay); }
    });
  });
}

function hienThiDanhSach() {
  renderOLoc();
  renderChips();
  renderCanChuY();
  const ds = dsChuTrinh;
  document.getElementById("loc-ket-qua").textContent = ketQua.tong ? `${ketQua.tong} chu trình` : "";
  renderPhanTrang();
  if (!ds.length) {
    let thongDiep = coLoc() ? "Không có chu trình nào khớp bộ lọc." : "Không có chu trình nào khởi hành từ hôm nay trở đi.";
    if (!dsTuyen.length) thongDiep = "Bạn chưa được phân công phụ trách tuyến nào — hãy liên hệ quản lý để được phân công.";
    gxDs.innerHTML = `<div class="kv-trong">${thongDiep}</div>`;
    return;
  }
  const theoNgay = new Map(); // giữ đúng thứ tự API (đã theo giờ khởi hành)
  ds.forEach((ct) => {
    const khoa = khoaNgay(ct.cac_chuyen[0].gio_khoi_hanh);
    if (!theoNgay.has(khoa)) theoNgay.set(khoa, []);
    theoNgay.get(khoa).push(ct);
  });
  gxDs.innerHTML = [...theoNgay.entries()]
    .map(
      ([khoa, list]) => `
        <section class="cyn-ngay">
          ${tieuDeNgay(khoa, list.length, list.filter((c) => c.con_chuyen_chua_chay && c.trang_thai_gan !== "da_gan").length)}
          <div class="gx-ct-luoi">${list.map(theChuTrinh).join("")}</div>
        </section>`
    )
    .join("");
  gxDs.querySelectorAll("[data-chu-trinh]").forEach((btn) => btn.addEventListener("click", () => lamHanhDong(btn.dataset.chuTrinh, btn.dataset.hanhDong || "gan")));
  gxDs.querySelectorAll("[data-mo-chuyen]").forEach((dong) => {
    dong.addEventListener("click", () => DdChuyen.moChiTiet(dong.dataset.moChuyen));
    dong.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); DdChuyen.moChiTiet(dong.dataset.moChuyen); }
    });
  });
}

// Thanh phân trang: ‹ 1 2 … 9 › (tối đa 7 nút số). Ẩn khi chỉ có 1 trang.
function renderPhanTrang() {
  const o = document.getElementById("gx-phan-trang");
  const soTrang = Math.max(1, Math.ceil(ketQua.tong / SO_DONG_MOI_TRANG));
  o.hidden = soTrang <= 1;
  if (soTrang <= 1) { o.innerHTML = ""; return; }
  const cacSo = new Set([1, soTrang, trang - 1, trang, trang + 1].filter((n) => n >= 1 && n <= soTrang));
  const ds = [...cacSo].sort((a, b) => a - b);
  let html = `<button type="button" class="gx-pt__nut" data-trang="${trang - 1}" ${trang <= 1 ? "disabled" : ""} aria-label="Trang trước">‹</button>`;
  ds.forEach((n, i) => {
    if (i && n - ds[i - 1] > 1) html += '<span class="gx-pt__cach">…</span>';
    html += `<button type="button" class="gx-pt__nut${n === trang ? " is-active" : ""}" data-trang="${n}" ${n === trang ? 'aria-current="page"' : ""}>${n}</button>`;
  });
  html += `<button type="button" class="gx-pt__nut" data-trang="${trang + 1}" ${trang >= soTrang ? "disabled" : ""} aria-label="Trang sau">›</button>`;
  html += `<span class="gx-pt__tom">Trang ${trang}/${soTrang} · ${ketQua.tong} chu trình</span>`;
  o.innerHTML = html;
  o.querySelectorAll("[data-trang]").forEach((b) =>
    b.addEventListener("click", () => {
      trang = Number(b.dataset.trang);
      taiDanhSach().then(() => document.getElementById("gx-ds").scrollIntoView({ block: "start", behavior: "smooth" }));
    })
  );
}

// Nạp danh sách tuyến cho ô lọc; chỉ hiện ô lọc khi có từ 2 tuyến trở lên
async function taiTuyen() {
  const o = document.getElementById("loc-tuyen");
  try {
    dsTuyen = await apiGet("/dieu-do/tuyen");
  } catch (err) {
    dsTuyen = [];
    console.error("Không tải được danh sách tuyến:", err);
  }
  if (locTuyen && !dsTuyen.some((t) => String(t.id) === locTuyen)) locTuyen = "";
  o.innerHTML = '<option value="">Tất cả tuyến</option>' + dsTuyen.map((t) => `<option value="${esc(t.id)}">${esc(t.ma)} · ${esc(t.ten)}</option>`).join("");
  o.value = locTuyen;
  o.hidden = dsTuyen.length < 2;
}

// Tham số lọc gửi lên máy chủ
function thamSoLoc() {
  const q = new URLSearchParams({ tu_ngay: tuNgay, trang: String(trang), so_dong: String(SO_DONG_MOI_TRANG), tinh_trang: locTinhTrang });
  if (denNgay) q.set("den_ngay", denNgay);
  if (locTuyen) q.set("tuyen_id", locTuyen);
  if (locLoaiXe) q.set("loai_xe_id", locLoaiXe);
  if (tuKhoa.trim()) q.set("tu_khoa", tuKhoa.trim());
  return q.toString();
}

// imLang = true: tải lại ngầm (định kỳ / sau thao tác) — không hiện "Đang tải...", lỗi thì giữ nguyên màn hình cũ
let phienTai = 0;
async function taiDanhSach(imLang = false) {
  if (denNgay && denNgay < tuNgay) {
    gxDs.innerHTML = '<div class="text-error">Ngày kết thúc phải từ ngày bắt đầu trở đi.</div>';
    return;
  }
  const phien = ++phienTai;
  if (!imLang) gxDs.innerHTML = '<div class="kv-trong">Đang tải...</div>';
  try {
    const [kq, suCo] = await Promise.all([
      apiGet(`/dieu-do/danh-sach-chu-trinh?${thamSoLoc()}`),
      apiGet("/dieu-do/su-co").catch(() => []), // sự cố chỉ là phần thêm: lỗi thì vẫn hiện danh sách chu trình
    ]);
    if (phien !== phienTai) return; // đã đổi bộ lọc trong lúc chờ — bỏ kết quả cũ
    // Trang đang xem vượt quá số trang (VD vừa gán xong, chu trình rời khỏi chip đang lọc) → lùi về trang cuối
    const soTrang = Math.max(1, Math.ceil(kq.tong / SO_DONG_MOI_TRANG));
    if (trang > soTrang) { trang = soTrang; return taiDanhSach(imLang); }
    ketQua = kq;
    dsChuTrinh = kq.cac_chu_trinh;
    dsSuCo = suCo;
    hienThiDanhSach();
  } catch (err) {
    if (!imLang && phien === phienTai) gxDs.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
  }
}

// ---------- Modal chọn xe (gan-xe-modal.js) ----------
async function lamHanhDong(chuTrinhId, hanhDong) {
  // Việc ở mục "Cần chú ý" có thể thuộc chu trình nằm ở trang khác → lấy riêng chu trình đó
  let ct = dsChuTrinh.find((c) => String(c.chu_trinh_id) === String(chuTrinhId));
  if (!ct) {
    try {
      ct = await apiGet(`/dieu-do/chu-trinh/${encodeURIComponent(chuTrinhId)}`);
    } catch (err) {
      return HopThoai.bao(err.message);
    }
  }
  if (hanhDong === "tra") return traXeGoc(ct);
  if (hanhDong === "go") return goXe(ct);
  const cheDo = hanhDong === "thay" ? "thay" : "gan";
  GanXeModal.mo(ct, {
    cheDo,
    khiXong: async (kq) => {
      const c = kq.cac_chuyen.find((x) => x.xe_id) || kq.cac_chuyen[0];
      // Chuyến đã quá giờ: sau khi gán sẽ rời trang này (chỉ hiện chuyến sắp chạy) — theo dõi tiếp ở tab Điều hành
      const quaGio = kq.cac_chuyen.some((x) => x.trang_thai === "chua_khoi_hanh" && new Date(x.gio_khoi_hanh) <= new Date());
      hienThongBao(
        (cheDo === "thay"
          ? `Đã cho xe ${c.bien_so_xe_thuc_te || ""} chạy thay các chuyến chưa khởi hành của chu trình; khách có vé đã được báo.`
          : `Đã gán xe ${c.bien_so_xe || ""} cho cả chuyến đi và chuyến về.`)
        + (quaGio ? " Chuyến đã quá giờ khởi hành — theo dõi tới lúc xuất phát ở tab Điều hành." : "")
      );
      await taiDanhSach(true);
    },
  });
}

// Gỡ xe gốc khỏi chu trình (gán nhầm, muốn chọn lại từ đầu); chuyến đã quá giờ chuyển "đang hoãn"
async function goXe(ct) {
  const c = ct.cac_chuyen.find((x) => x.xe_id && x.trang_thai === "chua_khoi_hanh");
  if (!c) return;
  if (!(await HopThoai.xacNhan({ tieuDe: `Gỡ xe ${c.bien_so_xe || ""}`, moTa: ["Gỡ xe khỏi chu trình (các chuyến chưa xuất phát).", "Khách có vé sẽ được báo."],
    nhanXacNhan: "Gỡ xe", nguy: true }))) return;
  try {
    await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(ct.chu_trinh_id)}/xe`);
    hienThongBao(`Đã gỡ xe ${c.bien_so_xe || ""} khỏi chu trình.`);
    await taiDanhSach(true);
  } catch (err) {
    hienThongBao(err.message);
  }
}

// UC-20 nửa sau: xe gốc đã sửa xong → các chuyến chưa khởi hành chạy lại bằng xe gốc
async function traXeGoc(ct) {
  const goc = ct.cac_chuyen.find((c) => c.xe_thuc_te_id);
  if (!goc || !(await HopThoai.xacNhan({ tieuDe: "Trả về xe gốc", moTa: [`Trả chu trình này về xe gốc ${goc.bien_so_xe || ""}?`,
    `Xe ${goc.bien_so_xe_thuc_te || "đang chạy thay"} sẽ thôi chạy thay các chuyến chưa khởi hành.`], nhanXacNhan: "Trả về xe gốc" }))) return;
  try {
    await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(ct.chu_trinh_id)}/xe-thay-the`);
    hienThongBao(`Đã trả chu trình về xe gốc ${goc.bien_so_xe || ""}.`);
    await taiDanhSach(true);
  } catch (err) {
    hienThongBao(err.message);
  }
}

// ---------- Nhảy tới một chu trình (bấm thông báo: /gan-xe.html?chu_trinh=<id>) ----------
// Cuộn tới thẻ và làm nổi bật vài giây. Thẻ đang bị bộ lọc ẩn thì bỏ lọc; ngoài cửa sổ đang xem thì mở rộng lên 7 ngày rồi thử lại.
function idChuTrinhTuUrl(search) {
  return new URLSearchParams(search).get("chu_trinh");
}

async function nhayToiChuTrinh(id) {
  if (!id) return;
  const tim = () => [...gxDs.querySelectorAll("[data-the]")].find((e) => e.dataset.the === id);
  if (!tim()) {
    // Không có ở trang đang xem: bỏ lọc, chuyển đoạn ngày về đúng ngày của chu trình đó rồi tải lại
    let ct;
    try {
      ct = await apiGet(`/dieu-do/chu-trinh/${encodeURIComponent(id)}`);
    } catch (_) {
      hienThongBao("Chu trình trong thông báo không còn tồn tại hoặc không thuộc tuyến bạn phụ trách.");
      return;
    }
    xoaLoc();
    tuNgay = denNgay = khoaNgay(ct.cac_chuyen[0].gio_khoi_hanh);
    document.getElementById("loc-tu-ngay").value = tuNgay;
    document.getElementById("loc-den-ngay").value = denNgay;
    await taiDanhSach(true);
  }
  const the = tim();
  if (!the) {
    hienThongBao("Không tìm thấy chu trình trong thông báo trong danh sách.");
    return;
  }
  the.scrollIntoView({ block: "center", behavior: "smooth" });
  the.classList.remove("gx-ct--chon");
  void the.offsetWidth; // chạy lại hiệu ứng nếu đang nổi bật
  the.classList.add("gx-ct--chon");
  setTimeout(() => the.classList.remove("gx-ct--chon"), 4000);
}

// ---------- Khởi động ----------
const nguoiDung = yeuCauVaiTro("dieu_do_vien"); // quản lý giám sát ở trang Chuyến của mình, không gán xe thay (chốt 29/11/2026)
if (nguoiDung) {
  renderSidebar(document.getElementById("nv-sidebar"), "/nhan-vien/dieu-do/gan-xe.html", menuDieuDoCho(nguoiDung.vaiTro), "Điều độ");
  // Thao tác trong hộp chi tiết chuyến (báo hoãn, hủy chuyến, đổi xe...) xong → báo kết quả và tải lại danh sách
  DdChuyen.datKhiThayDoi((thongBao) => { if (thongBao) hienThongBao(thongBao); taiDanhSach(true); });
  // Mỗi ô lọc đổi thì tải lại từ trang 1 (máy chủ lọc + phân trang)
  const ganOLoc = (id, suKien, gan) =>
    document.getElementById(id).addEventListener(suKien, (e) => {
      gan(e.target.value);
      trang = 1;
      luuBoLoc();
      taiDanhSach();
    });
  ganOLoc("loc-tuyen", "change", (v) => (locTuyen = v));
  ganOLoc("loc-loai-xe", "change", (v) => (locLoaiXe = v));
  const oTu = document.getElementById("loc-tu-ngay");
  const oDen = document.getElementById("loc-den-ngay");
  oTu.value = tuNgay;
  ganOLoc("loc-tu-ngay", "change", (v) => (tuNgay = v || homNayISO()));
  ganOLoc("loc-den-ngay", "change", (v) => (denNgay = v));
  oTu.addEventListener("change", () => { if (!oTu.value) oTu.value = tuNgay; });
  const oTim = document.getElementById("loc-tim");
  oTim.value = tuKhoa;
  let henTim = null;
  oTim.addEventListener("input", () => {
    clearTimeout(henTim);
    henTim = setTimeout(() => { tuKhoa = oTim.value; trang = 1; luuBoLoc(); taiDanhSach(); }, 350);
  });
  oTim.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && oTim.value) { oTim.value = ""; tuKhoa = ""; trang = 1; luuBoLoc(); taiDanhSach(); }
  });
  document.getElementById("loc-xoa").addEventListener("click", () => { xoaLoc(); taiDanhSach(); });
  taiTuyen().then(() => {
    // Real-time: chuyến của các tuyến mình phụ trách đổi (điều độ viên khác gán / đổi xe / hủy, phụ xe xuất phát, job chuyển "đang hoãn"...)
    // → tải lại danh sách + hộp chi tiết đang mở. Đang chọn xe trong hộp gán xe thì đợi.
    ThoiGianThuc.theoDoi("gan-xe", dsTuyen.map((t) => `tuyen:${t.id}`), () => { taiDanhSach(true); DdChuyen.lamMoiHopDangMo(); },
      { ban: () => GanXeModal.dangMo() });
    return taiDanhSach();
  }).then(() => {
    const id = idChuTrinhTuUrl(location.search);
    if (id) {
      nhayToiChuTrinh(id);
      history.replaceState(null, "", location.pathname); // tải lại trang không nhảy lần nữa
    }
  });
  // Bấm thông báo của chính trang này (chuông gọi pushState rồi phát sự kiện) — không tải lại trang
  window.addEventListener("nv-duong-dan-doi", (e) => {
    const id = idChuTrinhTuUrl(e.detail.search);
    if (id) {
      nhayToiChuTrinh(id);
      history.replaceState(null, "", location.pathname);
    }
  });
  // Làm mới ngầm mỗi phút và khi quay lại tab: việc "Cần chú ý" đổi theo thời gian (còn ≤48/6 giờ, quá giờ → đang hoãn) và theo người khác thao tác
  setInterval(() => { if (!document.hidden) taiDanhSach(true); }, 60000);
  setInterval(capNhatDemNguoc, 20000); // đếm lùi giữa hai lần tải lại
  document.addEventListener("visibilitychange", () => { if (!document.hidden) taiDanhSach(true); });
}
