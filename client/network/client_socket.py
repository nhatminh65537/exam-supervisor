"""
client/network/client_socket.py — TCP socket wrapper cho client.

class ExamClient:
    connect() → bool
    disconnect()
    upload_file_async(filepath, on_progress, on_success, on_error)
    assign_async(payload, on_progress, on_success, on_error)
    download_file_async(result_id, save_path, on_success, on_error)
    is_connected() → bool

Import trực tiếp from shared.protocol, không cần wrapper trung gian.
"""

import base64
import hashlib
import os
import socket
import threading

from client.models.dto import UploadResult, ProgressUpdate, AssignResult
from shared.protocol import (
    CMD_UPLOAD,
    CMD_ASSIGN,
    CMD_DOWNLOAD,
    CMD_RESET,
    CMD_CHUNK,
    CMD_END,
    CMD_PROGRESS,
    send_frame,
    recv_frame,
    ConnectionClosedError,
    ProtocolError,
    RC_OK,
    RC_WARN,
)


class ExamClient:
    """TCP socket client giao tiếp với Exam Supervisor Server.

    Tất cả network call đều chạy trong background thread để không
    block main thread (UI). Dùng callback pattern: mỗi method nhận
    on_success, on_error, và on_progress callbacks.

    Attributes:
        _host: Server hostname/IP.
        _port: Server port.
        _sock: TCP socket (None nếu chưa kết nối).
        _lock: Mutex bảo vệ socket khỏi concurrent access.
    """

    # Kích thước mỗi chunk khi upload file
    CHUNK_SIZE = 65536  # 64 KB

    def __init__(self, host: str, port: int):
        """Khởi tạo ExamClient.

        Args:
            host: Server hostname hoặc IP address.
            port: Server port.
        """
        self._host = host
        self._port = port
        self._sock: socket.socket | None = None
        self._lock = threading.Lock()

    # ── Connection management ────────────────────────────────────────────

    def connect(self) -> bool:
        """Thử kết nối đến server.

        Returns:
            True nếu kết nối thành công, False nếu thất bại.
        """
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.settimeout(5)  # 5 giây timeout cho connect
            self._sock.connect((self._host, self._port))
            self._sock.settimeout(None)  # Trả về blocking mode
            return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            self._sock = None
            return False

    def disconnect(self) -> None:
        """Ngắt kết nối với server an toàn."""
        with self._lock:
            if self._sock:
                try:
                    self._sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # Socket có thể đã đóng
                finally:
                    self._sock.close()
                    self._sock = None

    def is_connected(self) -> bool:
        """Kiểm tra trạng thái kết nối.

        Returns:
            True nếu socket tồn tại và chưa bị đóng.
        """
        return self._sock is not None

    # ── Private: tạo socket riêng cho mỗi operation ─────────────────────

    def _create_socket(self) -> socket.socket | None:
        """Tạo và kết nối một socket mới.

        Mỗi background thread tự tạo socket riêng để tránh
        conflict giữa các concurrent operations.

        Returns:
            socket.socket đã kết nối, hoặc None nếu thất bại.
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30)  # 30 giây cho toàn bộ operation
            sock.connect((self._host, self._port))
            return sock
        except (socket.timeout, ConnectionRefusedError, OSError) as e:
            return None

    # ── Upload file ──────────────────────────────────────────────────────

    def upload_file_async(
        self,
        filepath: str,
        on_progress: callable = None,
        on_success: callable = None,
        on_error: callable = None,
    ) -> None:
        """Upload file XLSX lên server trong background thread.

        Args:
            filepath: Đường dẫn tới file XLSX cần upload.
            on_progress: Callback(pct: int, msg: str) — gọi khi gửi chunk.
            on_success: Callback(result: UploadResult) — gọi khi thành công.
            on_error: Callback(error_msg: str) — gọi khi thất bại.
        """
        thread = threading.Thread(
            target=self._upload_file,
            args=(filepath, on_progress, on_success, on_error),
            daemon=True,
        )
        thread.start()

    def _upload_file(self, filepath, on_progress, on_success, on_error):
        """Internal: thực thi upload file."""
        sock = None
        try:
            # ── 1. Đọc file, tính MD5 checksum ──────────────────────────
            if not os.path.isfile(filepath):
                raise FileNotFoundError(f"Không tìm thấy file: {filepath}")

            filename = os.path.basename(filepath)
            filesize = os.path.getsize(filepath)

            with open(filepath, 'rb') as f:
                file_data = f.read()

            checksum = hashlib.md5(file_data).hexdigest()

            # ── 2. Kết nối ───────────────────────────────────────────────
            sock = self._create_socket()
            if sock is None:
                raise ConnectionError(
                    f"Không thể kết nối đến {self._host}:{self._port}"
                )

            # ── 3. Gửi UPLD frame ────────────────────────────────────────
            send_frame(sock, CMD_UPLOAD, {
                'filename': filename,
                'filesize': filesize,
                'checksum': checksum,
            })

            # ── 4. Nhận ACK từ server ────────────────────────────────────
            cmd, ack = recv_frame(sock)

            if cmd == b'RESP':
                # Server báo lỗi ngay
                raise RuntimeError(
                    f"Server từ chối upload: {ack.get('message', 'Unknown error')}"
                )

            if cmd != CMD_UPLOAD or not ack.get('ready'):
                raise ProtocolError(
                    f"Server không sẵn sàng nhận file (cmd={cmd!r})"
                )

            upload_id = ack.get('upload_id')
            if not upload_id:
                raise ProtocolError("Server không trả về upload_id")

            # ── 5. Gửi từng chunk ────────────────────────────────────────
            total_chunks = (filesize + self.CHUNK_SIZE - 1) // self.CHUNK_SIZE
            offset = 0
            seq = 0

            while offset < filesize:
                chunk = file_data[offset:offset + self.CHUNK_SIZE]
                chunk_b64 = base64.b64encode(chunk).decode('ascii')

                send_frame(sock, CMD_CHUNK, {
                    'upload_id': upload_id,
                    'seq': seq,
                    'data': chunk_b64,
                })

                # Gọi progress callback
                pct = int((seq + 1) * 100 / total_chunks)
                if on_progress:
                    on_progress(pct, f"Đang gửi... {pct}%")

                offset += self.CHUNK_SIZE
                seq += 1

            # ── 6. Gửi END frame ─────────────────────────────────────────
            send_frame(sock, CMD_END, {
                'upload_id': upload_id,
                'checksum': checksum,
            })

            # ── 7. Nhận kết quả cuối cùng ─────────────────────────────────
            cmd, result_payload = recv_frame(sock)

            if cmd == b'RESP':
                # Server báo lỗi
                result = UploadResult(
                    ok=False,
                    error_message=result_payload.get('message', 'Lỗi không xác định'),
                )
            elif cmd == CMD_UPLOAD:
                rc = result_payload.get('rc', '')
                warnings_list = result_payload.get('warnings', [])

                result = UploadResult(
                    ok=(rc in (RC_OK, RC_WARN)),
                    warnings=warnings_list,
                    supervisors_added=result_payload.get('supervisors_added', 0),
                    supervisors_updated=result_payload.get('supervisors_updated', 0),
                    rooms_added=result_payload.get('rooms_added', 0),
                    error_message='' if rc in (RC_OK, RC_WARN)
                    else result_payload.get('message', ''),
                )
            else:
                result = UploadResult(
                    ok=False,
                    error_message=f"Phản hồi không mong đợi từ server: {cmd!r}",
                )

            if on_success:
                on_success(result)

        except FileNotFoundError as e:
            if on_error:
                on_error(str(e))
        except (ConnectionClosedError, ConnectionError, ProtocolError) as e:
            if on_error:
                on_error(f"Lỗi kết nối: {e}")
        except RuntimeError as e:
            if on_error:
                on_error(str(e))
        except Exception as e:
            if on_error:
                on_error(f"Lỗi không xác định: {e}")
        finally:
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass

    # ── Assign (phân công) ───────────────────────────────────────────────

    def assign_async(
        self,
        payload: dict,
        on_progress: callable = None,
        on_success: callable = None,
        on_error: callable = None,
    ) -> None:
        """Gửi yêu cầu phân công lên server trong background thread.

        Server sẽ gửi về nhiều PROG frames cập nhật tiến độ,
        rồi kết thúc bằng DONE frame (thành công) hoặc RESP frame (lỗi).

        Args:
            payload: Dict chứa m, n, session_label, institution_name, ...
            on_progress: Callback(update: ProgressUpdate) — gọi mỗi khi
                         nhận được PROG frame từ server.
            on_success: Callback(result: AssignResult) — gọi khi thành công.
            on_error: Callback(error_msg: str) — gọi khi thất bại.
        """
        thread = threading.Thread(
            target=self._assign,
            args=(payload, on_progress, on_success, on_error),
            daemon=True,
        )
        thread.start()

    def _assign(self, payload, on_progress, on_success, on_error):
        """Internal: thực thi phân công."""
        sock = None
        try:
            # ── 1. Kết nối ───────────────────────────────────────────────
            sock = self._create_socket()
            if sock is None:
                raise ConnectionError(
                    f"Không thể kết nối đến {self._host}:{self._port}"
                )

            # ── 2. Gửi ASGN frame ────────────────────────────────────────
            send_frame(sock, CMD_ASSIGN, payload)

            # ── 3. Loop nhận PROG / WARN / DONE / RESP ───────────────────
            collected_warnings = []

            while True:
                cmd, frame_payload = recv_frame(sock)

                if cmd == CMD_PROGRESS:
                    # Cập nhật tiến độ
                    pct = frame_payload.get('pct', 0)
                    msg = frame_payload.get('msg', '')
                    if on_progress:
                        on_progress(ProgressUpdate(pct=pct, msg=msg))

                elif cmd == b'WARN':
                    # Server gửi cảnh báo (không phải lỗi)
                    warns = frame_payload.get('warnings', [])
                    collected_warnings.extend(warns)

                elif cmd == b'DONE':
                    # Phân công thành công
                    rc = frame_payload.get('rc', '')
                    result = AssignResult(
                        ok=(rc in (RC_OK, RC_WARN)),
                        session_id=frame_payload.get('session_id', 0),
                        session_number=frame_payload.get('session_number', 0),
                        phancong_result_id=frame_payload.get('phancong_result_id', 0),
                        giamsat_result_id=frame_payload.get('giamsat_result_id', 0),
                        warnings=collected_warnings + frame_payload.get('warnings', []),
                        stats=frame_payload.get('stats', {}),
                        error_message='' if rc in (RC_OK, RC_WARN)
                        else frame_payload.get('message', ''),
                    )
                    if on_success:
                        on_success(result)
                    return

                elif cmd == b'RESP':
                    # Server báo lỗi
                    result = AssignResult(
                        ok=False,
                        warnings=collected_warnings,
                        error_message=frame_payload.get('message', 'Lỗi không xác định'),
                    )
                    if on_success:
                        on_success(result)
                    return

                else:
                    # Frame không mong đợi
                    result = AssignResult(
                        ok=False,
                        warnings=collected_warnings,
                        error_message=f"Phản hồi không mong đợi từ server: {cmd!r}",
                    )
                    if on_success:
                        on_success(result)
                    return

        except (ConnectionClosedError, ConnectionError, ProtocolError) as e:
            if on_error:
                on_error(f"Lỗi kết nối: {e}")
        except Exception as e:
            if on_error:
                on_error(f"Lỗi không xác định: {e}")
        finally:
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass

    # ── Download file ────────────────────────────────────────────────────

    def download_file_async(
        self,
        result_id: int,
        save_path: str,
        on_success: callable = None,
        on_error: callable = None,
    ) -> None:
        """Tải file Excel kết quả từ server trong background thread.

        Args:
            result_id: ID của file kết quả cần tải (từ AssignResult).
            save_path: Đường dẫn đầy đủ để lưu file tải về.
            on_success: Callable() — gọi khi tải thành công.
            on_error: Callable(error_msg: str) — gọi khi thất bại.
        """
        thread = threading.Thread(
            target=self._download_file,
            args=(result_id, save_path, on_success, on_error),
            daemon=True,
        )
        thread.start()

    def _download_file(self, result_id, save_path, on_success, on_error):
        """Internal: thực thi tải file."""
        sock = None
        try:
            # ── 1. Kết nối ───────────────────────────────────────────────
            sock = self._create_socket()
            if sock is None:
                raise ConnectionError(
                    f"Không thể kết nối đến {self._host}:{self._port}"
                )

            # ── 2. Gửi DWLD frame ────────────────────────────────────────
            send_frame(sock, CMD_DOWNLOAD, {
                'result_id': result_id,
            })

            # ── 3. Nhận FILE frame ───────────────────────────────────────
            cmd, file_payload = recv_frame(sock)

            if cmd == b'RESP':
                raise RuntimeError(
                    f"Server từ chối: {file_payload.get('message', 'Unknown error')}"
                )

            if cmd != b'FILE':
                raise ProtocolError(
                    f"Phản hồi không mong đợi: {cmd!r}, mong đợi b'FILE'"
                )

            rc = file_payload.get('rc', '')
            if rc != RC_OK:
                raise RuntimeError(
                    f"Server báo lỗi: {file_payload.get('message', rc)}"
                )

            # ── 4. Decode base64 và ghi file ─────────────────────────────
            data_b64 = file_payload.get('data', '')
            file_data = base64.b64decode(data_b64)

            # Tạo thư mục cha nếu chưa tồn tại
            os.makedirs(os.path.dirname(save_path) or '.', exist_ok=True)

            with open(save_path, 'wb') as f:
                f.write(file_data)

            if on_success:
                on_success()

        except FileNotFoundError as e:
            if on_error:
                on_error(f"Không thể ghi file: {e}")
        except (ConnectionClosedError, ConnectionError, ProtocolError) as e:
            if on_error:
                on_error(f"Lỗi kết nối: {e}")
        except RuntimeError as e:
            if on_error:
                on_error(str(e))
        except Exception as e:
            if on_error:
                on_error(f"Lỗi không xác định: {e}")
        finally:
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass

    # ── Reset DB ─────────────────────────────────────────────────────────

    def reset_async(
        self,
        on_success: callable = None,
        on_error: callable = None,
    ) -> None:
        """Gửi lệnh RSET yêu cầu server xóa toàn bộ dữ liệu DB.

        Args:
            on_success: Callback(payload: dict) — gọi khi reset thành công.
                        payload chứa {'message', 'deleted', 'total'}.
            on_error: Callback(error_msg: str) — gọi khi thất bại.
        """
        thread = threading.Thread(
            target=self._reset,
            args=(on_success, on_error),
            daemon=True,
        )
        thread.start()

    def _reset(self, on_success, on_error):
        """Internal: thực thi reset DB."""
        sock = None
        try:
            sock = self._create_socket()
            if sock is None:
                raise ConnectionError(
                    f"Không thể kết nối đến {self._host}:{self._port}"
                )

            send_frame(sock, CMD_RESET, {})

            cmd, payload = recv_frame(sock)

            if cmd == b'RESP':
                raise RuntimeError(
                    payload.get('message', 'Server từ chối reset.')
                )

            if cmd != CMD_RESET:
                raise ProtocolError(
                    f"Phản hồi không mong đợi: {cmd!r}"
                )

            rc = payload.get('rc', '')
            if rc not in (RC_OK, RC_WARN):
                raise RuntimeError(
                    payload.get('message', f"Server báo lỗi: {rc}")
                )

            if on_success:
                on_success(payload)

        except (ConnectionClosedError, ConnectionError, ProtocolError) as e:
            if on_error:
                on_error(f"Lỗi kết nối: {e}")
        except RuntimeError as e:
            if on_error:
                on_error(str(e))
        except Exception as e:
            if on_error:
                on_error(f"Lỗi không xác định: {e}")
        finally:
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass

