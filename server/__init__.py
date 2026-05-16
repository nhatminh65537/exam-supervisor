"""
Server package — TCP socket server cho hệ thống phân công giám thị coi thi.

Kiến trúc: Layered Architecture (Handler → Service → Repository).

Thư mục:
- handlers/:   Tầng network — nhận bytes, parse frame, dispatch đến service
- services/:   Tầng business logic — thuần Python, không biết socket
- repository/: Tầng data access — toàn bộ SQL nằm ở đây
- models/:     Dataclass entities
- db/:         Schema SQL và file SQLite
"""
