"""Điều phối toàn bộ quy trình phân tích một bài viết.

    (URL hoặc văn bản)
        -> fetcher.py   : lấy nội dung, tiêu đề, tác giả, ngày đăng
        -> gemini.py    : AI tóm tắt, chọn chủ đề, chấm Bằng chứng + Nội dung
        -> embedding.py : vector của bài, so với bài đã có để tìm bài tương tự
        -> scoring.py   : tính điểm Nguồn, Tác giả, Đối chiếu và điểm tổng
        -> AnalyzeResponse (JSON trả về cho frontend)

Tách riêng khỏi main.py để main.py chỉ lo chuyện web (đường dẫn, lỗi HTTP),
còn nghiệp vụ nằm ở đây và kiểm thử được mà không cần chạy server.
"""
import logging
from datetime import datetime, timezone
from typing import Callable, List, Optional, Tuple

from ..config import Settings
from ..schemas import AnalyzeRequest, AnalyzeResponse, ArticleInfo, SimilarArticle
from . import embedding, fetcher, gemini, scoring

MODEL_VERSION = "1.0"
log = logging.getLogger(__name__)


def analyze(req: AnalyzeRequest, settings: Settings, categories: List[str],
            reliability_of: Callable[[str], Optional[float]] = lambda domain: None) -> AnalyzeResponse:
    return analyze_full(req, settings, categories, reliability_of)[0]


def analyze_full(req: AnalyzeRequest, settings: Settings, categories: List[str],
                 reliability_of: Callable[[str], Optional[float]] = lambda domain: None,
                 candidates_of: Callable[[], List[dict]] = lambda: [],
                 source_name_of: Callable[[str], Optional[str]] = lambda domain: None,
                 ) -> Tuple[AnalyzeResponse, fetcher.FetchedArticle, Optional[List[float]]]:
    """Như analyze() nhưng trả kèm nội dung bài đã lấy và vector embedding (None nếu lỗi) để lưu vào MySQL.
    categories: tên chuyên mục AI được chọn. reliability_of(domain): độ tin cậy nguồn, None nếu chưa có.
    candidates_of(): các bài đã có vector để so ([{article_id, title, domain, vector}]).
    source_name_of(domain): tên nguồn trong bảng sources, None nếu chưa có."""
    manual_text = req.url is None

    # 1) Lấy nội dung bài
    if manual_text:
        text = req.text[: settings.max_article_chars]
        first_line = text.strip().splitlines()[0]
        title = first_line[:70] + ("…" if len(first_line) > 70 else "")
        art = fetcher.FetchedArticle(url="", domain="", title=title, text=text, author="", published_at="")
    else:
        art = fetcher.fetch_article(req.url, settings.request_timeout, settings.max_article_chars)
        if art.author and fetcher.is_publisher_name(art.author, source_name_of(art.domain)):
            art.author = ""   # tên báo không phải tác giả; để AI xét has_author_info (và không lưu vào bảng authors)
    text, title, domain = art.text, art.title, art.domain
    author, published, url = art.author, art.published_at, art.url

    # 2) AI phân tích nội dung
    ai = gemini.analyze_with_ai(title, text, settings, categories)

    # 2b) Tìm bài tương tự. Lỗi embedding KHÔNG làm hỏng phân tích: bỏ qua, Đối chiếu giữ mức trung lập.
    try:
        vector = embedding.embed(title, text, settings)
    except embedding.EmbeddingError as e:
        log.warning("Bỏ qua tìm bài tương tự: %s", e)
        vector = None
    matches = embedding.top_similar(vector, candidates_of() if vector else [], settings.similarity_threshold)
    other_scores = embedding.other_source_scores(matches, domain)

    # 3) Tính các điểm bằng quy tắc. Thông tin tác giả/ngày đăng lấy từ thẻ HTML, hoặc từ AI nếu HTML không có.
    has_author = bool(author) or ai.has_author_info
    has_date = bool(published) or ai.has_publish_date
    reliability = reliability_of(domain) if domain else None
    scores = {
        "source": scoring.source_score(domain, reliability),
        "author": scoring.author_score(has_author),
        "evidence": ai.evidence_score,
        "crosscheck": scoring.crosscheck_score(other_scores),
        "content": ai.content_score,
    }
    total = scoring.trust_total(scores)

    return AnalyzeResponse(
        article=ArticleInfo(
            title=title or "(không có tiêu đề)",
            source_domain=domain or "Văn bản nhập tay",
            author=author or ("Có nêu trong bài" if ai.has_author_info else "Không rõ"),
            published_at=published or ("Có nêu trong bài" if ai.has_publish_date else "Không rõ"),
            url=url,
        ),
        category_prediction=ai.category,
        category_confidence=ai.category_confidence,
        summary=ai.summary,
        keywords=ai.keywords,
        source_score=scores["source"],
        author_score=scores["author"],
        evidence_score=scores["evidence"],
        crosscheck_score=scores["crosscheck"],
        content_score=scores["content"],
        trust_score=total,
        trust_level=scoring.trust_level(total),
        criteria=scoring.build_criteria(scores),
        explanations=scoring.build_explanations(
            ai, domain, reliability is not None, has_author, has_date, len(matches),
            len({c["domain"] for c, _ in matches if c.get("domain") and c["domain"] != domain}), manual_text),
        similar=[SimilarArticle(article_id=c["article_id"], title=c["title"], source_domain=c.get("domain") or "",
                                similarity=score) for c, score in matches],
        model_name="mock-ai" if settings.use_mock_ai else settings.gemini_model,
        model_version=MODEL_VERSION,
        analyzed_at=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    ), art, vector
