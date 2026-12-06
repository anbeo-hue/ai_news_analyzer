"""Kết nối MySQL/MariaDB bằng PyMySQL.

Mọi câu SQL trong dự án dùng tham số %s (PyMySQL tự thoát ký tự), KHÔNG ghép chuỗi -> chống SQL injection.
Mỗi yêu cầu HTTP mở một kết nối rồi đóng (đủ cho đồ án; nhiều người dùng thì chuyển sang pool).
"""
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from .config import Settings


def connect(settings: Settings) -> pymysql.connections.Connection:
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
        cursorclass=DictCursor,   # mỗi dòng trả về là dict {tên cột: giá trị}
        autocommit=False,
        connect_timeout=5,
    )


@contextmanager
def connection(settings: Settings):
    conn = connect(settings)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn):
    """Gói nhiều câu ghi: lỗi ở bất kỳ câu nào thì hoàn tác tất cả."""
    conn.begin()
    try:
        yield conn.cursor()
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def is_connected(settings: Settings) -> bool:
    try:
        with connection(settings) as conn:
            conn.ping(reconnect=False)
        return True
    except pymysql.MySQLError:
        return False
