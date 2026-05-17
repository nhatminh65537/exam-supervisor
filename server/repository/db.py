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


# Thứ tự xóa quan trọng: bảng phụ thuộc xóa trước, bảng gốc xóa sau,
# để không vi phạm ràng buộc FOREIGN KEY khi PRAGMA foreign_keys = ON.
_RESET_TABLES_ORDER = (
    'result_files',
    'hallway_pairs',
    'hallway_room_history',
    'hallway_assignments',
    'assignment_pairs',
    'supervisor_room_history',
    'room_assignments',
    'sessions',
    'upload_logs',
    'rooms',
    'supervisors',
)


def reset_all(conn: sqlite3.Connection) -> dict:
    """Xóa toàn bộ dữ liệu trong DB, đưa hệ thống về trạng thái ban đầu.

    Giữ nguyên schema (CREATE TABLE), chỉ xóa rows và reset AUTOINCREMENT
    counter để id quay về 1 ở lần insert kế tiếp.

    Args:
        conn: Connection tới SQLite.

    Returns:
        Dict {table_name: rows_deleted} — số bản ghi đã xóa ở mỗi bảng.
    """
    counts: dict[str, int] = {}
    try:
        conn.execute("BEGIN")

        for table in _RESET_TABLES_ORDER:
            cur = conn.execute(f"DELETE FROM {table}")
            counts[table] = cur.rowcount if cur.rowcount >= 0 else 0

        # Reset AUTOINCREMENT counter (bảng sqlite_sequence chỉ tồn tại
        # nếu có ít nhất 1 bảng đã từng AUTOINCREMENT).
        try:
            conn.execute("DELETE FROM sqlite_sequence")
        except sqlite3.OperationalError:
            pass

        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return counts
