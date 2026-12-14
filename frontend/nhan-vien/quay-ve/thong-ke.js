/*
 * Trang Thống kê của nhân viên quầy vé (chốt 08/12/2026, thay trang Tổng quan + Thống kê cũ) — 3 tab, mỗi tab 1 lần gọi
 * GET /quay-ve/thong-ke/{tab}. Thanh lọc: kỳ (Ngày / Tuần / Tháng / Tùy chọn, ◀ ▶) + phạm vi (Cả văn phòng / Của tôi).
 * Số chính so với kỳ trước cùng loại (kỳ đang dở so với cùng số ngày đã qua). Tiền quầy theo NGÀY THU + VĂN PHÒNG THU,
 * bán vé theo NGÀY ĐẶT — xem backend/app/repositories/thong_ke_quay_repository.py.
 * Dùng lại biểu đồ (thong-ke-bieu-do.js) và giao diện (thong-ke.css) của trang thống kê quản lý.
 */
(() => {
  const MUI_GIO = "Asia/Ho_Chi_Minh";
  const MAU = { s1: "#2a78d6", s2: "#eb6834", s3: "#1baf7a", s4: "#eda100", xam: "#b9b7c4", nguy: "#d03b3b" };
  const esc = BD.esc;
  const TAB = [
    { khoa: "tong-quan", ten: "Tổng quan" },
    { khoa: "thu-tien", ten: "Thu tiền & đối soát" },
    { khoa: "ban-ve", ten: "Bán vé" },
  ];
  const KIEU_KY = [
    { khoa: "ngay", ten: "Ngày" }, { khoa: "tuan", ten: "Tuần" }, { khoa: "thang", ten: "Tháng" }, { khoa: "tuy_chon", ten: "Tùy chọn" },
  ];
  const PHAM_VI = [{ khoa: "van_phong", ten: "Cả văn phòng" }, { khoa: "cua_toi", ten: "Của tôi" }];
  const TEN_THU = ["", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"];
  const TEN_KENH = { tai_quay: "Tại quầy", hotline: "Hotline", online: "Online" };
  const TEN_PT = { tien_mat: "Tiền mặt", chuyen_khoan: "Chuyển khoản" };
  const PHUT_GAP = 120; // lượt chờ thu đón trong 2 giờ tới = cần gọi khách ngay

  // ---------------------------------------------------------------- định dạng
  const so = (n) => Number(n || 0).toLocaleString("vi-VN");
  const tien = (n) => `${so(Math.round(Number(n) || 0))} đ`;
  function rutGon(n) {
    const v = Number(n) || 0, a = Math.abs(v), dau = v < 0 ? "−" : "";
    if (a >= 1e9) return `${dau}${(a / 1e9).toFixed(1).replace(/\.0$/, "").replace(".", ",")} tỷ`;
    if (a >= 1e6) return `${dau}${(a / 1e6).toFixed(1).replace(/\.0$/, "").replace(".", ",")} tr`;
    if (a >= 1e3) return `${dau}${Math.round(a / 1e3)}k`;
    return `${dau}${a}`;
  }
  const tyLe = (a, b) => (b ? a / b : null);
  const phanTram = (t) => (t == null ? "—" : `${(Math.round(t * 1000) / 10).toLocaleString("vi-VN")}%`);
  const pad2 = (n) => String(n).padStart(2, "0");
  const isoTu = (d) => `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`;
  const dateTu = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d)); };
  const congNgay = (iso, n) => { const d = dateTu(iso); d.setUTCDate(d.getUTCDate() + n); return isoTu(d); };
  const soNgayGiua = (a, b) => Math.round((dateTu(b) - dateTu(a)) / 86400000);
  const ddmm = (iso) => { const [, m, d] = iso.split("-"); return `${d}/${m}`; };
  const ddmmyyyy = (iso) => { const [y, m, d] = iso.split("-"); return `${d}/${m}/${y}`; };
  function homNay() {
    const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: MUI_GIO, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" })
      .formatToParts(new Date()).map((x) => [x.type, x.value]));
    return { ngay: `${p.year}-${p.month}-${p.day}`, gio: Number(p.hour) };
  }
  const gio = (iso) => (iso ? new Date(iso).toLocaleTimeString("vi-VN", { timeZone: MUI_GIO, hour: "2-digit", minute: "2-digit" }) : "—");
  const ngayGio = (iso) => (iso ? new Date(iso).toLocaleString("vi-VN", { timeZone: MUI_GIO, hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" }) : "—");
  const ngayCuaIso = (iso) => new Intl.DateTimeFormat("en-CA", { timeZone: MUI_GIO, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(iso));
  function gioDon(iso) {
    const khac = ngayCuaIso(iso) !== homNay().ngay;
    return `${gio(iso)}${khac ? ` · ${ddmm(ngayCuaIso(iso))}` : ""}`;
  }
  function conLai(iso) {
    const phut = Math.round((new Date(iso) - Date.now()) / 60000);
    if (phut < 0) return { chu: `quá ${khoangPhut(-phut)}`, muc: "nguy" };
    return { chu: `còn ${khoangPhut(phut)}`, muc: phut <= PHUT_GAP ? "canh" : "trung" };
  }
  const khoangPhut = (p) => (p >= 60 ? `${Math.floor(p / 60)} giờ${p % 60 ? ` ${p % 60} phút` : ""}` : `${p} phút`);
  const tenTuyen = (ten, chieu) => {
    const diem = String(ten || "").split(/\s+-\s+/).filter(Boolean);
    if (diem.length < 2) return ten || "—";
    return (chieu === "nguoc" ? diem.reverse() : diem).join(" → ");
  };
  const linkTraCuu = (q) => `/nhan-vien/quay-ve/tra-cuu-ve.html?${new URLSearchParams(q)}`;

  // ---------------------------------------------------------------- kỳ
  function tinhKy(kieu, moc) {
    const d = dateTu(moc);
    if (kieu === "ngay") return { tu: moc, den: moc, nhan: `${TEN_THU[d.getUTCDay() || 7]}, ${ddmmyyyy(moc)}` };
    if (kieu === "tuan") {
      const tu = congNgay(moc, -((d.getUTCDay() || 7) - 1));
      const den = congNgay(tu, 6);
      return { tu, den, nhan: `Tuần ${ddmm(tu)} – ${ddmmyyyy(den)}` };
    }
    const y = d.getUTCFullYear(), m = d.getUTCMonth();
    return { tu: isoTu(new Date(Date.UTC(y, m, 1))), den: isoTu(new Date(Date.UTC(y, m + 1, 0))), nhan: `Tháng ${m + 1}/${y}` };
  }
  function dichMoc(kieu, moc, buoc) {
    if (kieu === "ngay") return congNgay(moc, buoc);
    if (kieu === "tuan") return congNgay(moc, 7 * buoc);
    const d = dateTu(moc);
    return isoTu(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + buoc, 1)));
  }

  // ---------------------------------------------------------------- trạng thái (nhớ trong phiên)
  const KHOA_LUU = "qv_thong_ke";
  let daLuu = {};
  try { daLuu = JSON.parse(sessionStorage.getItem(KHOA_LUU) || "{}") || {}; } catch (_) { daLuu = {}; }
  const tt = {
    tab: TAB.some((t) => t.khoa === daLuu.tab) ? daLuu.tab : "tong-quan",
    kieu: KIEU_KY.some((k) => k.khoa === daLuu.kieu) ? daLuu.kieu : "ngay",
    moc: /^\d{4}-\d{2}-\d{2}$/.test(daLuu.moc || "") ? daLuu.moc : homNay().ngay,
    tuTuyChon: daLuu.tuTuyChon || congNgay(homNay().ngay, -6),
    denTuyChon: daLuu.denTuyChon || homNay().ngay,
    phamVi: PHAM_VI.some((p) => p.khoa === daLuu.phamVi) ? daLuu.phamVi : "van_phong",
    trangKhoanThu: 1,
  };
  const luu = () => {
    try { sessionStorage.setItem(KHOA_LUU, JSON.stringify({ tab: tt.tab, kieu: tt.kieu, moc: tt.moc, tuTuyChon: tt.tuTuyChon, denTuyChon: tt.denTuyChon, phamVi: tt.phamVi })); } catch (_) { /* bỏ qua */ }
  };
  let duLieu = null;
  let BANG = [];
  let lanTai = 0;

  function kyDangXem() {
    if (tt.kieu === "tuy_chon") {
      const tu = tt.tuTuyChon <= tt.denTuyChon ? tt.tuTuyChon : tt.denTuyChon;
      const den = tt.tuTuyChon <= tt.denTuyChon ? tt.denTuyChon : tt.tuTuyChon;
      return { tu, den, nhan: `${ddmmyyyy(tu)} – ${ddmmyyyy(den)}`, soSanh: null };
    }
    const ky = tinhKy(tt.kieu, tt.moc);
    const truoc = tinhKy(tt.kieu, dichMoc(tt.kieu, tt.moc, -1));
    const hn = homNay().ngay;
    let denTruoc = truoc.den;
    if (ky.tu <= hn && hn <= ky.den) {
      const daQua = congNgay(truoc.tu, soNgayGiua(ky.tu, hn));
      if (daQua < denTruoc) denTruoc = daQua;
    }
    return { ...ky, soSanh: { tu: truoc.tu, den: denTruoc } };
  }

  // ---------------------------------------------------------------- khối giao diện
  /** Dấu "?" (cùng kiểu trang thống kê quản lý): rê chuột / Tab tới để đọc cách tính. CSS .tkq-hoi ở quan-ly/thong-ke.css. */
  const nutGiaiThich = (chu) => (chu ? `<span class="tkq-hoi" tabindex="0" role="note" aria-label="${esc(chu)}" data-tip="${esc(chu)}">?</span>` : "");
  function theSo({ nhan, gt, cu, hienThi, tot = "tang", phu = "", laTyLe = false, nhanCu, lop = "", hoi = "" }) {
    let delta = "";
    if (cu !== undefined && cu !== null && gt !== null && gt !== undefined) {
      const ky = duLieu?.ky;
      const tip = `Kỳ so sánh ${ky ? `${ddmm(ky.so_sanh_tu)} – ${ddmmyyyy(ky.so_sanh_den)}` : ""}: ${nhanCu ?? hienThi(cu)}`;
      let chu = "", huong = 0;
      if (laTyLe) {
        const chenh = Math.round((gt - cu) * 1000) / 10;
        huong = Math.sign(chenh);
        chu = chenh === 0 ? "0 điểm %" : `${Math.abs(chenh).toLocaleString("vi-VN")} điểm %`;
      } else if (!cu) {
        huong = gt ? 1 : 0;
        chu = gt ? "mới phát sinh" : "không đổi";
      } else {
        const p = Math.round(((gt - cu) / Math.abs(cu)) * 1000) / 10;
        huong = Math.sign(p);
        chu = `${Math.abs(p).toLocaleString("vi-VN")}%`;
      }
      const danhGia = !tot || huong === 0 ? "trung" : (huong > 0) === (tot === "tang") ? "tot" : "xau";
      delta = `<span class="tkq-the__delta tkq-the__delta--${danhGia}" title="${esc(tip)}">${huong > 0 ? "▲" : huong < 0 ? "▼" : "■"} ${esc(chu)}</span>`;
    }
    return `<div class="tkq-the ${lop}">
        <span class="tkq-the__nhan">${esc(nhan)}${nutGiaiThich(hoi)}</span>
        <strong class="tkq-the__so">${gt === null || gt === undefined ? "—" : esc(hienThi(gt))}</strong>
        <span class="tkq-the__duoi">${delta}${phu ? `<small>${esc(phu)}</small>` : ""}</span>
      </div>`;
  }
  const khoi = (tieuDe, noiDung, { rong = false, id = "", phai = "", hoi = "" } = {}) => `<section class="tkq-khoi${rong ? " tkq-khoi--rong" : ""}"${id ? ` id="${id}"` : ""}>
      <header class="tkq-khoi__dau"><h2>${esc(tieuDe)}${nutGiaiThich(hoi)}</h2>${phai}</header>${noiDung}</section>`;
  const chip = (nhan, muc) => `<span class="tkq-trang-thai tkq-trang-thai--${muc}"><i>${{ nguy: "!", canh: "!", tot: "✓" }[muc] || "•"}</i>${esc(nhan)}</span>`;

  /** Bảng + đăng ký xuất Excel. cot: [{ten, k | fn(r), kieu: chu|so|tien|pt|gio, html?(r)}] */
  function bang(ten, cot, dong, { tong = null, trong = "Không có dữ liệu", xuat = true } = {}) {
    const lay = (c, r) => (c.fn ? c.fn(r) : r[c.k]);
    if (xuat) BANG.push({ ten, cot, dong, tong, lay });
    if (!dong.length) return `<div class="tkq-trong">${esc(trong)}</div>`;
    const oHtml = (c, r) => {
      if (c.html) return c.html(r);
      const v = lay(c, r);
      if (c.kieu === "tien") return esc(tien(v));
      if (c.kieu === "so") return esc(so(v));
      if (c.kieu === "pt") return esc(phanTram(v));
      if (c.kieu === "gio") return esc(ngayGio(v));
      return esc(v ?? "—");
    };
    const laSo = (c) => ["tien", "so", "pt"].includes(c.kieu);
    return `<div class="tkq-bang-cuon"><table class="tkq-bang">
        <thead><tr>${cot.map((c) => `<th class="${laSo(c) ? "so" : ""}">${esc(c.ten)}</th>`).join("")}</tr></thead>
        <tbody>${dong.map((r) => `<tr>${cot.map((c) => `<td class="${laSo(c) ? "so" : ""}">${oHtml(c, r)}</td>`).join("")}</tr>`).join("")}</tbody>
        ${tong ? `<tfoot><tr>${cot.map((c, i) => `<td class="${laSo(c) ? "so" : ""}">${i === 0 ? "Tổng" : tong[c.k] === undefined ? "" : oHtml(c, tong)}</td>`).join("")}</tr></tfoot>` : ""}
      </table></div>`;
  }
  const tongCot = (dong, khoa) => Object.fromEntries(khoa.map((k) => [k, dong.reduce((s, r) => s + (Number(r[k]) || 0), 0)]));

  // nhãn mốc biểu đồ
  function nhanMoc(moc, dv) {
    const [ngay, g] = String(moc).split("T");
    const [, m, d] = ngay.split("-");
    if (dv === "gio") return `${Number(g.slice(0, 2))}h`;
    if (dv === "thang") return `T${Number(m)}`;
    return `${d}/${m}`;
  }
  function nhanMocDayDu(moc, dv) {
    const [ngay, g] = String(moc).split("T");
    const [y, m, d] = ngay.split("-");
    if (dv === "gio") return `${Number(g.slice(0, 2))}h ${d}/${m}/${y}`;
    if (dv === "thang") return `Tháng ${Number(m)}/${y}`;
    return `${TEN_THU[dateTu(ngay).getUTCDay() || 7]}, ${d}/${m}/${y}`;
  }
  function soMocDaQua(chuoi, dv) {
    const { ngay, gio: g } = homNay();
    return chuoi.filter((r) => {
      const [d, h] = String(r.moc).split("T");
      return dv === "gio" ? d < ngay || (d === ngay && Number(h.slice(0, 2)) <= g) : d <= ngay;
    }).length;
  }
  function veBieuDoThu(id, chuoi) {
    const dv = duLieu.ky.don_vi;
    BD.thoiGian(document.getElementById(id), {
      nhan: chuoi.map((r) => nhanMoc(r.moc, dv)),
      tieuDeMoc: chuoi.map((r) => nhanMocDayDu(r.moc, dv)),
      soMocDaQua: soMocDaQua(chuoi, dv),
      chong: true,
      chuoi: [
        { ten: "Tiền mặt", mau: MAU.s1, giaTri: chuoi.map((r) => r.tien_mat) },
        { ten: "Chuyển khoản", mau: MAU.s2, giaTri: chuoi.map((r) => r.chuyen_khoan) },
      ],
      dinhDang: tien, dinhDangTruc: rutGon,
      them: (i) => [{ ten: "Tổng", gt: tien(chuoi[i].tien_mat + chuoi[i].chuyen_khoan) }, { ten: "Số vé", gt: so(chuoi[i].so_ve) }],
      chuTrong: "Quầy chưa thu tiền trong kỳ này",
    });
  }
  const bangChuoiThu = (chuoi) => `<details class="tkq-chi-tiet"><summary>Bảng số liệu</summary>${bang("Tiền quầy theo thời gian", [
    { ten: "Thời điểm", fn: (r) => nhanMocDayDu(r.moc, duLieu.ky.don_vi) }, { ten: "Tiền mặt", k: "tien_mat", kieu: "tien" },
    { ten: "Chuyển khoản", k: "chuyen_khoan", kieu: "tien" }, { ten: "Số vé", k: "so_ve", kieu: "so" },
  ], chuoi)}</details>`;
  const laCuaToi = () => duLieu?.pham_vi === "cua_toi";

  /** Mô tả cho dấu "?" — viết theo quy ước tính ở backend/app/repositories/thong_ke_quay_repository.py; đổi theo phạm vi. */
  function giaiThich() {
    const toi = laCuaToi();
    const veBan = toi
      ? "Tính vé do chính bạn tiếp nhận (tại quầy, hotline), kể cả vé đặt hộ văn phòng khác."
      : "Tính vé đón khách tại văn phòng này, mọi kênh (tại quầy, hotline, khách tự đặt online).";
    const daBan = "Vé đã bán = vé đã thanh toán, đã lên xe, đã xuống xe, hoặc khách không đến nhưng đã trả tiền.";
    const thu = toi
      ? "Tiền mặt và chuyển khoản do chính bạn bấm thu trong kỳ, tính theo ngày thu."
      : "Tiền mặt và chuyển khoản nhân viên văn phòng này đã thu trong kỳ, tính theo ngày thu và văn phòng thu (kể cả vé đón ở văn phòng khác).";
    return {
      tienDaThu: `${thu} Vẫn tính khi vé sau đó bị hủy (tiền đã vào két, hoàn tiền do kế toán chuyển riêng). Không gồm tiền khách trả online qua VNPay.`,
      veDaBan: `Vé đặt trong kỳ (theo ngày đặt) nay đã bán. ${daBan} ${veBan}`,
      dangCho: `Tất cả vé giữ chỗ chưa thu tiền còn hiệu lực tính tới bây giờ, không phụ thuộc kỳ đang xem: còn hạn giữ chỗ và chuyến chưa hoàn thành, chưa hủy. ${veBan}`,
      huyHetHan: `Vé đặt trong kỳ đã bị hủy, hoặc hết hạn giữ chỗ (quá hạn mà chưa thu tiền). ${veBan}`,
      khongDen: `Vé đặt trong kỳ bị đánh dấu khách không đến; dòng dưới là số vé trong đó khách chưa trả tiền. ${veBan}`,
      tienMat: `Phần tiền mặt trong tiền ${toi ? "bạn" : "quầy"} đã thu, theo ngày thu.`,
      chuyenKhoan: `Phần khách chuyển khoản vào tài khoản nhà xe khi ${toi ? "bạn" : "quầy"} thu tiền, theo ngày thu.`,
      luotThu: "Một lượt = một lần bấm thu tiền cho một mã đặt chỗ (có thể gồm nhiều vé). Dòng dưới là tổng số vé đã thu.",
      online: "Vé đón tại văn phòng này mà khách tự trả online qua VNPay trong kỳ (theo ngày trả). Tiền không qua két, chỉ để tham khảo, không cộng vào tiền quầy.",
      veDat: `Mọi vé đặt trong kỳ (theo ngày đặt), mọi trạng thái; không tính vé khách đang thao tác dở trên web. Dòng dưới là số lượt đặt (số mã đặt chỗ). ${veBan}`,
      conChoThu: `Trong số vé đặt ở kỳ này, số vé vẫn đang giữ chỗ chưa thu tiền và còn hiệu lực. ${veBan}`,
      tyLeHuy: "(Vé hủy + vé hết hạn) / vé đặt trong kỳ. Mũi tên so sánh tính bằng điểm phần trăm so với kỳ trước.",
      hotline: `Vé hotline đã bán / vé hotline đặt trong kỳ đã có kết quả (đã bán, hủy, hết hạn hoặc không đến; không tính vé còn đang chờ).${toi ? " Chỉ tính vé hotline bạn tiếp nhận." : ""}`,
      khoiThuThoiGian: `Tiền mặt và chuyển khoản ${toi ? "bạn" : "quầy"} thu theo từng giờ, ngày hoặc tháng (tùy độ dài kỳ), theo thời điểm thu.`,
      canXuLy: `Tình hình tính tới bây giờ: lượt chờ thu chia theo giờ đón (đã quá giờ, trong 2 giờ tới, muộn hơn) và chuyến đang hoãn / gặp sự cố có khách đón tại văn phòng. Bấm vào từng dòng để xem danh sách.`,
      khoiChoThu: `Lượt còn vé giữ chỗ chưa thu có giờ đón trước hết hôm nay (hoặc trong 12 giờ tới nếu muộn hơn), kể cả lượt đã quá giờ đón mà chuyến chưa kết thúc. Sớm nhất ở trên.${toi ? " Chỉ lượt bạn tiếp nhận, mọi điểm đón." : " Chỉ lượt đón tại văn phòng này."}`,
      khoiChuyen: "Chuyến có giờ xe đón tại văn phòng này từ 0h hôm nay tới hết hôm nay (hoặc 12 giờ tới nếu muộn hơn); không tính chuyến mà văn phòng là điểm cuối. Số khách chỉ tính khách đón ở văn phòng này, luôn cho cả văn phòng.",
      khoiPhuongThuc: `Tỷ lệ tiền mặt / chuyển khoản trong tiền ${toi ? "bạn" : "quầy"} đã thu của kỳ.`,
      khoiChotCa: `Mỗi nhân viên đã thu bao nhiêu trong kỳ (theo ngày thu), tách tiền mặt và chuyển khoản, để đối chiếu két khi chốt ca.${toi ? " Phạm vi của tôi chỉ hiện dòng của bạn." : ""}`,
      khoiKhoanThu: "Từng lượt thu tiền trong kỳ, mới nhất ở trên, 20 lượt mỗi trang. Xuất Excel lấy cả kỳ.",
      khoiGio: `Số vé đặt theo giờ trong ngày (theo thời điểm đặt), cộng dồn mọi ngày của kỳ, chia theo kênh — xem giờ quầy đông khách. ${veBan}`,
      khoiKenhTron: `Vé đặt trong kỳ đã bán, chia theo kênh: tại quầy, hotline, khách tự đặt online. ${veBan}`,
      khoiKenh: `Vé đặt trong kỳ theo từng kênh và kết quả: đã bán, còn chờ thu, hủy, hết hạn, không đến. ${veBan}`,
      khoiHotline: "Vé hotline đặt trong kỳ chia theo kết quả: đã thu tiền, còn chờ, hủy, hết hạn, không đến mà chưa trả tiền.",
      khoiTuyenBanChay: `8 tuyến (theo chiều chạy) có nhiều vé đã bán nhất trong số vé đặt trong kỳ. ${veBan}`,
      khoiNhanVien: `Vé ${toi ? "bạn" : "nhân viên văn phòng này"} tiếp nhận tại quầy và qua hotline trong kỳ (theo ngày đặt), mọi điểm đón. Cột "Đặt hộ VP khác" = vé đón ở văn phòng khác.`,
      khoiTheoTuyen: `Vé đặt và vé đã bán trong kỳ theo từng tuyến (theo chiều chạy). ${veBan}`,
    };
  }

  // ================================================================ Tab 1 — Tổng quan
  function veTongQuan(d) {
    const t = d.thu.hien_tai, tc = d.thu.truoc, b = d.ban.hien_tai, bc = d.ban.truoc;
    const choThu = d.cho_thu_hom_nay;
    const g = giaiThich();
    const bayGio = Date.now();
    const phutToi = (x) => (new Date(x.gio_don) - bayGio) / 60000;
    const quaGio = choThu.filter((x) => phutToi(x) < 0);
    const gap = choThu.filter((x) => phutToi(x) >= 0 && phutToi(x) <= PHUT_GAP);
    const conLaiDs = choThu.filter((x) => phutToi(x) > PHUT_GAP);
    const chuyenVanDe = d.chuyen_hom_nay.filter((c) => (c.dang_hoan || c.trang_thai === "gap_su_co") && c.so_khach > 0);
    const viec = [
      { so: quaGio.length, nhan: "Lượt chờ thu đã quá giờ đón", phu: quaGio.length ? tien(quaGio.reduce((s, x) => s + x.so_tien, 0)) : "", muc: "nguy", den: "ds-cho-thu" },
      { so: gap.length, nhan: "Lượt chờ thu đón trong 2 giờ tới", phu: gap.length ? tien(gap.reduce((s, x) => s + x.so_tien, 0)) : "", muc: "nguy", den: "ds-cho-thu" },
      { so: conLaiDs.length, nhan: "Lượt chờ thu đón muộn hơn", phu: conLaiDs.length ? tien(conLaiDs.reduce((s, x) => s + x.so_tien, 0)) : "", muc: "canh", den: "ds-cho-thu" },
      { so: chuyenVanDe.length, nhan: "Chuyến hoãn / gặp sự cố có khách đón tại văn phòng", muc: "nguy", den: "ds-chuyen" },
    ];
    const soViec = viec.filter((x) => x.so).length;
    const htmlViec = `<ul class="tkq-viec">${viec.map((x) => `<li><a class="tkq-viec__muc tkq-viec__muc--${x.so ? x.muc : "tot"}" href="#${x.den}" data-cuon="${x.den}">
        <i>${x.so ? "!" : "✓"}</i><span>${esc(x.nhan)}${x.phu ? `<small>${esc(x.phu)}</small>` : ""}</span><b>${so(x.so)}</b></a></li>`).join("")}</ul>`;
    const the = [
      theSo({ nhan: laCuaToi() ? "Tiền tôi đã thu" : "Tiền quầy đã thu", gt: t.tong, cu: tc.tong, hienThi: rutGon, nhanCu: tien(tc.tong), phu: `tiền mặt ${tien(t.tien_mat)} · CK ${tien(t.chuyen_khoan)}`, lop: "tkq-the--chinh", hoi: g.tienDaThu }),
      theSo({ nhan: "Vé đã bán", gt: b.da_ban, cu: bc.da_ban, hienThi: so, phu: tien(b.gia_tri_da_ban), hoi: g.veDaBan }),
      theSo({ nhan: "Đang chờ thu", gt: d.dang_cho.so_ve, hienThi: so, phu: `${so(d.dang_cho.so_luot)} lượt · ${tien(d.dang_cho.so_tien)}`, lop: d.dang_cho.so_ve ? "tkq-the--canh" : "", hoi: g.dangCho }),
      theSo({ nhan: "Hủy / hết hạn", gt: b.da_huy + b.het_han, cu: bc.da_huy + bc.het_han, hienThi: so, tot: "giam", phu: `${so(b.da_huy)} hủy · ${so(b.het_han)} hết hạn`, hoi: g.huyHetHan }),
      theSo({ nhan: "Không đến", gt: b.khong_den, cu: bc.khong_den, hienThi: so, tot: "giam", phu: `${so(b.khong_den_chua_tra)} vé chưa trả tiền`, hoi: g.khongDen }),
    ].join("");
    const cotChoThu = [
      { ten: "Giờ đón", fn: (x) => gioDon(x.gio_don), html: (x) => { const c = conLai(x.gio_don); return `<b>${esc(gioDon(x.gio_don))}</b><br>${chip(c.chu, c.muc)}`; } },
      { ten: "Khách", fn: (x) => `${x.ten_khach} · ${x.sdt_khach}`, html: (x) => `<b>${esc(x.ten_khach || "Khách vãng lai")}</b><br><small>${esc(x.sdt_khach)}</small>` },
      { ten: "Mã đặt chỗ", k: "ma_dat_cho", html: (x) => `<a href="${esc(linkTraCuu({ tu_khoa: x.ma_dat_cho, pham_vi: "tat_ca" }))}">${esc(x.ma_dat_cho)}</a>` },
      { ten: "Chuyến", fn: (x) => `${x.ma_chuyen} · ${tenTuyen(x.ten_tuyen, x.chieu)}`, html: (x) => `${esc(tenTuyen(x.ten_tuyen, x.chieu))}<br><small>${esc(x.ma_chuyen)}${x.dang_hoan ? " · đang hoãn" : ""}</small>` },
      ...(laCuaToi() ? [{ ten: "Điểm đón", k: "ten_diem_don" }] : []),
      { ten: "Kênh", fn: (x) => TEN_KENH[x.kenh_ban] || x.kenh_ban },
      { ten: "Số vé", k: "so_ve", kieu: "so" },
      { ten: "Số tiền", k: "so_tien", kieu: "tien" },
    ];
    const cotChuyen = [
      { ten: "Giờ đón", fn: (c) => gioDon(c.gio_don), html: (c) => `<b>${esc(gioDon(c.gio_don))}</b>` },
      { ten: "Chuyến", fn: (c) => `${c.ma} · ${tenTuyen(c.ten_tuyen, c.chieu)}`, html: (c) => `${esc(tenTuyen(c.ten_tuyen, c.chieu))}<br><small>${esc(c.ma)}${c.bien_so ? ` · ${esc(c.bien_so)}` : ""}</small>` },
      { ten: "Tình trạng", fn: (c) => trangThaiChuyen(c).chu, html: (c) => { const s = trangThaiChuyen(c); return chip(s.chu, s.muc); } },
      { ten: "Khách đón ở đây", k: "so_khach", kieu: "so" },
      { ten: "Đã thu", k: "da_thu", kieu: "so" },
      { ten: "Chưa thu", k: "chua_thu", kieu: "so", html: (c) => (c.chua_thu ? `<b>${so(c.chua_thu)}</b><br><small>${esc(tien(c.tien_chua_thu))}</small>` : "0") },
      { ten: "Đã lên xe", k: "da_len", kieu: "so" },
      { ten: "Không đến", k: "khong_den", kieu: "so" },
      { ten: "", fn: () => "", html: (c) => (c.so_khach ? `<a href="${esc(linkTraCuu({ tu_khoa: c.ma, pham_vi: "van_phong" }))}">Danh sách khách</a>` : "") },
    ];
    return `
      <div class="tkq-the-luoi">${the}</div>
      <div class="tkq-luoi tkq-luoi--2-1">
        ${khoi(laCuaToi() ? "Tiền tôi thu theo thời gian" : "Tiền quầy thu theo thời gian", `<div class="tkq-bd" id="bd-tq-thu"></div>${bangChuoiThu(d.chuoi_thu)}`, { hoi: g.khoiThuThoiGian })}
        ${khoi("Cần xử lý", htmlViec, { hoi: g.canXuLy, phai: `<span class="tkq-dem${soViec ? " tkq-dem--nguy" : ""}">${soViec ? `${soViec} việc` : "Không có"}</span>` })}
      </div>
      ${khoi(laCuaToi() ? "Lượt tôi tiếp nhận đang chờ thu" : "Lượt chờ thu sắp tới giờ đón", bang("Chờ thu sắp tới giờ đón", cotChoThu, choThu, { trong: "Không có lượt nào chờ thu" }), { rong: true, id: "ds-cho-thu", hoi: g.khoiChoThu, phai: `<span class="tkq-dem">${so(choThu.length)} lượt</span>` })}
      ${khoi(`Chuyến đón tại ${d.van_phong.ten || "văn phòng"}`, bang("Chuyến đón tại văn phòng", cotChuyen, d.chuyen_hom_nay, { trong: "Không có chuyến nào đón tại văn phòng từ đầu hôm nay tới 12 giờ tới" }), { rong: true, id: "ds-chuyen", hoi: g.khoiChuyen })}`;
  }
  function trangThaiChuyen(c) {
    if (c.trang_thai === "gap_su_co") return { chu: c.loai_su_co === "loi_khach_quan" ? "Sự cố khách quan" : "Gặp sự cố", muc: "nguy" };
    if (c.dang_hoan) return { chu: "Đang hoãn", muc: "nguy" };
    if (c.trang_thai === "dang_chay") return { chu: "Đang chạy", muc: "trung" };
    if (c.trang_thai === "hoan_thanh") return { chu: "Hoàn thành", muc: "tot" };
    if (c.trang_thai === "da_huy") return { chu: "Đã hủy", muc: "nguy" };
    return { chu: "Chưa khởi hành", muc: c.chua_thu ? "canh" : "trung" };
  }
  const veSauTongQuan = (d) => veBieuDoThu("bd-tq-thu", d.chuoi_thu);

  // ================================================================ Tab 2 — Thu tiền & đối soát
  function veThuTien(d) {
    const t = d.thu.hien_tai, tc = d.thu.truoc;
    const g = giaiThich();
    const the = [
      theSo({ nhan: laCuaToi() ? "Tiền tôi đã thu" : "Tiền quầy đã thu", gt: t.tong, cu: tc.tong, hienThi: rutGon, nhanCu: tien(tc.tong), phu: tien(t.tong), lop: "tkq-the--chinh", hoi: g.tienDaThu }),
      theSo({ nhan: "Tiền mặt", gt: t.tien_mat, cu: tc.tien_mat, hienThi: rutGon, nhanCu: tien(tc.tien_mat), phu: tien(t.tien_mat), hoi: g.tienMat }),
      theSo({ nhan: "Chuyển khoản", gt: t.chuyen_khoan, cu: tc.chuyen_khoan, hienThi: rutGon, nhanCu: tien(tc.chuyen_khoan), phu: tien(t.chuyen_khoan), hoi: g.chuyenKhoan }),
      theSo({ nhan: "Lượt thu tiền", gt: t.so_luot, cu: tc.so_luot, hienThi: so, phu: `${so(t.so_ve)} vé`, hoi: g.luotThu }),
      ...(laCuaToi() ? [] : [theSo({ nhan: "Khách trả online (VNPay)", gt: t.online_tien, cu: tc.online_tien, hienThi: rutGon, tot: null, nhanCu: tien(tc.online_tien), phu: `${so(t.online_so_ve)} vé · không qua két`, hoi: g.online })]),
    ].join("");
    const nv = d.theo_nhan_vien;
    return `
      <div class="tkq-the-luoi">${the}</div>
      <div class="tkq-luoi tkq-luoi--2-1">
        ${khoi("Tiền thu theo thời gian", `<div class="tkq-bd" id="bd-tt-thu"></div>${bangChuoiThu(d.chuoi_thu)}`, { hoi: g.khoiThuThoiGian })}
        ${khoi("Theo phương thức", '<div id="bd-tt-pt"></div>', { hoi: g.khoiPhuongThuc })}
      </div>
      ${khoi("Chốt ca theo nhân viên thu", bang("Chốt ca theo nhân viên", [
        { ten: "Mã NV", k: "ma" }, { ten: "Nhân viên", k: "ho_ten" }, { ten: "Lượt thu", k: "so_luot", kieu: "so" }, { ten: "Số vé", k: "so_ve", kieu: "so" },
        { ten: "Tiền mặt", k: "tien_mat", kieu: "tien" }, { ten: "Chuyển khoản", k: "chuyen_khoan", kieu: "tien" }, { ten: "Tổng", k: "tong", kieu: "tien" },
      ], nv, { tong: nv.length > 1 ? tongCot(nv, ["so_luot", "so_ve", "tien_mat", "chuyen_khoan", "tong"]) : null, trong: "Chưa có khoản thu nào trong kỳ" }), { rong: true, hoi: g.khoiChotCa })}
      ${khoi("Chi tiết từng lượt thu", '<div id="tt-khoan-thu"></div>', { rong: true, hoi: g.khoiKhoanThu, phai: `<span class="tkq-dem" id="tt-khoan-thu-dem">${so(d.khoan_thu.tong_so)} lượt</span>` })}`;
  }
  const COT_KHOAN_THU = [
    { ten: "Thời điểm thu", k: "thoi_diem", kieu: "gio" },
    { ten: "Mã đặt chỗ", k: "ma_dat_cho", html: (x) => `<a href="${esc(linkTraCuu({ tu_khoa: x.ma_dat_cho, pham_vi: "tat_ca" }))}">${esc(x.ma_dat_cho)}</a>` },
    { ten: "Khách", k: "ten_khach" }, { ten: "SĐT", k: "sdt_khach" },
    { ten: "Chuyến", k: "ma_chuyen" }, { ten: "Ghế", k: "ghe" },
    { ten: "Kênh", fn: (x) => TEN_KENH[x.kenh_ban] || x.kenh_ban },
    { ten: "Phương thức", fn: (x) => TEN_PT[x.phuong_thuc] || x.phuong_thuc },
    { ten: "Người thu", fn: (x) => (x.nhan_vien ? `${x.nhan_vien}${x.ma_nhan_vien ? ` (${x.ma_nhan_vien})` : ""}` : "—") },
    { ten: "Số vé", k: "so_ve", kieu: "so" }, { ten: "Số tiền", k: "so_tien", kieu: "tien" },
  ];
  function veKhoanThu(kq) {
    const o = document.getElementById("tt-khoan-thu");
    if (!o) return;
    const tongTrang = Math.max(1, Math.ceil(kq.tong_so / kq.kich_thuoc_trang));
    o.innerHTML = bang("Chi tiết lượt thu", COT_KHOAN_THU, kq.ds, { trong: "Chưa có khoản thu nào trong kỳ", xuat: false })
      + (kq.tong_so > kq.kich_thuoc_trang ? `<div class="qv-history-pagination"><span class="qv-muted">Trang ${so(kq.trang)} / ${so(tongTrang)}</span>
        <div class="qv-actions-inline"><button type="button" class="qv-btn secondary" data-trang-thu="${kq.trang - 1}" ${kq.trang <= 1 ? "disabled" : ""}>Trang trước</button>
        <button type="button" class="qv-btn secondary" data-trang-thu="${kq.trang + 1}" ${kq.trang >= tongTrang ? "disabled" : ""}>Trang sau</button></div></div>` : "");
  }
  async function taiTrangKhoanThu(trang) {
    const ky = kyDangXem();
    const ma = lanTai;
    const kq = await apiGet(`/quay-ve/thong-ke/khoan-thu?${new URLSearchParams({ tu_ngay: ky.tu, den_ngay: ky.den, trang, kich_thuoc_trang: 20, pham_vi: tt.phamVi })}`);
    if (ma !== lanTai) return;
    tt.trangKhoanThu = trang;
    veKhoanThu(kq);
  }
  function veSauThuTien(d) {
    veBieuDoThu("bd-tt-thu", d.chuoi_thu);
    BD.tron(document.getElementById("bd-tt-pt"), {
      phan: [{ ten: "Tiền mặt", mau: MAU.s1, giaTri: d.thu.hien_tai.tien_mat }, { ten: "Chuyển khoản", mau: MAU.s2, giaTri: d.thu.hien_tai.chuyen_khoan }],
      giua: { so: rutGon(d.thu.hien_tai.tong), nhan: "đã thu" }, dinhDang: tien, chuTrong: "Chưa thu tiền trong kỳ này",
    });
    tt.trangKhoanThu = 1;
    veKhoanThu({ ...d.khoan_thu, trang: 1, kich_thuoc_trang: 20 });
  }

  // ================================================================ Tab 3 — Bán vé
  function veBanVe(d) {
    const b = d.ban.hien_tai, bc = d.ban.truoc;
    const daKetThuc = (x) => x.tong_ve - x.dang_cho;
    const hl = d.theo_kenh.find((k) => k.kenh === "hotline");
    const g = giaiThich();
    const the = [
      theSo({ nhan: "Vé đặt", gt: b.tong_ve, cu: bc.tong_ve, hienThi: so, phu: `${so(b.so_luot)} lượt đặt`, hoi: g.veDat }),
      theSo({ nhan: "Vé đã bán", gt: b.da_ban, cu: bc.da_ban, hienThi: so, phu: tien(b.gia_tri_da_ban), lop: "tkq-the--chinh", hoi: g.veDaBan }),
      theSo({ nhan: "Còn chờ thu", gt: b.dang_cho, hienThi: so, tot: null, phu: "trong số vé đặt ở kỳ này", hoi: g.conChoThu }),
      theSo({ nhan: "Tỷ lệ hủy / hết hạn", gt: tyLe(b.da_huy + b.het_han, b.tong_ve), cu: tyLe(bc.da_huy + bc.het_han, bc.tong_ve), hienThi: phanTram, laTyLe: true, tot: "giam", phu: `${so(b.da_huy)} hủy · ${so(b.het_han)} hết hạn`, hoi: g.tyLeHuy }),
      theSo({ nhan: "Giữ chỗ hotline thành công", gt: tyLe(hl.da_ban, daKetThuc(hl)), hienThi: phanTram, laTyLe: true, phu: `${so(hl.da_ban)}/${so(daKetThuc(hl))} vé đã có kết quả`, hoi: g.hotline }),
    ].join("");
    const nv = d.theo_nhan_vien;
    return `
      <div class="tkq-the-luoi">${the}</div>
      <div class="tkq-luoi tkq-luoi--2-1">
        ${khoi("Giờ cao điểm (số vé đặt theo giờ trong ngày)", '<div class="tkq-bd" id="bd-bv-gio"></div>', { hoi: g.khoiGio })}
        ${khoi("Vé đã bán theo kênh", '<div id="bd-bv-kenh"></div>', { hoi: g.khoiKenhTron })}
      </div>
      ${khoi("Theo kênh", bang("Theo kênh", [
        { ten: "Kênh", fn: (k) => TEN_KENH[k.kenh] }, { ten: "Vé đặt", k: "tong_ve", kieu: "so" }, { ten: "Đã bán", k: "da_ban", kieu: "so" },
        { ten: "Giá trị đã bán", k: "gia_tri_da_ban", kieu: "tien" }, { ten: "Còn chờ thu", k: "dang_cho", kieu: "so" },
        { ten: "Hủy", k: "da_huy", kieu: "so" }, { ten: "Hết hạn", k: "het_han", kieu: "so" }, { ten: "Không đến", k: "khong_den", kieu: "so" },
      ], d.theo_kenh, { tong: tongCot(d.theo_kenh, ["tong_ve", "da_ban", "gia_tri_da_ban", "dang_cho", "da_huy", "het_han", "khong_den"]) }), { rong: true, hoi: g.khoiKenh })}
      <div class="tkq-luoi tkq-luoi--2">
        ${khoi("Kết quả giữ chỗ hotline", '<div id="bd-bv-hotline"></div>', { hoi: g.khoiHotline })}
        ${khoi("Tuyến bán chạy", `<div id="bd-bv-tuyen"></div>`, { hoi: g.khoiTuyenBanChay })}
      </div>
      ${khoi("Theo nhân viên tiếp nhận", bang("Theo nhân viên tiếp nhận", [
        { ten: "Mã NV", k: "ma" }, { ten: "Nhân viên", k: "ho_ten" }, { ten: "Lượt", k: "so_luot", kieu: "so" }, { ten: "Vé", k: "tong_ve", kieu: "so" },
        { ten: "Tại quầy", k: "tai_quay", kieu: "so" }, { ten: "Hotline", k: "hotline", kieu: "so" }, { ten: "Đặt hộ VP khác", k: "dat_ho_vp_khac", kieu: "so" },
        { ten: "Đã bán", k: "da_ban", kieu: "so" }, { ten: "Giá trị đã bán", k: "gia_tri_da_ban", kieu: "tien" },
        { ten: "Hủy / hết hạn", fn: (r) => r.da_huy + r.het_han, kieu: "so" },
      ], nv, { tong: nv.length > 1 ? tongCot(nv, ["so_luot", "tong_ve", "tai_quay", "hotline", "dat_ho_vp_khac", "da_ban", "gia_tri_da_ban"]) : null, trong: "Chưa tiếp nhận vé nào trong kỳ" }), { rong: true, hoi: g.khoiNhanVien })}
      ${khoi("Theo tuyến", bang("Theo tuyến", [
        { ten: "Tuyến", fn: (r) => `${r.ma} · ${tenTuyen(r.ten, r.chieu)}` }, { ten: "Vé đặt", k: "tong_ve", kieu: "so" },
        { ten: "Đã bán", k: "da_ban", kieu: "so" }, { ten: "Giá trị đã bán", k: "gia_tri_da_ban", kieu: "tien" },
      ], d.theo_tuyen), { rong: true, hoi: g.khoiTheoTuyen })}`;
  }
  function veSauBanVe(d) {
    const g = d.theo_gio;
    BD.thoiGian(document.getElementById("bd-bv-gio"), {
      nhan: g.map((r) => `${r.gio}h`), tieuDeMoc: g.map((r) => `${pad2(r.gio)}:00 – ${pad2(r.gio)}:59`), chong: true,
      chuoi: [
        { ten: "Tại quầy", mau: MAU.s1, giaTri: g.map((r) => r.tai_quay) },
        { ten: "Hotline", mau: MAU.s2, giaTri: g.map((r) => r.hotline) },
        { ten: "Online", mau: MAU.s3, giaTri: g.map((r) => r.online) },
      ],
      dinhDang: (n) => `${so(n)} vé`, dinhDangTruc: so, chuTrong: "Chưa có vé đặt trong kỳ này",
    });
    const k = Object.fromEntries(d.theo_kenh.map((x) => [x.kenh, x]));
    BD.tron(document.getElementById("bd-bv-kenh"), {
      phan: [
        { ten: "Tại quầy", mau: MAU.s1, giaTri: k.tai_quay.da_ban },
        { ten: "Hotline", mau: MAU.s2, giaTri: k.hotline.da_ban },
        { ten: "Online", mau: MAU.s3, giaTri: k.online.da_ban },
      ],
      giua: { so: so(d.ban.hien_tai.da_ban), nhan: "vé đã bán" }, dinhDang: (n) => `${so(n)} vé`,
    });
    const hl = k.hotline;
    BD.ngang(document.getElementById("bd-bv-hotline"), {
      hang: [{ ten: "Vé hotline", giaTri: [hl.da_ban, hl.dang_cho, hl.da_huy, hl.het_han, hl.khong_den_chua_tra] }],
      doan: [{ ten: "Đã thu tiền", mau: MAU.s3 }, { ten: "Còn chờ", mau: MAU.s4 }, { ten: "Hủy", mau: MAU.xam }, { ten: "Hết hạn", mau: MAU.s2 }, { ten: "Không đến, chưa trả", mau: MAU.nguy }],
      dinhDang: (n) => `${so(n)} vé`, chuTrong: "Chưa có vé hotline trong kỳ này",
    });
    BD.ngang(document.getElementById("bd-bv-tuyen"), {
      hang: d.theo_tuyen.slice(0, 8).map((r) => ({ ten: tenTuyen(r.ten, r.chieu), phu: r.ma, giaTri: r.da_ban, them: [{ ten: "Giá trị", gt: tien(r.gia_tri_da_ban) }] })),
      tenGiaTri: "Vé đã bán", mau: MAU.s1, dinhDang: (n) => `${so(n)} vé`, chuTrong: "Chưa bán vé nào trong kỳ này",
    });
  }

  const VE_TAB = { "tong-quan": [veTongQuan, veSauTongQuan], "thu-tien": [veThuTien, veSauThuTien], "ban-ve": [veBanVe, veSauBanVe] };

  // ================================================================ thanh lọc, tải
  const oNoiDung = document.getElementById("tkq-noi-dung");
  function veThanhLoc() {
    const nut = (ds, chon, thuocTinh) => ds.map((k) => `<button type="button" class="tkq-phan${chon === k.khoa ? " is-active" : ""}" aria-pressed="${chon === k.khoa}" data-${thuocTinh}="${k.khoa}">${k.ten}</button>`).join("");
    document.getElementById("tkq-kieu").innerHTML = nut(KIEU_KY, tt.kieu, "kieu");
    document.getElementById("tkq-pham-vi").innerHTML = nut(PHAM_VI, tt.phamVi, "pham-vi");
    const ky = kyDangXem();
    const laTuyChon = tt.kieu === "tuy_chon";
    document.getElementById("tkq-dieu-huong").hidden = laTuyChon;
    document.getElementById("tkq-tuy-chon").hidden = !laTuyChon;
    document.getElementById("tkq-nhan-ky").textContent = ky.nhan;
    document.getElementById("tkq-sau").disabled = !laTuyChon && ky.den >= homNay().ngay;
    document.getElementById("tkq-tu").value = tt.tuTuyChon;
    document.getElementById("tkq-den").value = tt.denTuyChon;
    document.getElementById("tkq-tabs").innerHTML = TAB.map((t) => `<button type="button" role="tab" class="tkq-tab${tt.tab === t.khoa ? " is-active" : ""}" aria-selected="${tt.tab === t.khoa}" data-tab="${t.khoa}">${t.ten}</button>`).join("");
  }
  async function tai() {
    veThanhLoc();
    luu();
    const ky = kyDangXem();
    if (soNgayGiua(ky.tu, ky.den) >= 366) {
      oNoiDung.innerHTML = '<div class="tkq-loi">Khoảng thống kê tối đa 1 năm. Hãy chọn lại ngày.</div>';
      return;
    }
    const ma = ++lanTai;
    oNoiDung.classList.add("is-dang-tai");
    if (!duLieu || duLieu._tab !== tt.tab) oNoiDung.innerHTML = '<div class="tkq-trong">Đang tải...</div>';
    const q = new URLSearchParams({ tu_ngay: ky.tu, den_ngay: ky.den, pham_vi: tt.phamVi });
    if (ky.soSanh) { q.set("so_sanh_tu", ky.soSanh.tu); q.set("so_sanh_den", ky.soSanh.den); }
    try {
      const d = await apiGet(`/quay-ve/thong-ke/${tt.tab}?${q}`);
      if (ma !== lanTai) return;
      duLieu = { ...d, _tab: tt.tab };
      BANG = [];
      const [veHtml, veSau] = VE_TAB[tt.tab];
      oNoiDung.innerHTML = veHtml(d);
      veSau(d);
      if (typeof qvPageHeader === "function") qvPageHeader("Thống kê", d.van_phong?.ten || "");
    } catch (err) {
      if (ma !== lanTai) return;
      duLieu = null;
      oNoiDung.innerHTML = `<div class="tkq-loi">${esc(err.message)}</div>`;
    } finally {
      if (ma === lanTai) oNoiDung.classList.remove("is-dang-tai");
    }
  }

  // ================================================================ xuất Excel
  function napSheetJS() {
    if (window.XLSX) return Promise.resolve(window.XLSX);
    return new Promise((xong, loi) => {
      const the = document.createElement("script");
      the.src = "/nhan-vien/gui-hang/vendor/xlsx.mini.min.js";
      the.onload = () => (window.XLSX ? xong(window.XLSX) : loi(new Error("Không nạp được thư viện Excel")));
      the.onerror = () => loi(new Error("Không nạp được thư viện Excel"));
      document.head.appendChild(the);
    });
  }
  function giaTriExcel(c, r, lay) {
    const v = lay(c, r);
    if (c.kieu === "pt") return v == null ? "" : Math.round(v * 1000) / 10;
    if (c.kieu === "tien" || c.kieu === "so") return Number(v) || 0;
    if (c.kieu === "gio") return ngayGio(v);
    return v ?? "";
  }
  async function xuatExcel() {
    if (!duLieu) return;
    const nut = document.getElementById("tkq-xuat");
    nut.disabled = true;
    try {
      const XLSX = await napSheetJS();
      const ky = duLieu.ky;
      const bangXuat = [...BANG];
      if (tt.tab === "thu-tien") {
        // Chi tiết lượt thu: lấy đủ cả kỳ (trên trang chỉ hiện từng trang 20 dòng)
        const kq = await apiGet(`/quay-ve/thong-ke/khoan-thu?${new URLSearchParams({ tu_ngay: ky.tu_ngay, den_ngay: ky.den_ngay, trang: 1, kich_thuoc_trang: 5000, pham_vi: tt.phamVi })}`);
        bangXuat.push({ ten: "Chi tiết lượt thu", cot: COT_KHOAN_THU, dong: kq.ds, tong: null, lay: (c, r) => (c.fn ? c.fn(r) : r[c.k]) });
      }
      const wb = XLSX.utils.book_new();
      const dau = [
        [`Thống kê quầy vé — ${TAB.find((t) => t.khoa === tt.tab).ten}`],
        ["Văn phòng", duLieu.van_phong?.ten || ""],
        ["Phạm vi", PHAM_VI.find((p) => p.khoa === duLieu.pham_vi)?.ten || ""],
        ["Kỳ", `${ddmmyyyy(ky.tu_ngay)} – ${ddmmyyyy(ky.den_ngay)}`],
        ["Kỳ so sánh", `${ddmmyyyy(ky.so_sanh_tu)} – ${ddmmyyyy(ky.so_sanh_den)}`],
        ["Người xuất", localStorage.getItem("ho_ten") || ""],
        ["Thời điểm xuất", new Date().toLocaleString("vi-VN", { timeZone: MUI_GIO })],
        [],
        ["Tiền quầy tính theo ngày thu và văn phòng thu; bán vé tính theo ngày đặt; tỷ lệ (%) ghi bằng số phần trăm."],
      ];
      oNoiDung.querySelectorAll(".tkq-the").forEach((el) => {
        dau.push([el.querySelector(".tkq-the__nhan")?.firstChild?.textContent.trim(), el.querySelector(".tkq-the__so")?.textContent.trim(),
          el.querySelector(".tkq-the__delta")?.textContent.trim() || "", el.querySelector(".tkq-the__duoi small")?.textContent.trim() || ""]);
      });
      XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(dau), "Tóm tắt");
      const daDung = new Set(["Tóm tắt"]);
      bangXuat.forEach((b) => {
        const cot = b.cot.filter((c) => c.ten);
        let ten = b.ten.replace(/[\\/?*[\]:]/g, " ").slice(0, 31);
        for (let i = 2; daDung.has(ten); i++) ten = `${b.ten.slice(0, 27)} (${i})`;
        daDung.add(ten);
        const hang = [cot.map((c) => (c.kieu === "pt" ? `${c.ten} (%)` : c.kieu === "tien" ? `${c.ten} (đ)` : c.ten))];
        b.dong.forEach((r) => hang.push(cot.map((c) => giaTriExcel(c, r, b.lay))));
        if (b.tong) hang.push(cot.map((c, i) => (i === 0 ? "Tổng" : b.tong[c.k] === undefined ? "" : giaTriExcel(c, b.tong, b.lay))));
        const ws = XLSX.utils.aoa_to_sheet(hang);
        ws["!cols"] = cot.map((c, i) => ({ wch: Math.min(40, Math.max(10, ...hang.map((h) => String(h[i] ?? "").length + 2))) }));
        XLSX.utils.book_append_sheet(wb, ws, ten);
      });
      XLSX.writeFile(wb, `thong-ke-quay-ve-${tt.tab}_${ky.tu_ngay}_${ky.den_ngay}.xlsx`, { compression: true });
    } catch (err) {
      alert(err.message);
    } finally {
      nut.disabled = false;
    }
  }

  // ================================================================ khởi động
  if (!quayVeKiemTraQuyen()) return;
  renderQuayVeNav(location.pathname);
  qvPageHeader("Thống kê", "");
  document.getElementById("tkq-kieu").addEventListener("click", (e) => {
    const nut = e.target.closest("[data-kieu]");
    if (!nut || nut.dataset.kieu === tt.kieu) return;
    tt.kieu = nut.dataset.kieu;
    if (tt.kieu !== "tuy_chon" && tt.moc > homNay().ngay) tt.moc = homNay().ngay;
    tai();
  });
  document.getElementById("tkq-pham-vi").addEventListener("click", (e) => {
    const nut = e.target.closest("[data-pham-vi]");
    if (!nut || nut.dataset.phamVi === tt.phamVi) return;
    tt.phamVi = nut.dataset.phamVi;
    tai();
  });
  document.getElementById("tkq-truoc").addEventListener("click", () => { tt.moc = dichMoc(tt.kieu, tinhKy(tt.kieu, tt.moc).tu, -1); tai(); });
  document.getElementById("tkq-sau").addEventListener("click", () => {
    const moi = dichMoc(tt.kieu, tinhKy(tt.kieu, tt.moc).tu, 1);
    tt.moc = moi > homNay().ngay ? homNay().ngay : moi;
    tai();
  });
  document.getElementById("tkq-hom-nay").addEventListener("click", () => { tt.moc = homNay().ngay; tai(); });
  const doiNgay = () => {
    tt.tuTuyChon = document.getElementById("tkq-tu").value || tt.tuTuyChon;
    tt.denTuyChon = document.getElementById("tkq-den").value || tt.denTuyChon;
    tai();
  };
  document.getElementById("tkq-tu").addEventListener("change", doiNgay);
  document.getElementById("tkq-den").addEventListener("change", doiNgay);
  document.getElementById("tkq-tabs").addEventListener("click", (e) => {
    const nut = e.target.closest("[data-tab]");
    if (!nut || nut.dataset.tab === tt.tab) return;
    tt.tab = nut.dataset.tab;
    tai();
  });
  oNoiDung.addEventListener("click", (e) => {
    const cuon = e.target.closest("[data-cuon]");
    if (cuon) {
      e.preventDefault();
      document.getElementById(cuon.dataset.cuon)?.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    const trang = e.target.closest("[data-trang-thu]");
    if (trang && !trang.disabled) taiTrangKhoanThu(Number(trang.dataset.trangThu)).catch((err) => alert(err.message));
  });
  document.getElementById("tkq-xuat").addEventListener("click", xuatExcel);
  // Ô giải thích sát mép phải / trái cửa sổ thì mở vào trong cho khỏi bị cắt (giống trang quản lý)
  const canhGiaiThich = (e) => {
    const nut = e.target.closest?.(".tkq-hoi");
    if (!nut) return;
    const r = nut.getBoundingClientRect();
    nut.classList.toggle("tkq-hoi--trai", window.innerWidth - r.right < 160);
    nut.classList.toggle("tkq-hoi--phai", r.left < 160);
  };
  oNoiDung.addEventListener("mouseover", canhGiaiThich);
  oNoiDung.addEventListener("focusin", canhGiaiThich);
  // Tab Tổng quan theo dõi tình hình hiện tại: tự làm mới mỗi phút khi đang mở trang
  setInterval(() => { if (!document.hidden && tt.tab === "tong-quan") tai(); }, 60000);
  tai();
})();
