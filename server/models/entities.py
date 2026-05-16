"""
server/models/entities.py — Dataclass entities cho server.

Định nghĩa toàn bộ dataclass dùng xuyên suốt các tầng của server:
- Supervisor: thông tin cán bộ coi thi
- Room: thông tin phòng thi
- RoomAssignment: kết quả phân công 2 giám thị vào 1 phòng
- HallwayAssignment: kết quả phân công giám sát hành lang
- ParseResult: kết quả parse file XLSX đầu vào
- AssignmentResult: kết quả phân công 1 ca thi
- FeasibilityResult: kết quả kiểm tra tính khả thi
- SessionMeta: metadata ca thi từ client gửi lên

Custom exceptions:
- ParamError: tham số không hợp lệ
- InfeasibleError: bài toán không khả thi
- ParseError: lỗi parse file đầu vào
- RetryExhaustedError: hết số lần retry mà chưa tìm được solution
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


# ============================================================
# Entity Dataclasses
# ============================================================

@dataclass
class Supervisor:
    """Cán bộ coi thi.

    Attributes:
        ma_gv: Mã giáo viên — natural key, VD "105150103".
        ho_ten: Họ tên đầy đủ.
        ngay_sinh: Ngày sinh (có thể None nếu parse thất bại — EC-U6).
        don_vi: Đơn vị công tác (đã normalize whitespace).
        db_id: ID trong DB, được set sau khi upsert.
    """
    ma_gv: str
    ho_ten: str
    ngay_sinh: Optional[date] = None
    don_vi: Optional[str] = None
    db_id: Optional[int] = None


@dataclass
class Room:
    """Phòng thi.

    Attributes:
        ma_phong: Mã phòng, VD "128", "129".
        ghi_chu: Ghi chú / địa điểm (VD "Đà Nẵng").
        db_id: ID trong DB, được set sau khi upsert.
    """
    ma_phong: str
    ghi_chu: Optional[str] = None
    db_id: Optional[int] = None


@dataclass
class RoomAssignment:
    """Kết quả phân công 2 giám thị vào 1 phòng thi.

    Attributes:
        room: Phòng thi được phân công.
        supervisor1: Giám thị 1 (GT1).
        supervisor2: Giám thị 2 (GT2).
    """
    room: Room
    supervisor1: Supervisor
    supervisor2: Supervisor


@dataclass
class HallwayAssignment:
    """Kết quả phân công giám sát hành lang cho 1 cán bộ.

    Attributes:
        supervisor: Cán bộ được phân công giám sát.
        rooms: Danh sách phòng mà cán bộ này giám sát.
        display_label: Nhãn hiển thị, VD "Từ 128 đến 131" hoặc "128, 130, 132".
    """
    supervisor: Supervisor
    rooms: list[Room] = field(default_factory=list)
    display_label: str = ""


# ============================================================
# Result Dataclasses
# ============================================================

@dataclass
class ParseResult:
    """Kết quả parse file XLSX đầu vào.

    Attributes:
        supervisors: Danh sách cán bộ coi thi đã parse.
        rooms: Danh sách phòng thi đã parse.
        warnings: Danh sách cảnh báo trong quá trình parse.
        ok: True nếu parse thành công (không có lỗi nghiêm trọng).
    """
    supervisors: list[Supervisor] = field(default_factory=list)
    rooms: list[Room] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ok: bool = True


@dataclass
class AssignmentResult:
    """Kết quả phân công cho 1 ca thi.

    Attributes:
        session_id: ID của session trong DB.
        room_assignments: Danh sách phân công giám thị phòng.
        hallway_assignments: Danh sách phân công giám sát hành lang.
        warnings: Danh sách cảnh báo phát sinh trong quá trình phân công.
    """
    session_id: int
    room_assignments: list[RoomAssignment] = field(default_factory=list)
    hallway_assignments: list[HallwayAssignment] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class FeasibilityResult:
    """Kết quả kiểm tra tính khả thi của bài toán phân công.

    Attributes:
        ok: True nếu bài toán khả thi.
        reason: Lý do nếu không khả thi.
        max_sessions_remaining: Số ca tối đa còn có thể phân công được.
    """
    ok: bool
    reason: Optional[str] = None
    max_sessions_remaining: Optional[int] = None


# ============================================================
# Session Metadata
# ============================================================

@dataclass
class SessionMeta:
    """Metadata từ client gửi lên cùng lệnh ASSIGN.

    Đã đơn giản hoá: bỏ exam_date/shift/ca. session_number do server tự đánh.

    Attributes:
        m: Tổng số cán bộ coi thi.
        n: Tổng số phòng thi.
        session_label: Nhãn ca thi, VD "Học kỳ I 2023-2024".
        institution_name: Tên cơ sở đào tạo.
        institution_unit: Đơn vị trực thuộc.
    """
    m: int
    n: int
    session_label: str = ''
    institution_name: str = ''
    institution_unit: str = ''

    @classmethod
    def from_dict(cls, d: dict) -> 'SessionMeta':
        """Tạo SessionMeta từ dict (VD payload từ client).

        m và n được parse thành int từ dict values.
        """
        return cls(
            m=int(d['m']),
            n=int(d['n']),
            session_label=d.get('session_label', ''),
            institution_name=d.get('institution_name', ''),
            institution_unit=d.get('institution_unit', ''),
        )


# ============================================================
# Custom Exceptions
# ============================================================

class ParamError(ValueError):
    """Tham số đầu vào không hợp lệ (VD m < 2*n)."""
    pass


class InfeasibleError(RuntimeError):
    """Bài toán phân công không khả thi với dữ liệu hiện tại."""
    pass


class ParseError(ValueError):
    """Lỗi parse file đầu vào (VD sai định dạng, thiếu sheet)."""
    pass


class RetryExhaustedError(RuntimeError):
    """Đã hết số lần retry mà chưa tìm được solution hợp lệ."""
    pass

