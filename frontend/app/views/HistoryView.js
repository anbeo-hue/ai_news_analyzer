/* Lịch sử phân tích (bảng analysis_history) */
(function (A) {
  const { $, esc, fmt } = A.U;
  const UI = A.Views.UI;

  const row = (h) => `<tr>
    <td class="tt tt-title" title="${esc(h.a.title)}"><button type="button" class="card-link" data-action="open" data-i="${h.article_id}">${esc(h.a.title)}</button></td>
    <td>${esc(h.a.cat.name || "—")}</td>
    <td>${UI.sc(h.a.an.trust_score)}</td>
    <td class="mut num">${fmt(h.created_at)}</td>
    <td class="ac">${UI.bt("open", h.article_id, "Xem", "ghost", "Xem: " + h.a.title)}${UI.bt("delh", h.history_id, "Xóa", "red", "Xóa khỏi lịch sử: " + h.a.title)}</td>
  </tr>`;

  A.Views.History = {
    /* q: chữ đang có trong ô tìm kiếm (giữ lại khi chuyển trang) */
    render(q, listHtml) {
      return `<header class="ph">
  <div><h1>Lịch sử phân tích</h1><p class="ph-sub">Các bài bạn đã phân tích gần đây</p></div>
  <div class="srch">
    <label class="sr" for="q">Tìm theo tiêu đề</label>
    ${UI.I("search")}
    <input id="q" type="search" data-input="history-search" value="${esc(q)}" autocomplete="off" placeholder="Tìm theo tiêu đề…" aria-controls="hl">
  </div>
</header>
<div id="hl" class="list-area" aria-live="polite">${listHtml}</div>`;
    },

    /* d: một trang từ API ({items, total, page, page_size}); q: từ khóa đang tìm (để chọn câu báo trống phù hợp) */
    list(d, q) {
      if (d.items.length)
        return (
          UI.tbl(["Bài viết", "Chuyên mục", "Điểm tin cậy", "Ngày phân tích", ""], d.items.map(row)) +
          UI.pager(d, "history")
        );
      return `<div class="empty">
        <p>${q ? "Không có bài nào khớp từ khóa." : "Bạn chưa phân tích bài nào."}</p>
        ${q ? "" : '<a class="btn" href="#home">Phân tích bài đầu tiên</a>'}
      </div>`;
    },

    setList(html) {
      $("#hl").innerHTML = html;
    },
  };
})(window.App);
