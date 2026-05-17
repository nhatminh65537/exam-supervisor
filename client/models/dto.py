"""
client/models/dto.py — Data Transfer Objects cho client.

Định nghĩa:
- UploadResult: ok, warnings, supervisors_added, supervisors_updated, rooms_added
- ProgressUpdate: pct, msg
- AssignResult: ok, session_id, phancong_result_id, giamsat_result_id, warnings, stats
"""

from dataclasses import dataclass, field


@dataclass
class UploadResult:
    """Kết quả upload file XLSX từ server.

    Attributes:
        ok: True nếu upload thành công.
        warnings: Danh sách cảnh báo (trùng Mã GV, parse date lỗi, ...).
        supervisors_added: Số cán bộ mới được thêm vào DB.
        supervisors_updated: Số cán bộ đã được cập nhật (upsert).
        rooms_added: Số phòng mới được thêm vào DB.
        error_message: Thông báo lỗi nếu upload thất bại.
    """
    ok: bool = False
    warnings: list = field(default_factory=list)
    supervisors_added: int = 0
    supervisors_updated: int = 0
    rooms_added: int = 0
    error_message: str = ''


@dataclass
class ProgressUpdate:
    """Cập nhật tiến độ từ server trong quá trình phân công.

    Attributes:
        pct: Phần trăm tiến độ (0-100).
        msg: Mô tả bước đang xử lý.
    """
    pct: int = 0
    msg: str = ''


@dataclass
class AssignResult:
    """Kết quả phân công giám thị từ server.

    Attributes:
        ok: True nếu phân công thành công.
        session_id: ID của session vừa được tạo trong DB.
        phancong_result_id: result_id cho file DANHSACHPHANCONG.xlsx.
        giamsat_result_id: result_id cho file DANHSACHGIAMSAT.xlsx.
        warnings: Danh sách cảnh báo (m > 5n, không đủ giám sát...).
        stats: Thống kê: rooms, supervisors_assigned, hallway_monitors.
        error_message: Thông báo lỗi nếu phân công thất bại.
    """
    ok: bool = False
    session_id: int = 0
    session_number: int = 0
    phancong_result_id: int = 0
    giamsat_result_id: int = 0
    warnings: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    error_message: str = ''

