# TASKS — Vibe Coding Sessions
## Hệ thống Phân công Giám thị Coi thi

> **Cách dùng file này**: Mỗi TASK = 1 session với Agent.  
> Đầu mỗi session, paste phần **"Context cho agent"** + nội dung các file thiết kế liên quan vào chat.  
> Kết thúc session, verify **"Definition of Done"** trước khi sang task tiếp.

---

## Tổng quan các Tasks

| Task | Tên | Layer | Phụ thuộc |
|---|---|---|---|
| TASK-01 | Project scaffold | Setup | — |
| TASK-02 | Shared protocol | Shared | TASK-01 |
| TASK-03 | Server DB schema + Repositories | Server/Data | TASK-01 |
| TASK-04 | Server Entity models + DTOs | Server/Model | TASK-01 |
| TASK-05 | Server FileParser service | Server/Service | TASK-03, TASK-04 |
| TASK-06 | Server Feasibility checker | Server/Service | TASK-03, TASK-04 |
| TASK-07 | Server AssignmentEngine — Room | Server/Service | TASK-06 |
| TASK-08 | Server AssignmentEngine — Hallway + Persist | Server/Service | TASK-07 |
| TASK-09 | Server ExcelGenerator | Server/Service | TASK-04 |
| TASK-10 | Server Handlers (Upload + Status) | Server/Handler | TASK-05, TASK-02 |
| TASK-11 | Server Handlers (Assign + Download) | Server/Handler | TASK-07, TASK-08, TASK-09 |
| TASK-12 | Server app.py — socket loop | Server/App | TASK-10, TASK-11 |
| TASK-13 | Client network layer | Client/Network | TASK-02 |
| TASK-14 | Client main window + navigation | Client/View | TASK-01 |
| TASK-15 | Client Upload view + controller | Client/View | TASK-13, TASK-14 |
| TASK-16 | Client Assign view + controller | Client/View | TASK-13, TASK-14 |
| TASK-17 | Client Result view + controller | Client/View | TASK-13, TASK-14 |
| TASK-18 | Integration + edge case testing | QA | tất cả |

---

---

## TASK-01 — Project Scaffold

### Mục tiêu
Tạo toàn bộ skeleton thư mục, file `__init__.py`, `config.ini`, `requirements.txt`, `.gitignore`, và venv sẵn sàng chạy.

### Context cho agent
```
Tôi đang xây dựng hệ thống phân công giám thị coi thi gồm 2 thành phần:
- server/: TCP socket server, Python 3.11+, SQLite, openpyxl
- client/: TCP socket client, customtkinter UI

Nhiệm vụ của bạn trong session này: tạo toàn bộ cấu trúc thư mục và file khung
theo đúng project_structure.md tôi cung cấp. Chưa implement logic, chỉ tạo file
với docstring mô tả và pass/... placeholder.
```

### Files cần tạo

```
exam-supervisor/
├── shared/__init__.py
├── shared/protocol.py              # placeholder
├── server/__init__.py
├── server/app.py                   # placeholder
├── server/config.ini
├── server/handlers/__init__.py
├── server/handlers/base_handler.py
├── server/handlers/upload_handler.py
├── server/handlers/assign_handler.py
├── server/handlers/download_handler.py
├── server/handlers/status_handler.py
├── server/services/__init__.py
├── server/services/file_parser.py
├── server/services/assignment_engine.py
├── server/services/excel_generator.py
├── server/services/feasibility.py
├── server/repository/__init__.py
├── server/repository/db.py
├── server/repository/supervisor_repo.py
├── server/repository/room_repo.py
├── server/repository/session_repo.py
├── server/repository/assignment_repo.py
├── server/repository/hallway_repo.py
├── server/repository/result_repo.py
├── server/models/__init__.py
├── server/models/entities.py
├── server/db/schema.sql            # placeholder (chỉ comment)
├── client/__init__.py
├── client/app.py                   # placeholder
├── client/config.ini
├── client/network/__init__.py
├── client/network/client_socket.py
├── client/controllers/__init__.py
├── client/controllers/upload_controller.py
├── client/controllers/assign_controller.py
├── client/views/__init__.py
├── client/views/main_window.py
├── client/views/upload_view.py
├── client/views/assign_view.py
├── client/views/result_view.py
├── client/models/__init__.py
├── client/models/dto.py
├── client/assets/.gitkeep
├── requirements.txt
├── .gitignore
└── README.md
```

### Yêu cầu chi tiết
- Mỗi `.py` có module-level docstring mô tả ngắn gọn nhiệm vụ của file đó.
- `requirements.txt`:
  ```
  customtkinter==5.2.2
  openpyxl==3.1.5
  ```
- `server/config.ini` và `client/config.ini` theo đúng mẫu trong `project_structure.md`.
- `.gitignore` theo mẫu trong `project_structure.md`, thêm `*.db`, `*.log`.
- `server/db/` tạo folder, `schema.sql` chứa comment TODO.
- Cả client và server **import trực tiếp** `from shared.protocol import ...` — không tạo wrapper trung gian.

### Definition of Done
- [ ] `find exam-supervisor -name "*.py" | wc -l` ≥ 30 file
- [ ] `python -c "import server; import client"` không lỗi import (chỉ kiểm tra `__init__`)
- [ ] Cả 2 `config.ini` đọc được bằng `configparser` không lỗi

---

---

## TASK-02 — Shared Protocol

### Mục tiêu
Implement `shared/protocol.py`: binary frame format, pack/unpack, constants. Đây là nền tảng cho toàn bộ communication.

### Context cho agent
```
Tôi đang build TCP socket system cho phần mềm phân công giám thị.
Nhiệm vụ session này: implement shared/protocol.py — định nghĩa binary frame
format và các hàm đóng/mở frame dùng chung cho cả client và server.

Frame format: CMD(4 bytes ASCII) | LEN(4 bytes big-endian uint32) | PAYLOAD(LEN bytes)

Tôi cần:
1. Constants cho CMD và response codes
2. pack_frame(cmd, payload_dict) → bytes  (payload là JSON)
3. unpack_frame(sock) → (cmd, payload_dict)  (đọc đúng LEN bytes từ socket)
4. send_frame(sock, cmd, payload_dict)
5. recv_frame(sock) → (cmd, payload_dict)
6. Xử lý connection closed / timeout gracefully
```

### Files cần implement
- `shared/protocol.py` — full implementation

### Yêu cầu chi tiết

```python
# Constants
CMD_UPLOAD   = b'UPLD'
CMD_ASSIGN   = b'ASGN'
CMD_DOWNLOAD = b'DWLD'
CMD_STATUS   = b'STAT'
CMD_RESET    = b'RSET'
CMD_PROGRESS = b'PROG'   # server → client progress update
CMD_CHUNK    = b'CHNK'   # client → server file chunk
CMD_END      = b'ENDF'   # client → server end of file

RC_OK             = 'OK'
RC_WARN           = 'WARN'
RC_ERR_FORMAT     = 'ERR_FORMAT'
RC_ERR_PARAM      = 'ERR_PARAM'
RC_ERR_INFEASIBLE = 'ERR_INFEASIBLE'
RC_ERR_SERVER     = 'ERR_SERVER'
```

- `pack_frame(cmd: bytes, payload: dict) → bytes`:
  JSON serialize payload → UTF-8 encode → prepend CMD + LEN
- `unpack_frame(sock) → tuple[bytes, dict]`:
  Đọc 8 bytes header trước, parse CMD + LEN, rồi đọc đúng LEN bytes payload
  Raise `ConnectionClosedError` nếu recv trả về b''
  Raise `ProtocolError` nếu LEN > 100MB (guard against malicious input)
- `send_frame` / `recv_frame`: wrapper tiện dụng
- Custom exceptions: `ConnectionClosedError(Exception)`, `ProtocolError(Exception)`
- File chunks dùng cách khác: payload có field `data` là base64-encoded bytes
  (vì payload là JSON, không thể embed raw binary trực tiếp)

### Test thủ công
```python
# test_protocol.py (tạo tạm, xóa sau)
import socket, threading
from shared.protocol import *

def server():
    s = socket.socket()
    s.bind(('localhost', 19999))
    s.listen(1)
    conn, _ = s.accept()
    cmd, payload = recv_frame(conn)
    assert cmd == CMD_UPLOAD
    assert payload['filename'] == 'test.xlsx'
    send_frame(conn, CMD_PROGRESS, {'pct': 50, 'msg': 'halfway'})
    conn.close(); s.close()

t = threading.Thread(target=server, daemon=True)
t.start()
import time; time.sleep(0.1)
c = socket.socket()
c.connect(('localhost', 19999))
send_frame(c, CMD_UPLOAD, {'filename': 'test.xlsx', 'filesize': 1024})
cmd, payload = recv_frame(c)
assert cmd == CMD_PROGRESS
assert payload['pct'] == 50
print("Protocol OK")
c.close()
```

### Definition of Done
- [ ] Test thủ công trên chạy không lỗi và in "Protocol OK"
- [ ] `ConnectionClosedError` được raise đúng khi socket đóng giữa chừng
- [ ] `pack_frame` → `unpack_frame` là inverse của nhau (roundtrip test)

---

---

## TASK-03 — Server DB Schema + Repositories

### Mục tiêu
Viết `schema.sql` đầy đủ và implement toàn bộ repository layer. Đây là tầng data access duy nhất — mọi SQL chỉ nằm ở đây.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement tầng repository (data access layer) hoàn chỉnh.

Tôi cung cấp database_schema.md với đầy đủ CREATE TABLE, INDEX, và các query
quan trọng. Bạn cần:
1. Viết server/db/schema.sql
2. Implement server/repository/db.py (init, connection)
3. Implement tất cả 6 repo files

Lưu ý: dùng sqlite3 stdlib, thread-local connection pattern.
```

### Files cần implement
- `server/db/schema.sql`
- `server/repository/db.py`
- `server/repository/supervisor_repo.py`
- `server/repository/room_repo.py`
- `server/repository/session_repo.py`
- `server/repository/assignment_repo.py`
- `server/repository/hallway_repo.py`
- `server/repository/result_repo.py`

### Yêu cầu chi tiết

**`db.py`**:
```python
import sqlite3, threading
_local = threading.local()

def init_db(db_path: str): ...   # đọc schema.sql, executescript, commit
def get_conn(db_path: str) -> sqlite3.Connection:
    # thread-local: nếu chưa có conn cho thread này thì tạo mới
    # PRAGMA foreign_keys = ON
    # PRAGMA journal_mode = WAL
    # row_factory = sqlite3.Row
    ...
```

**`supervisor_repo.py`** — public API:
```python
def upsert(conn, supervisor: dict) -> str:  # 'inserted' | 'updated'
def upsert_many(conn, supervisors: list[dict]) -> dict:  # {inserted, updated}
def get_by_id(conn, supervisor_id: int) -> dict | None
def get_by_ma_gv(conn, ma_gv: str) -> dict | None
def get_many(conn, limit: int) -> list[dict]
def count(conn) -> int
def has_room_history(conn, supervisor_id: int, room_id: int) -> bool
def has_pair_history(conn, sup_a_id: int, sup_b_id: int) -> bool
    # normalize: luôn dùng min/max để canonical ordering
def count_room_history(conn, supervisor_id: int) -> int
def count_pairs_used(conn) -> int
```

**`room_repo.py`**:
```python
def upsert(conn, room: dict) -> str
def upsert_many(conn, rooms: list[dict]) -> dict
def get_by_id(conn, room_id: int) -> dict | None
def get_by_ma_phong(conn, ma_phong: str) -> dict | None
def get_many(conn, limit: int) -> list[dict]
def count(conn) -> int
def has_hallway_history(conn, supervisor_id: int, room_id: int) -> bool
```

**`session_repo.py`**:
```python
def create(conn, data: dict) -> int  # returns session_id
def update_status(conn, session_id: int, status: str, warnings: list)
def get_by_id(conn, session_id: int) -> dict | None
def get_latest(conn) -> dict | None
def count_done(conn) -> int
```

**`assignment_repo.py`**:
```python
def insert_room_assignment(conn, session_id, room_id, sup1_id, sup2_id)
def insert_room_history(conn, supervisor_id, room_id, session_id)
def insert_pair(conn, sup_a_id, sup_b_id, session_id, room_id)
def insert_all(conn, session_id: int, assignments: list[dict])
    # assignments = [{'room_id', 'sup1_id', 'sup2_id'}, ...]
    # gọi 3 hàm trên trong transaction
def get_by_session(conn, session_id: int) -> list[dict]
```

**`hallway_repo.py`**:
```python
def insert_hallway_assignment(conn, session_id, supervisor_id,
                              room_ids_json, display_label)
    # room_ids_json: JSON string list các room_id (1 phần tử ở mode B,
    #                nhiều phần tử ở mode A)
def insert_hallway_history(conn, supervisor_id, room_id, session_id)
def insert_hallway_pair(conn, sup_a_id, sup_b_id, session_id)
def insert_all(conn, session_id: int, hallway_assignments: list[dict])
def get_by_session(conn, session_id: int) -> list[dict]
```

**`result_repo.py`**:
```python
def save(conn, session_id: int, file_type: str,
         filename: str, file_data: bytes) -> int  # returns result_id
def get(conn, result_id: int) -> dict | None  # {'file_data', 'filename', ...}
def get_by_session(conn, session_id: int, file_type: str) -> dict | None
```

### Test thủ công
```python
# test_repo.py
import tempfile, os
from server.repository.db import init_db, get_conn
from server.repository import supervisor_repo, room_repo

with tempfile.TemporaryDirectory() as tmp:
    db_path = os.path.join(tmp, 'test.db')
    init_db(db_path)
    conn = get_conn(db_path)

    r = supervisor_repo.upsert(conn, {
        'ma_gv': '105150103', 'ho_ten': 'Võ Năm',
        'ngay_sinh': '1997-06-10', 'don_vi': 'ĐHBK'
    })
    assert r == 'inserted'
    r2 = supervisor_repo.upsert(conn, {
        'ma_gv': '105150103', 'ho_ten': 'Võ Năm Updated',
        'ngay_sinh': '1997-06-10', 'don_vi': 'ĐHBK'
    })
    assert r2 == 'updated'
    assert supervisor_repo.count(conn) == 1
    s = supervisor_repo.get_by_ma_gv(conn, '105150103')
    assert s['ho_ten'] == 'Võ Năm Updated'
    print("Repo OK")
```

### Definition of Done
- [ ] Test thủ công chạy không lỗi
- [ ] `has_pair_history` luôn canonical: `(3, 5)` và `(5, 3)` trả cùng kết quả
- [ ] Transaction trong `insert_all` rollback nếu có lỗi giữa chừng
- [ ] `init_db` idempotent: gọi 2 lần không lỗi (dùng `CREATE TABLE IF NOT EXISTS`)

---

---

## TASK-04 — Server Entity Models + DTOs

### Mục tiêu
Implement `server/models/entities.py` — các dataclass cho toàn bộ hệ thống. Đây là "ngôn ngữ chung" giữa các tầng.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: định nghĩa toàn bộ dataclass (Python 3.11+ @dataclass)
dùng trong server. Không có business logic — chỉ data structures + validation nhẹ.
```

### Files cần implement
- `server/models/entities.py`

### Yêu cầu chi tiết

```python
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

@dataclass
class Supervisor:
    ma_gv: str           # "105150103"
    ho_ten: str
    ngay_sinh: Optional[date] = None
    don_vi: Optional[str] = None
    db_id: Optional[int] = None   # set sau khi upsert vào DB

@dataclass
class Room:
    ma_phong: str        # "128", "129"
    ghi_chu: Optional[str] = None
    db_id: Optional[int] = None

@dataclass
class RoomAssignment:
    room: Room
    supervisor1: Supervisor   # GT1
    supervisor2: Supervisor   # GT2

@dataclass
class HallwayAssignment:
    supervisor: Supervisor
    rooms: list[Room]         # danh sách phòng giám sát
    display_label: str        # "Từ 128 đến 131" hoặc "128, 130, 132"

@dataclass
class ParseResult:
    supervisors: list[Supervisor] = field(default_factory=list)
    rooms: list[Room] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ok: bool = True

@dataclass
class AssignmentResult:
    session_id: int
    room_assignments: list[RoomAssignment] = field(default_factory=list)
    hallway_assignments: list[HallwayAssignment] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

@dataclass
class FeasibilityResult:
    ok: bool
    reason: Optional[str] = None
    max_sessions_remaining: Optional[int] = None

@dataclass
class SessionMeta:
    """Metadata từ client gửi lên cùng lệnh ASSIGN.
    Đã đơn giản hoá: bỏ exam_date/shift/ca. session_number do server tự đánh.
    """
    m: int
    n: int
    session_label: str = ''        # vd "Học kỳ I 2023-2024"
    institution_name: str = ''     # vd "Học viện Thanh Thiếu Niên Việt Nam"
    institution_unit: str = ''     # vd "Phân viện Miền Nam"

    @classmethod
    def from_dict(cls, d: dict) -> 'SessionMeta':
        return cls(
            m=int(d['m']),
            n=int(d['n']),
            session_label=d.get('session_label', ''),
            institution_name=d.get('institution_name', ''),
            institution_unit=d.get('institution_unit', ''),
        )

# Custom exceptions (cũng để ở đây cho tiện import)
class ParamError(ValueError): pass
class InfeasibleError(RuntimeError): pass
class ParseError(ValueError): pass
class RetryExhaustedError(RuntimeError): pass
```

### Definition of Done
- [ ] `from server.models.entities import *` không lỗi
- [ ] `SessionMeta.from_dict({'m': '500', 'n': '200', ...})` parse đúng, m/n là int
- [ ] Tất cả dataclass có `__repr__` tự động (default của @dataclass)

---

---

## TASK-05 — Server FileParser Service

### Mục tiêu
Implement `server/services/file_parser.py` — parse XLSX 2 sheet, validate, normalize, trả `ParseResult`.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement FileParser service hoàn chỉnh.

Input: bytes của file XLSX có 2 sheet (CANBOCOITHI và PHONGTHI)
Output: ParseResult(supervisors, rooms, warnings)

Lưu ý quan trọng về format file:
- Sheet 1: TT | Mã GV | Họ Tên | Ngày sinh | Đơn vị công tác
  Mã GV là chuỗi số như "105150103"
  Tên cột có thể bị dính: "côngtác" → normalize trước khi map
- Sheet 2: STT | Phòng thi | Ghi chú

Toàn bộ edge case EC-U1 đến EC-U11 trong yeu_cau_tong_hop.md phải được xử lý.
```

### Files cần implement
- `server/services/file_parser.py`

### Yêu cầu chi tiết

```python
class FileParser:
    def parse(self, file_bytes: bytes) -> ParseResult:
        ...

    def _normalize_header(self, raw: str) -> str:
        """strip, lowercase, collapse multiple spaces, remove diacritics-aware"""
        # "Đơn vị côngtác" → "đơn vị côngtác"
        # strip() + lower() + re.sub(r'\s+', ' ', s)
        # KHÔNG strip dấu tiếng Việt, chỉ normalize whitespace

    def _match_column(self, normalized_header: str) -> str | None:
        """Fuzzy match header → canonical column name"""
        # Dùng dict với nhiều alias:
        # 'tt', 'stt' → 'stt'
        # 'mã gv', 'ma gv', 'mãgv' → 'ma_gv'
        # 'họ tên', 'ho ten', 'họtên' → 'ho_ten'
        # 'ngày sinh', 'ngaysinh' → 'ngay_sinh'
        # 'đơn vị công tác', 'đơn vị côngtác', 'donvicongac' → 'don_vi'
        # 'phòng thi', 'phongthi' → 'phong_thi'
        # 'ghi chú', 'ghichu', 'địa điểm', 'diadiem' → 'ghi_chu'

    def _parse_date(self, raw: str) -> date | None:
        """Thử nhiều format: dd/mm/yyyy, d/m/yyyy, yyyy-mm-dd, dd-mm-yyyy"""

    def _parse_sheet_canbo(self, ws) -> tuple[list[Supervisor], list[str]]:
        """Returns (supervisors, warnings)"""
        # 1. Đọc row đầu tiên không rỗng làm header
        # 2. Map columns với _match_column
        # 3. Validate: 'ma_gv' và 'ho_ten' bắt buộc (EC-U3)
        # 4. Parse từng row → Supervisor
        # 5. Normalize: unicodedata.normalize('NFC', ...) + strip
        # 6. Deduplicate by ma_gv: giữ first, warn về duplicates (EC-U4)
        # 7. Skip row nếu ma_gv rỗng

    def _parse_sheet_phongthi(self, ws) -> tuple[list[Room], list[str]]:
        """Returns (rooms, warnings)"""
        # Tương tự, deduplicate by ma_phong (EC-U5)
        # ma_phong = str(cell.value).strip()
```

**Validate sheets** (EC-U2):
- Tên sheet case-insensitive, strip whitespace
- Acceptable names: `['canbocoithi', 'cán bộ coi thi', 'canbo']` cho sheet 1
- Acceptable names: `['phongthi', 'phòng thi', 'phong']` cho sheet 2
- Nếu không tìm thấy: raise `ParseError` với tên sheet nào thiếu

### Test thủ công
```python
# Tạo file XLSX test bằng openpyxl, parse thử
# Gồm: 1 duplicate ma_gv, 1 ngày sinh sai, 1 tên cột "côngtác" dính
import openpyxl
from io import BytesIO
from server.services.file_parser import FileParser

wb = openpyxl.Workbook()
ws1 = wb.active; ws1.title = 'CANBOCOITHI'
ws1.append(['TT', 'Mã GV', 'Họ Tên', 'Ngày sinh', 'Đơn vị côngtác'])
ws1.append([1, '105150103', 'Võ Năm', '10/06/1997', 'ĐHBK'])
ws1.append([2, '101170001', 'Nguyễn An', 'NOT_A_DATE', 'ĐHSP'])
ws1.append([3, '105150103', 'Võ Năm Dup', '01/01/2000', 'ĐHBK'])  # duplicate

ws2 = wb.create_sheet('PHONGTHI')
ws2.append(['STT', 'Phòng thi', 'Ghi chú'])
ws2.append([1, '128', 'Đà Nẵng'])
ws2.append([2, '129', 'Đà Nẵng'])

buf = BytesIO(); wb.save(buf); file_bytes = buf.getvalue()

result = FileParser().parse(file_bytes)
assert result.ok
assert len(result.supervisors) == 2          # duplicate bị loại
assert len(result.rooms) == 2
assert result.supervisors[1].ngay_sinh is None  # parse fail → None
assert any('105150103' in w for w in result.warnings)  # warn về duplicate
assert any('NOT_A_DATE' in w for w in result.warnings)
print("FileParser OK")
```

### Definition of Done
- [ ] Test thủ công chạy không lỗi và in "FileParser OK"
- [ ] Tên cột `"Đơn vị côngtác"` (dính) được recognize đúng
- [ ] `ParseError` raise đúng khi file không có sheet hợp lệ
- [ ] File XLSX hoàn toàn rỗng (chỉ có header, không có data row) trả `ok=True`, list rỗng, không crash

---

---

## TASK-06 — Server Feasibility Checker

### Mục tiêu
Implement `server/services/feasibility.py` — kiểm tra trước khi chạy thuật toán, tính số ca tối đa còn lại.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement Feasibility service.

Feasibility checker phải:
1. Phát hiện sớm khi không thể tạo thêm ca (tránh thuật toán chạy vô ích)
2. Tính số ca tối đa lý thuyết còn lại
3. Kiểm tra EC-P0 (m > 5n), EC-P1 (m < 2n) và các param error khác

Tham khảo: kien_truc_thuat_toan.md phần "Feasibility Pre-check"
```

### Files cần implement
- `server/services/feasibility.py`

### Yêu cầu chi tiết

```python
from server.repository import supervisor_repo, room_repo
from server.models.entities import FeasibilityResult, ParamError, SessionMeta

class FeasibilityChecker:

    def validate_params(self, meta: SessionMeta,
                        conn) -> list[str]:
        """
        Kiểm tra các điều kiện lỗi cứng và cảnh báo.
        Raise ParamError nếu không thể tiếp tục.
        Trả về list warnings (không raise) cho các cảnh báo mềm.
        """
        warnings = []
        m, n = meta.m, meta.n

        if m <= 0 or n <= 0:
            raise ParamError("m và n phải là số dương")

        db_room_count = room_repo.count(conn)
        db_sup_count = supervisor_repo.count(conn)

        if n > db_room_count:
            raise ParamError(
                f"Yêu cầu {n} phòng nhưng DB chỉ có {db_room_count} phòng")
        if m > db_sup_count:
            raise ParamError(
                f"Yêu cầu {m} cán bộ nhưng DB chỉ có {db_sup_count} cán bộ")
        if m < 2 * n:
            raise ParamError(
                f"Không đủ giám thị: cần ít nhất {2*n} người, có {m}")

        # EC-P0: cảnh báo mềm
        if m > 5 * n:
            warnings.append(
                f"Cảnh báo: số cán bộ ({m}) vượt quá 5 lần số phòng "
                f"({5*n}). Cân nhắc giảm m.")
        # EC-P6
        s = m - 2 * n
        if 0 < s < n:
            warnings.append(
                f"Có {s} cán bộ giám sát cho {n} phòng: "
                f"{n - s} phòng sẽ không có giám sát hành lang.")
        if s == 0:
            warnings.append("Không có cán bộ giám sát hành lang (m == 2n).")

        return warnings

    def precheck(self, supervisor_ids: list[int],
                 room_ids: list[int], conn) -> FeasibilityResult:
        """
        Kiểm tra trước khi chạy thuật toán.
        Raise InfeasibleError nếu chắc chắn không thể.
        """
        n = len(room_ids)
        two_n = len(supervisor_ids)  # = 2*n

        # Check C1: có ai đã coi hết tất cả n phòng chưa?
        for sup_id in supervisor_ids:
            done = supervisor_repo.count_room_history(conn, sup_id)
            if done >= n:
                return FeasibilityResult(
                    ok=False,
                    reason=f"Supervisor id={sup_id} đã coi hết {n} phòng "
                           f"(ràng buộc C1 không thể thỏa)")

        # Check C2: pairs exhausted?
        # Số cặp có thể từ 2n người: C(2n, 2) = 2n*(2n-1)/2
        pairs_possible = two_n * (two_n - 1) // 2
        pairs_used = supervisor_repo.count_pairs_used(conn)
        if pairs_used >= pairs_possible:
            return FeasibilityResult(
                ok=False,
                reason="Đã dùng hết tất cả tổ hợp cặp giám thị (ràng buộc C2)")

        # Tính số ca tối đa còn lại
        # Về C1: mỗi supervisor tối đa coi n phòng, mỗi ca 1 phòng → n ca total
        # Về C2: mỗi ca dùng n cặp, tổng có C(2n,2) cặp → floor(C(2n,2)/n) = 2n-1 ca
        max_by_c1 = n  # lý thuyết tuyệt đối
        max_by_c2 = (pairs_possible - pairs_used) // n if n > 0 else 0
        max_remaining = min(max_by_c1, max_by_c2)

        return FeasibilityResult(ok=True,
                                 max_sessions_remaining=max_remaining)
```

### Definition of Done
- [ ] `validate_params` raise `ParamError` đúng cho m < 2n, n > db count
- [ ] `validate_params` trả warning (không raise) cho m > 5n, s < n, s == 0
- [ ] `precheck` trả `ok=False` đúng khi supervisor đã coi hết n phòng
- [ ] `max_sessions_remaining` tính đúng theo công thức

---

---

## TASK-07 — Server AssignmentEngine — Room Assignment

### Mục tiêu
Implement phần **phân công phòng** của `assignment_engine.py` — Fisher-Yates shuffle + guided greedy + retry strategy.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement phần assign_rooms() trong AssignmentEngine.

Thuật toán (theo kien_truc_thuat_toan.md phần 4):
- Tầng 1 (attempt 1-50): Fisher-Yates pure random shuffle, validate toàn bộ
- Tầng 2 (attempt 51-150): Guided greedy — phân công phòng-by-phòng,
  chọn cặp hợp lệ đầu tiên sau khi shuffle candidates
- Tầng 3 (attempt 151-200): Relaxed — cho phép lặp cặp cũ nếu không còn
  lựa chọn, đánh dấu WARN

Ràng buộc:
- C1: supervisor không coi lại phòng đã coi
- C2: cặp (a, b) không được ghép lại

Check C1, C2 bằng supervisor_repo (query DB).
```

### Files cần implement
- `server/services/assignment_engine.py` — chỉ phần `assign_rooms()`

### Yêu cầu chi tiết

```python
import random
from server.models.entities import (Supervisor, Room, RoomAssignment,
                                     InfeasibleError, RetryExhaustedError)
from server.repository import supervisor_repo

class AssignmentEngine:
    MAX_PURE_RANDOM = 50
    MAX_GUIDED      = 150
    MAX_TOTAL       = 200

    def assign_rooms(self,
                     supervisors: list[Supervisor],   # length = 2*n
                     rooms: list[Room],               # length = n
                     conn,
                     max_attempts: int = 200
                     ) -> tuple[list[RoomAssignment], list[str]]:
        """
        Returns (assignments, warnings)
        warnings có thể gồm 'RELAXED_MODE' nếu tầng 3 được dùng.
        Raise RetryExhaustedError nếu hết attempt.
        """
        warnings = []
        n = len(rooms)

        # === Tầng 1: Pure random ===
        for attempt in range(1, self.MAX_PURE_RANDOM + 1):
            shuffled = supervisors.copy()
            random.shuffle(shuffled)
            pairs = [(shuffled[2*i], shuffled[2*i+1]) for i in range(n)]
            if self._validate_assignment(pairs, rooms, conn, relaxed=False):
                return self._build_assignments(pairs, rooms), warnings

        # === Tầng 2: Guided greedy ===
        for attempt in range(self.MAX_PURE_RANDOM + 1, self.MAX_GUIDED + 1):
            result = self._guided_assign(supervisors, rooms, conn, relaxed=False)
            if result is not None:
                return self._build_assignments_from_guided(result), warnings

        # === Tầng 3: Relaxed ===
        warnings.append(
            "RELAXED_MODE: Không còn cặp giám thị hoàn toàn mới. "
            "Một số cặp có thể đã từng coi thi chung.")
        for attempt in range(self.MAX_GUIDED + 1, self.MAX_TOTAL + 1):
            result = self._guided_assign(supervisors, rooms, conn, relaxed=True)
            if result is not None:
                return self._build_assignments_from_guided(result), warnings

        raise RetryExhaustedError(
            f"Không thể phân công sau {self.MAX_TOTAL} lần thử. "
            "Hãy tăng m hoặc giảm n.")

    def _validate_assignment(self, pairs, rooms, conn, relaxed) -> bool:
        """Validate toàn bộ assignment trong 1 pass"""
        seen_pairs = set()
        for room, (a, b) in zip(rooms, pairs):
            if supervisor_repo.has_room_history(conn, a.db_id, room.db_id):
                return False
            if supervisor_repo.has_room_history(conn, b.db_id, room.db_id):
                return False
            pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
            if pk in seen_pairs:
                return False
            if not relaxed and supervisor_repo.has_pair_history(
                    conn, a.db_id, b.db_id):
                return False
            seen_pairs.add(pk)
        return True

    def _guided_assign(self, supervisors, rooms, conn, relaxed) -> list | None:
        """
        Greedy: với mỗi phòng, tìm cặp hợp lệ đầu tiên từ pool còn lại.
        Trả về list of (sup_a, sup_b) tương ứng với rooms, hoặc None nếu fail.
        """
        pool = supervisors.copy()
        random.shuffle(pool)
        result = []
        used_pairs = set()

        for room in rooms:
            # Lọc candidates có thể coi phòng này
            candidates = [s for s in pool
                          if not supervisor_repo.has_room_history(
                              conn, s.db_id, room.db_id)]
            if len(candidates) < 2:
                return None  # fail → retry

            found = False
            for i in range(len(candidates)):
                for j in range(i + 1, len(candidates)):
                    a, b = candidates[i], candidates[j]
                    pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
                    if pk in used_pairs:
                        continue
                    if not relaxed and supervisor_repo.has_pair_history(
                            conn, a.db_id, b.db_id):
                        continue
                    # Found valid pair
                    result.append((a, b))
                    used_pairs.add(pk)
                    pool.remove(a)
                    pool.remove(b)
                    found = True
                    break
                if found:
                    break
            if not found:
                return None

        return result

    def _build_assignments(self, pairs, rooms) -> list[RoomAssignment]: ...
    def _build_assignments_from_guided(self, guided) -> list[RoomAssignment]: ...
```

### Definition of Done
- [ ] Với `n=5`, `m=10` (vừa đủ, không có lịch sử): phân công thành công ngay tầng 1
- [ ] Không có duplicate supervisor trong 1 ca (mỗi người chỉ coi 1 phòng)
- [ ] Không có duplicate phòng (mỗi phòng chỉ có 1 cặp)
- [ ] `RetryExhaustedError` được raise khi chạy nhiều ca đến mức cạn kiệt
- [ ] C1 và C2 không vi phạm ở các ca sau (kiểm tra bằng tay với n=2, m=4)

---

---

## TASK-08 — Server AssignmentEngine — Hallway + Persist + Orchestration

### Mục tiêu
Hoàn thiện `assignment_engine.py`: thêm `assign_hallway()`, `persist()`, và method `assign()` orchestrating toàn bộ flow.

### Context cho agent
```
Tôi tiếp tục implement AssignmentEngine.
TASK-07 đã implement xong assign_rooms().
Session này: implement assign_hallway(), persist(), và method assign() chính.

Hallway assignment — HYBRID theo `s` và `n`:
- `s == 0`: trả list rỗng + warning.
- `s < n` → **Mô hình A**: chia n phòng thành s dãy liên tiếp, mỗi cán bộ 1 dãy.
  Chỉ check C4 (không lặp phòng). Không có C5 (mỗi dãy 1 người).
- `s >= n` → **Mô hình B**: floor(s/n) người mỗi phòng, s%n phòng đầu thêm 1.
  Check cả C4 và C5 (cặp giám sát chung).
- display_label:
  * Mô hình A: "Từ 128 đến 131" (liên tiếp) hoặc "128, 130, 132" (rời).
  * Mô hình B: "128" (1 phòng duy nhất).

Tham khảo algorithm.md phần 5 cho pseudocode đầy đủ 2 mô hình.
```

### Files cần implement
- `server/services/assignment_engine.py` — hoàn thiện

### Yêu cầu chi tiết

```python
HALLWAY_MAX_ATTEMPTS = 100

def assign_hallway(self,
                   monitors: list[Supervisor],   # s = m - 2*n người
                   rooms: list[Room],            # toàn bộ n phòng
                   conn
                   ) -> tuple[list[HallwayAssignment], str, list[str]]:
    """
    Trả về (assignments, mode, warnings) — mode ∈ {'A','B','NONE'}.
    Mỗi HallwayAssignment ứng với 1 cán bộ:
      - Mode A: rooms = list các phòng trong dãy (nhiều phòng / cán bộ)
      - Mode B: rooms = [1 phòng duy nhất] (nhiều cán bộ trên cùng phòng → nhiều record)
    """
    s, n = len(monitors), len(rooms)
    if s == 0:
        return [], 'NONE', ["Không có cán bộ giám sát hành lang (s=0)"]

    if s < n:
        return self._assign_hallway_mode_a(monitors, rooms, conn)
    return self._assign_hallway_mode_b(monitors, rooms, conn)

def _assign_hallway_mode_a(self, monitors, rooms, conn):
    """1 người / dãy phòng. Chỉ check C4."""
    s, n = len(monitors), len(rooms)
    base, extra = n // s, n % s   # extra dãy đầu có +1 phòng

    for attempt in range(HALLWAY_MAX_ATTEMPTS):
        shuffled = monitors.copy(); random.shuffle(shuffled)
        # Cắt thành s dãy
        segments, idx = [], 0
        for i in range(s):
            size = base + (1 if i < extra else 0)
            segments.append(rooms[idx:idx+size]); idx += size

        ok, result = True, []
        for monitor, segment in zip(shuffled, segments):
            # C4
            if any(hallway_repo.has_history(conn, monitor.db_id, r.db_id)
                   for r in segment):
                ok = False; break
            result.append(HallwayAssignment(
                supervisor=monitor,
                rooms=segment,
                display_label=self._build_display_label(segment)
            ))
        if ok:
            return result, 'A', []

    # Fallback: relaxed (giữ phân bổ, bỏ qua C4 với warning)
    return self._hallway_mode_a_relaxed(monitors, rooms, conn)

def _assign_hallway_mode_b(self, monitors, rooms, conn):
    """Nhiều người / 1 phòng. Check C4 + C5."""
    s, n = len(monitors), len(rooms)
    base, extra = s // n, s % n   # extra phòng đầu có +1 người

    for attempt in range(HALLWAY_MAX_ATTEMPTS):
        shuffled = monitors.copy(); random.shuffle(shuffled)
        result, idx, ok = [], 0, True
        used_pairs = set()

        for i, room in enumerate(rooms):
            count = base + (1 if i < extra else 0)
            group = shuffled[idx:idx+count]; idx += count

            # C4
            if any(hallway_repo.has_history(conn, m.db_id, room.db_id)
                   for m in group):
                ok = False; break
            # C5 (count >= 2 mới có cặp)
            for ii in range(len(group)):
                for jj in range(ii+1, len(group)):
                    a, b = group[ii], group[jj]
                    pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
                    if pk in used_pairs or \
                       hallway_repo.has_pair_history(conn, *pk):
                        ok = False; break
                    used_pairs.add(pk)
                if not ok: break
            if not ok: break

            # Tạo 1 HallwayAssignment / cán bộ (cùng phòng)
            for m in group:
                result.append(HallwayAssignment(
                    supervisor=m,
                    rooms=[room],
                    display_label=room.ma_phong
                ))

        if ok:
            return result, 'B', []

    # Fallback relaxed
    return self._hallway_mode_b_relaxed(monitors, rooms, conn)

def _build_display_label(self, rooms: list[Room]) -> str:
    """
    [128, 129, 130, 131] → "Từ 128 đến 131"
    [128, 130, 132]      → "128, 130, 132"
    """
    if len(rooms) == 1:
        return rooms[0].ma_phong
    # check liên tiếp: thử parse int, nếu liên tiếp thì dùng "Từ X đến Y"
    try:
        nums = [int(r.ma_phong) for r in rooms]
        if nums == list(range(nums[0], nums[0] + len(nums))):
            return f"Từ {rooms[0].ma_phong} đến {rooms[-1].ma_phong}"
    except ValueError:
        pass
    return ", ".join(r.ma_phong for r in rooms)

def assign(self, meta: SessionMeta, conn,
           progress_cb=None) -> AssignmentResult:
    """
    Orchestrate toàn bộ: validate → precheck → rooms → hallway → persist
    progress_cb(pct: int, msg: str) được gọi để update progress
    """
    warnings = []

    # Phase 0: validate + precheck
    if progress_cb: progress_cb(5, "Kiểm tra tham số...")
    # (FeasibilityChecker.validate_params đã được gọi ở handler trước)

    # Lấy dữ liệu từ DB
    all_supervisors = supervisor_repo.get_many(conn, limit=meta.m)
    all_rooms       = room_repo.get_many(conn, limit=meta.n)

    room_sups  = all_supervisors[:2 * meta.n]
    hallway    = all_supervisors[2 * meta.n:]

    # Tạo session record
    session_id = session_repo.create(conn, {...})

    # Phase 1: rooms
    if progress_cb: progress_cb(10, "Phân công phòng...")
    room_assignments, w1 = self.assign_rooms(room_sups, all_rooms, conn)
    warnings.extend(w1)

    if progress_cb: progress_cb(50, "Phân công giám sát hành lang...")
    hallway_assignments, mode, w2 = self.assign_hallway(hallway, all_rooms, conn)
    warnings.extend(w2)
    # mode ∈ {'A','B','NONE'} → lưu vào sessions.hallway_mode khi update_status

    if progress_cb: progress_cb(80, "Lưu kết quả...")
    assignment_repo.insert_all(conn, session_id, [...])
    hallway_repo.insert_all(conn, session_id, [...])
    session_repo.update_status(conn, session_id, 'done', warnings)

    if progress_cb: progress_cb(90, "Hoàn tất phân công")
    return AssignmentResult(session_id, room_assignments,
                            hallway_assignments, warnings)
```

### Definition of Done
- [ ] `assign_hallway` với `s=0` trả `mode='NONE'` + list rỗng + warning, không crash
- [ ] Với `s<n` (mode A): chia đúng s dãy, mỗi cán bộ 1 dãy
- [ ] Với `s>=n` (mode B): mỗi phòng có `floor(s/n)` người, `s%n` phòng đầu thêm 1
- [ ] `_build_display_label` đúng cho cả trường hợp liên tiếp và không (mode A)
- [ ] Mode B: 1 phòng = nhiều `HallwayAssignment` record (mỗi cán bộ 1 record cùng `rooms=[room]`)
- [ ] `progress_cb` được gọi đúng thứ tự với % tăng dần
- [ ] Toàn bộ kết quả được persist vào DB sau khi `assign()` chạy xong (kèm `hallway_mode` ở sessions table)

---

---

## TASK-09 — Server ExcelGenerator

### Mục tiêu
Implement `server/services/excel_generator.py` — tạo 2 file XLSX có đầy đủ header Quốc hiệu, tiêu đề, phân trang.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement ExcelGenerator tạo ra 2 file XLSX.

Format header (cả 2 file):
- Trái: tên đơn vị + tên phân viện
- Phải: CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM / Độc lập - Tự do - Hạnh phúc
- Giữa: tiêu đề chính (khác nhau) + năm học + ngày thi info

Tham khảo hình Image 3 trong đề bài và phần 6 của kien_truc_thuat_toan.md.
Dùng openpyxl. Mỗi sheet = 30 dòng data = 1 trang A4.
```

### Files cần implement
- `server/services/excel_generator.py`

### Yêu cầu chi tiết

```python
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from io import BytesIO

ROWS_PER_PAGE = 30          # số dòng dữ liệu / trang A4
PHANCONG_ROWS_PER_ROOM = 2  # GT1 + GT2
ROOMS_PER_PAGE_PHANCONG = ROWS_PER_PAGE // PHANCONG_ROWS_PER_ROOM   # = 15
HEADER_ROWS   = 8           # số dòng header block (trước bảng data)

class ExcelGenerator:

    def generate_phancong(self, assignments: list[RoomAssignment],
                          meta: SessionMeta,
                          session_number: int) -> bytes:
        wb = openpyxl.Workbook()
        pages = self._chunk(assignments, ROOMS_PER_PAGE_PHANCONG)
        for i, page in enumerate(pages):
            ws = wb.create_sheet(f"Trang {i+1}")
            self._write_header(ws, meta, session_number,
                title="PHÂN CÔNG GIÁM THỊ COI THI, THƯ KÝ GỌI TÊN")
            self._write_phancong_table(ws, page, start_row=HEADER_ROWS+1)
            self._set_print_area(ws)
        del wb["Sheet"]
        buf = BytesIO(); wb.save(buf); return buf.getvalue()

    def generate_giamsat(self, assignments: list[HallwayAssignment],
                         meta: SessionMeta,
                         session_number: int) -> bytes:
        wb = openpyxl.Workbook()
        pages = self._chunk(assignments, ROWS_PER_PAGE)  # 30 cán bộ / trang
        for i, page in enumerate(pages):
            ws = wb.create_sheet(f"Trang {i+1}")
            self._write_header(ws, meta, session_number,
                title="DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG")
            self._write_giamsat_table(ws, page, start_row=HEADER_ROWS+1)
            self._set_print_area(ws)
        del wb["Sheet"]
        buf = BytesIO(); wb.save(buf); return buf.getvalue()

    def _write_header(self, ws, meta: SessionMeta, session_number: int, title: str):
        """
        Row 1: merge A1:C1 = institution_name (left, bold)
               merge D1:F1 = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM" (right, bold)
        Row 2: merge A2:C2 = institution_unit (left)
               merge D2:F2 = "Độc lập - Tự do - Hạnh phúc" (center, underline)
        Row 3: trống
        Row 4: merge A4:F4 = title (center, bold, size 13)
        Row 5: merge A5:F5 = meta.session_label (center, bold)
        Row 6: merge A6:F6 = f"Ca: {session_number}"
        Row 7: trống
        Row 8: header của bảng (STT | Mã GV | Họ và tên | ...)
        """

    def _write_phancong_table(self, ws, page, start_row):
        """
        Header dòng: STT | Mã GV | Họ và tên | Giám thị 1 | Giám thị 2 | Phòng thi
        Với mỗi RoomAssignment:
        - Row GT1: STT, ma_gv1, ten_gv1, 'X', '', ma_phong
        - Row GT2: '', ma_gv2, ten_gv2, '', 'X', ''
        - (merge STT và Phòng thi theo chiều dọc cho 2 dòng)
        """

    def _write_giamsat_table(self, ws, page, start_row):
        """
        Header: STT | Mã GV | Họ và tên | Phòng thi được giám sát
        Với mỗi HallwayAssignment: 1 dòng đơn giản
        """

    def _set_print_area(self, ws):
        """Set page size A4, orientation portrait, fit to 1 page wide"""
        from openpyxl.worksheet.page import PageMargins
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
        ws.page_setup.fitToPage = True
        ws.page_setup.fitToWidth = 1

    def _chunk(self, lst, size) -> list[list]:
        return [lst[i:i+size] for i in range(0, max(len(lst), 1), size)]
```

**Style yêu cầu**:
- Border mỏng cho toàn bộ ô trong bảng
- Header bảng: bold, background xám nhạt (`D9D9D9`)
- Font: Times New Roman hoặc Arial, size 11
- Column width: auto-fit theo nội dung dài nhất

### Definition of Done
- [ ] Chạy generator với mock data → mở file XLSX trong Excel/LibreOffice không lỗi
- [ ] PHANCONG: số sheet = `ceil(n_rooms / 15)` (mỗi sheet 15 phòng = 30 dòng)
- [ ] GIAMSAT: số sheet = `ceil(n_monitors / 30)` (mỗi sheet 30 cán bộ)
- [ ] Header block xuất hiện trên mỗi sheet (kèm "Ca: {session_number}")
- [ ] Ô GT1/GT2 merge đúng (STT và Phòng thi merge 2 dòng dọc)
- [ ] File giám sát cũng có đầy đủ Quốc hiệu + tiêu đề

---

---

## TASK-10 — Server Handlers: Upload + Status

### Mục tiêu
Implement `base_handler.py`, `upload_handler.py`, `status_handler.py`. Tầng network — nhận bytes từ socket, gọi service, gửi response.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement handler layer cho UPLOAD và STATUS commands.

Handler nhận kết nối socket đã được accept, đọc frame dùng shared/protocol.py,
gọi service layer, trả response về client.

UploadHandler: nhận file XLSX theo chunks, reconstruct, gọi FileParser.
StatusHandler: trả trạng thái session theo session_id.
```

### Files cần implement
- `server/handlers/base_handler.py`
- `server/handlers/upload_handler.py`
- `server/handlers/status_handler.py`

### Yêu cầu chi tiết

```python
# base_handler.py
class BaseHandler:
    def __init__(self, conn: socket.socket, db_path: str):
        self.conn = conn
        self.db_path = db_path
        self.conn_obj = get_conn(db_path)

    def send_ok(self, payload: dict):
        payload['rc'] = RC_OK
        send_frame(self.conn, CMD_UPLOAD, payload)  # hoặc CMD thích hợp

    def send_error(self, rc: str, message: str):
        send_frame(self.conn, b'RESP', {'rc': rc, 'message': message})

    def send_progress(self, pct: int, msg: str):
        send_frame(self.conn, CMD_PROGRESS, {'pct': pct, 'msg': msg})

    def handle(self, initial_payload: dict): ...  # abstract

# upload_handler.py
class UploadHandler(BaseHandler):
    def handle(self, initial_payload: dict):
        """
        initial_payload: {'filename': ..., 'filesize': ..., 'checksum': ...}
        Protocol:
          1. Gửi ACK: {'upload_id': uuid, 'ready': True}
          2. Loop nhận CHUNK frames: {'upload_id', 'seq', 'data': base64}
          3. Nhận END frame: {'upload_id', 'checksum'}
          4. Verify checksum MD5
          5. Gọi FileParser.parse()
          6. Gọi supervisor_repo.upsert_many() + room_repo.upsert_many()
          7. Ghi upload_logs
          8. Gửi RESULT
        """
        # Log upload_logs dù thành công hay lỗi

# status_handler.py
class StatusHandler(BaseHandler):
    def handle(self, payload: dict):
        session_id = payload.get('session_id')
        session = session_repo.get_by_id(self.conn_obj, session_id)
        if not session:
            self.send_error(RC_ERR_PARAM, f"Session {session_id} không tồn tại")
            return
        self.send_ok({'session': dict(session)})
```

### Definition of Done
- [ ] Upload 1 file XLSX test thực tế qua socket → parse thành công → DB có dữ liệu
- [ ] Checksum mismatch → server trả `ERR_FORMAT`
- [ ] File không đúng format → server trả `ERR_FORMAT` kèm message rõ ràng
- [ ] Upload file hợp lệ 2 lần → upsert, không duplicate
- [ ] `StatusHandler` trả đúng trạng thái session

---

---

## TASK-11 — Server Handlers: Assign + Download

### Mục tiêu
Implement `assign_handler.py` (phức tạp nhất — gửi PROG updates trong quá trình xử lý) và `download_handler.py`.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement AssignHandler và DownloadHandler.

AssignHandler là handler phức tạp nhất:
- Nhận {m, n, metadata} từ client
- Gửi PROG frames liên tục trong khi AssignmentEngine xử lý
- Validate tham số qua FeasibilityChecker
- Gọi AssignmentEngine.assign() với progress_cb
- Gọi ExcelGenerator để tạo 2 file
- Lưu file vào result_repo
- Gửi DONE với result_id

DownloadHandler:
- Nhận {result_id, file_type}
- Lấy file bytes từ result_repo
- Gửi file bytes về client (có thể lớn, cần chunked send)
```

### Files cần implement
- `server/handlers/assign_handler.py`
- `server/handlers/download_handler.py`

### Yêu cầu chi tiết

```python
# assign_handler.py
class AssignHandler(BaseHandler):
    def handle(self, payload: dict):
        try:
            meta = SessionMeta.from_dict(payload)
        except (KeyError, ValueError) as e:
            self.send_error(RC_ERR_PARAM, str(e)); return

        checker = FeasibilityChecker()
        try:
            warnings = checker.validate_params(meta, self.conn_obj)
        except ParamError as e:
            self.send_error(RC_ERR_PARAM, str(e)); return

        # Gửi ACK + warnings ngay
        self.send_progress(5, "Bắt đầu xử lý...")
        if warnings:
            send_frame(self.conn, b'WARN',
                       {'warnings': warnings})

        def progress_cb(pct, msg):
            self.send_progress(pct, msg)

        engine = AssignmentEngine()
        try:
            result = engine.assign(meta, self.conn_obj,
                                   progress_cb=progress_cb)
        except (InfeasibleError, RetryExhaustedError) as e:
            self.send_error(RC_ERR_INFEASIBLE, str(e)); return
        except Exception as e:
            self.send_error(RC_ERR_SERVER, str(e)); return

        # Generate Excel
        self.send_progress(90, "Tạo file Excel...")
        gen = ExcelGenerator()
        session_row = session_repo.get_by_id(self.conn_obj, result.session_id)
        sn = session_row['session_number']
        phancong_bytes = gen.generate_phancong(result.room_assignments, meta, sn)
        giamsat_bytes  = gen.generate_giamsat(result.hallway_assignments, meta, sn)

        pid = result_repo.save(self.conn_obj, result.session_id,
                               'PHANCONG', 'DANHSACHPHANCONG.xlsx', phancong_bytes)
        gid = result_repo.save(self.conn_obj, result.session_id,
                               'GIAMSAT', 'DANHSACHGIAMSAT.xlsx', giamsat_bytes)

        self.send_progress(100, "Hoàn tất")
        send_frame(self.conn, b'DONE', {
            'rc': RC_OK,
            'session_id': result.session_id,
            'phancong_result_id': pid,
            'giamsat_result_id': gid,
            'warnings': result.warnings,
            'stats': {
                'rooms': meta.n,
                'supervisors_assigned': 2 * meta.n,
                'hallway_monitors': meta.m - 2 * meta.n
            }
        })

# download_handler.py
class DownloadHandler(BaseHandler):
    def handle(self, payload: dict):
        result_id = payload.get('result_id')
        record = result_repo.get(self.conn_obj, result_id)
        if not record:
            self.send_error(RC_ERR_PARAM, "result_id không tồn tại"); return
        # Gửi metadata trước, sau đó gửi file data (base64 trong JSON)
        send_frame(self.conn, b'FILE', {
            'rc': RC_OK,
            'filename': record['filename'],
            'filesize': len(record['file_data']),
            'data': base64.b64encode(record['file_data']).decode()
        })
```

### Definition of Done
- [ ] Chạy full flow ASSIGN qua socket test → nhận được DONE với 2 result_id
- [ ] PROG frames nhận được đúng thứ tự, % tăng dần
- [ ] `ERR_INFEASIBLE` được gửi đúng khi m < 2n
- [ ] `ERR_PARAM` với warning m > 5n (không dừng xử lý)
- [ ] Download trả về đúng file bytes, client có thể save thành .xlsx và mở được

---

---

## TASK-12 — Server app.py: Socket Loop + Dispatch

### Mục tiêu
Implement `server/app.py` — entry point, accept loop, dispatch theo CMD, thread per client.

### Context cho agent
```
Tôi đang build server cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement server/app.py — phần cuối cùng của server.

Đây là entry point: bind socket, accept clients, spawn thread,
đọc CMD từ frame đầu tiên, dispatch đến đúng handler.
```

### Files cần implement
- `server/app.py`

### Yêu cầu chi tiết

```python
import socket, threading, logging, configparser
from pathlib import Path
from shared.protocol import *
from server.repository.db import init_db, get_conn
from server.handlers import (UploadHandler, AssignHandler,
                              DownloadHandler, StatusHandler)

HANDLER_MAP = {
    CMD_UPLOAD:   UploadHandler,
    CMD_ASSIGN:   AssignHandler,
    CMD_DOWNLOAD: DownloadHandler,
    CMD_STATUS:   StatusHandler,
}

def handle_client(conn: socket.socket, addr, db_path: str):
    logger = logging.getLogger('server')
    logger.info(f"Client connected: {addr}")
    try:
        cmd, payload = recv_frame(conn)
        handler_cls = HANDLER_MAP.get(cmd)
        if handler_cls is None:
            send_frame(conn, b'RESP',
                       {'rc': RC_ERR_SERVER, 'message': f'Unknown CMD: {cmd}'})
            return
        handler = handler_cls(conn, db_path)
        handler.handle(payload)
    except ConnectionClosedError:
        logger.info(f"Client disconnected: {addr}")
    except Exception as e:
        logger.exception(f"Unhandled error from {addr}: {e}")
        try:
            send_frame(conn, b'RESP',
                       {'rc': RC_ERR_SERVER, 'message': 'Internal server error'})
        except: pass
    finally:
        conn.close()
        logger.info(f"Connection closed: {addr}")

def main():
    # Setup logging
    # Load config
    # init_db(db_path)
    # Bind socket
    # Accept loop: threading.Thread(target=handle_client, daemon=True)
    # Graceful shutdown on KeyboardInterrupt
    ...

if __name__ == '__main__':
    main()
```

**Logging setup**:
- 2 handlers: `StreamHandler` (console) và `FileHandler('server.log')`
- Format: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- Level từ `config.ini`

**Graceful shutdown**:
- Catch `KeyboardInterrupt` → log "Server shutting down" → `server_socket.close()`

### Definition of Done
- [ ] `python server/app.py` khởi động không lỗi, in "Server listening on 0.0.0.0:9999"
- [ ] Kết nối từ `telnet localhost 9999` → server accept, không crash
- [ ] 2 client kết nối đồng thời → mỗi client trong 1 thread riêng (kiểm tra với `threading.active_count()`)
- [ ] `Ctrl+C` → server shutdown sạch, không treo

---

---

## TASK-13 — Client Network Layer

### Mục tiêu
Implement `client/network/client_socket.py` — wrapper TCP socket với API rõ ràng cho các view/controller dùng. Không blocking UI (dùng threading).

### Context cho agent
```
Tôi đang build client customtkinter cho hệ thống phân công giám thị.
Nhiệm vụ session này: implement ExamClient — wrapper TCP socket.

Quan trọng: client là GUI app → mọi network call phải chạy trong background thread,
KHÔNG được block main thread (vì sẽ freeze UI).
Dùng callback pattern: mỗi method nhận on_success, on_error, on_progress callbacks.

Tham khảo shared/protocol.py đã implement ở TASK-02.
```

### Files cần implement
- `client/network/client_socket.py`
- `client/models/dto.py`

### Yêu cầu chi tiết

**`dto.py`**:
```python
@dataclass
class UploadResult:
    ok: bool
    warnings: list[str]
    supervisors_added: int = 0
    supervisors_updated: int = 0
    rooms_added: int = 0
    error_message: str = ''

@dataclass
class ProgressUpdate:
    pct: int
    msg: str

@dataclass
class AssignResult:
    ok: bool
    session_id: int = 0
    phancong_result_id: int = 0
    giamsat_result_id: int = 0
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    error_message: str = ''
```

**`client_socket.py`**:
```python
class ExamClient:
    def __init__(self, host: str, port: int):
        self._host = host
        self._port = port
        self._sock: socket.socket | None = None
        self._lock = threading.Lock()

    def connect(self) -> bool:
        """Thử kết nối. Trả True nếu thành công."""

    def disconnect(self): ...

    def is_connected(self) -> bool: ...

    def upload_file_async(self,
                          filepath: str,
                          on_progress: Callable[[int, str], None],
                          on_success: Callable[[UploadResult], None],
                          on_error: Callable[[str], None]):
        """Chạy trong background thread"""
        threading.Thread(target=self._upload_file,
                         args=(filepath, on_progress, on_success, on_error),
                         daemon=True).start()

    def _upload_file(self, filepath, on_progress, on_success, on_error):
        try:
            # 1. Đọc file, tính MD5
            # 2. send_frame UPLD với {filename, filesize, checksum}
            # 3. Nhận ACK
            # 4. Gửi chunks: mỗi chunk = base64(data), gọi on_progress
            # 5. Gửi END
            # 6. Nhận RESULT → tạo UploadResult → gọi on_success
        except Exception as e:
            on_error(str(e))

    def assign_async(self,
                     payload: dict,
                     on_progress: Callable[[ProgressUpdate], None],
                     on_success: Callable[[AssignResult], None],
                     on_error: Callable[[str], None]):
        """
        payload = {m, n, session_label, institution_name, ...}
        Loop nhận PROG/WARN frames cho đến khi nhận DONE hoặc RESP(error)
        """
        threading.Thread(target=self._assign, daemon=True,
                         args=(payload, on_progress, on_success, on_error)).start()

    def download_file_async(self,
                            result_id: int,
                            save_path: str,
                            on_success: Callable[[], None],
                            on_error: Callable[[str], None]):
        """Nhận file bytes từ server, write ra disk"""
```

**Lưu ý**:
- Callbacks được gọi từ background thread → controller phải dùng `after()` của CTk để update UI
- `_lock` để tránh 2 operations chạy song song trên cùng 1 socket

### Definition of Done
- [ ] `upload_file_async` với file test → `on_success` được gọi với đúng counts
- [ ] `assign_async` nhận được sequence PROG → on_progress gọi đúng số lần → `on_success` cuối cùng
- [ ] Disconnect ở giữa chừng → `on_error` được gọi (không crash)
- [ ] `is_connected()` trả đúng sau connect/disconnect

---

---

## TASK-14 — Client Main Window + Navigation

### Mục tiêu
Implement `client/views/main_window.py` và skeleton các view — navigation giữa 3 màn hình, status bar connection.

### Context cho agent
```
Tôi đang build client customtkinter cho hệ thống phân công giám thị.
Nhiệm vụ session này: main window skeleton + hệ thống chuyển màn hình.

3 màn hình: UploadView → AssignView → ResultView
Main window quản lý navigation: show_frame(frame_name)
Status bar dưới cùng: hiển thị trạng thái kết nối server.
```

### Files cần implement
- `client/views/main_window.py`
- `client/app.py` (entry point)
- Skeleton (placeholder) cho `upload_view.py`, `assign_view.py`, `result_view.py`

### Yêu cầu chi tiết

```python
# main_window.py
class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Phân công Giám thị Coi thi")
        self.geometry("900x650")
        self.resizable(False, False)

        # Load config → tạo ExamClient
        self.client = ExamClient(host, port)

        # Frame container (stack layout)
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill='both', expand=True)

        # Tạo tất cả frames
        self.frames = {}
        for F in (UploadView, AssignView, ResultView):
            frame = F(self.container, self)
            self.frames[F.__name__] = frame
            frame.place(relwidth=1, relheight=1)

        # Status bar
        self.status_bar = ctk.CTkLabel(self, text="⚪ Chưa kết nối",
                                        anchor='w', height=25)
        self.status_bar.pack(fill='x', side='bottom', padx=10)

        # Auto-connect
        self.after(500, self._try_connect)
        self.show_frame("UploadView")

    def show_frame(self, name: str):
        self.frames[name].tkraise()

    def update_status(self, connected: bool):
        """Gọi từ bất kỳ đâu, thread-safe qua after()"""
        def _update():
            if connected:
                self.status_bar.configure(
                    text=f"🟢 Đã kết nối {host}:{port}")
            else:
                self.status_bar.configure(text="🔴 Mất kết nối server")
        self.after(0, _update)

    def _try_connect(self):
        ok = self.client.connect()
        self.update_status(ok)
        if not ok:
            self.after(5000, self._try_connect)  # retry mỗi 5s
```

### Definition of Done
- [ ] `python client/app.py` mở cửa sổ không lỗi
- [ ] 3 frame tồn tại, `show_frame("AssignView")` chuyển màn hình đúng
- [ ] Status bar hiển thị trạng thái kết nối (kể cả khi server chưa chạy)
- [ ] Cửa sổ có icon (nếu có assets/icon.png) và title đúng
- [ ] Resize bị block (fixed size)

---

---

## TASK-15 — Client Upload View + Controller

### Mục tiêu
Implement `upload_view.py` và `upload_controller.py` — màn hình chọn file, upload, hiển thị kết quả.

### Context cho agent
```
Tôi đang build client customtkinter cho hệ thống phân công giám thị.
Nhiệm vụ session này: màn hình Upload hoàn chỉnh.

Widgets cần có: file picker, nút Upload, progress bar, hiển thị warnings,
nút Tiếp theo (sang AssignView). Xem mô tả chi tiết trong project_structure.md.

Lưu ý: callbacks từ network layer chạy trong background thread.
Mọi update UI phải dùng self.after(0, lambda: ...) để về main thread.
```

### Files cần implement
- `client/views/upload_view.py`
- `client/controllers/upload_controller.py`

### Yêu cầu chi tiết

**Layout**:
```
┌─────────────────────────────────────────┐
│  [Logo/Title] Phân công Giám thị        │
├─────────────────────────────────────────┤
│                                         │
│  Chọn file danh sách (.xlsx)            │
│  [_________________________] [Chọn file]│
│                                         │
│  ┌─────────────────────────────────┐    │
│  │ Preview (optional): 5 dòng đầu │    │
│  │ Sheet 1: CANBOCOITHI           │    │
│  │ Sheet 2: PHONGTHI              │    │
│  └─────────────────────────────────┘    │
│                                         │
│  [████████████░░░░] 75%                 │
│  Đang upload... (65/87 KB)              │
│                                         │
│  ⚠ Cảnh báo: (3 dòng)                 │
│  • Dòng 3: Mã GV trùng lặp (105...)    │
│  • Dòng 7: Ngày sinh không hợp lệ      │
│                                         │
│  [      Tiếp theo →      ] (disabled)  │
└─────────────────────────────────────────┘
```

**Controller logic**:
```python
class UploadController:
    def __init__(self, view, main_window):
        self.view = view
        self.window = main_window
        self.client = main_window.client
        self.upload_done = False

    def on_choose_file(self):
        path = ctk.filedialog.askopenfilename(
            filetypes=[("Excel files", "*.xlsx")])
        if path:
            self.view.set_filepath(path)
            self._show_preview(path)

    def on_upload(self):
        filepath = self.view.get_filepath()
        if not filepath:
            self.view.show_error("Chưa chọn file"); return

        self.view.set_uploading(True)
        self.client.upload_file_async(
            filepath,
            on_progress=lambda p, m: self.view.after(
                0, lambda: self.view.update_progress(p, m)),
            on_success=lambda r: self.view.after(
                0, lambda: self._on_upload_success(r)),
            on_error=lambda e: self.view.after(
                0, lambda: self._on_upload_error(e))
        )

    def _on_upload_success(self, result: UploadResult):
        self.view.set_uploading(False)
        self.view.show_warnings(result.warnings)
        self.view.show_stats(result.supervisors_added,
                             result.supervisors_updated,
                             result.rooms_added)
        self.view.enable_next()
        self.upload_done = True

    def on_next(self):
        self.window.show_frame("AssignView")
```

### Definition of Done
- [ ] Chọn file → đường dẫn hiển thị trong entry
- [ ] Upload với server đang chạy → progress bar chạy mượt → warnings hiện đúng
- [ ] Nút "Tiếp theo" disabled cho đến khi upload OK
- [ ] Upload khi server offline → error message rõ ràng, không crash
- [ ] Preview hiển thị đúng (nếu implement)

---

---

## TASK-16 — Client Assign View + Controller

### Mục tiêu
Implement `assign_view.py` và `assign_controller.py` — màn hình nhập m/n/metadata, realtime validation, assign với progress.

### Context cho agent
```
Tôi đang build client customtkinter cho hệ thống phân công giám thị.
Nhiệm vụ session này: màn hình Assign.

Phải có:
- Validation realtime: m > 5*n → hiện cảnh báo cam ngay khi nhập
- m < 2*n → hiện lỗi đỏ, disable nút Assign
- Progress bar nhận PROG updates từ server trong background
- Sau khi xong → chuyển ResultView và truyền data kết quả sang đó
```

### Files cần implement
- `client/views/assign_view.py`
- `client/controllers/assign_controller.py`

### Yêu cầu chi tiết

**Layout**:
```
┌──────────────────────────────────────────────┐
│  Tạo danh sách phân công                     │
├───────────────────┬──────────────────────────┤
│ Số cán bộ (m):    │ [____500____]            │
│ Số phòng (n):     │ [____200____]            │
│                   │ ⚠ m > 5*n: quá nhiều CB  │ (cam)
├───────────────────┴──────────────────────────┤
│ Tên đơn vị:       [_______________________]  │
│ Phân viện/Khoa:   [_______________________]  │
│ Học kỳ / Năm học: [____Học kỳ I 2023-2024_]  │  (session_label)
│                                              │
│ (Server tự đánh số ca — không cần nhập)      │
├──────────────────────────────────────────────┤
│  [████████████████░░░░] 60%                  │
│  Đang phân công phòng...                     │
│                                              │
│  [← Quay lại]    [Tạo danh sách phân công]  │
└──────────────────────────────────────────────┘
```

**Realtime validation** (bind `<KeyRelease>` trên entry m và n):
```python
def _validate_mn(self):
    try:
        m = int(self.m_entry.get())
        n = int(self.n_entry.get())
    except ValueError:
        self.warn_label.configure(text=''); return

    if m < 2 * n:
        self.warn_label.configure(
            text=f'❌ m phải ≥ 2×n = {2*n}', text_color='red')
        self.assign_btn.configure(state='disabled')
    elif m > 5 * n:
        self.warn_label.configure(
            text=f'⚠ m > 5×n = {5*n}: quá nhiều cán bộ', text_color='orange')
        self.assign_btn.configure(state='normal')
    else:
        self.warn_label.configure(text='✓ Hợp lệ', text_color='green')
        self.assign_btn.configure(state='normal')
```

### Definition of Done
- [ ] Nhập m=100, n=200 → nút Assign disabled, label đỏ xuất hiện ngay
- [ ] Nhập m=1100, n=200 → label cam nhưng nút vẫn enable
- [ ] Nhập m=500, n=200 → label xanh, nút enable
- [ ] Click Assign → progress bar chạy, label cập nhật theo PROG
- [ ] Khi xong → chuyển ResultView với data đầy đủ

---

---

## TASK-17 — Client Result View + Controller

### Mục tiêu
Implement `result_view.py` — màn hình kết quả, download 2 file, navigation về đầu.

### Context cho agent
```
Tôi đang build client customtkinter cho hệ thống phân công giám thị.
Nhiệm vụ session này: màn hình Result — hiển thị kết quả, download files.

Màn hình này nhận AssignResult từ AssignView (qua MainWindow).
Phải có: stats box, scrollable warnings, 2 nút download, navigation.
```

### Files cần implement
- `client/views/result_view.py`
- `client/controllers/assign_controller.py` — thêm `on_download()`

### Yêu cầu chi tiết

**Layout**:
```
┌──────────────────────────────────────────┐
│  ✅ Phân công hoàn tất                   │ (hoặc ⚠ nếu có warnings)
├──────────────────────────────────────────┤
│  Thống kê:                               │
│  • Số phòng: 200                         │
│  • Giám thị phòng: 400                   │
│  • Cán bộ giám sát: 100                  │
│  • Tổng ca đã tạo: 3                     │
├──────────────────────────────────────────┤
│  Cảnh báo: (scrollable, max 5 dòng)      │
│  • RELAXED_MODE: ...                     │
│  • Không có giám sát hành lang           │
├──────────────────────────────────────────┤
│  [⬇ Tải DANHSACHPHANCONG.xlsx]          │
│  [⬇ Tải DANHSACHGIAMSAT.xlsx ]          │
├──────────────────────────────────────────┤
│  [← Upload mới]   [+ Tạo ca tiếp theo]  │
└──────────────────────────────────────────┘
```

**Download logic**:
```python
def on_download_phancong(self):
    save_path = ctk.filedialog.asksaveasfilename(
        defaultextension='.xlsx',
        initialfile='DANHSACHPHANCONG.xlsx',
        filetypes=[("Excel", "*.xlsx")])
    if not save_path: return

    self.client.download_file_async(
        result_id=self.result.phancong_result_id,
        save_path=save_path,
        on_success=lambda: self.view.after(
            0, lambda: messagebox.showinfo("Thành công",
                f"Đã lưu: {save_path}")),
        on_error=lambda e: self.view.after(
            0, lambda: messagebox.showerror("Lỗi", e))
    )
```

**"Tạo ca tiếp theo"**: quay về AssignView nhưng GIỮ nguyên metadata, chỉ reset progress bar.
**"Upload mới"**: quay về UploadView, reset toàn bộ.

### Definition of Done
- [ ] ResultView hiển thị đúng stats từ AssignResult
- [ ] Warnings hiển thị đủ trong scrollable frame
- [ ] Download PHANCONG → chọn save path → file được lưu và mở được bằng Excel
- [ ] Download GIAMSAT tương tự
- [ ] "Tạo ca tiếp theo" giữ nguyên metadata trong AssignView

---

---

## TASK-18 — Integration Testing + Edge Case Validation

### Mục tiêu
Chạy toàn bộ hệ thống end-to-end, kiểm tra các edge case quan trọng, fix bug.

### Context cho agent
```
Tôi đã implement xong toàn bộ client và server.
Nhiệm vụ session này: chạy integration test cho các scenario sau
và fix bất kỳ bug nào phát sinh.

Không cần viết test framework — chạy thủ công theo checklist.
Ghi lại bug → fix → verify lại.
```

### Checklist integration test

**Scenario 1 — Happy path**:
- [ ] Start server. Start client.
- [ ] Upload file với 20 cán bộ, 5 phòng.
- [ ] Assign m=20, n=5 → nhận 2 file Excel.
- [ ] Mở cả 2 file Excel → header đúng, dữ liệu đúng, không lỗi format.
- [ ] Assign lần 2 (ca 2) → C1/C2 không vi phạm (kiểm tra bằng tay trong file).

**Scenario 2 — Edge cases upload**:
- [ ] Upload file có duplicate Mã GV → warning xuất hiện, data đúng.
- [ ] Upload file ngày sinh sai → warning, trường đó = NULL, không crash.
- [ ] Upload file thiếu sheet → error message rõ ràng.
- [ ] Upload file có tên cột "côngtác" dính → parse đúng.

**Scenario 3 — Edge cases assign**:
- [ ] m < 2*n → client validate ngay, không gửi request.
- [ ] m > 5*n → server gửi warning, client hiển thị, vẫn tạo được file.
- [ ] s = 0 (m == 2*n) → GIAMSAT file rỗng + warning, không crash.
- [ ] s < n → một số phòng không có giám sát, warning đúng.

**Scenario 4 — Infeasibility**:
- [ ] n=2, m=4: ca 1 thành công. Ca 2 → server trả ERR_INFEASIBLE với message rõ.
- [ ] Client hiển thị error đúng, không crash.

**Scenario 5 — Network**:
- [ ] Start client khi server chưa chạy → status bar đỏ, retry tự động.
- [ ] Mất kết nối giữa chừng → on_error gọi đúng, không freeze UI.
- [ ] Restart server → client reconnect thành công sau 5s.

**Scenario 6 — Excel output**:
- [ ] 31 phòng → PHANCONG có 2 sheets (30 + 1 dòng).
- [ ] Header xuất hiện đúng trên cả 2 sheets.
- [ ] Column width hợp lý, không bị cắt chữ.
- [ ] In thử (print preview) → fit 1 trang A4.

### Definition of Done
- [ ] Tất cả 6 scenario pass không crash
- [ ] Không có `Exception` uncaught nào trong log server
- [ ] Cả 2 file Excel mở được và in được trong LibreOffice/Excel
- [ ] Chạy 3 ca liên tiếp với n=10, m=25 → C1/C2 không vi phạm ở ca nào

---

## Ghi chú chung

> **Với mỗi session**: paste nội dung phần **"Context cho agent"** + file thiết kế liên quan (`project_structure.md`, `kien_truc_thuat_toan.md`, v.v.) vào đầu chat trước khi mô tả task.

> **Thứ tự ưu tiên**: Nếu thời gian ít, làm theo thứ tự TASK-01 → 12 trước (server hoàn chỉnh), sau đó 13 → 17 (client). Server có thể test bằng script Python thuần không cần UI.

> **Môi trường**: Dùng venv riêng. `pip install -r requirements.txt` một lần duy nhất ở TASK-01.