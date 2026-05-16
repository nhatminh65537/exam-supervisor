"""
shared/protocol.py — Binary frame format cho giao tiếp TCP socket.

Frame format:
    CMD(4 bytes ASCII) | LEN(4 bytes big-endian uint32) | PAYLOAD(LEN bytes JSON)

Cung cấp:
- Constants: CMD_UPLOAD, CMD_ASSIGN, CMD_DOWNLOAD, CMD_STATUS, CMD_RESET,
             CMD_PROGRESS, CMD_CHUNK, CMD_END
- Response codes: RC_OK, RC_WARN, RC_ERR_FORMAT, RC_ERR_PARAM,
                  RC_ERR_INFEASIBLE, RC_ERR_SERVER
- pack_frame(cmd, payload_dict) → bytes
- unpack_frame(sock) → (cmd, payload_dict)
- send_frame(sock, cmd, payload_dict)
- recv_frame(sock) → (cmd, payload_dict)
- Custom exceptions: ConnectionClosedError, ProtocolError

Được import trực tiếp từ cả client và server.
"""

import json
import socket
import struct

# ── Constants: Commands (4-byte ASCII) ──────────────────────────────────────

CMD_UPLOAD   = b'UPLD'
CMD_ASSIGN   = b'ASGN'
CMD_DOWNLOAD = b'DWLD'
CMD_STATUS   = b'STAT'
CMD_RESET    = b'RSET'
CMD_PROGRESS = b'PROG'   # server → client progress update
CMD_CHUNK    = b'CHNK'   # client → server file chunk
CMD_END      = b'ENDF'   # client → server end of file

# ── Constants: Response Codes ────────────────────────────────────────────────

RC_OK             = 'OK'
RC_WARN           = 'WARN'
RC_ERR_FORMAT     = 'ERR_FORMAT'
RC_ERR_PARAM      = 'ERR_PARAM'
RC_ERR_INFEASIBLE = 'ERR_INFEASIBLE'
RC_ERR_SERVER     = 'ERR_SERVER'

# ── Limits ───────────────────────────────────────────────────────────────────

HEADER_SIZE = 8                     # 4 bytes CMD + 4 bytes LEN
MAX_PAYLOAD = 100 * 1024 * 1024     # 100 MB guard against malicious input


# ── Custom Exceptions ────────────────────────────────────────────────────────

class ConnectionClosedError(Exception):
    """Raised when recv returns b'' indicating the peer closed the connection."""
    pass


class ProtocolError(Exception):
    """Raised when the received frame is malformed or violates protocol rules."""
    pass


# ── Private helpers ──────────────────────────────────────────────────────────

def _recv_exact(sock: socket.socket, n: int) -> bytes:
    """Receive exactly *n* bytes from *sock*, or raise ConnectionClosedError.

    Loops until *n* bytes are accumulated, because socket.recv() may return
    fewer bytes than requested even on a healthy connection.
    """
    buf = bytearray()
    while len(buf) < n:
        try:
            chunk = sock.recv(n - len(buf))
        except (ConnectionResetError, ConnectionAbortedError, OSError) as e:
            raise ConnectionClosedError(
                f"Connection broken while reading {n} bytes: {e}"
            ) from e

        if not chunk:
            raise ConnectionClosedError(
                f"Connection closed after reading {len(buf)} of {n} bytes"
            )
        buf.extend(chunk)
    return bytes(buf)


# ── Public API ───────────────────────────────────────────────────────────────

def pack_frame(cmd: bytes, payload: dict) -> bytes:
    """Serialize *payload* dict to JSON, prepend CMD (4 B) + LEN (4 B BE).

    Args:
        cmd: Exactly 4-byte command constant (e.g. CMD_UPLOAD).
        payload: Arbitrary JSON-serializable dict.  For file chunks the
                 ``data`` field must be a base64-encoded string.

    Returns:
        Full binary frame ready to send over the wire.
    """
    if not isinstance(cmd, bytes) or len(cmd) != 4:
        raise ProtocolError(f"cmd must be exactly 4 bytes, got {cmd!r}")

    payload_json = json.dumps(payload, ensure_ascii=False)
    payload_bytes = payload_json.encode('utf-8')

    if len(payload_bytes) > MAX_PAYLOAD:
        raise ProtocolError(
            f"Payload exceeds {MAX_PAYLOAD} bytes ({len(payload_bytes)})"
        )

    header = cmd + struct.pack('!I', len(payload_bytes))
    return header + payload_bytes


def unpack_frame(sock: socket.socket) -> tuple[bytes, dict]:
    """Read a single frame from *sock* and return ``(cmd, payload_dict)``.

    1. Reads 8-byte header: CMD(4) + LEN(4, big-endian uint32).
    2. Reads exactly LEN payload bytes.
    3. JSON-deserialises the payload.

    Raises:
        ConnectionClosedError: peer closed connection (recv returned b'').
        ProtocolError: frame is malformed or LEN > 100 MB.
        json.JSONDecodeError: payload is not valid JSON.
    """
    header = _recv_exact(sock, HEADER_SIZE)

    cmd = header[:4]
    payload_len = struct.unpack('!I', header[4:8])[0]

    if payload_len > MAX_PAYLOAD:
        raise ProtocolError(
            f"Declared payload length {payload_len} exceeds max {MAX_PAYLOAD}"
        )

    payload_bytes = _recv_exact(sock, payload_len)
    payload = json.loads(payload_bytes.decode('utf-8'))

    return cmd, payload


def send_frame(sock: socket.socket, cmd: bytes, payload: dict) -> None:
    """Convenience wrapper: pack *cmd* + *payload* and send via *sock*."""
    frame = pack_frame(cmd, payload)
    total = len(frame)
    sent = 0
    while sent < total:
        n = sock.send(frame[sent:])
        if n == 0:
            raise ConnectionClosedError("send() returned 0")
        sent += n


def recv_frame(sock: socket.socket) -> tuple[bytes, dict]:
    """Convenience wrapper: receive and unpack one frame from *sock*."""
    return unpack_frame(sock)

