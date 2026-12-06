"""Những thứ dùng chung cho mọi router: cấu hình, kết nối database, người dùng hiện tại, phân trang.

Mỗi request dùng MỘT kết nối (get_conn): FastAPI gọi get_conn một lần rồi chia sẻ cho current_user
và endpoint, cuối request tự đóng.
"""
from dataclasses import dataclass

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import db
from .config import get_settings
from .services import auth

settings = get_settings()
_bearer = HTTPBearer(auto_error=False)


def get_conn():
    with db.connection(settings) as conn:
        yield conn


def current_user(cred: HTTPAuthorizationCredentials = Depends(_bearer), conn=Depends(get_conn)) -> dict:
    """Bắt buộc đăng nhập: thiếu/sai/hết hạn token hoặc tài khoản bị khóa -> 401 (frontend tự đăng xuất)."""
    if cred is None:
        raise auth.AuthError("Vui lòng đăng nhập")
    user = auth.get_user(conn, auth.user_id_from_token(cred.credentials, settings))
    if not user or user["status"] == "blocked":
        raise auth.AuthError("Tài khoản không tồn tại hoặc đã bị khóa")
    return user


def require_admin(user: dict = Depends(current_user)) -> dict:
    """Quyền đọc lại từ database ở mỗi request, không tin vai trò do frontend gửi."""
    if user["role"] != "admin":
        raise auth.AuthError("Bạn không có quyền quản trị", status=403)
    return user


@dataclass
class Page:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def page_params(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> Page:
    return Page(page, page_size)
