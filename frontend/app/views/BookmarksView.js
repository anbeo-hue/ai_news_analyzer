/* Bài viết đã lưu (bảng bookmarks) */
(function (A) {
  const UI = A.Views.UI;

  A.Views.Bookmarks = {
    /* d: một trang từ API ({items, total, page, page_size}) */
    render(d) {
      const body = d.items.length
        ? `<div class="grid cards3">${d.items
            .map((a) => UI.card(a, UI.bt("bm", a.article_id, "Bỏ lưu", "red", "Bỏ lưu: " + a.title)))
            .join("")}</div>${UI.pager(d, "bookmarks")}`
        : `<div class="empty"><p>Bạn chưa lưu bài viết nào.</p><a class="btn" href="#home">Khám phá bài viết</a></div>`;
      return `<header class="ph">
  <div><h1>Bài viết đã lưu</h1><p class="ph-sub">Những bài bạn đánh dấu để xem lại</p></div>
</header>
<div class="list-area">${body}</div>`;
    },
  };
})(window.App);
