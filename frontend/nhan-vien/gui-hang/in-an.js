/* in-an.js — biên nhận, nhãn dán, phiếu bàn giao. */

let donDangIn = null;

function hienThiBienNhan(don) {
  donDangIn = don;
  const cod = laCod(don);
  datText("bnMaVanDon", don.ma_van_don);
  veMaQr("bnMaQr", don.ma_van_don);
  $("bnDaChinhSua").hidden = !(don.so_lan_chinh_sua > 0);
  datText("bnThoiGian", dinhDangThoiGian(don.ngay_tao));
  datText("bnDiemGui", don.ten_diem_gui || "--");
  datText("bnDiemGuiLienHe", [don.dia_chi_diem_gui, don.sdt_diem_gui ? `ĐT: ${don.sdt_diem_gui}` : ""].filter(Boolean).join(" · "));
  datText("bnNhanVien", don.ten_nhan_vien_gui ? `${don.ten_nhan_vien_gui}${don.ma_nhan_vien_gui ? ` (${don.ma_nhan_vien_gui})` : ""}` : "--");
  datText("bnHotline", SO_HOTLINE_NHA_XE);
  datText("bnDiemNhan", don.ten_diem_nhan || "--");
  datText("bnDiemNhanLienHe", [don.dia_chi_diem_nhan, don.sdt_diem_nhan ? `ĐT: ${don.sdt_diem_nhan}` : ""].filter(Boolean).join(" · "));
  datText("bnTuyen", don.ten_tuyen || "--");
  datText("bnNguoiGui", `${don.ten_nguoi_gui} (${don.sdt_nguoi_gui})`);
  datText("bnNguoiNhan", `${don.ten_nguoi_nhan} (${don.sdt_nguoi_nhan})`);
  datText("bnHang", moTaHang(don));
  datText("bnThanhToan", cod ? "Người nhận trả cước khi lấy hàng" : "Người gửi trả trước");
  datText("bnTienNhan", cod ? "NGƯỜI NHẬN TRẢ KHI LẤY:" : "ĐÃ THU CỦA NGƯỜI GỬI:");
  datText("bnTien", dinhDangTien(don.gia_cuoc));
  moModal("modalBienNhan");
}

function hienThiNhanDan(don) {
  donDangIn = don;
  datText("ndMaVanDon", don.ma_van_don);
  veMaQr("ndMaQr", don.ma_van_don);   // vẽ trước khi nhân bản nhãn theo kiện để mọi kiện đều có QR
  datText("ndDiemNhan", don.ten_diem_nhan || "--");
  datText("ndTuyen", `Tuyến: ${don.ten_tuyen || "--"}`);
  datText("ndNguoiNhan", don.ten_nguoi_nhan);
  datText("ndSdtNhan", `📞 ${don.sdt_nguoi_nhan}`);
  datText("ndLoaiHang", don.ten_loai_hang || "Hàng hóa");
  datText("ndMoTaHang", don.mo_ta_hang || "");
  $("ndMoTaHang").hidden = !don.mo_ta_hang;
  datText("ndCanNang", `⚖️ ${dinhDangKg(don.can_nang_kg)}${kichThuocHang(don)}`);
  datText("ndGuiTu", `Gửi từ: ${don.ten_diem_gui || "--"} · ${dinhDangThoiGian(don.ngay_tao)}`);
  const canhBao = canhBaoXepDo(don);
  datText("ndCanhBao", canhBao);
  $("ndCanhBao").hidden = !canhBao;

  const banner = $("ndThanhToan");
  const cod = laCod(don);
  banner.className = `label-payment-banner${cod ? " is-cod" : ""}`;
  banner.innerHTML = '<div class="label-payment-badge"></div><div class="label-cod-highlight"></div>';
  banner.firstElementChild.textContent = cod ? "🚚 THU CƯỚC KHI GIAO:" : "💵 ĐÃ THANH TOÁN CƯỚC TRƯỚC";
  banner.lastElementChild.textContent = cod ? dinhDangTien(don.gia_cuoc) : "Không thu thêm";
  nhanBanNhanTheoKien(soKien(don));
  moModal("modalNhanDan");
}

/** Cảnh báo xếp dỡ in to trên nhãn, theo loại hàng (khớp theo tên loại). */
function canhBaoXepDo(don) {
  const ten = don.ten_loai_hang || "";
  if (/dễ vỡ/i.test(ten)) return "⚠ HÀNG DỄ VỠ — NHẸ TAY, KHÔNG XẾP ĐÈ";
  if (/đông lạnh|thực phẩm/i.test(ten)) return "❄ HÀNG ĐÔNG LẠNH / THỰC PHẨM — TRÁNH NẮNG NÓNG, GIAO SỚM";
  return "";
}

/** Mỗi kiện 1 nhãn "KIỆN i/N", cùng mã vận đơn: giữ nhãn mẫu (đã điền) làm kiện 1, nhân bản cho các kiện sau.
 * Bản sao bỏ id để không trùng; mã vạch SVG đã vẽ được sao theo. Khi in, mỗi nhãn 1 trang. */
function nhanBanNhanTheoKien(n) {
  const vung = $("ndVungIn");
  const mau = vung.querySelector(".shipping-label-sticker");
  vung.querySelectorAll(".shipping-label-sticker--ban-sao").forEach(x => x.remove());
  const datKien = (nhan, i) => {
    const o = nhan.querySelector('[data-nhan="kien"]');
    o.hidden = n <= 1;
    o.textContent = n > 1 ? `KIỆN ${i}/${n}` : "";
  };
  datKien(mau, 1);
  for (let i = 2; i <= n; i++) {
    const banSao = mau.cloneNode(true);
    banSao.classList.add("shipping-label-sticker--ban-sao");
    banSao.querySelectorAll("[id]").forEach(x => x.removeAttribute("id"));
    datKien(banSao, i);
    vung.appendChild(banSao);
  }
  vung.classList.toggle("label-nhieu-kien", n > 1);
}

function hienThiPhieuBanGiao(don) {
  const cod = laCod(don);
  datText("pxMaVanDon", don.ma_van_don);
  veMaQr("pxMaQr", don.ma_van_don);
  datText("pxThoiGian", dinhDangThoiGian(don.ngay_giao));
  datText("pxVanPhong", don.ten_diem_nhan || "--");
  datText("pxNguoiNhan", `${don.ten_nguoi_nhan} (${don.sdt_nguoi_nhan})`);
  datText("pxHang", moTaHang(don));
  datText("pxCamKet", soKien(don) > 1
    ? `Người nhận đã kiểm tra và nhận đủ ${soKien(don)} kiện hàng.`
    : "Người nhận đã kiểm tra kiện hàng và nhận đủ.");
  datText("pxThanhToan", cod ? "Người nhận trả cước — thu tại quầy khi giao" : "Người gửi đã trả trước");
  datText("pxTienThu", cod ? dinhDangTien(don.gia_cuoc) : "0 đ");
  moModal("modalPhieuXuatKho");
}

