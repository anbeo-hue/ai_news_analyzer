/* Quản lý chuyên mục (bảng categories) */
(function (A) {
  const { esc, fmt } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  const status = (s) =>
    UI.bd(s === "active" ? "Hoạt động" : "Đã tắt", s === "active" ? "var(--ok)" : "var(--mut)");

  const cell = (id, label, attrs, wide) => `<div class="fc${wide ? " wide" : ""}">
      <label for="${id}">${label}</label>
      <input id="${id}" ${attrs} autocomplete="off" aria-describedby="${id}-er">
      <div class="er" id="${id}-er" aria-live="polite"></div>
    </div>`;

  A.Views.AdminCategories = {
    /* d: một trang từ API ({items, total, page, page_size}) */
    render(d) {
      const form = `<section class="box add" aria-labelledby="add-cat">
  <h2 id="add-cat">Thêm chuyên mục</h2>
  <form id="f-cat" data-form="cat" novalidate class="add-row">
    ${cell("c-n", "Tên chuyên mục", 'name="n" placeholder="Tên chuyên mục"')}
    ${cell("c-d", "Mô tả", 'name="d" placeholder="Mô tả"', true)}
    <button class="btn">Thêm</button>
  </form>
</section>`;
      const rows = d.items.map(
        (c) => `<tr>
          <td><b>${esc(c.name)}</b></td>
          ${UI.td(c.description)}
          <td>${status(c.status)}</td>
          <td class="num">${c.article_count}</td>
          <td class="mut num">${fmt(c.created_at)}</td>
          <td class="ac">${UI.bt("tgc", c.category_id, c.status === "active" ? "Tắt" : "Bật", "ghost", (c.status === "active" ? "Tắt: " : "Bật: ") + c.name)}${UI.bt("dc", c.category_id, "Xóa", "red", "Xóa chuyên mục: " + c.name)}</td>
        </tr>`
      );
      return (
        L().head("Quản lý chuyên mục", d.total + " chuyên mục trong bảng categories") +
        form +
        `<div class="list-area">${UI.tbl(["Chuyên mục", "Mô tả", "Trạng thái", "Số bài", "Ngày tạo", ""], rows)}${UI.pager(d, "admin-categories")}</div>`
      );
    },
  };
})(window.App);
