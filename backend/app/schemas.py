"""Khuôn dữ liệu vào/ra của API (dùng Pydantic).

Pydantic tự kiểm tra dữ liệu: nếu frontend gửi thiếu hoặc sai kiểu, FastAPI trả lỗi 422
trước khi code của ta chạy. Các tên trường ở AnalyzeResponse khớp với bảng article_analysis
trong ERD (source_score, trust_score, ...) để sau này lưu thẳng vào MySQL.
"""
import re
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

# ----------------------------- DỮ LIỆU VÀO -----------------------------
class AnalyzeRequest(BaseModel):
    """Người dùng gửi URL hoặc dán văn bản. Đúng MỘT trong hai."""

    url: Optional[str] = None
    text: Optional[str] = Field(default=None, max_length=50000)

    @model_validator(mode="after")
    def _exactly_one(self):
        has_url = bool(self.url and self.url.strip())
        has_text = bool(self.text and self.text.strip())
        if has_url == has_text:
            raise ValueError("Hãy gửi đúng một trong hai: url hoặc text")
        if has_url:
            self.url = self.url.strip()
            if not self.url.lower().startswith(("http://", "https://")):
                raise ValueError("Đường dẫn cần bắt đầu bằng http:// hoặc https://")
        else:
            self.text = self.text.strip()
            if len(self.text) < 20:
                raise ValueError("Nội dung cần ít nhất 20 ký tự để phân tích")
        return self


# ----------------------------- ĐĂNG NHẬP -----------------------------
def _clean_email(v: str) -> str:
    v = (v or "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v) or len(v) > 150:
        raise ValueError("Email không hợp lệ")
    return v


def _clean_name(v: str) -> str:
    if not v.strip():
        raise ValueError("Vui lòng nhập họ tên")
    return v.strip()


def _check_new_password(v: str) -> str:
    if len(v.encode("utf-8")) > 72:   # giới hạn của bcrypt
        raise ValueError("Mật khẩu tối đa 72 byte")
    return v


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=200)

    _email = field_validator("email")(_clean_email)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(min_length=8)

    _email = field_validator("email")(_clean_email)

    _name = field_validator("full_name")(_clean_name)

    _pw = field_validator("password")(_check_new_password)


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    avatar: Optional[str] = Field(default=None, max_length=255)

    _name = field_validator("full_name")(_clean_name)


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8)

    _pw = field_validator("new_password")(_check_new_password)


# ------------------- KẾT QUẢ MÀ GEMINI TRẢ VỀ (nội bộ) -------------------
class AIResult(BaseModel):
    """Phần việc giao cho AI. Mọi con số đều được ép về khoảng 0-100."""

    category: str
    category_confidence: int
    summary: str
    keywords: List[str] = Field(default_factory=list)
    has_author_info: bool = False
    has_publish_date: bool = False
    evidence_score: int
    content_score: int
    positives: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    @field_validator("category_confidence", "evidence_score", "content_score", mode="before")
    @classmethod
    def _clamp(cls, v):
        # AI đôi khi trả 105 hoặc "87" (chuỗi). Ép về số nguyên 0-100.
        return max(0, min(100, int(round(float(v)))))


# ------------------------------ DỮ LIỆU RA ------------------------------
class ArticleInfo(BaseModel):
    title: str
    source_domain: str
    author: str
    published_at: str
    url: str


class Criterion(BaseModel):
    """Một thanh điểm trong phần 'Phân tích độ tin nhiệm' (ví dụ Nguồn tin 22/25)."""

    key: str
    label: str
    score: int          # 0-100
    weight: int         # trọng số (25, 15, 20, 20, 20), tổng 100
    points: float       # điểm đạt được = score/100 * weight
    max_points: int     # = weight


class Explanation(BaseModel):
    type: Literal["ok", "warn"]   # ok = dấu ✓, warn = dấu ⚠
    text: str


class SimilarArticle(BaseModel):
    """Bài tương tự tìm bằng embedding (bảng similar_articles)."""

    article_id: int
    title: str
    source_domain: str
    similarity: int     # 0-100 = cosine * 100


class AnalyzeResponse(BaseModel):
    article: ArticleInfo
    category_prediction: str
    category_confidence: int
    summary: str
    keywords: List[str]
    source_score: int
    author_score: int
    evidence_score: int
    crosscheck_score: int
    content_score: int
    trust_score: int
    trust_level: Literal["high", "medium", "low"]
    criteria: List[Criterion]
    explanations: List[Explanation]
    model_name: str
    model_version: str
    analyzed_at: str
    article_id: Optional[int] = None    # id trong bảng articles (có sau khi lưu vào MySQL)
    analysis_id: Optional[int] = None   # id trong bảng article_analysis
    similar: List[SimilarArticle] = []  # tối đa 5 bài giống nhất (backend tự tính, chỉ bài có URL)
