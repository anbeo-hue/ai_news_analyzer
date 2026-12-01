/* Khung khu quản trị: thanh bên 6 mục + đầu trang (có ô tìm kiếm tùy chọn) */
(function (A) {
  const { $, esc } = A.U;
  const I = (n) => A.Views.UI.I(n);

  const ITEMS = [
    ["admin", "grid", "Tổng quan"],
    ["admin-users", "users", "Người dùng"],
    ["admin-articles", "news", "Bài viết"],
    ["admin-sources", "globe", "Nguồn tin"],
    ["admin-categories", "tag", "Chuyên mục"],
    ["admin-reports", "flag", "Báo cáo"],
  ];

  A.Views.AdminLayout = {
    who: "",

    /* Đầu trang: tiêu đề + mô tả; bên phải là ô tìm kiếm (nếu có) hoặc email quản trị viên */
    head(title, sub, search) {
      const right = search
        ? `<div class="srch">
             <label class="sr" for="aq">${search}</label>
             <svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-search"/></svg>
             <input id="aq" type="search" data-input="admin-search" autocomplete="off" placeholder="${search}">
           </div>`
        : `<span class="chip">${esc(this.who)}</span>`;
      return `<header class="ph ph-sm"><div><h1>${title}</h1><p class="ph-sub">${sub}</p></div>${right}</header>`;
    },

    wrap(page, html) {
      const links = ITEMS.map(([h, i, t]) => {
        const on = h === page;
        return `<a href="#${h}" data-p="${h}" class="${on ? "on" : ""}"${on ? ' aria-current="page"' : ""}>${I(i)} ${t}</a>`;
      }).join("");
      return `<div class="adm">
  <nav class="sb" aria-label="Quản trị"><b>Quản trị</b>${links}</nav>
  <div id="am">${html}</div>
</div>`;
    },

    restoreSearch(q, focus) {
      const f = $("#aq");
      if (!f) return;
      f.value = q;
      if (focus) {
        f.focus();
        f.setSelectionRange(q.length, q.length);
      }
    },
  };
})(window.App);
