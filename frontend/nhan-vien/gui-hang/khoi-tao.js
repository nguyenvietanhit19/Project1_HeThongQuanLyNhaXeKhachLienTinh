/* khoi-tao.js — gắn sự kiện và khởi tạo trang (nạp sau cùng). */

function hienThongBaoChuaGanVanPhong() {
  document.querySelector(".nv-content").innerHTML = `
    <div class="nv-card blocking-card">
      <h2 class="card-title">🏢 Tài khoản chưa được gán văn phòng</h2>
      <p>Nhân viên gửi hàng chỉ thao tác tại văn phòng được phân công.
      Vui lòng liên hệ quản lý hoặc quản lý nhân sự để được gán văn phòng phụ trách, sau đó tải lại trang.</p>
    </div>`;
  // Chưa có văn phòng thì các tab đều không dùng được — chỉ giữ khối tài khoản (đăng xuất) ở sidebar.
  document.querySelectorAll("#nv-sidebar .nv-sidebar__nav, #nv-sidebar .nv-sidebar__section-title")
    .forEach(el => { el.style.display = "none"; });
}

async function khoiTaoVanPhong() {
  if (laQuanLyXem()) {
    const select = $("selectVanPhongXem");
    try {
      const ds = (await apiGet("/quan-ly/diem-don-tra")).filter(d => d.loai === "van_phong");
      select.innerHTML = '<option value="">🌐 Toàn hệ thống</option>'
        + ds.map(vp => `<option value="${escapeHtml(vp.id)}">${escapeHtml(vp.ten)}</option>`).join("");
      const daLuu = localStorage.getItem("van_phong_truc_id") || "";
      if (ds.some(vp => vp.id === daLuu)) {
        select.value = daLuu;
        state.vanPhongXemId = daLuu;
      }
    } catch (err) {
      showToast("error", "Không tải được danh sách văn phòng", err.message);
    }
    select.addEventListener("change", () => {
      state.vanPhongXemId = select.value;
      try { localStorage.setItem("van_phong_truc_id", select.value); } catch (_) {}
      theoDoiVanPhongRealtime();
      lamMoiTabHienTai();
    });
    return true;
  }

  const me = await apiGet("/auth/me");
  state.nguoiDungId = me.id;
  if (!me.van_phong_id) {
    hienThongBaoChuaGanVanPhong();
    return false;
  }
  state.vanPhong = await apiGet("/gui-hang/van-phong-cua-toi");
  datText("tenVanPhongHienTai", state.vanPhong.ten);
  datText("tenVanPhongGui", `${state.vanPhong.ten}${state.vanPhong.dia_chi ? ` — ${state.vanPhong.dia_chi}` : ""}`);
  return true;
}

function ganSuKien() {
  // Form tạo đơn
  $("formTaoDon").addEventListener("submit", xuLyGuiFormTaoDon);
  $("loai_hang_id").addEventListener("change", xuLyChonLoaiHang);
  $("goiYMoTaHang").addEventListener("click", chenGoiYMoTaHang);
  $("khu_vuc_den").addEventListener("change", xuLyChonKhuVuc);
  $("diem_nhan_id").addEventListener("change", xuLyChonVanPhongNhan);
  document.querySelectorAll('input[name="phuong_thuc_thanh_toan"]').forEach(r => r.addEventListener("change", capNhatXacNhanThuTruoc));
  $("btnXacNhanTaoDon").addEventListener("click", xacNhanTaoDon);
  ["gui", "nhan"].forEach(vaiTro => {
    const oSdt = $("formTaoDon").elements[CAU_HINH_GOI_Y[vaiTro].sdt];
    oSdt.addEventListener("input", () => henGioGoiYKhach(vaiTro));
    oSdt.addEventListener("change", () => goiYKhach(vaiTro));
  });
  $("btnChuyenSangNhan").addEventListener("click", () => {
    dongModal("modalBienNhan");
    if (donDangIn) hienThiNhanDan(donDangIn);
  });

  // Hàng đến & giao hàng
  $("formTraCuuGiao").addEventListener("submit", xuLyTraCuuGiao);
  $("btnTaiLaiHangDen").addEventListener("click", taiHangDen);
  $("btnTaiLaiHangTon").addEventListener("click", taiHangDen);
  $("btnXuatCsvHangTon").addEventListener("click", xuatCsvHangTon);
  // Ô thống kê: bấm để lọc nhóm đó, bấm lại để bỏ lọc
  $("chipsHangDen").addEventListener("click", e => {
    const o = e.target.closest(".gh-stat");
    if (!o) return;
    state.nhomHangDen = state.nhomHangDen === o.dataset.nhom ? "" : o.dataset.nhom;
    locLaiHangDen();
  });
  $("chipsHangTon").addEventListener("click", e => {
    const o = e.target.closest(".gh-stat");
    if (!o) return;
    state.nhomHangTon = state.nhomHangTon === o.dataset.nhom ? "" : o.dataset.nhom;
    locLaiHangTon();
  });
  let henGioLocHangTon = null;
  $("inputTimHangTon").addEventListener("input", () => {
    clearTimeout(henGioLocHangTon);
    henGioLocHangTon = setTimeout(locLaiHangTon, 150);
  });
  ganMenuThaoTac();
  ganMoChiTietTheoDong("tbodyHangDen");
  ganMoChiTietTheoDong("tbodyHangTon");
  ganMoChiTietTheoDong("tbodyDonGui", { tuDonGui: true });
  let henGioLocHangDen = null;
  // Ô quét/tra cứu dùng chung: gõ thì lọc danh sách, Enter thì tra cứu & mở giao hàng (xuLyTraCuuGiao).
  $("inputTraCuuGiao").addEventListener("input", () => {
    clearTimeout(henGioLocHangDen);
    henGioLocHangDen = setTimeout(locLaiHangDen, 150);
  });
  $("selectThanhToanHangDen").addEventListener("change", locLaiHangDen);
  $("selectBaoNguoiNhanHangDen").addEventListener("change", locLaiHangDen);
  // Đổi ngày: tải lại (đơn đã giao lọc ở server vì lưu toàn bộ, còn lại lọc tại chỗ).
  $("inputTuNgayHangDen").addEventListener("change", taiHangDen);
  $("inputDenNgayHangDen").addEventListener("change", taiHangDen);
  $("btnDatLaiHangDen").addEventListener("click", () => {
    const doiNgay = $("inputTuNgayHangDen").value || $("inputDenNgayHangDen").value;
    $("inputTuNgayHangDen").value = "";
    $("inputDenNgayHangDen").value = "";
    if (doiNgay) taiHangDen();
    $("inputTraCuuGiao").value = "";
    $("selectThanhToanHangDen").value = "";
    $("selectBaoNguoiNhanHangDen").value = "";
    state.nhomHangDen = "";
    locLaiHangDen();
  });
  ganPhanTrang("phanTrangHangDen", offset => {
    state.hangDenOffset = offset;
    renderHangDen();
  });
  $("btnXacNhanGiaoHang").addEventListener("click", xacNhanGiaoHang);
  $("formLienHe").addEventListener("submit", luuKetQuaLienHe);
  $("formSuaLienHe").addEventListener("submit", luuSuaLienHe);
  $("formHuyDon").addEventListener("submit", xacNhanHuyDon);
  $("formHuyDon").addEventListener("change", capNhatGhiChuHuy);
  $("btnTaoLaiDon").addEventListener("click", taoLaiDonTuDonHuy);

  // Đơn gửi đi
  $("btnTaiLaiDonGui").addEventListener("click", taiDonGui);
  $("btnXuatCsvDonGui").addEventListener("click", xuatCsvDonGui);
  $("chipsDonGui").addEventListener("click", e => {
    const o = e.target.closest(".gh-stat");
    if (!o) return;
    state.donGui.trangThai = state.donGui.trangThai === o.dataset.tt ? "" : o.dataset.tt;
    locLaiDonGui();
  });
  $("selectThanhToanDonGui").addEventListener("change", locLaiDonGui);
  $("selectNgayDonGui").addEventListener("change", () => {
    $("khoangNgayDonGui").hidden = $("selectNgayDonGui").value !== "tuy_chon";
    locLaiDonGui();
  });
  $("inputTuNgayDonGui").addEventListener("change", locLaiDonGui);
  $("inputDenNgayDonGui").addEventListener("change", locLaiDonGui);
  $("inputTuKhoaDonGui").addEventListener("input", () => {
    clearTimeout(henGioTimDonGui);
    henGioTimDonGui = setTimeout(locLaiDonGui, 350);
  });
  $("btnDatLaiDonGui").addEventListener("click", () => {
    state.donGui.trangThai = "";
    $("selectThanhToanDonGui").value = "";
    $("selectNgayDonGui").value = "";
    $("inputTuNgayDonGui").value = "";
    $("inputDenNgayDonGui").value = "";
    $("khoangNgayDonGui").hidden = true;
    $("inputTuKhoaDonGui").value = "";
    locLaiDonGui();
  });
  ganPhanTrang("phanTrangDonGui", offset => {
    state.donGui.offset = offset;
    taiDonGui();
  }, SO_DONG_DON_GUI);

  // Thống kê
  // Bộ chọn kỳ thống kê
  $("tkCheDo").addEventListener("click", e => {
    const b = e.target.closest("[data-che-do]");
    if (b && b.dataset.cheDo !== state.ky.cheDo) chonKy(doiCheDoKy(b.dataset.cheDo));
  });
  $("tkLui").addEventListener("click", () => chonKy(dichKy(state.ky, -1)));
  $("tkToi").addEventListener("click", () => { if (!kyChuaHomNay(state.ky)) chonKy(dichKy(state.ky, 1)); });
  $("tkHienTai").addEventListener("click", () => chonKy(kyHienTai()));
  ["tkTuNgay", "tkDenNgay"].forEach(id => $(id).addEventListener("change", () => {
    const tu = $("tkTuNgay").value, den = $("tkDenNgay").value;
    if (!tu || !den) return;
    if (tu > den) {
      showToast("warning", "Khoảng ngày không hợp lệ", "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.");
      return;
    }
    if (soNgayGiua(tu, den) >= SO_NGAY_THONG_KE_TOI_DA) {
      showToast("warning", "Khoảng ngày không hợp lệ", "Khoảng thống kê tối đa 1 năm.");
      return;
    }
    chonKy(taoKy("tuy_chon", tu, den));
  }));
  $("btnXuatExcelThongKe").addEventListener("click", xuatExcelThongKe);
  $("btnInBaoCaoThongKe").addEventListener("click", inBaoCaoThongKe);
  $("btnXuatCsvDoiSoat").addEventListener("click", xuatCsvDoiSoat);
  $("tkLucNay").addEventListener("click", e => {
    const o = e.target.closest("[data-den]");
    if (!o) return;
    e.preventDefault();
    moDanhSachTuThongKe(o.dataset.den);
  });
  $("btnInDoiSoat").addEventListener("click", () => inPhanTu($("tkKhoiDoiSoat")));

  // Nút trong các dòng bảng/modal (event delegation)
  document.addEventListener("click", e => {
    const btnDong = e.target.closest("[data-dong]");
    if (btnDong) {
      dongModal(btnDong.dataset.dong);
      return;
    }
    const btnIn = e.target.closest("[data-in]");
    if (btnIn) {
      inPhanTu($(btnIn.dataset.in).querySelector(".print-area"));
      return;
    }
    const btn = e.target.closest("[data-hanh-dong]");
    if (!btn) return;
    const id = btn.dataset.id;
    switch (btn.dataset.hanhDong) {
      case "giao-tu-sdt": {
        const don = state.ketQuaSdt.find(d => d.ma_van_don === btn.dataset.ma);
        dongModal("modalKetQuaSdt");
        if (don) moModalGiaoHang(don);
        break;
      }
      case "sua-lien-he": {
        const don = timDonDeSua(id);
        if (don && coTheSuaDon(don)) moModalSuaLienHe(don);
        break;
      }
      case "huy-don": {
        const don = state.donGui.items.find(d => String(d.id) === id);
        if (don && coTheHuyDon(don)) moModalHuyDon(don);
        break;
      }
      case "xem-chi-tiet":
        moChiTietDon(btn.dataset.ma, { tuDonGui: !!btn.closest("#tbodyDonGui") });
        break;
      case "in-phieu-hoan": {
        const don = state.donGui.items.find(d => String(d.id) === id);
        if (don) hienThiPhieuHuy(don);
        break;
      }
      case "in-bien-nhan": {
        const don = state.donGui.items.find(d => String(d.id) === id);
        if (don) hienThiBienNhan(don);
        break;
      }
      case "in-nhan": {
        const don = state.donGui.items.find(d => String(d.id) === id);
        if (don) hienThiNhanDan(don);
        break;
      }
    }
  });
}

// Real-time (12/12/2026): đơn của văn phòng đang xem đổi (hàng vừa dỡ xuống, vừa giao, đơn mới, chuyến bị hủy trả hàng về...) → tải lại
// tab danh sách đang mở. Quản lý xem "toàn hệ thống" thì không theo dõi (quá rộng — vẫn có tải lại khi có thông báo / bấm Tải lại).
// Đang mở hộp (giao hàng, liên hệ, chi tiết đơn, khiếu nại...) thì đợi đóng hộp rồi mới tải.
function theoDoiVanPhongRealtime() {
  if (typeof ThoiGianThuc === "undefined") return;
  const vp = laQuanLyXem() ? state.vanPhongXemId : state.vanPhong?.id;
  if (!vp) return ThoiGianThuc.boTheoDoi("gui-hang");
  ThoiGianThuc.theoDoi("gui-hang", [`van_phong:${vp}`], () => {
    if (["hang-den", "hang-ton", "don-gui"].includes(state.tab)) lamMoiTabHienTai();
  }, { ban: () => Boolean(document.querySelector(".modal-overlay.active")) });
}

async function khoiTaoTrang() {
  if (!nguoiDungHienTai) return;
  renderTopbar();
  renderSidebar($("nv-sidebar"), null);
  khoiTaoChuong();

  try {
    if (!(await khoiTaoVanPhong())) return;
  } catch (err) {
    showToast("error", "Không tải được thông tin văn phòng", err.message);
    return;
  }

  ganSuKien();
  ganSuKienKhieuNai();
  theoDoiVanPhongRealtime();
  khoiTaoPhimTat();
  khoiTaoBoChonKy();
  capNhatXacNhanThuTruoc();

  if (!laQuanLyXem()) {
    await Promise.all([taiLoaiHang(), taiDiemNhanKhaDung()]);
  }

  let tab = tabMacDinh();
  try {
    const daLuu = localStorage.getItem("nhan_vien_gui_hang_active_tab");
    if (TAB_HOP_LE.includes(daLuu)) tab = daLuu;
  } catch (_) {}
  chuyenTab(tab);

  if (!laQuanLyXem()) khoiPhucDonChoTao();

  // Bấm thông báo ở trang khác (VD quản lý nhận tin biên bản khiếu nại chờ xác nhận) mở thẳng đơn: ?don=<mã vận đơn>
  const maTuDiaChi = new URLSearchParams(location.search).get("don");
  if (maTuDiaChi) {
    history.replaceState(null, "", location.pathname);
    moChiTietDon(layMaVanDonTuChuoi(maTuDiaChi));
  }
}

window.chuyenTab = chuyenTab;
window.lamMoiTabHienTai = lamMoiTabHienTai;
window.moChiTietDon = moChiTietDon;

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", khoiTaoTrang);
} else {
  khoiTaoTrang();
}
