/* tao-don.js — tab Tiếp nhận gửi hàng tại quầy: chọn lộ trình, báo giá, tạo đơn. */

async function taiLoaiHang() {
  const select = $("loai_hang_id");
  try {
    state.loaiHang = await apiGet("/gui-hang/loai-hang");
    const hopLe = state.loaiHang.filter(l => !l.la_hang_cam);
    const cam = state.loaiHang.filter(l => l.la_hang_cam);
    const opt = l => `<option value="${escapeHtml(l.id)}">${escapeHtml(l.ten)}</option>`;
    // Hàng cấm vẫn hiện để nhân viên đối chiếu với món khách mang tới, nhưng không chọn được:
    // chọn vào cũng chỉ để bị từ chối. BE vẫn chặn lại nếu ai gọi API trực tiếp.
    const optCam = l => `<option value="${escapeHtml(l.id)}" disabled>${escapeHtml(l.ten)}</option>`;
    select.innerHTML = '<option value="">-- Chọn loại hàng hóa --</option>'
      + hopLe.map(opt).join("")
      + (cam.length ? `<optgroup label="⛔ Hàng cấm — từ chối tiếp nhận (không chọn được)">${cam.map(optCam).join("")}</optgroup>` : "");
  } catch (err) {
    select.innerHTML = '<option value="">⚠️ Không tải được danh mục</option>';
    showToast("error", "Lỗi tải loại hàng", err.message);
  }
}

// Gợi ý nhanh cho ô "Chi tiết hàng" theo loại hàng (khớp theo tên loại; loại mới chưa có trong bảng dùng danh sách chung)
const GOI_Y_MO_TA_HANG = [
  { khop: /thông thường/i, ds: ["Quần áo", "Giày dép", "Đồ gia dụng", "Sách vở", "Đồ chơi", "Phụ tùng xe"] },
  { khop: /dễ vỡ/i, ds: ["Đồ gốm sứ", "Đồ thủy tinh", "Điện thoại", "Máy tính", "Đồ điện tử"] },
  { khop: /tài liệu|giấy tờ/i, ds: ["Hồ sơ", "Hợp đồng", "Hóa đơn", "Giấy tờ tùy thân"] },
  { khop: /đông lạnh|thực phẩm/i, ds: ["Hải sản", "Thịt", "Rau củ quả", "Bánh kẹo", "Đặc sản"] },
];
const GOI_Y_MO_TA_CHUNG = ["Quần áo", "Giày dép", "Đồ gia dụng", "Đồ điện tử"];

function veGoiYMoTaHang(loai) {
  const hop = $("goiYMoTaHang");
  if (!loai || loai.la_hang_cam) {
    hop.hidden = true;
    hop.replaceChildren();
    return;
  }
  const ds = GOI_Y_MO_TA_HANG.find(g => g.khop.test(loai.ten))?.ds || GOI_Y_MO_TA_CHUNG;
  hop.replaceChildren(...ds.map(chu => {
    const nut = taoEl("button", "goi-y-hang__nut", chu);
    nut.type = "button";
    nut.dataset.goiY = chu;
    return nut;
  }));
  hop.hidden = false;
}

/** Bấm gợi ý: thêm vào cuối ô (cách nhau dấu phẩy), đã có thì thôi; con trỏ về ô để gõ tiếp số lượng. */
function chenGoiYMoTaHang(e) {
  const nut = e.target.closest("[data-goi-y]");
  if (!nut) return;
  const o = $("mo_ta_hang");
  const hienTai = o.value.trim().replace(/,\s*$/, "");
  const daCo = hienTai.split(",").map(s => s.trim().toLowerCase()).some(s => s.endsWith(nut.dataset.goiY.toLowerCase()));
  if (!daCo) o.value = (hienTai ? `${hienTai}, ${nut.dataset.goiY}` : nut.dataset.goiY).slice(0, 200);
  o.focus();
  o.setSelectionRange(o.value.length, o.value.length);
}

function xuLyChonLoaiHang() {
  const loai = state.loaiHang.find(l => l.id === $("loai_hang_id").value);
  veGoiYMoTaHang(loai);
  const canhBao = $("canhBaoHangCam");
  const laCam = Boolean(loai && loai.la_hang_cam);
  canhBao.hidden = !laCam;
  canhBao.textContent = laCam
    ? `⛔ "${loai.ten}" thuộc danh mục hàng cấm vận chuyển — TỪ CHỐI tiếp nhận đơn này.`
    : "";
  $("btnTaoDon").disabled = laCam;
}

async function taiDiemNhanKhaDung() {
  const selectKv = $("khu_vuc_den");
  try {
    state.diemNhan = await apiGet("/gui-hang/diem-nhan-kha-dung");
    if (!state.diemNhan.length) {
      selectKv.innerHTML = '<option value="">⚠️ Chưa có tuyến nào nối văn phòng này với văn phòng ở khu vực khác</option>';
      return;
    }
    selectKv.innerHTML = '<option value="">-- Chọn khu vực đến --</option>' + state.diemNhan
      .map(kv => `<option value="${escapeHtml(kv.khu_vuc_id)}">${escapeHtml(kv.ten_khu_vuc)}${kv.tinh_thanh ? ` (${escapeHtml(kv.tinh_thanh)})` : ""}</option>`)
      .join("");
  } catch (err) {
    selectKv.innerHTML = '<option value="">⚠️ Không tải được điểm đến</option>';
    showToast("error", "Lỗi tải điểm đến", err.message);
  }
}

function datLaiChonTuyen(thongDiep) {
  const selectTuyen = $("tuyen_id");
  selectTuyen.innerHTML = `<option value="">${escapeHtml(thongDiep)}</option>`;
  selectTuyen.disabled = true;
}

function xuLyChonKhuVuc() {
  const kv = state.diemNhan.find(k => k.khu_vuc_id === $("khu_vuc_den").value);
  const selectVp = $("diem_nhan_id");
  datLaiChonTuyen("-- Chọn văn phòng nhận trước --");
  if (!kv) {
    selectVp.innerHTML = '<option value="">-- Chọn khu vực trước --</option>';
    selectVp.disabled = true;
    return;
  }
  selectVp.innerHTML = '<option value="">-- Chọn văn phòng nhận --</option>' + kv.van_phong
    .map(vp => `<option value="${escapeHtml(vp.id)}">${escapeHtml(vp.ten)}${vp.dia_chi ? ` — ${escapeHtml(vp.dia_chi)}` : ""}</option>`)
    .join("");
  selectVp.disabled = false;
}

async function xuLyChonVanPhongNhan() {
  const diemNhanId = $("diem_nhan_id").value;
  if (!diemNhanId) {
    datLaiChonTuyen("-- Chọn văn phòng nhận trước --");
    return;
  }
  const phien = ++state.phienTuyen;
  datLaiChonTuyen("Đang tìm tuyến...");
  try {
    const tuyen = await apiGet(`/gui-hang/tuyen-phu-hop${taoQuery({ diem_nhan_id: diemNhanId })}`);
    if (phien !== state.phienTuyen) return; // đã đổi văn phòng khác trong lúc chờ
    const selectTuyen = $("tuyen_id");
    if (!tuyen.length) {
      datLaiChonTuyen("⚠️ Không có tuyến nào nối 2 văn phòng — từ chối nhận");
      showToast("warning", "Không có tuyến phù hợp", "Chưa có tuyến nào đi qua văn phòng gửi và văn phòng nhận đã chọn.");
      return;
    }
    const opt = t => `<option value="${escapeHtml(t.id)}">${escapeHtml(t.ma ? `[${t.ma}] ${t.ten}` : t.ten)}</option>`;
    selectTuyen.innerHTML = (tuyen.length > 1 ? '<option value="">-- Có nhiều tuyến, chọn 1 tuyến --</option>' : "")
      + tuyen.map(opt).join("");
    selectTuyen.disabled = false;
  } catch (err) {
    if (phien !== state.phienTuyen) return;
    datLaiChonTuyen("⚠️ Không tải được tuyến");
    showToast("error", "Lỗi tìm tuyến", err.message);
  }
}

function capNhatXacNhanThuTruoc() {
  const traTruoc = document.querySelector('input[name="phuong_thuc_thanh_toan"]:checked')?.value === "nguoi_gui_tra_truoc";
  $("xacNhanThuTruocWrap").hidden = !traTruoc;
  if (!traTruoc) $("xacNhanDaThuTruoc").checked = false;
}

// Gợi ý khách quen: gõ đủ SĐT → lấy các tên từng đi kèm SĐT này ở đơn của văn phòng.
const CAU_HINH_GOI_Y = {
  gui: { sdt: "sdt_nguoi_gui", ten: "ten_nguoi_gui", danhSach: "goiYTenGui" },
  nhan: { sdt: "sdt_nguoi_nhan", ten: "ten_nguoi_nhan", danhSach: "goiYTenNhan" },
};
const henGioGoiY = { gui: null, nhan: null };

async function goiYKhach(vaiTro) {
  if (laQuanLyXem()) return;
  const cfg = CAU_HINH_GOI_Y[vaiTro];
  const form = $("formTaoDon");
  const sdt = form.elements[cfg.sdt].value.trim();
  const danhSach = $(cfg.danhSach);
  danhSach.replaceChildren();
  if (!/^[0-9]{10,11}$/.test(sdt)) return;

  const phien = ++state.phienGoiY[vaiTro];
  let ds;
  try {
    ds = await apiGet(`/gui-hang/goi-y-khach${taoQuery({ sdt, vai_tro: vaiTro })}`);
  } catch (_) {
    return; // gợi ý chỉ là tiện ích — lỗi thì nhân viên cứ nhập tay
  }
  // Bỏ kết quả cũ nếu nhân viên đã sửa SĐT hoặc gõ SĐT khác trong lúc chờ.
  if (phien !== state.phienGoiY[vaiTro] || form.elements[cfg.sdt].value.trim() !== sdt) return;

  danhSach.replaceChildren(...ds.map(g => {
    const o = document.createElement("option");
    o.value = g.ten;
    o.label = `${g.so_don} đơn, gần nhất ${dinhDangNgay(g.lan_cuoi)}`;
    return o;
  }));
  const oTen = form.elements[cfg.ten];
  if (ds.length && !oTen.value.trim()) oTen.value = ds[0].ten;
}

function henGioGoiYKhach(vaiTro) {
  clearTimeout(henGioGoiY[vaiTro]);
  henGioGoiY[vaiTro] = setTimeout(() => goiYKhach(vaiTro), 300);
}

function docSoDuong(id) {
  const v = $(id).value.trim();
  return v === "" ? null : Number(v);
}

function thuThapDuLieuTaoDon() {
  const form = $("formTaoDon");
  const sdtRegex = /^[0-9]{10,11}$/;
  const ten = n => form.elements[n].value.trim();
  const sdt = n => form.elements[n].value.trim();

  const loi = (msg, el) => {
    showToast("warning", "Thiếu / sai thông tin", msg);
    el?.focus();
    return null;
  };

  if (!ten("ten_nguoi_gui")) return loi("Nhập họ tên người gửi.", form.elements.ten_nguoi_gui);
  if (!sdtRegex.test(sdt("sdt_nguoi_gui"))) return loi("SĐT người gửi phải gồm 10-11 chữ số.", form.elements.sdt_nguoi_gui);
  if (!ten("ten_nguoi_nhan")) return loi("Nhập họ tên người nhận.", form.elements.ten_nguoi_nhan);
  if (!sdtRegex.test(sdt("sdt_nguoi_nhan"))) return loi("SĐT người nhận phải gồm 10-11 chữ số.", form.elements.sdt_nguoi_nhan);
  if (!$("diem_nhan_id").value) return loi("Chọn khu vực đến và văn phòng nhận.", $("khu_vuc_den"));
  if (!$("tuyen_id").value) return loi("Chọn tuyến vận chuyển.", $("tuyen_id"));

  const loai = state.loaiHang.find(l => l.id === $("loai_hang_id").value);
  if (!loai) return loi("Chọn loại hàng hóa.", $("loai_hang_id"));
  if (loai.la_hang_cam) return loi(`"${loai.ten}" là hàng cấm — từ chối tiếp nhận.`, $("loai_hang_id"));
  const moTa = $("mo_ta_hang").value.trim().replace(/\s+/g, " ").replace(/,\s*$/, "");
  if (moTa.length < 2) return loi("Nhập chi tiết hàng bên trong (VD: 2 thùng quần áo, 1 đôi giày).", $("mo_ta_hang"));

  const soKienNhap = Number($("so_kien").value);
  if (!Number.isInteger(soKienNhap) || soKienNhap < 1 || soKienNhap > 99) return loi("Số kiện từ 1 đến 99.", $("so_kien"));
  const canNang = docSoDuong("can_nang_kg");
  if (!canNang || canNang <= 0) return loi("Nhập cân nặng thực tế (kg).", $("can_nang_kg"));
  for (const id of ["dai_cm", "rong_cm", "cao_cm"]) {
    const v = docSoDuong(id);
    if (v !== null && v <= 0) return loi("Kích thước phải lớn hơn 0.", $(id));
  }

  const giaCuoc = parseInt($("gia_cuoc").value, 10);
  if (isNaN(giaCuoc) || giaCuoc < 1000) return loi("Nhập cước vận chuyển (tối thiểu 1.000 đ).", $("gia_cuoc"));

  const phuongThuc = form.elements.phuong_thuc_thanh_toan.value;
  const daThu = $("xacNhanDaThuTruoc").checked;
  if (phuongThuc === "nguoi_gui_tra_truoc" && !daThu) {
    return loi("Xác nhận đã thu đủ cước từ người gửi tại quầy.", $("xacNhanDaThuTruoc"));
  }

  const optVp = $("diem_nhan_id").selectedOptions[0];
  return {
    body: {
      tuyen_id: $("tuyen_id").value,
      diem_gui_id: state.vanPhong.id,
      diem_nhan_id: $("diem_nhan_id").value,
      loai_hang_id: loai.id,
      mo_ta_hang: moTa,
      so_kien: soKienNhap,
      can_nang_kg: canNang,
      dai_cm: docSoDuong("dai_cm"),
      rong_cm: docSoDuong("rong_cm"),
      cao_cm: docSoDuong("cao_cm"),
      gia_cuoc: giaCuoc,
      ten_nguoi_gui: ten("ten_nguoi_gui"),
      sdt_nguoi_gui: sdt("sdt_nguoi_gui"),
      ten_nguoi_nhan: ten("ten_nguoi_nhan"),
      sdt_nguoi_nhan: sdt("sdt_nguoi_nhan"),
      phuong_thuc_thanh_toan: phuongThuc,
      xac_nhan_da_thu: phuongThuc === "nguoi_gui_tra_truoc" && daThu,
    },
    hienThi: {
      vanPhongNhan: optVp ? optVp.textContent : "",
      tuyen: $("tuyen_id").selectedOptions[0]?.textContent || "",
      loaiHang: loai.ten,
    },
  };
}

function xuLyGuiFormTaoDon(e) {
  e.preventDefault();
  if (state.dangTaoDon) return;
  const duLieu = thuThapDuLieuTaoDon();
  if (!duLieu) return;
  state.duLieuTaoDon = duLieu;
  hienXacNhanTaoDon(duLieu);
}

/** Mở hộp xác nhận tạo đơn. canhBao: đoạn nhắc thêm ở đầu (đơn khôi phục sau khi tải lại trang). */
function hienXacNhanTaoDon(duLieu, canhBao = "") {
  const b = duLieu.body;
  const dong = (nhan, giaTri) => `<div class="receipt-row"><span>${nhan}</span><strong>${escapeHtml(giaTri)}</strong></div>`;
  $("xnNoiDung").innerHTML = `
    ${canhBao ? `<p class="card-desc"><strong>${escapeHtml(canhBao)}</strong></p>` : ""}
    ${dong("Người gửi:", `${b.ten_nguoi_gui} — ${b.sdt_nguoi_gui}`)}
    ${dong("Người nhận:", `${b.ten_nguoi_nhan} — ${b.sdt_nguoi_nhan}`)}
    ${dong("Văn phòng nhận:", duLieu.hienThi.vanPhongNhan)}
    ${dong("Tuyến:", duLieu.hienThi.tuyen)}
    ${dong("Hàng hóa:", `${duLieu.hienThi.loaiHang} — ${dinhDangKg(b.can_nang_kg)}${b.so_kien > 1 ? ` · ${b.so_kien} kiện` : ""}`)}
    ${b.mo_ta_hang ? dong("Chi tiết hàng:", b.mo_ta_hang) : ""}
    ${dong("Hình thức:", laCod(b) ? "Người nhận trả cước khi lấy hàng (COD)" : "Người gửi trả trước (đã thu tại quầy)")}
    <div class="receipt-row total"><span>CƯỚC VẬN CHUYỂN:</span><span>${escapeHtml(dinhDangTien(b.gia_cuoc))}</span></div>
    <p class="card-desc">Đọc lại thông tin và cước cho khách. Chỉ bấm tạo đơn khi khách đã đồng ý.</p>`;
  moModal("modalXacNhanTaoDon");
}

async function xacNhanTaoDon() {
  if (state.dangTaoDon || !state.duLieuTaoDon) return;
  state.dangTaoDon = true;
  const btn = $("btnXacNhanTaoDon");
  btn.disabled = true;
  try {
    // Cùng nội dung → cùng khóa: bấm 2 lần / gửi lại sau lỗi mạng chỉ tạo 1 đơn.
    const json = JSON.stringify(state.duLieuTaoDon.body);
    if (!state.khoaTaoDon || state.khoaTaoDon.json !== json) {
      state.khoaTaoDon = { json, khoa: taoKhoaNgauNhien() };
    }
    // Lưu trước khi gửi: tải lại trang lúc đang chờ phản hồi vẫn biết khóa cũ để hỏi lại server.
    luuDonChoTao(state.duLieuTaoDon, state.khoaTaoDon.khoa);
    const don = await apiPost("/gui-hang/tao-don", state.duLieuTaoDon.body, { "Idempotency-Key": state.khoaTaoDon.khoa });
    xoaDonChoTao();
    state.khoaTaoDon = null;
    dongModal("modalXacNhanTaoDon");
    datLaiFormTaoDon();
    showToast("success", "Tạo đơn thành công", `Đơn ${don.ma_van_don} đã được tiếp nhận.`);
    hienThiBienNhan(don);
    capNhatSoDonHomNay();
  } catch (err) {
    // Lỗi 4xx: server đã từ chối nên chắc chắn chưa có đơn. Mất mạng / 5xx: có thể đơn đã vào DB → giữ khóa.
    if (err instanceof LoiApi && err.status >= 400 && err.status < 500) xoaDonChoTao();
    showToast("error", "Không tạo được đơn", err.message);
  } finally {
    state.dangTaoDon = false;
    btn.disabled = false;
  }
}

// ====================================================================
// Đơn đang tạo dở khi tải lại trang (chống tạo trùng — NGHIEP_VU_GUI_HANG.md mục 5.1)
// Khóa chống trùng chỉ nằm trong bộ nhớ thì F5 lúc đang chờ phản hồi sẽ mất khóa: nhập lại → đơn thứ 2.
// sessionStorage giữ theo từng tab nên 2 tab không đè đơn của nhau.
// ====================================================================

const KHOA_DON_CHO_TAO = "gui_hang_don_cho_tao";

function luuDonChoTao(duLieu, khoa) {
  try {
    sessionStorage.setItem(KHOA_DON_CHO_TAO, JSON.stringify({ nguoi_dung_id: state.nguoiDungId, khoa, duLieu }));
  } catch (_) {}
}

function xoaDonChoTao() {
  try { sessionStorage.removeItem(KHOA_DON_CHO_TAO); } catch (_) {}
}

function docDonChoTao() {
  try { return JSON.parse(sessionStorage.getItem(KHOA_DON_CHO_TAO) || "null"); } catch (_) { return null; }
}

/** Mở trang mà còn đơn đang gửi dở: hỏi server khóa đó đã tạo đơn chưa.
 * Đã tạo → hiện biên nhận. Chưa → mở lại hộp xác nhận với ĐÚNG nội dung + khóa cũ (khách có thể đã đi nên không tự gửi). */
async function khoiPhucDonChoTao() {
  const cho = docDonChoTao();
  if (!cho) return;
  if (!cho.khoa || !cho.duLieu?.body || cho.nguoi_dung_id !== state.nguoiDungId) {
    xoaDonChoTao();
    return;
  }
  try {
    const don = await apiGet(`/gui-hang/tao-don/khoa/${encodeURIComponent(cho.khoa)}`);
    xoaDonChoTao();
    showToast("success", "Đơn đã được tạo trước khi tải lại trang", `Đơn ${don.ma_van_don} đã có trong hệ thống — không cần tạo lại.`, 8000);
    hienThiBienNhan(don);
    capNhatSoDonHomNay();
  } catch (err) {
    if (!(err instanceof LoiApi && err.status === 404)) {
      showToast("warning", "Chưa kiểm tra được đơn đang tạo dở", `${err.message}. Tải lại trang để kiểm tra lại trước khi nhập đơn mới.`, 8000);
      return; // giữ khóa để lần sau hỏi lại
    }
    xoaDonChoTao();
    state.duLieuTaoDon = cho.duLieu;
    state.khoaTaoDon = { json: JSON.stringify(cho.duLieu.body), khoa: cho.khoa };
    chuyenTab("tao-don");
    hienXacNhanTaoDon(cho.duLieu,
      "⚠️ Đơn này CHƯA được tạo: trang bị tải lại trước khi nhận được phản hồi. Hỏi lại khách — chỉ bấm tạo nếu khách vẫn gửi.");
  }
}

function datLaiFormTaoDon() {
  $("formTaoDon").reset();
  state.duLieuTaoDon = null;
  state.khoaTaoDon = null;
  $("goiYTenGui").replaceChildren();
  $("goiYTenNhan").replaceChildren();
  $("diem_nhan_id").innerHTML = '<option value="">-- Chọn khu vực trước --</option>';
  $("diem_nhan_id").disabled = true;
  datLaiChonTuyen("-- Chọn văn phòng nhận trước --");
  xuLyChonLoaiHang();
  capNhatXacNhanThuTruoc();
}

// Các ô cho biết nhân viên đã bắt đầu nhập 1 đơn (ô chọn sẵn mặc định như hình thức thanh toán không tính)
const O_NHAP_TAO_DON = [
  "ten_nguoi_gui", "sdt_nguoi_gui", "ten_nguoi_nhan", "sdt_nguoi_nhan",
  "khu_vuc_den", "loai_hang_id", "mo_ta_hang", "can_nang_kg", "dai_cm", "rong_cm", "cao_cm", "gia_cuoc",
];

function formTaoDonDangNhapDo() {
  return O_NHAP_TAO_DON.some(id => String($(id)?.value ?? "").trim() !== "");
}

/** Tải lại / đóng tab / bấm Đăng xuất khi đơn đang nhập dở → trình duyệt hỏi lại, tránh mất dữ liệu khách đang đứng chờ.
 * Bị buộc đăng xuất (hết phiên) thì không hỏi — dữ liệu cũng không gửi được nữa. */
window.addEventListener("beforeunload", e => {
  if (window.boQuaCanhBaoRoiTrang || laQuanLyXem() || !formTaoDonDangNhapDo()) return;
  e.preventDefault();
  e.returnValue = "";
});

async function capNhatSoDonHomNay() {
  if (laQuanLyXem()) return;
  try {
    const homNay = ngayISO(new Date());
    const tk = await apiGet(`/gui-hang/thong-ke${taoQuery({ tu_ngay: homNay, den_ngay: homNay })}`);
    datText("stat-tao-don-count", tk.tong_don_gui_di);
  } catch (_) {}
}

