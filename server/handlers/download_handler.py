"""
server/handlers/download_handler.py — Xử lý yêu cầu tải file Excel kết quả.

Nhận {result_id} → truy xuất result_repo → gửi file bytes
về client dưới dạng base64 trong JSON frame.
"""

import base64

from shared.protocol import (
    send_frame,
    CMD_DOWNLOAD,
    RC_ERR_PARAM,
    RC_OK,
)

from server.handlers.base_handler import BaseHandler
from server.repository import result_repo


class DownloadHandler(BaseHandler):
    """Xử lý lệnh DWLD — tải file Excel kết quả phân công.

    Protocol:
        1. Nhận payload: {result_id}
        2. Query result_files theo result_id
        3. Gửi FILE frame chứa file_data dạng base64
    """

    def handle(self, payload: dict) -> None:
        """Xử lý yêu cầu tải file kết quả.

        Args:
            payload: Dict phải chứa 'result_id'.
        """
        result_id = payload.get('result_id')

        if result_id is None:
            self.send_error(RC_ERR_PARAM,
                            "Thiếu tham số 'result_id'")
            return

        # Query file từ result_repo
        record = result_repo.get(self.conn_obj, result_id)

        if not record:
            self.send_error(
                RC_ERR_PARAM,
                f"result_id={result_id} không tồn tại",
            )
            return

        # Gửi file data về client (base64-encoded trong JSON)
        file_data = record['file_data']
        send_frame(self.conn, b'FILE', {
            'rc': RC_OK,
            'filename': record['filename'],
            'filesize': len(file_data),
            'data': base64.b64encode(file_data).decode('ascii'),
        })
