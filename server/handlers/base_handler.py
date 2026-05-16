"""
server/handlers/base_handler.py — Abstract handler với helper chung.

Cung cấp:
- send_ok(cmd, payload) — gửi response frame với rc=OK
- send_error(rc, message) — gửi response frame lỗi
- send_progress(pct, msg) — gửi PROG frame
- handle(initial_payload) — abstract method
"""

import socket
import traceback
from abc import ABC, abstractmethod

from server.repository.db import get_conn
from shared.protocol import (
    send_frame,
    CMD_PROGRESS,
    RC_OK,
)


class BaseHandler(ABC):
    """Abstract base handler cho tất cả các command handler.

    Mỗi handler kế thừa sẽ override method handle() để xử lý
    logic nghiệp vụ riêng cho từng loại command.

    Attributes:
        conn: socket đã accept từ client.
        db_path: Đường dẫn tới file SQLite database.
        conn_obj: sqlite3.Connection thread-local.
    """

    def __init__(self, conn: socket.socket, db_path: str):
        self.conn = conn
        self.db_path = db_path
        self.conn_obj = get_conn(db_path)

    # ── Response helpers ─────────────────────────────────────────────────

    def send_ok(self, cmd: bytes, payload: dict) -> None:
        """Gửi response thành công.

        Tự động gán rc = RC_OK vào payload trước khi gửi.

        Args:
            cmd: Command gốc (ví dụ CMD_UPLOAD, CMD_STATUS) — dùng làm
                 response command để client biết response thuộc về lệnh nào.
            payload: Dict payload sẽ được serialize thành JSON.
        """
        payload['rc'] = RC_OK
        send_frame(self.conn, cmd, payload)

    def send_error(self, rc: str, message: str) -> None:
        """Gửi response lỗi về client.

        Args:
            rc: Mã lỗi (RC_ERR_FORMAT, RC_ERR_PARAM, RC_ERR_SERVER, ...).
            message: Mô tả lỗi chi tiết.
        """
        send_frame(self.conn, b'RESP', {
            'rc': rc,
            'message': message,
        })

    def send_progress(self, pct: int, msg: str) -> None:
        """Gửi frame PROG cập nhật tiến độ về client.

        Args:
            pct: Phần trăm tiến độ (0-100).
            msg: Mô tả bước đang xử lý.
        """
        send_frame(self.conn, CMD_PROGRESS, {
            'pct': pct,
            'msg': msg,
        })

    # ── Abstract method ──────────────────────────────────────────────────

    @abstractmethod
    def handle(self, initial_payload: dict) -> None:
        """Xử lý logic chính của handler.

        Args:
            initial_payload: Payload đã deserialize từ frame đầu tiên
                             mà client gửi đến.
        """
        ...
