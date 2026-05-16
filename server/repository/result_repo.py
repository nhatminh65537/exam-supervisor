"""
server/repository/result_repo.py — Lưu & truy xuất file Excel kết quả.

Public API:
- save(conn, session_id: int, file_type: str,
       filename: str, file_data: bytes) → int
- get(conn, result_id: int) → dict | None
- get_by_session(conn, session_id: int, file_type: str) → dict | None
"""

import sqlite3


def save(conn: sqlite3.Connection, session_id: int, file_type: str,
         filename: str, file_data: bytes) -> int:
    """
    Lưu file Excel kết quả vào DB.
    file_type: 'PHANCONG' | 'GIAMSAT'
    Trả về result_id.
    """
    cursor = conn.execute(
        """INSERT INTO result_files (session_id, file_type, filename, file_data)
           VALUES (?, ?, ?, ?)""",
        (session_id, file_type, filename, file_data)
    )
    conn.commit()
    return cursor.lastrowid


def get(conn: sqlite3.Connection, result_id: int) -> dict | None:
    """
    Lấy thông tin file kết quả theo result_id.
    Trả về dict với keys: id, session_id, file_type, filename, file_data, created_at.
    """
    row = conn.execute(
        "SELECT id, session_id, file_type, filename, file_data, created_at "
        "FROM result_files WHERE id = ?",
        (result_id,)
    ).fetchone()
    return dict(row) if row else None


def get_by_session(conn: sqlite3.Connection, session_id: int,
                   file_type: str = None) -> dict | None:
    """
    Lấy file kết quả theo session_id và (tuỳ chọn) file_type.
    Nếu không chỉ định file_type, trả về bản ghi đầu tiên tìm thấy.
    """
    if file_type:
        row = conn.execute(
            "SELECT id, session_id, file_type, filename, file_data, created_at "
            "FROM result_files WHERE session_id = ? AND file_type = ? "
            "ORDER BY id DESC LIMIT 1",
            (session_id, file_type)
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT id, session_id, file_type, filename, file_data, created_at "
            "FROM result_files WHERE session_id = ? "
            "ORDER BY id DESC LIMIT 1",
            (session_id,)
        ).fetchone()
    return dict(row) if row else None
