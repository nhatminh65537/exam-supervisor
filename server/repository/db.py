"""
server/repository/db.py — Database initialization & connection management.

- init_db(db_path): Đọc schema.sql, executescript, commit. Idempotent.
- get_conn(db_path) → sqlite3.Connection: Thread-local connection.
"""

import sqlite3
import threading
import os

_local = threading.local()

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), '..', 'db', 'schema.sql')


def init_db(db_path: str) -> None:
    """
    Khởi tạo database: đọc schema.sql và thực thi.
    Idempotent — dùng CREATE TABLE IF NOT EXISTS nên gọi nhiều lần không lỗi.
    Tự động tạo thư mục cha nếu chưa tồn tại.
    """
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        schema_sql = f.read()

    conn.executescript(schema_sql)
    conn.commit()
    conn.close()


def get_conn(db_path: str) -> sqlite3.Connection:
    """
    Trả về thread-local sqlite3.Connection.
    Nếu chưa có connection cho thread hiện tại thì tạo mới,
    cấu hình PRAGMA và row_factory = sqlite3.Row.
    """
    if not hasattr(_local, 'connections'):
        _local.connections = {}

    thread_id = threading.get_ident()
    if thread_id not in _local.connections:
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.row_factory = sqlite3.Row
        _local.connections[thread_id] = conn

    return _local.connections[thread_id]
