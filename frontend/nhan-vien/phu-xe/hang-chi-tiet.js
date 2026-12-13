/*
 * Khung "Chi tiết đơn hàng" cho màn thao tác của phụ xe (chuyen-dang-chay.html): bấm "Xem chi tiết" ở
 * 1 đơn hàng → hiện người gửi/nhận (có nút sao chép SĐT), tuyến, loại + cân nặng, cước và lịch sử trạng thái.
 * (Bỏ báo thất lạc / hư hỏng của phụ xe 12/12/2026: sự cố hàng xử lý bằng biên bản khiếu nại ở nhân viên gửi hàng.)
 *
 *   moChiTietHang(donHangId, chuyenId)
 *
 * Dữ liệu: GET /phu-xe/don-hang/{id}/chi-tiet. CSS: .modal-*, .tk-ho-so*, .info-list, .timeline-list, .badge*.
 */
(function () {
  const NHAN_HANG = {
    cho_van_chuyen: ["Chờ chất lên xe", "badge--cho"],
    da_len_xe: ["Đang trên xe", "badge--tren"],
    cho_lay: ["Đã dỡ tại VP nhận", "badge--xong"],
    da_giao: ["Đã giao", "badge--xong"],
    qua_han_luu_kho: ["Hàng tồn", "badge--loi"],
    da_huy: ["Đã hủy", "badge--loi"],
  };

  function esc(giaTri) {
    return String(giaTri ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function gio(iso) {
    return iso ? window.phuXe.ngayGio(iso) : "—";
  }

  function goi(sdt) {
    return window.sdtSaoChep(sdt);
  }

  function badge(trangThai) {
    const [ten, lop] = NHAN_HANG[trangThai] || [trangThai, ""];
    return `<span class="badge ${lop}">${esc(ten)}</span>`;
  }

  let overlay = null;
  let noiDung = null;

  function dung() {
    if (overlay) return;
    overlay = document.createElement("div");
    overlay.className = "modal-overlay";
    overlay.hidden = true;
    overlay.innerHTML = `
      <div class="modal-sheet" role="dialog" aria-modal="true">
        <div id="hct-noi-dung"></div>
        <button class="btn-confirm btn-confirm--outline btn-confirm--block" type="button" id="hct-dong">Đóng</button>
      </div>`;
    document.body.appendChild(overlay);
    noiDung = overlay.querySelector("#hct-noi-dung");
    overlay.querySelector("#hct-dong").addEventListener("click", dong);
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) dong();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !overlay.hidden) dong();
    });
  }

  function dong() {
    if (overlay) overlay.hidden = true;
  }

  // tuyChon.hanhDong = { nhan, hoi?, canhBao?, chay: () => Promise } → nút xác nhận (chất/dỡ) ngay trong khung chi tiết;
  // lỗi từ chay() hiện ngay trên nút, thành công thì đóng khung.
  window.moChiTietHang = async function (donHangId, chuyenId, tuyChon = {}) {
    dung();
    noiDung.innerHTML = '<p class="empty-state">Đang tải...</p>';
    overlay.hidden = false;
    try {
      const d = await apiGet(`/phu-xe/don-hang/${encodeURIComponent(donHangId)}/chi-tiet`);
      const lichSu = d.lich_su_trang_thai.length
        ? d.lich_su_trang_thai
            .map((m) => `<li><b>${esc(m.mo_ta || (NHAN_HANG[m.den_trang_thai] || [m.den_trang_thai])[0])}</b>
              <span class="sub sub--gio"><b>${gio(m.thoi_gian)}</b></span> <span class="sub">${esc(m.ten_nguoi_thuc_hien || "Hệ thống tự chuyển")}</span></li>`)
            .join("")
        : '<li class="sub">Chưa có mốc nào.</li>';
      noiDung.innerHTML = `
        <div class="tk-ho-so__dau">
          <div><h2>${esc(d.ma_van_don)}</h2>${badge(d.trang_thai)}</div>
        </div>
        ${d.mo_ta_trang_thai ? `<p class="sub sub--mo-ta">${esc(d.mo_ta_trang_thai)}</p>` : ""}
        <dl class="info-list">
          <dt>Người gửi</dt><dd>${esc(d.ten_nguoi_gui)}<br>${goi(d.sdt_nguoi_gui)}</dd>
          <dt>Người nhận</dt><dd>${esc(d.ten_nguoi_nhan)}<br>${goi(d.sdt_nguoi_nhan)}</dd>
          <dt>Tuyến</dt><dd>${esc(d.ten_tuyen || `${d.ten_diem_gui} → ${d.ten_diem_nhan}`)}</dd>
          <dt>Hàng</dt><dd>${esc(d.ten_loai_hang || "—")}${d.mo_ta_hang ? `: ${esc(d.mo_ta_hang)}` : ""}<br>${esc(d.can_nang_kg)}kg${Number(d.so_kien) > 1 ? ` · <b>${esc(d.so_kien)} kiện</b>` : ""}</dd>
          <dt>Cước</dt><dd>${Number(d.gia_cuoc || 0).toLocaleString("vi-VN")}đ<br>${d.phuong_thuc_thanh_toan === "cod_nguoi_nhan_tra" ? "Người nhận trả (COD)" : "Người gửi đã trả"}</dd>
          ${d.thoi_gian_den_diem_nhan ? `<dt>Dỡ xuống lúc</dt><dd>${gio(d.thoi_gian_den_diem_nhan)}</dd>` : ""}
        </dl>
        ${tuyChon.hanhDong ? `<button class="btn-primary" type="button" id="hct-hanh-dong" style="margin-bottom:8px;">${esc(tuyChon.hanhDong.nhan)}</button>` : ""}
        <h3 class="muc-nho">Hành trình đơn hàng</h3>
        ${d.hanh_trinh ? '<div id="hct-hanh-trinh"></div>' : `<ul class="timeline-list">${lichSu}</ul>`}`;
      if (d.hanh_trinh) HanhTrinhDon.gan(noiDung.querySelector("#hct-hanh-trinh"), d.hanh_trinh);
      const nut = noiDung.querySelector("#hct-hanh-dong");
      if (nut) {
        nut.addEventListener("click", async () => {
          const hd = tuyChon.hanhDong;
          if (hd.hoi && window.thongBao) {
            const dongY = await window.thongBao.xacNhan({ tieuDe: hd.tieuDe || "Xác nhận", noiDung: hd.canhBao ? `${hd.canhBao}

${hd.hoi}` : hd.hoi, nhan: hd.nhan, loai: hd.canhBao ? "canh-bao" : "thuong" });
            if (!dongY) return;
          }
          nut.disabled = true;
          try {
            await hd.chay();
            dong();
          } catch (err) {
            nut.disabled = false;
            nut.insertAdjacentHTML("beforebegin", `<div class="text-error">${esc(err.message)}</div>`);
          }
        });
      }
    } catch (err) {
      noiDung.innerHTML = `<p class="text-error">${esc(err.message)}</p>`;
    }
  };
})();
