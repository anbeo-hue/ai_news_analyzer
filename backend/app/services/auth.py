"""Đăng ký, đăng nhập, cấp và kiểm tra token.

- Mật khẩu băm bằng bcrypt (có salt riêng từng người, chậm có chủ đích để khó dò ngược).
- Token là JWT ký bằng JWT_SECRET, hết hạn sau 7 ngày. Token chỉ chứa user_id; quyền và trạng thái
  luôn đọc lại từ database, nên khóa tài khoản là có hiệu lực ngay.
- Cột password KHÔNG bao giờ nằm trong dữ liệu trả về (PUBLIC_COLUMNS không có nó).
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from ..config import Settings

TOKEN_DAYS = 7
PUBLIC_COLUMNS = "user_id, full_name, email, avatar, role, status, created_at"


class AuthError(Exception):
    def __init__(self, message: str, status: int = 401):
        super().__init__(message)
        self.status = status


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def check_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:   # mật khẩu > 72 byte, hoặc cột password không phải chuỗi bcrypt
        return False


def make_token(user_id: int, settings: Settings) -> str:
    if not settings.jwt_secret:
        raise AuthError("Chưa cấu hình JWT_SECRET trong file .env", status=503)
    exp = datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.jwt_secret, algorithm="HS256")


def user_id_from_token(token: str, settings: Settings) -> int:
    if not settings.jwt_secret:
        raise AuthError("Chưa cấu hình JWT_SECRET trong file .env", status=503)
    try:
        return int(jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise AuthError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn, hãy đăng nhập lại")


def _public(row: dict) -> dict:
    row = dict(row)
    row.pop("password", None)
    if row.get("created_at"):
        row["created_at"] = row["created_at"].strftime("%Y-%m-%d")
    return row


def get_user(conn, user_id: int) -> Optional[dict]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE user_id = %s", (user_id,))
        row = cur.fetchone()
    return _public(row) if row else None


def login(conn, email: str, password: str) -> dict:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {PUBLIC_COLUMNS}, password FROM users WHERE email = %s", (email,))
        row = cur.fetchone()
    if not row or not check_password(password, row["password"]):
        raise AuthError("Email hoặc mật khẩu chưa đúng")
    if row["status"] == "blocked":
        raise AuthError("Tài khoản đã bị khóa, vui lòng liên hệ quản trị viên", status=403)
    return _public(row)


def update_profile(conn, user_id: int, full_name: str, avatar) -> dict:
    with conn.cursor() as cur:
        cur.execute("UPDATE users SET full_name = %s, avatar = %s WHERE user_id = %s", (full_name, avatar, user_id))
    conn.commit()
    return get_user(conn, user_id)


def change_password(conn, user_id: int, old_password: str, new_password: str) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT password FROM users WHERE user_id = %s", (user_id,))
        row = cur.fetchone()
        # 400 chứ không phải 401: sai mật khẩu cũ không được làm frontend đăng xuất
        if not row or not check_password(old_password, row["password"]):
            raise AuthError("Mật khẩu hiện tại chưa đúng", status=400)
        cur.execute("UPDATE users SET password = %s WHERE user_id = %s", (hash_password(new_password), user_id))
    conn.commit()


def register(conn, full_name: str, email: str, password: str) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            raise AuthError("Email đã được sử dụng", status=409)
        cur.execute(
            "INSERT INTO users (full_name, email, password, role, status) VALUES (%s, %s, %s, 'user', 'active')",
            (full_name, email, hash_password(password)),
        )
        user_id = cur.lastrowid
    conn.commit()
    return get_user(conn, user_id)
