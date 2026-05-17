"""
server/repository/hallway_repo.py — Lưu kết quả phân công hành lang.

Public API:
- insert_hallway_assignment(conn, session_id, supervisor_id,
                            room_ids_json, display_label)
- insert_hallway_history(conn, supervisor_id, room_id, session_id)
- insert_hallway_pair(conn, sup_a_id, sup_b_id, session_id)
- has_history(conn, supervisor_id, room_id) → bool   (C4 check)
- has_pair_history(conn, sup_a_id, sup_b_id) → bool  (C5 check)
- insert_all(conn, session_id: int, hallway_assignments: list[dict])
- get_by_session(conn, session_id: int) → list[dict]
"""

import sqlite3
import json


def insert_hallway_assignment(conn: sqlite3.Connection, session_id: int,
                              supervisor_id: int, room_ids: list[int],
                              display_label: str) -> None:
    """
    Ghi 1 bản ghi phân công hành lang.

    room_ids: list[int] — danh sách room_id (1 phần tử ở mode B,
              nhiều phần tử ở mode A)
    display_label: "Từ 128 đến 131" (A) | "128, 130" (A rời) | "128" (B)
    """
    room_ids_json = json.dumps(room_ids)
    conn.execute(
        """INSERT INTO hallway_assignments (session_id, supervisor_id, room_ids_json, display_label)
           VALUES (?, ?, ?, ?)""",
        (session_id, supervisor_id, room_ids_json, display_label)
    )


def insert_hallway_history(conn: sqlite3.Connection, supervisor_id: int,
                           room_id: int, session_id: int) -> None:
    """Ghi lịch sử phòng đã giám sát hành lang (C4)."""
    conn.execute(
        """INSERT OR IGNORE INTO hallway_room_history (supervisor_id, room_id, session_id)
           VALUES (?, ?, ?)""",
        (supervisor_id, room_id, session_id)
    )


def insert_hallway_pair(conn: sqlite3.Connection, sup_a_id: int,
                        sup_b_id: int, session_id: int) -> None:
    """
    Ghi lịch sử cặp giám sát hành lang (C5). Luôn canonical: sup_a_id < sup_b_id.
    """
    a, b = (sup_a_id, sup_b_id) if sup_a_id < sup_b_id else (sup_b_id, sup_a_id)
    conn.execute(
        """INSERT OR IGNORE INTO hallway_pairs (sup_a_id, sup_b_id, session_id)
           VALUES (?, ?, ?)""",
        (a, b, session_id)
    )


def has_history(conn: sqlite3.Connection, supervisor_id: int,
                room_id: int) -> bool:
    """
    C4 check: supervisor này đã từng giám sát hành lang phòng này chưa?
    """
    row = conn.execute(
        "SELECT 1 FROM hallway_room_history WHERE supervisor_id = ? AND room_id = ? LIMIT 1",
        (supervisor_id, room_id)
    ).fetchone()
    return row is not None


def has_pair_history(conn: sqlite3.Connection, sup_a_id: int,
                     sup_b_id: int) -> bool:
    """
    C5 check: cặp (a, b) đã từng giám sát hành lang chung chưa?
    Luôn dùng canonical ordering: sup_a_id < sup_b_id.
    """
    a, b = (sup_a_id, sup_b_id) if sup_a_id < sup_b_id else (sup_b_id, sup_a_id)
    row = conn.execute(
        "SELECT 1 FROM hallway_pairs WHERE sup_a_id = ? AND sup_b_id = ? LIMIT 1",
        (a, b)
    ).fetchone()
    return row is not None


def insert_all(conn: sqlite3.Connection, session_id: int,
               hallway_assignments: list[dict],
               pairs: list[tuple[int, int]] | None = None) -> None:
    """
    Ghi toàn bộ kết quả phân công hành lang trong 1 transaction.

    hallway_assignments = [
        {
            'supervisor_id': 5,
            'room_ids': [1, 2, 3],
            'display_label': 'Từ 128 đến 130'
        },
        ...
    ]
    pairs: Danh sách (sup_a_id, sup_b_id) thật sự cùng giám sát 1 phòng.
           Mode A → None hoặc [] (không người nào cùng phòng).
           Mode B → list các cặp trong cùng group.

    Đồng thời ghi hallway_room_history (C4) cho từng room_id,
    và hallway_pairs (C5) chỉ cho các cặp được caller cung cấp.

    Nếu có lỗi giữa chừng, toàn bộ transaction bị rollback.
    """
    try:
        for ha in hallway_assignments:
            sup_id = ha['supervisor_id']
            room_ids = ha['room_ids']
            display_label = ha['display_label']

            insert_hallway_assignment(conn, session_id, sup_id, room_ids, display_label)

            for room_id in room_ids:
                insert_hallway_history(conn, sup_id, room_id, session_id)

        # Ghi hallway_pairs (C5): chỉ các cặp cùng phòng do caller xác định.
        for a, b in pairs or []:
            insert_hallway_pair(conn, a, b, session_id)

        conn.commit()
    except Exception:
        conn.rollback()
        raise


def get_by_session(conn: sqlite3.Connection, session_id: int) -> list[dict]:
    """
    Lấy danh sách phân công hành lang cho 1 session.
    JOIN với supervisors để lấy thông tin giám thị.
    """
    rows = conn.execute(
        """SELECT ha.id, ha.session_id, ha.supervisor_id, ha.room_ids_json,
                  ha.display_label,
                  s.ma_gv, s.ho_ten
           FROM hallway_assignments ha
           JOIN supervisors s ON ha.supervisor_id = s.id
           WHERE ha.session_id = ?
           ORDER BY ha.id""",
        (session_id,)
    ).fetchall()

    result = []
    for r in rows:
        d = dict(r)
        # Parse room_ids_json
        if d.get('room_ids_json'):
            try:
                d['room_ids'] = json.loads(d['room_ids_json'])
            except json.JSONDecodeError:
                d['room_ids'] = []
        else:
            d['room_ids'] = []
        result.append(d)
    return result
