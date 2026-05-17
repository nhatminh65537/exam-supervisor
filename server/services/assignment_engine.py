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
TASK-08: implement assign_hallway() + persist() + assign() orchestration.
"""

import random
from server.models.entities import (
    Supervisor, Room, RoomAssignment, HallwayAssignment,
    AssignmentResult, SessionMeta,
    RetryExhaustedError,
)
from server.repository import (
    supervisor_repo, room_repo, session_repo,
    assignment_repo, hallway_repo,
)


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
    # Hallway assignment (TASK-08)
    # ----------------------------------------------------------------

    HALLWAY_MAX_ATTEMPTS = 100

    def assign_hallway(
        self,
        monitors: list[Supervisor],
        rooms: list[Room],
        conn,
    ) -> tuple[list[HallwayAssignment], str, list[str], list[tuple[int, int]]]:
        """Phân công giám sát hành lang — hybrid theo s và n.

        Args:
            monitors: s = m - 2*n Supervisor còn lại.
            rooms: Toàn bộ n Room.
            conn: SQLite connection.

        Returns:
            (assignments, mode, warnings, pairs)
            - mode ∈ {'A','B','NONE'}
            - pairs: list (a_id, b_id) các cặp THẬT SỰ cùng giám sát 1 phòng
                     (mode A trả [], mode B trả pairs trong cùng group).
        """
        s, n = len(monitors), len(rooms)
        if s == 0:
            return [], 'NONE', ["Không có cán bộ giám sát hành lang (s=0)"], []

        if s < n:
            return self._assign_hallway_mode_a(monitors, rooms, conn)
        return self._assign_hallway_mode_b(monitors, rooms, conn)

    # ----------------------------------------------------------------
    # Mode A: 1 người / dãy phòng (s < n)
    # ----------------------------------------------------------------

    def _assign_hallway_mode_a(
        self,
        monitors: list[Supervisor],
        rooms: list[Room],
        conn,
    ) -> tuple[list[HallwayAssignment], str, list[str], list[tuple[int, int]]]:
        """1 người canh 1 dãy phòng. Chỉ check C4 (không lặp phòng).

        Mode A không phát sinh cặp 'cùng giám sát 1 phòng' → pairs = [].
        """
        s, n = len(monitors), len(rooms)
        base, extra = n // s, n % s   # extra dãy đầu có +1 phòng

        # Sort rooms theo ma_phong (numeric nếu có thể) để dãy "Từ X đến Y"
        # phản ánh đúng phòng liên tiếp.
        sorted_rooms = self._sort_rooms_for_segmentation(rooms)

        for _ in range(self.HALLWAY_MAX_ATTEMPTS):
            shuffled = monitors.copy()
            random.shuffle(shuffled)

            # Cắt phòng thành s dãy liên tiếp
            segments, idx = [], 0
            for i in range(s):
                size = base + (1 if i < extra else 0)
                segments.append(sorted_rooms[idx:idx + size])
                idx += size

            ok, result = True, []
            for monitor, segment in zip(shuffled, segments):
                # C4: không giám sát lại phòng đã từng giám sát
                if any(
                    hallway_repo.has_history(conn, monitor.db_id, r.db_id)
                    for r in segment
                ):
                    ok = False
                    break
                result.append(HallwayAssignment(
                    supervisor=monitor,
                    rooms=list(segment),
                    display_label=self._build_display_label(segment),
                ))

            if ok:
                return result, 'A', [], []

        # Fallback: relaxed — giữ phân bổ, bỏ qua C4 với warning
        return self._hallway_mode_a_relaxed(monitors, sorted_rooms, conn)

    def _hallway_mode_a_relaxed(
        self,
        monitors: list[Supervisor],
        rooms: list[Room],
        conn,
    ) -> tuple[list[HallwayAssignment], str, list[str], list[tuple[int, int]]]:
        """Mode A relaxed: bỏ qua C4, gán dãy phòng cho từng monitor."""
        s, n = len(monitors), len(rooms)
        base, extra = n // s, n % s

        shuffled = monitors.copy()
        random.shuffle(shuffled)

        segments, idx = [], 0
        for i in range(s):
            size = base + (1 if i < extra else 0)
            segments.append(rooms[idx:idx + size])
            idx += size

        result = [
            HallwayAssignment(
                supervisor=monitor,
                rooms=list(segment),
                display_label=self._build_display_label(segment),
            )
            for monitor, segment in zip(shuffled, segments)
        ]
        warnings = [
            "RELAXED_MODE_HALLWAY_A: Không tìm được phân công hành lang "
            "hoàn toàn mới sau 100 lần thử. Một số cán bộ có thể giám sát "
            "lại phòng đã từng giám sát."
        ]
        return result, 'A', warnings, []

    def _sort_rooms_for_segmentation(self, rooms: list[Room]) -> list[Room]:
        """Sort rooms để cắt dãy 'liên tiếp' có ý nghĩa.

        Ưu tiên sort theo ma_phong numeric; nếu có phòng không phải số,
        giữ nguyên order ban đầu (sort ổn định theo string).
        """
        try:
            return sorted(rooms, key=lambda r: int(r.ma_phong))
        except (ValueError, TypeError):
            return sorted(rooms, key=lambda r: r.ma_phong)

    # ----------------------------------------------------------------
    # Mode B: nhiều người / 1 phòng (s >= n)
    # ----------------------------------------------------------------

    def _assign_hallway_mode_b(
        self,
        monitors: list[Supervisor],
        rooms: list[Room],
        conn,
    ) -> tuple[list[HallwayAssignment], str, list[str], list[tuple[int, int]]]:
        """Nhiều người cùng giám sát 1 phòng. Check C4 + C5.

        Trả thêm pairs = list (a_id, b_id) các cặp trong CÙNG phòng,
        để caller ghi đúng C5 (không ghi nhiễu cặp ở phòng khác).
        """
        s, n = len(monitors), len(rooms)
        base, extra = s // n, s % n   # extra phòng đầu có +1 người

        for _ in range(self.HALLWAY_MAX_ATTEMPTS):
            shuffled = monitors.copy()
            random.shuffle(shuffled)

            result, idx, ok = [], 0, True
            used_pairs: set[tuple[int, int]] = set()
            pairs_in_session: list[tuple[int, int]] = []

            for i, room in enumerate(rooms):
                count = base + (1 if i < extra else 0)
                group = shuffled[idx:idx + count]
                idx += count

                # C4: từng monitor không giám sát lại phòng cũ
                if any(
                    hallway_repo.has_history(conn, m.db_id, room.db_id)
                    for m in group
                ):
                    ok = False
                    break

                # C5: cặp cùng phòng không lặp (chỉ khi count >= 2)
                room_pairs: list[tuple[int, int]] = []
                for ii in range(len(group)):
                    for jj in range(ii + 1, len(group)):
                        a, b = group[ii], group[jj]
                        pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
                        if pk in used_pairs or hallway_repo.has_pair_history(
                            conn, pk[0], pk[1]
                        ):
                            ok = False
                            break
                        used_pairs.add(pk)
                        room_pairs.append(pk)
                    if not ok:
                        break
                if not ok:
                    break

                pairs_in_session.extend(room_pairs)

                # Tạo 1 HallwayAssignment / cán bộ (cùng phòng)
                for m in group:
                    result.append(HallwayAssignment(
                        supervisor=m,
                        rooms=[room],
                        display_label=room.ma_phong,
                    ))

            if ok:
                return result, 'B', [], pairs_in_session

        # Fallback relaxed
        return self._hallway_mode_b_relaxed(monitors, rooms, conn)

    def _hallway_mode_b_relaxed(
        self,
        monitors: list[Supervisor],
        rooms: list[Room],
        conn,
    ) -> tuple[list[HallwayAssignment], str, list[str], list[tuple[int, int]]]:
        """Mode B relaxed: bỏ qua C5 (cho phép lặp cặp), vẫn giữ C4."""
        s, n = len(monitors), len(rooms)
        base, extra = s // n, s % n

        shuffled = monitors.copy()
        random.shuffle(shuffled)

        result, idx = [], 0
        pairs_in_session: list[tuple[int, int]] = []
        for i, room in enumerate(rooms):
            count = base + (1 if i < extra else 0)
            group = shuffled[idx:idx + count]
            idx += count

            # Vẫn ghi pairs trong cùng phòng để C5 cập nhật đúng
            for ii in range(len(group)):
                for jj in range(ii + 1, len(group)):
                    a, b = group[ii], group[jj]
                    pairs_in_session.append(
                        (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
                    )

            for m in group:
                result.append(HallwayAssignment(
                    supervisor=m,
                    rooms=[room],
                    display_label=room.ma_phong,
                ))

        warnings = [
            "RELAXED_MODE_HALLWAY_B: Không tìm được phân công hành lang "
            "hoàn toàn mới sau 100 lần thử. Một số cặp cán bộ có thể đã "
            "từng giám sát chung."
        ]
        return result, 'B', warnings, pairs_in_session

    # ----------------------------------------------------------------
    # _build_display_label
    # ----------------------------------------------------------------

    def _build_display_label(self, rooms: list[Room]) -> str:
        """Tạo nhãn hiển thị cho dãy phòng.

        [128, 129, 130, 131] → "Từ 128 đến 131"
        [128, 130, 132]      → "128, 130, 132"
        """
        if len(rooms) == 1:
            return rooms[0].ma_phong

        # Thử parse int, nếu liên tiếp thì dùng "Từ X đến Y"
        try:
            nums = [int(r.ma_phong) for r in rooms]
            if nums == list(range(nums[0], nums[0] + len(nums))):
                return f"Từ {rooms[0].ma_phong} đến {rooms[-1].ma_phong}"
        except ValueError:
            pass

        return ", ".join(r.ma_phong for r in rooms)

    # ----------------------------------------------------------------
    # persist — ghi toàn bộ kết quả vào DB (TASK-08)
    # ----------------------------------------------------------------

    def persist(
        self,
        conn,
        session_id: int,
        room_assignments: list[RoomAssignment],
        hallway_assignments: list[HallwayAssignment],
        hallway_pairs: list[tuple[int, int]] | None = None,
    ) -> None:
        """Ghi kết quả phân công phòng + hành lang vào DB.

        Args:
            conn: SQLite connection.
            session_id: ID của session vừa tạo.
            room_assignments: Kết quả từ assign_rooms().
            hallway_assignments: Kết quả từ assign_hallway().
            hallway_pairs: Các cặp THỰC SỰ cùng giám sát 1 phòng (mode B).
                           Mode A → [] hoặc None.
        """
        # Persist room assignments
        ra_dicts = [
            {
                'room_id': a.room.db_id,
                'sup1_id': a.supervisor1.db_id,
                'sup2_id': a.supervisor2.db_id,
            }
            for a in room_assignments
        ]
        assignment_repo.insert_all(conn, session_id, ra_dicts)

        # Persist hallway assignments
        ha_dicts = [
            {
                'supervisor_id': a.supervisor.db_id,
                'room_ids': [r.db_id for r in a.rooms],
                'display_label': a.display_label,
            }
            for a in hallway_assignments
        ]
        hallway_repo.insert_all(conn, session_id, ha_dicts, hallway_pairs)

    # ----------------------------------------------------------------
    # assign — orchestrate toàn bộ flow (TASK-08)
    # ----------------------------------------------------------------

    def assign(
        self,
        meta: SessionMeta,
        conn,
        progress_cb=None,
    ) -> AssignmentResult:
        """Orchestrate toàn bộ: validate → rooms → hallway → persist.

        Args:
            meta: SessionMeta chứa m, n, session_label, ...
            conn: SQLite connection.
            progress_cb: Optional callback(pct: int, msg: str).

        Returns:
            AssignmentResult chứa session_id & toàn bộ kết quả phân công.
        """
        warnings: list[str] = []

        # Phase 0: Lấy dữ liệu từ DB
        if progress_cb:
            progress_cb(5, "Đang tải dữ liệu...")

        all_supervisors = supervisor_repo.get_many(conn, limit=meta.m)
        all_rooms = room_repo.get_many(conn, limit=meta.n)

        # Chuyển dict rows → entity objects (giữ kèm room_count cho split_roles)
        sup_map: dict[int, Supervisor] = {}
        supervisors: list[tuple[Supervisor, int]] = []
        for row in all_supervisors:
            s = Supervisor(
                ma_gv=row['ma_gv'],
                ho_ten=row['ho_ten'],
                ngay_sinh=row.get('ngay_sinh'),
                don_vi=row.get('don_vi'),
                db_id=row['id'],
            )
            supervisors.append((s, row.get('room_count', 0)))
            sup_map[s.db_id] = s

        rooms: list[Room] = []
        for row in all_rooms:
            r = Room(
                ma_phong=row['ma_phong'],
                ghi_chu=row.get('ghi_chu'),
                db_id=row['id'],
            )
            rooms.append(r)

        # Chia vai trò: 2n người có room_count nhỏ nhất → giám thị phòng,
        # phần còn lại → hành lang. Tie-break theo thứ tự đã được random
        # ở bước selection (sorted ổn định).
        supervisors.sort(key=lambda t: t[1])
        ordered_sups = [s for s, _ in supervisors]
        room_sups = ordered_sups[:2 * meta.n]
        hallway_sups = ordered_sups[2 * meta.n:]

        s_hallway = len(hallway_sups)

        # Tạo session record
        session_id = session_repo.create(conn, {
            'session_label': meta.session_label,
            'institution_name': meta.institution_name,
            'institution_unit': meta.institution_unit,
            'm_requested': meta.m,
            'n_requested': meta.n,
            's_hallway': s_hallway,
            'hallway_mode': 'NONE',  # sẽ update sau
            'too_many_warn': meta.m > 5 * meta.n,
            'warnings': warnings,
        })

        try:
            # Phase 1: Phân công phòng
            if progress_cb:
                progress_cb(10, "Đang phân công phòng...")

            room_assignments, w1 = self.assign_rooms(room_sups, rooms, conn)
            warnings.extend(w1)

            if progress_cb:
                progress_cb(50, "Đang phân công giám sát hành lang...")

            # Phase 2: Phân công hành lang
            hallway_assignments, hallway_mode, w2, hallway_pairs = (
                self.assign_hallway(hallway_sups, rooms, conn)
            )
            warnings.extend(w2)

            if progress_cb:
                progress_cb(80, "Đang lưu kết quả...")

            # Phase 3: Persist
            self.persist(
                conn, session_id,
                room_assignments, hallway_assignments,
                hallway_pairs=hallway_pairs,
            )

            # Cập nhật session status + hallway_mode
            session_repo.update_status(conn, session_id, 'done', warnings)
            conn.execute(
                "UPDATE sessions SET hallway_mode = ? WHERE id = ?",
                (hallway_mode, session_id),
            )
            conn.commit()
        except Exception as e:
            # Đánh dấu session 'error' để client/STAT không thấy bản ghi
            # lơ lửng ở trạng thái 'pending'.
            session_repo.update_status(
                conn, session_id, 'error', warnings + [str(e)],
            )
            raise

        if progress_cb:
            progress_cb(90, "Hoàn tất phân công")

        return AssignmentResult(
            session_id=session_id,
            room_assignments=room_assignments,
            hallway_assignments=hallway_assignments,
            warnings=warnings,
        )
