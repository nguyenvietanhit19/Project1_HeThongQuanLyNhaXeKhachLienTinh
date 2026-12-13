/*
 * Hộp "Trả về xe gốc" (chốt 13/12/2026) — dùng ở Gán xe và Điều hành. Trước khi trả về, hiện đủ thông tin để đọc:
 *   - điều kiện CHẶN (xe gốc chưa sửa xong, sai vị trí, trùng lịch, thiếu nhân sự...) → nút xác nhận bị khóa;
 *   - xe gốc (trạng thái, văn phòng gốc, vị trí lúc khởi hành), tổ lái;
 *   - trả từ chu trình được chọn ĐẾN HẾT các chu trình sau còn chạy thay; chu trình sau bị chặn thì giữ xe chạy thay (liệt kê lý do),
 *     mỗi chu trình kèm vị trí xe gốc và các chuyến (số vé, số đơn — khách được báo đổi xe);
 *   - xe chạy thay sau đó: ở lại chạy chuyến kế tiếp, hay chạy về văn phòng gốc (tới khoảng mấy giờ);
 *   - các chu trình TRƯỚC đó của xe gốc vẫn chạy thay (không đụng tới).
 *
 *   const daTra = await TraXeGoc.mo(chuTrinhId);   // true nếu đã trả về thành công
 *
 * Dữ liệu: GET /dieu-do/chu-trinh/{id}/xe-thay-the/kiem-tra; thực hiện: DELETE /dieu-do/chu-trinh/{id}/xe-thay-the.
 * CSS: dieu-hanh.css (tiền tố txg-).
 */
const TraXeGoc = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const p2 = (n) => String(n).padStart(2, "0");
  function gio(iso) {
    if (!iso) return "";
    const d = new Date(new Date(iso).getTime() + 7 * 3600000);
    return `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())} ${p2(d.getUTCDate())}/${p2(d.getUTCMonth() + 1)}`;
  }
  const TRANG_THAI_XE = { hoat_dong: ["Hoạt động", "ok"], bao_tri: ["Đang bảo trì", "loi"], ngung_su_dung: ["Ngừng sử dụng", "loi"] };
  const CHUC_DANH = { tai_xe: "Tài xế", phu_xe: "Phụ xe" };
  let hop = null;

  function dung() {
    if (hop) return hop;
    hop = document.createElement("div");
    hop.className = "nv-modal-overlay";
    hop.hidden = true;
    hop.innerHTML = `<div class="nv-modal dd-hop txg" role="dialog" aria-modal="true" aria-labelledby="txg-tieu-de">
        <div class="nv-modal__header dd-hop__dau"><h2 id="txg-tieu-de">Trả về xe gốc</h2><button type="button" class="dd-hop__dong" aria-label="Đóng">×</button></div>
        <div class="nv-modal__body txg-than"></div>
        <div class="txg-chan">
          <span class="txg-loi" role="alert"></span>
          <button type="button" class="nv-btn-secondary txg-huy">Đóng</button>
          <button type="button" class="btn-primary txg-dong-y">Trả về xe gốc</button>
        </div>
      </div>`;
    document.body.appendChild(hop);
    return hop;
  }

  function veViTri(v) {
    const nguon = {
      sau_chuyen: `sau chuyến ${esc(v.chuyen_ma)}`,
      diem_goc: "điểm gốc của xe",
      ve_goc: `văn phòng gốc — có mặt từ ${esc(gio(v.tu_luc))}`,
      dang_ve_goc: `đang chạy về văn phòng gốc, tới khoảng ${esc(gio(v.tu_luc))}`,
    }[v.nguon] || "";
    return `<b>${esc(v.ten_diem)}</b> <span class="nv-text-phu">(${nguon})</span>
      <span class="txg-the txg-the--${v.dung_diem_xuat_phat ? "ok" : "loi"}">${v.dung_diem_xuat_phat ? "đúng" : "khác"} điểm xuất phát ${esc(v.ten_diem_xuat_phat)}</span>`;
  }

  const dsLyDo = (ds) => `<ul>${ds.map((l) => `<li>${esc(l.noi_dung)}</li>`).join("")}</ul>`;

  function veChuTrinh(ct, bienSoGoc) {
    const nhan = ct.tra_duoc
      ? `<span class="txg-the txg-the--ok">trả về xe ${esc(bienSoGoc)}</span>`
      : `<span class="txg-the txg-the--loi">${ct.duoc_chon ? "chưa trả về được" : "giữ xe chạy thay"}</span>`;
    const dau = ct.cac_chuyen[0];
    return `<section class="txg-ct${ct.tra_duoc ? "" : " txg-ct--chan"}">
      <h4 class="txg-ct__dau">Chu trình từ ${esc(gio(dau.gio_khoi_hanh))} · ${esc(dau.ten_diem_di)}${ct.duoc_chon ? ' <span class="nv-text-phu">(đang chọn)</span>' : ""} ${nhan}</h4>
      ${!ct.duoc_chon && ct.chan.length ? `<div class="txg-khoi txg-khoi--loi">${dsLyDo(ct.chan)}</div>` : ""}
      ${!ct.duoc_chon && ct.canh_bao.length ? `<div class="txg-khoi txg-khoi--canh">${dsLyDo(ct.canh_bao)}</div>` : ""}
      ${ct.vi_tri ? `<p class="txg-vi-tri">Xe gốc lúc ${esc(gio(ct.vi_tri.gio_xuat_phat))}: ${veViTri(ct.vi_tri)}</p>` : ""}
      <table class="txg-bang">
        <thead><tr><th>Chuyến</th><th>Khởi hành</th><th>Lộ trình</th><th>Đang chạy thay</th><th>Vé</th><th>Đơn hàng</th></tr></thead>
        <tbody>${ct.cac_chuyen.map((c) => `<tr>
          <td><span class="txg-ma">${esc(c.ma)}</span></td><td>${esc(gio(c.gio_khoi_hanh))}</td>
          <td>${esc(c.ten_diem_di)} → ${esc(c.ten_diem_den)}</td><td>${esc(c.bien_so_xe_thuc_te || "")}</td>
          <td>${c.so_ve}</td><td>${c.so_don}</td></tr>`).join("")}</tbody>
      </table>
    </section>`;
  }

  function ve(k) {
    const goc = k.xe_goc;
    const [ttTen, ttMau] = TRANG_THAI_XE[goc.trang_thai] || [goc.trang_thai, "loi"];
    const chan = k.chan.length ? `<div class="txg-khoi txg-khoi--loi"><b>Chưa trả về được:</b>${dsLyDo(k.chan)}</div>` : "";
    const canh = k.canh_bao.length ? `<div class="txg-khoi txg-khoi--canh"><b>Lưu ý:</b>${dsLyDo(k.canh_bao)}</div>` : "";
    const toLai = k.to_lai.length
      ? k.to_lai.map((n) => `<span class="txg-nguoi">${esc(CHUC_DANH[n.chuc_danh] || n.chuc_danh)} <b>${esc(n.ho_ten)}</b>${n.so_dien_thoai ? ` · ${esc(n.so_dien_thoai)}` : ""}</span>`).join("")
      : '<span class="nv-text-phu">Chưa có ai trong biên chế</span>';
    const traDuoc = k.cac_chu_trinh.filter((ct) => ct.tra_duoc);
    const giu = k.cac_chu_trinh.filter((ct) => !ct.tra_duoc && !ct.duoc_chon);
    const tongVe = traDuoc.reduce((s, ct) => s + ct.cac_chuyen.reduce((t, c) => t + c.so_ve, 0), 0);
    return `
      ${chan}${canh}
      <dl class="dd-ct__kv txg-kv">
        <dt>Xe gốc</dt><dd><b>${esc(goc.bien_so)}</b> <span class="txg-the txg-the--${ttMau}">${esc(ttTen)}</span>
          <span class="nv-text-phu">văn phòng gốc ${esc(goc.ten_diem_goc)}</span></dd>
        <dt>Tổ lái</dt><dd>${toLai}${goc.du_nhan_su ? "" : ' <span class="txg-the txg-the--loi">chưa đủ nhân sự</span>'}</dd>
      </dl>

      <h3 class="txg-muc">${k.co_the_tra
        ? `Trả về ${traDuoc.length} chu trình${giu.length ? `, ${giu.length} chu trình giữ xe chạy thay` : ""}`
        : "Chu trình đang chọn"}</h3>
      ${k.cac_chu_trinh.filter((ct) => k.co_the_tra || ct.duoc_chon).map((ct) => veChuTrinh(ct, goc.bien_so)).join("")}
      ${k.co_the_tra && tongVe ? `<p class="nv-text-phu">${tongVe} khách có vé sẽ được báo đổi xe.</p>` : ""}

      ${k.xe_thay.length ? `<h3 class="txg-muc">Xe chạy thay sau khi trả về</h3>
      ${k.xe_thay.map((x) => `<div class="txg-xe-thay">
        <b>${esc(x.bien_so)}</b>
        ${x.ve_goc
          ? `<span>chạy về văn phòng gốc <b>${esc(x.ten_diem_goc)}</b>${x.tu_diem ? ` từ ${esc(x.tu_diem)}` : ""}, tới khoảng <b>${esc(gio(x.toi_luc))}</b></span>`
          : `<span>ở lại chạy chuyến <b>${esc(x.chuyen_ke_tiep.ma)}</b> lúc ${esc(gio(x.chuyen_ke_tiep.gio_khoi_hanh))} từ ${esc(x.chuyen_ke_tiep.ten_diem_di)}</span>`}
      </div>`).join("")}` : ""}

      ${k.chu_trinh_truoc.length ? `
      <h3 class="txg-muc">Chu trình trước đó của xe ${esc(goc.bien_so)} vẫn chạy thay (${k.chu_trinh_truoc.length})</h3>
      <ul class="txg-ds">${k.chu_trinh_truoc.map((c) => `<li>
        <span class="txg-ma">${esc(c.ma)}</span> ${esc(gio(c.gio_khoi_hanh))} từ ${esc(c.ten_diem_di)} · ${esc(c.bien_so_xe_thuc_te || "")}
      </li>`).join("")}</ul>` : ""}`;
  }

  async function mo(chuTrinhId) {
    const h = dung();
    const than = h.querySelector(".txg-than");
    const nut = h.querySelector(".txg-dong-y");
    const loi = h.querySelector(".txg-loi");
    than.innerHTML = '<div class="dd-trong">Đang kiểm tra...</div>';
    loi.textContent = "";
    nut.disabled = true;
    nut.textContent = "Trả về xe gốc";
    h.hidden = false;
    return new Promise((resolve) => {
      const dong = (kq) => { h.hidden = true; resolve(kq); };
      h.onclick = (e) => { if (e.target === h || e.target.closest(".dd-hop__dong") || e.target.closest(".txg-huy")) dong(false); };
      apiGet(`/dieu-do/chu-trinh/${encodeURIComponent(chuTrinhId)}/xe-thay-the/kiem-tra`)
        .then((k) => {
          h.querySelector("#txg-tieu-de").textContent = `Trả về xe gốc ${k.xe_goc.bien_so}`;
          than.innerHTML = ve(k);
          nut.disabled = !k.co_the_tra;
          const n = k.cac_chu_trinh.filter((ct) => ct.tra_duoc).length;
          nut.textContent = k.co_the_tra && n > 1 ? `Trả về xe gốc (${n} chu trình)` : "Trả về xe gốc";
        })
        .catch((err) => { than.innerHTML = `<div class="text-error">${esc(err.message)}</div>`; });
      nut.onclick = async () => {
        nut.disabled = true;
        loi.textContent = "";
        try {
          await apiDelete(`/dieu-do/chu-trinh/${encodeURIComponent(chuTrinhId)}/xe-thay-the`);
          dong(true);
        } catch (err) {
          loi.textContent = err.message;
          nut.disabled = false;
        }
      };
    });
  }

  return { mo };
})();
