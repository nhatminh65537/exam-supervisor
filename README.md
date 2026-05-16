# Exam Supervisor — Hệ thống Phân công Giám thị Coi thi

Hệ thống hỗ trợ phân công giám thị coi thi qua nhiều ca thi, đảm bảo các ràng buộc:
- Không lặp cặp đôi giám thị trong cùng phòng
- Không lặp giám thị coi cùng phòng qua các ca
- Phân công cán bộ giám sát hành lang không lặp dãy phòng và không lặp cặp đôi

## Cấu trúc

```
exam-supervisor/
├── shared/          # Code dùng chung (protocol)
├── server/          # TCP socket server (Python, SQLite)
├── client/          # TCP socket client (customtkinter UI)
├── requirements.txt
└── README.md
```

## Cài đặt

```bash
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

## Chạy

1. **Server**: `python -m server.app`
2. **Client**: `python -m client.app`

## Yêu cầu

- Python 3.11+
- customtkinter 5.2.2
- openpyxl 3.1.5
