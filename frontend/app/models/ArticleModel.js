/* Bảng articles (đọc qua API). Mọi hàm trả về Promise.
   view() đổi bài từ API ({source, author, category, analysis}) sang dạng các View đang dùng ({src, au, cat, an}). */
(function (A) {
  const Api = () => A.Api;
  const M = (A.Models.Article = {
    view: (a) =>
      a && {
        ...a,
        src: { ...a.source, name: (a.source && a.source.name) || "Văn bản nhập tay" },
        au: a.author || {},
        cat: a.category || {},
        an: a.analysis || {},
      },
    /* Trang chủ: bài có URL đã phân tích, mới nhất trước (không cần đăng nhập) */
    list: () => Api().list("/api/articles").then((d) => d.items.map(M.view)),
    /* Trang kết quả: bài + kết quả phân tích mới nhất + bài tương tự + đã lưu chưa */
    find: (id) =>
      Api()
        .get("/api/articles/" + id)
        .then((d) => ({
          a: M.view(d),
          similar: d.similar.map((x) => ({ article: M.view(x.article), score: x.score })),
          saved: d.bookmarked,
        })),
    /* Quản trị */
    adminList: (q) =>
      Api()
        .list("/api/admin/articles", q ? { q } : {})
        .then((d) => ({ total: d.total, articles: d.items.map(M.view) })),
    remove: (id) => Api().del("/api/admin/articles/" + id),
  });
})(window.App);
