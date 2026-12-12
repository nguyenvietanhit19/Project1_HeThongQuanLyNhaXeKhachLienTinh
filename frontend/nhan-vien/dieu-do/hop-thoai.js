/*
 * Hộp hỏi / xác nhận / báo lỗi dùng chung cho các trang điều độ viên — thay cho prompt() / confirm() / alert() của trình duyệt
 * (khó đọc, không xuống dòng gọn, không kiểm tra nhập được). Chốt 12/12/2026.
 *
 *   const kq = await HopThoai.hoi({
 *     tieuDe: "Báo hoãn chuyến T002-...",
 *     moTa: ["Khách có vé sẽ được báo.", "..."],          // các dòng giải thích (chữ thường, tự thoát HTML)
 *     canhBao: "Không hoàn tác được.",                   // khung đỏ (tùy chọn)
 *     truong: [{ ten: "ly_do", nhan: "Lý do", kieu: "textarea" | "text" | "gio", batBuoc: true, goiY: "VD: ...", toiDa: 300 }],
 *     camKet: "Tôi đã kiểm tra, chuyến thật sự không thể chạy",  // ô tích bắt buộc trước khi bấm (thao tác nặng)
 *     nhanXacNhan: "Báo hoãn", nguy: true,               // nguy = nút đỏ
 *   });                                                  // → { ly_do: "..." } hoặc null nếu đóng / Hủy
 *   await HopThoai.xacNhan({ tieuDe, moTa, nhanXacNhan, nguy })   // → true / false
 *   await HopThoai.bao("Nội dung lỗi", "Không thực hiện được")      // chỉ có nút Đóng
 */
const HopThoai = (() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let hop = null;
  let xong = null; // hàm resolve của lần hỏi đang mở

  function dung() {
    if (hop) return hop;
    hop = document.createElement("div");
    hop.className = "nv-modal-overlay ht-lop";
    hop.hidden = true;
    hop.innerHTML = `<div class="nv-modal ht-hop" role="dialog" aria-modal="true" aria-labelledby="ht-tieu-de">
        <form class="ht-form" novalidate>
          <div class="nv-modal__header"><h2 id="ht-tieu-de"></h2></div>
          <div class="nv-modal__body ht-than"></div>
          <div class="ht-chan">
            <button type="button" class="nv-btn-secondary ht-huy">Hủy</button>
            <button type="submit" class="btn-primary ht-dong-y">Đồng ý</button>
          </div>
        </form>
      </div>`;
    document.body.appendChild(hop);
    hop.addEventListener("click", (e) => { if (e.target === hop) dong(null); });
    hop.querySelector(".ht-huy").addEventListener("click", () => dong(null));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !hop.hidden) dong(null); });
    return hop;
  }

  function dong(giaTri) {
    if (!hop || hop.hidden) return;
    hop.hidden = true;
    const f = xong;
    xong = null;
    if (f) f(giaTri);
  }

  function htmlTruong(t, i) {
    const id = `ht-truong-${i}`;
    const nhan = `<label class="ht-nhan" for="${id}">${esc(t.nhan)}${t.batBuoc ? ' <b class="ht-bat-buoc">*</b>' : ' <small>(không bắt buộc)</small>'}</label>`;
    const chung = `id="${id}" name="${esc(t.ten)}" class="input-field ht-o" ${t.toiDa ? `maxlength="${t.toiDa}"` : ""} placeholder="${esc(t.goiY || "")}"`;
    if (t.kieu === "textarea") return `${nhan}<textarea ${chung} rows="3">${esc(t.giaTri || "")}</textarea>`;
    if (t.kieu === "gio") return `${nhan}<input type="time" ${chung} value="${esc(t.giaTri || "")}" />`;
    return `${nhan}<input type="text" ${chung} value="${esc(t.giaTri || "")}" autocomplete="off" />`;
  }

  /** Mở hộp; trả Promise kết quả. truong rỗng + chỉ 1 nút = hộp báo. */
  function hoi({ tieuDe, moTa = [], canhBao = "", truong = [], camKet = "", nhanXacNhan = "Đồng ý", nhanHuy = "Hủy", nguy = false, chiBao = false }) {
    if (xong) dong(null); // đang mở hộp khác thì đóng hộp cũ (coi như hủy)
    const h = dung();
    h.querySelector("#ht-tieu-de").textContent = tieuDe || "";
    const dongMoTa = Array.isArray(moTa) ? moTa : [moTa];
    h.querySelector(".ht-than").innerHTML = `
      ${dongMoTa.filter(Boolean).map((d) => `<p class="ht-mo-ta">${esc(d)}</p>`).join("")}
      ${canhBao ? `<div class="ht-canh-bao">${esc(canhBao)}</div>` : ""}
      ${truong.map((t, i) => `<div class="ht-nhom">${htmlTruong(t, i)}</div>`).join("")}
      ${camKet ? `<label class="ht-cam-ket"><input type="checkbox" class="ht-cam-ket__o" /> <span>${esc(camKet)}</span></label>` : ""}
      <div class="ht-loi" role="alert" hidden></div>`;
    const nutDongY = h.querySelector(".ht-dong-y");
    nutDongY.textContent = chiBao ? "Đóng" : nhanXacNhan;
    nutDongY.className = `${nguy ? "btn-primary ht-dong-y ht-dong-y--nguy" : "btn-primary ht-dong-y"}`;
    const nutHuy = h.querySelector(".ht-huy");
    nutHuy.textContent = nhanHuy;
    nutHuy.hidden = chiBao;
    const oCamKet = h.querySelector(".ht-cam-ket__o");
    const capNhatNut = () => { nutDongY.disabled = Boolean(oCamKet && !oCamKet.checked); };
    if (oCamKet) oCamKet.addEventListener("change", capNhatNut);
    capNhatNut();
    h.hidden = false;
    (h.querySelector(".ht-o") || nutDongY).focus();

    return new Promise((resolve) => {
      xong = resolve;
      h.querySelector(".ht-form").onsubmit = (e) => {
        e.preventDefault();
        if (chiBao) return dong(true);
        const kq = {};
        for (const [i, t] of truong.entries()) {
          const v = h.querySelector(`#ht-truong-${i}`).value.trim();
          if (t.batBuoc && !v) {
            const loi = h.querySelector(".ht-loi");
            loi.textContent = `Vui lòng nhập ${t.nhan.toLowerCase()}.`;
            loi.hidden = false;
            h.querySelector(`#ht-truong-${i}`).focus();
            return;
          }
          kq[t.ten] = v;
        }
        if (oCamKet && !oCamKet.checked) return;
        dong(truong.length ? kq : true);
      };
    });
  }

  const xacNhan = async (tuyChon) => (await hoi(tuyChon)) === true;
  const bao = (noiDung, tieuDe = "Không thực hiện được") => hoi({ tieuDe, moTa: [noiDung], chiBao: true });

  return { hoi, xacNhan, bao };
})();
