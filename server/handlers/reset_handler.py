"""
server/handlers/reset_handler.py — Xử lý lệnh RSET (reset database).

Xóa toàn bộ dữ liệu trong DB và đưa hệ thống về trạng thái ban đầu.
Schema được giữ nguyên, chỉ xóa rows + reset AUTOINCREMENT.
"""

from server.handlers.base_handler import BaseHandler
from server.repository.db import reset_all
from shared.protocol import (
    CMD_RESET,
    RC_ERR_SERVER,
)


class ResetHandler(BaseHandler):
    """Xử lý lệnh RSET — xóa toàn bộ dữ liệu DB.

    Protocol:
        1. Nhận payload (có thể rỗng): {confirm?: bool}
        2. Gọi reset_all() trên DB
        3. Trả về OK kèm số rows đã xóa từng bảng
    """

    def handle(self, payload: dict) -> None:
        """Thực thi reset toàn bộ database.

        Args:
            payload: Dict tùy chọn. Hiện tại không yêu cầu trường nào,
                     việc xác nhận đã làm ở client trước khi gửi.
        """
        try:
            counts = reset_all(self.conn_obj)
        except Exception as e:
            self.send_error(RC_ERR_SERVER, f"Reset thất bại: {e}")
            return

        total = sum(counts.values())
        self.send_ok(CMD_RESET, {
            'message': f"Đã xóa toàn bộ dữ liệu ({total} bản ghi).",
            'deleted': counts,
            'total': total,
        })
