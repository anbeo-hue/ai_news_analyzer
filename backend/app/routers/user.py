"""API của người dùng đã đăng nhập: lịch sử, bookmark, báo cáo, dashboard.
Mọi câu SQL đều lọc theo user_id lấy từ token, nên không ai đọc/sửa được dữ liệu của người khác."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .. import deps
from ..services.listing import ARTICLE_COLUMNS, ARTICLE_FROM, card, like, one, paged
from .articles import visible_article

router = APIRouter(prefix="/api", tags=["Người dùng"])


class BookmarkIn(BaseModel):
    article_id: int


class ReportIn(BaseModel):
    article_id: int
    reason: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("reason")
    @classmethod
    def _reason(cls, v):
        if not v.strip():
            raise ValueError("Vui lòng chọn lý do báo cáo")
        return v.strip()


# ----------------------------- LỊCH SỬ -----------------------------
@router.get("/history")
def history(q: str = "", page: deps.Page = Depends(deps.page_params), user=Depends(deps.current_user),
            conn=Depends(deps.get_conn)):
    """q: tìm theo tiêu đề bài."""
    cond, args = "", [user["user_id"]]
    if q.strip():
        cond, args = " AND a.title LIKE %s", args + [like(q)]
    with conn.cursor() as cur:
        return paged(
            cur,
            f"h.history_id, h.analysis_id AS history_analysis_id, h.created_at AS history_created_at, {ARTICLE_COLUMNS}",
            f"{ARTICLE_FROM} JOIN analysis_history h ON h.article_id = a.article_id WHERE h.user_id = %s{cond}",
            args, "h.created_at DESC, h.history_id DESC", page,
            lambda r: {"history_id": r["history_id"], "article_id": r["article_id"],
                       "analysis_id": r["history_analysis_id"], "created_at": r["history_created_at"],
                       "article": card(r)},
        )


@router.delete("/history/{history_id}")
def delete_history(history_id: int, user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        n = cur.execute("DELETE FROM analysis_history WHERE history_id = %s AND user_id = %s",
                        (history_id, user["user_id"]))
    conn.commit()
    if not n:   # không có, hoặc là của người khác: trả 404 như nhau
        raise HTTPException(status_code=404, detail="Không tìm thấy mục lịch sử")
    return {"ok": True}


# ----------------------------- BOOKMARK -----------------------------
@router.get("/bookmarks")
def bookmarks(page: deps.Page = Depends(deps.page_params), user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        return paged(cur, f"b.created_at AS bookmarked_at, {ARTICLE_COLUMNS}",
                     f"{ARTICLE_FROM} JOIN bookmarks b ON b.article_id = a.article_id WHERE b.user_id = %s",
                     [user["user_id"]], "b.created_at DESC, b.bookmark_id DESC", page,
                     lambda r: {**card(r), "bookmarked_at": r["bookmarked_at"]})


@router.post("/bookmarks", status_code=201)
def add_bookmark(req: BookmarkIn, user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        visible_article(cur, user, req.article_id)
        # Đã lưu rồi thì bỏ qua (UNIQUE user_id + article_id), không báo lỗi
        cur.execute("INSERT INTO bookmarks (user_id, article_id) VALUES (%s, %s) "
                    "ON DUPLICATE KEY UPDATE bookmark_id = bookmark_id", (user["user_id"], req.article_id))
    conn.commit()
    return {"article_id": req.article_id, "bookmarked": True}


@router.delete("/bookmarks/{article_id}")
def remove_bookmark(article_id: int, user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM bookmarks WHERE user_id = %s AND article_id = %s", (user["user_id"], article_id))
    conn.commit()
    return {"article_id": article_id, "bookmarked": False}


# ----------------------------- BÁO CÁO -----------------------------
REPORT_COLUMNS = """r.report_id, r.article_id, r.reason, r.description, r.status, r.admin_note,
  r.created_at, r.resolved_at, a.title AS article_title"""
REPORT_FROM = "FROM reports r LEFT JOIN articles a ON a.article_id = r.article_id"


def report_row(r: dict) -> dict:
    out = {k: r[k] for k in ("report_id", "article_id", "reason", "description", "status", "admin_note",
                             "created_at", "resolved_at")}
    out["article"] = {"article_id": r["article_id"], "title": r["article_title"]} if r["article_title"] else None
    return out


@router.post("/reports", status_code=201)
def create_report(req: ReportIn, user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        visible_article(cur, user, req.article_id)
        cur.execute("INSERT INTO reports (user_id, article_id, reason, description) VALUES (%s, %s, %s, %s)",
                    (user["user_id"], req.article_id, req.reason, (req.description or "").strip() or None))
        row = one(cur, f"SELECT {REPORT_COLUMNS} {REPORT_FROM} WHERE r.report_id = %s", (cur.lastrowid,))
    conn.commit()
    return report_row(row)


@router.get("/reports/mine")
def my_reports(page: deps.Page = Depends(deps.page_params), user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        return paged(cur, REPORT_COLUMNS, f"{REPORT_FROM} WHERE r.user_id = %s", [user["user_id"]],
                     "r.report_id DESC", page, report_row)


# ----------------------------- DASHBOARD -----------------------------
@router.get("/dashboard")
def dashboard(user=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    """Thống kê trên các bài (không trùng) người dùng đã phân tích, theo kết quả phân tích mới nhất của mỗi bài."""
    uid = user["user_id"]
    mine = (f"{ARTICLE_FROM} JOIN (SELECT DISTINCT article_id FROM analysis_history WHERE user_id = %s) h "
            "ON h.article_id = a.article_id")
    with conn.cursor() as cur:
        totals = one(cur, f"SELECT COUNT(*) AS n, AVG(an.trust_score) AS avg {mine}", (uid,))
        cur.execute(f"SELECT COALESCE(c.name, 'Khác') AS name, COUNT(*) AS n {mine} "
                    "GROUP BY c.category_id, c.name ORDER BY n DESC", (uid,))
        by_category = [{"name": r["name"], "count": r["n"]} for r in cur.fetchall()]
        cur.execute(f"SELECT an.trust_level, COUNT(*) AS n {mine} WHERE an.trust_level IS NOT NULL "
                    "GROUP BY an.trust_level", (uid,))
        by_level = {"high": 0, "medium": 0, "low": 0, **{r["trust_level"]: r["n"] for r in cur.fetchall()}}
        cur.execute("SELECT DATE(created_at) AS d, COUNT(*) AS n FROM analysis_history "
                    "WHERE user_id = %s AND created_at >= CURDATE() - INTERVAL 6 DAY "
                    "GROUP BY DATE(created_at) ORDER BY d", (uid,))
        daily = [{"date": r["d"].isoformat(), "count": r["n"]} for r in cur.fetchall()]
        counts = one(cur, "SELECT (SELECT COUNT(*) FROM bookmarks WHERE user_id = %s) AS bookmarks, "
                          "(SELECT COUNT(*) FROM reports WHERE user_id = %s) AS reports", (uid, uid))
    return {
        "analyzed": totals["n"],
        "avg_trust_score": round(float(totals["avg"] or 0)),
        "by_category": by_category,
        "by_trust_level": by_level,
        "daily": daily,
        "bookmarks": counts["bookmarks"],
        "reports": counts["reports"],
    }
