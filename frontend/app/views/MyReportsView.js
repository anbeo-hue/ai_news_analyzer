/* Báo cáo người dùng đã gửi (bảng reports) */
(function (A) {
  const { esc, fmt } = A.U;
  const UI = A.Views.UI;

  const title = (r) =>
    r.article
      ? `<button type="button" class="card-link" data-action="open" data-i="${r.article_id}">${esc(r.article.title)}</button>`
      : `<span class="mut">Bài đã bị xóa</span>`;

  const row = (r) => `<tr>
    <td class="tt tt-title" title="${esc(r.article ? r.article.title : "Bài đã bị xóa")}">${title(r)}</td>
    <td class="wrap"><b class="rsn">${esc(r.reason)}</b>${r.description ? `<span class="mut desc">${esc(r.description)}</span>` : ""}</td>
    <td>${UI.bd(UI.RS[r.status][0], UI.RS[r.status][1])}</td>
    <td class="mut num">${fmt(r.created_at)}</td>
    <td class="wrap note${r.admin_note ? "" : " mut"}">${esc(r.admin_note || "—")}</td>
  </tr>`;

  A.Views.MyReports = {
    /* d: một trang từ API ({items, total, page, page_size}) */
    render(d) {
      return `<header class="ph">
  <div><h1>Báo cáo của tôi</h1><p class="ph-sub">Các báo cáo bài viết bạn đã gửi tới quản trị viên</p></div>
  <a class="btn ghost" href="#home">Tìm bài để báo cáo</a>
</header>
<div class="list-area">${UI.tbl(["Bài viết", "Lý do", "Trạng thái", "Ngày gửi", "Phản hồi của quản trị"], d.items.map(row))}${UI.pager(d, "reports")}</div>`;
    },
  };
})(window.App);
