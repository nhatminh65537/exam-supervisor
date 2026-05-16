"""
server/repository/assignment_repo.py — Lưu kết quả phân công phòng.

Public API:
- insert_room_assignment(conn, session_id, room_id, sup1_id, sup2_id)
- insert_room_history(conn, supervisor_id, room_id, session_id)
- insert_pair(conn, sup_a_id, sup_b_id, session_id, room_id)
- insert_all(conn, session_id: int, assignments: list[dict])
- get_by_session(conn, session_id: int) → list[dict]

Lưu ý: Transaction trong insert_all rollback nếu có lỗi giữa chừng.
"""

import sqlite3


def insert_room_assignment(conn: sqlite3.Connection, session_id: int,
                           room_id: int, sup1_id: int, sup2_id: int) -> None:
    """Ghi 1 bản ghi phân công phòng."""
    conn.execute(
        """INSERT INTO room_assignments (session_id, room_id, supervisor1_id, supervisor2_id)
           VALUES (?, ?, ?, ?)""",
        (session_id, room_id, sup1_id, sup2_id)
    )


def insert_room_history(conn: sqlite3.Connection, supervisor_id: int,
                        room_id: int, session_id: int) -> None:
    """Ghi lịch sử phòng đã coi (C1)."""
    conn.execute(
        """INSERT OR IGNORE INTO supervisor_room_history (supervisor_id, room_id, session_id)
           VALUES (?, ?, ?)""",
        (supervisor_id, room_id, session_id)
    )


def insert_pair(conn: sqlite3.Connection, sup_a_id: int, sup_b_id: int,
                session_id: int, room_id: int) -> None:
    """
    Ghi lịch sử cặp đôi (C2). Luôn canonical: sup_a_id < sup_b_id.
    """
    a, b = (sup_a_id, sup_b_id) if sup_a_id < sup_b_id else (sup_b_id, sup_a_id)
    conn.execute(
        """INSERT OR IGNORE INTO assignment_pairs (sup_a_id, sup_b_id, session_id, room_id)
           VALUES (?, ?, ?, ?)""",
        (a, b, session_id, room_id)
    )


def insert_all(conn: sqlite3.Connection, session_id: int,
               assignments: list[dict]) -> None:
    """
    Ghi toàn bộ kết quả phân công phòng trong 1 transaction.

    assignments = [
        {'room_id': 1, 'sup1_id': 10, 'sup2_id': 20},
        {'room_id': 2, 'sup1_id': 11, 'sup2_id': 21},
        ...
    ]

    Nếu có lỗi giữa chừng, toàn bộ transaction bị rollback.
    """
    try:
        for a in assignments:
            room_id = a['room_id']
            sup1_id = a['sup1_id']
            sup2_id = a['sup2_id']

            insert_room_assignment(conn, session_id, room_id, sup1_id, sup2_id)
            insert_room_history(conn, sup1_id, room_id, session_id)
            insert_room_history(conn, sup2_id, room_id, session_id)
            insert_pair(conn, sup1_id, sup2_id, session_id, room_id)

        conn.commit()
    except Exception:
        conn.rollback()
        raise


def get_by_session(conn: sqlite3.Connection, session_id: int) -> list[dict]:
    """
    Lấy danh sách phân công phòng cho 1 session.
    JOIN với supervisors và rooms để lấy đầy đủ thông tin.
    """
    rows = conn.execute(
        """SELECT ra.id, ra.room_id, ra.supervisor1_id, ra.supervisor2_id,
                  r.ma_phong AS room_ma_phong, r.ghi_chu AS room_ghi_chu,
                  s1.ma_gv AS sup1_ma_gv, s1.ho_ten AS sup1_ho_ten,
                  s2.ma_gv AS sup2_ma_gv, s2.ho_ten AS sup2_ho_ten
           FROM room_assignments ra
           JOIN rooms r ON ra.room_id = r.id
           JOIN supervisors s1 ON ra.supervisor1_id = s1.id
           JOIN supervisors s2 ON ra.supervisor2_id = s2.id
           WHERE ra.session_id = ?
           ORDER BY ra.id""",
        (session_id,)
    ).fetchall()
    return [dict(r) for r in rows]
