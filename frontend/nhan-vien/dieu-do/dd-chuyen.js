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

  function xeHienThi(c) {
    if (c.xe_thuc_te_id) return `<span class="dd-bien">${esc(c.bien_so_xe_thuc_te)}</span><span class="dd-phu">chạy thay ${esc(c.bien_so_xe || "")}</span>`;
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
    if (c.trang_thai === "dang_chay" || c.trang_thai === "gap_su_co") {
      if (c.diem_cuoi) return `<span>${c.dang_di_chuyen ? "Đã rời" : "Đang ở"} ${esc(c.diem_cuoi.ten)} (${gioPhut(c.diem_cuoi.gio_thuc_te)})</span>`;
      return c.gio_xac_nhan_xuat_phat ? `<span>Xuất phát lúc ${gioPhut(c.gio_xac_nhan_xuat_phat)}</span>` : "";
    }
    if (c.trang_thai === "hoan_thanh") return `<span>Hoàn thành ${c.gio_hoan_thanh ? gioPhut(c.gio_hoan_thanh) : ""}</span>`;
    return "<span>Đã hủy</span>";
  }

  // Nút thao tác theo tình trạng (chỉ chuyến chưa xuất phát; sự cố trên đường làm ở đợt sau)
  function hanhDong(c) {
    if (c.trang_thai !== "chua_khoi_hanh") return [];
    const ds = [];
    if (!c.xe_id) ds.push(["gan", "Gán xe", "btn-primary"]);
    else if (c.xe_thuc_te_id) ds.push(["thay", "Đổi xe chạy thay", "nv-btn-secondary"], ["tra", "Trả về xe gốc", "nv-btn-secondary"]);
    else {
      const xeHong = c.van_de.some((v) => v.ma === "xe_hong");
      ds.push(["thay", "Xe hỏng — xe khác chạy thay", xeHong ? "btn-primary" : "nv-btn-secondary"], ["gan", "Đổi xe", "nv-btn-secondary"], ["go", "Gỡ xe", "nv-btn-secondary"]);
    }
    if (c.dang_hoan && (c.xe_id || c.xe_thuc_te_id)) ds.push(["bo_hoan", "Bỏ hoãn", "nv-btn-secondary"]);
    if (!c.dang_hoan) ds.push(["bao_hoan", "Báo hoãn", "nv-btn-secondary"]);
    return ds;
  }
  const htmlNut = (c, ds) => ds.map(([hd, nhan, lop]) => `<button type="button" class="${lop} dd-nut" data-dd-hd="${hd}" data-chuyen="${esc(c.id)}">${esc(nhan)}</button>`).join("");

  function htmlVanDe(c) {
    if (!c.van_de.length) return "";
    return `<ul class="dd-van-de">${c.van_de.map((v) => `<li class="dd-van-de__dong dd-van-de__dong--${v.muc_do}">${esc(v.noi_dung)}</li>`).join("")}</ul>`;
  }

  function htmlPhuXe(c) {
    return c.phu_xe.length ? c.phu_xe.map((p) => `<a class="dd-goi" href="tel:${esc(p.so_dien_thoai)}" title="Gọi phụ xe ${esc(p.ho_ten)}">☎ ${esc(p.ho_ten)}</a>`).join("") : "";
  }

  const cacChuyen = new Map(); // id -> dữ liệu thẻ gần nhất (để nút thao tác tìm lại chuyến)

  function htmlThe(c) {
    cacChuyen.set(String(c.id), c);
    const hd = hanhDong(c);
    return `
      <article class="dd-the dd-the--${c.cot}${c.van_de.some((v) => v.muc_do === "khan") ? " dd-the--khan" : ""}" data-chuyen-id="${esc(c.id)}" tabindex="0">
        <header class="dd-the__dau">
          <span class="dd-gio">${gioNgay(c.gio_khoi_hanh)}</span>
          <span class="dd-chieu dd-chieu--${c.chieu}">${c.chieu === "xuoi" ? "Đi" : "Về"}</span>
          <span class="pill pill--nho ${LOP_TRANG_THAI[c.trang_thai]}">${NHAN_TRANG_THAI[c.trang_thai]}</span>
        </header>
        <div class="dd-the__tuyen"><strong>${esc(c.ten_diem_di)} → ${esc(c.ten_diem_den)}</strong><span class="dd-ma">${esc(c.ma)}</span></div>
        <div class="dd-the__xe">${xeHienThi(c)}</div>
        <div class="dd-the__tinh-hinh">${tinhHinh(c)}</div>
        ${htmlVanDe(c)}
        <footer class="dd-the__chan">
          <span class="dd-phu">${c.so_ve} vé${c.trang_thai === "dang_chay" ? ` · ${c.so_khach_tren_xe} trên xe` : ""}</span>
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

  async function moChiTiet(chuyenId) {
    const h = dungHop();
    const than = h.querySelector("#dd-hop-than");
    than.innerHTML = '<div class="dd-trong">Đang tải...</div>';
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
          <span class="pill pill--nho ${LOP_TRANG_THAI[c.trang_thai]}">${NHAN_TRANG_THAI[c.trang_thai]}</span>
          ${c.dang_hoan ? '<span class="pill pill--nho pill--do">Đang hoãn</span>' : ""}
        </div>
        ${htmlVanDe(c)}
        <dl class="dd-ct__kv">
          <dt>Xe</dt><dd>${xeHienThi(c)}</dd>
          <dt>Phụ xe</dt><dd>${htmlPhuXe(c) || '<span class="dd-phu">—</span>'}</dd>
          <dt>Vé</dt><dd>${c.so_ve} vé còn hiệu lực${c.trang_thai === "dang_chay" ? ` · ${c.so_khach_tren_xe} khách đang trên xe` : ""}</dd>
          <dt>Tình hình</dt><dd>${tinhHinh(c)}</dd>
        </dl>
        <h3 class="dd-ct__muc">Hành trình</h3>
        ${htmlHanhTrinh(c)}
        ${hd.length ? `<div class="dd-ct__nut">${htmlNut(c, hd)}</div>` : ""}
        ${c.trang_thai === "gap_su_co" ? '<p class="dd-phu">Các thao tác xử lý sự cố trên đường (cho chạy tiếp, xe thay giữa đường, hủy phần còn lại) sẽ bổ sung ở đợt sau.</p>' : ""}`;
      ganNut(than);
    } catch (err) {
      than.innerHTML = `<div class="text-error">${esc(err.message)}</div>`;
    }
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
        if (!confirm(`Trả chu trình về xe gốc ${c.bien_so_xe || ""}?`)) return;
        await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(c.chu_trinh_id)}/xe-thay-the`);
        return khiThayDoi(`Đã trả về xe gốc ${c.bien_so_xe || ""}.`);
      }
      if (hd === "go") {
        const qua = phutTu(c.gio_khoi_hanh) > 0;
        if (!confirm(`Gỡ xe ${c.bien_so_xe || ""} khỏi chu trình (cả chuyến đi và chuyến về chưa xuất phát)?` + (qua ? "\nChuyến đã quá giờ sẽ chuyển sang ĐANG HOÃN." : "") + "\nKhách có vé sẽ được báo.")) return;
        await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(c.chu_trinh_id)}/xe`);
        return khiThayDoi("Đã gỡ xe khỏi chu trình.");
      }
      if (hd === "bao_hoan") {
        const lyDo = prompt(`Báo hoãn chuyến ${c.ma}?\nKhách có vé sẽ được báo và có thể hủy vé nhận hoàn 100%.\nLý do (không bắt buộc):`, "");
        if (lyDo === null) return;
        const kq = await apiPost(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/bao-hoan`, { ly_do: lyDo.trim() || null });
        return khiThayDoi(kq.thong_bao);
      }
      if (hd === "bo_hoan") {
        if (!confirm(`Bỏ hoãn chuyến ${c.ma}? Phụ xe sẽ cho xe xuất phát được, khách có vé được báo.`)) return;
        const kq = await apiDelete(`/dieu-do/chuyen/${encodeURIComponent(c.id)}/bao-hoan`);
        return khiThayDoi(kq.thong_bao);
      }
    } catch (err) {
      alert(err.message);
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

  return { htmlThe, moChiTiet, ganNut, gioNgay, khoangPhut, NHAN_TRANG_THAI, LOP_TRANG_THAI, xeHienThi, datKhiThayDoi: (fn) => { khiThayDoi = fn; } };
})();
