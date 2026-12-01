/* Hồ sơ cá nhân: sửa thông tin, đổi mật khẩu */
(function (A) {
  const { esc, fmt } = A.U;

  /* Một ô nhập có nhãn; dòng lỗi (.er) đứng ngay sau ô để Validator ghi lỗi vào */
  const field = (id, label, attrs) => `
    <label for="${id}">${label}</label>
    <input id="${id}" ${attrs} aria-describedby="${id}-er">
    <div class="er" id="${id}-er" aria-live="polite"></div>`;

  A.Views.Profile = {
    render(u) {
      const role = u.role === "admin" ? "Quản trị viên" : "Người dùng";
      return `
<header class="ph">
  <div><h1>Hồ sơ cá nhân</h1><p class="ph-sub">Thông tin và mật khẩu</p></div>
</header>
<div class="pf">
  <aside class="pf-id">
    <div class="av" id="pa" aria-hidden="true">${esc(u.full_name[0].toUpperCase())}</div>
    <b id="pn">${esc(u.full_name)}</b>
    <p class="mut" id="pe">${esc(u.email)}</p>
    <dl class="pf-meta">
      <div><dt>Vai trò</dt><dd>${role}</dd></div>
      <div><dt>Ngày tạo</dt><dd>${fmt(u.created_at)}</dd></div>
    </dl>
    <button type="button" class="btn red full" data-action="out">Đăng xuất</button>
  </aside>
  <div class="pf-forms">
    <section class="pf-sec" aria-labelledby="pf-info">
      <h2 id="pf-info">Thông tin cá nhân</h2>
      <form id="f-info" data-form="info" novalidate>
        <div class="two">
          <div>${field("pf-n", "Họ và tên", `name="n" autocomplete="name" value="${esc(u.full_name)}"`)}</div>
          <div>${field("pf-e", "Email", `name="e" type="email" autocomplete="email" spellcheck="false" value="${esc(u.email)}"`)}</div>
        </div>
        <button class="btn">Lưu thay đổi</button>
      </form>
    </section>
    <section class="pf-sec" aria-labelledby="pf-pass">
      <h2 id="pf-pass">Đổi mật khẩu</h2>
      <form id="f-pass" data-form="pass" novalidate>
        ${field("pf-o", "Mật khẩu hiện tại", `name="o" type="password" autocomplete="current-password"`)}
        <div class="two">
          <div>${field("pf-p", "Mật khẩu mới", `name="p" type="password" autocomplete="new-password"`)}</div>
          <div>${field("pf-c", "Nhập lại mật khẩu mới", `name="c" type="password" autocomplete="new-password"`)}</div>
        </div>
        <button class="btn">Cập nhật mật khẩu</button>
      </form>
    </section>
  </div>
</div>`;
    },
  };
})(window.App);
