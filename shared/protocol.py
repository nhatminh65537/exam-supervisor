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
# TODO: Implement in TASK-02
pass
