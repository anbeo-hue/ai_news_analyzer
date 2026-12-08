/* Quản lý nguồn tin (bảng sources) */
(function (A) {
  const { esc } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  const status = (s) =>
    UI.bd(s === "active" ? "Hoạt động" : "Đã tắt", s === "active" ? "var(--ok)" : "var(--mut)");

  /* Ô nhập trong form thêm mới: nhãn nhỏ phía trên, dòng lỗi phía dưới */
  const cell = (id, label, attrs) => `<div class="fc">
      <label for="${id}">${label}</label>
      <input id="${id}" ${attrs} autocomplete="off" aria-describedby="${id}-er">
      <div class="er" id="${id}-er" aria-live="polite"></div>
    </div>`;

  A.Views.AdminSources = {
    /* d: một trang từ API ({items, total, page, page_size}) */
    render(d) {
      const form = `<section class="box add" aria-labelledby="add-src">
  <h2 id="add-src">Thêm nguồn tin</h2>
  <form id="f-src" data-form="src" novalidate class="add-row">
    ${cell("s-n", "Tên nguồn", 'name="n" placeholder="Tên nguồn"')}
    ${cell("s-u", "Tên miền", 'name="u" placeholder="tenmien.vn"')}
    ${cell("s-t", "Loại nguồn", 'name="t" placeholder="Loại nguồn"')}
    ${cell("s-s", "Độ tin cậy (0–100)", 'name="s" type="number" min="0" max="100" placeholder="Độ tin cậy"')}
    <button class="btn">Thêm</button>
  </form>
</section>`;
      const rows = d.items.map(
        (s) => `<tr>
          <td><b>${esc(s.name)}</b></td>
          <td>${esc(s.url)}</td>
          <td>${esc(s.source_type)}</td>
          <td>${UI.sc(s.reliability_score)}</td>
          <td>${status(s.status)}</td>
          <td class="num">${s.article_count}</td>
          <td class="ac">${UI.bt("tgs", s.source_id, s.status === "active" ? "Tắt" : "Bật", "ghost", (s.status === "active" ? "Tắt: " : "Bật: ") + s.name)}${UI.bt("ds", s.source_id, "Xóa", "red", "Xóa nguồn: " + s.name)}</td>
        </tr>`
      );
      return (
        L().head("Quản lý nguồn tin", d.total + " nguồn trong bảng sources") +
        form +
        `<div class="list-area">${UI.tbl(["Nguồn", "URL", "Loại", "Độ tin cậy", "Trạng thái", "Số bài", ""], rows)}${UI.pager(d, "admin-sources")}</div>`
      );
    },
  };
})(window.App);
