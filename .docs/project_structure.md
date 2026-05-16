# Cấu trúc dự án & Quyết định kỹ thuật
## Hệ thống Phân công Giám thị Coi thi

---

## 1. Quyết định kỹ thuật (Technical Decisions)

| Hạng mục | Quyết định | Lý do |
|---|---|---|
| **Ngôn ngữ** | Python 3.11+ | f-string exceptions, tomllib built-in |
| **UI framework** | `customtkinter 5.x` | Lightweight, modern look, zero Qt dependency |
| **Database** | SQLite 3 (via `sqlite3` stdlib) | Single-file, không cần cài, đủ cho bài toán |
| **Excel I/O** | `openpyxl` | Đọc/ghi xlsx thuần Python, hỗ trợ style/merge cell |
| **Transport** | TCP raw socket (`socket` stdlib) | Theo yêu cầu đề bài |
| **Concurrency (server)** | `threading` — 1 thread/client | Đơn giản, đủ cho số client nhỏ (lab) |
| **Config** | `config.ini` + `configparser` | Human-readable, không cần dep ngoài |
| **Logging** | `logging` stdlib, 2 handler: file + console | Trace được toàn bộ edge case |
| **Server port** | Default `9999`, configurable | |
| **Chunk size (upload)** | `65536` bytes (64 KB) | Cân bằng throughput / memory |
| **Max retry (thuật toán)** | `200` lần | 50 pure random + 100 guided + 50 relaxed |
| **Rows/page Excel** | `30` dòng dữ liệu/sheet | PHANCONG: 15 phòng (mỗi phòng 2 dòng); GIAMSAT: 30 cán bộ |
| **Encoding** | UTF-8 toàn bộ | Hỗ trợ tiếng Việt |
| **Server arch pattern** | **Layered Architecture** (Handler → Service → Repository) | MVC thuần không phù hợp socket server; Layered tách rõ network / logic / data |
| **Client arch pattern** | **MVC nhẹ** (View → Controller → Network) | View = CTk frames, Controller = event logic, Network = socket wrapper |

---

## 2. Cấu trúc thư mục

```
exam-supervisor/
│
├── client/
│   ├── app.py                    # Entry point client
│   ├── config.ini                # Host, port, các setting UI
│   │
│   ├── network/
│   │   ├── __init__.py
│   │   └── client_socket.py      # Wrapper TCP socket (connect/send/recv)
│   │                             # Import shared.protocol trực tiếp, không cần wrapper
│   │
│   ├── controllers/
│   │   ├── __init__.py
│   │   ├── upload_controller.py  # Logic chọn file, gọi upload, xử lý response
│   │   └── assign_controller.py  # Logic validate m/n, gọi assign, poll status
│   │
│   ├── views/
│   │   ├── __init__.py
│   │   ├── main_window.py        # CTkFrame root, quản lý chuyển màn hình
│   │   ├── upload_view.py        # Màn hình 1: chọn file XLSX, nút Upload
│   │   ├── assign_view.py        # Màn hình 2: nhập m, n, metadata, nút Assign
│   │   └── result_view.py        # Màn hình 3: hiển thị warnings, nút Download 2 file
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── dto.py                # Dataclass: UploadResult, AssignResult, ProgressUpdate
│   │
│   └── assets/
│       └── icon.png              # Icon cửa sổ (optional)
│
├── server/
│   ├── app.py                    # Entry point server (bind socket, accept loop)
│   ├── config.ini                # Port, DB path, max_retry, rows_per_page, ...
│   │                             # (server import shared.protocol trực tiếp)
│   │
│   ├── handlers/                 # Tầng network: nhận bytes → parse → gọi service
│   │   ├── __init__.py
│   │   ├── base_handler.py       # Abstract handler, send_response helper
│   │   ├── upload_handler.py     # Nhận file chunks, gọi FileParser service
│   │   ├── assign_handler.py     # Nhận {m,n,metadata}, gọi AssignmentEngine, gửi PROG
│   │   ├── download_handler.py   # Trả file Excel binary theo result_id
│   │   └── status_handler.py     # Query trạng thái task
│   │
│   ├── services/                 # Tầng business logic: thuần Python, không biết socket
│   │   ├── __init__.py
│   │   ├── file_parser.py        # Parse XLSX 2 sheet, validate, normalize, trả ParseResult
│   │   ├── assignment_engine.py  # Thuật toán phân công phòng + hành lang
│   │   ├── excel_generator.py    # Tạo DANHSACHPHANCONG.xlsx và DANHSACHGIAMSAT.xlsx
│   │   └── feasibility.py        # Precheck infeasibility, tính giới hạn ca tối đa
│   │
│   ├── repository/               # Tầng data access: toàn bộ SQL nằm ở đây
│   │   ├── __init__.py
│   │   ├── db.py                 # init_db(), get_connection(), migration runner
│   │   ├── supervisor_repo.py    # upsert, get_by_id, get_many, count
│   │   ├── room_repo.py          # upsert, get_by_id, get_many, count
│   │   ├── session_repo.py       # create_session, update_status, get_by_id
│   │   ├── assignment_repo.py    # insert room_assignments, supervisor_room_history, pairs
│   │   ├── hallway_repo.py       # insert hallway_assignments, hallway_room_history, pairs
│   │   └── result_repo.py        # lưu / lấy file Excel binary (result_files)
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── entities.py           # Dataclass: Supervisor, Room, Session, Assignment, ...
│   │
│   └── db/
│       ├── schema.sql            # CREATE TABLE toàn bộ (chạy lần đầu)
│       └── exam_supervisor.db    # SQLite file (auto-generated, gitignore)
│
├── shared/                       # Code dùng chung client & server
│   ├── __init__.py
│   └── protocol.py               # Frame format (import trực tiếp từ cả client và server)
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 3. Mô tả chi tiết từng file

### 3.1 `shared/protocol.py`
```
Định nghĩa:
- CMD constants: UPLD, ASGN, DWLD, STAT, RSET
- pack_frame(cmd, payload_bytes) → bytes
- unpack_frame(conn) → (cmd, payload_bytes)   # đọc đúng LEN bytes từ socket
- Response code constants: OK, WARN, ERR_FORMAT, ERR_PARAM, ERR_INFEASIBLE, ERR_SERVER
```

---

### 3.2 `server/app.py`
```
- Đọc config.ini (port, db_path)
- Gọi db.init_db() nếu DB chưa tồn tại
- Tạo socket, bind, listen
- Loop: accept() → threading.Thread(target=handle_client, args=(conn,))
- handle_client(): đọc frame → dispatch đến đúng handler theo CMD
```

---

### 3.3 `server/handlers/upload_handler.py`
```
Input:  stream của CHUNK frames + END frame
Logic:
  1. Nhận toàn bộ chunks vào buffer
  2. Verify checksum (MD5)
  3. Gọi FileParser.parse(buffer)
  4. Gọi supervisor_repo.upsert_many() + room_repo.upsert_many()
  5. Ghi upload_log
Output: JSON {ok, warnings[], supervisors_added, supervisors_updated, rooms_added}
```

---

### 3.4 `server/services/file_parser.py`
```
Input:  bytes (xlsx file)
Logic:
  1. openpyxl.load_workbook(BytesIO(data))
  2. validate_sheets() — tên sheet case-insensitive
  3. normalize_headers() — strip, lowercase, collapse spaces
  4. parse_sheet_canbo() → list[Supervisor]
       - map: TT/STT, Mã GV, Họ Tên, Ngày sinh, Đơn vị công tác
       - deduplicate by ma_gv
       - parse_date() với multi-format fallback
  5. parse_sheet_phongthi() → list[Room]
       - map: STT/TT, Phòng thi, Ghi chú
       - deduplicate by ma_phong
Output: ParseResult(supervisors, rooms, warnings[])
```

---

### 3.5 `server/services/assignment_engine.py`
```
Input:  m, n, session_id, db_connection
Logic:
  Phase 0 — Validate & precheck
    - EC-P0: m > 5*n → thêm warning, tiếp tục
    - EC-P1: m < 2*n → raise ParamError
    - feasibility.precheck() → raise InfeasibleError nếu không thể
  Phase 1 — assign_rooms()
    - Lấy 2*n supervisor từ DB (theo thứ tự insert)
    - Lấy n rooms từ DB
    - Fisher-Yates shuffle
    - validate_assignment() với C1, C2 check qua repo
    - Nếu fail → guided_assign() (greedy room-by-room)
    - Nếu vẫn fail → retry với relaxed mode
  Phase 2 — assign_hallway()
    - s = m - 2*n giám sát còn lại
    - Phân bổ s người vào n dãy phòng (base + extra)
    - validate C4, C5 check qua repo
    - repair nếu cần
  Phase 3 — persist
    - assignment_repo.insert_all()
    - hallway_repo.insert_all()
Output: AssignmentResult(room_assignments, hallway_assignments, warnings[])
```

---

### 3.6 `server/services/excel_generator.py`
```
Input:  AssignmentResult, metadata dict, session_id
Logic:
  write_header_block(ws, metadata, title)  ← dùng chung 2 file
  generate_phancong_xlsx() → Workbook
    - Mỗi 30 dòng = 1 sheet "Trang N"
    - Cols: STT | Mã GV | Họ tên | GT1(X) | GT2(X) | Phòng thi
  generate_giamsat_xlsx() → Workbook
    - Cùng header block, tiêu đề khác
    - Cols: STT | Mã GV | Họ tên | Phòng được giám sát
  Lưu cả 2 vào result_repo dưới dạng bytes
Output: (phancong_bytes, giamsat_bytes)
```

---

### 3.7 `server/services/feasibility.py`
```
precheck(supervisors, rooms, db):
  - Đếm rooms_done per supervisor → nếu có người = n → Infeasible
  - Tính pairs_used vs pairs_possible = C(2n, 2) → nếu used >= possible → Infeasible
  - Trả về FeasibilityResult(ok, reason)

max_sessions(m, n):
  - Lý thuyết: floor(C(2n,2) / n) = 2n - 1 ca tối đa về pair
  - Và n ca tối đa về room (mỗi người coi tối đa n phòng khác nhau)
  - Trả về min của 2
```

---

### 3.8 `server/repository/db.py`
```
init_db(db_path):
  - Kiểm tra file tồn tại chưa
  - Nếu chưa: đọc db/schema.sql, execute, commit
  - PRAGMA foreign_keys = ON
  - PRAGMA journal_mode = WAL

get_connection(db_path) → sqlite3.Connection
  - Thread-local connection (mỗi thread handler có 1 conn riêng)
```

---

### 3.9 Client: `client/views/main_window.py`
```
CTk root window
- Title, icon, fixed size (800x600)
- Frame container: swap giữa upload_view / assign_view / result_view
- Status bar ở dưới: hiển thị server connection status
- Menu bar (optional): File > Kết nối server, Thoát
```

---

### 3.10 Client: `client/views/upload_view.py`
```
Widgets:
  - Label "Chọn file danh sách (.xlsx)"
  - Entry (read-only) hiển thị đường dẫn file
  - Button "Chọn file" → CTkFileDialog, filter *.xlsx
  - Frame preview (optional): hiển thị 5 dòng đầu mỗi sheet bằng CTkScrollableFrame
  - Button "Upload lên Server"
  - CTkProgressBar (0→100 khi upload chunked)
  - Label trạng thái / warnings (màu vàng)
  - Button "Tiếp theo →" (enabled sau upload OK)
```

---

### 3.11 Client: `client/views/assign_view.py`
```
Widgets:
  - CTkEntry: m (số cán bộ), n (số phòng)
  - CTkEntry: Tên đơn vị, Tên phân viện
  - CTkEntry: session_label (vd "Học kỳ I 2023-2024")
  - Label warning nếu m > 5*n (màu cam, hiện realtime khi nhập)
  - Button "Tạo danh sách phân công"
  - CTkProgressBar (0→100 nhận PROG updates từ server)
  - Label tiến trình (ví dụ "Đang phân công phòng... 50%")
  - Button "← Quay lại"
```

---

### 3.12 Client: `client/views/result_view.py`
```
Widgets:
  - Label "Phân công hoàn tất ✓" (xanh) hoặc "Cảnh báo" (cam)
  - CTkScrollableFrame: danh sách warnings (nếu có)
  - Frame thống kê: số phòng, số giám thị, số giám sát, số ca đã tạo
  - Button "Tải DANHSACHPHANCONG.xlsx" → gọi DWLD, mở CTkSaveDialog
  - Button "Tải DANHSACHGIAMSAT.xlsx" → tương tự
  - Button "Tạo ca mới →" → quay về assign_view
  - Button "Upload danh sách mới →" → quay về upload_view
```

---

### 3.13 Client: `client/network/client_socket.py`
```
class ExamClient:
  connect(host, port)
  disconnect()
  upload_file(filepath, on_progress_cb)
    → gửi UPLD header, chia chunks 64KB, gửi END
    → nhận RESULT → trả UploadResult
  assign(m, n, metadata, on_progress_cb)
    → gửi ASGN
    → loop nhận PROG frames → gọi callback
    → nhận DONE → trả AssignResult
  download(result_id, file_type) → bytes
  is_connected() → bool
```

---

### 3.14 `server/db/schema.sql`
```
Chứa toàn bộ CREATE TABLE IF NOT EXISTS cho:
supervisors, rooms, sessions,
room_assignments, supervisor_room_history, assignment_pairs,
hallway_assignments, hallway_room_history, hallway_pairs,
upload_logs, result_files
+ tất cả CREATE INDEX
+ PRAGMA statements
```

---

## 4. Flow dữ liệu tổng thể

```
[Client chọn file]
       │  upload_controller.py gọi ExamClient.upload_file()
       ▼
[client_socket.py] ─── UPLD chunks ──► [upload_handler.py]
                                               │
                                        file_parser.py
                                               │
                                        supervisor_repo + room_repo
                                               │
                   ◄─── RESULT {ok, warnings} ─┘

[Client nhập m, n, metadata]
       │  assign_controller.py validate UI → gọi ExamClient.assign()
       ▼
[client_socket.py] ─── ASGN ──────────► [assign_handler.py]
                                               │
                   ◄─── PROG 10% ─────────────│ feasibility.precheck()
                   ◄─── PROG 50% ─────────────│ assignment_engine.assign_rooms()
                   ◄─── PROG 80% ─────────────│ assignment_engine.assign_hallway()
                   ◄─── PROG 95% ─────────────│ excel_generator.generate()
                   ◄─── DONE {result_id} ──────┘ result_repo.save()

[Client click Download]
       │
[client_socket.py] ─── DWLD {result_id, type} ─► [download_handler.py]
                   ◄─── file bytes ──────────────  result_repo.get()
```

---

## 5. `requirements.txt`

```
customtkinter==5.2.2
openpyxl==3.1.5
```

> Tất cả thứ khác (`socket`, `sqlite3`, `threading`, `configparser`, `logging`,
> `hashlib`, `io`, `json`) đều là **Python stdlib** — không cần cài thêm.

---

## 6. `config.ini` mẫu (dùng chung cấu trúc, khác giá trị)

### `server/config.ini`
```ini
[server]
host = 0.0.0.0
port = 9999
db_path = db/exam_supervisor.db

[algorithm]
max_retry = 200
rows_per_page = 30
max_hallway_ratio = 5        ; EC-P0: m > max_hallway_ratio * n → warn

[logging]
level = DEBUG
file = server.log
```

### `client/config.ini`
```ini
[server]
host = 127.0.0.1
port = 9999

[ui]
window_width = 900
window_height = 650
theme = dark              ; dark | light
color_theme = blue        ; blue | green | dark-blue

[transfer]
chunk_size = 65536
```

---

## 7. `.gitignore`

```
__pycache__/
*.pyc
*.db
*.log
client/assets/*.png   ; icon nếu không commit
server/db/*.db
```