"""
server/services/feasibility.py — Precheck tính khả thi của phân công.

Kiểm tra:
- Số supervisors đã coi hết tất cả phòng → Infeasible (C1)
- Số cặp đã dùng >= số cặp có thể → Infeasible (C2)
- max_sessions(m, n) — tính số ca tối đa lý thuyết: min(2n-1, n)

Edge cases handled (from requirement.md Section 7.2):
- EC-P0: m > 5*n → warning (soft), không block
- EC-P1: m < 2*n → ParamError (hard)
- EC-P2: m hoặc n = 0 → ParamError
- EC-P3: n > số phòng trong DB → ParamError
- EC-P4: m > số cán bộ trong DB → ParamError
- EC-P5: số ca quá nhiều → InfeasibleError (detected in precheck)
- EC-P6: s < n → warning (soft)
- EC-P8: s == 0 → warning (soft), hợp lệ
"""

from server.repository import supervisor_repo, room_repo
from server.models.entities import FeasibilityResult, SessionMeta, ParamError, InfeasibleError


class FeasibilityChecker:
    """Kiểm tra tính khả thi của bài toán phân công giám thị.

    Gồm 2 bước:
    1. validate_params: kiểm tra tham số m, n từ client.
    2. precheck: kiểm tra trước khi chạy thuật toán phân công.
    """

    # ------------------------------------------------------------
    # validate_params — kiểm tra tham số đầu vào
    # ------------------------------------------------------------

    def validate_params(self, meta: SessionMeta, conn) -> list[str]:
        """Kiểm tra các điều kiện lỗi cứng và cảnh báo mềm.

        Raise ParamError nếu không thể tiếp tục (hard errors).
        Trả về list warnings (không raise) cho các cảnh báo mềm.

        Args:
            meta: SessionMeta chứa m, n và metadata từ client.
            conn: SQLite connection.

        Returns:
            list[str]: Danh sách cảnh báo (có thể rỗng).

        Raises:
            ParamError: Nếu tham số không hợp lệ (EC-P1, EC-P2, EC-P3, EC-P4).
        """
        warnings = []
        m, n = meta.m, meta.n

        # --- EC-P2: m hoặc n = 0 ---
        if m <= 0 or n <= 0:
            raise ParamError(
                f"Tham số không hợp lệ: m={m}, n={n}. "
                "m và n phải là số nguyên dương."
            )

        # --- EC-P3: n vượt quá số phòng trong DB ---
        db_room_count = room_repo.count(conn)
        if n > db_room_count:
            raise ParamError(
                f"Yêu cầu {n} phòng nhưng DB chỉ có {db_room_count} phòng. "
                "Hãy upload lại file với đủ phòng thi hoặc giảm n."
            )

        # --- EC-P4: m vượt quá số cán bộ trong DB ---
        db_sup_count = supervisor_repo.count(conn)
        if m > db_sup_count:
            raise ParamError(
                f"Yêu cầu {m} cán bộ nhưng DB chỉ có {db_sup_count} cán bộ. "
                "Hãy upload lại file với đủ cán bộ hoặc giảm m."
            )

        # --- EC-P1: m < 2*n (không đủ giám thị phòng) ---
        if m < 2 * n:
            raise ParamError(
                f"Không đủ giám thị: cần ít nhất 2*n = {2 * n} người, "
                f"nhưng chỉ có m = {m} người. Hãy tăng m hoặc giảm n."
            )

        # --- EC-P0: m > 5*n (cảnh báo mềm, không block) ---
        if m > 5 * n:
            warnings.append(
                f"Cảnh báo: số cán bộ (m={m}) vượt quá 5 lần số phòng "
                f"(5*n = {5 * n}). Có thể giảm m để hợp lý hơn."
            )

        # --- EC-P6 & EC-P8: kiểm tra giám sát hành lang ---
        s = m - 2 * n
        if s == 0:
            # EC-P8: s == 0, không có giám sát hành lang — hợp lệ
            warnings.append(
                "Không có cán bộ giám sát hành lang (m == 2n). "
                "File GIAMSAT sẽ được tạo rỗng."
            )
        elif 0 < s < n:
            # EC-P6: s < n, mô hình A — mỗi người canh 1 dãy, dư phòng
            warnings.append(
                f"Có {s} cán bộ giám sát hành lang cho {n} phòng: "
                f"{n - s} phòng sẽ không có giám sát hành lang."
            )
        # s >= n: mô hình B (nhiều người / 1 phòng), không cần cảnh báo

        return warnings

    # ------------------------------------------------------------
    # precheck — kiểm tra tính khả thi trước khi chạy thuật toán
    # ------------------------------------------------------------

    def precheck(self, supervisor_ids: list[int],
                 room_ids: list[int], conn) -> FeasibilityResult:
        """Kiểm tra trước khi chạy thuật toán phân công.

        Phát hiện sớm các trường hợp chắc chắn không thể phân công,
        tránh cho thuật toán chạy vô ích.

        Args:
            supervisor_ids: Danh sách db_id của 2*n supervisors.
            room_ids: Danh sách db_id của n rooms.
            conn: SQLite connection.

        Returns:
            FeasibilityResult với ok=True nếu khả thi,
            ok=False kèm reason nếu chắc chắn không thể.

        Raises:
            InfeasibleError: Được raise trong validate_params, không raise ở đây.
        """
        n = len(room_ids)
        two_n = len(supervisor_ids)  # phải = 2*n

        if n == 0:
            return FeasibilityResult(
                ok=False,
                reason="Không có phòng thi nào được chọn."
            )
        if two_n == 0:
            return FeasibilityResult(
                ok=False,
                reason="Không có giám thị nào được chọn."
            )

        # --- Check C1: có supervisor nào đã coi hết n phòng chưa? ---
        for sup_id in supervisor_ids:
            done = supervisor_repo.count_room_history(conn, sup_id)
            if done >= n:
                sup_info = supervisor_repo.get_by_id(conn, sup_id)
                ma_gv = sup_info['ma_gv'] if sup_info else str(sup_id)
                return FeasibilityResult(
                    ok=False,
                    reason=(
                        f"Giám thị {ma_gv} (id={sup_id}) đã coi hết "
                        f"tất cả {n} phòng thi. Ràng buộc C1 "
                        f"(không coi lại phòng) không thể thỏa. "
                        "Hãy bổ sung cán bộ mới hoặc giảm số ca."
                    )
                )

        # --- Check C2: đã dùng hết tổ hợp cặp chưa? ---
        # Số cặp có thể từ 2n người: C(2n, 2) = 2n*(2n-1)/2
        pairs_possible = two_n * (two_n - 1) // 2
        pairs_used = supervisor_repo.count_pairs_used(conn)

        if pairs_used >= pairs_possible:
            return FeasibilityResult(
                ok=False,
                reason=(
                    f"Đã dùng hết tất cả tổ hợp cặp giám thị "
                    f"({pairs_used}/{pairs_possible} cặp). "
                    "Ràng buộc C2 (không lặp cặp) không thể thỏa. "
                    "Hãy bổ sung cán bộ mới."
                )
            )

        # --- Tính max_sessions_remaining ---
        # Về C1: mỗi supervisor tối đa coi n phòng, mỗi ca dùng 1 phòng
        #   → lý thuyết tối đa n ca (tất cả supervisors coi tất cả phòng)
        # Về C2: mỗi ca dùng n cặp mới, tổng có C(2n,2) cặp
        #   → floor((pairs_possible - pairs_used) / n) ca còn lại
        max_by_c1 = n
        max_by_c2 = (pairs_possible - pairs_used) // n if n > 0 else 0
        max_remaining = min(max_by_c1, max_by_c2)

        return FeasibilityResult(
            ok=True,
            max_sessions_remaining=max_remaining
        )

    # ------------------------------------------------------------
    # max_sessions — tính số ca tối đa lý thuyết (static)
    # ------------------------------------------------------------

    @staticmethod
    def max_sessions(total_supervisors: int, total_rooms: int) -> int:
        """Tính số ca tối đa lý thuyết có thể phân công.

        Giả sử chưa có lịch sử phân công nào.

        Về C1: mỗi supervisor tối đa coi `total_rooms` phòng khác nhau,
               mỗi ca 1 phòng → tối đa `total_rooms` ca.
        Về C2: với 2*total_rooms supervisors, số cặp = C(2n,2).
               Mỗi ca dùng n cặp → floor(C(2n,2) / n) = 2n - 1 ca.
        Kết quả: min(total_rooms, 2*total_rooms - 1) = total_rooms
                 (vì total_rooms >= 1 → total_rooms < 2*total_rooms - 1
                  với mọi total_rooms >= 2)

        Args:
            total_supervisors: Tổng số cán bộ coi thi (m).
            total_rooms: Tổng số phòng thi (n).

        Returns:
            int: Số ca tối đa lý thuyết.
        """
        # 2n người được chọn từ m tổng → n = total_rooms
        n = total_rooms

        # Về C1: mỗi người tối đa coi n phòng → n ca
        max_by_c1 = n

        # Về C2: số cặp từ 2n người = C(2n,2) = n*(2n-1)
        #        mỗi ca dùng n cặp → floor(n*(2n-1) / n) = 2n-1
        max_by_c2 = 2 * n - 1 if n > 0 else 0

        return min(max_by_c1, max_by_c2)
