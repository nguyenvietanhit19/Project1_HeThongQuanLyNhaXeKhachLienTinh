/* bien-ban-khieu-nai.js — dựng BIÊN BẢN KHIẾU NẠI để in như văn bản thật (khổ A4, KHIEU_NAI_DON_HANG_GUI.md).
 *
 * Nội dung theo thứ tự một biên bản thông thường: quốc hiệu – tiêu ngữ, tiêu đề + số biên bản, thời gian – địa điểm, thành phần,
 * thông tin đơn hàng, nội dung khiếu nại + bằng chứng, kết luận của nhà xe (nhận lỗi, số tiền bồi hoàn), hình thức hoàn tiền, ký tên.
 * Biên bản chỉ lập khi quản lý đã đồng ý bên ngoài và nhà xe nhận lỗi, nên kết luận và số tiền luôn có ngay từ lúc lập.
 */

const DONG_CHAM = "……………………………………………………………………………………………………………";

/** "10 giờ 05 phút, ngày 09 tháng 12 năm 2026" (giờ Việt Nam). */
function thoiGianVanBan(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "…… giờ …… phút, ngày …… tháng …… năm ……";
  const p = n => String(n).padStart(2, "0");
  return `${p(d.getHours())} giờ ${p(d.getMinutes())} phút, ngày ${p(d.getDate())} tháng ${p(d.getMonth() + 1)} năm ${d.getFullYear()}`;
}

function ngayThangNamVanBan(iso) {
  const d = new Date(iso);
  const p = n => String(n).padStart(2, "0");
  return `ngày ${p(d.getDate())} tháng ${p(d.getMonth() + 1)} năm ${d.getFullYear()}`;
}

function dongBb(nhan, giaTri) {
  return `<tr><td class="bb-nhan">${nhan}</td><td>${giaTri ? escapeHtml(giaTri) : DONG_CHAM.slice(0, 40)}</td></tr>`;
}

/** Quan hệ của người đến khiếu nại với đơn: người nhận trên đơn hay người khác (người nhà...). */
function quanHeNguoiKhieuNai(don, bb) {
  const chuan = s => String(s || "").trim().toLowerCase();
  return chuan(bb.ten_nguoi_khieu_nai) === chuan(don.ten_nguoi_nhan)
    ? "Là người nhận hàng ghi trên đơn"
    : `Không phải người nhận ghi trên đơn (người nhận: ${don.ten_nguoi_nhan}) — đến khiếu nại thay`;
}

function veKetLuanNhaXe(bb) {
  return `<p>Sau khi xem video đóng hàng và video mở hàng do người khiếu nại cung cấp, đại diện nhà xe (nhân viên lập biên bản và quản lý)
      <strong>xác nhận</strong> hàng hóa bị ${bb.loai === "thieu_ben_trong" ? "thiếu" : "hư hỏng"} bên trong kiện trong quá trình vận chuyển,
      <strong>nhà xe nhận lỗi</strong> và bồi hoàn cho người khiếu nại như sau:</p>
    <table class="bb-tien">
      <tr><td>1. Hoàn 100% cước vận chuyển</td><td>${escapeHtml(dinhDangTien(bb.tien_hoan_cuoc))}</td></tr>
      <tr><td>2. Đền bù thêm theo thỏa thuận</td><td>${escapeHtml(dinhDangTien(bb.tien_den_bu))}</td></tr>
      <tr class="bb-tien__tong"><td>TỔNG SỐ TIỀN BỒI HOÀN</td><td>${escapeHtml(dinhDangTien(bb.tong_tien_chi))}</td></tr>
    </table>
    <p class="bb-nho">Bằng chữ: ${escapeHtml(docSoTien(bb.tong_tien_chi))}.</p>
    <p>Người khiếu nại đồng ý với số tiền bồi hoàn trên và không có khiếu nại gì thêm về đơn hàng này.</p>`;
}

/** Đọc số tiền bằng chữ tiếng Việt (VD 440000 → "Bốn trăm bốn mươi nghìn đồng"). */
function docSoTien(so) {
  const n = Math.round(Number(so) || 0);
  if (n === 0) return "Không đồng";
  const chu = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];
  const ba = (x, day) => {
    const tram = Math.floor(x / 100), chuc = Math.floor((x % 100) / 10), dv = x % 10;
    const kq = [];
    if (day || tram > 0) kq.push(`${chu[tram]} trăm`);
    if (chuc > 1) kq.push(`${chu[chuc]} mươi`);
    else if (chuc === 1) kq.push("mười");
    else if ((day || tram > 0) && dv > 0) kq.push("lẻ");
    if (dv === 1 && chuc > 1) kq.push("mốt");
    else if (dv === 5 && chuc > 0) kq.push("lăm");
    else if (dv > 0) kq.push(chu[dv]);
    return kq.join(" ");
  };
  const don = ["", " nghìn", " triệu", " tỷ"];
  const nhom = [];
  for (let x = n; x > 0; x = Math.floor(x / 1000)) nhom.push(x % 1000);
  const cao = nhom.length - 1;
  const phan = [];
  for (let i = cao; i >= 0; i--) {
    if (nhom[i] === 0) continue;
    phan.push(ba(nhom[i], i !== cao) + don[i]);
  }
  const s = phan.join(" ").trim();
  return `${s.charAt(0).toUpperCase()}${s.slice(1)} đồng`;
}

/** HTML của biên bản (chuỗi). `don` là đơn đang mở trong hộp Chi tiết, `bb` là biên bản đang hiệu lực. */
function dungBienBanKhieuNai(don, bb) {
  const tenVp = don.ten_diem_nhan || "--";
  const diaChi = [don.dia_chi_diem_nhan, don.sdt_diem_nhan ? `ĐT: ${don.sdt_diem_nhan}` : ""].filter(Boolean).join(" — ");
  const loaiTen = bb.loai === "thieu_ben_trong" ? "Thiếu số lượng hàng bên trong kiện (kiện hàng vẫn đủ số lượng)" : "Hàng hóa bên trong kiện bị hư hỏng";
  const hinhThuc = laCod(don) ? "Người nhận trả cước khi lấy hàng" : "Người gửi trả trước";

  return `
    <div class="bb-dau">
      <div class="bb-dau__trai">
        <img src="../../shared/assets/logo-full.png" alt="" class="bb-logo" onerror="this.src='/shared/assets/logo-full.png'">
        <div><strong>${escapeHtml(tenVp.toUpperCase())}</strong></div>
        <div class="bb-nho">${escapeHtml(diaChi)}</div>
      </div>
      <div class="bb-dau__phai">
        <div><strong>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</strong></div>
        <div><strong>Độc lập – Tự do – Hạnh phúc</strong></div>
        <div class="bb-gach">────────────</div>
      </div>
    </div>

    <h1 class="bb-tieu-de">BIÊN BẢN KHIẾU NẠI HÀNG HÓA</h1>
    <div class="bb-so">Số: <strong>${escapeHtml(bb.so_bien_ban)}</strong> — Đơn hàng: <strong>${escapeHtml(don.ma_van_don)}</strong></div>

    <p>Hồi ${escapeHtml(thoiGianVanBan(bb.thoi_gian_lap))}, tại <strong>${escapeHtml(tenVp)}</strong>${don.dia_chi_diem_nhan ? ` (${escapeHtml(don.dia_chi_diem_nhan)})` : ""}, chúng tôi gồm:</p>

    <h2>I. THÀNH PHẦN LẬP BIÊN BẢN</h2>
    <p><strong>Bên A — Đại diện nhà xe:</strong></p>
    <table class="bb-bang">
      ${dongBb("Họ và tên:", bb.ten_nhan_vien_lap)}
      <tr><td class="bb-nhan">Chức vụ:</td><td>Nhân viên gửi hàng — ${escapeHtml(tenVp)}</td></tr>
    </table>
    <p><strong>Bên B — Người khiếu nại:</strong></p>
    <table class="bb-bang">
      ${dongBb("Họ và tên:", bb.ten_nguoi_khieu_nai)}
      ${dongBb("Số CCCD/CMND:", bb.so_giay_to_nguoi_khieu_nai)}
      ${dongBb("Số điện thoại:", bb.sdt_nguoi_khieu_nai)}
      ${dongBb("Tư cách:", quanHeNguoiKhieuNai(don, bb))}
    </table>

    <h2>II. THÔNG TIN ĐƠN HÀNG</h2>
    <table class="bb-bang">
      ${dongBb("Mã vận đơn:", don.ma_van_don)}
      ${dongBb("Tuyến:", don.ten_tuyen)}
      ${dongBb("Chuyến xe:", [don.ma_chuyen, don.bien_so_xe && `biển số ${don.bien_so_xe}`].filter(Boolean).join(" — "))}
      ${dongBb("Gửi từ:", `${don.ten_diem_gui || "--"} — ngày gửi ${dinhDangThoiGian(don.ngay_tao)}`)}
      ${dongBb("Người gửi:", `${don.ten_nguoi_gui} (${don.sdt_nguoi_gui})`)}
      ${dongBb("Người nhận:", `${don.ten_nguoi_nhan} (${don.sdt_nguoi_nhan})`)}
      ${dongBb("Hàng hóa:", `${moTaHang(don)} — ${soKien(don)} kiện — ${dinhDangKg(don.can_nang_kg)}`)}
      ${dongBb("Cước vận chuyển:", `${dinhDangTien(don.gia_cuoc)} (${hinhThuc})`)}
      ${dongBb("Đã giao cho người nhận:", dinhDangThoiGian(don.ngay_giao))}
    </table>

    <h2>III. NỘI DUNG KHIẾU NẠI</h2>
    <p>Người khiếu nại phản ánh sau khi nhận hàng và mở kiện: <strong>${escapeHtml(loaiTen)}</strong>.</p>
    <p>Chi tiết: ${escapeHtml(bb.mo_ta)}</p>
    <p><strong>Bằng chứng người khiếu nại xuất trình</strong> (nhân viên đã xem trực tiếp):</p>
    <ul class="bb-ds">
      <li>${bb.da_xem_video_dong_hang ? "☑" : "☐"} Video ghi lại quá trình đóng hàng trước khi gửi.</li>
      <li>${bb.da_xem_video_mo_hang ? "☑" : "☐"} Video ghi lại quá trình mở kiện hàng khi nhận.</li>
      ${bb.ghi_chu_bang_chung ? `<li>Video được gửi qua: ${escapeHtml(bb.ghi_chu_bang_chung)}.</li>` : ""}
    </ul>
    <p class="bb-nho">Hệ thống chỉ ghi nhận việc đã xem video, không lưu tệp video.</p>

    <h2>IV. KẾT LUẬN VÀ MỨC BỒI HOÀN</h2>
    ${veKetLuanNhaXe(bb)}

    <h2>V. HÌNH THỨC HOÀN TIỀN</h2>
    <p>Nhà xe chuyển <strong>một khoản duy nhất</strong> bằng hình thức chuyển khoản (không dùng tiền mặt) vào tài khoản của người khiếu nại:</p>
    <table class="bb-bang">
      ${dongBb("Ngân hàng:", bb.ngan_hang)}
      ${dongBb("Số tài khoản:", bb.so_tai_khoan)}
      ${dongBb("Chủ tài khoản:", bb.ten_chu_tai_khoan)}
      ${bb.ke_toan_chi_id ? dongBb("Đã chuyển khoản:", `${dinhDangThoiGian(bb.thoi_gian_chi)} — mã giao dịch ${bb.ma_giao_dich_chi}`) : ""}
    </table>

    <p class="bb-cam-ket">Biên bản được lập thành 02 (hai) bản có giá trị như nhau, mỗi bên giữ 01 (một) bản. Các bên đã đọc lại, thống nhất nội dung và cùng ký tên dưới đây.</p>

    <div class="bb-ky">
      <div><strong>NGƯỜI KHIẾU NẠI</strong><span>(Ký, ghi rõ họ tên)</span><div class="bb-ky__ten">${escapeHtml(bb.ten_nguoi_khieu_nai)}</div></div>
      <div><strong>NHÂN VIÊN LẬP BIÊN BẢN</strong><span>(Ký, ghi rõ họ tên)</span><div class="bb-ky__ten">${escapeHtml(bb.ten_nhan_vien_lap || "")}</div></div>
      <div><strong>QUẢN LÝ</strong><span>(Ký, ghi rõ họ tên)</span><div class="bb-ky__ten"></div></div>
    </div>
    <div class="bb-nho bb-chan">${escapeHtml(tenVp)}, ${escapeHtml(ngayThangNamVanBan(bb.thoi_gian_lap))} · Hotline nhà xe: ${escapeHtml(SO_HOTLINE_NHA_XE)}</div>`;
}

function inBienBanKhieuNai() {
  const { don, duLieu } = khieuNai;
  const bb = duLieu?.bien_ban;
  if (!don || !bb) return;
  const khung = $("bienBanKhieuNaiIn");
  khung.innerHTML = dungBienBanKhieuNai(don, bb);
  inPhanTu(khung);
}
