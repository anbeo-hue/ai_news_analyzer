/* Các trang của người dùng: dashboard, lịch sử, đã lưu, báo cáo của tôi, hồ sơ */
(function (A) {
  const { Models: M, Views: V, Session: S, Validator: Vd, Router: R } = A,
    toast = (m) => V.Layout.toast(m),
    fail = (e) => toast(e.message);
  const C = (A.Controllers.User = {
    q: "" /* từ khóa ô tìm kiếm Lịch sử; giữ khi chuyển trang, xóa khi mới vào từ trang khác */,
    seq: 0 /* số thứ tự lần tải lịch sử; kết quả của lần tải cũ về muộn thì bỏ */,
    init() {
      const own = { auth: true, role: "user" };
      R.add("dashboard", () => C.dashboard(), own);
      R.add("history", () => C.history(), own);
      R.add("bookmarks", () => R.loadPage(M.Bookmark.list(R.page()), (d) => V.Layout.mount(V.Bookmarks.render(d))), own);
      R.add("reports", () => R.loadPage(M.Report.mine(R.page()), (d) => V.Layout.mount(V.MyReports.render(d))), own);
      R.add("profile", () => V.Layout.mount(V.Profile.render(S.user)), { auth: true });
      A.Events.register({
        actions: {
          delh: (el) => {
            if (!V.UI.armed(el)) return;
            const id = +el.dataset.i;
            M.History.remove(id)
              .then(() => {
                toast("Đã xóa khỏi lịch sử");
                C.loadHistory(false); /* xóa dòng cuối của trang thì API trả trang trước */
              })
              .catch(fail);
          },
        },
        inputs: {
          "history-search": (el) => {
            C.q = el.value;
            R.setPage(1);
            C.loadHistory(false);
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
      R.load(Promise.all([M.History.dashboard(), M.History.list({ page_size: 4 })]), ([d, recent]) =>
        V.Layout.mount(
          V.Dashboard.render({
            user: S.user,
            count: d.analyzed,
            avg: d.avg_trust_score,
            bookmarks: d.bookmarks,
            reports: d.reports,
            dates: M.History.dates(d.daily),
            levels: M.History.levels(d.by_trust_level),
            recent: recent.items,
          })
        )
      );
    },
    history() {
      if (R.prev !== "history") C.q = "";
      C.loadHistory(true);
    },
    /* Tải trang lịch sử hiện tại theo từ khóa. whole: vẽ cả trang; false: chỉ thay danh sách để ô tìm kiếm giữ con trỏ */
    loadHistory(whole) {
      const seq = ++C.seq,
        q = C.q.trim();
      M.History.list({ page: R.page(), q })
        .then((d) => {
          if (seq !== C.seq || R.current !== "history") return;
          const list = V.History.list(d, q);
          whole ? V.Layout.mount(V.History.render(C.q, list)) : V.History.setList(list);
          R.setPage(d.page);
        })
        .catch((e) => seq === C.seq && fail(e));
    },
  });
})(window.App);
