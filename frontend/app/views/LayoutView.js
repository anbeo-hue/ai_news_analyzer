/* Khung trang: header (menu theo vai trò, nút Đăng nhập chia Người dùng/Quản trị viên), footer, toast,
   vùng nội dung #app, tiêu đề tab và focus khi đổi trang. */
(function (A) {
  const { $, $$, esc } = A.U;
  const I = (n) => A.Views.UI.I(n);
  let toastTimer;

  /* Tiêu đề tab trình duyệt theo từng trang ("" = tiêu đề mặc định của trang chủ) */
  const TITLES = {
    home: "",
    login: "Đăng nhập",
    "login-admin": "Đăng nhập quản trị",
    register: "Đăng ký",
    forgot: "Quên mật khẩu",
    result: "Kết quả phân tích",
    dashboard: "Dashboard",
    history: "Lịch sử phân tích",
    bookmarks: "Bài viết đã lưu",
    reports: "Báo cáo của tôi",
    profile: "Hồ sơ cá nhân",
    admin: "Tổng quan hệ thống",
    "admin-users": "Quản lý người dùng",
    "admin-articles": "Quản lý bài viết",
    "admin-sources": "Quản lý nguồn tin",
    "admin-categories": "Quản lý chuyên mục",
    "admin-reports": "Quản lý báo cáo",
  };

  /* Một mục trong menu xổ xuống: icon + tiêu đề + mô tả */
  const menuItem = (tag, attrs, icon, title, sub) =>
    `<${tag} ${attrs}>${I(icon)}<div><b>${title}</b><span>${sub}</span></div></${tag}>`;

  /* Menu tài khoản khi đã đăng nhập */
  const userMenu = (user, isAdmin) => `<div class="dd">
      <button type="button" class="btn ghost" data-action="dd" aria-haspopup="true" aria-expanded="false">
        <span class="av" aria-hidden="true">${esc(user.full_name[0].toUpperCase())}</span>
        ${esc(isAdmin ? user.full_name : user.full_name.split(" ").pop())}${I("chev")}
      </button>
      <div class="menu">
        ${isAdmin ? "" : menuItem("a", 'href="#profile"', "user", "Hồ sơ cá nhân", "Thông tin và mật khẩu")}
        ${menuItem("button", 'type="button" data-action="out"', "out", "Đăng xuất", `${isAdmin ? "Quản trị viên" : "Người dùng"} · ${esc(user.email)}`)}
      </div>
    </div>`;

  /* Nút Đăng nhập (chọn vai trò) + Đăng ký khi chưa đăng nhập */
  const guestMenu = () => `<div class="dd">
      <button type="button" class="btn" data-action="dd" aria-haspopup="true" aria-expanded="false">Đăng nhập${I("chev")}</button>
      <div class="menu">
        ${menuItem("a", 'href="#login"', "user", "Người dùng", "Phân tích, lưu và báo cáo bài viết")}
        ${menuItem("a", 'href="#login-admin"', "shield", "Quản trị viên", "Quản lý người dùng, nguồn tin, báo cáo")}
        <div class="mf">Chưa có tài khoản? <a href="#register" class="lnk">Đăng ký</a></div>
      </div>
    </div>
    <a class="btn ghost" href="#register">Đăng ký</a>`;

  A.Views.Layout = {
    mount(html) {
      $("#app").innerHTML = `<section class="page">${html}</section>`;
      /* Vừa chuyển trang danh sách: focus và cuộn về vùng bảng, người dùng bàn phím khỏi Tab lại từ đầu trang */
      const R = A.Router,
        list = R.paged && $(".list-area");
      R.paged = false;
      if (list) {
        list.tabIndex = -1;
        list.focus({ preventScroll: true });
        list.scrollIntoView({ block: "start" });
      }
    },

    /* Menu theo vai trò: khách chỉ thấy Trang chủ; người dùng thấy các trang cá nhân; quản trị thấy Quản trị */
    header(user) {
      const isAdmin = !!user && user.role === "admin";
      const link = (h, t) => `<a href="#${h}" data-n="${h}">${t}</a>`;
      let nav = link("home", "Trang chủ");
      if (user && isAdmin) nav += link("admin", "Quản trị");
      if (user && !isAdmin)
        nav +=
          link("dashboard", "Dashboard") +
          link("history", "Lịch sử") +
          link("bookmarks", "Đã lưu") +
          link("reports", "Báo cáo");

      $("#header").innerHTML = `<div class="wrap nav">
        <a class="logo" href="#home" translate="no">AI News</a>
        <nav id="nv" aria-label="Điều hướng chính">${nav}</nav>
        <div id="au">${user ? userMenu(user, isAdmin) : guestMenu()}</div>
        <button type="button" class="burger" data-action="burger" aria-label="Mở menu" aria-controls="nv" aria-expanded="false">${I("menu")}</button>
      </div>`;
    },

    footer() {
      $("#footer").innerHTML = `<div class="wrap">
        <span class="fname" translate="no">AI News</span>
        <span>© 2026 AI News · Công cụ hỗ trợ kiểm chứng thông tin</span>
      </div>`;
    },

    setActive(h) {
      const key = h.startsWith("admin") ? "admin" : h;
      $$("#nv a").forEach((a) => {
        const on = a.dataset.n === key;
        a.classList.toggle("on", on);
        if (on) a.setAttribute("aria-current", "page");
        else a.removeAttribute("aria-current");
      });
    },

    toggleMenu(btn) {
      const dd = btn.closest(".dd");
      dd.classList.toggle("open");
      btn.setAttribute("aria-expanded", dd.classList.contains("open"));
    },

    closeMenus(except) {
      $$(".dd.open").forEach((dd) => {
        if (except && dd === except.closest(".dd")) return;
        dd.classList.remove("open");
        const btn = dd.querySelector('[data-action="dd"]');
        if (btn) btn.setAttribute("aria-expanded", "false");
      });
    },

    toggleNav() {
      const open = $("#nv").classList.toggle("open");
      const b = $(".burger");
      if (b) b.setAttribute("aria-expanded", open);
    },

    closeNav() {
      const n = $("#nv");
      if (n) n.classList.remove("open");
      const b = $(".burger");
      if (b) b.setAttribute("aria-expanded", "false");
    },

    setTitle(h) {
      const t = h in TITLES ? TITLES[h] : "Không tìm thấy trang";
      document.title = t ? t + " · AI News" : "AI News – Phân tích tin tức bằng AI";
    },

    focusMain() {
      const m = $("#app");
      if (m) m.focus({ preventScroll: true });
    },

    toast(message) {
      const t = $("#ts");
      t.textContent = message;
      t.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => t.classList.remove("show"), 2400);
    },

    notFound: () => `<div class="empty">
        <h1 class="t">Không tìm thấy trang</h1>
        <p>Đường dẫn bạn mở không tồn tại hoặc đã được chuyển đi.</p>
        <a class="btn" href="#home">Về trang chủ</a>
      </div>`,
  };
})(window.App);
