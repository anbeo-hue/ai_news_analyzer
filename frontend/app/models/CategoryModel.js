/* Bảng categories (chỉ admin). Không xóa cứng vì bài viết đang tham chiếu: tắt bằng status = "inactive" */
(function (A) {
  A.Models.Category = {
    all: () => A.Api.list("/api/admin/categories").then((d) => d.items),
    /* Trùng tên thì lỗi 409 */
    create: ({ name, description }) => A.Api.post("/api/admin/categories", { name, description }),
    update: (id, fields) => A.Api.put("/api/admin/categories/" + id, fields),
  };
})(window.App);
