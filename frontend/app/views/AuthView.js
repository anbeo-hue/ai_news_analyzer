/* Đăng nhập (2 vai trò), đăng ký, quên mật khẩu 4 bước */
(function (A) {
  const { $, $$ } = A.U;

  /* Ô nhập có nhãn gắn đúng id; dòng lỗi (.er) đứng ngay sau ô để Validator ghi lỗi vào */
  const field = (id, label, attrs) => `
    <label for="${id}">${label}</label>
    <input id="${id}" ${attrs} aria-describedby="${id}-er">
    <div class="er" id="${id}-er" aria-live="polite"></div>`;

  /* Ô mật khẩu kèm nút Hiện/Ẩn */
  const password = (id, label, placeholder) => `
    <label for="${id}">${label}</label>
    <div class="pw">
      <input id="${id}" name="p" type="password" placeholder="${placeholder}" aria-describedby="${id}-er">
      <button type="button" data-action="eye" aria-label="Hiện mật khẩu" aria-controls="${id}" aria-pressed="false">Hiện</button>
    </div>
    <div class="er" id="${id}-er" aria-live="polite"></div>`;

  const EMAIL = 'name="e" type="email" autocomplete="email" spellcheck="false" placeholder="ban@email.com"';

  A.Views.Auth = {
    login(role) {
      const admin = role === "admin";
      const tab = (r, text) =>
        `<button type="button" role="tab" aria-selected="${role === r}" class="${role === r ? "on" : ""}" data-action="role" data-r="${r}">${text}</button>`;
      return `<div class="auth"><div class="box">
  <h1 class="t">Đăng nhập</h1>
  <p class="mut">Chọn loại tài khoản để tiếp tục</p>
  <div class="tabs seg" id="rt" role="tablist" aria-label="Loại tài khoản">
    ${tab("user", "Người dùng")}${tab("admin", "Quản trị viên")}
  </div>
  <form id="f-login" data-form="login" novalidate>
    ${field("lg-e", "Email", EMAIL)}
    ${password("lg-p", "Mật khẩu", "Nhập mật khẩu")}
    <div class="row opts">
      <label class="chk"><input type="checkbox" name="r"> Ghi nhớ tôi</label>
      ${A.config.forgotPassword ? `<a class="lnk" href="#forgot">Quên mật khẩu?</a>` : ""}
    </div>
    <button class="btn full act">Đăng nhập</button>
  </form>
  <p class="mut note" id="dm">Tài khoản demo: ${admin ? "admin@ainews.vn / admin123" : "user@ainews.vn / user1234"} · <button type="button" class="lnk" data-action="demo">Điền sẵn</button></p>
  ${
    admin
      ? ""
      : `<div class="or">hoặc</div>
  <button type="button" class="btn ghost full" data-action="gg">Tiếp tục với Google</button>
  <p class="mut alt">Chưa có tài khoản? <a class="lnk" href="#register">Đăng ký</a></p>`
  }
</div></div>`;
    },

    register() {
      return `<div class="auth"><div class="box">
  <h1 class="t">Tạo tài khoản</h1>
  <p class="mut">Lưu lịch sử và theo dõi các bài đã phân tích</p>
  <form id="f-reg" data-form="reg" novalidate>
    ${field("rg-n", "Họ và tên", 'name="n" autocomplete="name" placeholder="Nguyễn Văn A"')}
    ${field("rg-e", "Email", EMAIL)}
    ${password("rg-p", "Mật khẩu", "Ít nhất 8 ký tự")}
    ${field("rg-c", "Nhập lại mật khẩu", 'name="c" type="password" autocomplete="new-password"')}
    <label class="chk"><input type="checkbox" name="t" aria-describedby="rg-t-er"> Tôi đồng ý với điều khoản sử dụng</label>
    <div class="er" id="rg-t-er" aria-live="polite"></div>
    <button class="btn full act">Đăng ký</button>
  </form>
  <p class="mut alt">Đã có tài khoản? <a class="lnk" href="#login">Đăng nhập</a></p>
</div></div>`;
    },

    forgot() {
      return `<div class="auth"><div class="box">
  <h1 class="t">Quên mật khẩu</h1>
  <div class="stp" id="sp" aria-hidden="true"><b></b><b></b><b></b></div>

  <div data-s="1">
    <p class="mut">Nhập email đã đăng ký, chúng tôi sẽ gửi mã xác nhận 6 số.</p>
    <form id="f-fg1" data-form="fg1" novalidate>
      ${field("fg-e", "Email", EMAIL)}
      <button class="btn full act">Gửi mã xác nhận</button>
    </form>
  </div>

  <div data-s="2" hidden>
    <p class="mut">Nhập mã đã gửi tới email của bạn (mã demo: 123456).</p>
    <form id="f-fg2" data-form="fg2" novalidate>
      ${field("fg-c", "Mã xác nhận", 'name="c" maxlength="6" inputmode="numeric" autocomplete="one-time-code" spellcheck="false" placeholder="000000"')}
      <button class="btn full act">Xác nhận</button>
    </form>
    <p class="mut note">Chưa nhận được? <button type="button" class="lnk" data-action="resend">Gửi lại mã</button></p>
  </div>

  <div data-s="3" hidden>
    <form id="f-fg3" data-form="fg3" novalidate>
      ${field("fg-p", "Mật khẩu mới", 'name="p" type="password" autocomplete="new-password" placeholder="Ít nhất 8 ký tự"')}
      ${field("fg-c2", "Nhập lại mật khẩu", 'name="c" type="password" autocomplete="new-password"')}
      <button class="btn full act">Đặt lại mật khẩu</button>
    </form>
  </div>

  <div data-s="4" hidden class="ok">
    <svg class="ic big" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-check"/></svg>
    <h2>Đã đặt lại mật khẩu</h2>
    <p class="mut">Bạn có thể đăng nhập bằng mật khẩu mới.</p>
    <a class="btn act" href="#login">Đăng nhập</a>
  </div>

  <p class="mut alt"><a class="lnk" href="#login">Quay lại đăng nhập</a></p>
</div></div>`;
    },

    forgotStep(n) {
      $$("[data-s]").forEach((x) => (x.hidden = x.dataset.s != n));
      $$("#sp b").forEach((b, i) => b.classList.toggle("on", i < Math.min(n, 3)));
    },

    fillDemo(role) {
      const f = $("#f-login");
      const admin = role === "admin";
      f.e.value = admin ? "admin@ainews.vn" : "user@ainews.vn";
      f.p.value = admin ? "admin123" : "user1234";
    },

    passwordError(f, message) {
      f.p.classList.add("bad");
      f.p.setAttribute("aria-invalid", "true");
      f.p.closest(".pw").nextElementSibling.textContent = message;
    },

    togglePassword(btn) {
      const input = btn.previousElementSibling;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Ẩn" : "Hiện";
      btn.setAttribute("aria-pressed", show);
      btn.setAttribute("aria-label", show ? "Ẩn mật khẩu" : "Hiện mật khẩu");
    },
  };
})(window.App);
