/* Đăng nhập (user/admin), đăng ký, quên mật khẩu, đăng xuất */
(function (A) {
  const { Views: V, Session: S, Validator: Vd, Router: R } = A,
    toast = (m) => V.Layout.toast(m);
  const C = (A.Controllers.Auth = {
    role: "user",
    busy: false /* đang chờ máy chủ: chặn bấm gửi hai lần */,
    next: "" /* trang cần quay lại sau khi đăng nhập (ví dụ: trang chủ khi khách bấm Phân tích) */,
    init() {
      R.add("login", () => C.login("user"), { guest: true });
      R.add("login-admin", () => C.login("admin"), { guest: true });
      R.add("register", () => V.Layout.mount(V.Auth.register()), { guest: true });
      R.add("forgot", () => {
        if (!A.config.forgotPassword) return R.go("login"); /* chức năng đang tắt, xem core/app.js */
        V.Layout.mount(V.Auth.forgot());
        V.Auth.forgotStep(1);
      });
      A.Events.register({
        actions: {
          role: (el) => R.go(el.dataset.r === "admin" ? "login-admin" : "login"),
          demo: () => V.Auth.fillDemo(C.role),
          eye: (el) => V.Auth.togglePassword(el),
          gg: () => toast("Đăng nhập Google chỉ là bản demo"),
          resend: () => toast("Đã gửi lại mã xác nhận"),
          out: () => {
            S.logout();
            A.Controllers.Layout.render();
            toast("Đã đăng xuất");
            R.go("home");
          },
        },
        forms: {
          login: (f) => {
            if (C.busy || !Vd.check(f, { e: Vd.email, p: Vd.required("Vui lòng nhập mật khẩu") })) return;
            C.busy = true;
            A.Api.login(f.e.value.trim(), f.p.value)
              .then(({ token, user: u }) => {
                if (u.role !== C.role)
                  return toast(
                    C.role === "admin"
                      ? "Tài khoản này không có quyền quản trị"
                      : "Đây là tài khoản quản trị, hãy chọn tab Quản trị viên"
                  );
                S.login(u, token);
                A.Controllers.Layout.render();
                toast("Đăng nhập thành công");
                R.go(C.after());
              })
              /* 401: sai email/mật khẩu · 403: tài khoản bị khóa · còn lại: lỗi máy chủ */
              .catch((e) => (e.status === 401 ? V.Auth.passwordError(f, e.message) : toast(e.message)))
              .finally(() => (C.busy = false));
          },
          reg: (f) => {
            if (
              !Vd.check(f, {
                n: Vd.required("Vui lòng nhập họ tên"),
                e: Vd.email,
                p: Vd.password,
                c: Vd.same(f),
                t: (v) => (v ? "" : "Bạn cần đồng ý với điều khoản"),
              })
            )
              return;
            if (C.busy) return;
            C.busy = true;
            A.Api.register(f.n.value.trim(), f.e.value.trim(), f.p.value)
              .then(({ token, user }) => {
                S.login(user, token);
                A.Controllers.Layout.render();
                toast("Tạo tài khoản thành công");
                R.go(C.next ? C.after() : "dashboard");
              })
              /* 409: email đã dùng -> hiện lỗi ngay dưới ô email */
              .catch((e) => (e.status === 409 ? Vd.check(f, { e: () => e.message }) : toast(e.message)))
              .finally(() => (C.busy = false));
          },
          /* QUÊN MẬT KHẨU LÀ GIẢ LẬP: không gửi email, mã luôn là 123456, mật khẩu thật KHÔNG bị đổi.
             Không kiểm tra email đã đăng ký chưa (backend chưa có API, và để lộ điều đó cũng không an toàn). */
          fg1: (f) => {
            if (!Vd.check(f, { e: Vd.email })) return;
            V.Auth.forgotStep(2);
            toast("Đã gửi mã xác nhận (giả lập, mã là 123456)");
          },
          fg2: (f) => {
            if (Vd.check(f, { c: (v) => (v === "123456" ? "" : "Mã xác nhận chưa đúng") }))
              V.Auth.forgotStep(3);
          },
          fg3: (f) => {
            if (!Vd.check(f, { p: Vd.password, c: Vd.same(f) })) return;
            V.Auth.forgotStep(4);
          },
        },
      });
    },
    login(role) {
      C.role = role;
      V.Layout.mount(V.Auth.login(role));
    },
    after() {
      const n = C.next;
      C.next = "";
      return n || S.home();
    },
  });
})(window.App);
