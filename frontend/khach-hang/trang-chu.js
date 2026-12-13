/*
 * Trang chủ khách hàng (frontend/index.html) — ô tìm chuyến; bấm "Tìm chuyến" chuyển sang trang kết quả
 * (khach-hang/tim-chuyen.html, xem tim-chuyen.js). Không cần đăng nhập.
 * Cần api-client.js, khung-trang.js, tien-ich-ngay.js, o-tim-kiem.js, dat-ve.js (mở lại lượt đặt từ giỏ hàng) nạp trước.
 */

const TRANG_KET_QUA = "/khach-hang/tim-chuyen.html";
const chipNgay = document.getElementById("tc-chip-ngay");

// Chip chọn nhanh ngày: Hôm nay / Ngày mai / 2 ngày kế tiếp
function veChipNgay() {
  const hom = homNayVN();
  const nhanh = [
    { ngay: hom, nhan: "Hôm nay" },
    { ngay: congNgay(hom, 1), nhan: "Ngày mai" },
    { ngay: congNgay(hom, 2), nhan: nhanNgay(congNgay(hom, 2), true) },
    { ngay: congNgay(hom, 3), nhan: nhanNgay(congNgay(hom, 3), true) },
  ];
  chipNgay.innerHTML = nhanh
    .map((c) => `<button type="button" class="tc-chip${oNgay.value === c.ngay ? " is-active" : ""}" data-ngay="${c.ngay}">${c.nhan}</button>`)
    .join("");
  chipNgay.querySelectorAll("[data-ngay]").forEach((b) =>
    b.addEventListener("click", () => {
      datNgay(b.dataset.ngay);
      if (coDi.lay() && coDen.lay()) xuLyTim();
    })
  );
}
datKhiDoiNgay(veChipNgay);

// Tìm chuyến: sang trang kết quả, đường dẫn mang đủ điểm đi/đến/ngày để chia sẻ và tải lại được
function thucHienTim({ di, den, ngay }) {
  location.href = `${TRANG_KET_QUA}?di=${encodeURIComponent(di.ma)}&den=${encodeURIComponent(den.ma)}&ngay=${ngay}`;
}

// ---------- Tuyến đường phổ biến (quản lý cấu hình ở trang "Giao diện khách hàng") ----------
const oPhoBien = document.getElementById("tc-pho-bien");
const dayPhoBien = document.getElementById("tc-pho-bien-day");
const nutTruoc = document.getElementById("tc-pho-bien-truoc");
const nutSau = document.getElementById("tc-pho-bien-sau");
const escPB = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tienPB = (n) => `${Number(n).toLocaleString("vi-VN")}đ`;

function capNhatNutCuon() {
  const conTrai = dayPhoBien.scrollLeft > 4;
  const conPhai = dayPhoBien.scrollLeft + dayPhoBien.clientWidth < dayPhoBien.scrollWidth - 4;
  nutTruoc.hidden = !conTrai;
  nutSau.hidden = !conPhai;
}

async function taiTuyenPhoBien() {
  let ds;
  try {
    ds = await apiGet("/chuyen/tuyen-pho-bien");
  } catch (err) {
    return; // không tải được thì thôi không hiện mục này, trang chủ vẫn dùng bình thường
  }
  if (!ds.length) return;
  dayPhoBien.innerHTML = ds
    .map(
      (t) => `<button type="button" class="tc-pb-the" data-di="${escPB(t.ma_di)}" data-den="${escPB(t.ma_den)}">
        <span class="tc-pb-the__anh"><img src="${escPB(t.anh_url)}" alt="" loading="lazy" /></span>
        <span class="tc-pb-the__chu">
          <strong>${escPB(t.ten_di)} - ${escPB(t.ten_den)}</strong>
          <span>Từ ${tienPB(t.gia_tu)}${t.gia_goc_gach ? ` <s>${tienPB(t.gia_goc_gach)}</s>` : ""}</span>
        </span>
      </button>`
    )
    .join("");
  oPhoBien.hidden = false;
  capNhatNutCuon();
}

// Bấm thẻ: tìm luôn chặng đó theo ngày đang chọn ở ô tìm kiếm (mặc định hôm nay)
dayPhoBien.addEventListener("click", (e) => {
  const the = e.target.closest(".tc-pb-the");
  if (!the) return;
  const ngay = oNgay.value && oNgay.value >= homNayVN() ? oNgay.value : homNayVN();
  thucHienTim({ di: { ma: the.dataset.di }, den: { ma: the.dataset.den }, ngay });
});
const cuonPhoBien = (huong) => dayPhoBien.scrollBy({ left: huong * dayPhoBien.clientWidth * 0.8, behavior: "smooth" });
nutTruoc.addEventListener("click", () => cuonPhoBien(-1));
nutSau.addEventListener("click", () => cuonPhoBien(1));
dayPhoBien.addEventListener("scroll", capNhatNutCuon, { passive: true });
window.addEventListener("resize", capNhatNutCuon);

async function khoiTao() {
  // Đường dẫn cũ "/?di=…&den=…&ngay=…" (liên kết đã chia sẻ/lưu) → chuyển sang trang kết quả
  const q = new URLSearchParams(location.search);
  if (q.get("di") && q.get("den")) {
    location.replace(TRANG_KET_QUA + location.search);
    return;
  }

  oNgay.min = homNayVN();
  datNgay(homNayVN());

  // Từ giỏ hàng ở trang khác sang: mở thẳng lượt đặt cần hoàn tất (?tiep-tuc=MÃ_ĐẶT_CHỖ)
  const maTiepTuc = q.get("tiep-tuc");
  if (maTiepTuc && DA_DANG_NHAP_KHACH()) {
    history.replaceState(null, "", location.pathname);
    moTiepDatCho(maTiepTuc);
  }
  taiTuyenPhoBien();
  await taiKhuVuc();
}

khoiTao();
