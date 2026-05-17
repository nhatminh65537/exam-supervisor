"""
server/handlers/assign_handler.py — Xử lý yêu cầu phân công.

Nhận {m, n, metadata} từ client → validate params (FeasibilityChecker)
→ precheck tính khả thi → gọi AssignmentEngine.assign()
→ gửi PROG updates liên tục → gọi ExcelGenerator tạo 2 file
→ lưu result → trả DONE với 2 result_id.
"""

from shared.protocol import (
    send_frame,
    CMD_ASSIGN,
    RC_ERR_PARAM,
    RC_ERR_INFEASIBLE,
    RC_ERR_SERVER,
    RC_OK,
)

from server.handlers.base_handler import BaseHandler
from server.models.entities import (
    SessionMeta,
    ParamError,
    InfeasibleError,
    RetryExhaustedError,
)
from server.repository import session_repo, result_repo
from server.services.feasibility import FeasibilityChecker
from server.services.assignment_engine import AssignmentEngine
from server.services.excel_generator import ExcelGenerator


class AssignHandler(BaseHandler):
    """Xử lý lệnh ASGN — phân công giám thị coi thi.

    Protocol:
        1. Nhận payload: {m, n, session_label, institution_name, institution_unit}
        2. Validate tham số (FeasibilityChecker.validate_params)
        3. Precheck tính khả thi (FeasibilityChecker.precheck)
        4. Gửi PROG updates trong suốt quá trình xử lý
        5. Gọi AssignmentEngine.assign() với progress_cb
        6. Gọi ExcelGenerator tạo 2 file Excel
        7. Lưu file vào result_repo
        8. Gửi DONE với session_id, 2 result_id và thống kê
    """

    def handle(self, payload: dict) -> None:
        """Xử lý toàn bộ flow phân công giám thị.

        Args:
            payload: Dict từ client chứa m, n và metadata ca thi.
        """
        # ── Bước 1: Parse SessionMeta ────────────────────────────────────
        try:
            meta = SessionMeta.from_dict(payload)
        except (KeyError, ValueError) as e:
            self.send_error(RC_ERR_PARAM,
                            f"Tham số không hợp lệ: {e}")
            return

        # ── Bước 2: Validate tham số ────────────────────────────────────
        checker = FeasibilityChecker()
        try:
            warnings = checker.validate_params(meta, self.conn_obj)
        except ParamError as e:
            self.send_error(RC_ERR_PARAM, str(e))
            return

        # ── Bước 3: Precheck tính khả thi (C1, C2) ──────────────────────
        # Lấy danh sách supervisor_ids & room_ids để precheck.
        # get_many đã load-balance theo total load + tie-break random;
        # chọn 2n người có room_count nhỏ nhất làm tập "sẽ là giám thị phòng"
        # — chính tập này mới có ý nghĩa cho precheck C1/C2.
        from server.repository import supervisor_repo, room_repo

        all_sups = supervisor_repo.get_many(self.conn_obj, limit=meta.m)
        all_sups_sorted = sorted(all_sups, key=lambda r: r.get('room_count', 0))
        room_sup_ids = [row['id'] for row in all_sups_sorted[:2 * meta.n]]

        all_rooms = room_repo.get_many(self.conn_obj, limit=meta.n)
        room_ids = [row['id'] for row in all_rooms]

        feas_result = checker.precheck(
            room_sup_ids, room_ids, self.conn_obj,
        )
        if not feas_result.ok:
            self.send_error(RC_ERR_INFEASIBLE, feas_result.reason or
                            "Bài toán không khả thi với dữ liệu hiện tại.")
            return

        # ── Bước 4: Gửi ACK + warnings ───────────────────────────────────
        self.send_progress(5, "Bắt đầu xử lý...")
        if warnings:
            send_frame(self.conn, b'WARN', {'warnings': warnings})

        # ── Bước 5: Chạy thuật toán phân công ────────────────────────────
        def progress_cb(pct: int, msg: str) -> None:
            self.send_progress(pct, msg)

        engine = AssignmentEngine()
        try:
            result = engine.assign(
                meta, self.conn_obj, progress_cb=progress_cb,
            )
        except RetryExhaustedError as e:
            self.send_error(RC_ERR_INFEASIBLE, str(e))
            return
        except InfeasibleError as e:
            self.send_error(RC_ERR_INFEASIBLE, str(e))
            return
        except Exception as e:
            self.send_error(RC_ERR_SERVER,
                            f"Lỗi hệ thống khi phân công: {e}")
            return

        # ── Bước 6: Tạo file Excel ──────────────────────────────────────
        self.send_progress(90, "Tạo file Excel...")
        gen = ExcelGenerator()

        # Lấy session_number từ DB
        session_row = session_repo.get_by_id(self.conn_obj,
                                             result.session_id)
        sn = session_row['session_number'] if session_row else 1

        phancong_filename = f"DANHSACHPHANCONGCA{sn}.xlsx"
        giamsat_filename = f"DANHSACHGIAMSATCA{sn}.xlsx"

        phancong_bytes = gen.generate_phancong(
            result.room_assignments, meta, sn,
        )

        # ── Bước 7: Lưu kết quả vào DB ──────────────────────────────────
        pid = result_repo.save(
            self.conn_obj, result.session_id,
            'PHANCONG', phancong_filename, phancong_bytes,
        )

        # File GIAMSAT chỉ tạo khi có cán bộ giám sát hành lang (s > 0).
        # Khi s == 0, trả gid = 0 để client biết là không có file.
        if result.hallway_assignments:
            giamsat_bytes = gen.generate_giamsat(
                result.hallway_assignments, meta, sn,
            )
            gid = result_repo.save(
                self.conn_obj, result.session_id,
                'GIAMSAT', giamsat_filename, giamsat_bytes,
            )
        else:
            gid = 0

        # ── Bước 8: Gửi DONE ────────────────────────────────────────────
        self.send_progress(100, "Hoàn tất")
        send_frame(self.conn, b'DONE', {
            'rc': RC_OK,
            'session_id': result.session_id,
            'session_number': sn,
            'phancong_result_id': pid,
            'giamsat_result_id': gid,
            'warnings': result.warnings,
            'stats': {
                'rooms': meta.n,
                'supervisors_assigned': 2 * meta.n,
                'hallway_monitors': meta.m - 2 * meta.n,
            },
        })
