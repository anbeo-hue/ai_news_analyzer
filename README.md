# AI News – Phân tích tin tức bằng AI (MVC)

Giao diện web thuần **HTML · CSS · JavaScript** (mô hình **MVC**) và backend **FastAPI + MySQL/MariaDB**, dữ liệu theo ERD `ai_news_analyzer`.
Phân tích bài báo dùng **Gemini** (model có sẵn, không tự train) kết hợp chấm điểm bằng quy tắc.
Giao diện không cần cài đặt hay build. Đăng nhập và phân tích bài viết cần bật backend (xem mục Chạy thử).

Dự án gồm hai khối:

```
ai_news_analyzer/
├── frontend/    Giao diện MVC thuần HTML / CSS / JS (cổng 8000)
└── backend/     API FastAPI phân tích bài báo bằng AI (cổng 8001)
```

## Chạy thử

Cần bật **cả backend và frontend**, mỗi cái trong một cửa sổ terminal riêng, và giữ cả hai terminal mở trong lúc dùng.
Trước đó bật **MySQL** trong XAMPP Control Panel.

### Lần đầu tiên (chỉ làm một lần)

1. Tạo database: trong Navicat/phpMyAdmin tạo database `ai_news_analyzer` từ `backend/ai_news_analyzer.sql`
   (file này có `DROP TABLE`, **chỉ chạy trên database mới**), rồi chạy lần lượt các file trong `backend/migrations/`.
2. Cài thư viện và tạo cấu hình:

```
cd C:\ai_new_analayze\ai_news_analyzer\backend
pip install -r requirements.txt
copy .env.example .env
```

3. Mở `backend/.env`, điền `JWT_SECRET` (tạo bằng `python -c "import secrets; print(secrets.token_hex(32))"`).
   Có key Gemini thì điền `GEMINI_API_KEY` và đặt `USE_MOCK_AI=false`; chưa có thì để `USE_MOCK_AI=true` (kết quả giả lập).
4. Tạo tài khoản mẫu: `python scripts/seed.py`

### Mỗi lần chạy

**Terminal 1 – Backend (cổng 8001):**

```
cd C:\ai_new_analayze\ai_news_analyzer\backend
uvicorn app.main:app --reload --port 8001
```

**Terminal 2 – Frontend (cổng 8000):**

```
cd C:\ai_new_analayze\ai_news_analyzer\frontend
python -m http.server 8000 --bind 127.0.0.1
```

Mở trình duyệt: **http://localhost:8000**

Dừng server: bấm `Ctrl + C` trong terminal tương ứng. Sửa file `.env` xong phải dừng rồi chạy lại backend.

### Kiểm tra nhanh

| Địa chỉ | Dùng để |
|---|---|
| http://localhost:8000 | Giao diện web |
| http://127.0.0.1:8001/api/health | Kiểm tra backend: cần thấy `"database_connected": true` (và `"mode": "gemini"` nếu đã có key) |
| http://127.0.0.1:8001/docs | Thử từng API ngay trên trình duyệt |
| http://127.0.0.1:8001/ | Báo `Not Found` là **bình thường** (backend chỉ có các đường dẫn `/api/...`) |

Lỗi thường gặp:
- Mở `http://[::]:8000/` (địa chỉ terminal in ra) bị lỗi: dùng `http://localhost:8000`.
- Trang chủ báo "Không kết nối được máy chủ phân tích": backend chưa chạy, hoặc frontend mở bằng địa chỉ không có trong `CORS_ORIGINS` của `backend/.env`.
- `"database_connected": false`: chưa bật MySQL trong XAMPP hoặc sai `DB_*` trong `backend/.env`.

Chạy kiểm thử backend: `cd backend` rồi `python -m unittest discover -s tests -v`.

Tài khoản demo (tạo bởi `python scripts/seed.py`):

| Vai trò | Email | Mật khẩu |
|---|---|---|
| Người dùng | `user@ainews.vn` | `user1234` |
| Quản trị viên | `admin@ainews.vn` | `admin123` |

Chức năng quên mật khẩu đang **tắt** (`forgotPassword: false` trong `frontend/app/core/app.js`) vì mới chỉ là giả lập.

## Cấu trúc thư mục

```
frontend/
├── index.html                  Khung trang, nạp CSS và JS theo thứ tự
├── assets/css/
│   ├── base.css                Biến màu (sáng/tối), reset, kiểu chữ
│   ├── layout.css              Header, điều hướng, menu xổ xuống, footer, toast
│   ├── components.css          Nút, form, thẻ, bảng, tab, huy hiệu
│   ├── pages.css               Kiểu riêng từng trang (trang chủ, đăng nhập, kết quả, dashboard, quản trị)
│   └── responsive.css          Màn hình nhỏ
└── app/
    ├── main.js                 Điểm khởi động
    ├── core/                   Hạ tầng dùng chung
    │   ├── app.js              Tạo vùng tên window.App và cấu hình (apiBase = địa chỉ backend)
    │   ├── api.js              Gọi mọi API của backend (gửi kèm token) và đổi lỗi thành thông báo tiếng Việt
    │   ├── utils.js            Hàm tiện ích (esc, fmt, avg...)
    │   ├── validator.js        Kiểm tra dữ liệu form
    │   ├── session.js          Phiên đăng nhập: lưu token JWT và thông tin người dùng (localStorage)
    │   ├── events.js           Bắt sự kiện qua data-action / data-form / data-input
    │   └── router.js           Điều hướng #hash và phân quyền
    ├── models/                 (M) Gọi API backend và chuẩn bị dữ liệu cho View, không đụng tới DOM
    │   ├── UserModel.js        users
    │   ├── CategoryModel.js    categories
    │   ├── SourceModel.js      sources, authors
    │   ├── ArticleModel.js     articles, similar_articles
    │   ├── AnalysisModel.js    article_analysis: lưu kết quả từ backend, tính các thanh điểm
    │   ├── BookmarkModel.js    bookmarks
    │   ├── ReportModel.js      reports
    │   └── HistoryModel.js     analysis_history
    ├── views/                  (V) Chỉ tạo HTML và thao tác giao diện
    │   ├── components/         icons.js, ui.js (huy hiệu, bảng, biểu đồ, thẻ)
    │   ├── LayoutView.js       Header, footer, toast, vùng nội dung
    │   ├── HomeView.js · AuthView.js · ResultView.js · DashboardView.js
    │   ├── HistoryView.js · BookmarksView.js · MyReportsView.js · ProfileView.js
    │   └── admin/              Khung quản trị và 5 trang: tổng quan, người dùng, bài viết, nguồn tin, chuyên mục, báo cáo
    └── controllers/            (C) Nhận sự kiện, gọi Model, chọn View để hiển thị
        ├── LayoutController.js
        ├── AuthController.js   Đăng nhập (user/admin), đăng ký, quên mật khẩu
        ├── HomeController.js   Phân tích bài viết: gọi backend, lưu kết quả, mở trang kết quả
        ├── ArticleController.js  Kết quả, lưu bài, báo cáo bài
        ├── UserController.js   Dashboard, lịch sử, hồ sơ
        └── AdminController.js  Toàn bộ khu quản trị
```

## Luồng hoạt động

```
Người dùng thao tác  ->  Events (data-action / data-form)  ->  Controller
Controller  ->  Model  ->  Api (core/api.js)  ->  backend FastAPI  ->  MySQL / Gemini
Model  ->  trả dữ liệu về Controller
Controller  ->  View.render(dữ liệu)  ->  HTML hiển thị trong #app
```

- **Router** (`core/router.js`) khai báo từng route kèm quyền: `auth`, `role: "admin" | "user"`, `guest`.
- **View không gọi Model**, **Model không biết DOM**. Controller là nơi duy nhất nối hai bên.
- Thêm một trang mới: tạo `XxxView.js`, thêm route và handler vào controller, rồi thêm thẻ `<script>` vào `index.html`.

## Nối với backend
Toàn bộ dữ liệu đọc/ghi qua API của backend và lưu trong MySQL `ai_news_analyzer` (không còn dữ liệu mẫu trong frontend).
Danh sách API đầy đủ xem `backend/README.md` hoặc http://127.0.0.1:8001/docs.

| Chức năng | API |
|---|---|
| Đăng ký, đăng nhập, hồ sơ, đổi mật khẩu | `/api/auth/*` (token JWT, mật khẩu băm bcrypt) |
| Phân tích bài viết | `POST /api/analyze` (URL đã phân tích thì trả kết quả cũ, không gọi lại Gemini) |
| Kết quả, danh sách bài viết | `/api/articles` |
| Lịch sử, bookmark, báo cáo, dashboard | `/api/history`, `/api/bookmarks`, `/api/reports`, `/api/dashboard` |
| Khu quản trị | `/api/admin/*` (backend tự kiểm tra quyền admin, sai quyền trả 403) |

Bài viết tương tự và điểm "Đối chiếu chéo" tính bằng embedding của Gemini: xem mục *Đối chiếu chéo bằng embedding*
trong `backend/README.md` (cần chạy `migrations/003_embedding.sql`, rồi `python scripts/backfill_embeddings.py` cho bài cũ).

Chưa làm:
- Quên mật khẩu: mới có giao diện giả lập (mã luôn là `123456`, mật khẩu thật không đổi), nên đang tắt bằng `forgotPassword: false` trong `frontend/app/core/app.js`: ẩn liên kết ở trang đăng nhập và `#forgot` chuyển về trang đăng nhập. Làm thật cần API gửi mã qua email (SMTP) và bảng lưu mã có hạn dùng.

## Ghi chú
- Giá trị enum lấy theo database: `role` user/admin · `users.status` active/blocked · `trust_level` high/medium/low · báo cáo pending/reviewing/resolved/rejected.
- Các file JS nạp bằng thẻ `<script>` thường (không dùng ES module) để mở trực tiếp được bằng `file://`.
- Font Be Vietnam Pro và Source Serif 4 tải từ Google Fonts, nếu không có mạng sẽ dùng font hệ thống.
