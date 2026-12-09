/* bao-cao.js — xuất Excel và in báo cáo của tab Thống kê.
   Cả hai dùng lại đúng dữ liệu đang hiện trên tab (state.thongKe), không gọi API lại. */

const DUONG_DAN_THU_VIEN_EXCEL = "vendor/xlsx.mini.min.js"; // SheetJS CE 0.20.3, chỉ nạp khi bấm Xuất Excel
const RONG_BIEU_DO_IN = 680;                                 // vừa khổ A4 dọc (lề 12mm)
const DINH_DANG_TIEN_EXCEL = "#,##0";

// Nhãn giống hệt trên tab. "Lúc này" tính tại thời điểm xuất / in, không theo kỳ.
const CHI_SO_LUC_NAY = [
  ["so_don_cho_xep_xe", "Chờ xếp xe"],
  ["so_don_cho_xep_qua_24h", "Chờ xếp xe quá 24 giờ"],
  ["so_don_gui_dang_tren_xe", "Hàng gửi đang trên xe"],
  ["so_don_sap_den", "Hàng sắp tới văn phòng"],
  ["so_don_chua_bao_nguoi_nhan", "Chưa gọi báo người nhận"],
  ["so_don_cho_lay", "Chờ người nhận lấy"],
  ["so_don_canh_bao_7_ngay", "Chờ quá 7 ngày"],
  ["so_don_ton_kho", "Hàng tồn quá 14 ngày"],
  ["so_don_cod_cho_thu", "Số đơn cước sẽ thu khi giao"],
  ["tien_cod_cho_thu", "Cước sẽ thu khi giao"],
];
const CHI_SO_TRONG_KY = [
  ["tong_don_gui_di", "Đơn tiếp nhận"],
  ["tong_kg_gui", "Khối lượng tiếp nhận (kg)"],
  ["tong_kien_gui", "Số kiện tiếp nhận"],
  ["cuoc_phat_sinh", "Cước phát sinh"],
  ["tong_don_nhan_den", "Hàng tới văn phòng"],
  ["so_don_da_giao", "Đơn giao xong"],
  ["so_don_giao_trong_7_ngay", "Đơn giao trong 7 ngày kể từ khi tới"],
  ["tb_gio_cho_lay", "Thời gian chờ người nhận lấy TB (giờ)"],
  ["so_don_len_xe", "Đơn lên xe"],
  ["tb_gio_cho_xep_xe", "Thời gian chờ xếp xe TB (giờ)"],
  ["so_don_huy", "Đơn hủy"],
  ["so_don_bi_sua", "Đơn phải sửa thông tin"],
  ["so_bao_cao_su_co", "Báo cáo sự cố hàng"],
];
const CHI_SO_TIEN = [
  ["tien_cuoc_gui_tra_truoc", "Cước người gửi trả trước"],
  ["tien_cod_da_thu", "Cước người nhận trả (thu khi giao)"],
  ["tien_da_hoan", "Đã hoàn khi hủy đơn"],
  ["tong_doanh_thu", "Tiền mặt còn lại"],
];
const COT_CHUOI = ["tiep_nhan", "da_giao", "so_huy", "tien_tra_truoc", "tien_cod", "tien_hoan", "doanh_thu"];
const TIEU_DE_CHUOI = ["Mốc", "Tiếp nhận", "Đã giao", "Hủy", "Trả trước (VNĐ)", "Thu khi giao (VNĐ)", "Hoàn (VNĐ)", "Còn lại (VNĐ)"];
const COT_DOI_SOAT = ["so_don_tiep_nhan", "so_don_giao", "so_don_tra_truoc", "tien_tra_truoc", "so_don_cod", "tien_cod", "so_don_hoan", "tien_hoan", "tong_tien"];
const TIEU_DE_DOI_SOAT = ["Nhân viên", "Đơn tiếp nhận", "Đơn giao", "Số đơn trả trước", "Tiền trả trước (VNĐ)", "Số đơn thu khi giao",
  "Tiền thu khi giao (VNĐ)", "Số đơn hoàn", "Tiền hoàn (VNĐ)", "Tiền mặt còn lại (VNĐ)"];
const TEN_TRANG_CHUOI = { gio: "Theo giờ", ngay: "Theo ngày", thang: "Theo tháng" };

function duDuLieuBaoCao() {
  const s = state.thongKe;
  if (s && s.tk && s.chuoi && s.doiSoat && s.phanBo) return true;
  showToast("warning", "Chưa đủ dữ liệu", "Chưa đủ dữ liệu của kỳ để xuất — tải lại thống kê.");
  return false;
}

function thoiDiemHienTai() {
  const d = new Date();
  return `${_dmy(ngayISO(d))} ${_so2(d.getHours())}:${_so2(d.getMinutes())}`;
}

// ---------------------------------------------------------------- Excel
let _huaThuVienExcel = null;

function taiThuVienExcel() {
  if (window.XLSX) return Promise.resolve(window.XLSX);
  if (!_huaThuVienExcel) {
    _huaThuVienExcel = new Promise((xong, loi) => {
      const the = document.createElement("script");
      the.src = DUONG_DAN_THU_VIEN_EXCEL;
      the.onload = () => (window.XLSX ? xong(window.XLSX) : loi(new Error("thư viện không khởi tạo")));
      the.onerror = () => loi(new Error("không tải được file thư viện"));
      document.head.appendChild(the);
    }).catch(err => { _huaThuVienExcel = null; throw err; });
  }
  return _huaThuVienExcel;
}

/** Ô tiền: số thật, định dạng phân cách nghìn. Chuỗi luôn là ô chữ (t: "s") — không bao giờ thành công thức. */
const _oTien = v => ({ t: "n", v: Number(v) || 0, z: DINH_DANG_TIEN_EXCEL });
const _oChu = v => ({ t: "s", v: String(v ?? "") });
const _laTien = k => k.startsWith("tien") || ["doanh_thu", "tong_doanh_thu", "tong_tien", "cuoc_phat_sinh", "tong_cuoc"].includes(k);
const _o = (k, v) => {
  if (v === null || v === undefined) return _oChu(k.startsWith("tb_") ? "—" : "");
  if (_laTien(k)) return _oTien(v);
  return k.startsWith("tb_") || k.includes("kg") ? { t: "n", v: Number(v) || 0, z: "0.0" } : { t: "n", v: Number(v) || 0 };
};
/** Giá trị chỉ số hiển thị trên bản in. */
const _hienChiSo = (k, v) => {
  if (v === null || v === undefined) return "—";
  if (_laTien(k)) return dinhDangTien(v);
  if (k.startsWith("tb_")) return dinhDangSoGio(v);
  return Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 1 });
};

function _trangTinh(XLSX, dong, rongCot) {
  const ws = XLSX.utils.aoa_to_sheet(dong.map(d => d.map(o => (o && typeof o === "object" ? o : (typeof o === "number" ? { t: "n", v: o } : _oChu(o))))));
  ws["!cols"] = rongCot.map(wch => ({ wch }));
  return ws;
}

/** Dựng workbook 3 trang tính từ dữ liệu đang hiện. Tách khỏi việc tải file để kiểm thử được. */
function taoWorkbookThongKe(XLSX, s, nguoiXuat, thoiDiem) {
  const { ky, tk, chuoi, doiSoat, phanBo, tkTruoc, kyTruoc } = s;
  const wb = XLSX.utils.book_new();

  const nhom = (ten, ds, coKyTruoc = false) => [
    coKyTruoc ? [_oChu(ten), _oChu("Kỳ này"), _oChu(tkTruoc ? `Kỳ trước (${kyTruoc.nhan})` : "")] : [_oChu(ten)],
    ...ds.map(([k, nhan]) => [_oChu(nhan), _o(k, tk[k]), ...(coKyTruoc && tkTruoc ? [_o(k, tkTruoc[k])] : [])]),
  ];
  XLSX.utils.book_append_sheet(wb, _trangTinh(XLSX, [
    ["BÁO CÁO GỬI HÀNG"],
    ["Văn phòng", s.vanPhong],
    ["Kỳ", ky.nhan],
    ["Từ ngày", _dmy(ky.tu)],
    ["Đến ngày", _dmy(ky.den)],
    ["Người xuất", nguoiXuat],
    ["Thời điểm xuất", thoiDiem],
    [],
    ...nhom(`LÚC NÀY (${thoiDiem})`, CHI_SO_LUC_NAY),
    [],
    ...nhom("TRONG KỲ", CHI_SO_TRONG_KY, true),
    [],
    ...nhom("TIỀN MẶT THU TẠI QUẦY (VNĐ)", CHI_SO_TIEN, true),
  ], [40, 18, 30]), "Tổng quan");

  const tongChuoi = COT_CHUOI.map(k => chuoi.reduce((t, x) => t + (Number(x[k]) || 0), 0));
  XLSX.utils.book_append_sheet(wb, _trangTinh(XLSX, [
    TIEU_DE_CHUOI,
    ...chuoi.map(x => [_oChu(nhanMocDayDu(x.moc, ky.donVi)), ...COT_CHUOI.map(k => _o(k, x[k]))]),
    [_oChu("TỔNG"), ...COT_CHUOI.map((k, i) => _o(k, tongChuoi[i]))],
  ], [16, 11, 10, 8, 16, 18, 14, 16]), TEN_TRANG_CHUOI[ky.donVi]);

  const hangNv = hangDoiSoat(doiSoat, phanBo);
  const tongNv = COT_DOI_SOAT.map(k => hangNv.reduce((t, nv) => t + (Number(nv[k]) || 0), 0));
  XLSX.utils.book_append_sheet(wb, _trangTinh(XLSX, [
    TIEU_DE_DOI_SOAT,
    ...hangNv.map(nv => [_oChu(nv.ho_ten || "(không rõ)"), ...COT_DOI_SOAT.map(k => _o(k, nv[k]))]),
    [_oChu("TỔNG"), ...COT_DOI_SOAT.map((k, i) => _o(k, tongNv[i]))],
  ], [28, 14, 10, 16, 20, 18, 22, 12, 16, 22]), "Đối soát nhân viên");

  XLSX.utils.book_append_sheet(wb, _trangTinh(XLSX, [
    [_oChu("GỬI ĐI ĐÂU (văn phòng nhận)"), _oChu("Số đơn"), _oChu("Tổng cước (VNĐ)")],
    ...phanBo.theo_diem_nhan.map(x => [_oChu(x.ten), _o("so_don", x.so_don), _o("tong_cuoc", x.tong_cuoc)]),
    [],
    [_oChu("THEO LOẠI HÀNG"), _oChu("Số đơn"), _oChu("Tổng kg")],
    ...phanBo.theo_loai_hang.map(x => [_oChu(x.ten), _o("so_don", x.so_don), _o("tong_kg", x.tong_kg)]),
    [],
    [_oChu("LÝ DO HỦY"), _oChu("Số đơn"), _oChu("Tiền hoàn (VNĐ)")],
    ...phanBo.huy_theo_ly_do.map(x => [_oChu(LY_DO_HUY[x.ly_do_huy] || x.ly_do_huy), _o("so_don", x.so_don), _o("tien_hoan", x.tien_hoan)]),
    [],
    [_oChu("SỰ CỐ HÀNG"), _oChu("Số báo cáo")],
    ...phanBo.su_co_theo_loai.map(x => [_oChu(x.loai === "that_lac" ? "Thất lạc" : "Hư hỏng"), _o("so", x.so_bao_cao)]),
  ], [36, 12, 18]), "Phân bổ");

  return { wb, tenFile: `thong-ke-gui-hang_${ky.slug}.xlsx` };
}

async function xuatExcelThongKe() {
  if (!duDuLieuBaoCao()) return;
  const s = state.thongKe; // chụp lại trước khi chờ thư viện — đổi kỳ giữa chừng vẫn xuất đúng kỳ đã bấm
  const nut = $("btnXuatExcelThongKe");
  nut.disabled = true;
  try {
    const XLSX = await taiThuVienExcel();
    const { wb, tenFile } = taoWorkbookThongKe(XLSX, s, nguoiDungHienTai?.hoTen || "", thoiDiemHienTai());
    XLSX.writeFile(wb, tenFile, { compression: true });
  } catch (err) {
    showToast("error", "Không tải được thư viện xuất Excel", err.message);
  } finally {
    nut.disabled = false;
  }
}

// ---------------------------------------------------------------- In báo cáo
const _bangChiSo = (tieuDe, ds, tk, tkTruoc = null) => `
  <table class="bc-bang">
    <thead><tr><th>${escapeHtml(tieuDe)}</th><th class="text-right">${tkTruoc ? "Kỳ này" : ""}</th>${tkTruoc ? '<th class="text-right">Kỳ trước</th>' : ""}</tr></thead>
    <tbody>${ds.map(([k, nhan]) => `<tr><td>${escapeHtml(nhan)}</td><td class="text-right">${escapeHtml(_hienChiSo(k, tk[k]))}</td>${tkTruoc ? `<td class="text-right">${escapeHtml(_hienChiSo(k, tkTruoc[k]))}</td>` : ""}</tr>`).join("")}</tbody>
  </table>`;

const _bangPhanBo = (tieuDe, ds, ten, cotPhu) => `
  <table class="bc-bang">
    <thead><tr><th>${escapeHtml(tieuDe)}</th><th class="text-right">Số đơn</th><th class="text-right">${escapeHtml(cotPhu[0])}</th></tr></thead>
    <tbody>${ds.length ? ds.map(x => `<tr><td>${escapeHtml(ten(x))}</td><td class="text-right">${escapeHtml(x.so_don)}</td><td class="text-right">${escapeHtml(cotPhu[1](x))}</td></tr>`).join("")
      : '<tr><td colspan="3">Không có.</td></tr>'}</tbody>
  </table>`;

/** Dựng nội dung #baoCaoThongKe từ dữ liệu đang hiện. false nếu thiếu dữ liệu (đã báo toast). */
function dungBaoCaoThongKe() {
  if (!duDuLieuBaoCao()) return false;
  const s = state.thongKe;
  const { ky, tk, doiSoat, phanBo, tkTruoc, kyTruoc } = s;
  const hangNv = hangDoiSoat(doiSoat, phanBo);
  const vung = $("baoCaoThongKe");
  const khoangNgay = ky.tu === ky.den ? _dmy(ky.tu) : `${_dmy(ky.tu)} – ${_dmy(ky.den)}`;
  const tien = v => dinhDangTien(v);
  vung.innerHTML = `
    <header class="bc-dau">
      <h1>BÁO CÁO GỬI HÀNG — ${escapeHtml(ky.nhan.toUpperCase())}</h1>
      <div class="bc-thong-tin">
        <div><span>Văn phòng:</span> ${escapeHtml(s.vanPhong)}</div>
        <div><span>Kỳ:</span> ${escapeHtml(khoangNgay)}</div>
        <div><span>Người in:</span> ${escapeHtml(nguoiDungHienTai?.hoTen || "")}</div>
        <div><span>Thời điểm in:</span> ${escapeHtml(thoiDiemHienTai())}</div>
      </div>
    </header>
    ${_bangChiSo(`Trong kỳ${tkTruoc ? ` (kỳ trước: ${kyTruoc.nhan})` : ""}`, CHI_SO_TRONG_KY, tk, tkTruoc)}
    ${_bangChiSo("Tiền mặt thu tại quầy", CHI_SO_TIEN, tk, tkTruoc)}
    ${_bangChiSo(`Lúc này (${thoiDiemHienTai()})`, CHI_SO_LUC_NAY, tk)}
    <section class="bc-hai-cot">
      ${_bangPhanBo("Gửi đi đâu", phanBo.theo_diem_nhan, x => x.ten, ["Tổng cước", x => tien(x.tong_cuoc)])}
      ${_bangPhanBo("Loại hàng", phanBo.theo_loai_hang, x => x.ten, ["Tổng kg", x => _hienChiSo("tong_kg", x.tong_kg)])}
    </section>
    ${_bangPhanBo("Lý do hủy", phanBo.huy_theo_ly_do, x => LY_DO_HUY[x.ly_do_huy] || x.ly_do_huy, ["Tiền hoàn", x => tien(x.tien_hoan)])}
    <section class="bc-bieu-do"><h2>Sản lượng (tiếp nhận / đã giao)</h2><div id="bcSanLuong"></div></section>
    <section class="bc-bieu-do"><h2>Tiền mặt theo thời gian (trả trước + thu khi giao; đường: còn lại)</h2><div id="bcTienMat"></div></section>
    <section class="bc-bieu-do"><h2>Gửi đi đâu nhiều nhất</h2><div id="bcTheoDiemNhan"></div></section>
    <section class="bc-bieu-do"><h2>Cách trả cước</h2><div id="bcCoCauTien"></div></section>
    <section class="bc-bieu-do"><h2>Tiền mặt theo nhân viên</h2><div id="bcTienNhanVien"></div></section>
    <section class="bc-doi-soat">
      <h2>Đối soát theo nhân viên</h2>
      <table class="bc-bang">
        <thead><tr><th>Nhân viên</th><th class="text-right">Tiếp nhận</th><th class="text-right">Giao</th><th class="text-right">Trả trước</th><th class="text-right">Thu khi giao</th>
          <th class="text-right">Hoàn</th><th class="text-right">Còn trong két</th></tr></thead>
        <tbody>${hangNv.length ? hangNv.map(nv => `<tr>
          <td>${escapeHtml(nv.ho_ten || "(không rõ)")}</td>
          <td class="text-right">${escapeHtml(nv.so_don_tiep_nhan)}</td>
          <td class="text-right">${escapeHtml(nv.so_don_giao)}</td>
          <td class="text-right">${escapeHtml(tien(nv.tien_tra_truoc))} (${escapeHtml(nv.so_don_tra_truoc)} đơn)</td>
          <td class="text-right">${escapeHtml(tien(nv.tien_cod))} (${escapeHtml(nv.so_don_cod)} đơn)</td>
          <td class="text-right">${nv.tien_hoan ? `− ${escapeHtml(tien(nv.tien_hoan))}` : "0 đ"}</td>
          <td class="text-right"><strong>${escapeHtml(tien(nv.tong_tien))}</strong></td></tr>`).join("")
          : `<tr><td colspan="7">Không có đơn / khoản thu nào trong kỳ.</td></tr>`}</tbody>
        <tfoot><tr><th>Tổng cộng</th>
          ${["so_don_tiep_nhan", "so_don_giao"].map(k => `<th class="text-right">${hangNv.reduce((t, h) => t + (Number(h[k]) || 0), 0)}</th>`).join("")}
          ${["tien_tra_truoc", "tien_cod"].map(k => `<th class="text-right">${escapeHtml(tien(hangNv.reduce((t, h) => t + (Number(h[k]) || 0), 0)))}</th>`).join("")}
          <th class="text-right">${doiSoat.tong_tien_hoan ? `− ${escapeHtml(tien(doiSoat.tong_tien_hoan))}` : "0 đ"}</th>
          <th class="text-right">${escapeHtml(tien(doiSoat.tong_tien))}</th></tr></tfoot>
      </table>
    </section>
    <section class="bc-ky">
      <div><strong>Người lập</strong><span>(Ký, ghi rõ họ tên)</span></div>
      <div><strong>Người nhận tiền</strong><span>(Ký, ghi rõ họ tên)</span></div>
    </section>`;
  veBieuDoSanLuong(RONG_BIEU_DO_IN, $("bcSanLuong"));
  veBieuDoTienMat(RONG_BIEU_DO_IN, $("bcTienMat"));
  veBieuDoPhanBo("theo_diem_nhan", RONG_BIEU_DO_IN, $("bcTheoDiemNhan"));
  veBieuDoCoCau(RONG_BIEU_DO_IN, $("bcCoCauTien"));
  veBieuDoTienNhanVien(RONG_BIEU_DO_IN, $("bcTienNhanVien"));
  return true;
}

function inBaoCaoThongKe() {
  if (dungBaoCaoThongKe()) inPhanTu($("baoCaoThongKe"));
}
