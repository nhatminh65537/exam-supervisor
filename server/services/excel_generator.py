"""
server/services/excel_generator.py — Tạo file Excel kết quả phân công.

Input:  AssignmentResult, metadata dict, session_id
Output: (phancong_bytes, giamsat_bytes) — 2 file XLSX dạng bytes

Tạo 2 file:
- DANHSACHPHANCONG.xlsx: 30 dòng/trang, cols: STT|Mã GV|Họ tên|GT1(X)|GT2(X)|Phòng thi
- DANHSACHGIAMSAT.xlsx:  30 dòng/trang, cols: STT|Mã GV|Họ tên|Phòng được giám sát

Cả 2 file có header block giống nhau: tên đơn vị, quốc hiệu, tiêu đề, session_label.
"""
# TODO: Implement in TASK-09
pass
