"""/api/articles: danh sách bài cho trang chủ và chi tiết một bài."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from .. import deps
from ..services import storage
from ..services.listing import ARTICLE_COLUMNS, ARTICLE_FROM, card, one, paged, where

router = APIRouter(prefix="/api/articles", tags=["Bài viết"])


def visible_article(cur, user: dict, article_id: int) -> dict:
    """Bài có URL: ai đăng nhập cũng xem được. Bài dán tay (có thể là văn bản riêng tư): chỉ người đã
    phân tích nó hoặc admin. Không thấy thì 404 (không tiết lộ là bài có tồn tại)."""
    row = one(cur, f"SELECT {ARTICLE_COLUMNS} {ARTICLE_FROM} WHERE a.article_id = %s", (article_id,))
    if row and not row["url"] and user["role"] != "admin":
        mine = one(cur, "SELECT 1 FROM analysis_history WHERE user_id = %s AND article_id = %s LIMIT 1",
                   (user["user_id"], article_id))
        row = row if mine else None
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết")
    return row


@router.get("")
def list_articles(category_id: Optional[int] = None, page: deps.Page = Depends(deps.page_params),
                  conn=Depends(deps.get_conn)):
    """Trang chủ (không cần đăng nhập): bài có URL và đã phân tích, mới nhất trước. Không gồm bài dán tay."""
    cond, args = ["a.url IS NOT NULL", "a.url <> ''", "an.analysis_id IS NOT NULL"], []
    if category_id is not None:
        cond.append("a.category_id = %s")
        args.append(category_id)
    with conn.cursor() as cur:
        return paged(cur, ARTICLE_COLUMNS, f"{ARTICLE_FROM} {where(cond)}", args,
                     "COALESCE(a.published_at, a.created_at) DESC, a.article_id DESC", page, card)


@router.get("/{article_id}")
def get_article(article_id: int, user: dict = Depends(deps.current_user), conn=Depends(deps.get_conn)):
    """Bài viết + kết quả phân tích mới nhất (có explanations, criteria) + bài tương tự + đã lưu chưa."""
    with conn.cursor() as cur:
        art = card(visible_article(cur, user, article_id))
        cur.execute(f"""SELECT {ARTICLE_COLUMNS}, sa.similarity_score {ARTICLE_FROM}
                        JOIN similar_articles sa ON sa.similar_article_id = a.article_id
                        WHERE sa.article_id = %s ORDER BY sa.similarity_score DESC LIMIT 5""", (article_id,))
        similar = [{"article": card(r), "score": round(float(r["similarity_score"]))} for r in cur.fetchall()]
        if not similar and art["category"]["category_id"]:
            # Chưa có bài tương tự (cần embedding): gợi ý bài có URL cùng chuyên mục
            cur.execute(f"""SELECT {ARTICLE_COLUMNS} {ARTICLE_FROM}
                            WHERE a.category_id = %s AND a.article_id <> %s AND a.url <> ''
                              AND an.analysis_id IS NOT NULL
                            ORDER BY a.article_id DESC LIMIT 3""", (art["category"]["category_id"], article_id))
            similar = [{"article": card(r), "score": 0} for r in cur.fetchall()]
        saved = one(cur, "SELECT 1 FROM bookmarks WHERE user_id = %s AND article_id = %s",
                    (user["user_id"], article_id))
    result = storage.latest_result(conn, article_id)
    return {**art, "analysis": result and result.model_dump(), "similar": similar, "bookmarked": bool(saved)}
