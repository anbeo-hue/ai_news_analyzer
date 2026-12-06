/* Trang kết quả phân tích, lưu bài (bookmark) và báo cáo bài viết */
(function (A) {
  const { Models: M, Views: V, Session: S, Validator: Vd, Router: R } = A,
    toast = (m) => V.Layout.toast(m),
    fail = (e) => toast(e.message);
  const C = (A.Controllers.Article = {
    current: 0,
    init() {
      R.add("result", () => C.show(), { auth: true });
      A.Events.register({
        actions: {
          /* Khách chưa đăng nhập: chuyển sang đăng nhập, đăng nhập xong mở đúng bài vừa chọn */
          open: (el) => {
            C.current = +el.dataset.i;
            if (!S.user) {
              A.Controllers.Auth.next = "result";
              toast("Vui lòng đăng nhập để xem phân tích");
              return R.go("login");
            }
            R.go("result");
          },
          /* Trang kết quả: bật/tắt theo aria-pressed. Trang "Đã lưu": nút luôn là "Bỏ lưu" */
          bm: (el) => {
            if (!S.user) {
              toast("Hãy đăng nhập để sử dụng chức năng này");
              return R.go("login");
            }
            const on = R.current === "bookmarks" || el.getAttribute("aria-pressed") === "true",
              id = +el.dataset.i;
            (on ? M.Bookmark.remove(id) : M.Bookmark.add(id))
              .then(() => {
                toast(on ? "Đã bỏ lưu bài viết" : "Đã lưu bài viết");
                R.refresh();
              })
              .catch(fail);
          },
          rpt: () => {
            if (!S.user) {
              toast("Hãy đăng nhập để sử dụng chức năng này");
              return R.go("login");
            }
            V.Result.toggleReport();
          },
        },
        forms: {
          rep: (f) => {
            if (!Vd.check(f, { d: (v) => (v.length < 10 ? "Hãy mô tả ít nhất 10 ký tự" : "") })) return;
            M.Report.create({ article_id: C.current, reason: f.r.value, description: f.d.value.trim() })
              .then(() => {
                f.reset();
                V.Result.closeReport();
                toast("Đã gửi báo cáo, quản trị viên sẽ xem xét");
              })
              .catch(fail);
          },
        },
      });
    },
    show() {
      if (!C.current) return R.go("home"); /* tải lại trang ở #result: chưa biết mở bài nào */
      R.load(M.Article.find(C.current), (d) => V.Layout.mount(V.Result.render(d)));
    },
  });
})(window.App);
