"""
server/services/assignment_engine.py — Thuật toán phân công giám thị.

Input:  m (số cán bộ), n (số phòng), session_id, db_connection
Output: AssignmentResult(room_assignments, hallway_assignments, warnings)

3 Phase:
  Phase 0: Validate & precheck (EC-P0, EC-P1, feasibility)
  Phase 1: assign_rooms() — 2*n supervisors vào n rooms (C1, C2, C3)
           Fisher-Yates shuffle → validate → guided_assign → relaxed retry
  Phase 2: assign_hallway() — s = m - 2*n supervisors vào hallway (C4, C5)
           Mô hình A (1 người/dãy) hoặc Mô hình B (nhiều người/phòng)
  Phase 3: persist — ghi vào assignment_repo + hallway_repo

TASK-07: implement assign_rooms() + helpers.
TASK-08: implement assign_hallway() + persist() + orchestration.
"""

import random
from server.models.entities import (
    Supervisor, Room, RoomAssignment,
    RetryExhaustedError,
)
from server.repository import supervisor_repo


class AssignmentEngine:
    """Engine phân công giám thị coi thi.

    Constants for retry strategy:
        MAX_PURE_RANDOM (50):  Tầng 1 — Fisher-Yates shuffle thuần túy.
        MAX_GUIDED (150):      Tầng 2 — Guided greedy từng phòng.
        MAX_TOTAL (200):       Tầng 3 — Relaxed (cho phép lặp cặp cũ).
    """

    MAX_PURE_RANDOM = 50
    MAX_GUIDED = 150
    MAX_TOTAL = 200

    # ----------------------------------------------------------------
    # assign_rooms — Public API (TASK-07)
    # ----------------------------------------------------------------

    def assign_rooms(
        self,
        supervisors: list[Supervisor],
        rooms: list[Room],
        conn,
        max_attempts: int = 200,
    ) -> tuple[list[RoomAssignment], list[str]]:
        """Phân công 2*n giám thị vào n phòng với 3 tầng retry.

        Ràng buộc:
            C1: supervisor không coi lại phòng đã coi.
            C2: cặp (a, b) không được ghép lại.
            C3: mỗi phòng đúng 2 giám thị (GT1, GT2).

        Args:
            supervisors: Danh sách đúng 2*n Supervisor.
            rooms: Danh sách đúng n Room.
            conn: SQLite connection.
            max_attempts: Số lần thử tối đa (mặc định 200).

        Returns:
            (assignments, warnings) — warnings chứa 'RELAXED_MODE' nếu
            phải rơi vào tầng 3.

        Raises:
            RetryExhaustedError: Nếu không tìm được solution sau tất cả
            các lần thử.
        """
        warnings: list[str] = []
        n = len(rooms)

        # ---- Tầng 1: Fisher-Yates pure random (attempt 1..50) ----
        for _ in range(1, self.MAX_PURE_RANDOM + 1):
            shuffled = supervisors.copy()
            random.shuffle(shuffled)
            pairs = [
                (shuffled[2 * i], shuffled[2 * i + 1]) for i in range(n)
            ]
            if self._validate_assignment(pairs, rooms, conn, relaxed=False):
                return self._build_assignments(pairs, rooms), warnings

        # ---- Tầng 2: Guided greedy (attempt 51..150) ----
        for _ in range(self.MAX_PURE_RANDOM + 1, self.MAX_GUIDED + 1):
            result = self._guided_assign(supervisors, rooms, conn, relaxed=False)
            if result is not None:
                return self._build_assignments_from_guided(result, rooms), warnings

        # ---- Tầng 3: Relaxed (attempt 151..200) ----
        warnings.append(
            "RELAXED_MODE: Không còn cặp giám thị hoàn toàn mới. "
            "Một số cặp có thể đã từng coi thi chung."
        )
        for _ in range(self.MAX_GUIDED + 1, self.MAX_TOTAL + 1):
            result = self._guided_assign(supervisors, rooms, conn, relaxed=True)
            if result is not None:
                return self._build_assignments_from_guided(result, rooms), warnings

        raise RetryExhaustedError(
            f"Không thể phân công sau {self.MAX_TOTAL} lần thử. "
            "Hãy tăng m hoặc giảm n."
        )

    # ----------------------------------------------------------------
    # _validate_assignment — kiểm tra toàn bộ 1 lần
    # ----------------------------------------------------------------

    def _validate_assignment(
        self,
        pairs: list[tuple[Supervisor, Supervisor]],
        rooms: list[Room],
        conn,
        relaxed: bool,
    ) -> bool:
        """Validate toàn bộ assignment trong 1 pass.

        Kiểm tra C1 (không coi lại phòng) và C2 (không lặp cặp).
        Nếu relaxed=True, bỏ qua C2 (cho phép lặp cặp cũ).

        Args:
            pairs: Danh sách (sup_a, sup_b) tương ứng với rooms.
            rooms: Danh sách phòng.
            conn: SQLite connection.
            relaxed: True → bỏ qua C2 (tầng 3).

        Returns:
            True nếu assignment hợp lệ.
        """
        seen_pairs: set[tuple[int, int]] = set()
        for room, (a, b) in zip(rooms, pairs):
            # C1: không coi lại phòng đã coi
            if supervisor_repo.has_room_history(conn, a.db_id, room.db_id):
                return False
            if supervisor_repo.has_room_history(conn, b.db_id, room.db_id):
                return False

            # C3 ẩn: không trùng supervisor trong cùng 1 phòng
            # (được đảm bảo bởi cách tạo pairs từ shuffled list)
            pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))

            # Không cho phép 1 supervisor xuất hiện 2 lần trong 1 ca
            if pk in seen_pairs:
                return False

            # C2: không lặp cặp đã từng ghép
            if not relaxed and supervisor_repo.has_pair_history(
                conn, a.db_id, b.db_id
            ):
                return False

            seen_pairs.add(pk)
        return True

    # ----------------------------------------------------------------
    # _guided_assign — greedy từng phòng
    # ----------------------------------------------------------------

    def _guided_assign(
        self,
        supervisors: list[Supervisor],
        rooms: list[Room],
        conn,
        relaxed: bool,
    ) -> list[tuple[Supervisor, Supervisor]] | None:
        """Greedy: với mỗi phòng, tìm cặp hợp lệ đầu tiên từ pool còn lại.

        Thuật toán:
            1. Shuffle pool.
            2. Với mỗi phòng: lọc candidates không vi phạm C1.
            3. Tìm cặp (a, b) từ candidates không vi phạm C2.
            4. Nếu tìm thấy: remove a, b khỏi pool, tiếp tục.
            5. Nếu không: trả None → caller retry.

        Args:
            supervisors: Pool ban đầu (2*n người).
            rooms: Danh sách phòng.
            conn: SQLite connection.
            relaxed: True → bỏ qua C2.

        Returns:
            list of (sup_a, sup_b) hoặc None nếu fail.
        """
        pool = supervisors.copy()
        random.shuffle(pool)
        result: list[tuple[Supervisor, Supervisor]] = []
        used_pairs: set[tuple[int, int]] = set()

        for room in rooms:
            # Lọc candidates có thể coi phòng này (C1)
            candidates = [
                s
                for s in pool
                if not supervisor_repo.has_room_history(
                    conn, s.db_id, room.db_id
                )
            ]
            if len(candidates) < 2:
                return None  # fail → retry

            found = False
            for i in range(len(candidates)):
                for j in range(i + 1, len(candidates)):
                    a, b = candidates[i], candidates[j]
                    pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))

                    # Đã dùng trong ca này?
                    if pk in used_pairs:
                        continue
                    # C2: không lặp cặp cũ
                    if not relaxed and supervisor_repo.has_pair_history(
                        conn, a.db_id, b.db_id
                    ):
                        continue

                    # Found valid pair
                    result.append((a, b))
                    used_pairs.add(pk)
                    pool.remove(a)
                    pool.remove(b)
                    found = True
                    break
                if found:
                    break

            if not found:
                return None

        return result

    # ----------------------------------------------------------------
    # Build helpers
    # ----------------------------------------------------------------

    def _build_assignments(
        self,
        pairs: list[tuple[Supervisor, Supervisor]],
        rooms: list[Room],
    ) -> list[RoomAssignment]:
        """Tạo list RoomAssignment từ pairs và rooms (tầng 1)."""
        return [
            RoomAssignment(room=room, supervisor1=a, supervisor2=b)
            for room, (a, b) in zip(rooms, pairs)
        ]

    def _build_assignments_from_guided(
        self,
        guided: list[tuple[Supervisor, Supervisor]],
        rooms: list[Room],
    ) -> list[RoomAssignment]:
        """Tạo list RoomAssignment từ kết quả _guided_assign (tầng 2 & 3)."""
        return [
            RoomAssignment(room=room, supervisor1=a, supervisor2=b)
            for room, (a, b) in zip(rooms, guided)
        ]

    # ----------------------------------------------------------------
    # TODO: TASK-08 — assign_hallway(), persist(), assign()
    # ----------------------------------------------------------------
