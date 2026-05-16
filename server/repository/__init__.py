"""
Server repository package — Tầng data access.

Toàn bộ SQL được tập trung tại đây. Mỗi repo phụ trách một bảng:
- db.py:              init_db, get_connection
- supervisor_repo.py: CRUD bảng supervisors
- room_repo.py:       CRUD bảng rooms
- session_repo.py:    CRUD bảng sessions
- assignment_repo.py: Lưu kết quả phân công phòng
- hallway_repo.py:    Lưu kết quả phân công hành lang
- result_repo.py:     Lưu/truy xuất file Excel output
"""
