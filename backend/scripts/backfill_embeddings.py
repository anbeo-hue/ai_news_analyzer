"""Tạo embedding cho các bài đã có trong database nhưng chưa có vector, rồi tính lại similar_articles.

Chạy từ thư mục backend (sau migration 003):  python scripts/backfill_embeddings.py
    --delay 1.0   số giây nghỉ giữa hai lần gọi Gemini (gói miễn phí giới hạn số lượt mỗi phút)
Chạy lại nhiều lần không sao: bài đã có vector cùng model/số chiều thì bỏ qua.
Không chấm lại điểm Đối chiếu chéo của các lần phân tích cũ (chỉ ảnh hưởng lần phân tích sau).
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.services import embedding, storage  # noqa: E402


def missing_articles(conn, model: str, dims: int) -> list:
    with conn.cursor() as cur:
        cur.execute(
            """SELECT a.article_id, a.title, a.content FROM articles a
               LEFT JOIN article_embeddings e ON e.article_id = a.article_id AND e.model = %s AND e.dims = %s
               WHERE e.article_id IS NULL ORDER BY a.article_id""",
            (model, dims),
        )
        return cur.fetchall()


def embed_missing(conn, settings, delay: float, sleep=time.sleep) -> int:
    model, done = embedding.model_name(settings), 0
    rows = missing_articles(conn, model, settings.embedding_dims)
    for i, r in enumerate(rows):
        if i and not settings.use_mock_ai:
            sleep(delay)
        for attempt in range(2):
            try:
                vector = embedding.embed(r["title"], r["content"], settings)
            except embedding.EmbeddingError as e:
                if e.status == 429 and attempt == 0:
                    print("  vượt giới hạn, nghỉ 60 giây rồi thử lại")
                    sleep(60)
                    continue
                print(f"  bỏ qua bài {r['article_id']}: {e}")
                break
            with db.transaction(conn) as cur:
                storage.save_embedding(cur, r["article_id"], model, vector)
            done += 1
            print(f"  [{i + 1}/{len(rows)}] bài {r['article_id']}")
            break
    return done


def recompute_similar(conn, settings) -> int:
    """Tính lại danh sách bài tương tự cho MỌI bài đã có vector (chỉ ghép với bài có URL)."""
    model, dims = embedding.model_name(settings), settings.embedding_dims
    with conn.cursor() as cur:
        cur.execute("""SELECT article_id, vector FROM article_embeddings WHERE model = %s AND dims = %s""",
                    (model, dims))
        rows = cur.fetchall()
    candidates = storage.embedding_candidates(conn, model, dims)
    with db.transaction(conn) as cur:
        cur.execute("DELETE FROM similar_articles")
        for r in rows:
            vector = json.loads(r["vector"])
            others = [c for c in candidates if c["article_id"] != r["article_id"]]
            matches = embedding.top_similar(vector, others, settings.similarity_threshold)
            # has_url=False: ở đây đã tính cho mọi bài, không cần thêm chiều ngược lại
            storage.replace_similar(cur, r["article_id"], [(c["article_id"], s) for c, s in matches], False)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()
    settings = get_settings()
    print(f"Model: {embedding.model_name(settings)} ({settings.embedding_dims} chiều), "
          f"ngưỡng {settings.similarity_threshold}")
    with db.connection(settings) as conn:
        print(f"Đã tạo {embed_missing(conn, settings, args.delay)} vector mới")
        print(f"Đã tính lại bài tương tự cho {recompute_similar(conn, settings)} bài")


if __name__ == "__main__":
    main()
