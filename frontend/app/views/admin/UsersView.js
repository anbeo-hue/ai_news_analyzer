/* Quản lý người dùng (bảng users) */
(function (A) {
  const { esc, fmt } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  const row = (u, selfId) => {
    const on = u.status === "active";
    const acts =
      u.user_id === selfId
        ? ""
        : UI.bt(
            "lock",
            u.user_id,
            on ? "Khóa" : "Mở khóa",
            "ghost",
            (on ? "Khóa: " : "Mở khóa: ") + u.full_name
          ) + UI.bt("du", u.user_id, "Xóa", "red", "Xóa người dùng: " + u.full_name);
    return `<tr>
      <td><div class="who"><span class="av" aria-hidden="true">${esc(u.full_name[0].toUpperCase())}</span>
        <div><b>${esc(u.full_name)}</b><span class="mut">${esc(u.email)}</span></div></div></td>
      <td><span class="tag">${u.role === "admin" ? "Quản trị" : "Người dùng"}</span></td>
      <td>${UI.bd(on ? "Hoạt động" : "Đã khóa", on ? "var(--ok)" : "var(--bad)")}</td>
      <td class="num">${u.analysis_count}</td>
      <td class="mut num">${fmt(u.created_at)}</td>
      <td class="ac">${acts}</td>
    </tr>`;
  };

  A.Views.AdminUsers = {
    /* d: một trang từ API ({items, total, page, page_size}); selfId: không hiện nút khóa/xóa chính mình */
    render(d, selfId) {
      return (
        L().head("Quản lý người dùng", d.total + " tài khoản trong bảng users", "Tìm tên hoặc email…") +
        `<div class="list-area">${UI.tbl(
          ["Người dùng", "Vai trò", "Trạng thái", "Lượt phân tích", "Ngày tạo", ""],
          d.items.map((u) => row(u, selfId))
        )}${UI.pager(d, "admin-users")}</div>`
      );
    },
  };
})(window.App);
