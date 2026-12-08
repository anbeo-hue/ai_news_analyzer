/* Gọi backend FastAPI (backend/). Mọi lỗi được đổi thành Error có thông báo tiếng Việt hiển thị được cho người dùng.
   Địa chỉ backend lấy từ App.config.apiBase (core/app.js). Backend cần bật trước: uvicorn app.main:app --port 8001 */
(function (A) {
  const PAGE_SIZE = 20; /* số dòng mỗi trang của các danh sách */
  const TIMEOUT = 150000; /* backend chờ Gemini tối đa REQUEST_TIMEOUT giây cho mỗi bước (tải bài, phân tích, embedding), nên frontend chờ tối đa 150 giây */

  /* Backend báo lỗi dạng {detail:"..."} (lỗi nghiệp vụ) hoặc {detail:[{msg:"..."}]} (lỗi kiểm tra dữ liệu) */
  const detailText = (d) => {
    if (typeof d === "string") return d;
    if (Array.isArray(d) && d[0] && d[0].msg) return String(d[0].msg).replace(/^Value error,\s*/, "");
    return "";
  };

  A.Api = {
    async request(path, opt) {
      const ctl = new AbortController(),
        timer = setTimeout(() => ctl.abort(), TIMEOUT);
      let resp;
      const S = A.Session,
        token = S.token,
        headers = { ...(opt && opt.headers) };
      if (token) headers.Authorization = "Bearer " + token;
      try {
        resp = await fetch(A.config.apiBase + path, { ...opt, headers, signal: ctl.signal });
      } catch (e) {
        throw new Error(
          e.name === "AbortError"
            ? "Máy chủ phản hồi quá lâu, hãy thử lại"
            : "Không kết nối được máy chủ phân tích. Hãy bật backend (" + A.config.apiBase + ")"
        );
      } finally {
        clearTimeout(timer);
      }
      let data = null;
      try {
        data = await resp.json();
      } catch (e) {}
      /* Token hết hạn, sai hoặc tài khoản bị khóa: đăng xuất và về trang đăng nhập */
      if (resp.status === 401 && token && S.token === token) {
        S.logout();
        A.Controllers.Layout.render();
        A.Router.go("login");
      }
      if (!resp.ok) {
        const err = new Error(detailText(data && data.detail) || "Máy chủ trả về lỗi " + resp.status);
        err.status = resp.status;
        throw err;
      }
      return data;
    },
    /* Tham số rỗng (q = "") hoặc undefined không gửi lên */
    get(path, params) {
      const kept = Object.entries(params || {}).filter(([, v]) => v !== undefined && v !== "");
      const q = new URLSearchParams(kept).toString();
      return this.request(path + (q ? "?" + q : ""));
    },
    post(path, body) {
      return this.send("POST", path, body);
    },
    put(path, body) {
      return this.send("PUT", path, body);
    },
    del(path) {
      return this.request(path, { method: "DELETE" });
    },
    send(method, path, body) {
      return this.request(path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
    },
    /* Một trang của danh sách: {items, total, page, page_size}. params: {page, q, ...}.
       Trang xin vượt quá trang cuối (vừa xóa dòng cuối của trang, hoặc #...?page=99) thì trả trang cuối. */
    async list(path, params) {
      const p = { page_size: PAGE_SIZE, ...params };
      const d = await this.get(path, p);
      const last = Math.max(1, Math.ceil(d.total / d.page_size));
      return d.page > last ? this.get(path, { ...p, page: last }) : d;
    },
    /* Trả về {token, user}. Mật khẩu không bao giờ có trong user */
    login(email, password) {
      return this.post("/api/auth/login", { email, password });
    },
    register(full_name, email, password) {
      return this.post("/api/auth/register", { full_name, email, password });
    },
    me() {
      return this.request("/api/auth/me");
    },
    /* payload: {url} hoặc {text}. Trả về kết quả phân tích (xem backend/README.md) */
    analyze(payload) {
      return this.post("/api/analyze", payload).then((d) => {
        if (!d || !d.article || typeof d.trust_score !== "number")
          throw new Error("Phản hồi từ máy chủ không đúng định dạng");
        return d;
      });
    },
    health() {
      return this.request("/api/health");
    },
  };
})(window.App);
