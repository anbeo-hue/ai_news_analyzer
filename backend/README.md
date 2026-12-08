# Backend AI News Analyzer (FastAPI)

Nhận URL hoặc văn bản bài báo, trả về kết quả phân tích dạng JSON: tóm tắt, chủ đề, từ khóa,
5 điểm thành phần, Trust Score và phần giải thích.

## Chạy trên Windows

```
cd C:\ai_new_analayze\ai_news_analyzer\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python scripts/seed.py
uvicorn app.main:app --reload --port 8001
```

### Cấu hình `.env`

| Biến | Ý nghĩa |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | MySQL/MariaDB. XAMPP mặc định: `localhost`, `3306`, `root`, để trống, `ai_news_analyzer` |
| `JWT_SECRET` | **Bắt buộc** để đăng nhập. Chuỗi ngẫu nhiên ≥ 32 ký tự: `python -c "import secrets; print(secrets.token_hex(32))"`. Đổi khóa thì mọi người phải đăng nhập lại |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `USE_MOCK_AI` | Như trước |
| `GEMINI_FALLBACK_MODEL` | Model dự phòng, mặc định `gemini-3.5-flash-lite`. Model chính báo 500/503 (sau 1 lần thử lại) hoặc quá thời gian chờ thì gọi lại **một lần** bằng model này và ghi log cảnh báo. Lỗi 400/401/403/429 không chuyển model (lỗi key/tên model/hạn mức). `article_analysis.model_name` ghi model đã thực sự trả lời. Để trống (`GEMINI_FALLBACK_MODEL=`) để tắt |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMS` | Model và số chiều vector để tìm bài tương tự. Mặc định `gemini-embedding-001`, `768` |
| `SIMILARITY_THRESHOLD` | Độ giống cosine tối thiểu (0-1) để coi là bài tương tự. Mặc định `0.80`, chọn từ 10 bài thật ngày 7/12: cặp khác chủ đề cao nhất 0.754, cặp cùng vụ việc thấp nhất 0.835 (cùng sự kiện, khác báo: 0.956). Có thêm dữ liệu thì in lại bảng bằng `python scripts/bang_cosine.py` và chỉnh |

Database phải đã chạy `ai_news_analyzer.sql`, `migrations/001_quy_trinh_gemini.sql` và `migrations/003_embedding.sql`
(nên chạy cả `002_du_lieu_mau.sql` để có chuyên mục và nguồn tin). 003 tạo bảng `article_embeddings`, chạy lại không lỗi
(Navicat: Query mới trên `ai_news_analyzer` → dán → Run). `/api/analyze` báo 503 nếu bảng `categories` không có chuyên mục `active`.

### Tài khoản mẫu

`python scripts/seed.py` tạo (hoặc đặt lại mật khẩu đã băm bcrypt cho) hai tài khoản, chạy lại bao nhiêu lần cũng được:

| Email | Mật khẩu | Quyền |
|---|---|---|
| admin@ainews.vn | admin123 | admin |
| user@ainews.vn | user1234 | user |

- Mở http://localhost:8001/docs để thử API ngay trên trình duyệt (nút "Try it out").
- Mở http://localhost:8001/api/health để xem server đang chạy chế độ `mock` hay `gemini`.
- Frontend vẫn chạy riêng: `python -m http.server 8000 --bind 127.0.0.1` trong thư mục `frontend`, rồi mở http://localhost:8000.

Mặc định `.env.example` đặt `USE_MOCK_AI=true` nên chạy được ngay không cần key (kết quả giả,
`model_name` ghi `mock-ai`). Khi có key: điền `GEMINI_API_KEY`, đặt `USE_MOCK_AI=false`, khởi động lại server.

## Cấu trúc

```
backend/
├── requirements.txt        Danh sách thư viện cần cài
├── .env.example            Mẫu cấu hình (sao chép thành .env, không đưa .env lên GitHub)
├── app/
│   ├── main.py             Tạo ứng dụng, gắn router, đổi lỗi thành mã HTTP; /api/health và /api/analyze
│   ├── config.py           Đọc .env (key, tên model, CORS, database, JWT)
│   ├── db.py               Mở kết nối MySQL (PyMySQL), transaction, kiểm tra kết nối
│   ├── deps.py             Dùng chung: một kết nối/request, người dùng hiện tại, kiểm tra admin, phân trang
│   ├── schemas.py          Khuôn dữ liệu vào/ra, tự kiểm tra tính hợp lệ
│   ├── routers/
│   │   ├── auth.py         /api/auth/*  đăng ký, đăng nhập, hồ sơ, đổi mật khẩu
│   │   ├── user.py         /api/history, /api/bookmarks, /api/reports, /api/dashboard
│   │   ├── articles.py     /api/articles  danh sách trang chủ, chi tiết bài
│   │   └── admin.py        /api/admin/*  (chỉ admin)
│   └── services/
│       ├── auth.py         Đăng ký, đăng nhập, băm mật khẩu (bcrypt), token (JWT 7 ngày)
│       ├── listing.py      SQL dùng chung: bài viết + nguồn/tác giả/chuyên mục/kết quả mới nhất, phân trang
│       ├── storage.py      Chuẩn hóa URL, đọc kết quả cũ, lưu articles -> article_analysis -> analysis_history
│       ├── analyzer.py     Điều phối cả quy trình
│       ├── fetcher.py      URL -> tiêu đề, tác giả, ngày đăng, nội dung (có chặn truy cập địa chỉ nội bộ).
│       │                   Ngày đăng: thẻ meta -> JSON-LD `datePublished` -> thẻ <time datetime>, chuẩn hóa ISO 8601
│       ├── gemini.py       Gọi Gemini (có model dự phòng) + chế độ giả lập
│       ├── embedding.py    Vector embedding (Gemini hoặc giả lập), cosine, chọn bài tương tự
│       └── scoring.py      Tính điểm bằng quy tắc, trọng số theo file giao việc
├── scripts/
│   ├── seed.py             Tạo 2 tài khoản mẫu
│   └── backfill_embeddings.py  Tạo vector cho bài cũ + tính lại similar_articles
└── tests/
    ├── test_backend.py     36 bài kiểm thử nghiệp vụ, gồm embedding (không cần mạng, key hay database)
    ├── test_api.py         14 bài: đăng nhập + lưu kết quả phân tích
    ├── test_user_api.py    14 bài: lịch sử, bookmark, báo cáo, chi tiết bài, hồ sơ, mật khẩu, dashboard
    └── test_admin_api.py   14 bài: quản trị + phân quyền (user thường gọi /api/admin/* phải nhận 403)
```

Chạy kiểm thử: `python -m unittest discover -s tests -v` (khoảng 1 phút, phần lớn là thời gian băm bcrypt)

Các file `test_*_api.py` tự xóa và tạo lại `ai_news_analyzer_test` (từ `ai_news_analyzer.sql` + migration 001, 003)
trước khi chạy, không đụng database thật. MySQL chưa bật thì các test này được bỏ qua (skipped).

## API

| Method | Đường dẫn | Chức năng |
|---|---|---|
| GET | `/api/health` | Kiểm tra server, chế độ đang chạy và `database_connected` (true/false) |
| POST | `/api/auth/register` | Đăng ký `{full_name, email, password}` (mật khẩu ≥ 8 ký tự) → `201 {token, user}` |
| POST | `/api/auth/login` | Đăng nhập `{email, password}` → `{token, user}` |
| GET | `/api/auth/me` | Người dùng hiện tại → `{user}` |
| PUT | `/api/auth/me` | Sửa `{full_name, avatar}` → `{user}` (không đổi được email/quyền/trạng thái) |
| PUT | `/api/auth/password` | `{old_password, new_password}`; mật khẩu cũ kiểm tra bằng bcrypt ở backend, sai → `400` |
| POST | `/api/analyze` | Phân tích bài viết và lưu vào MySQL |
| **Người dùng** | | *(chỉ thấy/sửa dữ liệu của chính mình)* |
| GET | `/api/history` | Lịch sử phân tích, mới nhất trước. `?q=` tìm theo tiêu đề bài |
| DELETE | `/api/history/{history_id}` | Xóa một mục lịch sử (của người khác hoặc không có → `404`) |
| GET | `/api/bookmarks` | Bài đã lưu |
| POST | `/api/bookmarks` | `{article_id}`; lưu lại bài đã lưu không lỗi → `201` |
| DELETE | `/api/bookmarks/{article_id}` | Bỏ lưu |
| POST | `/api/reports` | `{article_id, reason, description?}` → `201`, trạng thái `pending` |
| GET | `/api/reports/mine` | Báo cáo mình đã gửi, kèm phản hồi của admin |
| GET | `/api/dashboard` | Số bài đã phân tích, điểm trung bình, số bài theo chuyên mục / trust_level, 7 ngày gần nhất, số bookmark/báo cáo |
| **Bài viết** | | |
| GET | `/api/articles` | **Không cần đăng nhập** (trang chủ). Bài có URL đã phân tích; lọc `?category_id=`. Không gồm bài dán tay |
| GET | `/api/articles/{id}` | Bài + kết quả phân tích mới nhất (có `explanations`, `criteria`) + bài tương tự + `bookmarked` |
| **Quản trị** | | *(tất cả cần role `admin`, kiểm tra ở backend; user thường → `403`)* |
| GET | `/api/admin/stats` | Số liệu trang tổng quan |
| GET | `/api/admin/users` | Danh sách, tìm `?q=` theo tên/email, kèm số lượt phân tích |
| PUT | `/api/admin/users/{id}` | `{status: active/blocked, role: user/admin}`; tự khóa/tự hạ quyền mình → `400` |
| DELETE | `/api/admin/users/{id}` | Xóa người dùng (kéo theo lịch sử, bookmark, báo cáo); tự xóa mình → `400` |
| GET / POST | `/api/admin/sources` | Danh sách (kèm số bài) / thêm `{name, domain, source_type?, description?, reliability_score 0-100, status?}` |
| PUT / DELETE | `/api/admin/sources/{id}` | Sửa một phần các trường trên / xóa (nguồn đang có bài → `409`) |
| GET / POST | `/api/admin/categories` | Danh sách (kèm số bài) / thêm `{name, description?}` |
| PUT | `/api/admin/categories/{id}` | Sửa `{name?, description?, status: active/inactive}`. **Không có xóa cứng** |
| GET | `/api/admin/articles` | Lọc `?category_id=`, `?trust_level=high/medium/low`, `?q=` (tiêu đề) |
| DELETE | `/api/admin/articles/{id}` | Xóa bài (kéo theo kết quả, lịch sử, bookmark, báo cáo) |
| GET | `/api/admin/reports` | Lọc `?status=pending/reviewing/resolved/rejected`, kèm người gửi và tiêu đề bài |
| PUT | `/api/admin/reports/{id}` | `{status, admin_note?}`; `resolved`/`rejected` tự ghi `resolved_at`, trạng thái khác thì xóa |

Trừ `/api/health`, `/api/auth/register`, `/api/auth/login` và `GET /api/articles`, mọi API đều cần header
`Authorization: Bearer <token>`. Quyền (`role`) và trạng thái khóa đọc lại từ database ở mỗi request, nên đổi quyền
hay khóa tài khoản có hiệu lực ngay. `user` không bao giờ chứa mật khẩu.

**Phân trang:** mọi API danh sách nhận `?page=` (từ 1) và `?page_size=` (1-100, mặc định 20), trả về
`{items, total, page, page_size}`. Frontend lấy 20 dòng mỗi trang và ghi số trang vào hash (`#history?page=2`);
trang chủ lấy một lần 100 bài vì chỉ hiện tin trong tuần.

Mã lỗi chung: `400` thao tác không được phép (ví dụ admin tự khóa mình, sai mật khẩu cũ) · `401` sai email/mật khẩu,
thiếu/sai/hết hạn token, hoặc tài khoản bị khóa khi đang dùng · `403` không phải admin, hoặc đăng nhập vào tài khoản
`blocked` · `404` không có hoặc không được xem · `409` trùng (email, tên miền, tên chuyên mục) hoặc nguồn đang có bài ·
`422` dữ liệu sai · `503` chưa đặt `JWT_SECRET` hoặc không kết nối được database.

### POST /api/analyze

Gửi `{"url": "https://..."}` hoặc `{"text": "nội dung bài..."}` (đúng một trong hai).
Điểm Đối chiếu do backend tự tính (trường `similar_scores` cũ không còn dùng, gửi lên sẽ bị bỏ qua).

Response giữ nguyên các trường cũ, thêm `article_id`, `analysis_id` và `similar`: tối đa 5 bài tương tự
`[{article_id, title, source_domain, similarity}]` (`similarity` 0-100). Cách lưu:

- URL được chuẩn hóa (bỏ `#...`, bỏ tham số `utm_*`, bỏ `/` cuối, tên miền viết thường) rồi băm SHA-256 vào `articles.url_hash`.
  URL đã có kết quả thì trả lại kết quả cũ, **không tải lại bài, không gọi Gemini**, chỉ thêm một dòng `analysis_history`.
- Chuyên mục AI được chọn = các dòng `categories` có `status = 'active'`; `articles.category_id` gán theo tên AI chọn.
- Điểm Nguồn tin = `sources.reliability_score` theo tên miền. Tên miền mới được thêm vào `sources` với điểm 50 để admin chỉnh.
- Tác giả tìm theo tên trong cùng nguồn, chưa có thì thêm vào `authors`.
- Nguồn/tác giả mới → `articles` → `article_analysis` (kèm `explanations` JSON) → `analysis_history`
  → `article_embeddings` + `similar_articles` nằm trong MỘT transaction:
  lỗi ở bất kỳ bước nào thì không có gì được ghi.

Mã lỗi: `422` dữ liệu sai hoặc không lấy được nội dung từ URL · `429` vượt giới hạn Gemini ·
`502` Gemini từ chối hoặc trả dữ liệu lỗi · `503` chưa cấu hình key hoặc Gemini bận · `504` quá thời gian chờ.

## Cách tính điểm

| Điểm | Trọng số | Nguồn gốc |
|---|---|---|
| Nguồn tin | 25 | `sources.reliability_score` theo tên miền; tên miền chưa có: 50; văn bản dán tay: 40 |
| Tác giả | 15 | Quy tắc: có tên tác giả 85, không có 30 |
| Bằng chứng | 20 | AI chấm |
| Đối chiếu chéo | 20 | Embedding: trung bình độ giống của tối đa 3 bài giống nhất từ nguồn khác; không có thì 50 (trung lập) |
| Nội dung | 20 | AI chấm |

Trust Score = trung bình có trọng số (0-100). Từ 75 trở lên: cao · 50-74: trung bình · dưới 50: thấp.
Đây là điểm ước lượng để người dùng tham khảo và tự đối chiếu, không phải kết luận bài đúng hay sai.

## Đối chiếu chéo bằng embedding

1. Khi phân tích bài mới, backend gửi *tiêu đề + 2000 ký tự đầu* tới `EMBEDDING_MODEL` (API `embedContent`,
   `outputDimensionality = EMBEDDING_DIMS`) và nhận về một vector. Vector lưu ở `article_embeddings`.
2. So vector đó với vector của mọi bài **có URL** đã lưu (cùng model, cùng số chiều) bằng độ giống cosine, bỏ qua chính bài đó.
3. Giữ tối đa 5 bài có cosine ≥ `SIMILARITY_THRESHOLD` vào `similar_articles`, điểm = cosine × 100.
   Trang kết quả hiện danh sách này.
4. **Đối chiếu chéo chỉ tính bài từ nguồn khác** (khác tên miền, tức khác `source_id`): trung bình 3 bài giống nhất.
   Không có bài nào thì giữ 50. Phần giải thích ghi "Có N bài tương tự từ M nguồn khác" hoặc "Chưa tìm thấy bài tương tự".
5. Gọi embedding lỗi (hết lượt, mất mạng, sai key) **không làm hỏng việc phân tích**: ghi log, bỏ qua phần tương tự, điểm giữ 50.
6. `USE_MOCK_AI=true`: vector giả tạo từ các từ trong bài (model ghi `mock-embedding`), không gọi mạng.
   Vector giả và vector thật không bao giờ được so với nhau.

Bài văn bản dán tay vẫn được tìm bài tương tự, nhưng **không bao giờ** hiện là bài tương tự của bài khác (có thể là văn bản riêng tư).

**Bài đã có từ trước** (chưa có vector): chạy từ thư mục `backend`, sau migration 003:

```
python scripts/backfill_embeddings.py            # nghỉ 1 giây giữa hai lần gọi Gemini
python scripts/backfill_embeddings.py --delay 4  # gói miễn phí bị báo vượt giới hạn thì tăng lên
```

Script chỉ tạo vector cho bài còn thiếu (chạy lại không tốn lượt gọi), gặp lỗi 429 thì nghỉ 60 giây rồi thử lại một lần,
sau đó tính lại toàn bộ `similar_articles`. Script **không** chấm lại điểm Đối chiếu của các lần phân tích cũ.
Đổi `EMBEDDING_MODEL` hoặc `EMBEDDING_DIMS` thì phải chạy lại script.

**Giới hạn — cần nói rõ khi trình bày:**
- Chỉ so được với bài **đã có trong database**. Bài đầu tiên về một sự việc luôn được 50, dù sau đó nhiều báo đưa tin.
- **Giống nội dung không có nghĩa là xác nhận thông tin.** Hai bài có thể cùng chủ đề nhưng nói ngược nhau
  (một bài đưa tin, một bài bác bỏ) và vẫn có độ giống cao. Điểm này chỉ cho biết có bài cùng chủ đề từ nguồn khác để người đọc tự đối chiếu.
- Nhiều báo chép lại cùng một thông cáo cũng làm điểm cao mà không thêm bằng chứng độc lập.
- Cosine tính bằng Python trên mọi bài mỗi lần phân tích: ổn với vài nghìn bài, nhiều hơn cần vector database.

## Chưa làm (bước tiếp theo)

1. **Quên mật khẩu là chức năng GIẢ LẬP** (chỉ ở frontend): không gửi email, mã xác nhận luôn là `123456`,
   và mật khẩu thật **không** bị đổi. Muốn làm thật cần API gửi mã qua email (SMTP) + bảng lưu mã có hạn dùng.
