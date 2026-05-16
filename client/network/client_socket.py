"""
client/network/client_socket.py — TCP socket wrapper cho client.

class ExamClient:
    connect(host, port) → bool
    disconnect()
    upload_file(filepath, on_progress_cb) → UploadResult
    assign(m, n, metadata, on_progress_cb) → AssignResult
    download(result_id, file_type) → bytes
    is_connected() → bool

Import trực tiếp from shared.protocol, không cần wrapper trung gian.
"""
# TODO: Implement in TASK-13
pass
