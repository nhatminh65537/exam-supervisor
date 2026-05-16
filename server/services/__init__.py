"""
Server services package — Tầng business logic.

Các service xử lý logic nghiệp vụ thuần Python, không phụ thuộc vào socket:
- FileParser:     Parse XLSX đầu vào
- Feasibility:    Precheck tính khả thi
- AssignmentEngine: Thuật toán phân công phòng + hành lang
- ExcelGenerator:  Tạo file XLSX đầu ra
"""
