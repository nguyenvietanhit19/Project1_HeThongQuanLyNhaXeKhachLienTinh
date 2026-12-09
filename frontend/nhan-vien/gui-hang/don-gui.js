/* don-gui.js — tab Đơn gửi đi (phân trang phía server).
 * Bấm 1 dòng → hộp Chi tiết đơn (dùng chung với tab Hàng đến). Hàng chip trạng thái có số đơn
 * (API trả kèm dem_theo_trang_thai), lọc theo ngày tạo, cột Hành trình ghi mốc thời gian của trạng thái. */

let henGioTimDonGui = null;

const SO_DONG_DON_GUI = 20;
const GIO_CHO_XEP_LAU = 24; // đơn chờ xếp xe quá số giờ này thì tô cảnh báo

/** Đơn còn nằm ở kho văn phòng gửi quá lâu chưa lên xe. */
function choXepLau(d) {
  if (d.trang_thai !== "cho_van_chuyen") return false;
  const t = new Date(d.ngay_tao).getTime();
  return !isNaN(t) && Date.now() - t > GIO_CHO_XEP_LAU * 3600000;
}

/** "3 giờ" / "2 ngày" — khoảng thời gian từ mốc tới giờ. */
function khoangTu(iso) {
  const t = new Date(iso).getTime();
  if (isNaN(t)) return "";
  const phut = Math.max(0, Math.floor((Date.now() - t) / 60000));
  if (phut < 60) return `${phut} phút`;
  const gio = Math.floor(phut / 60);
  return gio < 24 ? `${gio} giờ` : `${Math.floor(gio / 24)} ngày`;
}

/** Khoảng ngày theo lựa chọn ở ô "Thời gian" ({} = không lọc ngày). */
function khoangNgayDonGui() {
  const chon = $("selectNgayDonGui").value;
  const homNay = new Date();
  const lui = n => { const d = new Date(homNay); d.setDate(d.getDate() - n); return ngayISO(d); };
  switch (chon) {
    case "hom_nay": return { tu_ngay: ngayISO(homNay), den_ngay: ngayISO(homNay) };
    case "hom_qua": return { tu_ngay: lui(1), den_ngay: lui(1) };
    case "7_ngay": return { tu_ngay: lui(6), den_ngay: ngayISO(homNay) };
    case "30_ngay": return { tu_ngay: lui(29), den_ngay: ngayISO(homNay) };
    case "tuy_chon": {
      const tu = $("inputTuNgayDonGui").value, den = $("inputDenNgayDonGui").value;
      return { ...(tu ? { tu_ngay: tu } : {}), ...(den ? { den_ngay: den } : {}) };
    }
    default: return {};
  }
}

/** Bộ lọc đang chọn (dùng cho cả tải trang và xuất CSV). */
function boLocDonGui() {
  return {
    huong: "gui",
    trang_thai: state.donGui.trangThai || "",
    phuong_thuc_thanh_toan: $("selectThanhToanDonGui").value,
    tu_khoa: $("inputTuKhoaDonGui").value.trim(),
    ...khoangNgayDonGui(),
    ...phamViQuery(),
  };
}

async function taiDonGui() {
  const loc = boLocDonGui();
  if (loc.tu_ngay && loc.den_ngay && loc.tu_ngay > loc.den_ngay) {
    hienTrangThaiBang("tbodyDonGui", 7, "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.", "table-empty table-error");
    return;
  }
  const params = { ...loc, kem_dem: true, limit: SO_DONG_DON_GUI, offset: state.donGui.offset };
  try {
    const data = await apiGet(`/gui-hang/don-hang${taoQuery(params)}`);
    state.donGui.items = data.items;
    state.donGui.total = data.total;
    veChipDonGui(data.dem_theo_trang_thai || {});
    if (!loc.trang_thai && !loc.phuong_thuc_thanh_toan && !loc.tu_khoa && !loc.tu_ngay && !loc.den_ngay) {
      datText("stat-don-gui-count", data.total);
    }
    renderDonGui();
  } catch (err) {
    hienTrangThaiBang("tbodyDonGui", 7, `Lỗi tải danh sách: ${err.message}`, "table-empty table-error");
  }
}

function veChipDonGui(dem) {
  const tong = Object.values(dem).reduce((a, b) => a + b, 0);
  capNhatOThongKe("chipsDonGui", dem, state.donGui.trangThai, "tt");
  datText("demDonGui", `${tong} đơn`);
}

/** Nội dung cột Hành trình: trạng thái + mốc thời gian + cảnh báo nếu có. */
function hanhTrinhDonGui(d) {
  const sub = t => `<div class="cell-sub">${t}</div>`;
  let chiTiet = "";
  switch (d.trang_thai) {
    case "cho_van_chuyen":
      chiTiet = choXepLau(d)
        ? `<span class="tag-warn">⏰ Chờ ${escapeHtml(khoangTu(d.ngay_tao))}</span>`
        : sub(`Chờ ${escapeHtml(khoangTu(d.ngay_tao))}`);
      break;
    case "da_len_xe": {
      const xe = [d.bien_so_xe && `Xe ${d.bien_so_xe}`, d.gio_khoi_hanh && `chạy ${dinhDangThoiGian(d.gio_khoi_hanh)}`].filter(Boolean).join(" · ");
      chiTiet = (xe ? sub(escapeHtml(xe)) : "")
        + (d.thoi_gian_len_xe ? sub(`Lên xe ${escapeHtml(dinhDangThoiGian(d.thoi_gian_len_xe))}`) : "")
        + (vanDeChuyen(d)?.tag || "");
      break;
    }
    case "cho_lay":
      chiTiet = sub(`Tới nơi ${escapeHtml(dinhDangThoiGian(d.thoi_gian_den_diem_nhan))}`)
        + (d.da_thong_bao_nguoi_nhan ? '<span class="tag-ok">Đã báo người nhận</span>' : '<span class="tag-warn">Chưa báo người nhận</span>');
      break;
    case "qua_han_luu_kho":
      chiTiet = sub(`Tới nơi ${escapeHtml(dinhDangThoiGian(d.thoi_gian_den_diem_nhan))}`)
        + `<span class="tag-danger">Tồn ${escapeHtml(khoangTu(d.thoi_gian_den_diem_nhan))}</span>`;
      break;
    case "da_giao":
      chiTiet = sub(`Giao ${escapeHtml(dinhDangThoiGian(d.ngay_giao))}`);
      break;
    case "da_huy":
      chiTiet = sub(`Hủy ${escapeHtml(dinhDangThoiGian(d.thoi_gian_huy))}`)
        + sub(escapeHtml(LY_DO_HUY[d.ly_do_huy] || ""))
        + (d.so_tien_hoan ? sub(`Đã hoàn ${escapeHtml(dinhDangTien(d.so_tien_hoan))}`) : "");
      break;
  }
  return `${badgeDon(d)}${chiTiet}`;
}

/** Lớp màu của dòng: cảnh báo (chờ xếp lâu / chuyến có vấn đề / hàng tồn) đè lên màu trạng thái. */
function lopDongDonGui(d) {
  let cls = `hd-row hd-row--tt-${d.trang_thai}`;
  if (choXepLau(d)) cls += " dg-row--canh-bao";
  if (d.trang_thai === "da_len_xe" && vanDeChuyen(d)) cls += " dg-row--nguy";
  return cls;
}

function nutThaoTacDonGui(d) {
  const id = escapeHtml(d.id);
  const muc = [];
  if (d.trang_thai === "da_huy") {
    if (d.so_tien_hoan) muc.push(`<button type="button" data-hanh-dong="in-phieu-hoan" data-id="${id}">🖨️ In lại phiếu hoàn</button>`);
  } else {
    muc.push(`<button type="button" data-hanh-dong="in-bien-nhan" data-id="${id}">🖨️ In lại biên nhận</button>`);
    muc.push(`<button type="button" data-hanh-dong="in-nhan" data-id="${id}">🏷️ In lại nhãn dán${soKien(d) > 1 ? ` (${soKien(d)} nhãn)` : ""}</button>`);
  }
  if (coTheSuaDon(d)) muc.push(`<button type="button" data-hanh-dong="sua-lien-he" data-id="${id}">✏️ Sửa thông tin đơn</button>`);
  if (coTheHuyDon(d)) muc.push(`<button type="button" class="dg-menu__nguy" data-hanh-dong="huy-don" data-id="${id}">🗑️ Hủy đơn</button>`);
  return `<div class="dg-thao-tac">
      <button type="button" class="btn-action-sm" data-hanh-dong="xem-chi-tiet" data-ma="${escapeHtml(d.ma_van_don)}">Chi tiết</button>
      ${menuThaoTac(muc)}
    </div>`;
}

function renderDonGui() {
  danhDauBoLoc();
  const tbody = $("tbodyDonGui");
  const { items, total, offset } = state.donGui;
  if (!items.length) {
    hienTrangThaiBang("tbodyDonGui", 7, total ? "Không có đơn ở trang này." : "Không có đơn nào phù hợp.");
  } else {
    tbody.innerHTML = items.map(d => `
      <tr class="${lopDongDonGui(d)} dg-row" data-ma="${escapeHtml(d.ma_van_don)}" tabindex="0">
        <td>
          <strong class="order-code-badge">${escapeHtml(d.ma_van_don)}</strong>
          <div class="cell-sub">${escapeHtml(dinhDangThoiGian(d.ngay_tao))}</div>
          ${d.so_lan_chinh_sua ? `<span class="tag-warn" title="Đơn đã sửa ${d.so_lan_chinh_sua} lần">Đã sửa</span>` : ""}
        </td>
        <td>
          <div class="dg-noi-nhan">${escapeHtml(d.ten_diem_nhan || "--")}</div>
          <div class="cell-sub">${escapeHtml(d.ten_tuyen || "")}</div>
        </td>
        <td>
          <div class="party-name">${escapeHtml(d.ten_nguoi_gui)}</div>
          <div class="cell-sub">${escapeHtml(d.sdt_nguoi_gui)}</div>
          <div class="party-name dg-nguoi-nhan">→ ${escapeHtml(d.ten_nguoi_nhan)}</div>
          <div class="cell-sub">${escapeHtml(d.sdt_nguoi_nhan)}</div>
        </td>
        <td>
          <div class="goods-name">${escapeHtml(d.ten_loai_hang || "Hàng hóa")}</div>
          ${d.mo_ta_hang ? `<div class="goods-detail">${escapeHtml(d.mo_ta_hang)}</div>` : ""}
          <div class="cell-sub">${escapeHtml(dinhDangKg(d.can_nang_kg))}${soKien(d) > 1 ? ` · <strong>${soKien(d)} kiện</strong>` : ""}</div>
        </td>
        <td class="text-right"><div class="price-tag">${escapeHtml(dinhDangTien(d.gia_cuoc))}</div>${badgeThanhToan(d)}</td>
        <td class="dg-hanh-trinh">${hanhTrinhDonGui(d)}</td>
        <td class="text-center">${nutThaoTacDonGui(d)}</td>
      </tr>`).join("");
  }

  veThanhPhanTrang("phanTrangDonGui", total, offset, SO_DONG_DON_GUI);
}

/** Nút ⋯ + menu các việc phụ của 1 đơn (dùng chung 3 bảng Hàng đến, Hàng chờ lâu, Đơn gửi đi). */
function menuThaoTac(muc) {
  if (!muc.length) return "";
  return `<button type="button" class="btn-action-icon" data-mo-menu aria-haspopup="true" aria-label="Thao tác khác" title="Thao tác khác">⋯</button>
      <div class="dg-menu" role="menu" hidden>${muc.join("")}</div>`;
}

/** Menu dùng position: fixed (khung bảng cuộn ngang sẽ cắt mất menu tuyệt đối) — mở xuống, hết chỗ thì mở lên. */
function datViTriMenu(menu, nut) {
  const r = nut.getBoundingClientRect();
  const cao = menu.offsetHeight, rong = menu.offsetWidth;
  const top = r.bottom + 4 + cao > window.innerHeight ? r.top - 4 - cao : r.bottom + 4;
  menu.style.top = `${Math.max(4, top)}px`;
  menu.style.left = `${Math.max(4, r.right - rong)}px`;
}

function dongMenuThaoTac(ngoaiTru = null) {
  document.querySelectorAll(".dg-menu").forEach(m => { if (m !== ngoaiTru) m.hidden = true; });
}

/** Gắn 1 lần: bấm ⋯ mở / đóng menu, bấm 1 mục hoặc ra ngoài / cuộn / Esc thì đóng. */
function ganMenuThaoTac() {
  document.addEventListener("click", e => {
    const nutMenu = e.target.closest("[data-mo-menu]");
    if (nutMenu) {
      const menu = nutMenu.nextElementSibling;
      dongMenuThaoTac(menu);
      menu.hidden = !menu.hidden;
      if (!menu.hidden) datViTriMenu(menu, nutMenu);
      return;
    }
    if (e.target.closest(".dg-menu button") || !e.target.closest(".dg-menu")) dongMenuThaoTac();
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") dongMenuThaoTac(); });
  window.addEventListener("scroll", () => dongMenuThaoTac(), true);
  window.addEventListener("resize", () => dongMenuThaoTac());
}

/** Bấm 1 dòng (hoặc Enter khi dòng đang chọn) → hộp Chi tiết đơn; bấm vào nút / link / menu thì không. */
function ganMoChiTietTheoDong(tbodyId, tuyChon = {}) {
  const tbody = $(tbodyId);
  tbody.addEventListener("click", e => {
    if (e.target.closest("button, a, .dg-menu")) return;
    const tr = e.target.closest("tr[data-ma]");
    if (tr) moChiTietDon(tr.dataset.ma, tuyChon);
  });
  tbody.addEventListener("keydown", e => {
    if (e.key === "Enter" && e.target.matches("tr[data-ma]")) moChiTietDon(e.target.dataset.ma, tuyChon);
  });
}

/** Xuất mọi đơn khớp bộ lọc hiện tại (không chỉ trang đang xem), tối đa 5000 đơn. */
async function xuatCsvDonGui() {
  const btn = $("btnXuatCsvDonGui");
  btn.disabled = true;
  try {
    const loc = boLocDonGui();
    const BUOC = 100, TOI_DA = 5000;
    const tatCa = [];
    let offset = 0, total = 0;
    do {
      const data = await apiGet(`/gui-hang/don-hang${taoQuery({ ...loc, limit: BUOC, offset })}`);
      tatCa.push(...data.items);
      total = data.total;
      offset += BUOC;
    } while (offset < total && tatCa.length < TOI_DA);
    if (!tatCa.length) {
      showToast("warning", "Không có dữ liệu", "Không có đơn nào để xuất.");
      return;
    }
    xuatCsv(`don-gui-${ngayISO(new Date())}.csv`,
      ["Mã vận đơn", "Ngày tạo", "Người gửi", "SĐT người gửi", "Người nhận", "SĐT người nhận", "Văn phòng nhận", "Tuyến",
        "Loại hàng", "Chi tiết hàng", "Số kiện", "Khối lượng (kg)", "Cước (VNĐ)", "Hình thức", "Trạng thái",
        "Xe", "Lên xe lúc", "Tới nơi lúc", "Giao lúc", "Lý do hủy", "Đã hoàn (VNĐ)"],
      tatCa.map(d => [
        d.ma_van_don, dinhDangThoiGian(d.ngay_tao), d.ten_nguoi_gui, d.sdt_nguoi_gui, d.ten_nguoi_nhan, d.sdt_nguoi_nhan,
        d.ten_diem_nhan || "", d.ten_tuyen || "", d.ten_loai_hang || "", d.mo_ta_hang || "", soKien(d), d.can_nang_kg, d.gia_cuoc,
        laCod(d) ? "Người nhận trả cước" : "Trả trước",
        TRANG_THAI[d.trang_thai]?.ten || d.trang_thai,
        d.bien_so_xe || "",
        d.thoi_gian_len_xe ? dinhDangThoiGian(d.thoi_gian_len_xe) : "",
        d.thoi_gian_den_diem_nhan ? dinhDangThoiGian(d.thoi_gian_den_diem_nhan) : "",
        d.ngay_giao ? dinhDangThoiGian(d.ngay_giao) : "",
        d.ly_do_huy ? LY_DO_HUY[d.ly_do_huy] + (d.ghi_chu_huy ? ` (${d.ghi_chu_huy})` : "") : "",
        d.so_tien_hoan ?? "",
      ]));
    if (total > tatCa.length) {
      showToast("warning", "Đã xuất một phần", `File chứa ${tatCa.length}/${total} đơn đầu tiên — hãy thu hẹp bộ lọc để xuất phần còn lại.`);
    }
  } catch (err) {
    showToast("error", "Không xuất được file", err.message);
  } finally {
    btn.disabled = false;
  }
}

function locLaiDonGui() {
  state.donGui.offset = 0;
  taiDonGui();
}
