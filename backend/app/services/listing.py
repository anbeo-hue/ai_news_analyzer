"""Câu SQL và hàm dùng chung cho các danh sách: bài viết kèm nguồn, tác giả, chuyên mục, kết quả phân tích mới nhất.

Các đoạn SQL ở đây là HẰNG SỐ trong code; giá trị người dùng gửi luôn đi qua tham số %s.
"""
from typing import Optional, Sequence

# Một bài có thể được phân tích nhiều lần: chỉ lấy lần mới nhất.
ARTICLE_FROM = """FROM articles a
  LEFT JOIN sources s ON s.source_id = a.source_id
  LEFT JOIN authors au ON au.author_id = a.author_id
  LEFT JOIN categories c ON c.category_id = a.category_id
  LEFT JOIN article_analysis an ON an.article_id = a.article_id
    AND an.analysis_id = (SELECT MAX(x.analysis_id) FROM article_analysis x WHERE x.article_id = a.article_id)"""

ARTICLE_COLUMNS = """a.article_id, a.title, a.url, a.published_at, a.created_at,
  a.source_id, s.name AS source_name, s.domain AS source_domain,
  a.author_id, au.name AS author_name, a.category_id, c.name AS category_name,
  an.analysis_id, an.trust_score, an.trust_level, an.summary"""


def card(r: dict) -> dict:
    """Một dòng ARTICLE_COLUMNS -> bài viết dạng lồng nhau gọn cho frontend."""
    return {
        "article_id": r["article_id"],
        "title": r["title"],
        "url": r["url"] or "",
        "published_at": r["published_at"],
        "created_at": r["created_at"],
        "source": {"source_id": r["source_id"], "name": r["source_name"] or "", "domain": r["source_domain"] or ""},
        "author": {"author_id": r["author_id"], "name": r["author_name"] or ""},
        "category": {"category_id": r["category_id"], "name": r["category_name"] or ""},
        "analysis": None if r["analysis_id"] is None else {
            "analysis_id": r["analysis_id"],
            "trust_score": round(float(r["trust_score"])),
            "trust_level": r["trust_level"],
            "summary": r["summary"] or "",
        },
    }


def paged(cur, columns: str, from_where: str, args: Sequence, order_by: str, page, row=lambda r: r) -> dict:
    """Đếm tổng + lấy một trang. columns/from_where/order_by là hằng số trong code, args là giá trị người dùng."""
    cur.execute(f"SELECT COUNT(*) AS n {from_where}", tuple(args))
    total = cur.fetchone()["n"]
    cur.execute(f"SELECT {columns} {from_where} ORDER BY {order_by} LIMIT %s OFFSET %s",
                (*args, page.page_size, page.offset))
    return {"items": [row(r) for r in cur.fetchall()], "total": total, "page": page.page, "page_size": page.page_size}


def where(conditions: list) -> str:
    """['a = %s', 'b = %s'] -> 'WHERE a = %s AND b = %s' (rỗng nếu không có điều kiện)."""
    return ("WHERE " + " AND ".join(conditions)) if conditions else ""


def like(q: str) -> str:
    """Chuỗi tìm kiếm -> mẫu LIKE '%...%', thoát ký tự \\ % _ do người dùng gõ."""
    return "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def one(cur, sql: str, args: Sequence) -> Optional[dict]:
    cur.execute(sql, tuple(args))
    return cur.fetchone()
