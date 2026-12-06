(function (A) {
  A.Session = {
    user: null,
    token: "" /* JWT do backend cấp khi đăng nhập, gửi kèm mỗi yêu cầu cần đăng nhập */,
    restore() {
      try {
        const s = JSON.parse(localStorage.getItem("auth") || "null");
        if (s && s.token && s.user) Object.assign(this, { token: s.token, user: s.user });
      } catch (e) {
        this.user = null;
        this.token = "";
      }
    },
    login(u, token) {
      this.user = u;
      this.token = token;
      try {
        localStorage.setItem("auth", JSON.stringify({ token, user: u }));
      } catch (e) {}
    },
    logout() {
      this.user = null;
      this.token = "";
      try {
        localStorage.removeItem("auth");
      } catch (e) {}
    },
    isAdmin() {
      return !!this.user && this.user.role === "admin";
    },
    home() {
      return this.isAdmin() ? "admin" : "dashboard";
    },
  };
})(window.App);
