/* Bảng reports: người dùng báo cáo bài viết, quản trị viên xử lý. status: pending | reviewing | resolved | rejected */
(function (A) {
  A.Models.Report = {
    mine: () => A.Api.list("/api/reports/mine").then((d) => d.items),
    create: ({ article_id, reason, description }) => A.Api.post("/api/reports", { article_id, reason, description }),
    /* Quản trị: kèm user {full_name, email} và article {title} */
    all: () => A.Api.list("/api/admin/reports").then((d) => d.items),
    /* resolved/rejected: backend tự ghi resolved_at */
    resolve: (id, status, note) => A.Api.put("/api/admin/reports/" + id, { status, admin_note: note }),
  };
})(window.App);
