/* Quản lý bài viết (bảng articles) */
(function (A) {
  const { esc, fmt } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  A.Views.AdminArticles = {
    /* d: một trang từ API ({items, total, page, page_size}) */
    render(d) {
      const rows = d.items.map(
        (a) => `<tr>
          <td class="tt tt-title" title="${esc(a.title)}"><button type="button" class="card-link" data-action="open" data-i="${a.article_id}">${esc(a.title)}</button></td>
          <td>${esc(a.src.name || "—")}</td>
          <td>${esc(a.au.name || "—")}</td>
          <td>${esc(a.cat.name || "—")}</td>
          <td>${UI.sc(a.an.trust_score || 0)}</td>
          <td class="mut num">${fmt(a.published_at)}</td>
          <td class="ac">${UI.bt("open", a.article_id, "Xem", "ghost", "Xem: " + a.title)}${UI.bt("da", a.article_id, "Xóa", "red", "Xóa bài viết: " + a.title)}</td>
        </tr>`
      );
      return (
        L().head("Quản lý bài viết", d.total + " bài trong bảng articles", "Tìm theo tiêu đề…") +
        `<div class="list-area">${UI.tbl(["Tiêu đề", "Nguồn", "Tác giả", "Chuyên mục", "Điểm tin cậy", "Ngày đăng", ""], rows)}${UI.pager(d, "admin-articles")}</div>`
      );
    },
  };
})(window.App);
