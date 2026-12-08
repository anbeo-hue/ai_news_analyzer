/* Bảng users. Hồ sơ và mật khẩu của chính mình qua /api/auth, quản lý người dùng qua /api/admin (chỉ admin) */
(function (A) {
  A.Models.User = {
    /* Sửa họ tên, avatar. Trả về {user} mới (không có mật khẩu) */
    updateMe: (fields) => A.Api.put("/api/auth/me", fields),
    /* Backend kiểm tra mật khẩu cũ bằng bcrypt; sai thì lỗi 400 */
    changePassword: (old_password, new_password) => A.Api.put("/api/auth/password", { old_password, new_password }),
    /* Quản trị */
    all: (q, page) => A.Api.list("/api/admin/users", { q, page }),
    setStatus: (id, status) => A.Api.put("/api/admin/users/" + id, { status }),
    remove: (id) => A.Api.del("/api/admin/users/" + id),
  };
})(window.App);
