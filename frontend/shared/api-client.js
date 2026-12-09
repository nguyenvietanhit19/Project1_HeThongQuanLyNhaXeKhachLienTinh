/*
 * Client gọi API dùng chung cho mọi trang — người 1 xây, xem CONTRIBUTING.md mục 6.
 * Ai cần gọi API chỉ dùng apiGet/apiPost/apiPut, không tự viết lại fetch() + token.
 */

// Tự nhận diện môi trường qua hostname — không cần build step/bundler
// (ARCHITECTURE.md mục 1: frontend là HTML/JS tĩnh, không qua build).
// Mở bằng IP nội bộ (VD điện thoại cùng Wi-Fi quét QR thử ở bản dev) → backend dev trên cùng máy, giống gui-hang/api-client.js.
const API_BASE_URL = (["localhost", "127.0.0.1"].includes(location.hostname) || /^\d+\.\d+\.\d+\.\d+$/.test(location.hostname))
  ? `http://${location.hostname}:8000`
  : "https://nha-xe-khach-backend.onrender.com";

async function apiFetch(duong_dan, tuy_chon = {}) {
  const token = localStorage.getItem("token");
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(tuy_chon.headers || {}),
  };

  const res = await fetch(`${API_BASE_URL}${duong_dan}`, { ...tuy_chon, headers });
  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    throw new Error(data.loi || data.detail || "Có lỗi xảy ra, thử lại sau");
  }
  return data;
}

function apiGet(duong_dan) {
  return apiFetch(duong_dan);
}

function apiPost(duong_dan, body) {
  return apiFetch(duong_dan, { method: "POST", body: JSON.stringify(body) });
}

function apiPut(duong_dan, body) {
  return apiFetch(duong_dan, { method: "PUT", body: JSON.stringify(body) });
}
