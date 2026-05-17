"""
server/repository/supervisor_repo.py — CRUD cho bảng supervisors.

Public API:
- upsert(conn, supervisor: dict) → str
- upsert_many(conn, supervisors: list[dict]) → dict
- get_by_id(conn, supervisor_id: int) → dict | None
- get_by_ma_gv(conn, ma_gv: str) → dict | None
- get_many(conn, limit: int) → list[dict]
- count(conn) → int
- has_room_history(conn, supervisor_id: int, room_id: int) → bool
- has_pair_history(conn, sup_a_id: int, sup_b_id: int) → bool
- count_room_history(conn, supervisor_id: int) → int
- count_pairs_used(conn) → int
"""

import sqlite3
import datetime


def upsert(conn: sqlite3.Connection, supervisor: dict) -> str:
    """
    INSERT OR UPDATE supervisor dựa trên ma_gv (natural key).
    Trả về 'inserted' hoặc 'updated'.
    """
    r = _upsert_no_commit(conn, supervisor)
    conn.commit()
    return r


def _upsert_no_commit(conn: sqlite3.Connection, supervisor: dict) -> str:
    """Như upsert() nhưng KHÔNG commit — để upsert_many gom 1 transaction."""
    existing = conn.execute(
        "SELECT id FROM supervisors WHERE ma_gv = ?",
        (supervisor['ma_gv'],)
    ).fetchone()

    now = datetime.datetime.now().isoformat()

    if existing is None:
        conn.execute(
            """INSERT INTO supervisors (ma_gv, ho_ten, ngay_sinh, don_vi, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (supervisor['ma_gv'], supervisor['ho_ten'],
             supervisor.get('ngay_sinh'), supervisor.get('don_vi'),
             now, now)
        )
        return 'inserted'
    else:
        conn.execute(
            """UPDATE supervisors
               SET ho_ten = ?, ngay_sinh = ?, don_vi = ?, updated_at = ?
               WHERE ma_gv = ?""",
            (supervisor['ho_ten'], supervisor.get('ngay_sinh'),
             supervisor.get('don_vi'), now, supervisor['ma_gv'])
        )
        return 'updated'


def upsert_many(conn: sqlite3.Connection, supervisors: list[dict]) -> dict:
    """
    Batch upsert nhiều supervisor trong 1 transaction.
    Trả về dict {'inserted': N, 'updated': M}.
    """
    result = {'inserted': 0, 'updated': 0}
    try:
        for s in supervisors:
            r = _upsert_no_commit(conn, s)
            result[r] += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return result


def get_by_id(conn: sqlite3.Connection, supervisor_id: int) -> dict | None:
    """Lấy supervisor theo DB id."""
    row = conn.execute(
        "SELECT id, ma_gv, ho_ten, ngay_sinh, don_vi FROM supervisors WHERE id = ?",
        (supervisor_id,)
    ).fetchone()
    return dict(row) if row else None


def get_by_ma_gv(conn: sqlite3.Connection, ma_gv: str) -> dict | None:
    """Lấy supervisor theo mã giáo viên."""
    row = conn.execute(
        "SELECT id, ma_gv, ho_ten, ngay_sinh, don_vi FROM supervisors WHERE ma_gv = ?",
        (ma_gv,)
    ).fetchone()
    return dict(row) if row else None


def get_many(conn: sqlite3.Connection, limit: int = 100) -> list[dict]:
    """Lấy `limit` supervisor có tổng load nhỏ nhất, tie-break ngẫu nhiên.

    Load = số lần làm giám thị phòng + số lần làm giám sát hành lang
    (tính on-the-fly từ supervisor_room_history và hallway_room_history).
    Trả thêm `room_count`, `hallway_count` để caller chia vai trò.
    """
    rows = conn.execute(
        """
        SELECT s.id, s.ma_gv, s.ho_ten, s.ngay_sinh, s.don_vi,
               (SELECT COUNT(*) FROM supervisor_room_history
                WHERE supervisor_id = s.id) AS room_count,
               (SELECT COUNT(*) FROM hallway_room_history
                WHERE supervisor_id = s.id) AS hallway_count
        FROM supervisors s
        ORDER BY (room_count + hallway_count) ASC, RANDOM()
        LIMIT ?
        """,
        (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def count(conn: sqlite3.Connection) -> int:
    """Đếm tổng số supervisor trong DB."""
    row = conn.execute("SELECT COUNT(*) AS cnt FROM supervisors").fetchone()
    return row['cnt']


def has_room_history(conn: sqlite3.Connection, supervisor_id: int, room_id: int) -> bool:
    """
    C1 check: supervisor này đã từng coi phòng này chưa?
    """
    row = conn.execute(
        "SELECT 1 FROM supervisor_room_history WHERE supervisor_id = ? AND room_id = ? LIMIT 1",
        (supervisor_id, room_id)
    ).fetchone()
    return row is not None


def has_pair_history(conn: sqlite3.Connection, sup_a_id: int, sup_b_id: int) -> bool:
    """
    C2 check: cặp (a, b) đã từng ghép chung phòng chưa?
    Luôn dùng canonical ordering: min(a,b) < max(a,b).
    """
    a, b = min(sup_a_id, sup_b_id), max(sup_a_id, sup_b_id)
    row = conn.execute(
        "SELECT 1 FROM assignment_pairs WHERE sup_a_id = ? AND sup_b_id = ? LIMIT 1",
        (a, b)
    ).fetchone()
    return row is not None


def count_room_history(conn: sqlite3.Connection, supervisor_id: int) -> int:
    """Đếm số phòng supervisor này đã từng coi."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM supervisor_room_history WHERE supervisor_id = ?",
        (supervisor_id,)
    ).fetchone()
    return row['cnt']


def count_pairs_used(conn: sqlite3.Connection) -> int:
    """Đếm tổng số cặp đôi đã từng ghép."""
    row = conn.execute("SELECT COUNT(*) AS cnt FROM assignment_pairs").fetchone()
    return row['cnt']
