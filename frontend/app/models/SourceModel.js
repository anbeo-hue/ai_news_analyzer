/* Bảng sources (chỉ admin). reliability_score là điểm Nguồn tin dùng khi phân tích bài */
(function (A) {
  A.Models.Source = {
    all: () => A.Api.list("/api/admin/sources").then((d) => d.items),
    /* domain: "vnexpress.net" hoặc cả URL, backend tự chuẩn hóa; trùng tên miền thì lỗi 409 */
    create: ({ name, domain, source_type, reliability_score }) =>
      A.Api.post("/api/admin/sources", { name, domain, source_type, reliability_score }),
    update: (id, fields) => A.Api.put("/api/admin/sources/" + id, fields),
    /* Nguồn đang có bài viết thì lỗi 409 */
    remove: (id) => A.Api.del("/api/admin/sources/" + id),
  };
})(window.App);
