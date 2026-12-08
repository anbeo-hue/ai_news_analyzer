"""Điểm vào của backend: tạo ứng dụng FastAPI, gắn các router, xử lý lỗi chung.

Chạy:  uvicorn app.main:app --reload --port 8001
Xem và thử API trực tiếp trên trình duyệt:  http://localhost:8001/docs

Các nhóm API nằm trong app/routers/: auth (đăng nhập), user (lịch sử, bookmark, báo cáo, dashboard),
articles (xem bài), admin (quản trị). File này giữ /api/health và /api/analyze.
"""
import pymysql
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import db, deps
from .routers import admin, articles, auth as auth_router, user
from .schemas import AnalyzeRequest, AnalyzeResponse
from .services import analyzer, auth, embedding, storage
from .services.fetcher import FetchError
from .services.gemini import AIError

app = FastAPI(title="AI News Analyzer API", version="1.1.0")

# CORS: trình duyệt mặc định chặn trang ở địa chỉ A (localhost:8000) gọi API ở địa chỉ B (localhost:8001).
# Khai báo danh sách địa chỉ được phép để frontend gọi được backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=deps.settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(auth.AuthError)
def _auth_error(_req: Request, e: auth.AuthError):
    return JSONResponse({"detail": str(e)}, status_code=e.status)


@app.exception_handler(pymysql.err.OperationalError)
def _db_down(_req: Request, _e):
    return JSONResponse({"detail": "Không kết nối được database, hãy bật MySQL trong XAMPP"}, status_code=503)


for r in (auth_router, user, articles, admin):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    """Kiểm tra server còn sống không và đang chạy chế độ nào. Không bao giờ trả về API key."""
    s = deps.settings
    return {
        "status": "ok",
        "mode": "mock" if s.use_mock_ai else "gemini",
        "model": s.gemini_model,
        "api_key_configured": bool(s.gemini_api_key),
        "database_connected": db.is_connected(s),
    }


# Hàm thường (def), không phải async: FastAPI tự chạy trong luồng riêng nên việc chờ mạng
# (tải bài, gọi Gemini bằng requests) không làm treo các yêu cầu khác.
@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze_article(req: AnalyzeRequest, user: dict = Depends(deps.current_user), conn=Depends(deps.get_conn)):
    """Nhận {url} hoặc {text}, trả về kết quả phân tích (tóm tắt, chủ đề, 5 điểm, Trust Score, giải thích)
    và lưu vào MySQL. URL đã phân tích rồi thì trả kết quả cũ, không gọi lại AI."""
    if req.url:
        cached = storage.find_cached(conn, storage.url_hash(req.url))
        if cached:
            storage.add_history(conn, user["user_id"], cached.article_id, cached.analysis_id)
            return cached
    categories = storage.active_categories(conn)
    if not categories:
        raise HTTPException(status_code=503, detail="Chưa có chuyên mục nào đang bật trong bảng categories")
    try:
        res, art, vector = analyzer.analyze_full(
            req, deps.settings, list(categories), lambda domain: storage.reliability(conn, domain),
            lambda: storage.embedding_candidates(conn, embedding.model_name(deps.settings),
                                                 deps.settings.embedding_dims, req.url and storage.url_hash(req.url)),
            lambda domain: storage.source_name(conn, domain))
    except FetchError as e:
        # Người dùng nhập URL không lấy được nội dung -> 422 (dữ liệu đầu vào không xử lý được)
        raise HTTPException(status_code=422, detail=str(e))
    except AIError as e:
        raise HTTPException(status_code=e.status, detail=str(e))
    return storage.save(conn, user["user_id"], req.url, res, art, categories, vector,
                        embedding.model_name(deps.settings))
