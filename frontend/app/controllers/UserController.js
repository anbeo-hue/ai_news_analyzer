/* Các trang của người dùng: dashboard, lịch sử, đã lưu, báo cáo của tôi, hồ sơ */
(function (A) {
  const { Models: M, Views: V, Session: S, Validator: Vd, Router: R } = A,
    toast = (m) => V.Layout.toast(m),
    fail = (e) => toast(e.message);
  const C = (A.Controllers.User = {
    q: "",
    all: [] /* lịch sử đã tải; ô tìm kiếm lọc trên danh sách này */,
    init() {
      const own = { auth: true, role: "user" };
      R.add("dashboard", () => C.dashboard(), own);
      R.add("history", () => C.history(), own);
      R.add("bookmarks", () => R.load(M.Bookmark.list(), (l) => V.Layout.mount(V.Bookmarks.render(l))), own);
      R.add("reports", () => R.load(M.Report.mine(), (l) => V.Layout.mount(V.MyReports.render(l))), own);
      R.add("profile", () => V.Layout.mount(V.Profile.render(S.user)), { auth: true });
      A.Events.register({
        actions: {
          delh: (el) => {
            if (!V.UI.armed(el)) return;
            const id = +el.dataset.i;
            M.History.remove(id)
              .then(() => {
                C.all = C.all.filter((h) => h.history_id !== id);
                toast("Đã xóa khỏi lịch sử");
                C.refreshList();
              })
              .catch(fail);
          },
        },
        inputs: {
          "history-search": (el) => {
            C.q = el.value;
            C.refreshList();
          },
        },
        forms: {
          info: (f) => {
            if (
              !Vd.check(f, {
                n: Vd.required("Vui lòng nhập họ tên"),
                /* API chỉ cho sửa họ tên và avatar */
                e: (v) => Vd.email(v) || (v.toLowerCase() !== S.user.email ? "Hiện chưa hỗ trợ đổi email" : ""),
              })
            )
              return;
            M.User.updateMe({ full_name: f.n.value.trim(), avatar: S.user.avatar || null })
              .then(({ user }) => {
                S.login(user, S.token);
                A.Controllers.Layout.render();
                R.refresh();
                toast("Đã lưu thay đổi");
              })
              .catch(fail);
          },
          pass: (f) => {
            if (!Vd.check(f, { o: Vd.required("Vui lòng nhập mật khẩu hiện tại"), p: Vd.password, c: Vd.same(f) }))
              return;
            M.User.changePassword(f.o.value, f.p.value.trim())
              .then(() => {
                f.reset();
                toast("Đã cập nhật mật khẩu");
              })
              /* 400: mật khẩu hiện tại sai -> báo ngay dưới ô đó */
              .catch((e) => (e.status === 400 ? Vd.check(f, { o: () => e.message }) : fail(e)));
          },
        },
      });
    },
    dashboard() {
      R.load(Promise.all([M.History.dashboard(), M.History.byUser(4)]), ([d, recent]) =>
        V.Layout.mount(
          V.Dashboard.render({
            user: S.user,
            count: d.analyzed,
            avg: d.avg_trust_score,
            bookmarks: d.bookmarks,
            reports: d.reports,
            dates: M.History.dates(d.daily),
            levels: M.History.levels(d.by_trust_level),
            recent,
          })
        )
      );
    },
    history() {
      C.q = "";
      R.load(M.History.byUser(), (all) => {
        C.all = all;
        V.Layout.mount(V.History.render(C.listHtml()));
      });
    },
    listHtml() {
      const q = C.q.trim().toLowerCase();
      return V.History.list(
        C.all.filter((h) => h.a.title.toLowerCase().includes(q)),
        C.all.length
      );
    },
    refreshList() {
      V.History.setList(C.listHtml());
    },
  });
})(window.App);
