# Tài liệu Kiến trúc và Thuật toán
## Hệ thống Phân công Giám thị Coi thi

---

## 1. Tổng quan kiến trúc

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENT                               │
│                                                             │
│  ┌─────────────┐   ┌──────────────┐   ┌─────────────────┐  │
│  │  File Picker │   │  Input Form  │   │  Download View  │  │
│  │  (XLSX 2    │   │  (m, n,      │   │  (PHANCONG.xlsx │  │
│  │   sheets)   │   │   metadata)  │   │   GIAMSAT.xlsx) │  │
│  └──────┬──────┘   └──────┬───────┘   └────────┬────────┘  │
│         │                 │                     │           │
│         └────────┬────────┘                     │           │
│                  │                              │           │
│         ┌────────▼─────────────────────────────┴────────┐  │
│         │           TCP Socket Client                    │  │
│         │   UPLOAD / ASSIGN / DOWNLOAD / STATUS          │  │
│         └────────────────────┬───────────────────────────┘  │
└────────────────────────────-─┼─────────────────────────────┘
                               │  TCP (raw socket)
                               │  Binary + JSON protocol
┌──────────────────────────────┼──────────────────────────────┐
│                        SERVER│                              │
│         ┌────────────────────▼───────────────────────────┐  │
│         │              Request Dispatcher                 │  │
│         │   parse command → route to handler              │  │
│         └──┬──────────┬──────────────┬────────────────────┘  │
│            │          │              │                        │
│     ┌──────▼───┐ ┌────▼──────┐ ┌────▼──────────────────┐    │
│     │  Upload  │ │  Assign   │ │  Download / Status     │    │
│     │  Handler │ │  Handler  │ │  Handler               │    │
│     └──────┬───┘ └────┬──────┘ └────────────────────────┘    │
│            │          │                                       │
│     ┌──────▼──────────▼──────────────────────────────────┐   │
│     │                   Service Layer                     │   │
│     │  FileParser | AssignmentEngine | ExcelGenerator     │   │
│     └──────────────────────┬───────────────────────────────┘  │
│                            │                                  │
│     ┌──────────────────────▼───────────────────────────────┐  │
│     │                  SQLite / PostgreSQL DB               │  │
│     └───────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

---

## 2. Giao thức TCP

### 2.1 Khung tin nhắn (Message Frame)

Mọi message đều dùng cấu trúc binary frame:

```
┌──────────┬──────────┬──────────────────────────────────────┐
│ CMD (4B) │ LEN (4B) │ PAYLOAD (LEN bytes)                  │
└──────────┴──────────┴──────────────────────────────────────┘
```

- `CMD`: 4 byte ASCII (`UPLD`, `ASGN`, `DWLD`, `STAT`, `RSET`)
- `LEN`: 4 byte unsigned int (big-endian) = byte length of PAYLOAD
- `PAYLOAD`: JSON header + optional binary blob

### 2.2 UPLOAD flow

```
Client                              Server
  │── UPLD {filename, filesize} ────►│
  │◄─ ACK {upload_id, ready: true} ──│
  │── CHUNK {upload_id, seq, data} ──►│  (chunked, 64KB/chunk)
  │── CHUNK ...                     ─►│
  │── END  {upload_id, checksum}    ─►│
  │◄─ RESULT {ok, warnings: [...]}   │
         (EC-U4..EC-U10 warnings)
```

### 2.3 ASSIGN flow

```
Client                              Server
  │── ASGN {m, n, metadata} ────────►│
  │◄─ ACK {task_id} ─────────────────│
  │◄─ PROG {task_id, pct: 10} ───────│  (progress updates)
  │◄─ PROG {task_id, pct: 60} ───────│
  │◄─ DONE {task_id, result_id,      │
  │         warnings: [...]}  ───────│
```

### 2.4 Response codes

| Code | Ý nghĩa |
|---|---|
| `OK` | Thành công |
| `WARN` | Thành công kèm cảnh báo |
| `ERR_FORMAT` | File sai định dạng |
| `ERR_PARAM` | m/n không hợp lệ |
| `ERR_INFEASIBLE` | Không thể tạo phân công (hết tổ hợp) |
| `ERR_SERVER` | Lỗi nội bộ server |

---

## 3. Kiến trúc xử lý Server

### 3.1 FileParser

```
parse_xlsx(file_bytes)
  → validate_sheets()             # kiểm tra tồn tại 2 sheet (tên case-insensitive)
  → parse_sheet_canbo()           # map rows → Supervisor objects
      → normalize_headers()       # strip + lowercase + collapse_spaces header row
                                  # "Đơn vị côngtác" → "đơn vị công tác"
                                  # "TT" → chấp nhận như "STT"
      → map_columns()             # TT, Mã GV, Họ Tên, Ngày sinh, Đơn vị công tác
      → validate_required()       # Mã GV + Họ Tên bắt buộc (EC-U3)
      → deduplicate_by_ma_gv()    # giữ first, log duplicates (EC-U4)
      → normalize_unicode()       # NFC + trim + collapse whitespace (EC-U10, EC-U11)
      → parse_ngaysinh()          # thử dd/mm/yyyy, d/m/yyyy, yyyy-mm-dd (EC-U6)
  → parse_sheet_phongthi()        # map rows → Room objects
      → map_columns()             # STT, Phòng thi, Ghi chú
      → deduplicate_by_phong()    # giữ first (EC-U5)
  → upsert_to_db()                # insert or update (EC-U7)
  → return ParseResult(ok, warnings[])
```

### 3.2 AssignmentEngine (core)

```
assign(session_id, m, n, db)
  → select_supervisors(m, db)  # lấy m cán bộ theo thứ tự upload
  → select_rooms(n, db)        # lấy n phòng
  → split_roles(supervisors, n)
      → room_supervisors = supervisors[:2*n]
      → hallway_monitors = supervisors[2*n:]
  → assign_rooms(room_supervisors, rooms, session_id, db)
  → assign_hallway(hallway_monitors, rooms, session_id, db)
  → persist_results(db)
  → generate_excel(results, metadata)
```

---

## 4. Thuật toán phân công phòng (Random Non-Repeating)

### 4.1 Mô hình bài toán

Tại ca thứ `k`:
- Tập giám thị: `S = {s_1, ..., s_{2n}}`
- Tập phòng: `R = {r_1, ..., r_n}`
- Lịch sử `H_room[s_i]` = tập phòng s_i đã coi
- Lịch sử `H_pair` = tập cặp (s_i, s_j) đã từng ghép chung

Cần tìm matching `M: R → S × S` sao cho:
1. Mỗi phòng `r` được gán cặp `(a, b)` với `a ≠ b`
2. `r ∉ H_room[a]` và `r ∉ H_room[b]`
3. `(a, b) ∉ H_pair`

### 4.2 Thuật toán Fisher-Yates Shuffle + Constraint Retry

```python
def assign_rooms(supervisors, rooms, db, max_attempts=200):
    """
    supervisors: list of 2*n Supervisor objects (thứ tự ban đầu)
    rooms: list of n Room objects
    """
    for attempt in range(max_attempts):
        shuffled = fisher_yates_shuffle(supervisors)
        
        pairs = [(shuffled[2*i], shuffled[2*i+1]) for i in range(n)]
        
        if validate_assignment(pairs, rooms, db):
            return pairs
        
    raise InfeasibleError(f"Cannot assign after {max_attempts} attempts")


def validate_assignment(pairs, rooms, db):
    """Kiểm tra toàn bộ phân công một lần"""
    seen_pairs = set()
    
    for i, (room, (a, b)) in enumerate(zip(rooms, pairs)):
        # C1: không coi lại phòng
        if db.has_room_history(a.id, room.id): return False
        if db.has_room_history(b.id, room.id): return False
        
        # C2: không lặp cặp
        pair_key = (min(a.id, b.id), max(a.id, b.id))
        if db.has_pair_history(pair_key): return False
        if pair_key in seen_pairs: return False  # lặp trong ca này
        
        seen_pairs.add(pair_key)
    
    return True
```

### 4.3 Optimization: Constraint-Guided Shuffle

Với n lớn (1000+), pure random có thể cần nhiều retry. Dùng **greedy guided shuffle**:

```python
def guided_assign(supervisors, rooms, db):
    """
    Phân công từng phòng một, chọn cặp giám thị tốt nhất.
    """
    available = list(supervisors)
    random.shuffle(available)
    assignment = []
    
    for room in rooms:
        # Lọc candidates có thể coi phòng này
        candidates = [s for s in available 
                      if not db.has_room_history(s.id, room.id)]
        
        if len(candidates) < 2:
            raise InfeasibleError(f"Không đủ giám thị hợp lệ cho phòng {room.id}")
        
        # Thử ghép cặp hợp lệ (không lặp pair)
        for i in range(len(candidates)):
            for j in range(i+1, len(candidates)):
                a, b = candidates[i], candidates[j]
                pair_key = (min(a.id,b.id), max(a.id,b.id))
                if not db.has_pair_history(pair_key):
                    assignment.append((room, a, b))
                    available.remove(a)
                    available.remove(b)
                    goto_next_room  # break cả 2 vòng
        else:
            raise InfeasibleError(...)
    
    return assignment
```

**Độ phức tạp**: O(n * m²) worst case nhưng với shuffle tốt thì O(n * k) với k nhỏ.

### 4.4 Phát hiện Infeasibility sớm (Feasibility Pre-check)

Trước khi chạy thuật toán, kiểm tra nhanh:

```python
def feasibility_precheck(supervisors, rooms, db, session_num):
    n = len(rooms)
    
    for sup in supervisors:
        rooms_done = db.count_room_history(sup.id)
        rooms_remaining = n - rooms_done
        # Nếu một supervisor đã coi hết tất cả phòng → infeasible
        if rooms_remaining == 0:
            return Infeasible(f"Supervisor {sup.id} đã coi hết {n} phòng")
    
    # Kiểm tra pair exhaustion (lý thuyết)
    # Số cặp có thể từ 2n người: C(2n, 2) = n*(2n-1)
    # Số cặp đã dùng sau k ca: n*k
    # Infeasible khi n*k >= n*(2n-1) → k >= 2n-1
    pairs_used = db.count_pairs_used()
    pairs_possible = len(supervisors) * (len(supervisors)-1) // 2
    if pairs_used >= pairs_possible:
        return Infeasible("Hết tổ hợp cặp giám thị")
    
    return Feasible()
```

---

## 5. Thuật toán phân công Giám sát hành lang (Hybrid)

### 5.1 Chọn mô hình theo `s` và `n`

```python
def choose_hallway_mode(s: int, n: int) -> str:
    if s == 0:
        return 'NONE'
    if s < n:
        return 'A'   # 1 người / dãy phòng
    return 'B'       # nhiều người / 1 phòng
```

### 5.2 Mô hình A — 1 người canh 1 dãy phòng (`0 < s < n`)

Chia `n` phòng thành `s` dãy liên tiếp:
- `n % s` dãy đầu có `ceil(n/s)` phòng, còn lại có `floor(n/s)` phòng.
- Mỗi dãy gán 1 monitor.
- Ràng buộc C4 (không giám sát lại phòng đã từng giám sát) áp dụng cho **tất cả phòng trong dãy**.
- C5 không có ý nghĩa (mỗi dãy 1 người).

```python
def assign_hallway_mode_a(monitors, rooms, conn, max_attempts=100):
    s, n = len(monitors), len(rooms)
    base, extra = n // s, n % s   # base = floor(n/s); extra dãy đầu có +1 phòng

    for attempt in range(max_attempts):
        shuffled = list(monitors); random.shuffle(shuffled)
        # Cắt phòng thành s dãy
        segments, idx = [], 0
        for i in range(s):
            size = base + (1 if i < extra else 0)
            segments.append(rooms[idx:idx+size]); idx += size

        # Gán monitor → segment, validate C4
        ok = True
        result = []
        for monitor, segment in zip(shuffled, segments):
            if any(hallway_repo.has_history(conn, monitor.db_id, r.db_id)
                   for r in segment):
                ok = False; break
            result.append((monitor, segment))

        if ok:
            return result
    return None  # caller retry hoặc rơi vào relaxed mode
```

### 5.3 Mô hình B — nhiều người canh 1 phòng (`s >= n`)

- Mỗi phòng `floor(s/n)` người; `s % n` phòng đầu có thêm 1 người.
- C4: từng monitor không được giám sát phòng đã giám sát trước.
- C5: cặp monitor (A, B) cùng giám sát 1 phòng không lặp lại ở ca sau.

```python
def assign_hallway_mode_b(monitors, rooms, conn, max_attempts=100):
    s, n = len(monitors), len(rooms)
    base, extra = s // n, s % n   # base = floor(s/n); extra phòng đầu có +1 người

    for attempt in range(max_attempts):
        shuffled = list(monitors); random.shuffle(shuffled)
        result, idx, valid = [], 0, True
        used_pairs = set()

        for i, room in enumerate(rooms):
            count = base + (1 if i < extra else 0)
            group = shuffled[idx:idx+count]; idx += count

            # C4
            if any(hallway_repo.has_history(conn, m.db_id, room.db_id) for m in group):
                valid = False; break
            # C5 (chỉ áp dụng nếu count >= 2)
            for ii in range(len(group)):
                for jj in range(ii+1, len(group)):
                    a, b = group[ii], group[jj]
                    pk = (min(a.db_id, b.db_id), max(a.db_id, b.db_id))
                    if pk in used_pairs or hallway_repo.has_pair_history(conn, *pk):
                        valid = False; break
                    used_pairs.add(pk)
                if not valid: break
            if not valid: break

            result.append((room, group))

        if valid:
            return result
    return None
```

### 5.4 Format output dãy phòng (cho mô hình A)

```
rooms = [128, 129, 130, 131]
→ "Từ 128 đến 131"

rooms = [128, 130, 132]  (không liên tiếp)
→ "128, 130, 132"

# Mô hình B luôn 1 phòng:
rooms = [128]
→ "128"
```

---

## 6. Excel Generator

### 6.1 Phân trang (Pagination)

Mỗi sheet = 1 trang A4. Đơn vị **`ROWS_PER_PAGE = 30` dòng dữ liệu** (không phải số phòng):
- File **PHANCONG**: 1 phòng = 2 dòng (GT1 + GT2) → **15 phòng / sheet**.
- File **GIAMSAT**: 1 cán bộ = 1 dòng → **30 cán bộ / sheet**.

### 6.2 Header block (dùng chung cho cả 2 file)

Cả `DANHSACHPHANCONG.xlsx` và `DANHSACHGIAMSAT.xlsx` đều có header giống nhau:

```
Dòng 1: [Tên đơn vị — left]          [CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM — right]
Dòng 2: [Tên phân viện — left]        [Độc lập - Tự do - Hạnh phúc — right, gạch chân]
Dòng 3: (trống)
Dòng 4: [TIÊU ĐỀ — center, bold, ALL CAPS]
Dòng 5: [session_label — center]                   (vd: "Học kỳ I 2023-2024")
Dòng 6: [Ca: <session_number> — center]
Dòng 7: (trống, trước bảng)
```

Tiêu đề khác nhau theo file:
- **PHANCONG**: `"PHÂN CÔNG GIÁM THỊ COI THI, THƯ KÝ GỌI TÊN"`
- **GIAMSAT**: `"DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG"`

### 6.3 Code structure

```python
def write_header_block(ws, metadata, session_number, title_line):
    """Dùng chung cho cả 2 loại file"""
    # Row 1: merge cells, left = institution_name, right = quoc_hieu
    # Row 2: left = institution_unit, right = tieu_ngu (underline)
    # Row 4: center, bold = title_line
    # Row 5: center = metadata.session_label   (vd "Học kỳ I 2023-2024")
    # Row 6: center = f"Ca: {session_number}"

def generate_phancong_xlsx(assignments, metadata, session_number):
    wb = openpyxl.Workbook()
    pages = chunk(assignments, ROOMS_PER_PAGE_PHANCONG)  # = 15 phòng / sheet
    for page_num, page_data in enumerate(pages):
        ws = wb.create_sheet(f"Trang {page_num+1}")
        write_header_block(ws, metadata, session_number,
                           "PHÂN CÔNG GIÁM THỊ COI THI, THƯ KÝ GỌI TÊN")
        # Columns: STT | Mã GV | Họ tên | GT1 (X) | GT2 (X) | Phòng thi
        write_phancong_table(ws, page_data, start_row=8)
    del wb["Sheet"]
    return wb

def generate_giamsat_xlsx(hallway_assignments, metadata, session_number):
    wb = openpyxl.Workbook()
    pages = chunk(hallway_assignments, ROWS_PER_PAGE)   # 30 cán bộ / sheet
    for page_num, page_data in enumerate(pages):
        ws = wb.create_sheet(f"Trang {page_num+1}")
        write_header_block(ws, metadata, session_number,
                           "DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG")
        # Columns: STT | Mã GV | Họ tên | Phòng thi được giám sát
        write_giamsat_table(ws, page_data, start_row=8)
    del wb["Sheet"]
    return wb
```

---

## 7. Luồng xử lý tổng thể (Server)

```
UPLOAD received
    │
    ├─► parse_xlsx()
    │       ├─ validate → ERR_FORMAT nếu lỗi
    │       ├─ deduplicate → collect warnings (EC-U4, EC-U5, EC-U11)
    │       └─ upsert_db()
    │
    └─► return RESULT{ok, warnings[]}

ASSIGN received {m, n, metadata}
    │
    ├─► validate_params(m, n)
    │       ├─ m == 0 hoặc n == 0   → ERR_PARAM
    │       ├─ m < 2*n              → ERR_PARAM "Không đủ giám thị"
    │       ├─ n > db.room_count    → ERR_PARAM "Không đủ phòng trong DB"
    │       ├─ m > db.sup_count     → ERR_PARAM "Không đủ cán bộ trong DB"
    │       └─ m > 5*n              → WARN "Quá nhiều cán bộ (m > 5n)"
    │                                  [tiếp tục xử lý, không dừng]
    │
    ├─► feasibility_precheck()
    │       └─ infeasible → ERR_INFEASIBLE
    │
    ├─► PROG 10%
    ├─► assign_rooms()      [guided shuffle + retry]
    ├─► PROG 50%
    ├─► assign_hallway()    [hybrid: mode A nếu s<n, mode B nếu s>=n]
    ├─► PROG 80%
    ├─► persist_assignment_to_db()
    ├─► generate_phancong_xlsx()
    ├─► generate_giamsat_xlsx()
    ├─► PROG 100%
    └─► DONE {result_id, warnings[]}
```

---

## 8. Phân tích độ phức tạp

| Thao tác | Độ phức tạp | Ghi chú |
|---|---|---|
| Parse XLSX | O(m + n) | m cán bộ, n phòng |
| Feasibility precheck | O(m) | query DB |
| Pure random assign | O(n · attempts) | attempts ≤ 200 |
| Guided greedy assign | O(n · m) worst | thường O(n · k), k << m |
| Hallway assign | O(s) | s = m - 2n |
| Excel generation | O(m + s) | |
| **Tổng** | **O(n · m)** | chấp nhận được với n=1000, m=2500 |

---

## 9. Retry Strategy & Fallback

```
attempt 1..50:   Fisher-Yates pure random
attempt 51..150: Guided greedy (room-by-room)
attempt 151..200: Guided greedy với relaxed pair constraint
                  (cho phép lặp cặp cũ nếu không còn lựa chọn)
                  → đánh dấu WARN trong result
attempt > 200:   ERR_INFEASIBLE
```

Relaxed mode cần client confirm trước khi server thực hiện (optional — tuỳ yêu cầu giảng viên).