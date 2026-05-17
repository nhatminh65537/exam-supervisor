"""
server/app.py — Entry point của TCP socket server.

- Đọc config.ini (port, db_path, ...)
- Gọi db.init_db() nếu DB chưa tồn tại
- Tạo socket, bind, listen
- Loop: accept() → threading.Thread(target=handle_client, args=(conn,))
- handle_client(): đọc frame → dispatch đến đúng handler theo CMD
"""

import configparser
import logging
import os
import socket
import sys
import threading
from pathlib import Path
from typing import Optional

# Đảm bảo thư mục gốc dự án nằm trong sys.path để import server.* hoạt động
# dù chạy bằng `python server/app.py` hay `python -m server.app`.
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from server.handlers import (
    UploadHandler,
    AssignHandler,
    DownloadHandler,
    StatusHandler,
    ResetHandler,
)
from server.repository.db import init_db
from shared.protocol import (
    send_frame,
    recv_frame,
    CMD_UPLOAD,
    CMD_ASSIGN,
    CMD_DOWNLOAD,
    CMD_STATUS,
    CMD_RESET,
    RC_ERR_SERVER,
    ConnectionClosedError,
)

# ── Config path ────────────────────────────────────────────────────────────

CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.ini')

# ── Handler dispatch map ────────────────────────────────────────────────────

HANDLER_MAP: dict[bytes, type] = {
    CMD_UPLOAD:   UploadHandler,
    CMD_ASSIGN:   AssignHandler,
    CMD_DOWNLOAD: DownloadHandler,
    CMD_STATUS:   StatusHandler,
    CMD_RESET:    ResetHandler,
}

# ── Logger (set up in main()) ───────────────────────────────────────────────

logger: Optional[logging.Logger] = None


# ── Client handler (runs in its own thread) ─────────────────────────────────

def handle_client(conn: socket.socket, addr: tuple, db_path: str) -> None:
    """Xử lý một kết nối client trong thread riêng.

    Đọc frame đầu tiên để xác định CMD, dispatch đến handler tương ứng,
    và đóng kết nối khi hoàn tất.

    Args:
        conn: Socket đã accept từ client.
        addr: Địa chỉ (host, port) của client.
        db_path: Đường dẫn tới file SQLite database.
    """
    assert logger is not None, "Logger must be initialized"
    logger.info(f"Client connected: {addr}")

    try:
        # ── Đọc frame đầu tiên ─────────────────────────────────────────
        cmd, payload = recv_frame(conn)
        logger.debug(f"Received CMD={cmd.decode('ascii', errors='replace')} "
                     f"from {addr}")

        # ── Dispatch ───────────────────────────────────────────────────
        handler_cls = HANDLER_MAP.get(cmd)
        if handler_cls is None:
            cmd_str = cmd.decode('ascii', errors='replace')
            logger.warning(f"Unknown CMD '{cmd_str}' from {addr}")
            try:
                send_frame(conn, b'RESP', {
                    'rc': RC_ERR_SERVER,
                    'message': f'Unknown command: {cmd_str}',
                })
            except (ConnectionClosedError, OSError):
                pass
            return

        # ── Instantiate & invoke handler ────────────────────────────────
        handler = handler_cls(conn, db_path)
        handler.handle(payload)

    except ConnectionClosedError:
        logger.info(f"Client disconnected during handshake: {addr}")
    except Exception:
        logger.exception(f"Unhandled error from {addr}")
        try:
            send_frame(conn, b'RESP', {
                'rc': RC_ERR_SERVER,
                'message': 'Internal server error',
            })
        except (ConnectionClosedError, OSError):
            pass
    finally:
        try:
            conn.close()
        except OSError:
            pass
        logger.info(f"Connection closed: {addr}")


# ── Logging setup ──────────────────────────────────────────────────────────

def _setup_logging(config: configparser.SectionProxy) -> None:
    """Cấu hình logging: 2 handler — console (StreamHandler) + file (FileHandler).

    Args:
        config: Section [logging] từ config.ini.
    """
    global logger

    level_name = config.get('level', 'DEBUG').upper()
    level = getattr(logging, level_name, logging.DEBUG)
    log_file = config.get('file', 'server.log')

    fmt = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    logger = logging.getLogger('server')
    logger.setLevel(level)

    # Tránh duplicate handler nếu main() bị gọi lại (test)
    if logger.handlers:
        logger.handlers.clear()

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(level)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # File handler
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(level)
    fh.setFormatter(fmt)
    logger.addHandler(fh)


# ── Main entry point ────────────────────────────────────────────────────────

def main() -> None:
    """Entry point chính của server.

    Các bước:
        1. Load config.ini
        2. Setup logging
        3. Khởi tạo database
        4. Bind socket, listen
        5. Accept loop với thread per client
        6. Graceful shutdown trên Ctrl+C
    """
    # ── 1. Load config ──────────────────────────────────────────────────
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_PATH, encoding='utf-8')

    server_cfg = cfg['server']
    host = server_cfg.get('host', '0.0.0.0')
    port = server_cfg.getint('port', 9999)
    db_path = server_cfg.get('db_path', 'db/exam_supervisor.db')

    # ── 2. Setup logging ────────────────────────────────────────────────
    _setup_logging(cfg['logging'])

    assert logger is not None
    logger.info("=" * 50)
    logger.info("Exam Supervisor Server — starting up")
    logger.info(f"Config: host={host}, port={port}, db={db_path}")

    # ── 3. Init database ────────────────────────────────────────────────
    try:
        init_db(db_path)
        logger.info("Database initialized successfully")
    except Exception:
        logger.exception("Failed to initialize database")
        raise SystemExit(1)

    # ── 4. Bind socket ──────────────────────────────────────────────────
    # SO_REUSEADDR để tránh "Address already in use" khi restart nhanh
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_sock.bind((host, port))
    except OSError as e:
        logger.error(f"Failed to bind to {host}:{port}: {e}")
        raise SystemExit(1)

    server_sock.listen(5)  # Backlog queue
    logger.info(f"Server listening on {host}:{port}")

    # ── 5. Accept loop ──────────────────────────────────────────────────
    try:
        while True:
            conn, addr = server_sock.accept()
            thread = threading.Thread(
                target=handle_client,
                args=(conn, addr, db_path),
                daemon=True,
                name=f"client-{addr[0]}:{addr[1]}",
            )
            thread.start()
            logger.debug(f"Active threads: {threading.active_count()}")

    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received — shutting down...")
    except Exception:
        logger.exception("Unexpected error in accept loop")
    finally:
        server_sock.close()
        logger.info("Server socket closed. Goodbye.")


# ── Runner ──────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    main()
