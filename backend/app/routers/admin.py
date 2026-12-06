"""/api/admin/*: chỉ dành cho admin. Quyền kiểm tra ở backend (deps.require_admin) cho MỌI endpoint trong file:
user thường gọi vào nhận 403, dù frontend có ẩn nút hay không."""
from typing import Literal, Optional

import pymysql
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .. import deps
from ..services import auth, scoring
from ..services.listing import ARTICLE_COLUMNS, ARTICLE_FROM, card, one, paged, where
from .user import REPORT_COLUMNS, REPORT_FROM, report_row

router = APIRouter(prefix="/api/admin", tags=["Quản trị"], dependencies=[Depends(deps.require_admin)])

Status = Literal["active", "inactive"]


def _update(conn, table: str, key: str, row_id: int, fields: dict) -> None:
    """UPDATE một dòng. table/key và tên cột đều do code đặt (tên trường của schema), giá trị đi qua %s."""
    if not fields:
        raise HTTPException(status_code=400, detail="Không có gì để cập nhật")
    sets = ", ".join(f"`{k}` = %s" for k in fields)
    try:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE `{table}` SET {sets} WHERE `{key}` = %s", (*fields.values(), row_id))
            found = one(cur, f"SELECT 1 FROM `{table}` WHERE `{key}` = %s", (row_id,))
        if not found:
            raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu cần sửa")
        conn.commit()
    except pymysql.err.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Giá trị này đã tồn tại")


def _insert(conn, sql: str, args: tuple, duplicate_msg: str) -> int:
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            new_id = cur.lastrowid
        conn.commit()
        return new_id
    except pymysql.err.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=409, detail=duplicate_msg)


def _delete(conn, sql: str, row_id: int) -> None:
    with conn.cursor() as cur:
        n = cur.execute(sql, (row_id,))
    conn.commit()
    if not n:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu cần xóa")


def _like(q: str) -> str:
    """Chuỗi tìm kiếm -> mẫu LIKE '%...%', thoát ký tự \\ % _ do người dùng gõ."""
    return "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _not_blank(v):
    if v is not None and not v.strip():
        raise ValueError("Không được để trống")
    return v.strip() if v is not None else v


# ----------------------------- NGƯỜI DÙNG -----------------------------
class UserUpdate(BaseModel):
    status: Optional[Literal["active", "blocked"]] = None
    role: Optional[Literal["user", "admin"]] = None


USER_COLUMNS = """u.user_id, u.full_name, u.email, u.avatar, u.role, u.status, u.created_at,
  (SELECT COUNT(*) FROM analysis_history h WHERE h.user_id = u.user_id) AS analysis_count"""


def _user_row(r: dict) -> dict:
    return {**r, "created_at": r["created_at"].strftime("%Y-%m-%d")}


@router.get("/users")
def list_users(q: str = "", page: deps.Page = Depends(deps.page_params), conn=Depends(deps.get_conn)):
    cond, args = [], []
    if q.strip():
        cond.append("(u.full_name LIKE %s OR u.email LIKE %s)")
        args += [_like(q)] * 2
    with conn.cursor() as cur:
        return paged(cur, USER_COLUMNS, f"FROM users u {where(cond)}", args, "u.user_id", page, _user_row)


@router.put("/users/{user_id}")
def update_user(user_id: int, req: UserUpdate, admin=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    fields = req.model_dump(exclude_none=True)
    if user_id == admin["user_id"] and (fields.get("status") == "blocked" or fields.get("role") == "user"):
        raise HTTPException(status_code=400, detail="Không thể tự khóa hoặc tự hạ quyền tài khoản của chính mình")
    _update(conn, "users", "user_id", user_id, fields)
    return {"user": auth.get_user(conn, user_id)}


@router.delete("/users/{user_id}")
def delete_user(user_id: int, admin=Depends(deps.current_user), conn=Depends(deps.get_conn)):
    """Xóa kéo theo lịch sử, bookmark, báo cáo của người đó (ON DELETE CASCADE)."""
    if user_id == admin["user_id"]:
        raise HTTPException(status_code=400, detail="Không thể tự xóa tài khoản của chính mình")
    _delete(conn, "DELETE FROM users WHERE user_id = %s", user_id)
    return {"ok": True}


# ----------------------------- NGUỒN TIN -----------------------------
def _clean_domain(v):
    """'https://www.VnExpress.net/abc' hoặc 'vnexpress.net' -> 'vnexpress.net'"""
    if v is None:
        return v
    d = scoring.domain_of(v.strip() if "://" in v else "https://" + v.strip())
    if "." not in d or len(d) > 255:
        raise ValueError("Tên miền chưa đúng, ví dụ: vnexpress.net")
    return d


class SourceIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    domain: str
    source_type: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    reliability_score: float = Field(default=50, ge=0, le=100)
    status: Status = "active"

    _n = field_validator("name")(_not_blank)
    _d = field_validator("domain")(_clean_domain)


class SourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    domain: Optional[str] = None
    source_type: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    reliability_score: Optional[float] = Field(default=None, ge=0, le=100)
    status: Optional[Status] = None

    _n = field_validator("name")(_not_blank)
    _d = field_validator("domain")(_clean_domain)


SOURCE_COLUMNS = """s.source_id, s.name, s.url, s.domain, s.description, s.source_type, s.reliability_score,
  s.status, s.created_at, s.updated_at, (SELECT COUNT(*) FROM articles a WHERE a.source_id = s.source_id) AS article_count"""


def _source_row(r: dict) -> dict:
    return {**r, "reliability_score": float(r["reliability_score"])}


def _get_source(conn, source_id: int) -> dict:
    with conn.cursor() as cur:
        return _source_row(one(cur, f"SELECT {SOURCE_COLUMNS} FROM sources s WHERE s.source_id = %s", (source_id,)))


@router.get("/sources")
def list_sources(page: deps.Page = Depends(deps.page_params), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        return paged(cur, SOURCE_COLUMNS, "FROM sources s", [], "s.reliability_score DESC, s.source_id", page, _source_row)


@router.post("/sources", status_code=201)
def create_source(req: SourceIn, conn=Depends(deps.get_conn)):
    new_id = _insert(conn, "INSERT INTO sources (name, url, domain, description, source_type, reliability_score, status) "
                           "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                     (req.name, f"https://{req.domain}", req.domain, req.description, req.source_type,
                      req.reliability_score, req.status), "Tên miền này đã có trong danh sách nguồn")
    return _get_source(conn, new_id)


@router.put("/sources/{source_id}")
def update_source(source_id: int, req: SourceUpdate, conn=Depends(deps.get_conn)):
    fields = req.model_dump(exclude_unset=True)
    if fields.get("domain"):
        fields["url"] = f"https://{fields['domain']}"
    _update(conn, "sources", "source_id", source_id, fields)
    return _get_source(conn, source_id)


@router.delete("/sources/{source_id}")
def delete_source(source_id: int, conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        if one(cur, "SELECT 1 FROM articles WHERE source_id = %s LIMIT 1", (source_id,)):
            raise HTTPException(status_code=409, detail="Không thể xóa: nguồn đang có bài viết, hãy tắt nguồn thay vì xóa")
    _delete(conn, "DELETE FROM sources WHERE source_id = %s", source_id)
    return {"ok": True}


# ----------------------------- CHUYÊN MỤC -----------------------------
class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None

    _n = field_validator("name")(_not_blank)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    status: Optional[Status] = None

    _n = field_validator("name")(_not_blank)


CATEGORY_COLUMNS = """c.category_id, c.name, c.description, c.status, c.created_at,
  (SELECT COUNT(*) FROM articles a WHERE a.category_id = c.category_id) AS article_count"""


def _get_category(conn, category_id: int) -> dict:
    with conn.cursor() as cur:
        return one(cur, f"SELECT {CATEGORY_COLUMNS} FROM categories c WHERE c.category_id = %s", (category_id,))


@router.get("/categories")
def list_categories(page: deps.Page = Depends(deps.page_params), conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        return paged(cur, CATEGORY_COLUMNS, "FROM categories c", [], "c.category_id", page)


@router.post("/categories", status_code=201)
def create_category(req: CategoryIn, conn=Depends(deps.get_conn)):
    new_id = _insert(conn, "INSERT INTO categories (name, description) VALUES (%s, %s)",
                     (req.name, req.description), "Chuyên mục đã tồn tại")
    return _get_category(conn, new_id)


# Không có DELETE: articles đang tham chiếu tới chuyên mục, chỉ tắt (status = 'inactive').
@router.put("/categories/{category_id}")
def update_category(category_id: int, req: CategoryUpdate, conn=Depends(deps.get_conn)):
    _update(conn, "categories", "category_id", category_id, req.model_dump(exclude_unset=True))
    return _get_category(conn, category_id)


# ----------------------------- BÀI VIẾT -----------------------------
@router.get("/articles")
def list_articles(category_id: Optional[int] = None, trust_level: Optional[Literal["high", "medium", "low"]] = None,
                  q: str = "", page: deps.Page = Depends(deps.page_params), conn=Depends(deps.get_conn)):
    cond, args = [], []
    if category_id is not None:
        cond.append("a.category_id = %s")
        args.append(category_id)
    if trust_level:
        cond.append("an.trust_level = %s")
        args.append(trust_level)
    if q.strip():
        cond.append("a.title LIKE %s")
        args.append(_like(q))
    with conn.cursor() as cur:
        return paged(cur, ARTICLE_COLUMNS, f"{ARTICLE_FROM} {where(cond)}", args, "a.article_id DESC", page, card)


@router.delete("/articles/{article_id}")
def delete_article(article_id: int, conn=Depends(deps.get_conn)):
    """Xóa kéo theo kết quả phân tích, lịch sử, bookmark, báo cáo, bài tương tự (ON DELETE CASCADE)."""
    _delete(conn, "DELETE FROM articles WHERE article_id = %s", article_id)
    return {"ok": True}


# ----------------------------- BÁO CÁO -----------------------------
ReportStatus = Literal["pending", "reviewing", "resolved", "rejected"]
ADMIN_REPORT_COLUMNS = REPORT_COLUMNS + ", r.user_id, u.full_name AS user_name, u.email AS user_email"
ADMIN_REPORT_FROM = REPORT_FROM + " LEFT JOIN users u ON u.user_id = r.user_id"


class ReportUpdate(BaseModel):
    status: ReportStatus
    admin_note: Optional[str] = Field(default=None, max_length=5000)


def _admin_report(r: dict) -> dict:
    return {**report_row(r), "user": {"user_id": r["user_id"], "full_name": r["user_name"], "email": r["user_email"]}}


@router.get("/reports")
def list_reports(status: Optional[ReportStatus] = None, page: deps.Page = Depends(deps.page_params),
                 conn=Depends(deps.get_conn)):
    cond, args = ([], []) if status is None else (["r.status = %s"], [status])
    with conn.cursor() as cur:
        return paged(cur, ADMIN_REPORT_COLUMNS, f"{ADMIN_REPORT_FROM} {where(cond)}", args, "r.report_id DESC",
                     page, _admin_report)


@router.put("/reports/{report_id}")
def update_report(report_id: int, req: ReportUpdate, conn=Depends(deps.get_conn)):
    """Đổi trạng thái + ghi chú. Đã xử lý xong (resolved/rejected) thì ghi resolved_at, mở lại thì xóa."""
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE reports SET status = %s, admin_note = %s, "
            "resolved_at = IF(%s IN ('resolved', 'rejected'), NOW(), NULL) WHERE report_id = %s",
            (req.status, (req.admin_note or "").strip() or None, req.status, report_id))
        row = one(cur, f"SELECT {ADMIN_REPORT_COLUMNS} {ADMIN_REPORT_FROM} WHERE r.report_id = %s", (report_id,))
    conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")
    return _admin_report(row)


# ----------------------------- TỔNG QUAN -----------------------------
@router.get("/stats")
def stats(conn=Depends(deps.get_conn)):
    with conn.cursor() as cur:
        c = one(cur, """SELECT
            (SELECT COUNT(*) FROM users WHERE role = 'user') AS users,
            (SELECT COUNT(*) FROM users WHERE role = 'user' AND status = 'active') AS active_users,
            (SELECT COUNT(*) FROM articles) AS articles,
            (SELECT COUNT(*) FROM sources) AS sources,
            (SELECT COUNT(*) FROM analysis_history) AS analyses,
            (SELECT COUNT(*) FROM bookmarks) AS bookmarks,
            (SELECT COUNT(*) FROM reports) AS reports,
            (SELECT COUNT(*) FROM reports WHERE status = 'pending') AS pending_reports""", ())
        cur.execute("SELECT DATE(created_at) AS d, COUNT(*) AS n FROM analysis_history "
                    "WHERE created_at >= CURDATE() - INTERVAL 6 DAY GROUP BY DATE(created_at) ORDER BY d")
        daily = [{"date": r["d"].isoformat(), "count": r["n"]} for r in cur.fetchall()]
        cur.execute(f"SELECT an.trust_level, COUNT(*) AS n {ARTICLE_FROM} WHERE an.trust_level IS NOT NULL "
                    "GROUP BY an.trust_level")
        by_level = {"high": 0, "medium": 0, "low": 0, **{r["trust_level"]: r["n"] for r in cur.fetchall()}}
        cur.execute("SELECT c.name, COUNT(a.article_id) AS n FROM categories c "
                    "LEFT JOIN articles a ON a.category_id = c.category_id GROUP BY c.category_id, c.name ORDER BY n DESC")
        by_category = [{"name": r["name"], "count": r["n"]} for r in cur.fetchall()]
        cur.execute(f"SELECT {ADMIN_REPORT_COLUMNS} {ADMIN_REPORT_FROM} ORDER BY r.report_id DESC LIMIT 4")
        recent = [_admin_report(r) for r in cur.fetchall()]
    return {**c, "daily": daily, "by_trust_level": by_level, "by_category": by_category, "recent_reports": recent}

