/* thong-ke.js — tab Thống kê & đối soát tiền mặt: chọn kỳ (Ngày / Tuần / Tháng / Năm / Tùy chọn), tải số liệu, vẽ.
   Giao diện dùng chung với trang Thống kê của quản lý: quan-ly/thong-ke.css (lớp tkq-) và quan-ly/thong-ke-bieu-do.js (BD). */

const SO_NGAY_CHUOI_THEO_NGAY_TOI_DA = 62; // khớp backend: dài hơn thì chia theo tháng
const SO_NGAY_THONG_KE_TOI_DA = 366;       // khớp backend: khoảng tối đa 1 năm
const TEN_THU_TK = ["CN", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"];
// Màu biểu đồ giống trang Thống kê của quản lý
const MAU_TK = { s1: "#2a78d6", s2: "#eb6834", s3: "#1baf7a", s4: "#eda100", nguy: "#d03b3b" };

// ---------------------------------------------------------------- kỳ thống kê (hàm thuần)
const _so2 = n => String(n).padStart(2, "0");
const _utc = iso => { const [y, m, d] = iso.split("-").map(Number); return Date.UTC(y, m - 1, d); };
const _iso = ms => { const t = new Date(ms); return `${t.getUTCFullYear()}-${_so2(t.getUTCMonth() + 1)}-${_so2(t.getUTCDate())}`; };
const _dmy = iso => iso.split("-").reverse().join("/");
const _dm = iso => _dmy(iso).slice(0, 5);
const _ngayCuoiThang = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate(); // m: 1..12
const _congNgay = (iso, n) => _iso(_utc(iso) + n * 86400000);

function soNgayGiua(tu, den) {
  return Math.round((_utc(den) - _utc(tu)) / 86400000);
}

/** Kỳ từ chế độ + mốc. Tuần/Tháng/Năm chuẩn hóa theo `tu` (tuần bắt đầu thứ 2). */
function taoKy(cheDo, tu, den) {
  const [y, m] = tu.split("-").map(Number);
  if (cheDo === "ngay") {
    return { cheDo, tu, den: tu, donVi: "gio", nhan: `${TEN_THU_TK[new Date(_utc(tu)).getUTCDay()]}, ${_dmy(tu)}`, slug: tu };
  }
  if (cheDo === "tuan") {
    const dau = _congNgay(tu, -((new Date(_utc(tu)).getUTCDay() || 7) - 1));
    const cuoi = _congNgay(dau, 6);
    return { cheDo, tu: dau, den: cuoi, donVi: "ngay", nhan: `Tuần ${_dm(dau)} – ${_dmy(cuoi)}`, slug: `tuan_${dau}` };
  }
  if (cheDo === "thang") {
    const dau = `${y}-${_so2(m)}-01`;
    return { cheDo, tu: dau, den: `${y}-${_so2(m)}-${_so2(_ngayCuoiThang(y, m))}`, donVi: "ngay",
      nhan: `Tháng ${m}/${y}`, slug: `${y}-${_so2(m)}` };
  }
  if (cheDo === "nam") {
    return { cheDo, tu: `${y}-01-01`, den: `${y}-12-31`, donVi: "thang", nhan: `Năm ${y}`, slug: String(y) };
  }
  return { cheDo: "tuy_chon", tu, den, donVi: soNgayGiua(tu, den) < SO_NGAY_CHUOI_THEO_NGAY_TOI_DA ? "ngay" : "thang",
    nhan: `${_dmy(tu)} – ${_dmy(den)}`, slug: `${tu}_${den}` };
}

/** Lùi (-1) / tiến (1) một kỳ cùng loại. Tùy chọn thì giữ nguyên. */
function dichKy(ky, buoc) {
  const [y, m] = ky.tu.split("-").map(Number);
  if (ky.cheDo === "ngay") return taoKy("ngay", _congNgay(ky.tu, buoc));
  if (ky.cheDo === "tuan") return taoKy("tuan", _congNgay(ky.tu, 7 * buoc));
  if (ky.cheDo === "thang") return taoKy("thang", _iso(Date.UTC(y, m - 1 + buoc, 1)));
  if (ky.cheDo === "nam") return taoKy("nam", `${y + buoc}-01-01`);
  return ky;
}

/** Kỳ để so sánh: kỳ liền trước cùng loại (tùy chọn: cùng độ dài, ngay trước).
 * Kỳ đang diễn ra (chứa hôm nay) chỉ so với đúng số ngày đã qua của kỳ trước — VD 1–9/12 so với 1–9/11. */
function kySoSanh(ky, homNay = ngayISO(new Date())) {
  let tu, den;
  if (ky.cheDo === "tuy_chon") {
    den = _congNgay(ky.tu, -1);
    tu = _congNgay(den, -soNgayGiua(ky.tu, ky.den));
  } else {
    const truoc = dichKy(ky, -1);
    tu = truoc.tu;
    den = truoc.den;
    if (ky.tu <= homNay && homNay <= ky.den) {
      const catDen = _congNgay(tu, soNgayGiua(ky.tu, homNay));
      if (catDen < den) den = catDen;
    }
  }
  return { tu, den, nhan: tu === den ? _dmy(tu) : `${_dmy(tu)} – ${_dmy(den)}` };
}

/** Kỳ đã chạm tới hôm nay → không cho tiến thêm. */
function kyChuaHomNay(ky) {
  return ky.den >= ngayISO(new Date());
}

/** Mốc (định dạng như API) đang diễn ra lúc này — mốc lớn hơn là tương lai. */
function mocHienTai(donVi) {
  const bay = new Date();
  const ngay = ngayISO(bay);
  if (donVi === "gio") return `${ngay}T${_so2(bay.getHours())}:00`;
  if (donVi === "thang") return `${ngay.slice(0, 7)}-01`;
  return ngay;
}

// ---------------------------------------------------------------- bộ chọn kỳ (giao diện)
function khoiTaoBoChonKy() {
  datKy(taoKy("thang", ngayISO(new Date())));
}

function datKy(ky) {
  state.ky = ky;
  const homNay = ngayISO(new Date());
  const tuyChon = ky.cheDo === "tuy_chon";
  document.querySelectorAll("#tkCheDo [data-che-do]").forEach(b => b.classList.toggle("is-active", b.dataset.cheDo === ky.cheDo));
  $("tkChonKy").hidden = tuyChon;
  $("tkKhoangNgay").hidden = !tuyChon;
  datText("tkNhanKy", ky.nhan);
  $("tkTuNgay").value = ky.tu;
  $("tkDenNgay").value = ky.den;
  $("tkTuNgay").max = $("tkDenNgay").max = homNay;
  $("tkToi").disabled = kyChuaHomNay(ky);
}

/** Đổi chế độ: neo vào hôm nay nếu kỳ đang xem chứa hôm nay, không thì neo vào ngày đầu kỳ. */
function doiCheDoKy(cheDo) {
  const ky = state.ky;
  const homNay = ngayISO(new Date());
  const neo = ky.tu <= homNay && homNay <= ky.den ? homNay : ky.tu;
  if (cheDo === "tuy_chon") return taoKy("tuy_chon", ky.tu, ky.den < homNay ? ky.den : homNay);
  return taoKy(cheDo, neo, neo);
}

/** Nút "Hiện tại": kỳ cùng loại chứa hôm nay. */
function kyHienTai() {
  const homNay = ngayISO(new Date());
  return taoKy(state.ky.cheDo === "tuy_chon" ? "thang" : state.ky.cheDo, homNay, homNay);
}

function chonKy(ky) {
  datKy(ky);
  taiThongKe();
}

// ---------------------------------------------------------------- tải + vẽ
function tenVanPhongDangXem() {
  if (!laQuanLyXem()) return state.vanPhong?.ten || "";
  if (!state.vanPhongXemId) return "Toàn hệ thống";
  const o = $("selectVanPhongXem").selectedOptions[0];
  return o ? o.textContent.trim() : "";
}

async function taiThongKe() {
  const ky = state.ky;
  if (!ky) return;
  if (ky.tu > ky.den) {
    showToast("warning", "Khoảng ngày không hợp lệ", "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.");
    return;
  }
  const phien = ++state.phienThongKe;
  const q = { tu_ngay: ky.tu, den_ngay: ky.den, ...phamViQuery() };
  const kyTruoc = kySoSanh(ky);
  $("tkVungSoLieu").classList.add("is-dang-tai");
  const [tk, chuoi, doiSoat, phanBo, tkTruoc] = await Promise.allSettled([
    apiGet(`/gui-hang/thong-ke${taoQuery(q)}`),
    apiGet(`/gui-hang/thong-ke-chuoi${taoQuery({ ...q, don_vi: ky.donVi })}`),
    apiGet(`/gui-hang/doi-soat${taoQuery(q)}`),
    apiGet(`/gui-hang/thong-ke-phan-bo${taoQuery(q)}`),
    apiGet(`/gui-hang/thong-ke${taoQuery({ ...q, tu_ngay: kyTruoc.tu, den_ngay: kyTruoc.den })}`),
  ]);
  if (phien !== state.phienThongKe) return; // đã chọn kỳ khác trong lúc chờ — bỏ kết quả cũ
  $("tkVungSoLieu").classList.remove("is-dang-tai");
  const giaTri = r => (r.status === "fulfilled" ? r.value : null);
  const loi = r => (r.status === "rejected" ? r.reason?.message || "Lỗi không xác định" : "");
  state.thongKe = {
    ky, kyTruoc,
    tk: giaTri(tk), chuoi: giaTri(chuoi), doiSoat: giaTri(doiSoat), phanBo: giaTri(phanBo), tkTruoc: giaTri(tkTruoc),
    loi: { tk: loi(tk), chuoi: loi(chuoi), doiSoat: loi(doiSoat), phanBo: loi(phanBo) },
    vanPhong: tenVanPhongDangXem(),
    luc: new Date(),
  };
  renderThongKe();
}

function renderThongKe() {
  const s = state.thongKe;
  if (!s) return;
  // Lỗi tải thì xóa trắng — không để số của kỳ trước nằm dưới nhãn kỳ mới
  if (s.tk) renderSoLieu(s.tk);
  else {
    const loi = `<div class="tkq-loi">Không tải được thống kê: ${escapeHtml(s.loi.tk)}</div>`;
    $("tkKpi").innerHTML = loi;
    $("tkLucNay").innerHTML = "";
    $("tkTienPhu").innerHTML = "";
    datText("tkGioCapNhat", "");
    datText("tkDemViec", "");
  }
  if (s.doiSoat) renderDoiSoat(s.doiSoat, s.phanBo);
  else {
    hienTrangThaiBang("tbodyDoiSoat", 7, `Không tải được đối soát: ${s.loi.doiSoat}`);
    O_TONG_DOI_SOAT.forEach(id => datText(id, "—"));
  }
  veBieuDoManHinh();
}

const phanTram = (a, b) => (b ? Math.round((a / b) * 100) : null);
const soVN = n => Number(n || 0).toLocaleString("vi-VN", { maximumFractionDigits: 1 });

/** "45 phút" / "5,2 giờ" / "1,4 ngày" từ số giờ (null = chưa có đơn để tính). */
function dinhDangSoGio(gio) {
  if (gio === null || gio === undefined) return "—";
  if (gio < 1) return `${Math.round(gio * 60)} phút`;
  if (gio < 48) return `${soVN(gio)} giờ`;
  return `${soVN(gio / 24)} ngày`;
}

/**
 * Thẻ số (giống trang Thống kê của quản lý). tot = "tang" (tăng là tốt) | "giam" (giảm là tốt) | null (không đánh giá).
 * Rê chuột lên nhãn ▲▼ để xem số của kỳ so sánh.
 */
function theSo({ nhan, gt, cu, hienThi, tot = "tang", phu = "", nhanCu, lop = "", giaiThich = "" }) {
  let delta = "";
  if (cu !== undefined && cu !== null && gt !== null && gt !== undefined) {
    const tip = `Kỳ so sánh ${state.thongKe.kyTruoc.nhan}: ${nhanCu ?? hienThi(cu)}`;
    let chu, huong;
    if (!Number(cu)) {
      huong = Number(gt) ? 1 : 0;
      chu = Number(gt) ? "mới phát sinh" : "không đổi";
    } else {
      const p = Math.round(((gt - cu) / Math.abs(cu)) * 1000) / 10;
      huong = Math.sign(p);
      chu = `${Math.abs(p).toLocaleString("vi-VN")}%`;
    }
    const danhGia = !tot || huong === 0 ? "trung" : (huong > 0) === (tot === "tang") ? "tot" : "xau";
    const mui = huong > 0 ? "▲" : huong < 0 ? "▼" : "■";
    delta = `<span class="tkq-the__delta tkq-the__delta--${danhGia}" title="${escapeHtml(tip)}">${mui} ${escapeHtml(chu)}</span>`;
  }
  return `<div class="tkq-the ${lop}">
      <span class="tkq-the__nhan">${escapeHtml(nhan)}${nutGiaiThich(giaiThich)}</span>
      <strong class="tkq-the__so">${gt === null || gt === undefined ? "—" : escapeHtml(hienThi(gt))}</strong>
      <span class="tkq-the__duoi">${delta}${phu ? `<small>${escapeHtml(phu)}</small>` : ""}</span>
    </div>`;
}

/** Dấu "?" trong vòng tròn nhỏ: rê chuột (hoặc Tab tới) hiện chú thích cách tính. */
function nutGiaiThich(chu) {
  return chu ? `<span class="tk-hoi" tabindex="0" role="note" aria-label="${escapeHtml(chu)}" data-tip="${escapeHtml(chu)}">?</span>` : "";
}

/** 1 nhóm thẻ có tiêu đề (Hàng gửi đi / Hàng nhận về / Tiền tại quầy). */
function nhomThe(tieuDe, moTa, giaiThich, the) {
  return `<section class="tk-nhom">
      <h3 class="tk-nhom__tieu-de">${escapeHtml(tieuDe)}${nutGiaiThich(giaiThich)}<small>${escapeHtml(moTa)}</small></h3>
      <div class="tkq-the-luoi tk-the-luoi--4">${the.join("")}</div>
    </section>`;
}

/** Nhãn trạng thái có biểu tượng + chữ (giống trang quản lý). */
function chipTk(nhan, giaTri, muc) {
  const bieuTuong = { nguy: "!", canh: "!", tot: "✓", trung: "•" }[muc] || "•";
  return `<span class="tkq-trang-thai tkq-trang-thai--${muc}"><i>${bieuTuong}</i>${escapeHtml(nhan)}: <b>${escapeHtml(giaTri)}</b></span>`;
}

/** Các mục "Lúc này" (không theo kỳ). den = "tab:nhóm" — bấm mở đúng danh sách đã lọc sẵn. muc: mức khi số > 0. */
function mucLucNay(tk) {
  const qua24 = Number(tk.so_don_cho_xep_qua_24h) || 0;
  return [
    { den: "don-gui:cho_van_chuyen", nhom: "Hàng gửi đi", nhan: "Chờ xếp xe", so: tk.so_don_cho_xep_xe, phu: qua24 ? `${qua24} đơn quá 24 giờ` : "", muc: qua24 ? "canh" : "trung" },
    { den: "don-gui:da_len_xe", nhan: "Hàng gửi đang trên xe", so: tk.so_don_gui_dang_tren_xe, muc: "trung" },
    { den: "hang-den:sap_den", nhom: "Hàng nhận về", nhan: "Hàng sắp tới văn phòng", so: tk.so_don_sap_den, muc: "trung" },
    { den: "hang-den:can_goi", nhan: "Chưa gọi báo người nhận", so: tk.so_don_chua_bao_nguoi_nhan, muc: "canh" },
    { den: "hang-den:", nhan: "Chờ người nhận lấy", so: tk.so_don_cho_lay, muc: "trung" },
    { den: "hang-den:qua_7_ngay", nhan: "Chờ quá 7 ngày", so: tk.so_don_canh_bao_7_ngay, muc: "canh" },
    { den: "hang-ton:hang_ton", nhan: "Hàng tồn quá 14 ngày", so: tk.so_don_ton_kho, muc: "nguy" },
    { den: "hang-den:cod", nhan: "Cước sẽ thu khi giao", so: tk.so_don_cod_cho_thu, hien: dinhDangTien(tk.tien_cod_cho_thu),
      phu: tk.so_don_cod_cho_thu ? `${tk.so_don_cod_cho_thu} đơn tại văn phòng` : "", muc: "trung" },
  ];
}

function renderLucNay(tk) {
  const s = state.thongKe;
  const ds = mucLucNay(tk);
  $("tkLucNay").innerHTML = ds.map(x => {
    const muc = Number(x.so) ? x.muc : "tot";
    const bieuTuong = { nguy: "!", canh: "!", trung: "•", tot: "✓" }[muc];
    return `${x.nhom ? `<li class="tk-viec-nhom">${escapeHtml(x.nhom)}</li>` : ""}<li><a class="tkq-viec__muc tkq-viec__muc--${muc}" href="#" data-den="${escapeHtml(x.den)}">
        <i>${bieuTuong}</i><span>${escapeHtml(x.nhan)}${x.phu ? `<small>${escapeHtml(x.phu)}</small>` : ""}</span><b>${escapeHtml(x.hien ?? String(Number(x.so) || 0))}</b>
      </a></li>`;
  }).join("");
  const soViec = ds.filter(x => Number(x.so) && (x.muc === "canh" || x.muc === "nguy")).length;
  const dem = $("tkDemViec");
  dem.textContent = soViec ? `${soViec} việc` : "Không có";
  dem.classList.toggle("tkq-dem--nguy", !!soViec);
  datText("tkGioCapNhat", `· ${_so2(s.luc.getHours())}:${_so2(s.luc.getMinutes())}`);
}

function renderSoLieu(tk) {
  const s = state.thongKe;
  const tr = s.tkTruoc;
  const cu = k => (tr ? tr[k] : null);
  const kg = n => `${soVN(n)} kg`;
  const giaoTrong7 = phanTram(tk.so_don_giao_trong_7_ngay, tk.so_don_da_giao);
  const suCo = (s.phanBo?.su_co_theo_loai || []).map(x => `${x.so_bao_cao} ${x.loai === "that_lac" ? "thất lạc" : "hư hỏng"}`).join(" · ");
  const conLai = tk.tong_don_gui_di - tk.so_don_huy;
  const coKieuNai = Number(tk.so_bien_ban_khieu_nai) || 0;
  $("tkKpi").innerHTML = [
    nhomThe("Hàng gửi đi", "đơn tiếp nhận tại quầy văn phòng này",
      "Các đơn có điểm gửi là văn phòng này: khách mang hàng tới quầy gửi đi văn phòng khác.", [
        theSo({ nhan: "Đơn tiếp nhận", gt: tk.tong_don_gui_di, cu: cu("tong_don_gui_di"), hienThi: soVN, phu: `${kg(tk.tong_kg_gui)} · ${soVN(tk.tong_kien_gui)} kiện`,
          giaiThich: "Số đơn tiếp nhận tại quầy trong kỳ, tính theo ngày tạo đơn (kể cả đơn bị hủy sau đó). Dòng dưới: tổng khối lượng và số kiện của các đơn chưa hủy." }),
        theSo({ nhan: "Cước phát sinh", gt: tk.cuoc_phat_sinh, cu: cu("cuoc_phat_sinh"), hienThi: rutGonTien, nhanCu: dinhDangTien(cu("cuoc_phat_sinh")),
          phu: conLai > 0 ? `${dinhDangTien(tk.cuoc_phat_sinh)} · TB ${rutGonTien(Math.round(tk.cuoc_phat_sinh / conLai))}/đơn` : dinhDangTien(tk.cuoc_phat_sinh),
          giaiThich: "Tổng cước của các đơn tiếp nhận trong kỳ (không tính đơn hủy), đã thu hay chưa đều tính. Gồm cả đơn người nhận trả cước — tiền đó do văn phòng nhận thu khi giao, nên KHÔNG vào két của văn phòng này." }),
        theSo({ nhan: "Chờ xếp xe (TB)", gt: tk.tb_gio_cho_xep_xe, cu: cu("tb_gio_cho_xep_xe"), hienThi: dinhDangSoGio, tot: "giam",
          phu: tk.so_don_len_xe ? `trên ${tk.so_don_len_xe} đơn lên xe` : "",
          giaiThich: "Thời gian trung bình từ lúc tạo đơn tới lúc hàng được xếp lên xe, tính trên các đơn lên xe trong kỳ. Càng ngắn càng tốt." }),
        theSo({ nhan: "Đơn hủy", gt: tk.so_don_huy, cu: cu("so_don_huy"), hienThi: soVN, tot: "giam",
          phu: [tk.so_don_bi_sua ? `${tk.so_don_bi_sua} đơn phải sửa` : "", suCo ? `sự cố: ${suCo}` : ""].filter(Boolean).join(" · "),
          lop: tk.so_don_huy ? "tkq-the--canh" : "",
          giaiThich: "Số đơn gửi đi bị hủy trong kỳ, tính theo ngày hủy. Dòng dưới: số đơn tiếp nhận trong kỳ phải sửa thông tin và số báo cáo sự cố hàng." }),
      ]),
    nhomThe("Hàng nhận về", "đơn gửi tới văn phòng này, người nhận tới lấy",
      "Các đơn có điểm nhận là văn phòng này: hàng từ văn phòng khác chở tới, người nhận đến quầy lấy.", [
        theSo({ nhan: "Hàng tới văn phòng", gt: tk.tong_don_nhan_den, cu: cu("tong_don_nhan_den"), hienThi: soVN, tot: null,
          giaiThich: "Số đơn có hàng về tới văn phòng trong kỳ, tính theo lúc phụ xe dỡ hàng xuống văn phòng." }),
        theSo({ nhan: "Đơn giao xong", gt: tk.so_don_da_giao, cu: cu("so_don_da_giao"), hienThi: soVN,
          phu: giaoTrong7 === null ? "" : `${giaoTrong7}% giao trong 7 ngày`,
          giaiThich: "Số đơn đã giao cho người nhận tại quầy trong kỳ, tính theo ngày giao (kể cả đơn sau đó có khiếu nại). Dòng dưới: tỷ lệ đơn được lấy trong vòng 7 ngày kể từ lúc hàng tới." }),
        theSo({ nhan: "Chờ người nhận lấy (TB)", gt: tk.tb_gio_cho_lay, cu: cu("tb_gio_cho_lay"), hienThi: dinhDangSoGio, tot: "giam",
          phu: tk.so_don_da_giao ? `trên ${tk.so_don_da_giao} đơn đã giao` : "",
          giaiThich: "Thời gian trung bình từ lúc hàng tới văn phòng đến lúc người nhận lấy, tính trên các đơn giao trong kỳ. Càng ngắn càng tốt." }),
        theSo({ nhan: "Biên bản khiếu nại", gt: coKieuNai, cu: cu("so_bien_ban_khieu_nai"), hienThi: soVN, tot: "giam",
          phu: coKieuNai ? `bồi hoàn ${dinhDangTien(tk.tien_boi_hoan_khieu_nai)}` : "", lop: coKieuNai ? "tkq-the--canh" : "",
          giaiThich: "Số biên bản khiếu nại hàng thiếu / hỏng bên trong kiện lập tại văn phòng trong kỳ (nhà xe nhận lỗi). Dòng dưới: tổng tiền bồi hoàn (hoàn cước + đền bù) — do kế toán chuyển khoản, KHÔNG lấy từ két quầy." }),
      ]),
    nhomThe("Tiền tại quầy", "tiền mặt thực vào két văn phòng này",
      "Tiền được tính cho văn phòng thực sự cầm tiền: trả trước tính ở văn phòng gửi, người nhận trả tính ở văn phòng nhận. Mỗi khoản tính theo đúng ngày thu / ngày hoàn.", [
        theSo({ nhan: "Thu trả trước", gt: tk.tien_cuoc_gui_tra_truoc, cu: cu("tien_cuoc_gui_tra_truoc"), hienThi: rutGonTien, nhanCu: dinhDangTien(cu("tien_cuoc_gui_tra_truoc")),
          phu: `${dinhDangTien(tk.tien_cuoc_gui_tra_truoc)} · hàng gửi đi`,
          giaiThich: "Cước người gửi trả trước, thu tại quầy lúc tiếp nhận đơn gửi đi (theo ngày thu)." }),
        theSo({ nhan: "Thu khi giao", gt: tk.tien_cod_da_thu, cu: cu("tien_cod_da_thu"), hienThi: rutGonTien, nhanCu: dinhDangTien(cu("tien_cod_da_thu")),
          phu: `${dinhDangTien(tk.tien_cod_da_thu)} · hàng nhận về`,
          giaiThich: "Cước người nhận trả, thu tại quầy lúc giao đơn nhận về (theo ngày giao)." }),
        theSo({ nhan: "Đã hoàn khi hủy đơn", gt: tk.tien_da_hoan, cu: cu("tien_da_hoan"), hienThi: rutGonTien, nhanCu: dinhDangTien(cu("tien_da_hoan")), tot: "giam",
          phu: tk.tien_da_hoan ? `− ${dinhDangTien(tk.tien_da_hoan)}` : "0 đ",
          giaiThich: "Tiền mặt trả lại người gửi khi hủy đơn đã trả trước (theo ngày hủy). Được trừ khỏi két." }),
        theSo({ nhan: "Còn trong két", gt: tk.tong_doanh_thu, cu: cu("tong_doanh_thu"), hienThi: rutGonTien, nhanCu: dinhDangTien(cu("tong_doanh_thu")),
          phu: dinhDangTien(tk.tong_doanh_thu), lop: "tkq-the--chinh",
          giaiThich: "= Thu trả trước + Thu khi giao − Đã hoàn khi hủy đơn. Số tiền mặt văn phòng phải có trong két cho kỳ này; đối chiếu từng nhân viên ở bảng Đối soát bên dưới." }),
      ]),
  ].join("");

  renderLucNay(tk);
  $("tkTienPhu").innerHTML = [
    chipTk("Đã hoàn khi hủy đơn", tk.tien_da_hoan ? `− ${dinhDangTien(tk.tien_da_hoan)}` : "0 đ", "trung"),
    chipTk("Còn trong két", dinhDangTien(tk.tong_doanh_thu), "tot"),
  ].join("");
  datText("stat-thong-ke-count", tk.tong_don_gui_di);
}

/** Bấm 1 mục "Lúc này" → mở đúng tab danh sách, đã lọc sẵn nhóm đó (data-den = "tab:nhóm"). */
function moDanhSachTuThongKe(den) {
  const [tab, nhom] = den.split(":");
  if (tab === "don-gui") {
    state.donGui.trangThai = nhom;
    state.donGui.offset = 0;
    $("inputTuKhoaDonGui").value = "";
    $("selectThanhToanDonGui").value = "";
    $("selectNgayDonGui").value = "";
    $("khoangNgayDonGui").hidden = true;
  } else if (tab === "hang-den") {
    $("inputTraCuuGiao").value = "";
    $("selectBaoNguoiNhanHangDen").value = "";
    $("selectThanhToanHangDen").value = nhom === "cod" ? "cod_nguoi_nhan_tra" : "";
    state.nhomHangDen = nhom === "cod" ? "" : nhom;
    state.hangDenOffset = 0;
  } else if (tab === "hang-ton") {
    $("inputTimHangTon").value = "";
    state.nhomHangTon = nhom;
  }
  chuyenTab(tab);
}

/** Cấu hình chung cho các biểu đồ theo mốc của kỳ đang xem (null nếu chưa có / lỗi chuỗi). */
function cauHinhMoc() {
  const s = state.thongKe;
  if (!s?.chuoi) return null;
  const hienTai = mocHienTai(s.ky.donVi);
  return {
    chuoi: s.chuoi,
    nhan: s.chuoi.map(x => nhanMoc(x.moc, s.ky.donVi)),
    moc: s.chuoi.map(x => x.moc),
    soMocDaQua: s.chuoi.filter(x => x.moc <= hienTai).length,
    donVi: s.ky.donVi,
  };
}

// ---------------------------------------------------------------- biểu đồ trên màn hình (BD — giống trang quản lý)
const _bdLoi = (id, chu) => { $(id).innerHTML = `<div class="tkq-bd-trong">${escapeHtml(chu)}</div>`; };

function _cauHinhBD(c, rieng) {
  return { nhan: c.nhan, tieuDeMoc: c.moc.map(m => nhanMocDayDu(m, c.donVi)), soMocDaQua: c.soMocDaQua, ...rieng };
}

const SO_HANG_PHAN_BO_TOI_DA = 8;

/** Hàng của 1 nhóm phân bổ (văn phòng nhận / loại hàng / lý do hủy), quá 8 hàng thì gộp "Khác". */
function hangPhanBo(khoa, phanBo) {
  const phu = {
    theo_diem_nhan: x => [{ ten: "Tổng cước", gt: dinhDangTien(x.tong_cuoc) }],
    theo_loai_hang: x => [{ ten: "Tổng khối lượng", gt: `${soVN(x.tong_kg)} kg` }],
    huy_theo_ly_do: x => [{ ten: "Tiền hoàn", gt: dinhDangTien(x.tien_hoan) }],
  }[khoa];
  let hang = phanBo[khoa].map(x => ({
    ten: khoa === "huy_theo_ly_do" ? (LY_DO_HUY[x.ly_do_huy] || x.ly_do_huy) : x.ten,
    giaTri: Number(x.so_don) || 0,
    them: phu(x),
  }));
  if (hang.length > SO_HANG_PHAN_BO_TOI_DA) {
    const con = hang.slice(SO_HANG_PHAN_BO_TOI_DA - 1);
    hang = [...hang.slice(0, SO_HANG_PHAN_BO_TOI_DA - 1), { ten: `Khác (${con.length})`, giaTri: con.reduce((t, h) => t + h.giaTri, 0) }];
  }
  return hang;
}

function veBieuDoManHinh() {
  const s = state.thongKe;
  const c = cauHinhMoc();
  if (!c) {
    ["bdSanLuong", "bdTienMat"].forEach(id => _bdLoi(id, `Không tải được biểu đồ: ${s.loi.chuoi}`));
  } else {
    BD.thoiGian($("bdSanLuong"), _cauHinhBD(c, {
      chuoi: [
        { ten: "Tiếp nhận", mau: MAU_TK.s1, giaTri: c.chuoi.map(x => x.tiep_nhan) },
        { ten: "Đã giao", mau: MAU_TK.s3, giaTri: c.chuoi.map(x => x.da_giao) },
      ],
      dinhDang: soVN,
      them: i => [{ ten: "Hủy", gt: soVN(c.chuoi[i].so_huy) }],
      chuTrong: "Chưa có đơn nào trong kỳ",
    }));
    BD.thoiGian($("bdTienMat"), _cauHinhBD(c, {
      chong: true,
      chuoi: [
        { ten: "Người gửi trả trước", mau: MAU_TK.s1, giaTri: c.chuoi.map(x => x.tien_tra_truoc) },
        { ten: "Thu khi giao", mau: MAU_TK.s2, giaTri: c.chuoi.map(x => x.tien_cod) },
      ],
      dinhDang: dinhDangTien, dinhDangTruc: rutGonTien,
      them: i => [{ ten: "Hoàn", gt: `− ${dinhDangTien(c.chuoi[i].tien_hoan)}` }, { ten: "Còn lại", gt: dinhDangTien(c.chuoi[i].doanh_thu) }],
      chuTrong: "Chưa có khoản thu / hoàn nào trong kỳ",
    }));
  }

  if (!s.tk) _bdLoi("bdCoCauTien", `Không tải được biểu đồ: ${s.loi.tk}`);
  else {
    const traTruoc = Number(s.tk.tien_cuoc_gui_tra_truoc) || 0, cod = Number(s.tk.tien_cod_da_thu) || 0;
    BD.tron($("bdCoCauTien"), {
      phan: [
        { ten: "Người gửi trả trước", mau: MAU_TK.s1, giaTri: traTruoc },
        { ten: "Thu khi giao", mau: MAU_TK.s2, giaTri: cod },
      ],
      giua: { so: rutGonTien(traTruoc + cod), nhan: "tổng thu" }, dinhDang: dinhDangTien,
      chuTrong: "Chưa có khoản thu trong kỳ",
    });
  }

  const phanBo = [["bdTheoDiemNhan", "theo_diem_nhan", MAU_TK.s1, "Chưa có đơn tiếp nhận trong kỳ"],
    ["bdTheoLoaiHang", "theo_loai_hang", MAU_TK.s3, "Chưa có đơn tiếp nhận trong kỳ"],
    ["bdHuyLyDo", "huy_theo_ly_do", MAU_TK.nguy, "Không có đơn hủy trong kỳ"]];
  phanBo.forEach(([id, khoa, mau, chuTrong]) => {
    if (!s.phanBo) return _bdLoi(id, `Không tải được biểu đồ: ${s.loi.phanBo}`);
    BD.ngang($(id), { hang: hangPhanBo(khoa, s.phanBo), mau, tenGiaTri: "Số đơn", dinhDang: v => `${soVN(v)} đơn`, chuTrong });
  });

  if (!s.doiSoat) _bdLoi("bdTienNhanVien", `Không tải được biểu đồ: ${s.loi.doiSoat}`);
  else {
    const hang = [...s.doiSoat.nhan_vien]
      .sort((a, b) => Number(b.tong_tien) - Number(a.tong_tien))
      .slice(0, SO_NHAN_VIEN_BIEU_DO_TOI_DA)
      .map(nv => ({ ten: nv.ho_ten || "(không rõ)", giaTri: [Number(nv.tien_tra_truoc) || 0, Number(nv.tien_cod) || 0], conLai: nv.tong_tien,
        them: [{ ten: "Hoàn", gt: `− ${dinhDangTien(nv.tien_hoan)}` }, { ten: "Còn trong két", gt: dinhDangTien(nv.tong_tien) }] }));
    BD.ngang($("bdTienNhanVien"), {
      hang,
      doan: [{ ten: "Người gửi trả trước", mau: MAU_TK.s1 }, { ten: "Thu khi giao", mau: MAU_TK.s2 }],
      dinhDang: dinhDangTien, dinhDangNhan: h => dinhDangTien(h.conLai),
      chuTrong: "Không có khoản thu / hoàn nào trong kỳ",
    });
  }
}

// ---------------------------------------------------------------- biểu đồ cho bản in (bieu-do.js, vẽ theo bề rộng cố định)
function veBieuDoSanLuong(rong, container) {
  const s = state.thongKe;
  if (!s || !container) return;
  const c = cauHinhMoc();
  if (!c) { khungTrong(container, `Không tải được biểu đồ: ${s.loi.chuoi}`); return; }
  veBieuDoCot(container, {
    nhan: c.nhan, moc: c.moc, soMocDaQua: c.soMocDaQua, chong: false,
    cot: [
      { ten: "Tiếp nhận", lop: "chart-cot--tiep-nhan", giaTri: c.chuoi.map(x => x.tiep_nhan) },
      { ten: "Đã giao", lop: "chart-cot--da-giao", giaTri: c.chuoi.map(x => x.da_giao) },
    ],
    dinhDangTruc: v => String(v),
    tieuDeMoc: i => `${nhanMocDayDu(c.moc[i], c.donVi)}: tiếp nhận ${c.chuoi[i].tiep_nhan}, đã giao ${c.chuoi[i].da_giao}`,
    chuTrong: "Chưa có đơn nào trong kỳ",
  }, rong);
}

function veBieuDoTienMat(rong, container) {
  const s = state.thongKe;
  if (!s || !container) return;
  const c = cauHinhMoc();
  if (!c) { khungTrong(container, `Không tải được biểu đồ: ${s.loi.chuoi}`); return; }
  veBieuDoCot(container, {
    nhan: c.nhan, moc: c.moc, soMocDaQua: c.soMocDaQua, chong: true,
    cot: [
      { ten: "Trả trước", lop: "chart-cot--tra-truoc", giaTri: c.chuoi.map(x => x.tien_tra_truoc) },
      { ten: "Thu khi giao", lop: "chart-cot--thu-khi-giao", giaTri: c.chuoi.map(x => x.tien_cod) },
    ],
    duong: { ten: "Còn lại", lop: "chart-duong--con-lai", giaTri: c.chuoi.map(x => x.doanh_thu) },
    dinhDangTruc: rutGonTien,
    tieuDeMoc: i => {
      const x = c.chuoi[i];
      return `${nhanMocDayDu(x.moc, c.donVi)}: trả trước ${dinhDangTien(x.tien_tra_truoc)}, thu khi giao ${dinhDangTien(x.tien_cod)}, `
        + `hoàn ${dinhDangTien(x.tien_hoan)}, còn lại ${dinhDangTien(x.doanh_thu)}`;
    },
    chuTrong: "Chưa có khoản thu / hoàn nào trong kỳ",
  }, rong);
}

function veBieuDoCoCau(rong, container) {
  const s = state.thongKe;
  if (!s || !container) return;
  if (!s.tk) { khungTrong(container, `Không tải được biểu đồ: ${s.loi.tk}`); return; }
  const traTruoc = Number(s.tk.tien_cuoc_gui_tra_truoc) || 0, cod = Number(s.tk.tien_cod_da_thu) || 0;
  const tong = traTruoc + cod;
  const nv = s.doiSoat?.nhan_vien || [];
  const soDon = k => nv.reduce((t, x) => t + (Number(x[k]) || 0), 0);
  const phu = (tien, k) => `${dinhDangTien(tien)} · ${tong ? Math.round((tien / tong) * 100) : 0}%`
    + (s.doiSoat ? ` · ${soDon(k)} đơn` : "");
  veBieuDoTron(container, {
    phan: [
      { ten: "Người gửi trả trước", lop: "chart-mau--tra-truoc", giaTri: traTruoc, phu: phu(traTruoc, "so_don_tra_truoc") },
      { ten: "Người nhận trả (thu khi giao)", lop: "chart-mau--thu-khi-giao", giaTri: cod, phu: phu(cod, "so_don_cod") },
    ],
    giua: rutGonTien(tong),
    chuTrong: "Chưa có khoản thu trong kỳ",
  }, rong);
}

function veBieuDoPhanBo(khoa, rong, container) {
  const s = state.thongKe;
  if (!s || !container) return;
  if (!s.phanBo) { khungTrong(container, `Không tải được biểu đồ: ${s.loi.phanBo}`); return; }
  veBieuDoNgang(container, {
    hang: hangPhanBo(khoa, s.phanBo),
    dinhDang: v => `${v} đơn`,
    chuTrong: khoa === "huy_theo_ly_do" ? "Không có đơn hủy trong kỳ" : "Chưa có đơn tiếp nhận trong kỳ",
  }, rong);
}

const SO_NHAN_VIEN_BIEU_DO_TOI_DA = 10;

/** Hàng của biểu đồ tiền theo nhân viên: giảm dần; quá 10 người thì 9 người đầu + "Khác (n người)". */
function hangTienNhanVien(doiSoat) {
  const hang = doiSoat.nhan_vien
    .map(nv => ({ ten: nv.ho_ten || "(không rõ)", giaTri: Number(nv.tong_tien) || 0 }))
    .sort((a, b) => b.giaTri - a.giaTri);
  if (hang.length <= SO_NHAN_VIEN_BIEU_DO_TOI_DA) return hang;
  const con = hang.slice(SO_NHAN_VIEN_BIEU_DO_TOI_DA - 1);
  return [...hang.slice(0, SO_NHAN_VIEN_BIEU_DO_TOI_DA - 1),
    { ten: `Khác (${con.length} người)`, giaTri: con.reduce((t, h) => t + h.giaTri, 0) }];
}

function veBieuDoTienNhanVien(rong, container) {
  const s = state.thongKe;
  if (!s || !container) return;
  if (!s.doiSoat) { khungTrong(container, `Không tải được biểu đồ: ${s.loi.doiSoat}`); return; }
  veBieuDoNgang(container, {
    hang: hangTienNhanVien(s.doiSoat),
    dinhDang: dinhDangTien,
    chuTrong: "Không có khoản thu / hoàn nào trong kỳ",
  }, rong);
}

// ---------------------------------------------------------------- đối soát
const O_TONG_DOI_SOAT = ["tkDoiSoatTiepNhan", "tkDoiSoatGiao", "tkDoiSoatTraTruoc", "tkDoiSoatCod", "tkDoiSoatHoan", "tkDoiSoatTong"];

/** Gộp tiền (đối soát) và số đơn tiếp nhận / giao (phân bổ) theo từng nhân viên. Người chỉ có đơn mà không cầm tiền vẫn có dòng. */
function hangDoiSoat(doiSoat, phanBo) {
  const theoId = new Map();
  const lay = (id, ten) => {
    const k = String(id ?? "");
    if (!theoId.has(k)) theoId.set(k, { ho_ten: ten, so_don_tiep_nhan: 0, so_don_giao: 0, so_don_tra_truoc: 0, tien_tra_truoc: 0,
      so_don_cod: 0, tien_cod: 0, so_don_hoan: 0, tien_hoan: 0, tong_tien: 0 });
    return theoId.get(k);
  };
  doiSoat.nhan_vien.forEach(nv => Object.assign(lay(nv.nhan_vien_id, nv.ho_ten), nv));
  (phanBo?.nhan_vien || []).forEach(nv => {
    const h = lay(nv.nhan_vien_id, nv.ho_ten);
    h.so_don_tiep_nhan = nv.so_don_tiep_nhan;
    h.so_don_giao = nv.so_don_giao;
    if (!h.ho_ten) h.ho_ten = nv.ho_ten;
  });
  return [...theoId.values()].sort((a, b) => (Number(b.tong_tien) - Number(a.tong_tien))
    || (b.so_don_tiep_nhan + b.so_don_giao - a.so_don_tiep_nhan - a.so_don_giao));
}

function xuatCsvDoiSoat() {
  const s = state.thongKe;
  const ds = s?.doiSoat;
  if (!ds) {
    showToast("warning", "Không có dữ liệu", "Chưa tải được đối soát của kỳ.");
    return;
  }
  const hang = hangDoiSoat(ds, s.phanBo);
  if (!hang.length) {
    showToast("warning", "Không có dữ liệu", "Không có đơn / khoản thu nào trong kỳ để xuất.");
    return;
  }
  const tong = k => hang.reduce((t, h) => t + (Number(h[k]) || 0), 0);
  xuatCsv(`doi-soat-${ds.tu_ngay}_${ds.den_ngay}.csv`,
    ["Nhân viên", "Đơn tiếp nhận", "Đơn giao", "Số đơn trả trước", "Tiền trả trước (VNĐ)", "Số đơn thu khi giao", "Tiền thu khi giao (VNĐ)",
      "Số đơn hoàn", "Tiền hoàn (VNĐ)", "Tiền mặt còn lại (VNĐ)"],
    [...hang.map(nv => [nv.ho_ten || "(không rõ)", nv.so_don_tiep_nhan, nv.so_don_giao, nv.so_don_tra_truoc, nv.tien_tra_truoc,
      nv.so_don_cod, nv.tien_cod, nv.so_don_hoan, nv.tien_hoan, nv.tong_tien]),
      ["TỔNG", tong("so_don_tiep_nhan"), tong("so_don_giao"), tong("so_don_tra_truoc"), tong("tien_tra_truoc"), tong("so_don_cod"),
        tong("tien_cod"), tong("so_don_hoan"), ds.tong_tien_hoan, ds.tong_tien]]);
}

function renderDoiSoat(doiSoat, phanBo) {
  const tbody = $("tbodyDoiSoat");
  const hang = hangDoiSoat(doiSoat, phanBo);
  if (!hang.length) {
    hienTrangThaiBang("tbodyDoiSoat", 7, "Không có đơn / khoản thu nào trong kỳ.");
  } else {
    tbody.innerHTML = hang.map(nv => `
      <tr>
        <td>${escapeHtml(nv.ho_ten || "(không rõ)")}</td>
        <td class="so">${escapeHtml(nv.so_don_tiep_nhan)}</td>
        <td class="so">${escapeHtml(nv.so_don_giao)}</td>
        <td class="so">${escapeHtml(dinhDangTien(nv.tien_tra_truoc))}<div class="cell-sub">${escapeHtml(nv.so_don_tra_truoc)} đơn</div></td>
        <td class="so">${escapeHtml(dinhDangTien(nv.tien_cod))}<div class="cell-sub">${escapeHtml(nv.so_don_cod)} đơn</div></td>
        <td class="so">${nv.tien_hoan ? `− ${escapeHtml(dinhDangTien(nv.tien_hoan))}` : "0 đ"}<div class="cell-sub">${escapeHtml(nv.so_don_hoan)} đơn</div></td>
        <td class="so"><strong>${escapeHtml(dinhDangTien(nv.tong_tien))}</strong></td>
      </tr>`).join("");
  }
  const tong = k => hang.reduce((t, h) => t + (Number(h[k]) || 0), 0);
  datText("tkDoiSoatTiepNhan", phanBo ? tong("so_don_tiep_nhan") : "—");
  datText("tkDoiSoatGiao", phanBo ? tong("so_don_giao") : "—");
  datText("tkDoiSoatTraTruoc", dinhDangTien(tong("tien_tra_truoc")));
  datText("tkDoiSoatCod", dinhDangTien(tong("tien_cod")));
  datText("tkDoiSoatHoan", doiSoat.tong_tien_hoan ? `− ${dinhDangTien(doiSoat.tong_tien_hoan)}` : "0 đ");
  datText("tkDoiSoatTong", dinhDangTien(doiSoat.tong_tien));
}
