/* Bài viết đã lưu (bảng bookmarks) */
(function (A) {
  const UI = A.Views.UI;

  A.Views.Bookmarks = {
    render(list) {
      const body = list.length
        ? `<div class="grid cards3">${list
            .map((a) => UI.card(a, UI.bt("bm", a.article_id, "Bỏ lưu", "red", "Bỏ lưu: " + a.title)))
            .join("")}</div>`
        : `<div class="empty"><p>Bạn chưa lưu bài viết nào.</p><a class="btn" href="#home">Khám phá bài viết</a></div>`;
      return `<header class="ph">
  <div><h1>Bài viết đã lưu</h1><p class="ph-sub">Những bài bạn đánh dấu để xem lại</p></div>
</header>
<div class="list-area">${body}</div>`;
    },
  };
})(window.App);
