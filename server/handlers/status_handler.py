"""
server/handlers/status_handler.py — Query trạng thái task hiện tại.

Trả về thông tin session hiện tại: trạng thái, progress, số supervisors/rooms, ...
"""

from server.handlers.base_handler import BaseHandler
from server.repository import session_repo, supervisor_repo, room_repo
from shared.protocol import (
    CMD_STATUS,
    RC_ERR_PARAM,
    RC_ERR_SERVER,
)


class StatusHandler(BaseHandler):
    """Xử lý lệnh STAT — truy vấn trạng thái session.

    Protocol:
        1. Nhận payload: {session_id}
        2. Query session từ DB
        3. Trả về thông tin session kèm thống kê supervisors & rooms
    """

    def handle(self, payload: dict) -> None:
        """Xử lý truy vấn trạng thái session.

        Args:
            payload: Dict phải chứa 'session_id'.
        """
        session_id = payload.get('session_id')

        if session_id is None:
            self.send_error(RC_ERR_PARAM,
                            "Thiếu tham số 'session_id'")
            return

        # Query session
        try:
            session = session_repo.get_by_id(self.conn_obj, session_id)
        except Exception as e:
            self.send_error(RC_ERR_SERVER,
                            f"Lỗi truy vấn session: {e}")
            return

        if not session:
            self.send_error(RC_ERR_PARAM,
                            f"Session {session_id} không tồn tại")
            return

        # Query thống kê bổ sung
        try:
            sup_count = supervisor_repo.count(self.conn_obj)
            room_count = room_repo.count(self.conn_obj)
        except Exception:
            sup_count = 0
            room_count = 0

        # Trả kết quả
        self.send_ok(CMD_STATUS, {
            'session': dict(session),
            'stats': {
                'total_supervisors': sup_count,
                'total_rooms': room_count,
            },
        })
