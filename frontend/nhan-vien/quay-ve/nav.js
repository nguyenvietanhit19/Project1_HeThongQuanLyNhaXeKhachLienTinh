const QV_MENU = [
  { label: "Thống kê", href: "/nhan-vien/quay-ve/thong-ke.html", icon: '<path d="M3 3v18h18"/><path d="m7 14 4-4 3 3 6-7"/>' },
  { label: "Bán vé", href: "/nhan-vien/quay-ve/ban-ve.html", icon: '<path d="M4 5h16v14H4z"/><path d="M8 9h8M8 13h5"/>' },
  { label: "Tra cứu / in vé", href: "/nhan-vien/quay-ve/tra-cuu-ve.html", icon: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>' },
];

const QV_SIDEBAR_KEY = "qv_sidebar_thu_gon";

function qvIcon(content, className = "") {
  return `<svg class="${className}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${content}</svg>`;
}

function renderQuayVeNav(active) {
  const sidebar = document.querySelector("#qv-nav");
  const name = localStorage.getItem("ho_ten") || "Nhân viên quầy vé";
  const initial = name.trim().split(/\s+/).slice(-1)[0]?.charAt(0).toUpperCase() || "?";
  sidebar.innerHTML = `
    <div class="nv-sidebar__brand">
      <button type="button" class="nv-sidebar__brand-mark" id="qv-sidebar-expand" aria-label="Mở rộng thanh bên" title="Mở rộng thanh bên">
        <img src="/shared/assets/logo-mark.png" alt="Logo GoBus" />
        ${qvIcon('<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>', "nv-sidebar__expand-icon")}
      </button>
      <span class="nv-sidebar__brand-text"><strong>GoBus</strong><em>Kết nối mọi hành trình</em></span>
      <button type="button" class="nv-sidebar__collapse" id="qv-sidebar-collapse" aria-label="Thu gọn thanh bên" title="Thu gọn thanh bên">
        ${qvIcon('<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>')}
      </button>
    </div>
    <div class="nv-sidebar__section-title">Danh mục quầy vé</div>
    <nav class="nv-sidebar__nav" aria-label="Chức năng quầy vé">
      ${QV_MENU.map(({ label, href, icon }) => `
        <a class="nv-sidebar__link${active === href ? " active" : ""}" href="${href}"${active === href ? ' aria-current="page"' : ""}>
          ${qvIcon(icon, "nv-sidebar__link-icon")}<span>${label}</span>
        </a>`).join("")}
    </nav>
    <div class="nv-sidebar__tai-khoan">
      <div class="nv-tk-menu" id="qv-account-menu" role="menu" hidden>
        <button type="button" class="nv-tk-menu__muc" id="qv-view-account" role="menuitem">
          ${qvIcon('<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>')}
          Xem chi tiết tài khoản
        </button>
        <button type="button" class="nv-tk-menu__muc nv-tk-menu__muc--nguy" id="qv-logout" role="menuitem">
          ${qvIcon('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5M21 12H9"/>')}
          Đăng xuất
        </button>
      </div>
      <button type="button" class="nv-tk-nut" id="qv-account-button" aria-haspopup="menu" aria-controls="qv-account-menu" aria-expanded="false">
        <span class="nv-tk-nut__avatar">${escapeHtml(initial)}</span>
        <span class="nv-tk-nut__ten"><strong>${escapeHtml(name)}</strong><em>Nhân viên quầy vé</em></span>
        ${qvIcon('<path d="M7 14l5-5 5 5"/>', "nv-tk-nut__mui")}
      </button>
    </div>`;

  const setCollapsed = (collapsed) => {
    sidebar.classList.toggle("is-thu-gon", collapsed);
    try {
      localStorage.setItem(QV_SIDEBAR_KEY, collapsed ? "1" : "0");
    } catch (_) {
      // Trình duyệt chặn lưu trữ: trạng thái vẫn áp dụng trong phiên này.
    }
  };
  try {
    sidebar.classList.toggle("is-thu-gon", localStorage.getItem(QV_SIDEBAR_KEY) === "1");
  } catch (_) {
    sidebar.classList.remove("is-thu-gon");
  }
  document.querySelector("#qv-sidebar-collapse").addEventListener("click", () => setCollapsed(true));
  document.querySelector("#qv-sidebar-expand").addEventListener("click", () => setCollapsed(false));

  const menu = document.querySelector("#qv-account-menu");
  const accountButton = document.querySelector("#qv-account-button");
  const closeMenu = () => {
    menu.hidden = true;
    accountButton.setAttribute("aria-expanded", "false");
  };
  accountButton.addEventListener("click", (event) => {
    event.stopPropagation();
    menu.hidden = !menu.hidden;
    accountButton.setAttribute("aria-expanded", String(!menu.hidden));
  });
  document.addEventListener("click", (event) => {
    if (!menu.hidden && !menu.contains(event.target)) closeMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeMenu();
  });
  document.querySelector("#qv-view-account").addEventListener("click", () => {
    closeMenu();
    qvShowAccountDetails(accountButton);
  });
  document.querySelector("#qv-logout").addEventListener("click", quayVeDangXuat);
}

// Hộp "Thông tin tài khoản": mã nhân viên, văn phòng; sửa họ tên / SĐT tại chỗ (email không sửa được), đổi mật khẩu.
// API dùng chung mọi vai trò: GET/PUT /auth/toi, PUT /auth/doi-mat-khau.
let qvAccountDialog = null;
let qvAccountRequestId = 0;
const qvAccount = { profile: null, office: null, editing: null, editError: "", notice: "", passwordOpen: false, noticeTimer: null };
const QV_ACCOUNT_FIELDS = {
  ho_ten: { label: "Họ và tên", type: "text", autocomplete: "name" },
  so_dien_thoai: { label: "Số điện thoại", type: "tel", autocomplete: "tel-national" },
};

function qvShowAccountDetails(returnFocusTo) {
  if (!qvAccountDialog) {
    qvAccountDialog = document.createElement("div");
    qvAccountDialog.className = "nv-modal-overlay";
    qvAccountDialog.hidden = true;
    qvAccountDialog.innerHTML = `
      <section class="nv-modal qv-profile-modal" role="dialog" aria-modal="true" aria-labelledby="qv-profile-title">
        <div class="nv-modal__header">
          <div class="nv-modal__header-icon">${qvIcon('<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>')}</div>
          <h2 id="qv-profile-title">Thông tin tài khoản</h2>
        </div>
        <div class="nv-modal__body" id="qv-profile-content" aria-live="polite"></div>
      </section>`;
    document.body.appendChild(qvAccountDialog);
    qvAccountDialog.addEventListener("click", (event) => {
      if (event.target === qvAccountDialog) qvCloseAccountDetails();
    });
    document.addEventListener("keydown", (event) => {
      if (qvAccountDialog.hidden) return;
      if (event.key === "Escape") {
        if (qvAccount.editing) {
          qvAccount.editing = null;
          qvAccount.editError = "";
          qvRenderAccount();
        } else qvCloseAccountDetails();
        return;
      }
      if (event.key !== "Tab") return;
      // Giữ phím Tab đi vòng trong hộp
      const focusable = [...qvAccountDialog.querySelectorAll("button:not([disabled]), input:not([disabled]):not([hidden])")]
        .filter((el) => !el.closest("[hidden]"));
      if (!focusable.length) return;
      const first = focusable[0], last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      else if (!qvAccountDialog.contains(document.activeElement)) { event.preventDefault(); first.focus(); }
    });
  }

  qvAccountDialog.returnFocusTo = returnFocusTo;
  qvAccountDialog.hidden = false;
  Object.assign(qvAccount, { editing: null, editError: "", notice: "", passwordOpen: false });
  const requestId = ++qvAccountRequestId;
  const content = qvAccountDialog.querySelector("#qv-profile-content");
  content.innerHTML = '<p class="qv-muted" role="status">Đang tải thông tin tài khoản…</p><div class="nv-modal__actions"><button type="button" class="nv-btn-secondary" data-account-close>Đóng</button></div>';
  content.querySelector("[data-account-close]").addEventListener("click", qvCloseAccountDetails);
  content.querySelector("[data-account-close]").focus();

  Promise.all([apiGet("/auth/toi"), apiGet("/quay-ve/van-phong-cua-toi").catch(() => null)])
    .then(([profile, office]) => {
      if (qvAccountDialog.hidden || requestId !== qvAccountRequestId) return;
      qvAccount.profile = profile;
      qvAccount.office = office;
      qvRenderAccount();
      content.querySelector("[data-account-close]")?.focus();
    })
    .catch((error) => {
      if (qvAccountDialog.hidden || requestId !== qvAccountRequestId) return;
      content.innerHTML = `<p class="qv-alert error" role="alert">${escapeHtml(error.message || "Không tải được thông tin tài khoản.")}</p><div class="nv-modal__actions"><button type="button" class="nv-btn-secondary" data-account-close>Đóng</button></div>`;
      content.querySelector("[data-account-close]").addEventListener("click", qvCloseAccountDetails);
    });
}

function qvRenderAccount() {
  const { profile, office, editing, editError, notice, passwordOpen } = qvAccount;
  const content = qvAccountDialog.querySelector("#qv-profile-content");
  const initial = profile.ho_ten?.trim().split(/\s+/).slice(-1)[0]?.charAt(0).toUpperCase() || "?";
  const joinedAt = profile.ngay_tao
    ? new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", day: "2-digit", month: "2-digit", year: "numeric" }).format(new Date(profile.ngay_tao))
    : "";
  const fixed = (label, value) => `<li class="tk-muc"><div class="tk-hang"><span class="tk-nhan">${label}</span><span class="tk-phai"><span class="tk-gia-tri">${escapeHtml(value || "—")}</span></span></div></li>`;
  const editable = (field) => {
    const meta = QV_ACCOUNT_FIELDS[field];
    const value = profile[field] || "";
    return `<li class="tk-muc" data-field="${field}">
      <div class="tk-hang">
        <span class="tk-nhan">${meta.label}</span>
        <span class="tk-phai">
          <span class="tk-gia-tri">${escapeHtml(value) || "—"}</span>
          <button type="button" class="tk-but" data-account-action="edit" aria-label="Sửa ${meta.label.toLowerCase()}" title="Sửa ${meta.label.toLowerCase()}">${qvIcon('<path d="M4 20h4L19 9l-4-4L4 16v4Z"/><path d="M13.5 6.5l4 4"/>')}</button>
        </span>
      </div>
      ${editing === field ? `<div class="tk-sua">
        <input class="input-field" type="${meta.type}" id="qv-account-${field}" value="${escapeHtml(value)}" maxlength="${field === "so_dien_thoai" ? 16 : 100}" autocomplete="${meta.autocomplete}" aria-label="${meta.label} mới"${field === "so_dien_thoai" ? ' inputmode="tel"' : ""} />
        ${editError ? `<div class="text-error" role="alert">${escapeHtml(editError)}</div>` : ""}
        <div class="tk-sua__nut">
          <button type="button" class="nv-btn-secondary" data-account-action="cancel">Hủy</button>
          <button type="button" class="btn-primary" data-account-action="save">Lưu</button>
        </div>
      </div>` : ""}
    </li>`;
  };
  content.innerHTML = `
    <div class="tk-avatar" aria-hidden="true">${escapeHtml(initial)}</div>
    ${notice ? `<div class="tk-bao-ok" role="status">${escapeHtml(notice)}</div>` : ""}
    <ul class="tk-ds">
      ${fixed("Mã nhân viên", profile.ma)}
      ${editable("ho_ten")}
      ${editable("so_dien_thoai")}
      ${fixed("Email", profile.email)}
      ${fixed("Vai trò", "Nhân viên quầy vé")}
      ${fixed("Văn phòng", office?.ten)}
      ${fixed("Địa chỉ văn phòng", office?.dia_chi)}
      ${fixed("Ngày tham gia", joinedAt)}
    </ul>
    <button type="button" class="tk-doi-mk-nut" id="qv-account-password-toggle" aria-expanded="${passwordOpen}" aria-controls="qv-account-password">Đổi mật khẩu <span aria-hidden="true">${passwordOpen ? "▴" : "▾"}</span></button>
    <form class="tk-doi-mk" id="qv-account-password" novalidate ${passwordOpen ? "" : "hidden"}>
      <label class="nv-label" for="qv-account-pw-old">Mật khẩu hiện tại</label>
      <input class="input-field" type="password" id="qv-account-pw-old" autocomplete="current-password" />
      <label class="nv-label" for="qv-account-pw-new">Mật khẩu mới</label>
      <input class="input-field" type="password" id="qv-account-pw-new" autocomplete="new-password" placeholder="Tối thiểu 6 ký tự" />
      <label class="nv-label" for="qv-account-pw-again">Nhập lại mật khẩu mới</label>
      <input class="input-field" type="password" id="qv-account-pw-again" autocomplete="new-password" />
      <div class="text-error" id="qv-account-pw-error" role="alert" hidden></div>
      <div class="nv-modal__actions"><button type="submit" class="btn-primary">Cập nhật mật khẩu</button></div>
    </form>
    <div class="nv-modal__actions tk-chan"><button type="button" class="nv-btn-secondary" data-account-close>Đóng</button></div>`;

  content.querySelector("[data-account-close]").addEventListener("click", qvCloseAccountDetails);
  content.querySelectorAll("[data-account-action]").forEach((button) => {
    const field = button.closest("[data-field]").dataset.field;
    button.addEventListener("click", () => {
      const action = button.dataset.accountAction;
      if (action === "edit") Object.assign(qvAccount, { editing: field, editError: "", notice: "" });
      else if (action === "cancel") Object.assign(qvAccount, { editing: null, editError: "" });
      else return qvSaveAccountField(field);
      qvRenderAccount();
    });
  });
  const input = content.querySelector(".tk-sua input");
  if (input) {
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); qvSaveAccountField(editing); }
    });
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }
  content.querySelector("#qv-account-password-toggle").addEventListener("click", () => {
    qvAccount.passwordOpen = !qvAccount.passwordOpen;
    qvRenderAccount();
    if (qvAccount.passwordOpen) content.querySelector("#qv-account-pw-old").focus();
  });
  content.querySelector("#qv-account-password").addEventListener("submit", qvChangePassword);
}

async function qvSaveAccountField(field) {
  const content = qvAccountDialog.querySelector("#qv-profile-content");
  const value = content.querySelector(`#qv-account-${field}`).value.trim();
  if (value === (qvAccount.profile[field] || "")) {
    Object.assign(qvAccount, { editing: null, editError: "" });
    return qvRenderAccount();
  }
  if (field === "ho_ten" && value.length < 2) {
    qvAccount.editError = "Họ và tên cần ít nhất 2 ký tự.";
    return qvRenderAccount();
  }
  if (field === "so_dien_thoai" && !value) {
    qvAccount.editError = "Số điện thoại không được để trống.";
    return qvRenderAccount();
  }
  const saveButton = content.querySelector('[data-account-action="save"]');
  if (saveButton) saveButton.disabled = true;
  try {
    await apiPut("/auth/toi", { [field]: value });
    qvAccount.profile = await apiGet("/auth/toi"); // lấy lại để hiện đúng giá trị đã chuẩn hóa (VD số điện thoại)
    if (field === "ho_ten") qvUpdateSidebarName(qvAccount.profile.ho_ten);
    Object.assign(qvAccount, { editing: null, editError: "", notice: "Đã lưu thay đổi." });
    clearTimeout(qvAccount.noticeTimer);
    qvAccount.noticeTimer = setTimeout(() => {
      qvAccount.notice = "";
      if (!qvAccountDialog.hidden && !qvAccount.editing && !qvAccount.passwordOpen) qvRenderAccount();
    }, 2500);
  } catch (error) {
    qvAccount.editError = error.message || "Không lưu được thay đổi.";
  }
  if (!qvAccountDialog.hidden) qvRenderAccount();
}

function qvUpdateSidebarName(name) {
  try { localStorage.setItem("ho_ten", name); } catch (_) { /* vẫn cập nhật trên trang */ }
  const button = document.querySelector("#qv-account-button");
  if (!button) return;
  button.querySelector(".nv-tk-nut__ten strong").textContent = name;
  button.querySelector(".nv-tk-nut__avatar").textContent = name.trim().split(/\s+/).slice(-1)[0]?.charAt(0).toUpperCase() || "?";
}

async function qvChangePassword(event) {
  event.preventDefault();
  const content = qvAccountDialog.querySelector("#qv-profile-content");
  const errorBox = content.querySelector("#qv-account-pw-error");
  const showError = (message) => { errorBox.textContent = message; errorBox.hidden = !message; };
  showError("");
  const oldPassword = content.querySelector("#qv-account-pw-old").value;
  const newPassword = content.querySelector("#qv-account-pw-new").value;
  const again = content.querySelector("#qv-account-pw-again").value;
  if (!oldPassword || !newPassword) return showError("Vui lòng nhập đủ mật khẩu hiện tại và mật khẩu mới.");
  if (newPassword.length < 6) return showError("Mật khẩu mới cần tối thiểu 6 ký tự.");
  if (newPassword !== again) return showError("Mật khẩu nhập lại chưa khớp.");
  const submit = content.querySelector('#qv-account-password [type="submit"]');
  submit.disabled = true;
  try {
    await apiPut("/auth/doi-mat-khau", { mat_khau_cu: oldPassword, mat_khau_moi: newPassword });
    Object.assign(qvAccount, { passwordOpen: false, notice: "Đổi mật khẩu thành công." });
    qvRenderAccount();
  } catch (error) {
    submit.disabled = false;
    showError(error.message || "Không đổi được mật khẩu.");
  }
}

function qvCloseAccountDetails() {
  if (!qvAccountDialog || qvAccountDialog.hidden) return;
  qvAccountRequestId += 1;
  qvAccountDialog.hidden = true;
  qvAccountDialog.returnFocusTo?.focus();
}

function qvPageHeader(title, description = "") {
  const header = document.querySelector("#qv-header");
  const heading = header?.querySelector("h1");
  if (!heading) return;

  header.classList.add("qv-topbar");
  let identity = header.querySelector(".qv-topbar__identity");
  if (!identity) {
    identity = document.createElement("div");
    identity.className = "qv-topbar__identity";
    const mark = document.createElement("span");
    mark.className = "qv-topbar__mark";
    mark.setAttribute("aria-hidden", "true");
    const copy = document.createElement("div");
    copy.className = "qv-topbar__copy";
    const eyebrow = document.createElement("span");
    eyebrow.className = "qv-topbar__eyebrow";
    eyebrow.textContent = "GOBUS  /  QUẦY VÉ";
    const subtitle = document.createElement("p");
    subtitle.className = "qv-topbar__subtitle";
    copy.append(eyebrow, heading, subtitle);
    identity.append(mark, copy);
    header.prepend(identity);

    const date = document.createElement("time");
    date.className = "qv-topbar__date";
    date.innerHTML = `${qvIcon('<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4m8-4v4"/>')}<span></span>`;
    date.querySelector("span").textContent = new Intl.DateTimeFormat("vi-VN", {
      timeZone: "Asia/Ho_Chi_Minh", weekday: "long", day: "2-digit", month: "2-digit", year: "numeric",
    }).format(new Date());
    header.insertBefore(date, header.querySelector(".nv-bell"));
  }

  const page = QV_MENU.find(item => item.label === title);
  identity.querySelector(".qv-topbar__mark").innerHTML = qvIcon(page?.icon || '<rect x="4" y="4" width="16" height="16" rx="3"/>');
  heading.textContent = title;
  const subtitle = identity.querySelector(".qv-topbar__subtitle");
  subtitle.textContent = description;
  subtitle.hidden = !description;
}
