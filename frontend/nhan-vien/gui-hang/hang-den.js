/* hang-den.js — tab Hàng đến & Hàng chờ lâu: tra cứu, giao hàng, liên hệ người nhận/người gửi. */

// ====================================================================
// Hàng đến, tra cứu & giao hàng
// ====================================================================

function nhomCuaDon(d) {
  if (d.trang_thai === "da_len_xe") return "sap_den";
  if (d.trang_thai === "qua_han_luu_kho") return "hang_ton";
  if (d.co_canh_bao_cho_lau) return "qua_7_ngay";
  if (d.da_thong_bao_nguoi_nhan) return "cho_lay";
  return soLanGoiNguoiNhan(d) > 0 ? "goi_chua_duoc" : "chua_goi";
}

/** Số lần đã gọi người nhận kể từ lúc hàng tới (hoặc từ lần sửa SĐT người nhận gần nhất) — do API trả về. */
function soLanGoiNguoiNhan(d) {
  return Number(d.so_lan_goi_nguoi_nhan) || 0;
}

/** "can_goi" (từ trang Thống kê) = cả 2 nhóm chưa báo được người nhận: chưa gọi lần nào + đã gọi chưa được. */
function thuocNhomHangDen(d, nhom) {
  const n = nhomCuaDon(d);
  return nhom === "can_goi" ? n === "chua_goi" || n === "goi_chua_duoc" : n === nhom;
}

/** Cách xử lý theo nhóm. viec: 1 dòng ngắn trên bảng (màu theo cls); goiY: câu đầy đủ (tooltip, modal liên hệ);
 * doiTuong: người nên gọi; thuTu: việc phải làm ngay lên đầu, hàng chỉ đang trên đường xuống cuối.
 * Nhóm "qua_7_ngay" tách 2 nhánh theo việc đã từng báo được người nhận hay chưa. */
const CACH_XU_LY = {
  chua_goi: { thuTu: 0, viec: "📞 Gọi báo người nhận", cls: "viec--gap", goiY: "Hàng đã tới — gọi báo NGƯỜI NHẬN ngay.", doiTuong: "nguoi_nhan" },
  goi_chua_duoc: { thuTu: 0.5, viec: "📞 Gọi lại người nhận", cls: "viec--gap", goiY: "Đã gọi nhưng chưa báo được người nhận — gọi lại NGƯỜI NHẬN.", doiTuong: "nguoi_nhan" },
  qua_7_ngay_da_bao: { thuTu: 1, viec: "📞 Gọi lại người nhận", cls: "viec--gap", goiY: "Quá 7 ngày — gọi lại NGƯỜI NHẬN hỏi khi nào tới lấy (hoặc nhờ người lấy hộ).", doiTuong: "nguoi_nhan" },
  qua_7_ngay_chua_bao: { thuTu: 1, viec: "📞 Gọi người gửi", cls: "viec--gui", goiY: "Quá 7 ngày, chưa từng báo được người nhận — chuyển sang gọi NGƯỜI GỬI.", doiTuong: "nguoi_gui" },
  cho_lay: { thuTu: 2, viec: "Chờ người nhận tới lấy", cls: "viec--cho", goiY: "Đã báo người nhận — chờ người nhận tới lấy.", doiTuong: null },
  hang_ton: { thuTu: 3, viec: "📞 Gọi người gửi", cls: "viec--gui", sub: "Không liên hệ được ai → báo quản lý", goiY: "Hàng tồn (>14 ngày) — liên hệ NGƯỜI GỬI để thống nhất xử lý; không liên hệ được ai thì báo quản lý.", doiTuong: "nguoi_gui" },
  sap_den: { thuTu: 4, viec: "Đang trên xe", cls: "viec--cho", doiTuong: null },
};

/** Chuyến đang chở đơn có vấn đề (sự cố / hoãn / hủy) → hàng sẽ tới trễ. null = chuyến bình thường. */
function vanDeChuyen(d) {
  if (d.trang_thai !== "da_len_xe") return null;
  if (d.trang_thai_chuyen === "gap_su_co") {
    return {
      tag: '<span class="tag-danger" title="Chuyến chở đơn này đang gặp sự cố">Chuyến gặp sự cố</span>',
      viec: "⚠️ Hàng sẽ tới trễ",
      sub: d.ly_do_su_co_chuyen || "Chuyến gặp sự cố dọc đường",
      goiY: "Chuyến chở đơn này gặp sự cố dọc đường — nếu đã hẹn người nhận thì gọi báo hàng sẽ tới trễ.",
    };
  }
  if (d.trang_thai_chuyen === "da_huy") {
    return {
      tag: '<span class="tag-danger">Chuyến đã hủy</span>',
      viec: "⛔ Chuyến chở hàng đã hủy",
      sub: "Hỏi điều độ / quản lý hướng xử lý",
      goiY: "Chuyến chở đơn này đã bị hủy — hỏi điều độ viên hoặc quản lý hàng sẽ được chở bằng chuyến nào.",
    };
  }
  if (d.chuyen_dang_hoan) {
    return {
      tag: '<span class="tag-warn">Chuyến đang hoãn</span>',
      viec: "⏸ Hàng sẽ tới trễ",
      sub: "Chuyến đang hoãn chưa xuất phát",
      goiY: "Chuyến chở đơn này đang hoãn — nếu đã hẹn người nhận thì gọi báo hàng sẽ tới trễ.",
    };
  }
  return null;
}

function xuLyCuaDon(d) {
  const nhom = nhomCuaDon(d);
  if (nhom === "sap_den") {
    const vanDe = vanDeChuyen(d);
    // Sau các việc phải làm ngay (gọi báo, hàng tồn) nhưng trước hàng đang trên xe bình thường
    if (vanDe) return { thuTu: 3.5, cls: "viec--gap", doiTuong: null, viec: vanDe.viec, sub: vanDe.sub, goiY: vanDe.goiY };
    return {
      ...CACH_XU_LY.sap_den,
      sub: d.bien_so_xe || "Chưa tới văn phòng",
      goiY: `Đang trên xe${d.bien_so_xe ? ` ${d.bien_so_xe}` : ""} — chưa tới văn phòng.`,
    };
  }
  if ((nhom === "chua_goi" || nhom === "goi_chua_duoc") && quaMotNgayChuaBao(d)) {
    return { ...CACH_XU_LY[nhom], sub: "Hàng tới hơn 1 ngày, vẫn chưa báo được" };
  }
  if (nhom === "qua_7_ngay") return CACH_XU_LY[d.da_thong_bao_nguoi_nhan ? "qua_7_ngay_da_bao" : "qua_7_ngay_chua_bao"];
  return CACH_XU_LY[nhom];
}

/** Đếm đơn theo nhóm; khóa "" = tổng. */
function demTheoNhom(ds) {
  const dem = { "": ds.length, sap_den: 0, chua_goi: 0, goi_chua_duoc: 0, cho_lay: 0, qua_7_ngay: 0, hang_ton: 0 };
  ds.forEach(d => dem[nhomCuaDon(d)]++);
  return dem;
}

// BE trả tối đa ngần này đơn (SO_HANG_DEN_TOI_DA ở don_hang_repository.py); quá giới hạn thì BE giữ lại theo thứ tự
// hàng tồn → quá 7 ngày → chờ lấy → sắp đến.
const GIOI_HAN_HANG_DEN = 500;

async function taiHangDen() {
  const tbodyId = state.tab === "hang-ton" ? "tbodyHangTon" : "tbodyHangDen";
  const { tu_ngay: tu, den_ngay: den } = khoangNgayHangDen();
  if (tu && den && tu > den) {
    showToast("warning", "Khoảng ngày chưa đúng", "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.");
    return;
  }
  try {
    const [hangDen, daGiao] = await Promise.all([
      apiGet(`/gui-hang/hang-den${taoQuery(phamViQuery())}`),
      // Chip "Đã giao" chỉ là phần thêm: lỗi tải thì danh sách chính vẫn dùng được.
      apiGet(`/gui-hang/hang-da-giao${taoQuery({ ...phamViQuery(), ...khoangNgayHangDen() })}`).catch(() => []),
    ]);
    state.hangDen = hangDen;
    state.daGiao = daGiao;
  } catch (err) {
    hienTrangThaiBang(tbodyId, 7, `Lỗi tải dữ liệu: ${err.message}`, "table-empty table-error");
    return;
  }
  // Chạm giới hạn: số đếm các nhóm và danh sách có thể thiếu — nói rõ thay vì im lặng.
  const biCat = state.hangDen.length >= GIOI_HAN_HANG_DEN;
  $("hdGioiHan").hidden = !biCat;
  if (biCat) {
    datText("hdGioiHan", `⚠️ Chỉ hiện ${GIOI_HAN_HANG_DEN} đơn (ưu tiên hàng tồn, hàng chờ quá 7 ngày, rồi hàng chờ lấy) — đơn mới tới và hàng sắp đến có thể bị thiếu trong danh sách và số đếm.`
      + (laQuanLyXem() && !state.vanPhongXemId ? " Chọn 1 văn phòng ở thanh trên để xem đủ." : ""));
  }
  const dem = demTheoNhom(state.hangDen);
  datText("stat-hang-den-count", dem[""] - dem.sap_den);
  datText("stat-hang-ton-count", dem.qua_7_ngay + dem.hang_ton);

  capNhatChipHangDen();
  renderHangDen();
  capNhatChipHangTon();
  renderHangTon();
}

/** Bỏ dấu + hạ chữ thường để tìm "tran van" ra "Trần Văn". */
function boDau(s) {
  return String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
}

/** Lọc theo ô tìm kiếm + 2 dropdown (chưa tính chip nhóm). Danh sách đã tải đủ về client nên lọc tại chỗ. */
function locHangDenTheoBoLoc() {
  const tuKhoa = boDau($("inputTraCuuGiao").value.trim());
  const thanhToan = $("selectThanhToanHangDen").value;
  const baoNguoiNhan = $("selectBaoNguoiNhanHangDen").value;
  return state.hangDen.filter(d => {
    if (thanhToan && d.phuong_thuc_thanh_toan !== thanhToan) return false;
    if (!trongKhoangNgay(d)) return false;
    if (baoNguoiNhan) {
      if (d.trang_thai === "da_len_xe") return false; // chưa tới văn phòng nên chưa có chuyện báo hay chưa báo
      if ((baoNguoiNhan === "da_bao") !== Boolean(d.da_thong_bao_nguoi_nhan)) return false;
    }
    if (!tuKhoa) return true;
    return khopTuKhoa(d, tuKhoa);
  });
}

/** Tìm theo mã, tên / SĐT 2 bên, chi tiết hàng (tuKhoa đã bỏ dấu). */
function khopTuKhoa(d, tuKhoa) {
  return [d.ma_van_don, d.ten_nguoi_nhan, d.sdt_nguoi_nhan, d.ten_nguoi_gui, d.sdt_nguoi_gui, d.mo_ta_hang]
    .some(v => boDau(v).includes(tuKhoa));
}

/** Số trên từng ô thống kê = số đơn của nhóm đó trong kết quả đã qua ô tìm kiếm/dropdown. Ô đang chọn sáng lên. */
function capNhatChipHangDen() {
  const dem = demTheoNhom(locHangDenTheoBoLoc());
  dem.da_giao = locDaGiao().length;
  dem.khieu_nai = locDaGiao().filter(d => d.trang_thai_khieu_nai).length;
  capNhatOThongKe("chipsHangDen", dem, state.nhomHangDen);
  datText("demHangDen", `${state.nhomHangDen === "da_giao" || state.nhomHangDen === "khieu_nai" ? dem[state.nhomHangDen] : dem[""]} đơn`);
}

/** Khoảng ngày đang lọc ({} = không giới hạn): từ ngày / đến ngày, đều tính cả ngày đó. */
function khoangNgayHangDen() {
  const tu = $("inputTuNgayHangDen").value, den = $("inputDenNgayHangDen").value;
  return { ...(tu ? { tu_ngay: tu } : {}), ...(den ? { den_ngay: den } : {}) };
}

/** Ngày dùng để lọc: đơn đã giao = ngày giao; đơn còn lại = ngày hàng tới văn phòng (chưa tới: giờ xe chạy / ngày tạo). */
function ngayLocCuaDon(d) {
  const iso = d.trang_thai === "da_giao" ? d.ngay_giao : (d.thoi_gian_den_diem_nhan || d.gio_khoi_hanh || d.ngay_tao);
  const t = new Date(iso);
  return isNaN(t.getTime()) ? "" : ngayISO(t);
}

function trongKhoangNgay(d) {
  const { tu_ngay: tu, den_ngay: den } = khoangNgayHangDen();
  if (!tu && !den) return true;
  const n = ngayLocCuaDon(d);
  return n && (!tu || n >= tu) && (!den || n <= den);
}

/** Đơn đã giao (mọi ngày hoặc theo khoảng ngày đang chọn), qua ô tìm kiếm + lọc thanh toán (lọc "báo người nhận" không áp dụng cho đơn đã giao). */
function locDaGiao() {
  const tuKhoa = boDau($("inputTraCuuGiao").value.trim());
  const thanhToan = $("selectThanhToanHangDen").value;
  return state.daGiao.filter(d => (!thanhToan || d.phuong_thuc_thanh_toan === thanhToan) && (!tuKhoa || khopTuKhoa(d, tuKhoa)));
}

/** Dòng bảng của đơn đã giao: cùng 7 cột với bảng Hàng đến, cột cuối nhắc hạn khiếu nại (bấm dòng → Chi tiết → khối Khiếu nại). */
function dongDaGiao(d) {
  const han = new Date(new Date(d.ngay_giao).getTime() + 72 * 3600000);
  const conHan = Date.now() <= han.getTime();
  const kn = d.trang_thai_khieu_nai;
  const cotCuoi = kn === "cho_chi"
    ? '<div class="viec viec--gap">Đã lập biên bản</div><span class="viec__sub">Chờ kế toán chuyển khoản</span>'
    : kn === "hoan_tat"
      ? '<div class="viec viec--cho">Đã lập biên bản</div><span class="viec__sub">Đã hoàn tiền xong</span>'
      : conHan
        ? `<div class="viec viec--cho">Khiếu nại được tới</div><span class="viec__sub">${escapeHtml(dinhDangThoiGian(han))}</span>`
        : '<span class="viec__sub">Đã hết hạn khiếu nại</span>';
  return `
    <tr class="hd-row hd-row--${kn ? "khieu_nai" : "da_giao"} dg-row" data-ma="${escapeHtml(d.ma_van_don)}" tabindex="0">
      ${oMaVanDon(d, "")}
      ${oNguoi(d.ten_nguoi_nhan, d.sdt_nguoi_nhan)}
      ${oNguoi(d.ten_nguoi_gui, d.sdt_nguoi_gui, `<div class="cell-sub">từ ${escapeHtml(d.ten_diem_gui || "--")}</div>`)}
      ${oHangHoa(d)}
      ${oThuKhiGiao(d)}
      <td><div class="hd-trang-thai">${badgeDon(d)}</div>
        <div class="cell-sub">Giao ${escapeHtml(dinhDangThoiGian(d.ngay_giao))}</div></td>
      <td>${cotCuoi}</td>
    </tr>`;
}

function locLaiHangDen() {
  state.hangDenOffset = 0;
  capNhatChipHangDen();
  renderHangDen();
}

/** Ô "Thu khi giao": số tiền phải thu của người nhận nổi bật; đã trả trước / đã thu thì mờ đi. */
function oThuKhiGiao(d) {
  if (!laCod(d)) return `<td class="text-right"><span class="gh-tien gh-tien--xong">Đã trả trước</span><div class="cell-sub">${escapeHtml(dinhDangTien(d.gia_cuoc))}</div></td>`;
  if (d.da_thu_tien) return `<td class="text-right"><span class="gh-tien gh-tien--xong">Đã thu</span><div class="cell-sub">${escapeHtml(dinhDangTien(d.gia_cuoc))}</div></td>`;
  return `<td class="text-right"><span class="gh-tien gh-tien--thu">${escapeHtml(dinhDangTien(d.gia_cuoc))}</span><div class="cell-sub">người nhận trả</div></td>`;
}

/** Đếm ngược tới mốc 7 ngày (cảnh báo) hoặc 14 ngày (hàng tồn), tính từ lúc hàng tới văn phòng nhận.
 * Trả null khi không áp dụng (chưa tới văn phòng, hoặc đã là hàng tồn). */
function demNguocMoc(d) {
  if (d.trang_thai !== "cho_lay" || !d.thoi_gian_den_diem_nhan) return null;
  const moc = d.co_canh_bao_cho_lau ? 14 : 7;
  const conLaiMs = moc * 86400000 - (Date.now() - new Date(d.thoi_gian_den_diem_nhan).getTime());
  const viec = moc === 14 ? "thành hàng tồn" : "cảnh báo";
  if (conLaiMs <= 0) return { text: `đã tới mốc ${viec} — chờ hệ thống cập nhật`, gan: true };
  const gio = Math.ceil(conLaiMs / 3600000);
  return gio < 24
    ? { text: `${viec} sau ~${gio} giờ`, gan: true }
    : { text: `${viec} sau ${Math.ceil(gio / 24)} ngày`, gan: gio <= 48 };
}

function dongDemNguoc(d) {
  const dn = demNguocMoc(d);
  return dn ? `<div class="cell-sub${dn.gan ? " cell-sub--warn" : ""}">⏳ ${escapeHtml(dn.text)}</div>` : "";
}

/** Hàng đã tới văn phòng hơn 24 giờ mà chưa gọi báo được người nhận (trước mốc cảnh báo 7 ngày). */
function quaMotNgayChuaBao(d) {
  return d.trang_thai === "cho_lay" && !d.da_thong_bao_nguoi_nhan && !d.co_canh_bao_cho_lau
    && d.thoi_gian_den_diem_nhan && Date.now() - new Date(d.thoi_gian_den_diem_nhan).getTime() >= 86400000;
}

function moTaTinhTrang(d) {
  if (d.trang_thai === "da_len_xe") {
    const chuyen = [d.ma_chuyen, d.bien_so_xe].filter(Boolean).join(" · ");
    const vanDe = vanDeChuyen(d);
    return `<div class="hd-trang-thai">${badgeTrangThai(d.trang_thai)}${vanDe ? vanDe.tag : ""}</div>
      <div class="cell-sub">${escapeHtml(chuyen || "Đã xếp lên xe")}</div>
      ${d.gio_khoi_hanh ? `<div class="cell-sub">Xuất phát ${escapeHtml(dinhDangThoiGian(d.gio_khoi_hanh))}</div>` : ""}`;
  }
  const soNgay = soNgayTu(d.thoi_gian_den_diem_nhan);
  const suCo = d.so_bao_cao_su_co ? `<span class="tag-danger">${escapeHtml(d.so_bao_cao_su_co)} báo cáo sự cố</span>` : "";
  return `<div class="hd-trang-thai">${badgeTrangThai(d.trang_thai)}${suCo}</div>
    <div class="cell-sub">Tới ${escapeHtml(dinhDangNgay(d.thoi_gian_den_diem_nhan))}${soNgay !== null ? ` · ${soNgay} ngày` : ""}</div>
    ${dongDemNguoc(d)}`;
}

/** Cùng nhóm thì đơn chờ lâu nhất trước (thứ tự nhóm lấy từ CACH_XU_LY). */
function sapXepHangDen(ds) {
  // Đơn đã gọi chưa được: lần gọi cuối càng lâu càng lên trước; còn lại: hàng tới lâu nhất trước
  const moc = d => new Date((nhomCuaDon(d) === "goi_chua_duoc" && d.lan_goi_cuoi_luc) || d.thoi_gian_den_diem_nhan || d.gio_khoi_hanh || d.ngay_tao).getTime();
  return [...ds].sort((a, b) => xuLyCuaDon(a).thuTu - xuLyCuaDon(b).thuTu || moc(a) - moc(b));
}

// Các ô dùng chung cho bảng Hàng đến và bảng Hàng chờ lâu.
function oHangHoa(d, phu = "") {
  return `<td>
    <div class="goods-name">${escapeHtml(d.ten_loai_hang || "Hàng hóa")}</div>
    ${d.mo_ta_hang ? `<div class="goods-detail">${escapeHtml(d.mo_ta_hang)}</div>` : ""}
    <div class="cell-sub">${escapeHtml(dinhDangKg(d.can_nang_kg))}${soKien(d) > 1 ? ` · <strong>${soKien(d)} kiện</strong>` : ""}</div>${phu}
  </td>`;
}

function oMaVanDon(d, phu) {
  return `<td><strong class="order-code-badge hd-ma">${escapeHtml(d.ma_van_don)}</strong>${phu}</td>`;
}

function oNguoi(ten, sdt, phu = "") {
  return `<td><div class="party-name">${escapeHtml(ten)}</div>${telLink(sdt)}${phu}</td>`;
}

/** Ô "Liên hệ": nhìn là biết đã gọi người nhận chưa (chưa gọi lần nào / gọi chưa được / đã báo), lần gọi cuối của ai, lúc nào,
 * và việc kế tiếp. Hàng còn đang trên xe chưa có chuyện liên hệ nên vẫn hiện "Đang trên xe" như cũ. */
/** Chip trạng thái liên hệ với người nhận: chưa gọi lần nào / gọi chưa được / đã báo. */
function chipLienHe(d) {
  const n = soLanGoiNguoiNhan(d);
  if (d.da_thong_bao_nguoi_nhan) return '<span class="lh-chip lh-chip--da-bao">Đã báo người nhận</span>';
  return n > 0
    ? `<span class="lh-chip lh-chip--chua-duoc">Gọi ${n} lần chưa được</span>`
    : '<span class="lh-chip lh-chip--chua-goi">Chưa gọi lần nào</span>';
}

const gioNgayNgan = iso => dinhDangThoiGian(iso).slice(0, 11).replace(/\/$/, "");

function oLienHe(d, x) {
  const tip = ` title="${escapeHtml(x.goiY || "")}"`;
  if (d.trang_thai === "da_len_xe") {
    return `<td${tip}><div class="viec ${x.cls}">${escapeHtml(x.viec)}</div>${x.sub ? `<span class="viec__sub">${escapeHtml(x.sub)}</span>` : ""}</td>`;
  }
  const chip = chipLienHe(d);
  const dong = [];
  if (d.da_thong_bao_nguoi_nhan && d.thoi_gian_bao_duoc) {
    dong.push(`${gioNgayNgan(d.thoi_gian_bao_duoc)}${d.nhan_vien_bao_duoc ? ` · ${d.nhan_vien_bao_duoc}` : ""}`);
    if (d.ghi_chu_bao_duoc) dong.push(`“${d.ghi_chu_bao_duoc}”`);
  } else if (d.lan_goi_cuoi_luc) {
    const ten = TEN_KET_QUA[`${d.lan_goi_cuoi_doi_tuong}:${d.lan_goi_cuoi_ket_qua}`] || "";
    dong.push(`Lần cuối: ${ten.toLowerCase()} · ${gioNgayNgan(d.lan_goi_cuoi_luc)}${d.lan_goi_cuoi_nhan_vien ? ` · ${d.lan_goi_cuoi_nhan_vien}` : ""}`);
  }
  const nGui = Number(d.so_lan_goi_nguoi_gui) || 0;
  if (nGui > 0) dong.push(`Người gửi: gọi ${nGui} lần${Number(d.so_lan_khong_duoc_nguoi_gui) ? `, ${d.so_lan_khong_duoc_nguoi_gui} lần chưa được` : ""}`);
  const viec = x.doiTuong && !d.da_thong_bao_nguoi_nhan ? `<div class="viec ${x.cls}">${escapeHtml(x.viec)}</div>` : "";
  return `<td${tip}>${chip}${dong.map(t => `<div class="cell-sub">${escapeHtml(t)}</div>`).join("")}${viec}</td>`;
}

/** Hàng có các ô riêng của từng bảng, nối thêm ô "Liên hệ" (câu đầy đủ ở tooltip). Bấm dòng → hộp Chi tiết đơn, mọi thao tác (giao, liên hệ, sửa, hủy, in) nằm trong hộp đó. */
function dongHangDen(d, cacORieng) {
  const x = xuLyCuaDon(d);
  return `
    <tr class="hd-row hd-row--${nhomCuaDon(d)}${vanDeChuyen(d) ? " hd-row--tre" : ""} dg-row" data-ma="${escapeHtml(d.ma_van_don)}" tabindex="0">
      ${cacORieng}
      ${oLienHe(d, x)}
    </tr>`;
}

function renderHangDen() {
  const tbody = $("tbodyHangDen");
  if (!tbody) return;
  danhDauBoLoc();
  if (state.nhomHangDen === "da_giao" || state.nhomHangDen === "khieu_nai") {
    const dg = locDaGiao().filter(d => state.nhomHangDen === "da_giao" || d.trang_thai_khieu_nai);
    if (state.hangDenOffset >= dg.length) {
      state.hangDenOffset = Math.max(0, Math.floor((dg.length - 1) / SO_DONG_MOI_TRANG) * SO_DONG_MOI_TRANG);
    }
    veThanhPhanTrang("phanTrangHangDen", dg.length, state.hangDenOffset);
    if (!dg.length) {
      hienTrangThaiBang("tbodyHangDen", 7, state.nhomHangDen === "khieu_nai" ? "Không có đơn nào có biên bản khiếu nại." : state.daGiao.length ? "Không có đơn nào phù hợp." : "Chưa có đơn nào đã giao.");
      return;
    }
    tbody.innerHTML = dg.slice(state.hangDenOffset, state.hangDenOffset + SO_DONG_MOI_TRANG).map(dongDaGiao).join("");
    return;
  }
  const ds = sapXepHangDen(locHangDenTheoBoLoc().filter(d => !state.nhomHangDen || thuocNhomHangDen(d, state.nhomHangDen)));

  // Danh sách tải 1 lần về client (cần đủ để đếm các nhóm ở thanh chip) nên phân trang phía client.
  // Sau khi giao/liên hệ danh sách ngắn lại: lùi về trang cuối còn dữ liệu thay vì hiện trang trống.
  if (state.hangDenOffset >= ds.length) {
    state.hangDenOffset = Math.max(0, Math.floor((ds.length - 1) / SO_DONG_MOI_TRANG) * SO_DONG_MOI_TRANG);
  }
  veThanhPhanTrang("phanTrangHangDen", ds.length, state.hangDenOffset);
  if (!ds.length) {
    hienTrangThaiBang("tbodyHangDen", 7, state.hangDen.length ? "Không có đơn nào phù hợp." : "Chưa có hàng nào gửi tới văn phòng.");
    return;
  }
  tbody.innerHTML = ds.slice(state.hangDenOffset, state.hangDenOffset + SO_DONG_MOI_TRANG).map(d => dongHangDen(d, `
      ${oMaVanDon(d, "")}
      ${oNguoi(d.ten_nguoi_nhan, d.sdt_nguoi_nhan)}
      ${oNguoi(d.ten_nguoi_gui, d.sdt_nguoi_gui, `<div class="cell-sub">từ ${escapeHtml(d.ten_diem_gui || "--")}</div>`)}
      ${oHangHoa(d)}
      ${oThuKhiGiao(d)}
      <td>${moTaTinhTrang(d)}</td>`)).join("");
}

function laHangChoLau(d) {
  return ["qua_7_ngay", "hang_ton"].includes(nhomCuaDon(d));
}

/** Nhóm việc ở tab Hàng chờ lâu: quá 7 ngày chia theo đã từng báo được người nhận hay chưa (gọi ai). */
function nhomHangTon(d) {
  if (nhomCuaDon(d) === "hang_ton") return "hang_ton";
  return d.da_thong_bao_nguoi_nhan ? "goi_nhan" : "goi_gui";
}

function locHangTon() {
  const tuKhoa = boDau($("inputTimHangTon")?.value.trim() || "");
  return state.hangDen.filter(d => laHangChoLau(d) && (!tuKhoa || khopTuKhoa(d, tuKhoa)));
}

function capNhatChipHangTon() {
  const ds = locHangTon();
  const dem = { goi_nhan: 0, goi_gui: 0, hang_ton: 0 };
  ds.forEach(d => dem[nhomHangTon(d)]++);
  capNhatOThongKe("chipsHangTon", dem, state.nhomHangTon);
  datText("demHangTon", `${ds.length} đơn`);
}

function renderHangTon() {
  const tbody = $("tbodyHangTon");
  if (!tbody) return;
  danhDauBoLoc();
  const ds = sapXepHangDen(locHangTon().filter(d => !state.nhomHangTon || nhomHangTon(d) === state.nhomHangTon));
  if (!ds.length) {
    const coDon = state.hangDen.some(laHangChoLau);
    hienTrangThaiBang("tbodyHangTon", 6, coDon ? "Không có đơn nào phù hợp." : "Không có đơn nào chờ quá 7 ngày.", coDon ? "table-empty" : "table-empty table-ok");
    return;
  }
  tbody.innerHTML = ds.map(d => {
    const soNgay = soNgayTu(d.thoi_gian_den_diem_nhan);
    const daBao = d.da_thong_bao_nguoi_nhan
      ? '<span class="tag-ok">Từng báo được</span>'
      : '<span class="tag-warn">Chưa từng báo được</span>';
    const thu = laCod(d) && !d.da_thu_tien ? `<div class="cell-sub">Thu khi giao <strong class="gh-tien--thu">${escapeHtml(dinhDangTien(d.gia_cuoc))}</strong></div>` : "";
    return dongHangDen(d, `
      ${oMaVanDon(d, `<div class="cell-tags">${badgeTrangThai(d.trang_thai)}</div>`)}
      ${oNguoi(d.ten_nguoi_nhan, d.sdt_nguoi_nhan, `<div class="cell-tags">${daBao}</div>`)}
      ${oNguoi(d.ten_nguoi_gui, d.sdt_nguoi_gui, `<div class="cell-sub">từ ${escapeHtml(d.ten_diem_gui || "--")}</div>`)}
      ${oHangHoa(d, thu)}
      <td><span class="badge-days ${d.trang_thai === "qua_han_luu_kho" ? "badge-days-danger" : "badge-days-warning"}">${soNgay ?? "?"} ngày</span><div class="cell-sub">tới ${escapeHtml(dinhDangNgay(d.thoi_gian_den_diem_nhan))}</div>${dongDemNguoc(d)}</td>`);
  }).join("");
}

function locLaiHangTon() {
  capNhatChipHangTon();
  renderHangTon();
}

function timDonTrongHangDen(id) {
  return state.hangDen.find(d => String(d.id) === String(id));
}

async function xuLyTraCuuGiao(e) {
  e.preventDefault();
  // Máy quét 2D đọc QR trên biên nhận / nhãn gõ ra cả đường dẫn → tách lấy mã vận đơn
  const giaTri = layMaVanDonTuChuoi($("inputTraCuuGiao").value);
  if (giaTri) $("inputTraCuuGiao").value = giaTri;
  if (!giaTri) {
    showToast("warning", "Chưa nhập", "Quét hoặc nhập mã vận đơn / SĐT người nhận.");
    return;
  }
  const daMoDuoc = /^[0-9]{10,11}$/.test(giaTri)
    ? await traCuuTheoSdt(giaTri)
    : await moChiTietDon(giaTri.toUpperCase(), { uuTienGiao: true });
  if (daMoDuoc) {
    // Đã mở được đơn: xóa ô để quét đơn kế tiếp và trả danh sách về đầy đủ.
    $("inputTraCuuGiao").value = "";
    locLaiHangDen();
  } else {
    $("inputTraCuuGiao").select(); // không thấy: giữ chữ vừa gõ để nhân viên đối chiếu / sửa
  }
}

async function traCuuTheoSdt(sdt) {
  try {
    const ds = await apiGet(`/gui-hang/tra-cuu-sdt${taoQuery({ sdt, muc_dich: "giao", ...phamViQuery() })}`);
    if (!ds.length) {
      showToast("warning", "Không có đơn chờ giao", `Không có đơn nào đang chờ giao tại văn phòng cho SĐT ${sdt}.`);
      return false;
    }
    datText("ksSdt", sdt);
    $("ksDanhSach").innerHTML = ds.map(d => `
      <div class="pick-item">
        <div>
          <div class="party-name">${escapeHtml(d.ten_nguoi_nhan)}</div>
          <div class="cell-sub">${escapeHtml(d.ma_van_don)} · ${escapeHtml(d.mo_ta_hang ? tenHang(d) : d.ten_loai_hang || "")} ${escapeHtml(dinhDangKg(d.can_nang_kg))} · từ ${escapeHtml(d.ten_diem_gui || "--")} · gửi bởi ${escapeHtml(d.ten_nguoi_gui)}</div>
        </div>
        ${laQuanLyXem() ? "" : `<button type="button" class="btn-action-deliver" data-hanh-dong="giao-tu-sdt" data-ma="${escapeHtml(d.ma_van_don)}">Đúng người — Giao</button>`}
      </div>`).join("");
    state.ketQuaSdt = ds;
    moModal("modalKetQuaSdt");
    return true;
  } catch (err) {
    showToast("error", "Lỗi tra cứu", err.message);
    return false;
  }
}

/** Tra 1 đơn theo mã: nếu giao được tại văn phòng mình thì mở thẳng modal giao,
 * ngược lại hiện chi tiết kèm lý do (chặn hàng chưa tới / đã giao / giao ở văn phòng khác). */
async function moChiTietDon(ma, { uuTienGiao = false, tuDonGui = false } = {}) {
  let don;
  try {
    don = await apiGet(`/gui-hang/noi-bo/tra-cuu/${encodeURIComponent(ma)}`);
  } catch (err) {
    showToast("error", "Không tìm thấy đơn", err.message);
    return false;
  }
  const taiVanPhongNhan = !state.vanPhong || String(don.diem_nhan_id) === String(state.vanPhong.id);
  const giaoDuoc = ["cho_lay", "qua_han_luu_kho"].includes(don.trang_thai) && taiVanPhongNhan && !laQuanLyXem();

  if (uuTienGiao && giaoDuoc) {
    moModalGiaoHang(don);
    return true;
  }

  let canhBao = "";
  if (tuDonGui) {
    // Mở từ tab Đơn gửi đi (văn phòng gửi): chỉ nhắc việc liên quan tới hàng đang đi, không nói chuyện giao hàng
    if (choXepLau(don)) canhBao = `Đơn đã chờ xếp xe ${khoangTu(don.ngay_tao)} — kiểm tra lại với phụ xe / điều độ tuyến ${don.ten_tuyen || ""}.`;
    else if (vanDeChuyen(don)) canhBao = vanDeChuyen(don).goiY;
  } else if (don.trang_thai === "da_giao") canhBao = `Đơn đã giao lúc ${dinhDangThoiGian(don.ngay_giao)} — không giao lại.`;
  else if (don.trang_thai === "da_huy") canhBao = `Đơn đã hủy tại văn phòng gửi lúc ${dinhDangThoiGian(don.thoi_gian_huy)} — không có hàng để giao.`;
  else if (["cho_van_chuyen", "da_len_xe"].includes(don.trang_thai)) canhBao = "Hàng chưa tới văn phòng nhận — chưa thể giao.";
  else if (!taiVanPhongNhan) canhBao = `Đơn này giao tại văn phòng khác: ${don.ten_diem_nhan || ""}.`;

  datText("ctMaVanDon", don.ma_van_don);
  $("ctTrangThai").innerHTML = badgeDon(don) + (vanDeChuyen(don)?.tag || "");
  $("ctCanhBao").hidden = !canhBao;
  datText("ctCanhBao", canhBao ? `⚠️ ${canhBao}` : "");
  $("ctNoiDung").innerHTML = veThongTinChiTiet(don);

  // Liên hệ nằm ngay trong hộp này (chỉ văn phòng nhận / quản lý xem được lịch sử liên hệ). Đã giao hoặc quản lý xem: chỉ đọc.
  const coLienHe = !tuDonGui && ["cho_lay", "qua_han_luu_kho", "da_giao"].includes(don.trang_thai) && (taiVanPhongNhan || laQuanLyXem());
  $("ctLienHe").hidden = !coLienHe;
  state.donDangLienHe = null;
  if (coLienHe) veLienHe(don, { chiXem: don.trang_thai === "da_giao" || laQuanLyXem() });
  taiKhieuNai(don);

  taiLichSuTrangThai(don);
  taiLichSuChinhSua(don);

  const hanhDong = $("ctHanhDong");
  hanhDong.innerHTML = "";
  const themNut = (nhan, cls, fn) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = cls;
    b.textContent = nhan;
    b.addEventListener("click", fn);
    hanhDong.appendChild(b);
  };
  if (giaoDuoc) {
    themNut("🚚 Giao hàng", "btn-print", () => { dongModal("modalChiTietDon"); moModalGiaoHang(don); });
  }
  if (coTheSuaDon(don)) {
    themNut("✏️ Sửa thông tin đơn", "btn-action-sm", () => { dongModal("modalChiTietDon"); moModalSuaLienHe(don, { quayLaiChiTiet: true }); });
  }
  if (!laQuanLyXem() && state.vanPhong && String(don.diem_gui_id) === String(state.vanPhong.id)) {
    if (don.trang_thai === "da_huy") {
      if (don.so_tien_hoan) themNut("🖨️ In lại phiếu hoàn", "btn-action-sm", () => { dongModal("modalChiTietDon"); hienThiPhieuHuy(don); });
    } else {
      themNut("🖨️ In lại biên nhận", "btn-action-sm", () => { dongModal("modalChiTietDon"); hienThiBienNhan(don); });
    }
  }
  if (coTheHuyDon(don)) {
    themNut("🗑️ Hủy đơn", "btn-action-sm btn-action-sm--danger", () => { dongModal("modalChiTietDon"); moModalHuyDon(don); });
  }
  themNut("Đóng", "btn-close-modal", () => dongModal("modalChiTietDon"));
  moModal("modalChiTietDon");
  return true;
}

/** Cột thông tin của hộp Chi tiết đơn: các bên, hàng hóa & cước, lộ trình, mốc thời gian. */
function veThongTinChiTiet(don) {
  const cod = laCod(don);
  const tienNhan = cod && !don.da_thu_tien
    ? '<span class="gh-tien gh-tien--thu">Thu khi giao</span>'
    : `<span class="gh-tien gh-tien--xong">${cod ? "Đã thu khi giao" : "Đã trả trước"}</span>`;
  const ben = (vaiTro, ten, sdt, phu) => `
    <div class="ct-ben">
      <div class="ct-ben__vai">${vaiTro}</div>
      <div class="ct-ben__ten">${escapeHtml(ten)}</div>
      ${telLink(sdt)}
      ${phu ? `<div class="cell-sub">${escapeHtml(phu)}</div>` : ""}
    </div>`;
  const dong = (nhan, giaTri) => (giaTri ? `<div class="ct-dong-tt"><span>${nhan}</span><strong>${escapeHtml(giaTri)}</strong></div>` : "");
  const moc = [
    ["Tạo đơn", don.ngay_tao, don.ten_nhan_vien_gui],
    ["Lên xe", don.thoi_gian_len_xe],
    ["Tới văn phòng nhận", don.thoi_gian_den_diem_nhan],
    ["Giao cho người nhận", don.ngay_giao],
  ].filter(m => m[1]);
  const chuyen = [don.ma_chuyen, don.bien_so_xe, don.gio_khoi_hanh && `chạy ${dinhDangThoiGian(don.gio_khoi_hanh)}`].filter(Boolean).join(" · ");
  return `
    <section class="ct-khoi">
      <h4 class="ct-khoi__ten">Người nhận &amp; người gửi</h4>
      <div class="ct-hai-cot">
        ${ben("Người nhận", don.ten_nguoi_nhan, don.sdt_nguoi_nhan, don.ten_diem_nhan && `tại ${don.ten_diem_nhan}`)}
        ${ben("Người gửi", don.ten_nguoi_gui, don.sdt_nguoi_gui, don.ten_diem_gui && `từ ${don.ten_diem_gui}`)}
      </div>
    </section>
    <section class="ct-khoi">
      <h4 class="ct-khoi__ten">Hàng hóa &amp; cước</h4>
      <div class="ct-hang">
        <div>
          <div class="goods-name">${escapeHtml(don.ten_loai_hang || "Hàng hóa")}</div>
          ${don.mo_ta_hang ? `<div class="goods-detail">${escapeHtml(don.mo_ta_hang)}</div>` : ""}
          <div class="cell-sub">${escapeHtml(dinhDangKg(don.can_nang_kg))}${soKien(don) > 1 ? ` · <strong>${soKien(don)} kiện</strong>` : ""}</div>
        </div>
        <div class="ct-cuoc">
          <div class="ct-cuoc__so">${escapeHtml(dinhDangTien(don.gia_cuoc))}</div>
          ${tienNhan}
        </div>
      </div>
    </section>
    <section class="ct-khoi">
      <h4 class="ct-khoi__ten">Lộ trình</h4>
      ${dong("Gửi từ", don.ten_diem_gui)}${dong("Nhận tại", don.ten_diem_nhan)}${dong("Tuyến", don.ten_tuyen)}${dong("Chuyến / xe", chuyen)}
    </section>
    <section class="ct-khoi">
      <h4 class="ct-khoi__ten">Mốc thời gian</h4>
      <ul class="ct-moc">${moc.map(([nhan, luc, ai]) => `
        <li><span class="ct-moc__nhan">${nhan}</span><span class="ct-moc__luc">${escapeHtml(dinhDangThoiGian(luc))}${ai ? ` · ${escapeHtml(ai)}` : ""}</span></li>`).join("")}
      </ul>
      ${dongThongTinHuy(don)}
    </section>`;
}

/** Timeline đổi trạng thái của đơn (ai chuyển, lúc nào). Lỗi tải không chặn xem chi tiết. */
async function taiLichSuTrangThai(don) {
  const box = $("ctLichSu");
  box.innerHTML = '<h4 class="panel-title">Hành trình đơn hàng</h4><ul class="timeline"><li class="timeline__empty">Đang tải...</li></ul>';
  let moc;
  try {
    moc = await apiGet(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/lich-su-trang-thai`);
  } catch (_) {
    timelineTrong(box.querySelector(".timeline"), "Không tải được hành trình.");
    return;
  }
  if ($("ctMaVanDon").textContent !== don.ma_van_don) return; // đã chuyển sang đơn khác
  const ten = t => TRANG_THAI[t]?.ten || t;
  veTimeline(box.querySelector(".timeline"), moc, m => {
    const viec = m.tu_trang_thai ? `${ten(m.tu_trang_thai)} → ${ten(m.den_trang_thai)}` : `Tiếp nhận đơn (${ten(m.den_trang_thai)})`;
    return { gio: dinhDangThoiGian(m.thoi_gian), ghiChu: `${viec} — ${m.ten_nguoi_thuc_hien || "Hệ thống tự động"}` };
  });
}

function xuatCsvHangTon() {
  const ds = state.hangDen.filter(laHangChoLau);
  if (!ds.length) {
    showToast("warning", "Không có dữ liệu", "Không có đơn nào để xuất.");
    return;
  }
  xuatCsv(`hang-ton-${ngayISO(new Date())}.csv`,
    ["Mã vận đơn", "Nhóm", "Tên người nhận", "SĐT người nhận", "Tên người gửi", "SĐT người gửi", "Văn phòng gửi",
      "Tới văn phòng nhận", "Số ngày chờ", "Đã từng báo được người nhận", "Loại hàng", "Chi tiết hàng", "Số kiện", "Cước (VNĐ)", "Hình thức"],
    ds.map(d => [
      d.ma_van_don, nhomCuaDon(d) === "hang_ton" ? "Hàng tồn (>14 ngày)" : "Quá 7 ngày",
      d.ten_nguoi_nhan, d.sdt_nguoi_nhan, d.ten_nguoi_gui, d.sdt_nguoi_gui, d.ten_diem_gui || "",
      dinhDangThoiGian(d.thoi_gian_den_diem_nhan), soNgayTu(d.thoi_gian_den_diem_nhan) ?? "",
      d.da_thong_bao_nguoi_nhan ? "Có" : "Chưa", d.ten_loai_hang || "", d.mo_ta_hang || "", soKien(d), d.gia_cuoc,
      laCod(d) ? "Người nhận trả cước" : "Trả trước",
    ]));
}

async function moModalGiaoHang(don) {
  state.donDangGiao = don;
  const cod = laCod(don);

  datText("ghMaVanDon", don.ma_van_don);
  $("ghTrangThai").innerHTML = badgeTrangThai(don.trang_thai);
  $("ghHangTon").hidden = don.trang_thai !== "qua_han_luu_kho";
  datText("ghTenNhan", don.ten_nguoi_nhan);
  datText("ghSdtNhan", `📞 ${don.sdt_nguoi_nhan}`);
  datText("ghLoaiHang", tenHang(don));
  datText("ghCanNang", dinhDangKg(don.can_nang_kg));
  datText("ghSoKien", `${soKien(don)} kiện`);
  datText("ghNhanKiemTra", soKien(don) > 1
    ? `Người nhận đã kiểm tra đủ ${soKien(don)} kiện hàng và đồng ý nhận.`
    : "Người nhận đã kiểm tra kiện hàng và đồng ý nhận.");
  datText("ghNguoiGui", `${don.ten_nguoi_gui} (${don.sdt_nguoi_gui})`);

  const hop = $("ghThanhToan");
  hop.className = `modal-cod-alert ${cod ? "is-cod" : "is-prepaid"}`;
  hop.innerHTML = '<div class="cod-alert-badge"></div><div class="cod-alert-amount"></div><div class="cod-alert-subtext"></div>';
  hop.children[0].textContent = cod ? "💵 THU CƯỚC CỦA NGƯỜI NHẬN TRƯỚC KHI GIAO" : "✅ NGƯỜI GỬI ĐÃ TRẢ CƯỚC";
  hop.children[1].textContent = cod ? dinhDangTien(don.gia_cuoc) : "0 đ";
  hop.children[2].textContent = cod ? "Thu đủ tiền mặt từ người nhận rồi mới bàn giao." : "Không thu thêm tiền của người nhận.";

  $("chkKiemTraKienHang").checked = false;
  $("chkXacNhanThuCOD").checked = false;
  $("ghXacNhanCodWrap").hidden = !cod;

  const hopSuCo = $("ghSuCo");
  hopSuCo.hidden = true;
  moModal("modalGiaoHangCOD");

  if (don.so_bao_cao_su_co) {
    try {
      const ds = await apiGet(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/su-co`);
      if (ds.length && state.donDangGiao === don) {
        hopSuCo.innerHTML = "<strong>⚠️ Phụ xe đã báo sự cố với kiện hàng này — kiểm tra kỹ cùng người nhận:</strong><ul></ul>";
        const ul = hopSuCo.querySelector("ul");
        ds.forEach(bc => {
          const li = document.createElement("li");
          li.textContent = `${dinhDangThoiGian(bc.ngay_tao)} — ${bc.mo_ta}${bc.ten_nguoi_bao_cao ? ` (${bc.ten_nguoi_bao_cao})` : ""}`;
          ul.appendChild(li);
        });
        hopSuCo.hidden = false;
      }
    } catch (_) {}
  }
}

async function xacNhanGiaoHang() {
  const don = state.donDangGiao;
  if (!don) return;
  const cod = laCod(don);
  if (!$("chkKiemTraKienHang").checked) {
    showToast("warning", "Chưa xác nhận kiểm hàng", "Người nhận cần kiểm tra kiện hàng trước khi bàn giao.");
    return;
  }
  if (cod && !$("chkXacNhanThuCOD").checked) {
    showToast("warning", "Chưa xác nhận thu cước", "Thu đủ cước của người nhận và tích xác nhận trước khi giao.");
    return;
  }
  const btn = $("btnXacNhanGiaoHang");
  btn.disabled = true;
  try {
    const ketQua = await apiPost("/gui-hang/giao-hang", { ma_van_don: don.ma_van_don, xac_nhan_da_thu: cod });
    dongModal("modalGiaoHangCOD");
    state.donDangGiao = null;
    showToast("success", "Đã giao hàng", `Đơn ${ketQua.ma_van_don} đã bàn giao cho người nhận.`);
    hienThiPhieuBanGiao(ketQua);
    taiHangDen();
  } catch (err) {
    showToast("error", "Không giao được", err.message);
  } finally {
    btn.disabled = false;
  }
}

// ====================================================================
// Liên hệ người nhận / người gửi / báo quản lý
// ====================================================================

const LUA_CHON_LIEN_HE = [
  { doi_tuong: "nguoi_nhan", ket_qua: "da_lien_he", nhan: "Đã gọi báo được người nhận", mau: "ok" },
  { doi_tuong: "nguoi_nhan", ket_qua: "khong_lien_he_duoc", nhan: "Không gọi được người nhận", mau: "loi" },
  { doi_tuong: "nguoi_gui", ket_qua: "da_lien_he", nhan: "Đã liên hệ được người gửi (ghi hướng xử lý)", mau: "ok", chiKhiQuaHan: true },
  { doi_tuong: "nguoi_gui", ket_qua: "khong_lien_he_duoc", nhan: "Không gọi được người gửi", mau: "loi", chiKhiQuaHan: true },
  { doi_tuong: "quan_ly", ket_qua: "da_bao_quan_ly", nhan: "Không liên hệ được ai — báo quản lý xử lý", mau: "ql", chiKhiQuaHan: true },
];

/** Khối "Liên hệ người nhận" nằm trong hộp Chi tiết đơn: chip trạng thái, tóm tắt, lịch sử (có màu), rồi mới tới form ghi kết quả. */
function veLienHe(don, { chiXem = false } = {}) {
  state.donDangLienHe = don;
  const quaHan = don.co_canh_bao_cho_lau || don.trang_thai === "qua_han_luu_kho";
  const goiY = xuLyCuaDon(don);

  $("lhChip").innerHTML = chipLienHe(don);
  datText("lhGoiY", chiXem || !goiY.goiY ? "" : goiY.goiY);
  datText("lhTomTat", "");

  const luaChon = LUA_CHON_LIEN_HE.filter(l => !l.chiKhiQuaHan || quaHan);
  const macDinh = goiY.doiTuong
    ? luaChon.findIndex(l => l.doi_tuong === goiY.doiTuong && l.ket_qua === "da_lien_he")
    : -1;
  $("lhLuaChon").innerHTML = luaChon.map((l, i) => `
    <label class="radio-item radio-item--${l.mau}">
      <input type="radio" name="ketQuaLienHe" value="${i}" ${i === macDinh ? "checked" : ""}>
      <span>${escapeHtml(l.nhan)}</span>
    </label>`).join("");
  state.luaChonLienHe = luaChon;
  $("lhGhiChu").value = "";
  $("formLienHe").hidden = chiXem;
  taiLichSuLienHe(don);
}

const TEN_KET_QUA = {
  "nguoi_nhan:da_lien_he": "Đã báo được người nhận",
  "nguoi_nhan:khong_lien_he_duoc": "Không gọi được người nhận",
  "nguoi_gui:da_lien_he": "Đã liên hệ người gửi",
  "nguoi_gui:khong_lien_he_duoc": "Không gọi được người gửi",
  "quan_ly:da_bao_quan_ly": "Đã báo quản lý",
};

/** "Người nhận: gọi 2 lần, chưa được · Người gửi: gọi 1 lần, đã liên hệ" — để khỏi phải đếm từng dòng lịch sử. */
function tomTatLienHe(ds) {
  const nhom = (doiTuong, ten) => {
    const l = ds.filter(x => x.doi_tuong === doiTuong);
    if (!l.length) return "";
    const duoc = l.filter(x => x.ket_qua === "da_lien_he").length;
    return `${ten}: gọi ${l.length} lần, ${duoc ? `${duoc} lần được` : "chưa được"}`;
  };
  const ql = ds.some(x => x.doi_tuong === "quan_ly") ? "Đã báo quản lý" : "";
  return [nhom("nguoi_nhan", "Người nhận"), nhom("nguoi_gui", "Người gửi"), ql].filter(Boolean).join(" · ");
}

async function taiLichSuLienHe(don) {
  const ul = $("lhLichSu");
  timelineTrong(ul, "Đang tải...");
  let ds;
  try {
    ds = await apiGet(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/lich-su-lien-he`);
  } catch (err) {
    timelineTrong(ul, `Không tải được lịch sử: ${err.message}`);
    return;
  }
  if (state.donDangLienHe !== don) return;
  if (!ds.length) {
    timelineTrong(ul, "Chưa có lần liên hệ nào được ghi lại.");
    return;
  }
  datText("lhTomTat", tomTatLienHe(ds));
  veTimeline(ul, ds, ls => ({
    gio: dinhDangThoiGian(ls.ngay_tao),
    lop: ls.ket_qua === "khong_lien_he_duoc" ? "timeline__item--loi" : ls.ket_qua === "da_bao_quan_ly" ? "timeline__item--ql" : "timeline__item--ok",
    tieuDe: `${TEN_KET_QUA[`${ls.doi_tuong}:${ls.ket_qua}`] || ls.ket_qua}${ls.ten_nhan_vien ? ` — ${ls.ten_nhan_vien}` : ""}`,
    ghiChu: ls.ghi_chu || "",
  }));
}

async function luuKetQuaLienHe(e) {
  e.preventDefault();
  const don = state.donDangLienHe;
  const chon = document.querySelector('input[name="ketQuaLienHe"]:checked');
  if (!don || !chon) {
    showToast("warning", "Chưa chọn kết quả", "Chọn kết quả của lần liên hệ.");
    return;
  }
  const lc = state.luaChonLienHe[Number(chon.value)];
  const ghiChu = $("lhGhiChu").value.trim();
  if (lc.doi_tuong === "nguoi_gui" && lc.ket_qua === "da_lien_he" && !ghiChu) {
    showToast("warning", "Thiếu hướng xử lý", "Ghi lại hướng xử lý đã thỏa thuận với người gửi.");
    $("lhGhiChu").focus();
    return;
  }
  const btn = $("btnLuuLienHe");
  btn.disabled = true;
  try {
    const capNhat = await apiPost(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/lien-he`, {
      doi_tuong: lc.doi_tuong, ket_qua: lc.ket_qua, ghi_chu: ghiChu || null,
    });
    showToast("success", "Đã lưu kết quả liên hệ", lc.doi_tuong === "quan_ly" ? "Đã gửi thông báo tới quản lý." : "Đã ghi vào lịch sử đơn hàng.");
    veLienHe(capNhat);
    taiHangDen();
  } catch (err) {
    showToast("error", "Không lưu được", err.message);
  } finally {
    btn.disabled = false;
  }
}

