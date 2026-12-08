/* Router theo hash (#home, #result, #admin-users ...). Mỗi route khai báo cùng quyền truy cập:
   auth:true  -> phải đăng nhập · role:"admin"|"user" -> giới hạn vai trò · guest:true -> chỉ dành cho khách
   Hash có thể kèm số trang: #history?page=2 -> current = "history", page() = 2 */
(function (A) {
  A.Router = {
    routes: {},
    current: "home" /* tên route, không kèm ?page= */,
    prev: "" /* route trước đó: biết lần vào này là chuyển trang trong cùng danh sách hay mới vào */,
    full: "home" /* cả hash, kèm ?page= */,
    params: new URLSearchParams(),
    paged: false /* vừa chuyển sang trang khác của cùng danh sách (nút phân trang, Back): Layout.mount đưa focus về bảng */,
    add(path, handler, opt = {}) {
      this.routes[path] = { handler, ...opt };
    },
    set(h) {
      const i = h.indexOf("?"),
        route = (i < 0 ? h : h.slice(0, i)) || "home";
      this.paged = route === this.current && h !== this.full;
      this.prev = this.current;
      this.full = h;
      this.current = route;
      this.params = new URLSearchParams(i < 0 ? "" : h.slice(i + 1));
    },
    /* Số trang trong hash, mặc định 1 */
    page() {
      return Math.max(1, parseInt(this.params.get("page"), 10) || 1);
    },
    /* Ghi số trang vào hash mà không tải lại trang và không thêm bước Back
       (tìm kiếm thì về trang 1; backend trả trang cuối khi trang đang xem không còn dòng nào) */
    setPage(p) {
      const h = this.current + (p > 1 ? "?page=" + p : "");
      if (h === this.full) return;
      history.replaceState(null, "", "#" + h);
      this.set(h);
      this.paged = false; /* chỉ sửa số trang trên hash (tìm kiếm, trang cuối): không kéo focus khỏi ô tìm kiếm */
    },
    go(h) {
      h = h || "home";
      try {
        if (location.hash !== "#" + h) location.hash = h;
      } catch (e) {}
      this.set(h);
      this.dispatch();
    },
    dispatch() {
      const h = this.current,
        S = A.Session,
        r = this.routes[h],
        L = A.Views.Layout;
      if (!r) {
        A.Controllers.Layout.syncNav(h);
        L.mount(L.notFound());
        return;
      }
      if (r.guest && S.user) return this.go(S.home());
      if (r.auth && !S.user) {
        L.toast("Vui lòng đăng nhập để tiếp tục");
        return this.go("login");
      }
      if (r.role === "admin" && !S.isAdmin()) {
        L.toast("Bạn không có quyền truy cập khu vực quản trị");
        return this.go("dashboard");
      }
      if (r.role === "user" && S.isAdmin()) return this.go("admin");
      A.Controllers.Layout.syncNav(h);
      window.scrollTo(0, 0);
      r.handler(h);
    },
    refresh() {
      const r = this.routes[this.current];
      if (r) r.handler(this.current);
    },
    /* Chờ dữ liệu từ API rồi mới vẽ trang. Người dùng đã chuyển sang trang (hoặc số trang) khác trong lúc chờ thì bỏ qua */
    load(promise, draw) {
      const h = this.full;
      return promise
        .then((d) => this.full === h && draw(d))
        .catch((e) => this.full === h && A.Views.Layout.toast(e.message));
    },
    /* Danh sách có phân trang: vẽ rồi ghi lại số trang backend thực sự trả về */
    loadPage(promise, draw) {
      return this.load(promise, (d) => {
        draw(d);
        this.setPage(d.page);
      });
    },
    start() {
      addEventListener("hashchange", () => {
        const h = location.hash.slice(1) || "home";
        if (h !== this.full) {
          this.set(h);
          this.dispatch();
        }
      });
      this.set(location.hash.slice(1) || "home");
      this.dispatch();
    },
  };
})(window.App);
