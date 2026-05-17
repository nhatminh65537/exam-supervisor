"""
server/repository/room_repo.py — CRUD cho bảng rooms.

Public API:
- upsert(conn, room: dict) → str
- upsert_many(conn, rooms: list[dict]) → dict
- get_by_id(conn, room_id: int) → dict | None
- get_by_ma_phong(conn, ma_phong: str) → dict | None
- get_many(conn, limit: int) → list[dict]
- count(conn) → int
- has_hallway_history(conn, supervisor_id: int, room_id: int) → bool
"""

import sqlite3
import datetime


def upsert(conn: sqlite3.Connection, room: dict) -> str:
    """
    INSERT OR UPDATE room dựa trên ma_phong (natural key).
    Trả về 'inserted' hoặc 'updated'.
    """
    r = _upsert_no_commit(conn, room)
    conn.commit()
    return r


def _upsert_no_commit(conn: sqlite3.Connection, room: dict) -> str:
    """Như upsert() nhưng KHÔNG commit — để upsert_many gom 1 transaction."""
    existing = conn.execute(
        "SELECT id FROM rooms WHERE ma_phong = ?",
        (room['ma_phong'],)
    ).fetchone()

    now = datetime.datetime.now().isoformat()

    if existing is None:
        conn.execute(
            """INSERT INTO rooms (ma_phong, ghi_chu, created_at, updated_at)
               VALUES (?, ?, ?, ?)""",
            (room['ma_phong'], room.get('ghi_chu'), now, now)
        )
        return 'inserted'
    else:
        conn.execute(
            """UPDATE rooms SET ghi_chu = ?, updated_at = ? WHERE ma_phong = ?""",
            (room.get('ghi_chu'), now, room['ma_phong'])
        )
        return 'updated'


def upsert_many(conn: sqlite3.Connection, rooms: list[dict]) -> dict:
    """
    Batch upsert nhiều room trong 1 transaction.
    Trả về dict {'inserted': N, 'updated': M}.
    """
    result = {'inserted': 0, 'updated': 0}
    try:
        for r in rooms:
            res = _upsert_no_commit(conn, r)
            result[res] += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return result


def get_by_id(conn: sqlite3.Connection, room_id: int) -> dict | None:
    """Lấy room theo DB id."""
    row = conn.execute(
        "SELECT id, ma_phong, ghi_chu FROM rooms WHERE id = ?",
        (room_id,)
    ).fetchone()
    return dict(row) if row else None


def get_by_ma_phong(conn: sqlite3.Connection, ma_phong: str) -> dict | None:
    """Lấy room theo mã phòng."""
    row = conn.execute(
        "SELECT id, ma_phong, ghi_chu FROM rooms WHERE ma_phong = ?",
        (ma_phong,)
    ).fetchone()
    return dict(row) if row else None


def get_many(conn: sqlite3.Connection, limit: int = 100) -> list[dict]:
    """Lấy `limit` phòng có usage nhỏ nhất, tie-break ngẫu nhiên.

    Usage = số lần phòng được coi (supervisor_room_history)
          + số lần phòng được giám sát hành lang (hallway_room_history).
    """
    rows = conn.execute(
        """
        SELECT r.id, r.ma_phong, r.ghi_chu,
               ((SELECT COUNT(*) FROM supervisor_room_history
                 WHERE room_id = r.id)
              + (SELECT COUNT(*) FROM hallway_room_history
                 WHERE room_id = r.id)) AS usage_count
        FROM rooms r
        ORDER BY usage_count ASC, RANDOM()
        LIMIT ?
        """,
        (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def count(conn: sqlite3.Connection) -> int:
    """Đếm tổng số phòng trong DB."""
    row = conn.execute("SELECT COUNT(*) AS cnt FROM rooms").fetchone()
    return row['cnt']


def has_hallway_history(conn: sqlite3.Connection, supervisor_id: int, room_id: int) -> bool:
    """
    C4 check: supervisor này đã từng giám sát hành lang phòng này chưa?
    """
    row = conn.execute(
        "SELECT 1 FROM hallway_room_history WHERE supervisor_id = ? AND room_id = ? LIMIT 1",
        (supervisor_id, room_id)
    ).fetchone()
    return row is not None
