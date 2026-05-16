"""
server/repository/session_repo.py — CRUD cho bảng sessions.

Public API:
- create(conn, data: dict) → int
- update_status(conn, session_id: int, status: str, warnings: list)
- get_by_id(conn, session_id: int) → dict | None
- get_latest(conn) → dict | None
- count_done(conn) → int
"""

import sqlite3
import json


def create(conn: sqlite3.Connection, data: dict) -> int:
    """
    Tạo session mới. session_number được tự động tính = MAX + 1.
    Trả về session_id vừa tạo.

    data yêu cầu các key:
    - session_label, institution_name, institution_unit
    - m_requested, n_requested, s_hallway, hallway_mode
    - too_many_warn (bool, default False)
    """
    # Tự động tính session_number
    row = conn.execute(
        "SELECT COALESCE(MAX(session_number), 0) + 1 AS next_num FROM sessions"
    ).fetchone()
    session_number = row['next_num']

    cursor = conn.execute(
        """INSERT INTO sessions
           (session_number, session_label, institution_name, institution_unit,
            m_requested, n_requested, s_hallway, hallway_mode,
            too_many_warn, status, warnings)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
        (session_number,
         data.get('session_label', ''),
         data.get('institution_name', ''),
         data.get('institution_unit', ''),
         data['m_requested'],
         data['n_requested'],
         data['s_hallway'],
         data['hallway_mode'],
         1 if data.get('too_many_warn') else 0,
         json.dumps(data.get('warnings', []), ensure_ascii=False))
    )
    conn.commit()
    return cursor.lastrowid


def update_status(conn: sqlite3.Connection, session_id: int,
                  status: str, warnings: list = None) -> None:
    """
    Cập nhật status và warnings của session.
    status: 'pending' | 'done' | 'error'
    """
    warnings_json = json.dumps(warnings if warnings is not None else [], ensure_ascii=False)
    conn.execute(
        "UPDATE sessions SET status = ?, warnings = ? WHERE id = ?",
        (status, warnings_json, session_id)
    )
    conn.commit()


def get_by_id(conn: sqlite3.Connection, session_id: int) -> dict | None:
    """Lấy session theo id."""
    row = conn.execute(
        "SELECT * FROM sessions WHERE id = ?",
        (session_id,)
    ).fetchone()
    if row is None:
        return None
    d = dict(row)
    # Parse warnings từ JSON string
    if d.get('warnings'):
        try:
            d['warnings'] = json.loads(d['warnings'])
        except json.JSONDecodeError:
            d['warnings'] = []
    else:
        d['warnings'] = []
    return d


def get_latest(conn: sqlite3.Connection) -> dict | None:
    """Lấy session gần nhất (theo id giảm dần)."""
    row = conn.execute(
        "SELECT * FROM sessions ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    d = dict(row)
    if d.get('warnings'):
        try:
            d['warnings'] = json.loads(d['warnings'])
        except json.JSONDecodeError:
            d['warnings'] = []
    else:
        d['warnings'] = []
    return d


def count_done(conn: sqlite3.Connection) -> int:
    """Đếm số session đã hoàn thành (status = 'done')."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM sessions WHERE status = 'done'"
    ).fetchone()
    return row['cnt']
