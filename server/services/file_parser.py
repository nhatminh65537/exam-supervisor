"""
server/services/file_parser.py — Parse file XLSX danh sách cán bộ & phòng thi.

Input:  bytes (nội dung file .xlsx)
Output: ParseResult(supervisors: list[Supervisor], rooms: list[Room], warnings: list[str])

Xử lý:
- openpyxl load từ BytesIO
- Validate sheet names (case-insensitive)
- Normalize headers: strip, lowercase, collapse whitespace
- Parse sheet CANBOCOITHI → list Supervisor (map: TT, Mã GV, Họ Tên, Ngày sinh, Đơn vị)
- Parse sheet PHONGTHI → list Room (map: STT, Phòng thi, Ghi chú)
- Deduplicate + upsert logic
- Multi-format date parsing
"""
# TODO: Implement in TASK-05
pass
