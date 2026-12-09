/* ma-vach.js — Mã QR trên biên nhận, nhãn kiện, phiếu bàn giao, phiếu hủy (chốt 09/12/2026: bỏ mã vạch Code128, chỉ dùng QR).
 * QR chứa đường dẫn tới trang tra cứu công khai: khách mở camera điện thoại là xem được hành trình đơn (không lộ tên / SĐT);
 * nhân viên quét bằng máy quét 2D thì ô quét ở Hàng đến tự tách lấy mã vận đơn (layMaVanDonTuChuoi). */

// Vẽ bằng qrcode-generator (MIT, vendor/qrcode-generator.js) đặt sẵn để máy quầy không cần Internet.
const GOC_TRANG_DEPLOY = "https://project1-he-thong-quan-ly-nha-xe-kh.vercel.app";

/** Gốc đường dẫn trong QR: trang đang chạy ở đâu thì QR trỏ về đó (bản deploy, hoặc http://<IP máy>:5500 khi thử dev bằng
 * điện thoại cùng Wi-Fi). Riêng localhost thì điện thoại không mở được nên dùng địa chỉ bản deploy. */
function gocTrangTraCuu() {
  return ["localhost", "127.0.0.1"].includes(location.hostname) ? GOC_TRANG_DEPLOY : location.origin;
}

function duongDanTraCuuDon(ma) {
  return `${gocTrangTraCuu()}/khach-hang/tra-cuu-don.html?ma=${encodeURIComponent(ma)}`;
}

/** Vẽ QR (SVG co giãn theo khung) của đường dẫn tra cứu `ma` vào phần tử id. Lỗi / thiếu thư viện thì ẩn QR. */
function veMaQr(id, ma) {
  const o = document.getElementById(id);
  if (!o) return;
  o.replaceChildren();
  if (typeof qrcode !== "function" || !ma) {
    o.hidden = true;
    return;
  }
  try {
    const qr = qrcode(0, "M");
    qr.addData(duongDanTraCuuDon(ma));
    qr.make();
    o.innerHTML = qr.createSvgTag({ cellSize: 4, margin: 8, scalable: true });
    o.hidden = false;
  } catch (_) {
    o.hidden = true;
  }
}

/** Máy quét 2D đọc QR sẽ gõ ra cả đường dẫn — lấy riêng mã vận đơn (DH-YYYYMMDD-XXXXXX); không thấy thì trả nguyên chuỗi. */
function layMaVanDonTuChuoi(s) {
  const m = String(s ?? "").toUpperCase().match(/DH-\d{8}-[0-9A-F]{6}/);
  return m ? m[0] : String(s ?? "").trim();
}
