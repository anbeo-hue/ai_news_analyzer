/* Tổng quan hệ thống (quản trị) */
(function (A) {
  const { esc } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  A.Views.AdminOverview = {
    render(d) {
      const max = Math.max(1, ...d.cats.map((x) => x[1]));
      const stats =
        UI.st("users", "Người dùng", d.users, d.activeUsers + " đang hoạt động") +
        UI.st("news", "Bài viết", d.articles, d.sources + " nguồn tin") +
        UI.st("search", "Lượt phân tích", d.history, d.bookmarks + " lượt lưu bài") +
        UI.st("flag", "Báo cáo chờ xử lý", d.pending, "trên " + d.reports + " báo cáo");
      const recent = UI.tbl(
        ["Người báo cáo", "Bài viết", "Trạng thái"],
        d.recent.map(
          (r) => `<tr>
            <td>${esc((r.user || {}).full_name || "—")}</td>
            ${UI.td((r.article || {}).title || "—")}
            <td>${UI.bd(UI.RS[r.status][0], UI.RS[r.status][1])}</td>
          </tr>`
        )
      );
      const cats = d.cats
        .map(
          ([n, v]) => `<div class="kv"><span>${esc(n)}</span><span>${v} bài</span></div>
            <div class="bar" aria-hidden="true"><i style="width:${(v / max) * 100}%"></i></div>`
        )
        .join("");

      return (
        L().head("Tổng quan hệ thống", "Số liệu tổng hợp từ cơ sở dữ liệu ai_news_analyzer") +
        `<div class="sts">${stats}</div>
<div class="g2">
  <section class="box"><h2>Lượt phân tích 7 ngày gần nhất</h2>${UI.bars(d.dates)}</section>
  <section class="box"><h2>Phân bố độ tin cậy</h2>${UI.donut(d.levels)}</section>
</div>
<div class="g2">
  <section class="box"><h2>Báo cáo mới nhất</h2>${recent}</section>
  <section class="box"><h2>Bài viết theo chuyên mục</h2>${cats}</section>
</div>`
      );
    },
  };
})(window.App);
