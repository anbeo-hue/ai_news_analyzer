# AI News – Giao diện phân tích tin tức và bài báo

Giao diện web (HTML/CSS/JavaScript thuần, không cần build) cho đồ án **AI News Analyzer**.
Quy trình phân tích một bài viết:

```text
Bài viết → Tiền xử lý văn bản → TF-IDF → Logistic Regression → Chủ đề + độ tin cậy
```

Phong cách giao diện: **loang nâu cổ điển** – nền xám trắng có vệt loang nâu nhạt, chữ kiểu báo in
(Playfair Display, Source Serif 4, Inter), màu nhấn nâu sô-cô-la.

---

## 1. Chạy thử

Trang chạy trực tiếp trên trình duyệt, chỉ cần một máy chủ tĩnh vì trang dùng `fetch`.

```bash
# trong thư mục frontend
python -m http.server 5500
# mở http://localhost:5500
```

Chức năng **Phân tích** gọi backend FastAPI tại `http://localhost:8001`
(đổi ở `app/core/app.js` → `App.config.apiBase`). Bật backend trước:

```bash
uvicorn app.main:app --port 8001
```

Mọi dữ liệu (bài viết, lịch sử, bookmark, báo cáo, trang quản trị) đọc/ghi MySQL qua backend.
Tài khoản demo (tạo bằng `python scripts/seed.py` trong thư mục `backend`):

| Vai trò       | Email             | Mật khẩu   |
| ------------- | ----------------- | ---------- |
| Người dùng    | `user@ainews.vn`  | `user1234` |
| Quản trị viên | `admin@ainews.vn` | `admin123` |

---

## 2. Cấu trúc thư mục (MVC)

```text
frontend/
├── index.html                  Khung trang + thứ tự nạp script
├── app/
│   ├── main.js                 Điểm khởi động
│   ├── core/                   Hạ tầng dùng chung
│   │   ├── app.js              Vùng tên window.App, cấu hình
│   │   ├── api.js              Gọi backend: gửi token, gặp 401 thì đăng xuất
│   │   ├── router.js           Router theo hash + phân quyền route
│   │   ├── events.js           Bắt sự kiện tập trung qua data-action / data-form / data-input
│   │   ├── session.js          Phiên đăng nhập
│   │   ├── validator.js        Kiểm tra form, hiện lỗi dưới ô, focus ô lỗi đầu tiên
│   │   └── utils.js            $, $$, esc, fmt (Intl), today, avg
│   ├── models/                 MODEL – gọi API backend theo từng bảng, trả về Promise
│   │   ├── UserModel.js        users
│   │   ├── ArticleModel.js     articles (+ nối nguồn, tác giả, chuyên mục, kết quả)
│   │   ├── AnalysisModel.js    article_analysis
│   │   ├── CategoryModel.js    categories
│   │   ├── SourceModel.js      sources, authors
│   │   ├── BookmarkModel.js    bookmarks
│   │   ├── ReportModel.js      reports
│   │   └── HistoryModel.js     analysis_history
│   ├── views/                  VIEW – chỉ dựng chuỗi HTML, không chứa logic nghiệp vụ
│   │   ├── components/         ui.js (huy hiệu, bảng, biểu đồ, thẻ bài), icons.js
│   │   ├── LayoutView.js       Header, footer, toast, tiêu đề tab
│   │   ├── HomeView.js         Trang chủ
│   │   ├── AuthView.js         Đăng nhập / Đăng ký / Quên mật khẩu
│   │   ├── ResultView.js       Kết quả phân tích
│   │   ├── DashboardView.js    Dashboard người dùng
│   │   ├── HistoryView.js      Lịch sử phân tích
│   │   ├── BookmarksView.js    Bài viết đã lưu
│   │   ├── MyReportsView.js    Báo cáo của tôi
│   │   ├── ProfileView.js      Hồ sơ cá nhân
│   │   └── admin/              Khu quản trị (khung + 6 trang)
│   └── controllers/            CONTROLLER – nhận sự kiện, gọi Model, chọn View
│       ├── LayoutController.js Header/menu, skip link, đổi tiêu đề & focus khi đổi trang
│       ├── HomeController.js   Trang chủ, luồng phân tích (yêu cầu đăng nhập)
│       ├── ArticleController.js Trang kết quả, lưu bài, báo cáo bài
│       ├── AuthController.js   Đăng nhập, đăng ký, quên mật khẩu, đăng xuất
│       ├── UserController.js   Dashboard, lịch sử, đã lưu, báo cáo, hồ sơ
│       └── AdminController.js  6 trang quản trị
├── assets/css/
│   ├── base.css                Biến dùng chung (màu, font, cỡ chữ, khoảng cách, bóng, chuyển động) + nền loang
│   ├── layout.css              Header, menu, footer, toast
│   ├── components.css          Nút, ô nhập, tab, hộp, bảng, huy hiệu, đầu trang chung
│   ├── pages/                  Mỗi trang một file: home, auth, result, dashboard, lists, profile, admin
│   └── responsive.css          Màn hình nhỏ + giảm chuyển động
└── docs/giao-dien/             Ảnh chụp 18 trang ở 1440px
```

### Luồng xử lý

```text
Người dùng bấm/gõ ──► events.js (data-action / data-form / data-input)
                          │
                          ▼
                     Controller ──► Model (đọc/ghi dữ liệu)
                          │
                          ▼
                     View.render(dữ liệu) ──► chuỗi HTML ──► Layout.mount()
```

- **View** không gọi trực tiếp Model để ghi dữ liệu và không tự gắn sự kiện; mọi tương tác đi qua
  thuộc tính `data-action="tên"` để Controller xử lý.
- Khi có backend thật, chỉ cần thay các hàm trong `App.DB` (hoặc từng Model) bằng lời gọi API;
  View và Controller giữ nguyên.

### Các route

| Route                                                                                                | Quyền         | Trang                                               |
| ---------------------------------------------------------------------------------------------------- | ------------- | --------------------------------------------------- |
| `#home`                                                                                              | mọi người     | Trang chủ (khách bấm Phân tích/xem bài → đăng nhập) |
| `#login`, `#login-admin`, `#register`                                                                | chỉ khách     | Đăng nhập, đăng ký                                  |
| `#forgot`                                                                                            | mọi người     | Quên mật khẩu                                       |
| `#result`                                                                                            | mọi người     | Kết quả phân tích                                   |
| `#dashboard`, `#history`, `#bookmarks`, `#reports`                                                   | người dùng    | Trang cá nhân                                       |
| `#profile`                                                                                           | đã đăng nhập  | Hồ sơ cá nhân                                       |
| `#admin`, `#admin-users`, `#admin-articles`, `#admin-sources`, `#admin-categories`, `#admin-reports` | quản trị viên | Khu quản trị                                        |

---

## 3. Hệ thống thiết kế

Tất cả giá trị nằm trong `assets/css/base.css` (`:root`). Không viết mã màu hay khoảng cách trực
tiếp trong các file khác.

| Nhóm        | Biến chính                                                                               |
| ----------- | ---------------------------------------------------------------------------------------- |
| Nền         | `--paper #f1efeb`, `--card #fbfaf8`, `--card-a` (thẻ hơi trong), `--soft`                |
| Chữ         | `--ink #2a1c16`, `--ink-2`, `--mut #655851`                                              |
| Nhấn        | `--acc #4a2a1e` (nâu sô-cô-la), `--acc-h`, `--on-acc`, `--caramel #8a5530`               |
| Mức tin cậy | `--ok #3d6648` (đáng tin cậy), `--warn #7b4f0c` (cần kiểm chứng), `--bad #a32b24` (thấp) |
| Font        | `--f-display` Playfair Display, `--f-text` Source Serif 4, `--f-ui` Inter                |
| Cỡ chữ      | `--fs-xs` … `--fs-hero`                                                                  |
| Khoảng cách | `--s1` (4px) … `--s10` (96px), bội số 4px                                                |
| Bóng        | `--sh-1`, `--sh-2`, `--sh-menu`                                                          |
| Chuyển động | `--ease`, `--ease-in`, `--t-in`, `--t-out`                                               |

Độ tương phản chữ đạt chuẩn WCAG AA (≥ 4.5:1), viền ô nhập ≥ 3:1.

---

## 4. Khả năng truy cập

- Nút **Bỏ qua đến nội dung** ở đầu trang; đổi trang thì đổi tiêu đề tab và đưa focus về nội dung.
- Mỗi trang đúng một `<h1>`, tiêu đề không nhảy cấp.
- Mọi ô nhập có nhãn; lỗi hiện ngay dưới ô (`aria-live`), ô lỗi có `aria-invalid` và được focus.
- Thẻ/dòng bài viết mở được bằng bàn phím (tiêu đề là `<button>`).
- Nút xóa cần bấm hai lần; trình đọc màn hình đọc tên đầy đủ, ví dụ "Xóa khỏi lịch sử: …".
- Biểu đồ có mô tả bằng chữ (`role="img"` + `aria-label`).
- Chuyển động mở đầu chỉ chạy lần đầu mỗi phiên và tắt hẳn khi máy bật giảm chuyển động.

---

## 5. Định dạng mã

Mã được định dạng bằng [Prettier](https://prettier.io) theo `.prettierrc.json`
(xuống dòng CRLF, độ rộng 110 ký tự):

```bash
npx prettier --write "app/**/*.js" "assets/css/**/*.css" index.html
```

> **Quên mật khẩu là chức năng giả lập** (không gửi email, mã xác nhận luôn là `123456`, mật khẩu thật không bị đổi) nên đang **tắt**: `forgotPassword: false` trong `app/core/app.js` ẩn liên kết ở trang đăng nhập, và `#forgot` chuyển về trang đăng nhập. Đổi thành `true` khi đã làm thật.
