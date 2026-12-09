/* khieu-nai.js — Khối "Khiếu nại" trong hộp Chi tiết đơn + form lập biên bản (KHIEU_NAI_DON_HANG_GUI.md, đợt 1).
 *
 * Chỉ hiện với đơn đã giao. Nhân viên gửi hàng (văn phòng nhận) lập biên bản khi đã xem ĐỦ video đóng hàng + video mở hàng
 * (trong 72 giờ kể từ lúc giao) VÀ vụ việc đã giải quyết bên ngoài: quản lý đã đồng ý, nhà xe nhận lỗi. Lập là chốt luôn —
 * hoàn 100% cước + đền bù thêm nhập ngay trong form, KHÔNG có bước quản lý xác nhận. Không đủ điều kiện thì chỉ ghi lịch sử.
 * Quản lý chỉ xem. Kế toán chuyển khoản: API ở đợt 1, trang riêng ở đợt 3 — không có nút nào ở đây.
 */

const TEN_LOAI_KHIEU_NAI = { thieu_ben_trong: "Thiếu số lượng bên trong kiện", hu_hong_ben_trong: "Hỏng hàng bên trong" };
const TRANG_THAI_KHIEU_NAI = {
  cho_chi: { ten: "Chờ kế toán chuyển khoản", lop: "chi" },
  hoan_tat: { ten: "Đã chuyển khoản", lop: "xong" },
};
const TEN_HANH_DONG_KHIEU_NAI = {
  khong_du_dieu_kien: "Không đủ điều kiện lập biên bản",
  lap: "Lập biên bản",
  da_chi: "Kế toán đã chuyển khoản",
};

const khieuNai = { don: null, duLieu: null };

/** Gọi từ moChiTietDon: tải và vẽ khối Khiếu nại của đơn. Đơn chưa giao, hoặc người xem không có quyền → ẩn khối. */
async function taiKhieuNai(don) {
  $("ctKhieuNai").hidden = true;
  khieuNai.don = don;
  khieuNai.duLieu = null;
  if (don.trang_thai !== "da_giao") return;
  let dl;
  try {
    dl = await apiGet(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/khieu-nai`);
  } catch (_) {
    return; // không có quyền xem (văn phòng khác...) hoặc lỗi mạng: khối này chỉ là phần phụ, không chặn xem chi tiết
  }
  if ($("ctMaVanDon").textContent !== don.ma_van_don) return; // đã chuyển sang đơn khác
  khieuNai.duLieu = dl;
  // Nhãn trên đầu hộp Chi tiết đổi theo biên bản ("Khiếu nại · chờ hoàn tiền"...) — vừa lập xong là thấy ngay
  don.trang_thai_khieu_nai = dl.bien_ban?.trang_thai || null;
  $("ctTrangThai").innerHTML = badgeDon(don);
  veKhieuNai();
}

function dongKn(nhan, giaTri) {
  return giaTri ? `<div class="ct-dong-tt"><span>${nhan}</span><strong>${escapeHtml(giaTri)}</strong></div>` : "";
}

function veKhieuNai() {
  const { don, duLieu: dl } = khieuNai;
  const bb = dl.bien_ban;
  const khung = $("ctKhieuNai");
  // Quá hạn chỉ hiện cho nhân viên văn phòng nhận (người khiếu nại tới hỏi thì còn giải thích được); quản lý và văn phòng khác không bị nhiễu
  if (!bb && !dl.lich_su.length && !dl.co_the_lap && !laQuaHanKhieuNai(dl)) return;
  khung.hidden = false;

  const tt = bb ? TRANG_THAI_KHIEU_NAI[bb.trang_thai] : null;
  $("knChip").innerHTML = tt ? `<span class="kn-chip kn-chip--${tt.lop}">${escapeHtml(tt.ten)}</span>` : "";

  let html = "";
  if (bb) html += veBienBan(bb);
  else html += veHanKhieuNai(dl);

  if (dl.lich_su.length) {
    html += `<ul class="timeline kn-lich-su">${dl.lich_su.map(m => `
      <li class="timeline__item kn-dong--${m.hanh_dong}">
        <div class="timeline__time">${escapeHtml(dinhDangThoiGian(m.thoi_gian))}</div>
        <div class="timeline__body"><strong>${escapeHtml(TEN_HANH_DONG_KHIEU_NAI[m.hanh_dong] || m.hanh_dong)}${m.ten_nguoi_thuc_hien ? ` — ${escapeHtml(m.ten_nguoi_thuc_hien)}` : ""}</strong>
          ${m.ghi_chu ? `<div class="timeline__note">${escapeHtml(m.ghi_chu)}</div>` : ""}</div>
      </li>`).join("")}</ul>`;
  }
  html += veNutKhieuNai(bb, dl);
  if (bb) html += '<div class="kn-nut kn-nut--in"><button type="button" class="btn-action-sm" data-kn-hanh="in">🖨️ In biên bản</button></div>';
  $("knNoiDung").innerHTML = html;
}

const laQuaHanKhieuNai = dl => !dl.co_the_lap && /quá hạn/i.test(dl.ly_do_khong_the_lap || "");

/** Chưa có biên bản: nói rõ còn hạn tới khi nào / đã quá hạn. */
function veHanKhieuNai(dl) {
  if (!dl.han_khieu_nai_den) return "";
  if (!dl.co_the_lap) {
    return laQuaHanKhieuNai(dl) ? `<div class="kn-han kn-han--het">${escapeHtml(dl.ly_do_khong_the_lap)}</div>` : "";
  }
  return `<div class="kn-han">Còn hạn khiếu nại đến <strong>${escapeHtml(dinhDangThoiGian(dl.han_khieu_nai_den))}</strong></div>`;
}

function veBienBan(bb) {
  return `
    ${dongKn("Số biên bản", bb.so_bien_ban)}
    ${dongKn("Loại", TEN_LOAI_KHIEU_NAI[bb.loai] || bb.loai)}
    <div class="kn-mo-ta">${escapeHtml(bb.mo_ta)}</div>
    <div class="kn-bang-chung"><span class="kn-tick">✔ Video đóng hàng</span><span class="kn-tick">✔ Video mở hàng</span></div>
    ${dongKn("Kênh nhận video", bb.ghi_chu_bang_chung)}
    ${dongKn("Người khiếu nại", `${bb.ten_nguoi_khieu_nai} · ${bb.sdt_nguoi_khieu_nai}${bb.so_giay_to_nguoi_khieu_nai ? ` · CCCD/CMND ${bb.so_giay_to_nguoi_khieu_nai}` : ""}`)}
    ${dongKn("Tài khoản nhận tiền", `${bb.ngan_hang} · ${bb.so_tai_khoan} · ${bb.ten_chu_tai_khoan}`)}
    ${dongKn("Lập bởi", `${bb.ten_nhan_vien_lap || "--"} · ${dinhDangThoiGian(bb.thoi_gian_lap)}`)}
    <div class="kn-tien">
      <div><span>Hoàn 100% cước</span><strong>${escapeHtml(dinhDangTien(bb.tien_hoan_cuoc))}</strong></div>
      <div><span>Đền bù thêm</span><strong>${escapeHtml(dinhDangTien(bb.tien_den_bu))}</strong></div>
      <div class="kn-tien__tong"><span>Tổng chuyển khoản</span><strong>${escapeHtml(dinhDangTien(bb.tong_tien_chi))}</strong></div>
    </div>
    ${bb.ke_toan_chi_id ? dongKn("Kế toán đã chuyển khoản", `${bb.ten_ke_toan_chi || "--"} · ${dinhDangThoiGian(bb.thoi_gian_chi)} · ${bb.ma_giao_dich_chi}`) : ""}`;
}

/** Nút cho nhân viên văn phòng nhận khi đơn chưa có biên bản (quản lý chỉ xem). */
function veNutKhieuNai(bb, dl) {
  if (bb || !dl.co_the_lap) return "";
  return `<div class="kn-nut">
      <button type="button" class="btn-print" data-kn-hanh="lap">Lập biên bản khiếu nại</button>
      <button type="button" class="btn-action-sm" data-kn-hanh="khong-du">Không đủ điều kiện</button>
    </div>`;
}

// ---------------------------------------------------------------- form lập biên bản
function moFormKhieuNai() {
  const don = khieuNai.don;
  $("knFormMaVanDon").textContent = don.ma_van_don;
  $("knFormCuoc").textContent = dinhDangTien(don.gia_cuoc);
  $("formKhieuNai").reset();
  capNhatTongBoiHoan();
  $("knTenNguoi").value = don.ten_nguoi_nhan || "";
  $("knSdtNguoi").value = don.sdt_nguoi_nhan || "";
  $("knLoi").hidden = true;
  capNhatNutLapKhieuNai();
  moModal("modalKhieuNai");
}

/** Tổng chuyển khoản = cước đơn (hoàn 100%) + đền bù thêm đang nhập. */
function capNhatTongBoiHoan() {
  const denBu = Number($("knTienDenBu").value || 0);
  const tong = (Number(khieuNai.don?.gia_cuoc) || 0) + (Number.isFinite(denBu) && denBu > 0 ? denBu : 0);
  $("knFormTong").textContent = dinhDangTien(tong);
}

function capNhatNutLapKhieuNai() {
  const duVideo = $("knVideoDong").checked && $("knVideoMo").checked;
  $("btnLapKhieuNai").disabled = !duVideo;
  $("knCanhBaoVideo").hidden = duVideo;
}

function loiForm(thongDiep) {
  const o = $("knLoi");
  o.textContent = thongDiep;
  o.hidden = false;
}

async function guiLapKhieuNai(e) {
  e.preventDefault();
  const don = khieuNai.don;
  const loai = document.querySelector('input[name="knLoai"]:checked')?.value;
  const du = {
    loai,
    mo_ta: $("knMoTa").value.trim(),
    da_xem_video_dong_hang: $("knVideoDong").checked,
    da_xem_video_mo_hang: $("knVideoMo").checked,
    ghi_chu_bang_chung: $("knGhiChuBangChung").value.trim() || null,
    ten_nguoi_khieu_nai: $("knTenNguoi").value.trim(),
    sdt_nguoi_khieu_nai: $("knSdtNguoi").value.trim(),
    so_giay_to_nguoi_khieu_nai: $("knSoGiayTo").value.trim(),
    ngan_hang: $("knNganHang").value.trim(),
    so_tai_khoan: $("knSoTaiKhoan").value.trim(),
    ten_chu_tai_khoan: $("knTenChuTaiKhoan").value.trim(),
    tien_den_bu: $("knTienDenBu").value.trim() === "" ? null : Number($("knTienDenBu").value),
  };
  if (!loai) return loiForm("Chọn loại khiếu nại.");
  if (du.mo_ta.length < 5) return loiForm("Mô tả cụ thể món nào thiếu hoặc hỏng (ít nhất 5 ký tự).");
  if (!du.da_xem_video_dong_hang || !du.da_xem_video_mo_hang) return loiForm("Phải xem đủ cả video đóng hàng và video mở hàng.");
  if (!du.ten_nguoi_khieu_nai) return loiForm("Nhập tên người đến khiếu nại.");
  if (!/^[0-9]{10,11}$/.test(du.sdt_nguoi_khieu_nai)) return loiForm("Số điện thoại người khiếu nại gồm 10–11 chữ số.");
  if (!/^([0-9]{9}|[0-9]{12})$/.test(du.so_giay_to_nguoi_khieu_nai)) return loiForm("Số CCCD gồm 12 chữ số (hoặc CMND 9 chữ số).");
  if (!du.ngan_hang || !du.ten_chu_tai_khoan) return loiForm("Nhập ngân hàng và tên chủ tài khoản nhận tiền.");
  if (!/^[0-9]{6,20}$/.test(du.so_tai_khoan)) return loiForm("Số tài khoản gồm 6–20 chữ số.");
  if (du.tien_den_bu === null || !Number.isInteger(du.tien_den_bu) || du.tien_den_bu < 0) {
    return loiForm("Nhập số tiền đền bù thêm đã thống nhất với quản lý (số nguyên, nhập 0 nếu không đền bù thêm).");
  }

  const btn = $("btnLapKhieuNai");
  btn.disabled = true;
  try {
    await apiPost(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/khieu-nai`, du);
    dongModal("modalKhieuNai");
    lamMoiTabHienTai(); // danh sách phía sau đổi nhãn đơn sang "Khiếu nại · chờ hoàn tiền"
    showToast("success", "Đã lập biên bản khiếu nại", "Đã chuyển khoản chờ chi cho kế toán. Bấm \"In biên bản\" để các bên ký.");
    taiKhieuNai(don);
  } catch (err) {
    loiForm(err.message);
  } finally {
    capNhatNutLapKhieuNai();
  }
}

// ---------------------------------------------------------------- chưa đủ điều kiện
function moFormKhongDu() {
  $("knKhongDuGhiChu").value = "";
  moModal("modalKhieuNaiKhongDu");
}

async function guiKhongDu(e) {
  e.preventDefault();
  const don = khieuNai.don;
  const btn = $("btnGhiKhongDu");
  btn.disabled = true;
  try {
    await apiPost(`/gui-hang/don-hang/${encodeURIComponent(don.id)}/khieu-nai/khong-du-dieu-kien`, { ghi_chu: $("knKhongDuGhiChu").value.trim() || null });
    dongModal("modalKhieuNaiKhongDu");
    showToast("success", "Đã ghi vào lịch sử đơn", "Không lập biên bản vì không đủ điều kiện.");
    taiKhieuNai(don);
  } catch (err) {
    showToast("error", "Không ghi được", err.message);
  } finally {
    btn.disabled = false;
  }
}

function ganSuKienKhieuNai() {
  $("knNoiDung").addEventListener("click", e => {
    const nut = e.target.closest("[data-kn-hanh]");
    if (!nut) return;
    switch (nut.dataset.knHanh) {
      case "lap": return moFormKhieuNai();
      case "khong-du": return moFormKhongDu();
      case "in": return inBienBanKhieuNai();
    }
  });
  $("formKhieuNai").addEventListener("submit", guiLapKhieuNai);
  ["knVideoDong", "knVideoMo"].forEach(id => $(id).addEventListener("change", capNhatNutLapKhieuNai));
  $("knTienDenBu").addEventListener("input", capNhatTongBoiHoan);
  $("formKhieuNaiKhongDu").addEventListener("submit", guiKhongDu);
}
