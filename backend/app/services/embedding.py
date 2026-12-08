"""Embedding (vector số biểu diễn ý nghĩa bài viết) để tìm bài tương tự.

Hai bài nói về cùng một sự việc sẽ có vector "cùng hướng": độ giống cosine gần 1.
Gọi REST API embedContent của Gemini giống gemini.py (key trong header, không đưa lên URL).
Chế độ USE_MOCK_AI=true: tạo vector giả từ các từ trong bài, không gọi mạng.
"""
import hashlib
import math
import re
from typing import List, Optional, Sequence, Tuple

import requests

from ..config import Settings

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
MOCK_MODEL = "mock-embedding"
INPUT_CHARS = 2000   # tiêu đề + đoạn đầu bài là đủ nói bài viết về chuyện gì
MAX_SIMILAR = 5


class EmbeddingError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def model_name(settings: Settings) -> str:
    """Tên ghi vào article_embeddings.model. Chỉ so vector cùng model và cùng số chiều."""
    return MOCK_MODEL if settings.use_mock_ai else settings.embedding_model


def input_text(title: str, text: str) -> str:
    return f"{title}\n\n{text}"[:INPUT_CHARS]


def mock_vector(text: str, dims: int) -> List[float]:
    """Mỗi từ cộng 1 vào một ô (chọn theo hash của từ): bài dùng nhiều từ chung thì vector giống nhau.
    Ổn định theo nội dung, KHÔNG hiểu nghĩa như embedding thật."""
    vec = [0.0] * dims
    for word in re.findall(r"\w+", text.lower()):
        vec[int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16) % dims] += 1.0
    return vec


def call_api(text: str, settings: Settings) -> List[float]:
    if not settings.gemini_api_key:
        raise EmbeddingError("Chưa cấu hình GEMINI_API_KEY", status=503)
    body = {
        "model": f"models/{settings.embedding_model}",
        "content": {"parts": [{"text": text}]},
        "taskType": "SEMANTIC_SIMILARITY",
        "outputDimensionality": settings.embedding_dims,
    }
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    try:
        resp = requests.post(API_URL.format(model=settings.embedding_model), json=body, headers=headers,
                             timeout=settings.request_timeout)
    except requests.RequestException as e:
        raise EmbeddingError(f"Không gọi được embedding: {type(e).__name__}")
    if resp.status_code != 200:
        raise EmbeddingError(f"Embedding trả lỗi {resp.status_code}", status=resp.status_code)
    try:
        values = [float(x) for x in resp.json()["embedding"]["values"]]
    except (KeyError, TypeError, ValueError):
        raise EmbeddingError("Embedding trả dữ liệu sai định dạng")
    if len(values) != settings.embedding_dims:
        raise EmbeddingError(f"Embedding có {len(values)} chiều, cần {settings.embedding_dims}")
    return values


def embed(title: str, text: str, settings: Settings) -> List[float]:
    """Vector của bài. Lỗi thì ném EmbeddingError (nơi gọi quyết định bỏ qua hay không)."""
    if settings.use_mock_ai:
        return mock_vector(input_text(title, text), settings.embedding_dims)
    return call_api(input_text(title, text), settings)


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Độ giống cosine (-1..1). Vector rỗng/toàn 0 hoặc khác số chiều -> 0."""
    if len(a) != len(b):
        return 0.0
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def top_similar(vector: Optional[Sequence[float]], candidates: List[dict], threshold: float,
                limit: int = MAX_SIMILAR) -> List[Tuple[dict, int]]:
    """candidates: [{article_id, vector, ...}]. Trả [(bài, điểm 0-100)] giống nhất trước, chỉ bài có cosine >= threshold.
    shortcut: tính cosine bằng Python trên mọi bài, đủ nhanh với vài nghìn bài; nhiều hơn thì dùng vector database."""
    if not vector:
        return []
    scored = [(c, cosine(vector, c["vector"])) for c in candidates]
    scored = sorted((x for x in scored if x[1] >= threshold), key=lambda x: x[1], reverse=True)[:limit]
    return [(c, min(100, round(s * 100))) for c, s in scored]


def other_source_scores(matches: List[Tuple[dict, int]], own_domain: str) -> List[int]:
    """Điểm giống của các bài từ NGUỒN KHÁC (khác tên miền, tức khác source_id). Cùng nguồn không tính là đối chiếu."""
    return [score for c, score in matches if c.get("domain") and c["domain"] != own_domain]
