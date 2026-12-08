/* Quản lý báo cáo (bảng reports): danh sách + khung xử lý báo cáo đang chọn */
(function (A) {
  const { $, esc, fmt } = A.U;
  const UI = A.Views.UI;
  const L = () => A.Views.AdminLayout;

  const detail = (r) => `<section class="box rp-detail" aria-labelledby="rd-h">
  <h2 id="rd-h">Báo cáo #${r.report_id}: ${esc(r.reason)}</h2>
  <p class="mut">Bài viết: ${esc(r.article ? r.article.title : "đã bị xóa")} · Người gửi: ${esc((r.user || {}).full_name || "—")} · ${fmt(r.created_at)}</p>
  <p class="rp-text">${esc(r.description)}</p>
  <label for="anote">Ghi chú của quản trị viên</label>
  <textarea class="sm" id="anote" autocomplete="off">${esc(r.admin_note)}</textarea>
  <div class="rp-acts">
    <button type="button" class="btn sm" data-action="rok" data-i="${r.report_id}">Đánh dấu đã xử lý</button>
    <button type="button" class="btn red sm" data-action="rno" data-i="${r.report_id}">Từ chối báo cáo</button>
  </div>
</section>`;

  A.Views.AdminReports = {
    /* d: một trang từ API ({items, total, page, page_size}); selected: báo cáo đang mở để xử lý */
    render(d, selected) {
      const rows = d.items.map(
        (x) => `<tr${selected && selected.report_id === x.report_id ? ' class="sel"' : ""}>
          <td>${esc((x.user || {}).full_name || "—")}</td>
          ${UI.td(x.article ? x.article.title : "Bài đã bị xóa")}
          <td>${esc(x.reason)}</td>
          <td>${UI.bd(UI.RS[x.status][0], UI.RS[x.status][1])}</td>
          <td class="mut num">${fmt(x.created_at)}</td>
          <td class="ac">${UI.bt("rsel", x.report_id, "Xử lý", "ghost", "Xử lý báo cáo #" + x.report_id)}</td>
        </tr>`
      );
      return (
        L().head("Quản lý báo cáo", d.total + " báo cáo trong bảng reports") +
        (selected ? detail(selected) : "") +
        `<div class="list-area">${UI.tbl(["Người gửi", "Bài viết", "Lý do", "Trạng thái", "Ngày gửi", ""], rows)}${UI.pager(d, "admin-reports")}</div>`
      );
    },
    note: () => $("#anote").value.trim(),
  };
})(window.App);
