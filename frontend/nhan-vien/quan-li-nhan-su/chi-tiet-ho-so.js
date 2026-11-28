/*
 * Hộp "Chi tiết" dùng chung cho trang Hồ sơ nhân sự và trang Tài khoản cán bộ, kèm khung xem ảnh phóng to.
 *
 *   ChiTietHoSo.moHoSo(nhanSuId, { hanhDong })        — hồ sơ tài xế / phụ xe (GET /quan-ly-nhan-su/ho-so/{id}/day-du)
 *   ChiTietHoSo.moTaiKhoan(taiKhoan, { nhanSuId })     — tài khoản cán bộ; phụ xe có hồ sơ thì kèm luôn toàn bộ hồ sơ
 *   ChiTietHoSo.xemAnh(url, tieuDe)                    — ảnh phóng to (Esc / bấm nền để đóng)
 *   hanhDong: [{ nhan, lop?: "btn-primary" | "nv-btn-secondary", chay(hoSo) }] — nút ở chân hộp (VD Sửa, Cho nghỉ việc)
 *
 * Cần api-client.js (apiGet) và chi-tiet-ho-so.css.
 */
const ChiTietHoSo = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const NGUONG_SAP_HET_HAN_NGAY = 30; // khớp NGUONG_CANH_BAO_GIAY_TO_NGAY ở backend/app/config.py
  const NHAN_CHUC_DANH = { tai_xe: "Tài xế", phu_xe: "Phụ xe" };
  const NHAN_VAI_TRO = {
    phu_xe: "Phụ xe", nhan_vien_quay_ve: "Nhân viên quầy vé", nhan_vien_gui_hang: "Nhân viên gửi hàng", dieu_do_vien: "Điều độ viên",
    ke_toan: "Kế toán", quan_ly: "Quản lý", quan_ly_nhan_su: "Quản lý nhân sự",
  };
  const GIAY_TO = [
    { loai: "bang_lai", ten: "Bằng lái xe" },
    { loai: "giay_kham_suc_khoe", ten: "Giấy khám sức khỏe" },
  ];
  const ICON_ANH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="m21 16-5-5-9 8"/></svg>';

  const ngayVN = (iso) => (iso ? String(iso).slice(0, 10).split("-").reverse().join("/") : "—");
  const ngayGioVN = (iso) => (iso ? new Date(iso).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—");
  const pill = (lop, nhan) => `<span class="pill pill--nho ${lop}">${esc(nhan)}</span>`;
  const chuCaiDau = (ten) => (String(ten || "?").trim().split(/\s+/).slice(-1)[0] || "?").charAt(0).toUpperCase();

  function homNay() {
    const d = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh" }));
    d.setHours(0, 0, 0, 0);
    return d;
  }
  function tuoi(iso) {
    if (!iso) return null;
    const [y, m, d] = iso.split("-").map(Number), h = homNay();
    return h.getFullYear() - y - (h.getMonth() + 1 < m || (h.getMonth() + 1 === m && h.getDate() < d) ? 1 : 0);
  }
  function thamNien(iso, den) {
    if (!iso) return "";
    const [y, m, d] = iso.split("-").map(Number);
    const h = den ? new Date(den + "T00:00:00") : homNay();
    let thang = (h.getFullYear() - y) * 12 + h.getMonth() + 1 - m - (h.getDate() < d ? 1 : 0);
    thang = Math.max(0, thang);
    const nam = Math.floor(thang / 12), du = thang % 12;
    return nam ? `${nam} năm${du ? ` ${du} tháng` : ""}` : thang ? `${du} tháng` : "dưới 1 tháng";
  }
  function tinhTrangHan(iso) {
    const con = Math.round((new Date(iso + "T00:00:00") - homNay()) / 86400000);
    if (con < 0) return pill("pill--do", `Hết hạn ${-con} ngày`);
    if (con <= NGUONG_SAP_HET_HAN_NGAY) return pill("pill--gia-thoi-han", con ? `Còn ${con} ngày` : "Hết hạn hôm nay");
    return pill("pill--success", "Còn hạn");
  }

  // ---------- Khung xem ảnh phóng to ----------
  let khungAnh = null;
  function dungKhungAnh() {
    if (khungAnh) return khungAnh;
    khungAnh = document.createElement("div");
    khungAnh.className = "cths-xem-anh";
    khungAnh.hidden = true;
    khungAnh.setAttribute("role", "dialog");
    khungAnh.setAttribute("aria-modal", "true");
    khungAnh.innerHTML = `<button type="button" class="cths-xem-anh__dong" aria-label="Đóng ảnh">×</button>
      <img alt="" /><div class="cths-xem-anh__chan"><span class="cths-xem-anh__ten"></span><a target="_blank" rel="noopener">Mở ảnh gốc ↗</a></div>`;
    document.body.appendChild(khungAnh);
    khungAnh.addEventListener("click", (e) => { if (e.target === khungAnh || e.target.closest(".cths-xem-anh__dong")) dongAnh(); });
    return khungAnh;
  }
  function xemAnh(url, tieuDe = "") {
    if (!url) return;
    const k = dungKhungAnh();
    k.querySelector("img").src = url;
    k.querySelector("img").alt = tieuDe;
    k.querySelector(".cths-xem-anh__ten").textContent = tieuDe;
    k.querySelector("a").href = url;
    k.hidden = false;
    k.querySelector(".cths-xem-anh__dong").focus();
  }
  function dongAnh() {
    if (khungAnh) khungAnh.hidden = true;
  }

  // ---------- Hộp chi tiết ----------
  let hop = null;
  let hanhDongHienTai = [];
  let hoSoHienTai = null;
  function dungHop() {
    if (hop) return hop;
    hop = document.createElement("div");
    hop.className = "nv-modal-overlay";
    hop.hidden = true;
    hop.innerHTML = `
      <div class="nv-modal cths-modal" role="dialog" aria-modal="true" aria-labelledby="cths-tieu-de">
        <div class="nv-modal__header">
          <div>
            <div class="nv-modal__header-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c0-4 3.4-6.5 7.5-6.5s7.5 2.5 7.5 6.5"/></svg></div>
            <h2 id="cths-tieu-de">Chi tiết</h2>
          </div>
          <button type="button" class="cths-dong" aria-label="Đóng">×</button>
        </div>
        <div class="nv-modal__body cths-body" id="cths-than"></div>
      </div>`;
    document.body.appendChild(hop);
    hop.addEventListener("click", (e) => { if (e.target === hop || e.target.closest(".cths-dong")) dong(); });
    // Esc: đóng ảnh phóng to trước, rồi mới tới hộp chi tiết
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      if (khungAnh && !khungAnh.hidden) { e.stopImmediatePropagation(); dongAnh(); return; }
      if (!hop.hidden) dong();
    }, true);
    hop.querySelector("#cths-than").addEventListener("click", (e) => {
      if (e.target.closest(".cths-dong-chan")) return dong();
      const nutAnh = e.target.closest("[data-anh]");
      if (nutAnh) xemAnh(nutAnh.dataset.anh, nutAnh.dataset.tenAnh);
      const nut = e.target.closest("[data-hanh-dong]");
      if (nut) {
        const hd = hanhDongHienTai[Number(nut.dataset.hanhDong)];
        dong();
        hd.chay(hoSoHienTai);
      }
    });
    return hop;
  }
  function dong() {
    if (hop) hop.hidden = true;
    dongAnh();
  }
  function hienThan(tieuDe, html) {
    const h = dungHop();
    h.querySelector("#cths-tieu-de").textContent = tieuDe;
    h.querySelector("#cths-than").innerHTML = html;
    h.querySelector("#cths-than").scrollTop = 0;
    h.hidden = false;
  }

  function htmlDau({ anhUrl, ten, nhan, nhanh }) {
    const anh = anhUrl
      ? `<button type="button" class="cths-phong-to" data-anh="${esc(anhUrl)}" data-ten-anh="${esc("Ảnh chân dung — " + ten)}" aria-label="Phóng to ảnh chân dung"><img class="cths-anh" src="${esc(anhUrl)}" alt="Ảnh ${esc(ten)}" /></button>`
      : `<div class="cths-chu" aria-hidden="true">${esc(chuCaiDau(ten))}</div>`;
    return `<div class="cths-dau">${anh}
        <div>
          <p class="cths-ten">${esc(ten)}</p>
          <div class="cths-nhan">${nhan.join("")}</div>
          <div class="cths-nhanh">${nhanh.filter(Boolean).join("")}</div>
        </div>
      </div>`;
  }

  function htmlGiayTo(hs) {
    return `<section class="cths-muc"><h3>Giấy tờ</h3><div class="cths-giay-to">${GIAY_TO.map((g) => {
      const gt = (hs.giay_to || []).find((x) => x.loai === g.loai);
      if (!gt) {
        const batBuoc = g.loai === "bang_lai" && hs.chuc_danh === "tai_xe";
        return `<div class="cths-gt"><div class="cths-gt__khong-anh">${ICON_ANH}<span>Chưa khai báo</span></div>
          <div class="cths-gt__than"><div class="cths-gt__dau"><strong>${g.ten}</strong>${batBuoc ? pill("pill--do", "Bắt buộc") : ""}</div>
          <span class="cths-trong">Chưa có thông tin${batBuoc ? " — tài xế bắt buộc có bằng lái" : ""}</span></div></div>`;
      }
      const tenAnh = `${g.ten} — ${hs.ho_ten}`;
      const anh = gt.anh_url
        ? `<button type="button" class="cths-gt__anh" data-anh="${esc(gt.anh_url)}" data-ten-anh="${esc(tenAnh)}" aria-label="Phóng to ảnh ${esc(g.ten)}"><img src="${esc(gt.anh_url)}" alt="${esc(tenAnh)}" /></button>`
        : `<div class="cths-gt__khong-anh">${ICON_ANH}<span>Chưa có ảnh</span></div>`;
      return `<div class="cths-gt">${anh}<div class="cths-gt__than">
          <div class="cths-gt__dau"><strong>${g.ten}</strong>${tinhTrangHan(gt.ngay_het_han)}</div>
          <dl class="cths-kv">
            <dt>Số</dt><dd>${gt.so_giay_to ? esc(gt.so_giay_to) : "—"}</dd>
            ${g.loai === "bang_lai" ? `<dt>Hạng</dt><dd>${gt.hang ? esc(gt.hang) : "—"}</dd>` : ""}
            <dt>Ngày cấp</dt><dd>${ngayVN(gt.ngay_cap)}</dd>
            <dt>Hết hạn</dt><dd>${ngayVN(gt.ngay_het_han)}</dd>
          </dl></div></div>`;
    }).join("")}</div></section>`;
  }

  function htmlXe(hs) {
    const ds = hs.bien_che || [];
    const noiDung = ds.length
      ? ds.map((b) => `<div class="cths-xe"><span class="cths-xe__bien">${esc(b.bien_so)}</span>
          ${b.tuyen_id ? pill("pill--nhom-tuyen", `${b.ma_tuyen} · ${b.ten_tuyen}`) : pill("pill--xam", "Xe dự phòng")}
          ${b.ten_loai_xe ? `<span class="cths-phu">${esc(b.ten_loai_xe)}</span>` : ""}
          ${b.loai === "tam_thoi" ? pill("pill--gia-thoi-han", "Tạm thời") : ""}${b.trang_thai === "tam_nghi" ? pill("pill--xam", "Tạm nghỉ") : ""}</div>`).join("")
      : '<span class="cths-trong">Chưa thuộc biên chế xe nào</span>';
    return `<section class="cths-muc"><h3>Xe & tuyến</h3>${noiDung}</section>`;
  }

  function htmlTaiKhoan(tk, hs) {
    if (!tk && hs && hs.chuc_danh === "phu_xe" && !hs.nguoi_dung_id) {
      return '<section class="cths-muc"><h3>Tài khoản đăng nhập</h3><span class="cths-trong">Chưa có tài khoản — tạo ở trang Tài khoản cán bộ</span></section>';
    }
    if (!tk && hs && hs.chuc_danh === "tai_xe") {
      return '<section class="cths-muc"><h3>Tài khoản đăng nhập</h3><span class="cths-trong">Tài xế không có tài khoản đăng nhập</span></section>';
    }
    const email = tk ? tk.email : hs.email;
    const hoatDong = tk ? tk.dang_hoat_dong : hs.tai_khoan_hoat_dong;
    return `<section class="cths-muc"><h3>Tài khoản đăng nhập</h3><dl class="cths-kv">
        <dt>Email</dt><dd>${esc(email || "—")}</dd>
        ${tk ? `<dt>Vai trò</dt><dd>${esc(NHAN_VAI_TRO[tk.vai_tro] || tk.vai_tro)}</dd>` : ""}
        ${tk && tk.ten_van_phong ? `<dt>Văn phòng</dt><dd>${esc(tk.ten_van_phong)}</dd>` : ""}
        <dt>Trạng thái</dt><dd>${hoatDong == null ? "—" : hoatDong ? '<span style="color:#15803d">Đang hoạt động</span>' : '<span class="cths-do">Đã khóa</span>'}</dd>
        ${tk ? `<dt>Ngày tạo</dt><dd>${ngayGioVN(tk.ngay_tao)}</dd>` : ""}
      </dl></section>`;
  }

  function htmlCaNhan(hs) {
    const t = tuoi(hs.ngay_sinh);
    const nghi = hs.trang_thai === "da_nghi_viec";
    return `<section class="cths-muc"><h3>Thông tin cá nhân</h3><dl class="cths-kv">
        <dt>Họ và tên</dt><dd>${esc(hs.ho_ten)}</dd>
        <dt>Số điện thoại</dt><dd><a href="tel:${esc(hs.so_dien_thoai)}">${esc(hs.so_dien_thoai)}</a></dd>
        <dt>Số CCCD</dt><dd>${hs.so_cccd ? esc(hs.so_cccd) : "—"}</dd>
        <dt>Ngày sinh</dt><dd>${ngayVN(hs.ngay_sinh)}${t != null ? ` <span class="cths-phu">· ${t} tuổi</span>` : ""}</dd>
        <dt>Ngày vào làm</dt><dd>${ngayVN(hs.ngay_vao_lam)}${hs.ngay_vao_lam ? ` <span class="cths-phu">· ${thamNien(hs.ngay_vao_lam, nghi ? hs.ngay_nghi_viec : null)}</span>` : ""}</dd>
        ${nghi ? `<dt>Ngày nghỉ việc</dt><dd>${ngayVN(hs.ngay_nghi_viec)}</dd><dt>Lý do nghỉ</dt><dd>${esc(hs.ly_do_nghi_viec || "—")}</dd>` : ""}
      </dl></section>`;
  }

  function htmlChan() {
    return `<div class="cths-chan">${hanhDongHienTai.map((h, i) =>
      `<button type="button" class="${h.lop || "nv-btn-secondary"}" data-hanh-dong="${i}">${esc(h.nhan)}</button>`).join("")}
      <button type="button" class="nv-btn-secondary cths-dong-chan">Đóng</button></div>`;
  }

  function htmlHoSo(hs, tk) {
    const nghi = hs.trang_thai === "da_nghi_viec";
    return htmlDau({
      anhUrl: hs.anh_url, ten: hs.ho_ten,
      nhan: [
        hs.ma ? `<span class="cths-ma">${esc(hs.ma)}</span>` : "",
        pill("pill--khu-vuc", NHAN_CHUC_DANH[hs.chuc_danh] || hs.chuc_danh),
        nghi ? pill("pill--xam", "Đã nghỉ việc") : pill("pill--success", "Đang làm"),
      ],
      nhanh: [
        `<span>☎ <a href="tel:${esc(hs.so_dien_thoai)}">${esc(hs.so_dien_thoai)}</a></span>`,
        hs.ngay_vao_lam ? `<span>Thâm niên <b>${esc(thamNien(hs.ngay_vao_lam, nghi ? hs.ngay_nghi_viec : null))}</b></span>` : "",
        (hs.bien_che || []).find((b) => b.trang_thai === "dang_hoat_dong") ? `<span>Xe <b>${esc(hs.bien_che.find((b) => b.trang_thai === "dang_hoat_dong").bien_so)}</b></span>` : "",
      ],
    }) + `<div class="cths-noi-dung">
        <div class="cths-luoi">${htmlCaNhan(hs)}<div>${htmlXe(hs)}${htmlTaiKhoan(tk, hs)}</div></div>
        ${htmlGiayTo(hs)}
      </div>${htmlChan()}`;
  }

  async function moHoSo(nhanSuId, { hanhDong = [] } = {}) {
    hanhDongHienTai = hanhDong;
    hoSoHienTai = null;
    hienThan("Hồ sơ nhân sự", '<div class="cths-tai">Đang tải hồ sơ...</div>');
    try {
      hoSoHienTai = await apiGet(`/quan-ly-nhan-su/ho-so/${encodeURIComponent(nhanSuId)}/day-du`);
      hienThan("Hồ sơ nhân sự", htmlHoSo(hoSoHienTai, null));
    } catch (err) {
      hienThan("Hồ sơ nhân sự", `<div class="cths-tai text-error">${esc(err.message)}</div>`);
    }
  }

  async function moTaiKhoan(tk, { nhanSuId = null, hanhDong = [] } = {}) {
    hanhDongHienTai = hanhDong;
    hoSoHienTai = tk;
    const tieuDe = "Tài khoản cán bộ";
    const chiTaiKhoan = () => htmlDau({
      anhUrl: null, ten: tk.ho_ten,
      nhan: [
        tk.ma ? `<span class="cths-ma">${esc(tk.ma)}</span>` : "",
        pill("pill--khu-vuc", NHAN_VAI_TRO[tk.vai_tro] || tk.vai_tro),
        tk.dang_hoat_dong ? pill("pill--success", "Đang hoạt động") : pill("pill--xam", "Đã khóa"),
      ],
      nhanh: [
        `<span>☎ <a href="tel:${esc(tk.so_dien_thoai)}">${esc(tk.so_dien_thoai)}</a></span>`,
        `<span>✉ <b>${esc(tk.email)}</b></span>`,
      ],
    }) + `<div class="cths-noi-dung"><div class="cths-luoi">
        <section class="cths-muc"><h3>Thông tin</h3><dl class="cths-kv">
          <dt>Họ và tên</dt><dd>${esc(tk.ho_ten)}</dd>
          <dt>Mã nhân viên</dt><dd>${tk.ma ? esc(tk.ma) : "—"}</dd>
          <dt>Số điện thoại</dt><dd><a href="tel:${esc(tk.so_dien_thoai)}">${esc(tk.so_dien_thoai)}</a></dd>
        </dl></section>
        ${htmlTaiKhoan(tk, null)}
      </div>${tk.vai_tro === "phu_xe" ? '<section class="cths-muc"><h3>Hồ sơ nhân sự</h3><span class="cths-trong">Tài khoản phụ xe này chưa gắn với hồ sơ nào</span></section>' : ""}</div>${htmlChan()}`;

    if (!nhanSuId) {
      hienThan(tieuDe, chiTaiKhoan());
      return;
    }
    hienThan(tieuDe, '<div class="cths-tai">Đang tải hồ sơ...</div>');
    try {
      const hs = await apiGet(`/quan-ly-nhan-su/ho-so/${encodeURIComponent(nhanSuId)}/day-du`);
      hienThan(tieuDe, htmlHoSo(hs, tk));
    } catch (err) {
      hienThan(tieuDe, chiTaiKhoan());
    }
  }

  return { moHoSo, moTaiKhoan, xemAnh, dong };
})();
