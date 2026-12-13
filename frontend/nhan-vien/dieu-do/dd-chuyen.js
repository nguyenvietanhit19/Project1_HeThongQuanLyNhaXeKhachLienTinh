/*
 * Dùng chung cho tab "Điều hành" và "Tra cứu chuyến" của điều độ viên (chốt 29/11/2026):
 *   DdChuyen.htmlThe(c)               — thẻ 1 chuyến (dữ liệu từ GET /dieu-do/dieu-hanh hoặc /dieu-do/tra-cuu)
 *   DdChuyen.moChiTiet(chuyenId)      — hộp chi tiết: vấn đề, xe & phụ xe, hành trình từng điểm (dự kiến / thực tế), nút thao tác
 *   DdChuyen.ganNut(khung)            — gắn sự kiện cho các nút [data-dd-hd] trong khung (thẻ hoặc hộp)
 *   DdChuyen.datKhiThayDoi(fn)        — hàm gọi lại sau mỗi thao tác thành công (trang tự tải lại dữ liệu)
 * Thao tác gọi API /dieu-do/* (gán / đổi / gỡ xe dùng hộp chọn xe GanXeModal của trang Gán xe).
 */
const DdChuyen = (() => {
  const MUI_GIO = "Asia/Ho_Chi_Minh";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pad2 = (n) => String(n).padStart(2, "0");
  let khiThayDoi = () => {};

  function phan(iso) {
    const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: MUI_GIO, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })
      .formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
    return { nam: +p.year, thang: +p.month, ngay: +p.day, gio: +p.hour, phut: +p.minute };
  }
  const gioPhut = (iso) => { const p = phan(iso); return `${pad2(p.gio)}:${pad2(p.phut)}`; };
  const ngayNgan = (iso) => { const p = phan(iso); return `${pad2(p.ngay)}/${pad2(p.thang)}`; };
  const laHomNay = (iso) => ngayNgan(iso) === ngayNgan(new Date().toISOString());
  const gioNgay = (iso) => (laHomNay(iso) ? gioPhut(iso) : `${gioPhut(iso)} ${ngayNgan(iso)}`);
  function khoangPhut(phut) {
    const p = Math.abs(Math.round(phut));
    const gio = Math.floor(p / 60), le = p % 60;
    if (gio >= 24) return `${Math.floor(gio / 24)} ngày${gio % 24 ? ` ${gio % 24} giờ` : ""}`;
    return gio ? `${gio} giờ${le ? ` ${pad2(le)} phút` : ""}` : `${le} phút`;
  }
  const phutTu = (iso) => (Date.now() - new Date(iso).getTime()) / 60000;

  const NHAN_TRANG_THAI = { chua_khoi_hanh: "Chưa xuất phát", dang_chay: "Đang chạy", gap_su_co: "Gặp sự cố", hoan_thanh: "Hoàn thành", da_huy: "Đã hủy" };
  const LOP_TRANG_THAI = { chua_khoi_hanh: "pill--gia-thoi-han", dang_chay: "pill--success", gap_su_co: "pill--do", hoan_thanh: "pill--gia-vinh-vien", da_huy: "pill--xam" };

  // Chuyến đã hủy (sự cố khách quan) mà xe còn đang quay về trả khách / hàng (chốt 07/12/2026)
  const dangQuayVe = (c) => c.trang_thai === "da_huy" && c.quay_ve_tu_luc && !c.quay_ve_xong_luc;
  function nhanTrangThai(c) {
    if (dangQuayVe(c)) return ["Đang quay về", "pill--do"];
    if (c.trang_thai === "gap_su_co" && c.gio_dieu_xe_thay) return ["Chờ xe thay", LOP_TRANG_THAI.gap_su_co];
    return [NHAN_TRANG_THAI[c.trang_thai], LOP_TRANG_THAI[c.trang_thai]];
  }

  // Xe thay thế (xe gốc hỏng) luôn có nhãn cam nổi bật; đang gặp sự cố mà đã điều xe thay thì ghi "đang tới"
  function xeHienThi(c) {
    if (c.xe_thuc_te_id) {
      const dangToi = c.trang_thai === "gap_su_co" && c.gio_dieu_xe_thay;
      return `<span class="dd-xe-thay">🔁 ${dangToi ? "Xe thay đang tới" : "Xe thay thế"}</span><span class="dd-bien">${esc(c.bien_so_xe_thuc_te)}</span><span class="dd-phu">thay xe ${esc(c.bien_so_xe || "")}${dangToi ? ` · điều lúc ${gioPhut(c.gio_dieu_xe_thay)}` : ""}</span>`;
    }
    if (c.xe_id) return `<span class="dd-bien">${esc(c.bien_so_xe)}</span>`;
    return '<span class="dd-chua-xe">Chưa có xe</span>';
  }

  // Dòng tình hình theo trạng thái: còn bao lâu / trễ bao lâu / đang ở đâu / xong lúc nào
  function tinhHinh(c) {
    if (c.trang_thai === "chua_khoi_hanh") {
      const p = phutTu(c.gio_khoi_hanh);
      if (c.dang_hoan) return `<span class="dd-tre">Đang hoãn · quá giờ ${khoangPhut(p)}</span>`;
      return p > 0 ? `<span class="dd-tre">Trễ ${khoangPhut(p)} chưa xuất phát</span>` : `<span>Còn ${khoangPhut(-p)} tới giờ chạy</span>`;
    }
    if (dangQuayVe(c)) {
      return `<span class="dd-tre">Đã hủy lúc ${gioPhut(c.quay_ve_tu_luc)} · xe đang quay về trả khách, hàng</span>`;
    }
    if (c.trang_thai === "dang_chay" || c.trang_thai === "gap_su_co") {
      if (c.diem_cuoi) return `<span>${c.dang_di_chuyen ? "Đã rời" : "Đang ở"} ${esc(c.diem_cuoi.ten)} (${gioPhut(c.diem_cuoi.gio_thuc_te)})</span>`;
      return c.gio_xac_nhan_xuat_phat ? `<span>Xuất phát lúc ${gioPhut(c.gio_xac_nhan_xuat_phat)}</span>` : "";
    }
    if (c.trang_thai === "hoan_thanh") return `<span>Hoàn thành ${c.gio_hoan_thanh ? gioPhut(c.gio_hoan_thanh) : ""}</span>`;
    if (c.huy_truoc_gio_chay_luc) {
      return `<span class="dd-tre">Hủy trước giờ chạy lúc ${gioPhut(c.huy_truoc_gio_chay_luc)}${c.ly_do_huy_truoc_gio_chay ? ` · ${esc(c.ly_do_huy_truoc_gio_chay)}` : ""}</span>`;
    }
    return "<span>Đã hủy</span>";
  }

  // Nút thao tác theo tình trạng: chuyến chưa xuất phát, và chuyến gặp sự cố giữa đường (UC-19, chốt 30/11/2026).
  // Mỗi nút: [mã, nhãn, lớp, (tùy chọn) lý do bị khóa — có thì nút mờ, rê chuột xem lý do]
  function hanhDong(c) {
    if (c.trang_thai === "gap_su_co") {
      const nhaXe = c.loai_su_co === "loi_nha_xe";
      // Đã điều xe thay (đang tới) → không điều thêm; việc chính là cho chạy tiếp khi xe tới. Xe thay hỏng trên đường thì điều xe khác.
      const ds = c.gio_dieu_xe_thay ? [["chay_tiep", "Xe thay đã tới — cho chạy tiếp", "btn-primary"],
        ["xe_thay_hong", "Xe thay hỏng trên đường", "nv-btn-secondary"]] : [
        ["xe_thay_gd", "Điều xe thay thế", nhaXe ? "btn-primary" : "nv-btn-secondary"],
        ["chay_tiep", "Cho chạy tiếp", nhaXe ? "nv-btn-secondary" : "btn-primary"],
      ];
      ds.push(
        ["tinh_hinh", "Cập nhật tình hình", "nv-btn-secondary"],
        ["nguyen_nhan", nhaXe ? "Đổi sang lỗi khách quan" : "Đổi sang lỗi nhà xe", "nv-btn-secondary"],
      );
      if (!nhaXe) ds.push(["huy_quay_ve", "Hủy chuyến, quay về", "nv-btn-secondary dd-nut--nguy"]);
      return ds;
    }
    if (c.trang_thai !== "chua_khoi_hanh") return [];
    const ds = [];
    if (!c.xe_id) ds.push(["gan", "Gán xe", "btn-primary"]);
    else if (c.xe_thuc_te_id) ds.push(["thay", "Đổi xe chạy thay", "nv-btn-secondary"], ["tra", "Trả về xe gốc", "nv-btn-secondary"]);
    else {
      const xeHong = c.van_de.some((v) => ["xe_hong", "phu_xe_bao_hong", "xe_dang_su_co", "xe_quay_ve_sai_diem"].includes(v.ma));
      ds.push(["thay", "Xe hỏng — xe khác chạy thay", xeHong ? "btn-primary" : "nv-btn-secondary"]);
      if (c.bao_xe_hong_luc) ds.push(["xe_on", "Xe vẫn chạy được", "nv-btn-secondary"]);
      ds.push(["gan", "Đổi xe", "nv-btn-secondary"], ["go", "Gỡ xe", "nv-btn-secondary"]);
    }
    // Đang có xe chạy thay mà phụ xe vẫn báo hỏng (hiếm): vẫn cho đóng báo
    if (c.bao_xe_hong_luc && c.xe_thuc_te_id) ds.push(["xe_on", "Xe vẫn chạy được", "nv-btn-secondary"]);
    if (c.dang_hoan && (c.xe_id || c.xe_thuc_te_id)) ds.push(["bo_hoan", "Bỏ hoãn", "nv-btn-secondary"]);
    if (!c.dang_hoan) ds.push(["bao_hoan", "Báo hoãn", "nv-btn-secondary"]);
    ds.push(["huy_truoc", "Hủy chuyến (bất khả kháng)", "nv-btn-secondary dd-nut--nguy"]);
    return ds;
  }
  const htmlNut = (c, ds) => ds.map(([hd, nhan, lop, khoa]) => `<button type="button" class="${lop} dd-nut" data-dd-hd="${hd}" data-chuyen="${esc(c.id)}"${khoa ? ` disabled title="${esc(khoa)}"` : ""}>${esc(nhan)}</button>`).join("");

  function htmlVanDe(c) {
    if (!c.van_de.length) return "";
    return `<ul class="dd-van-de">${c.van_de.map((v) => `<li class="dd-van-de__dong dd-van-de__dong--${v.muc_do}">${esc(v.noi_dung)}</li>`).join("")}</ul>`;
  }

  function htmlPhuXe(c) {
    return c.phu_xe.length ? c.phu_xe.map((p) => `<a class="dd-goi" href="tel:${esc(p.so_dien_thoai)}" title="Gọi phụ xe ${esc(p.ho_ten)}">☎ ${esc(p.ho_ten)}</a>`).join("") : "";
  }

  const NHAN_VAI = { phu_xe: "Phụ xe", dieu_do_vien: "Điều độ viên", quan_ly: "Quản lý" };
  function htmlDienBien(c) {
    const ds = c.dien_bien || [];
    if (!ds.length) return "";
    return `<h3 class="dd-ct__muc">Diễn biến</h3><ol class="dd-dien-bien">${ds.slice().reverse().map((d) => `
        <li class="dd-dien-bien__dong dd-dien-bien__dong--${esc(d.vai_tro || "he_thong")}">
          <span class="dd-dien-bien__gio">${gioNgay(d.thoi_gian)}</span>
          <span>${esc(d.noi_dung)}<small class="dd-phu"> · ${d.nguoi ? `${esc(NHAN_VAI[d.vai_tro] || "")} ${esc(d.nguoi)}` : "Hệ thống"}</small></span>
        </li>`).join("")}</ol>`;
  }

  const cacChuyen = new Map(); // id -> dữ liệu thẻ gần nhất (để nút thao tác tìm lại chuyến)

  function htmlThe(c) {
    cacChuyen.set(String(c.id), c);
    const hd = hanhDong(c);
    return `
      <article class="dd-the dd-the--${c.cot}${c.van_de.some((v) => v.muc_do === "khan") ? " dd-the--khan" : ""}${c.xe_thuc_te_id ? " dd-the--xe-thay" : ""}" data-chuyen-id="${esc(c.id)}" tabindex="0">
        <header class="dd-the__dau">
          <span class="dd-gio">${gioNgay(c.gio_khoi_hanh)}</span>
          <span class="dd-chieu dd-chieu--${c.chieu}">${c.chieu === "xuoi" ? "Đi" : "Về"}</span>
          <span class="pill pill--nho ${nhanTrangThai(c)[1]}">${nhanTrangThai(c)[0]}</span>
        </header>
        <div class="dd-the__tuyen"><strong>${esc(c.ten_diem_di)} → ${esc(c.ten_diem_den)}</strong><span class="dd-ma">${esc(c.ma)}</span></div>
        <div class="dd-the__xe">${xeHienThi(c)}</div>
        <div class="dd-the__tinh-hinh">${tinhHinh(c)}</div>
        ${htmlVanDe(c)}
        <footer class="dd-the__chan">
          <span class="dd-phu">${c.so_ve} vé${c.trang_thai === "dang_chay" || dangQuayVe(c) ? ` · ${c.so_khach_tren_xe} trên xe` : ""}</span>
          ${htmlPhuXe(c)}
        </footer>
        ${hd.length ? `<div class="dd-the__nut">${htmlNut(c, hd.slice(0, 2))}</div>` : ""}
      </article>`;
  }

  // ---------- Hộp chi tiết ----------
  let hop = null;
  function dungHop() {
    if (hop) return hop;
    hop = document.createElement("div");
    hop.className = "nv-modal-overlay";
    hop.hidden = true;
    hop.innerHTML = `<div class="nv-modal dd-hop" role="dialog" aria-modal="true" aria-labelledby="dd-hop-tieu-de">
        <div class="nv-modal__header dd-hop__dau">
          <h2 id="dd-hop-tieu-de">Chi tiết chuyến</h2>
          <button type="button" class="dd-hop__dong" aria-label="Đóng">×</button>
        </div>
        <div class="nv-modal__body" id="dd-hop-than"></div>
      </div>`;
    document.body.appendChild(hop);
    hop.addEventListener("click", (e) => { if (e.target === hop || e.target.closest(".dd-hop__dong")) hop.hidden = true; });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !hop.hidden) hop.hidden = true; });
    return hop;
  }

  function htmlHanhTrinh(c) {
    const daQua = (d) => d.gio_thuc_te;
    return `<ol class="dd-hanh-trinh">${c.diem.map((d, i) => {
      const tre = d.gio_thuc_te ? Math.round((new Date(d.gio_thuc_te) - new Date(d.gio_du_kien)) / 60000) : null;
      return `<li class="dd-ht__diem${daQua(d) ? " dd-ht__diem--qua" : ""}">
          <span class="dd-ht__cham" aria-hidden="true"></span>
          <span class="dd-ht__ten"><strong>${esc(d.ten)}</strong>${d.ten_khu_vuc ? `<small>${esc(d.ten_khu_vuc)}</small>` : ""}</span>
          <span class="dd-ht__gio"><small>Dự kiến</small> ${gioNgay(d.gio_du_kien)}</span>
          <span class="dd-ht__gio">${d.gio_thuc_te ? `<small>${i === 0 ? "Xuất phát" : "Tới"}</small> ${gioNgay(d.gio_thuc_te)}${tre > 5 ? ` <b class="dd-tre">+${khoangPhut(tre)}</b>` : ""}` : '<small class="dd-phu">Chưa tới</small>'}</span>
        </li>`;
    }).join("")}</ol>`;
  }

  let dangMoId = null; // chuyến đang mở trong hộp chi tiết (để làm mới khi có tín hiệu real-time)
  function lamMoiNeuDangMo(chuyenId) {
    if (hop && !hop.hidden && dangMoId && String(dangMoId) === String(chuyenId)) moChiTiet(chuyenId, true);
  }
  // Làm mới hộp chi tiết đang mở (không cần biết chuyến nào) — dùng khi nhận tín hiệu theo tuyến
  function lamMoiHopDangMo() {
    if (hop && !hop.hidden && dangMoId) moChiTiet(dangMoId, true);
  }

  async function moChiTiet(chuyenId, imLang = false) {
    dangMoId = chuyenId;
    const h = dungHop();
    const than = h.querySelector("#dd-hop-than");
    if (!imLang) than.innerHTML = '<div class="dd-trong">Đang tải...</div>';
    h.hidden = false;
    try {
      const c = await apiGet(`/dieu-do/chuyen/${encodeURIComponent(chuyenId)}/hanh-trinh`);
      cacChuyen.set(String(c.id), c);
      h.querySelector("#dd-hop-tieu-de").textContent = `Chuyến ${c.ma}`;
      const hd = hanhDong(c);
      than.innerHTML = `
        <div class="dd-ct__dau">
          <span class="dd-gio dd-gio--lon">${gioNgay(c.gio_khoi_hanh)}</span>
          <div><strong>${esc(c.ten_diem_di)} → ${esc(c.ten_diem_den)}</strong><div class="dd-phu">${esc(c.ma_tuyen)} · ${esc(c.ten_tuyen)} · ${esc(c.ten_loai_xe)}</div></div>
          <span class="pill pill--nho ${nhanTrangThai(c)[1]}">${nhanTrangThai(c)[0]}</span>
          ${c.dang_hoan ? '<span class="pill pill--nho pill--do">Đang hoãn</span>' : ""}
        </div>
        ${htmlVanDe(c)}
        <dl class="dd-ct__kv">
          <dt>Xe</dt><dd>${xeHienThi(c)}</dd>
          <dt>Phụ xe</dt><dd>${htmlPhuXe(c) || '<span class="dd-phu">—</span>'}</dd>
          <dt>Vé</dt><dd>${c.so_ve} vé còn hiệu lực${c.trang_thai === "dang_chay" || dangQuayVe(c) ? ` · ${c.so_khach_tren_xe} khách đang trên xe` : ""}</dd>
          <dt>Tình hình</dt><dd>${tinhHinh(c)}</dd>
        </dl>
        ${htmlDienBien(c)}
        <h3 class="dd-ct__muc">Hành trình</h3>
        ${htmlHanhTrinh(c)}
        ${hd.length ? `<div class="dd-ct__nut">${htmlNut(c, hd)}</div>` : ""}
`;
      ganNut(than);
    } catch (err) {
      than.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
    }
  }

  // ---------- Hộp chọn xe thay giữa đường ----------
  let hopXe = null;
  async function moHopXeThay(c, xeThayHong = false) {
    if (!hopXe) {
      hopXe = document.createElement("div");
      hopXe.className = "nv-modal-overlay";
      hopXe.hidden = true;
      hopXe.innerHTML = `<div class="nv-modal dd-hop" role="dialog" aria-modal="true" aria-labelledby="dd-xt-tieu-de">
          <div class="nv-modal__header dd-hop__dau"><h2 id="dd-xt-tieu-de">Điều xe thay thế</h2><button type="button" class="dd-hop__dong" aria-label="Đóng">×</button></div>
          <div class="nv-modal__body" id="dd-xt-than"></div></div>`;
      document.body.appendChild(hopXe);
      hopXe.addEventListener("click", (e) => { if (e.target === hopXe || e.target.closest(".dd-hop__dong")) hopXe.hidden = true; });
    }
    const than = hopXe.querySelector("#dd-xt-than");
    than.innerHTML = '<div class="dd-trong">Đang tải danh sách xe...</div>';
    hopXe.querySelector("#dd-xt-tieu-de").textContent = xeThayHong ? `Xe thay hỏng trên đường — chuyến ${c.ma}` : `Điều xe thay thế — chuyến ${c.ma}`;
    hopXe.hidden = false;
    let kq;
    try {
      kq = await apiGet(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/xe-thay-giua-duong${xeThayHong ? "?xe_thay_hong=true" : ""}`);
    } catch (err) {
      than.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
      return;
    }
    const NHAN = { khong_hoat_dong: "Đang bảo trì", dang_o_chuyen_khac: "Đang ở chuyến khác", trung_lich: "Trùng lịch", xa_tuyen: "Xa tuyến",
      tuyen_co_dinh: "Xe tuyến khác", khac_loai: "Khác loại xe", thieu_nhan_su: "Thiếu nhân sự" };
    const THU_TU_LOC = ["xa_tuyen", "dang_o_chuyen_khac", "trung_lich", "khong_hoat_dong", "thieu_nhan_su", "khac_loai", "tuyen_co_dinh"];
    const coMa = (x, m) => x.trang_thai.some((t) => t.ma === m);
    const KHOP = {
      tat_ca: () => true,
      dieu_duoc: (x) => x.hop_le,
      khong_dieu_duoc: (x) => !x.hop_le,
      du_phong: (x) => x.xe_du_phong,
    };
    THU_TU_LOC.forEach((m) => { KHOP[m] = (x) => coMa(x, m); });
    const NHAN_LOC = { tat_ca: "Tất cả", dieu_duoc: "Điều được", khong_dieu_duoc: "Không điều được", du_phong: "Xe dự phòng", ...NHAN };
    let loc = "tat_ca", chonId = null;
    const dongXe = (x) => `
      <label class="dd-xt${x.hop_le ? "" : " dd-xt--khoa"}">
        <input type="radio" name="dd-xt" value="${esc(x.xe_id)}"${x.hop_le ? "" : " disabled"}${String(x.xe_id) === String(chonId) ? " checked" : ""} />
        <span class="dd-xt__than">
          <span class="dd-xt__dau"><b class="dd-bien">${esc(x.bien_so)}</b><span class="dd-phu">${esc(x.ten_loai_xe)} · ${x.so_ghe} chỗ${x.xe_du_phong ? " · xe dự phòng" : ""}</span>${x.hop_le ? '<span class="dd-xt__ok">Điều được</span>' : ""}</span>
          ${x.vi_tri ? `<span class="dd-xt__vt">Đang ở: <b>${esc(x.vi_tri.ten_diem)}</b> · ${esc(x.vi_tri.ten_khu_vuc)}${x.vi_tri.dia_chi ? ` · ${esc(x.vi_tri.dia_chi)}` : ""}</span>` : (x.ten_diem_goc ? `<span class="dd-xt__vt">Gốc: ${esc(x.ten_diem_goc)}</span>` : "")}
          ${x.trang_thai.length ? `<span class="dd-xt__nhan">${x.trang_thai.map((t) => `<span class="dd-xt__the ${t.chan ? "dd-xt__the--chan" : "dd-xt__the--canh"}" title="${esc(t.noi_dung)}">${esc(NHAN[t.ma] || t.ma)}</span>`).join("")}</span>
          ${x.trang_thai.map((t) => `<span class="${t.chan ? "dd-xt__chan" : "dd-xt__canh"}">${esc(t.noi_dung)}</span>`).join("")}` : ""}
        </span>
      </label>`;
    const veDs = () => {
      const ds = kq.cac_xe.filter(KHOP[loc]);
      than.querySelector("#dd-xt-ds").innerHTML = ds.length ? ds.map(dongXe).join("") : '<div class="dd-trong">Không có xe nào trong nhóm này.</div>';
      than.querySelector("#dd-xt-loc").innerHTML = Object.keys(NHAN_LOC).map((k) => ({ k, n: kq.cac_xe.filter(KHOP[k]).length }))
        .filter(({ k, n }) => n > 0 || k === "tat_ca" || k === "dieu_duoc")
        .map(({ k, n }) => `<button type="button" class="dd-xt-loc${k === loc ? " is-active" : ""}" data-loc="${k}">${NHAN_LOC[k]} <b>${n}</b></button>`).join("");
      nut.disabled = !than.querySelector('input[name="dd-xt"]:checked');
    };
    than.innerHTML = `
      <p>${xeThayHong ? `Xe thay <b>${esc(kq.xe_hong.bien_so)}</b> đang tới đã gặp sự cố trên đường: xe này sẽ chuyển <b>bảo trì</b>, điều xe khác tới thay.`
        : `Xe <b>${esc(kq.xe_hong.bien_so)}</b> sẽ chuyển <b>bảo trì</b>.`} Khách, hàng gửi và phụ xe chuyển sang xe mới.
        ${kq.chuyen_se_nhan.length ? `Xe mới nhận luôn ${kq.chuyen_se_nhan.length} chuyến sau của xe hỏng: ${kq.chuyen_se_nhan.map((t) => `${esc(t.ma)} (${gioNgay(t.gio_khoi_hanh)})`).join(", ")}.` : ""}</p>
      <div class="dd-xt-loc-hang" id="dd-xt-loc"></div>
      <div class="dd-xt-ds" id="dd-xt-ds"></div>
      <label class="dd-xt-ly-do">Lý do / ghi chú (không bắt buộc)<input class="input-field" id="dd-xt-ly-do" maxlength="200" /></label>
      <div class="text-error" id="dd-xt-loi" hidden></div>
      <div class="dd-ct__nut"><button type="button" class="btn-primary dd-nut" id="dd-xt-chon" disabled>Điều xe này tới thay</button></div>`;
    const nut = than.querySelector("#dd-xt-chon");
    than.onchange = (e) => { if (e.target.name === "dd-xt") chonId = e.target.value; nut.disabled = !than.querySelector('input[name="dd-xt"]:checked'); };
    than.onclick = (e) => { const b = e.target.closest("[data-loc]"); if (b) { loc = b.dataset.loc; veDs(); } };
    veDs();
    nut.addEventListener("click", async () => {
      const id = than.querySelector('input[name="dd-xt"]:checked')?.value;
      const x = kq.cac_xe.find((v) => String(v.xe_id) === id);
      if (!x) return;
      if (!(await HopThoai.xacNhan({ tieuDe: `Điều xe ${x.bien_so} tới thay`, moTa: [xeThayHong
          ? `Xe ${kq.xe_hong.bien_so} hỏng trên đường tới — chuyển bảo trì và điều xe ${x.bien_so} tới thay cho chuyến ${c.ma}?`
          : `Điều xe ${x.bien_so} tới thay xe ${kq.xe_hong.bien_so} cho chuyến ${c.ma}?`],
        canhBao: x.dung_loai ? "" : `Xe ${x.bien_so} KHÁC loại xe của chuyến (${x.ten_loai_xe}, ${x.so_ghe} chỗ): sơ đồ ghế có thể không khớp, phụ xe phải xếp chỗ lại cho khách.`,
        nhanXacNhan: "Điều xe tới thay" }))) return;
      nut.disabled = true;
      try {
        const r = await apiPost(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/xe-thay-giua-duong`, { xe_id: x.xe_id, ly_do: than.querySelector("#dd-xt-ly-do").value.trim() || null, xe_thay_hong: xeThayHong });
        hopXe.hidden = true;
        khiThayDoi(r.thong_bao);
      } catch (err) {
        const loi = than.querySelector("#dd-xt-loi");
        loi.textContent = err.message;
        loi.hidden = false;
        nut.disabled = false;
      }
    });
  }

  // ---------- Thao tác ----------
  async function moHopChonXe(c, cheDo) {
    const ct = await apiGet(`/dieu-do/chu-trinh/${encodeURIComponent(c.chu_trinh_id)}`);
    GanXeModal.mo(ct, { cheDo, khiXong: () => khiThayDoi(cheDo === "thay" ? "Đã cho xe khác chạy thay; khách có vé đã được báo." : "Đã gán xe cho chu trình.") });
  }

  async function lam(hd, c) {
    try {
      if (hd === "gan") return await moHopChonXe(c, "gan");
      if (hd === "thay") return await moHopChonXe(c, "thay");
      if (hd === "tra") {
        if (!(await TraXeGoc.mo(c.chu_trinh_id))) return;
        return khiThayDoi(`Đã trả về xe gốc ${c.bien_so_xe || ""}.`);
      }
      if (hd === "go") {
        const qua = phutTu(c.gio_khoi_hanh) > 0;
        if (!(await HopThoai.xacNhan({ tieuDe: `Gỡ xe ${c.bien_so_xe || ""}`, moTa: ["Gỡ xe khỏi chu trình (cả chuyến đi và chuyến về chưa xuất phát).",
          "Khách có vé sẽ được báo."], canhBao: qua ? "Chuyến đã quá giờ khởi hành sẽ chuyển sang ĐANG HOÃN." : "", nhanXacNhan: "Gỡ xe", nguy: true }))) return;
        await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(c.chu_trinh_id)}/xe`);
        return khiThayDoi("Đã gỡ xe khỏi chu trình.");
      }
      if (hd === "bao_hoan") {
        const kq = await HopThoai.hoi({ tieuDe: `Báo hoãn chuyến ${c.ma}`,
          moTa: ["Phụ xe chưa cho xe xuất phát được cho tới khi bỏ hoãn.", "Khách có vé sẽ được báo và có thể hủy vé nhận hoàn 100%."],
          truong: [{ ten: "ly_do", nhan: "Lý do hoãn", kieu: "textarea", goiY: "VD: xe hỏng, đang chờ xe thay", toiDa: 300 }], nhanXacNhan: "Báo hoãn" });
        if (!kq) return;
        const r = await apiPost(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/bao-hoan`, { ly_do: kq.ly_do || null });
        return khiThayDoi(r.thong_bao);
      }
      if (hd === "xe_on") {
        if (!(await HopThoai.xacNhan({ tieuDe: "Xác nhận xe vẫn chạy được",
          moTa: [`Phụ xe báo xe ${c.bien_so_xe_thuc_te || c.bien_so_xe || ""} hỏng${c.bao_xe_hong_mo_ta ? `: "${c.bao_xe_hong_mo_ta}"` : ""}.`,
            `Xác nhận xe vẫn chạy được? Phụ xe sẽ được báo và xuất phát được${c.dang_hoan ? " sau khi bỏ hoãn" : ""}.`], nhanXacNhan: "Xe chạy được" }))) return;
        const r = await apiDelete(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/bao-xe-hong`);
        return khiThayDoi(r.thong_bao);
      }
      const duong = `/dieu-do/chuyen/${encodeURIComponent(c.id)}`;
      if (hd === "xe_thay_gd") return await moHopXeThay(c, false);
      if (hd === "xe_thay_hong") return await moHopXeThay(c, true);
      if (hd === "chay_tiep") {
        if (!(await HopThoai.xacNhan({ tieuDe: `Cho chuyến ${c.ma} chạy tiếp`, moTa: ["Sự cố đã khắc phục hoặc xe thay đã tới.", "Phụ xe và khách sẽ được báo."],
          nhanXacNhan: "Cho chạy tiếp" }))) return;
        return khiThayDoi((await apiPost(`${duong}/cho-chay-tiep`, {})).thong_bao);
      }
      if (hd === "tinh_hinh") {
        const kq = await HopThoai.hoi({ tieuDe: `Cập nhật tình hình chuyến ${c.ma}`, moTa: ["Nội dung được gửi cho khách trên chuyến và phụ xe."],
          truong: [{ ten: "noi_dung", nhan: "Tình hình", kieu: "textarea", batBuoc: true, goiY: "VD: đang chờ cứu hộ kéo xe, dự kiến 1 tiếng nữa", toiDa: 500 },
            { ten: "gio", nhan: "Dự kiến chạy lại lúc", kieu: "gio" }], nhanXacNhan: "Gửi cập nhật" });
        if (!kq) return;
        let duKien = null;
        if (kq.gio) {
          const [h, m] = kq.gio.split(":").map(Number);
          const d = new Date();
          d.setHours(h, m, 0, 0);
          if (d < new Date()) d.setDate(d.getDate() + 1);
          duKien = d.toISOString();
        }
        return khiThayDoi((await apiPost(`${duong}/tinh-hinh`, { noi_dung: kq.noi_dung, du_kien_chay_lai: duKien })).thong_bao);
      }
      if (hd === "nguyen_nhan") {
        const moi = c.loai_su_co === "loi_nha_xe" ? "loi_khach_quan" : "loi_nha_xe";
        if (!(await HopThoai.xacNhan({ tieuDe: `Đổi nguyên nhân sự cố chuyến ${c.ma}`,
          moTa: [`Đổi sang ${moi === "loi_nha_xe" ? "LỖI NHÀ XE" : "LỖI KHÁCH QUAN"}?`],
          canhBao: moi === "loi_nha_xe" ? "Lỗi nhà xe: xe dừng đủ 2 tiếng thì khách được hủy vé nhận hoàn 100%." : "Lỗi khách quan (bất khả kháng): khách không được hoàn tiền khi tự xuống.",
          nhanXacNhan: "Đổi nguyên nhân" }))) return;
        return khiThayDoi((await apiPut(`${duong}/nguyen-nhan`, { loai_su_co: moi })).thong_bao);
      }
      if (hd === "huy_quay_ve") {
        const kq = await HopThoai.hoi({ tieuDe: `Hủy chuyến ${c.ma} và cho xe quay về`,
          moTa: ["Chỉ khi thật sự không thể đi tiếp (sạt lở, đường bị chặn...).", "• Vé chưa tới nơi được hoàn 100% ngay.",
            "• Xe chạy ngược lộ trình trả khách về đúng điểm đã lên, trả hàng gửi về văn phòng gửi."],
          canhBao: "Không hoàn tác được.",
          truong: [{ ten: "ly_do", nhan: "Lý do không thể đi tiếp", kieu: "textarea", batBuoc: true, goiY: "VD: sạt lở đèo Ô Quy Hồ, đường bị chặn", toiDa: 300 }],
          camKet: "Tôi đã xác nhận chuyến thật sự không thể đi tiếp", nhanXacNhan: "Hủy chuyến, cho quay về", nguy: true });
        if (!kq) return;
        return khiThayDoi((await apiPost(`${duong}/huy-chuyen-quay-ve`, { ly_do: kq.ly_do })).thong_bao);
      }
      if (hd === "huy_truoc") {
        const kq = await HopThoai.hoi({ tieuDe: `Hủy chuyến ${c.ma} (${gioNgay(c.gio_khoi_hanh)}) do bất khả kháng`,
          moTa: ["Chỉ khi chuyến thật sự không thể chạy (thiên tai, sạt lở, đường bị chặn...).",
            "• Vé đã trả tiền được hoàn 100%, vé giữ chỗ bị hủy, khách được báo.",
            "• Hàng đã chất lên xe trả về văn phòng gửi, chờ chuyến sau.",
            "• Các chuyến khác của xe KHÔNG tự hủy theo."],
          canhBao: "Không hoàn tác được.",
          truong: [{ ten: "ly_do", nhan: "Lý do hủy", kieu: "textarea", batBuoc: true, goiY: "VD: sạt lở đèo, đường không đi được", toiDa: 300 }],
          camKet: "Tôi đã xác nhận chuyến thật sự không thể chạy", nhanXacNhan: "Hủy chuyến", nguy: true });
        if (!kq) return;
        return khiThayDoi((await apiPost(`${duong}/huy-truoc-gio-chay`, { ly_do: kq.ly_do })).thong_bao);
      }
      if (hd === "bo_hoan") {
        if (!(await HopThoai.xacNhan({ tieuDe: `Bỏ hoãn chuyến ${c.ma}`, moTa: ["Phụ xe sẽ cho xe xuất phát được, khách có vé được báo."], nhanXacNhan: "Bỏ hoãn" }))) return;
        const r = await apiDelete(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/bao-hoan`);
        return khiThayDoi(r.thong_bao);
      }
    } catch (err) {
      HopThoai.bao(err.message);
    }
  }

  function ganNut(khung) {
    khung.querySelectorAll("[data-dd-hd]").forEach((b) => b.addEventListener("click", (e) => {
      e.stopPropagation(); // nút không mở hộp chi tiết của thẻ
      const c = cacChuyen.get(b.dataset.chuyen);
      if (hop && !hop.hidden) hop.hidden = true;
      if (c) lam(b.dataset.ddHd, c);
    }));
  }

  return { htmlThe, moChiTiet, lamMoiNeuDangMo, lamMoiHopDangMo, ganNut, gioNgay, khoangPhut, NHAN_TRANG_THAI, LOP_TRANG_THAI, xeHienThi, datKhiThayDoi: (fn) => { khiThayDoi = fn; } };
})();
