"""Tạo (hoặc đặt lại mật khẩu đã băm cho) 2 tài khoản mẫu.

Chạy từ thư mục backend:  python scripts/seed.py
Chạy lại nhiều lần không sao: email đã có thì chỉ cập nhật mật khẩu, quyền và trạng thái.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.services.auth import hash_password  # noqa: E402

ACCOUNTS = [
    ("Quản trị viên", "admin@ainews.vn", "admin123", "admin"),
    ("Người dùng mẫu", "user@ainews.vn", "user1234", "user"),
]


def seed(conn):
    with db.transaction(conn) as cur:
        for name, email, password, role in ACCOUNTS:
            cur.execute(
                "INSERT INTO users (full_name, email, password, role, status) VALUES (%s, %s, %s, %s, 'active') "
                "ON DUPLICATE KEY UPDATE password = VALUES(password), role = VALUES(role), status = 'active'",
                (name, email, hash_password(password), role),
            )


if __name__ == "__main__":
    settings = get_settings()
    with db.connection(settings) as conn:
        seed(conn)
    for _name, email, password, role in ACCOUNTS:
        print(f"OK  {email} / {password}  ({role})  -> database {settings.db_name}")
