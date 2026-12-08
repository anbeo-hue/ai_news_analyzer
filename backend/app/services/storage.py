"""Đọc/ghi kết quả phân tích trong MySQL.

Bảng dùng: categories, sources, authors, articles, article_analysis, analysis_history,
article_embeddings, similar_articles.
Mọi câu SQL dùng tham số %s, không ghép chuỗi.
"""
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .. import db
from ..schemas import AnalyzeResponse, ArticleInfo, Explanation, SimilarArticle
from . import scoring
from .fetcher import FetchedArticle


# ----------------------------- URL -----------------------------
def normalize_url(url: str) -> str:
    """Bỏ #fragment, bỏ tham số utm_*, bỏ dấu / ở cuối. Tên miền viết thường (không phân biệt hoa thường)."""
    p = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                       if not k.lower().startswith("utm_")])
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), query, ""))


def url_hash(url: str) -> str:
    return hashlib.sha256(normalize_url(url).encode("utf-8")).hexdigest()


# ----------------------------- ĐỌC -----------------------------
def active_categories(conn) -> Dict[str, int]:
    """{tên chuyên mục: category_id} của các chuyên mục đang bật."""
    with conn.cursor() as cur:
        cur.execute("SELECT category_id, name FROM categories WHERE status = 'active' ORDER BY category_id")
        return {r["name"]: r["category_id"] for r in cur.fetchall()}


def reliability(conn, domain: str) -> Optional[float]:
    with conn.cursor() as cur:
        cur.execute("SELECT reliability_score FROM sources WHERE domain = %s", (domain,))
        row = cur.fetchone()
    return None if row is None else float(row["reliability_score"])


def source_name(conn, domain: str) -> Optional[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT name FROM sources WHERE domain = %s", (domain,))
        row = cur.fetchone()
    return row["name"] if row else None


def find_cached(conn, hash_: str) -> Optional[AnalyzeResponse]:
    """Kết quả phân tích mới nhất của URL này, None nếu chưa từng phân tích."""
    with conn.cursor() as cur:
        cur.execute("SELECT article_id FROM articles WHERE url_hash = %s", (hash_,))
        row = cur.fetchone()
    return latest_result(conn, row["article_id"]) if row else None


def embedding_candidates(conn, model: str, dims: int, exclude_hash: Optional[str] = None,
                         exclude_id: Optional[int] = None) -> List[dict]:
    """Các bài CÓ URL đã có vector cùng model/số chiều: [{article_id, title, domain, vector}].
    Bài dán tay không bao giờ là bài tương tự của người khác (có thể là văn bản riêng tư)."""
    with conn.cursor() as cur:
        cur.execute(
            """SELECT a.article_id, a.title, s.domain, e.vector
               FROM article_embeddings e
               JOIN articles a ON a.article_id = e.article_id
               LEFT JOIN sources s ON s.source_id = a.source_id
               WHERE e.model = %s AND e.dims = %s AND a.url IS NOT NULL AND a.url <> ''
                 AND (%s IS NULL OR NOT (a.url_hash <=> %s)) AND a.article_id <> %s""",
            (model, dims, exclude_hash, exclude_hash, exclude_id or 0),
        )
        rows = cur.fetchall()
    return [{**r, "domain": r["domain"] or "", "vector": json.loads(r["vector"])} for r in rows]


def similar_of(conn, article_id: int) -> List[SimilarArticle]:
    with conn.cursor() as cur:
        cur.execute(
            """SELECT a.article_id, a.title, s.domain, sa.similarity_score
               FROM similar_articles sa
               JOIN articles a ON a.article_id = sa.similar_article_id
               LEFT JOIN sources s ON s.source_id = a.source_id
               WHERE sa.article_id = %s AND a.url <> ''
               ORDER BY sa.similarity_score DESC LIMIT 5""",
            (article_id,),
        )
        return [SimilarArticle(article_id=r["article_id"], title=r["title"], source_domain=r["domain"] or "",
                               similarity=round(float(r["similarity_score"]))) for r in cur.fetchall()]


def latest_result(conn, article_id: int) -> Optional[AnalyzeResponse]:
    """Kết quả phân tích mới nhất của bài (đủ các trường như POST /api/analyze), None nếu chưa có."""
    with conn.cursor() as cur:
        cur.execute(
            """SELECT a.article_id, a.title, a.url, a.published_at, s.domain, au.name AS author_name, an.*
               FROM articles a
               JOIN article_analysis an ON an.article_id = a.article_id
               LEFT JOIN sources s ON s.source_id = a.source_id
               LEFT JOIN authors au ON au.author_id = a.author_id
               WHERE a.article_id = %s
               ORDER BY an.analysis_id DESC LIMIT 1""",
            (article_id,),
        )
        r = cur.fetchone()
    if not r:
        return None
    scores = {k: round(float(r[f"{k}_score"])) for k, _label, _w in scoring.CRITERIA}
    return AnalyzeResponse(
        article=ArticleInfo(
            title=r["title"],
            source_domain=r["domain"] or "",
            author=r["author_name"] or "Không rõ",
            published_at=r["published_at"].isoformat() if r["published_at"] else "Không rõ",
            url=r["url"] or "",
        ),
        category_prediction=r["category_prediction"] or "",
        category_confidence=round(float(r["category_confidence"] or 0)),
        summary=r["summary"] or "",
        keywords=[k.strip() for k in (r["keywords"] or "").split(",") if k.strip()],
        source_score=scores["source"],
        author_score=scores["author"],
        evidence_score=scores["evidence"],
        crosscheck_score=scores["crosscheck"],
        content_score=scores["content"],
        trust_score=round(float(r["trust_score"])),
        trust_level=r["trust_level"],
        criteria=scoring.build_criteria(scores),
        explanations=[Explanation(**e) for e in json.loads(r["explanations"] or "[]")],
        model_name=r["model_name"] or "",
        model_version=r["model_version"] or "",
        analyzed_at=r["analyzed_at"].strftime("%Y-%m-%d"),
        article_id=r["article_id"],
        analysis_id=r["analysis_id"],
        similar=similar_of(conn, article_id),
    )


# ----------------------------- GHI -----------------------------
def _to_datetime(value: str) -> Optional[datetime]:
    """'2026-11-01T08:00:00+07:00' -> datetime (giờ theo múi giờ của bài). Không đọc được thì None."""
    try:
        return datetime.fromisoformat(value.strip()).replace(tzinfo=None)
    except (ValueError, AttributeError):
        return None


def save_embedding(cur, article_id: int, model: str, vector: Sequence[float]) -> None:
    cur.execute(
        "INSERT INTO article_embeddings (article_id, model, dims, vector) VALUES (%s, %s, %s, %s) "
        "ON DUPLICATE KEY UPDATE model = VALUES(model), dims = VALUES(dims), vector = VALUES(vector), "
        "created_at = CURRENT_TIMESTAMP",
        (article_id, model[:100], len(vector), json.dumps(list(vector))),
    )


def replace_similar(cur, article_id: int, matches: List[Tuple[int, int]], has_url: bool) -> None:
    """Ghi lại danh sách bài tương tự của article_id: [(similar_article_id, điểm 0-100)].
    Bài có URL thì thêm cả chiều ngược lại để bài cũ cũng thấy bài mới (bài dán tay thì không, vì là riêng tư)."""
    cur.execute("DELETE FROM similar_articles WHERE article_id = %s", (article_id,))
    for other_id, score in matches:
        pairs = [(article_id, other_id)] + ([(other_id, article_id)] if has_url else [])
        for a, b in pairs:
            cur.execute(
                "INSERT INTO similar_articles (article_id, similar_article_id, similarity_score) VALUES (%s, %s, %s) "
                "ON DUPLICATE KEY UPDATE similarity_score = VALUES(similarity_score)",
                (a, b, score),
            )


def add_history(conn, user_id: int, article_id: int, analysis_id: int) -> None:
    with db.transaction(conn) as cur:
        cur.execute("INSERT INTO analysis_history (user_id, article_id, analysis_id) VALUES (%s, %s, %s)",
                    (user_id, article_id, analysis_id))


def save(conn, user_id: int, url: Optional[str], res: AnalyzeResponse, art: FetchedArticle,
         categories: Dict[str, int], vector: Optional[Sequence[float]] = None,
         embedding_model: str = "") -> AnalyzeResponse:
    """Ghi sources/authors (nếu mới) -> articles -> article_analysis -> analysis_history
    (+ article_embeddings, similar_articles nếu có vector) trong MỘT transaction.
    url: URL người dùng gửi (None nếu dán văn bản)."""
    with db.transaction(conn) as cur:
        source_id = author_id = None
        if art.domain:
            # Tên miền mới: thêm nguồn với điểm 50 để admin chỉnh sau. LAST_INSERT_ID(...) lấy id có sẵn khi trùng.
            cur.execute(
                "INSERT INTO sources (name, url, domain, reliability_score) VALUES (%s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE source_id = LAST_INSERT_ID(source_id)",
                (art.domain, f"https://{art.domain}", art.domain, scoring.UNKNOWN_SOURCE_SCORE),
            )
            source_id = cur.lastrowid
        if art.author and source_id:
            name = art.author[:150]
            cur.execute("SELECT author_id FROM authors WHERE name = %s AND source_id = %s LIMIT 1", (name, source_id))
            row = cur.fetchone()
            if row:
                author_id = row["author_id"]
            else:
                cur.execute("INSERT INTO authors (source_id, name) VALUES (%s, %s)", (source_id, name))
                author_id = cur.lastrowid

        # URL đã có bài nhưng chưa có kết quả (hoặc 2 người gửi cùng lúc): cập nhật bài cũ thay vì báo trùng url_hash.
        cur.execute(
            """INSERT INTO articles (source_id, author_id, category_id, title, content, url, url_hash, published_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE article_id = LAST_INSERT_ID(article_id), source_id = VALUES(source_id),
                 author_id = VALUES(author_id), category_id = VALUES(category_id), title = VALUES(title),
                 content = VALUES(content), published_at = VALUES(published_at)""",
            (source_id, author_id, categories.get(res.category_prediction), res.article.title[:500], art.text,
             url and normalize_url(url), url and url_hash(url), _to_datetime(art.published_at)),
        )
        article_id = cur.lastrowid

        cur.execute(
            """INSERT INTO article_analysis (article_id, category_prediction, category_confidence, summary, keywords,
                 source_score, author_score, evidence_score, crosscheck_score, content_score, trust_score,
                 trust_level, explanations, model_name, model_version)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (article_id, res.category_prediction[:100], res.category_confidence, res.summary, ", ".join(res.keywords),
             res.source_score, res.author_score, res.evidence_score, res.crosscheck_score, res.content_score,
             res.trust_score, res.trust_level,
             json.dumps([e.model_dump() for e in res.explanations], ensure_ascii=False),
             res.model_name[:150], res.model_version[:100]),
        )
        analysis_id = cur.lastrowid

        cur.execute("INSERT INTO analysis_history (user_id, article_id, analysis_id) VALUES (%s, %s, %s)",
                    (user_id, article_id, analysis_id))

        if vector:
            save_embedding(cur, article_id, embedding_model, vector)
            replace_similar(cur, article_id, [(x.article_id, x.similarity) for x in res.similar], bool(url))
    return res.model_copy(update={"article_id": article_id, "analysis_id": analysis_id})
