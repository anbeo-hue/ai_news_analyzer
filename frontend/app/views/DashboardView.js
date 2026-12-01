/* Dashboard của người dùng */
(function (A) {
  const { esc, fmt } = A.U;
  const UI = A.Views.UI;

  A.Views.Dashboard = {
    render(d) {
      const stats =
        UI.st("search", "Bài đã phân tích", d.count) +
        UI.st("chart", "Điểm tin cậy trung bình", d.avg + "/100") +
        UI.st("bookmark", "Bài đã lưu", d.bookmarks) +
        UI.st("flag", "Báo cáo đã gửi", d.reports);
      const recent = d.recent.length
        ? `<div class="rows">${d.recent
            .map((h) => UI.row(h.a, `${esc(h.a.src.name)} · ${fmt(h.created_at)}`, UI.sc(h.a.an.trust_score)))
            .join("")}</div>`
        : `<div class="empty"><p>Bạn chưa phân tích bài nào.</p><a class="btn" href="#home">Bắt đầu phân tích</a></div>`;

      return `<header class="ph">
  <div>
    <p class="eyebrow">Dashboard</p>
    <h1>Xin chào, ${esc(d.user.full_name)}</h1>
    <p class="ph-sub">Tổng quan hoạt động phân tích tin tức của bạn.</p>
  </div>
  <a class="btn" href="#home">Phân tích bài mới</a>
</header>
<div class="sts">${stats}</div>
<div class="g2">
  <section class="box"><h2>Hoạt động 7 ngày gần nhất</h2>${UI.bars(d.dates)}</section>
  <section class="box"><h2>Độ tin cậy các bài của bạn</h2>${UI.donut(d.levels)}</section>
</div>
<div class="sec"><h2>Phân tích gần đây</h2><a class="lnk" href="#history">Xem tất cả</a></div>
${recent}`;
    },
  };
})(window.App);
