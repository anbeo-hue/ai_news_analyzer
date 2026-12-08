"""In bảng độ giống (cosine) giữa mọi cặp bài có vector, để chọn SIMILARITY_THRESHOLD.

Chạy từ thư mục backend:  python scripts/bang_cosine.py
Chỉ đọc database, không gọi Gemini, không sửa gì.
"""
import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.services import embedding  # noqa: E402


def main():
    s = get_settings()
    with db.connection(s) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT a.article_id, a.title, COALESCE(src.domain, 'dán tay') AS domain, e.vector
               FROM articles a JOIN article_embeddings e ON e.article_id = a.article_id
               LEFT JOIN sources src ON src.source_id = a.source_id
               WHERE e.model = %s AND e.dims = %s ORDER BY a.article_id""",
            (embedding.model_name(s), s.embedding_dims),
        )
        rows = cur.fetchall()
    print(f"{len(rows)} bài có vector | ngưỡng hiện tại: {s.similarity_threshold}\n")
    for r in rows:
        print(f"  [{r['article_id']}] {r['domain']}: {r['title'][:70]}")
    pairs = sorted(
        ((embedding.cosine(json.loads(a["vector"]), json.loads(b["vector"])), a, b) for a, b in combinations(rows, 2)),
        key=lambda x: -x[0],
    )
    print("\nCosine  Cặp (cao xuống thấp)")
    for c, a, b in pairs:
        mark = "  <- trên ngưỡng" if c >= s.similarity_threshold else ""
        print(f" {c:.3f}  [{a['article_id']}] x [{b['article_id']}]{mark}")


if __name__ == "__main__":
    main()
