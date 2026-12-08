/* Khu quản trị: tổng quan, người dùng, bài viết, nguồn tin, chuyên mục, báo cáo.
   Mọi dữ liệu qua /api/admin/*; backend tự kiểm tra quyền admin (frontend ẩn trang chỉ để tiện). */
(function (A) {
  const { Models: M, Views: V, Session: S, Validator: Vd, Router: R } = A,
    toast = (m) => V.Layout.toast(m),
    fail = (e) => toast(e.message);
  const PAGES = [
    "admin",
    "admin-users",
    "admin-articles",
    "admin-sources",
    "admin-categories",
    "admin-reports",
  ];
  /* Chạy thao tác ghi, xong thì báo và tải lại trang hiện tại */
  const act = (promise, message) =>
    promise
      .then(() => {
        toast(message);
        C.draw();
      })
      .catch(fail);
  const find = (id, key) => C.rows.find((x) => x[key] === id) || {};
  const C = (A.Controllers.Admin = {
    q: "",
    sel: 0,
    last: "",
    seq: 0 /* số thứ tự lần tải; kết quả của lần tải cũ về muộn thì bỏ */,
    rows: [] /* dữ liệu trang đang hiện (để biết trạng thái hiện tại khi bấm Khóa/Tắt) */,
    init() {
      PAGES.forEach((p) => R.add(p, (h) => C.enter(h), { auth: true, role: "admin" }));
      A.Events.register({
        actions: {
          lock: (el) => {
            const id = +el.dataset.i,
              to = find(id, "user_id").status === "active" ? "blocked" : "active";
            act(M.User.setStatus(id, to), to === "blocked" ? "Đã khóa tài khoản" : "Đã mở khóa tài khoản");
          },
          du: (el) => {
            if (!V.UI.armed(el)) return;
            act(M.User.remove(+el.dataset.i), "Đã xóa người dùng");
          },
          da: (el) => {
            if (!V.UI.armed(el)) return;
            act(M.Article.remove(+el.dataset.i), "Đã xóa bài viết");
          },
          /* Nguồn đang có bài viết: backend từ chối (409) và gửi lời nhắn */
          ds: (el) => {
            if (!V.UI.armed(el)) return;
            act(M.Source.remove(+el.dataset.i), "Đã xóa nguồn tin");
          },
          /* Chuyên mục không xóa cứng (bài viết đang tham chiếu), chỉ tắt */
          dc: () => toast("Không xóa được chuyên mục vì bài viết đang tham chiếu, hãy dùng nút Tắt"),
          tgs: (el) => {
            const id = +el.dataset.i;
            act(
              M.Source.update(id, { status: find(id, "source_id").status === "active" ? "inactive" : "active" }),
              "Đã cập nhật trạng thái"
            );
          },
          tgc: (el) => {
            const id = +el.dataset.i;
            act(
              M.Category.update(id, { status: find(id, "category_id").status === "active" ? "inactive" : "active" }),
              "Đã cập nhật trạng thái"
            );
          },
          rsel: (el) => {
            C.sel = +el.dataset.i;
            C.draw();
          },
          rok: (el) => act(M.Report.resolve(+el.dataset.i, "resolved", V.AdminReports.note()), "Đã cập nhật báo cáo"),
          rno: (el) => act(M.Report.resolve(+el.dataset.i, "rejected", V.AdminReports.note()), "Đã cập nhật báo cáo"),
        },
        inputs: {
          "admin-search": (el) => {
            C.q = el.value;
            R.setPage(1);
            C.draw(true);
          },
        },
        forms: {
          src: (f) => {
            if (
              !Vd.check(f, {
                n: Vd.required("Nhập tên nguồn"),
                u: Vd.required("Nhập tên miền"),
                s: (v) => (v === "" || isNaN(v) || v < 0 || v > 100 ? "Nhập điểm từ 0 đến 100" : ""),
              })
            )
              return;
            M.Source.create({
              name: f.n.value.trim(),
              domain: f.u.value.trim(),
              source_type: f.t.value.trim() || null,
              reliability_score: +f.s.value,
            })
              .then(() => {
                toast("Đã thêm nguồn tin");
                C.draw();
              })
              /* 409 tên miền đã có · 422 tên miền sai dạng -> báo dưới ô tên miền */
              .catch((e) => ([409, 422].includes(e.status) ? Vd.check(f, { u: () => e.message }) : fail(e)));
          },
          cat: (f) => {
            if (!Vd.check(f, { n: Vd.required("Nhập tên chuyên mục") })) return;
            M.Category.create({ name: f.n.value.trim(), description: f.d.value.trim() || null })
              .then(() => {
                toast("Đã thêm chuyên mục");
                C.draw();
              })
              .catch((e) => (e.status === 409 ? Vd.check(f, { n: () => e.message }) : fail(e)));
          },
        },
      });
    },
    /* Vào trang: chỉ đặt lại ô tìm kiếm / báo cáo đang chọn khi đổi sang trang quản trị khác */
    enter(h) {
      if (h !== C.last) {
        C.q = "";
        C.sel = 0;
        C.last = h;
      }
      C.draw();
    },
    /* Vẽ trang quản trị hiện tại ở số trang trong hash (#admin-users?page=2). focus: giữ con trỏ trong ô tìm kiếm khi đang gõ */
    draw(focus) {
      const p = PAGES.includes(R.current) ? R.current : "admin",
        q = C.q.trim(),
        page = R.page(),
        AV = V.AdminLayout,
        seq = ++C.seq;
      AV.who = S.user.email;
      /* d: dữ liệu API (một trang có d.items, hoặc số liệu tổng quan); render: d -> HTML */
      const show = (d, render) => {
        if (seq !== C.seq || R.current !== p) return;
        C.rows = d.items || [];
        V.Layout.mount(AV.wrap(p, render(d)));
        AV.restoreSearch(C.q, focus);
        if (d.page) R.setPage(d.page); /* API trả trang trước khi trang đang xem không còn dòng nào */
      };
      const jobs = {
        admin: () => M.Analysis.stats().then((d) => show(d, (x) => V.AdminOverview.render(C.overview(x)))),
        "admin-users": () => M.User.all(q, page).then((d) => show(d, (x) => V.AdminUsers.render(x, S.user.user_id))),
        "admin-articles": () => M.Article.adminList(q, page).then((d) => show(d, V.AdminArticles.render)),
        "admin-sources": () => M.Source.all(page).then((d) => show(d, V.AdminSources.render)),
        "admin-categories": () => M.Category.all(page).then((d) => show(d, V.AdminCategories.render)),
        "admin-reports": () =>
          M.Report.all(page).then((d) =>
            show(d, (x) => V.AdminReports.render(x, x.items.find((r) => r.report_id === C.sel) || null))
          ),
      };
      jobs[p]().catch((e) => seq === C.seq && fail(e));
    },
    /* Số liệu từ GET /api/admin/stats -> dạng V.AdminOverview cần */
    overview: (d) => ({
      users: d.users,
      activeUsers: d.active_users,
      articles: d.articles,
      sources: d.sources,
      history: d.analyses,
      bookmarks: d.bookmarks,
      pending: d.pending_reports,
      reports: d.reports,
      dates: M.History.dates(d.daily),
      levels: M.History.levels(d.by_trust_level),
      recent: d.recent_reports,
      cats: d.by_category.map((c) => [c.name, c.count]),
    }),
  });
})(window.App);
