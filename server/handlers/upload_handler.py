"""
server/handlers/upload_handler.py — Xử lý upload file XLSX từ client.

Nhận stream của CHUNK frames + END frame → buffer → verify checksum (MD5)
→ gọi FileParser.parse() → upsert vào DB → trả kết quả.
"""

import base64
import hashlib
import json
import uuid
from datetime import datetime

from server.handlers.base_handler import BaseHandler
from server.models.entities import ParseError
from server.repository import supervisor_repo, room_repo
from server.services.file_parser import FileParser
from shared.protocol import (
    send_frame,
    recv_frame,
    CMD_UPLOAD,
    CMD_CHUNK,
    CMD_END,
    RC_ERR_FORMAT,
    RC_ERR_SERVER,
    ConnectionClosedError,
    ProtocolError,
)


class UploadHandler(BaseHandler):
    """Xử lý upload file XLSX từ client qua giao thức chunked transfer.

    Protocol:
        1. Nhận initial payload: {filename, filesize, checksum}
        2. Gửi ACK: {upload_id, ready: true}
        3. Loop nhận CHUNK frames: {upload_id, seq, data (base64)}
        4. Nhận END frame: {upload_id, checksum}
        5. Verify checksum MD5 của toàn bộ buffer
        6. Gọi FileParser.parse()
        7. Upsert supervisors & rooms vào DB
        8. Ghi upload_logs
        9. Gửi RESP với kết quả
    """

    def handle(self, initial_payload: dict) -> None:
        """Xử lý toàn bộ flow upload file.

        Args:
            initial_payload: Dict chứa 'filename', 'filesize', 'checksum'.
        """
        filename = initial_payload.get('filename', 'unknown.xlsx')
        filesize = initial_payload.get('filesize', 0)
        expected_checksum = initial_payload.get('checksum', '')

        upload_id = str(uuid.uuid4())

        # ── Bước 1: Gửi ACK sẵn sàng nhận ────────────────────────────────
        try:
            send_frame(self.conn, CMD_UPLOAD, {
                'upload_id': upload_id,
                'ready': True,
            })
        except (ConnectionClosedError, OSError) as e:
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return

        # ── Bước 2-3: Nhận CHUNK frames ──────────────────────────────────
        buffer = bytearray()
        received_seq = set()

        try:
            while True:
                cmd, payload = recv_frame(self.conn)

                if cmd == CMD_CHUNK:
                    # Kiểm tra upload_id khớp
                    if payload.get('upload_id') != upload_id:
                        self.send_error(RC_ERR_FORMAT,
                                        f"upload_id mismatch: expected {upload_id}")
                        self._log_upload(filename, filesize, expected_checksum,
                                         'error', 'upload_id mismatch')
                        return

                    seq = payload.get('seq', -1)
                    if seq in received_seq:
                        self.send_error(RC_ERR_FORMAT,
                                        f"Duplicate chunk seq={seq}")
                        self._log_upload(filename, filesize, expected_checksum,
                                         'error', f'Duplicate chunk seq={seq}')
                        return

                    # Decode base64 data
                    data_b64 = payload.get('data', '')
                    try:
                        chunk_data = base64.b64decode(data_b64)
                    except Exception:
                        self.send_error(RC_ERR_FORMAT,
                                        f"Invalid base64 in chunk seq={seq}")
                        self._log_upload(filename, filesize, expected_checksum,
                                         'error', f'Invalid base64 seq={seq}')
                        return

                    buffer.extend(chunk_data)
                    received_seq.add(seq)

                elif cmd == CMD_END:
                    # Kiểm tra upload_id khớp
                    if payload.get('upload_id') != upload_id:
                        self.send_error(RC_ERR_FORMAT,
                                        f"upload_id mismatch in END frame")
                        self._log_upload(filename, filesize, expected_checksum,
                                         'error', 'upload_id mismatch in END')
                        return
                    break

                else:
                    self.send_error(RC_ERR_FORMAT,
                                    f"Unexpected command: {cmd!r}")
                    self._log_upload(filename, filesize, expected_checksum,
                                     'error', f'Unexpected cmd {cmd!r}')
                    return

        except ConnectionClosedError as e:
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return
        except ProtocolError as e:
            self.send_error(RC_ERR_FORMAT, str(e))
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return

        # ── Bước 4: Verify checksum MD5 ──────────────────────────────────
        actual_checksum = hashlib.md5(buffer).hexdigest()
        if expected_checksum and actual_checksum != expected_checksum:
            self.send_error(RC_ERR_FORMAT,
                            f"Checksum mismatch: expected {expected_checksum}, "
                            f"got {actual_checksum}")
            self._log_upload(filename, filesize, expected_checksum,
                             'error',
                             f'Checksum mismatch: {actual_checksum}')
            return

        # ── Bước 5: Parse file XLSX ──────────────────────────────────────
        file_bytes = bytes(buffer)
        try:
            parser = FileParser()
            parse_result = parser.parse(file_bytes)
        except ParseError as e:
            self.send_error(RC_ERR_FORMAT, str(e))
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return
        except Exception as e:
            self.send_error(RC_ERR_SERVER,
                            f"Unexpected parse error: {e}")
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return

        # ── Bước 6: Upsert vào DB ───────────────────────────────────────
        try:
            # Upsert supervisors
            sup_dicts = [
                {
                    'ma_gv': s.ma_gv,
                    'ho_ten': s.ho_ten,
                    'ngay_sinh': s.ngay_sinh.isoformat() if s.ngay_sinh else None,
                    'don_vi': s.don_vi,
                }
                for s in parse_result.supervisors
            ]
            sup_result = supervisor_repo.upsert_many(self.conn_obj, sup_dicts)

            # Upsert rooms
            room_dicts = [
                {
                    'ma_phong': r.ma_phong,
                    'ghi_chu': r.ghi_chu,
                }
                for r in parse_result.rooms
            ]
            room_result = room_repo.upsert_many(self.conn_obj, room_dicts)

        except Exception as e:
            self.send_error(RC_ERR_SERVER, f"DB error: {e}")
            self._log_upload(filename, filesize, expected_checksum,
                             'error', str(e))
            return

        # ── Bước 7: Log upload ───────────────────────────────────────────
        status = 'warn' if parse_result.warnings else 'ok'
        self._log_upload(
            filename, filesize, expected_checksum,
            status, None,
            supervisors_added=sup_result.get('inserted', 0),
            supervisors_updated=sup_result.get('updated', 0),
            rooms_added=room_result.get('inserted', 0),
            rooms_updated=room_result.get('updated', 0),
            warnings=parse_result.warnings,
        )

        # ── Bước 8: Gửi kết quả thành công ───────────────────────────────
        self.send_ok(CMD_UPLOAD, {
            'upload_id': upload_id,
            'filename': filename,
            'supervisors_added': sup_result.get('inserted', 0),
            'supervisors_updated': sup_result.get('updated', 0),
            'rooms_added': room_result.get('inserted', 0),
            'rooms_updated': room_result.get('updated', 0),
            'warnings': parse_result.warnings,
        })

    # ── Private helpers ──────────────────────────────────────────────────

    def _log_upload(self, filename: str, filesize: int, checksum: str,
                    status: str, error_msg: str = None,
                    supervisors_added: int = 0,
                    supervisors_updated: int = 0,
                    rooms_added: int = 0,
                    rooms_updated: int = 0,
                    warnings: list = None) -> None:
        """Ghi log upload vào bảng upload_logs.

        Ghi log dù upload thành công hay thất bại (theo yêu cầu DoD).
        """
        try:
            warnings_json = json.dumps(warnings if warnings else [], ensure_ascii=False)
            self.conn_obj.execute(
                """INSERT INTO upload_logs
                   (filename, filesize, checksum, status, warnings,
                    supervisors_added, supervisors_updated,
                    rooms_added, rooms_updated, uploaded_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (filename, filesize, checksum, status, warnings_json,
                 supervisors_added, supervisors_updated,
                 rooms_added, rooms_updated,
                 datetime.now().isoformat())
            )
            self.conn_obj.commit()
        except Exception:
            # Log lỗi không nên làm crash handler
            pass
