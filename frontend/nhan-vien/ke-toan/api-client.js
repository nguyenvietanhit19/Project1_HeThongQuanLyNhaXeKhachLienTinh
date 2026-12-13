/*
 * Client gọi API cho các trang Kế toán — riêng của vai trò này (mỗi vai trò tự giữ bản của mình,
 * cùng nội dung với frontend/nhan-vien/quan-li-nhan-su/api-client.js).
 */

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
    // detail của lỗi 422 (FastAPI) là một MẢNG, không đưa thẳng vào Error kẻo hiện "[object Object]"
    const loi = new Error(data.loi || (typeof data.detail === "string" ? data.detail : "") || "Có lỗi xảy ra, thử lại sau");
    loi.status = res.status;  // trang kế toán: 409 (người khác vừa thao tác) → tải lại hộp chi tiết
    throw loi;
  }
  return data;
}

function apiGet(duong_dan) {
  return apiFetch(duong_dan);
}

function apiPost(duong_dan, body) {
  return apiFetch(duong_dan, { method: "POST", body: JSON.stringify(body ?? {}) });
}

function apiPut(duong_dan, body) {
  return apiFetch(duong_dan, { method: "PUT", body: JSON.stringify(body ?? {}) });
}
