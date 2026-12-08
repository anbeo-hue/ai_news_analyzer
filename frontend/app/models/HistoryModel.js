/* Bảng analysis_history: lịch sử phân tích của người đang đăng nhập (backend tự lọc theo token) */
(function (A) {
  /* {count: 3, date: "2026-12-01"} -> ["2026-12-01", "2026-12-01", "2026-12-01"] (dạng UI.bars cần) */
  const dates = (daily) => daily.flatMap((x) => Array(x.count).fill(x.date));
  /* {high: 2, low: 1} -> ["high", "high", "low"] (dạng UI.donut cần) */
  const levels = (by) => Object.entries(by).flatMap(([k, n]) => Array(n).fill(k));
  A.Models.History = {
    dates,
    levels,
    /* Một trang: {items, total, page, page_size}. params: {page, q (tìm theo tiêu đề), page_size} */
    list: (params) =>
      A.Api.list("/api/history", params).then((d) => ({
        ...d,
        items: d.items.map((h) => ({ ...h, a: A.Models.Article.view(h.article) })),
      })),
    remove: (id) => A.Api.del("/api/history/" + id),
    dashboard: () => A.Api.get("/api/dashboard"),
  };
})(window.App);
