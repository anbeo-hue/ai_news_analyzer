/* Bảng bookmarks của người đang đăng nhập */
(function (A) {
  A.Models.Bookmark = {
    /* Một trang: {items, total, page, page_size} */
    list: (page) =>
      A.Api.list("/api/bookmarks", { page }).then((d) => ({ ...d, items: d.items.map(A.Models.Article.view) })),
    /* Lưu lại bài đã lưu không báo lỗi */
    add: (articleId) => A.Api.post("/api/bookmarks", { article_id: articleId }),
    remove: (articleId) => A.Api.del("/api/bookmarks/" + articleId),
  };
})(window.App);
