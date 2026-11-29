/*
 * Menu chung của phụ xe: nút ☰ ở góc phải thanh trên → mở menu gom TẤT CẢ điều hướng
 * (Chuyến của tôi, Thao tác / Tổng quan chuyến đang xem, Thống kê & chuyến đã chạy) cùng
 * "Hồ sơ" / "Đăng xuất" — thay cho các liên kết rải rác từng trang. "Hồ sơ" mở hộp thoại xem họ tên, SĐT, email, vai trò, ngày tham gia
 * và cho sửa họ tên + SĐT (NGHIEP_VU.md UC-53 — API GET/PUT /auth/toi dùng chung mọi vai trò;
 * email và vai trò không sửa được). Cần nạp SAU /shared/api-client.js và ../shared/auth-check.js.
 * CSS: các lớp .tk-* và .modal-* trong phu-xe.css.
 */
(function () {
  const VAI_TRO = { phu_xe: "Phụ xe" };

  function esc(giaTri) {
    return String(giaTri ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function chuDau(ten) {
    return ((ten || "").trim().split(/\s+/).slice(-1)[0] || "?").charAt(0).toUpperCase();
  }

  function dinhDangNgay(iso) {
    return iso ? window.phuXe.ngay(iso) : "";
  }

  // ---------- Điều hướng: các mục chung + các mục theo chuyến đang xem (có ?chuyen_id=) ----------
  const ICON = {
    chuyen: '<path d="M4 16V8a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v8"/><path d="M3 16h18v2a1 1 0 0 1-1 1h-1M5 19H4a1 1 0 0 1-1-1v-2"/><circle cx="8" cy="16" r="1.2"/><circle cx="16" cy="16" r="1.2"/>',
    thaoTac: '<path d="M9 11l3 3 8-8"/><path d="M20 12v6a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h9"/>',
    tongQuan: '<path d="M8 6h12M8 12h12M8 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    thongKe: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    hanhTrinh: '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="18" r="2"/><path d="M8 6h6a4 4 0 0 1 0 8h-4a4 4 0 0 0 0 8"/>',
    hangHoa: '<path d="M21 8l-9-5-9 5 9 5 9-5Z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
  };

  function veMucDieuHuong() {
    const trang = location.pathname.split("/").pop() || "";
    const chuyenId = new URLSearchParams(location.search).get("chuyen_id");
    const q = chuyenId ? `?chuyen_id=${encodeURIComponent(chuyenId)}` : "";
    // "Thao tác chuyến này" chia 2 phần cùng trang chuyen-dang-chay.html, phân biệt bằng ?phan=
    const phanDangXem = new URLSearchParams(location.search).get("phan") === "hang" ? "hang" : "khach";
    const muc = [
      { file: "chuyen-cua-toi.html", nhan: "Chuyến của tôi", icon: ICON.chuyen },
      chuyenId && {
        nhom: "Thao tác chuyến này", icon: ICON.thaoTac,
        con: [
          { file: "chuyen-dang-chay.html", nhan: "Hành trình chuyến xe", q, phan: "khach", icon: ICON.hanhTrinh },
          { file: "chuyen-dang-chay.html", nhan: "Hàng hóa chuyến này", q: `${q}&phan=hang`, phan: "hang", icon: ICON.hangHoa },
        ],
      },
      chuyenId && { file: "chi-tiet-chuyen.html", nhan: "Tổng quan chuyến này", icon: ICON.tongQuan, q },
      { file: "thong-ke.html", nhan: "Thống kê & chuyến đã chạy", icon: ICON.thongKe },
    ].filter(Boolean);
    const svg = (icon) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icon}</svg>`;
    const lienKet = (m, la_con) => {
      const dang = m.file === trang && (m.phan === undefined || m.phan === phanDangXem);
      return `<a class="tk-menu__muc${la_con ? " tk-menu__muc--con" : ""}${dang ? " tk-menu__muc--dang-chon" : ""}" role="menuitem" href="${m.file}${m.q || ""}"${dang ? ' aria-current="page"' : ""}>
        ${svg(m.icon)}${esc(m.nhan)}
      </a>`;
    };
    return muc
      .map((m) => m.nhom
        ? `<div class="tk-menu__nhom" role="group" aria-label="${esc(m.nhom)}"><div class="tk-menu__nhom-ten">${svg(m.icon)}${esc(m.nhom)}</div>${m.con.map((c) => lienKet(c, true)).join("")}</div>`
        : lienKet(m, false))
      .join("") + '<div class="tk-menu__chia" role="separator"></div>';
  }

  // ---------- Nút ☰ + menu thả xuống ----------
  let hoTenHienTai = localStorage.getItem("ho_ten") || "";

  const khungNut = document.createElement("div");
  khungNut.className = "tk-khung";
  khungNut.innerHTML = `
    <button type="button" class="btn-icon-circle btn-icon-circle--dark tk-avatar" id="tk-avatar"
            aria-haspopup="true" aria-expanded="false" aria-label="Menu" title="Menu">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
    </button>
    <div class="tk-menu" id="tk-menu" role="menu" hidden>
      <div class="tk-menu__ten"><span class="tk-menu__chu" id="tk-menu-chu"></span><span id="tk-menu-ten"></span></div>
      <div class="tk-menu__phu-trach" id="tk-menu-phu-trach" hidden></div>
      ${veMucDieuHuong()}
      <div class="tk-cd" id="tk-cd">
        <button type="button" class="tk-menu__muc tk-cd__nut" id="tk-cd-nut" aria-expanded="false" aria-controls="tk-cd-con">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg>
          Cài đặt <span class="tk-cd__mui" aria-hidden="true">▾</span>
        </button>
        <div class="tk-cd__con" id="tk-cd-con" role="group" aria-label="Cài đặt" hidden>
          <div class="tk-cd__in">
          <button type="button" class="tk-menu__muc tk-menu__muc--con" data-cd="giao-dien" role="menuitem">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>
            Giao diện <span class="tk-menu__gt" id="px-giao-dien-gt"></span>
          </button>
          <button type="button" class="tk-menu__muc tk-menu__muc--con" data-cd="am-bao" role="menuitem">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/></svg>
            Âm báo <span class="tk-menu__gt" id="px-am-bao-gt"></span>
          </button>
          <button type="button" class="tk-menu__muc tk-menu__muc--con" id="tk-ho-so" data-cd="ho-so" role="menuitem">
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="12" cy="7.5" r="4.2"/><path d="M3.8 21c0-4.2 3.6-7 8.2-7s8.2 2.8 8.2 7c0 .6-.4 1-1 1H4.8c-.6 0-1-.4-1-1Z"/></svg>
            Hồ sơ
          </button>
          </div>
        </div>
      </div>
      <button type="button" class="tk-menu__muc tk-menu__muc--dang-xuat" id="tk-dang-xuat" role="menuitem">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/></svg>
        Đăng xuất
      </button>
    </div>`;

  function capNhatTen(ten) {
    hoTenHienTai = ten;
    khungNut.querySelector("#tk-menu-chu").textContent = chuDau(ten);
    khungNut.querySelector("#tk-menu-ten").textContent = ten || "Phụ xe";
  }

  // Gắn vào thanh trên: thay nút "Đăng xuất" cũ (nếu còn), hoặc thêm vào cuối nhóm nút
  let nhomNut = document.querySelector(".topbar-actions");
  if (!nhomNut) {
    nhomNut = document.createElement("div");
    nhomNut.className = "topbar-actions";
    document.querySelector(".topbar").appendChild(nhomNut);
  }
  nhomNut.querySelectorAll('button[onclick="dangXuat()"]').forEach((nut) => nut.remove());
  nhomNut.appendChild(khungNut);
  capNhatTen(hoTenHienTai);

  const nutAvatar = khungNut.querySelector("#tk-avatar");
  const menu = khungNut.querySelector("#tk-menu");

  function moMenu(mo) {
    menu.hidden = !mo;
    nutAvatar.setAttribute("aria-expanded", String(mo));
  }

  nutAvatar.addEventListener("click", (e) => {
    e.stopPropagation();
    moMenu(menu.hidden);
  });
  document.addEventListener("click", (e) => {
    if (!khungNut.contains(e.target)) moMenu(false);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") moMenu(false);
  });
  khungNut.querySelector("#tk-dang-xuat").addEventListener("click", () => dangXuat());
  // ---------- Cài đặt (xổ ra 3 mục: Giao diện · Âm báo · Hồ sơ) ----------
  const nutCaiDat = khungNut.querySelector("#tk-cd-nut");
  const conCaiDat = khungNut.querySelector("#tk-cd-con");
  function xoCaiDat(mo) {
    conCaiDat.hidden = !mo;
    nutCaiDat.setAttribute("aria-expanded", String(mo));
    nutCaiDat.classList.toggle("is-mo", mo);
  }
  nutCaiDat.addEventListener("click", (e) => {
    e.stopPropagation();   // không để click lan ra document làm đóng cả menu
    xoCaiDat(conCaiDat.hidden);
  });

  const TEN_GD = { auto: "Tự động", sang: "Sáng", toi: "Tối" };
  function capNhatGiaTri() {
    const gd = khungNut.querySelector("#px-giao-dien-gt");
    if (gd && window.phuXeGiaoDien) gd.textContent = TEN_GD[window.phuXeGiaoDien.lay()];
    const am = khungNut.querySelector("#px-am-bao-gt");
    if (am && window.phuXe && window.phuXe.amThanh) {
      const c = window.phuXe.amThanh.lay();
      am.textContent = c.bat ? "Bật" : "Tắt";
    }
  }
  window.addEventListener("phuxe:cai-dat-doi", capNhatGiaTri);

  conCaiDat.querySelectorAll("[data-cd]").forEach((nut) =>
    nut.addEventListener("click", () => {
      moMenu(false);
      const cd = window.phuXeCaiDat;
      if (!cd) return;
      ({ "giao-dien": cd.moGiaoDien, "am-bao": cd.moAmThanh, "ho-so": cd.moHoSo })[nut.dataset.cd]();
    })
  );
  // Mở menu → làm mới giá trị hiện bên phải từng mục
  nutAvatar.addEventListener("click", capNhatGiaTri);
  window.phuXeCapNhatTen = capNhatTen;

  // ---------- Mã nhân viên + xe / tuyến đang phụ trách ----------
  // window.phuXeThongTin: Promise { ma, xe: [chuỗi], tuyen: [chuỗi] } dùng chung cho menu ☰, đầu trang "Chuyến của tôi" và hộp tài khoản.
  // Xe / tuyến lấy từ biên chế ĐANG HOẠT ĐỘNG (dòng tạm nghỉ không tính); xe: null = không tải được biên chế.
  window.phuXeTaiThongTin = async function () {
    const [toi, bienChe] = await Promise.all([apiGet("/auth/toi"), apiGet("/phu-xe/bien-che-cua-toi").catch(() => null)]);
    const dangLam = bienChe ? bienChe.bien_che.filter((b) => b.trang_thai === "dang_hoat_dong") : null;
    return {
      toi,
      ma: toi.ma || "",
      xe: dangLam && dangLam.map((b) => b.bien_so + (b.loai === "tam_thoi" ? " (tạm thời)" : "")),
      tuyen: dangLam && [...new Set(dangLam.map((b) => (b.tuyen_id ? `${b.ma_tuyen} · ${b.ten_tuyen}` : "Xe dự phòng")))],
    };
  };
  window.phuXeThongTin = window.phuXeTaiThongTin();
  window.phuXeThongTin
    .then((tt) => {
      const o = khungNut.querySelector("#tk-menu-phu-trach");
      const dong = (nhan, giaTri) => `<div><span>${nhan}</span><b>${esc(giaTri)}</b></div>`;
      o.innerHTML = (tt.ma ? dong("Mã nhân viên", tt.ma) : "")
        + (tt.xe === null ? "" : tt.xe.length ? dong("Xe", tt.xe.join(", ")) + dong("Tuyến", tt.tuyen.join(", ")) : dong("Xe", "Chưa được xếp"));
      o.hidden = !o.innerHTML;
    })
    .catch(() => { /* không tải được thì menu chỉ hiện tên */ });
  capNhatGiaTri();

  // ---------- Chuông thông báo (bên trái nút ☰) ----------
  // Dùng chung API mọi vai trò: GET /thong-bao/cua-toi, PUT /thong-bao/{id}/da-doc, PUT /thong-bao/da-doc-tat-ca.
  // Mỗi trang là 1 lần tải mới nên không giữ WebSocket: hỏi API khi tải trang, mỗi 30 giây, và khi tab hiện lại.
  const CHU_KY_MS = 30000;
  const chuong = document.createElement("div");
  chuong.className = "tk-khung tk-chuong";
  chuong.innerHTML = `
    <button type="button" class="btn-icon-circle btn-icon-circle--dark tk-chuong__nut" id="tk-chuong-nut"
            aria-haspopup="true" aria-expanded="false" aria-label="Thông báo" title="Thông báo">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>
      <span class="tk-chuong__so" id="tk-chuong-so" hidden>0</span>
    </button>
    <div class="tk-chuong__bang" id="tk-chuong-bang" role="dialog" aria-label="Thông báo" hidden>
      <div class="tk-chuong__dau">
        <strong>Thông báo</strong>
        <button type="button" class="tk-chuong__doc-het" id="tk-chuong-doc-het">Đánh dấu đã đọc hết</button>
      </div>
      <div class="tk-chuong__ds" id="tk-chuong-ds"></div>
    </div>`;
  nhomNut.insertBefore(chuong, khungNut);

  const nutChuong = chuong.querySelector("#tk-chuong-nut");
  const soChuong = chuong.querySelector("#tk-chuong-so");
  const bangChuong = chuong.querySelector("#tk-chuong-bang");
  const dsChuong = chuong.querySelector("#tk-chuong-ds");
  let dsThongBao = [];
  let soChuaDoc = 0;

  function tuongDoi(iso) {
    const t = new Date(iso).getTime();
    if (isNaN(t)) return "";
    const giay = Math.max(0, (Date.now() - t) / 1000);
    if (giay < 60) return "Vừa xong";
    if (giay < 3600) return `${Math.floor(giay / 60)} phút trước`;
    if (giay < 86400) return `${Math.floor(giay / 3600)} giờ trước`;
    if (giay < 172800) return "Hôm qua";
    return window.phuXe && window.phuXe.ngay ? window.phuXe.ngay(iso) : new Date(t).toLocaleDateString("vi-VN");
  }

  // Chỉ đi tới trang nội bộ của khu nhân viên
  function duongDanAnToan(d) {
    return typeof d === "string" && d.startsWith("/nhan-vien/") && !d.includes("//") ? d : null;
  }

  function veChuong() {
    soChuong.textContent = soChuaDoc > 99 ? "99+" : String(soChuaDoc);
    soChuong.hidden = soChuaDoc === 0;
    nutChuong.setAttribute("aria-label", soChuaDoc ? `Thông báo, ${soChuaDoc} chưa đọc` : "Thông báo");
    if (bangChuong.hidden) return;
    dsChuong.innerHTML = dsThongBao.length
      ? dsThongBao.map((tb) => `
        <button type="button" class="tk-chuong__muc${tb.da_doc ? "" : " chua-doc"}" data-id="${esc(tb.id)}">
          <span class="tk-chuong__cham" aria-hidden="true"></span>
          <span class="tk-chuong__nd"><span>${esc(tb.noi_dung)}</span><small>${esc(tuongDoi(tb.ngay_tao))}</small></span>
        </button>`).join("")
      : '<div class="tk-chuong__trong">Chưa có thông báo nào.</div>';
  }

  async function taiThongBao() {
    try {
      const d = await apiGet("/thong-bao/cua-toi?limit=30");
      dsThongBao = d.items || [];
      soChuaDoc = d.so_chua_doc || 0;
      veChuong();
    } catch (err) {
      console.error("Không tải được thông báo:", err);
    }
  }

  function moChuong(mo) {
    bangChuong.hidden = !mo;
    nutChuong.setAttribute("aria-expanded", String(mo));
    if (mo) { moMenu(false); veChuong(); taiThongBao(); }
  }

  nutChuong.addEventListener("click", (e) => {
    e.stopPropagation();
    moChuong(bangChuong.hidden);
  });
  nutAvatar.addEventListener("click", () => moChuong(false));
  bangChuong.addEventListener("click", (e) => e.stopPropagation());
  document.addEventListener("click", () => { if (!bangChuong.hidden) moChuong(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !bangChuong.hidden) moChuong(false); });

  dsChuong.addEventListener("click", async (e) => {
    const muc = e.target.closest(".tk-chuong__muc");
    if (!muc) return;
    const tb = dsThongBao.find((x) => x.id === muc.dataset.id);
    if (tb && !tb.da_doc) {
      try { await apiPut(`/thong-bao/${encodeURIComponent(tb.id)}/da-doc`); } catch (_) { /* vẫn cho đi tiếp */ }
    }
    const dich = duongDanAnToan(tb && tb.duong_dan);
    if (dich) { location.href = dich; return; }
    taiThongBao();
  });
  chuong.querySelector("#tk-chuong-doc-het").addEventListener("click", async () => {
    try { await apiPut("/thong-bao/da-doc-tat-ca"); } catch (_) { /* tải lại bên dưới cho thấy trạng thái thật */ }
    taiThongBao();
  });

  taiThongBao();
  setInterval(() => { if (!document.hidden) taiThongBao(); }, CHU_KY_MS);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) taiThongBao(); });
})();
