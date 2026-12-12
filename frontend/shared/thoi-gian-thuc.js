/*
 * Real-time theo chủ đề (chốt 12/12/2026) — dùng chung cho mọi trang. Nạp SAU api-client.js (cần API_BASE_URL).
 *
 * Máy chủ chỉ báo "có thay đổi" ở 1 chủ đề (không gửi dữ liệu): trang tự gọi lại API của mình (có kiểm tra quyền).
 * Chủ đề: "chuyen:<id>" (sơ đồ ghế, màn phụ xe), "tuyen:<id>" (trang Gán xe), "van_phong:<id>" (quầy vé, gửi hàng).
 *
 *   ThoiGianThuc.theoDoi("so-do", ["chuyen:" + id], () => taiLaiSoDo(), { ban: () => dangChonGhe });
 *   ThoiGianThuc.boTheoDoi("so-do");
 *
 * - Mỗi "khóa" là 1 chỗ theo dõi: gọi lại theoDoi cùng khóa = thay danh sách chủ đề (VD mở sang chuyến khác).
 * - Gộp: nhiều tín hiệu tới liền nhau → gọi hàm 1 lần (sau 600 ms).
 * - Không vẽ lại khi người dùng đang thao tác: đang mở hộp hỏi / đang gõ vào ô nhập, hoặc tuyChon.ban() trả true → hoãn,
 *   kiểm tra lại mỗi 1,5 giây, rảnh thì mới gọi.
 * - Rớt kết nối → tự nối lại (chờ tăng dần tới 30 giây); nối lại xong gọi mọi hàm 1 lần vì có thể đã lỡ tín hiệu.
 * - Có token thì gửi kèm (để máy chủ biết ai), không có vẫn kết nối được (khách chưa đăng nhập xem sơ đồ ghế).
 */
const ThoiGianThuc = (() => {
  const GOP_MS = 600;
  const HOAN_MS = 1500;
  const dangKy = new Map(); // khóa → { chuDe: Set, fn, ban, hen, choRanh }
  let ws = null;
  let lanThu = 0;
  let henNoiLai = null;
  let dangDong = false;
  let daTungMo = false;

  function tatCaChuDe() {
    const s = new Set();
    dangKy.forEach((d) => d.chuDe.forEach((c) => s.add(c)));
    return [...s];
  }

  function guiDangKy() {
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ theo_doi: tatCaChuDe() }));
  }

  // Người dùng đang thao tác: hộp hỏi đang mở, hoặc đang gõ trong ô nhập chữ
  function dangThaoTac() {
    if (document.querySelector(".ht-lop:not([hidden])")) return true;
    const el = document.activeElement;
    if (!el) return false;
    if (el.tagName === "TEXTAREA") return true;
    return el.tagName === "INPUT" && /^(text|search|tel|number|email|password|)$/i.test(el.type || "") && el.value !== "";
  }

  function goiKhiRanh(d) {
    clearTimeout(d.hen);
    d.hen = setTimeout(function thu() {
      if (dangThaoTac() || (d.ban && d.ban())) {
        d.hen = setTimeout(thu, HOAN_MS);
        return;
      }
      d.hen = null;
      try {
        d.fn();
      } catch (e) {
        console.error("Real-time: lỗi khi tải lại", e);
      }
    }, GOP_MS);
  }

  function nhanTin(e) {
    let tin;
    try { tin = JSON.parse(e.data); } catch (_) { return; }
    if (!tin || tin.loai !== "thay_doi" || !Array.isArray(tin.chu_de)) return;
    const den = new Set(tin.chu_de);
    dangKy.forEach((d) => {
      if ([...d.chuDe].some((c) => den.has(c))) goiKhiRanh(d);
    });
  }

  function noi() {
    if (dangDong || ws || !window.WebSocket || typeof API_BASE_URL === "undefined") return;
    if (!dangKy.size) return;
    const token = localStorage.getItem("token");
    let ket;
    try {
      ket = new WebSocket(`${API_BASE_URL.replace(/^http/, "ws")}/ws${token ? `?token=${encodeURIComponent(token)}` : ""}`);
    } catch (_) {
      return;
    }
    ws = ket;
    ket.onopen = () => {
      const laNoiLai = daTungMo;
      daTungMo = true;
      lanThu = 0;
      guiDangKy();
      if (laNoiLai) dangKy.forEach(goiKhiRanh); // lỡ tín hiệu trong lúc mất kết nối → tải lại 1 lần
    };
    ket.onmessage = nhanTin;
    ket.onclose = () => {
      if (ws === ket) ws = null;
      if (dangDong || !dangKy.size) return;
      lanThu += 1;
      // Token sai / hết hạn: máy chủ từ chối ngay — thử lại vài lần rồi thôi (trang vẫn có tải lại định kỳ / thủ công)
      if (lanThu > 8) return;
      henNoiLai = setTimeout(noi, Math.min(30000, 1000 * 2 ** lanThu));
    };
  }

  function theoDoi(khoa, chuDe, fn, tuyChon = {}) {
    const cu = dangKy.get(khoa);
    if (cu) clearTimeout(cu.hen);
    dangKy.set(khoa, { chuDe: new Set((chuDe || []).filter(Boolean)), fn, ban: tuyChon.ban || null, hen: null });
    if (ws) guiDangKy();
    else noi();
  }

  function boTheoDoi(khoa) {
    const d = dangKy.get(khoa);
    if (!d) return;
    clearTimeout(d.hen);
    dangKy.delete(khoa);
    guiDangKy();
  }

  window.addEventListener("pagehide", () => {
    dangDong = true;
    clearTimeout(henNoiLai);
    if (ws) ws.close(1000);
  });
  // Tab quay lại sau khi máy ngủ: nếu kết nối đã rớt mà đang chờ nối lại lâu thì nối ngay
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && !ws && dangKy.size && !dangDong) {
      clearTimeout(henNoiLai);
      lanThu = 0;
      noi();
    }
  });

  return { theoDoi, boTheoDoi, _dangThaoTac: dangThaoTac };
})();
