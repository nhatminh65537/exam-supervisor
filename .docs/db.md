# Tài liệu Database Schema
## Hệ thống Phân công Giám thị Coi thi

---

## 1. Tổng quan

**DBMS được đề xuất**: SQLite (đơn giản, single-file, không cần cài đặt thêm) hoặc PostgreSQL (nếu cần multi-client).

**Nguyên tắc thiết kế**:
- Lưu lịch sử đủ để kiểm tra toàn bộ ràng buộc C1–C5.
- Kết quả phân công từng ca được lưu độc lập → có thể tái tạo file Excel bất kỳ lúc nào.
- Hỗ trợ upsert khi upload file mới (không tạo duplicate).

---

## 2. Entity-Relationship Overview

```
supervisors ──┐
              ├──► room_assignments ──► sessions
rooms ─────────┘        │
                         └──► assignment_pairs (history)

supervisors ──► supervisor_room_history (C1 check)
supervisors ──► assignment_pairs        (C2 check)
supervisors ──► hallway_assignments ──► sessions
supervisors ──► hallway_pairs           (C5 check)
rooms ──────────► hallway_assignments   (C4 check)
```

---

## 3. Bảng chi tiết

### 3.1 `supervisors` — Danh sách cán bộ coi thi

```sql
CREATE TABLE supervisors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_gv       TEXT    NOT NULL UNIQUE,   -- "105150103" (numeric string, natural key)
    ho_ten      TEXT    NOT NULL,
    ngay_sinh   DATE,                      -- NULL nếu parse thất bại (EC-U6)
    don_vi      TEXT,                      -- đơn vị công tác (normalized)
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_supervisors_ma_gv ON supervisors(ma_gv);
```

**Ghi chú**:
- `ma_gv` là chuỗi số như `"105150103"` — lưu dạng TEXT để tránh mất leading zeros nếu có.
- Là natural key cho dedup/upsert (EC-U4, EC-U7).
- `don_vi` lưu sau khi đã normalize whitespace (EC-U10, EC-U11).
- `ngay_sinh` nullable để xử lý EC-U6.

---

### 3.2 `rooms` — Danh sách phòng thi

```sql
CREATE TABLE rooms (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_phong    TEXT    NOT NULL UNIQUE,   -- "128", "129", "130", ...
    ghi_chu     TEXT,                      -- "Đà nẵng" (nội dung cột Ghi chú, tức địa điểm)
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rooms_ma_phong ON rooms(ma_phong);
```

**Ghi chú**: Cột thứ 3 của Sheet 2 là `Ghi chú` (không phải `Địa điểm` như đề gốc). Lưu nguyên giá trị, dùng trong Excel output để hiển thị địa điểm nếu cần.

---

### 3.3 `sessions` — Thông tin ca thi

```sql
CREATE TABLE sessions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_number  INTEGER NOT NULL,      -- ca thứ mấy (1, 2, 3, ...) — server tự đánh
    session_label   TEXT,                  -- "Học kỳ I 2023-2024"
    institution_name TEXT,                 -- "Học viện Thanh Thiếu Niên Việt Nam"
    institution_unit TEXT,                 -- "Phân viện Miền Nam"
    m_requested     INTEGER NOT NULL,      -- m client gửi lên
    n_requested     INTEGER NOT NULL,      -- n client gửi lên
    s_hallway       INTEGER NOT NULL,      -- m - 2*n
    hallway_mode    TEXT NOT NULL,         -- 'A' (1 người/dãy, s<n) | 'B' (nhiều/phòng, s>=n) | 'NONE' (s==0)
    too_many_warn   BOOLEAN DEFAULT 0,     -- 1 nếu m > 5*n (EC-P0)
    status          TEXT DEFAULT 'pending',-- 'pending'|'done'|'error'
    warnings        TEXT,                  -- JSON array of warning strings
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

> **Bỏ**: `exam_date`, `shift` — đơn giản hoá theo quyết định thiết kế. `session_number` server tự đánh = `(SELECT COALESCE(MAX(session_number), 0) + 1 FROM sessions)`.

---

### 3.4 `room_assignments` — Phân công giám thị vào phòng

```sql
CREATE TABLE room_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    supervisor1_id  INTEGER NOT NULL REFERENCES supervisors(id),  -- GT1
    supervisor2_id  INTEGER NOT NULL REFERENCES supervisors(id),  -- GT2
    
    -- Đảm bảo mỗi phòng chỉ có 1 assignment per session
    UNIQUE(session_id, room_id),
    -- Đảm bảo không gán 1 supervisor 2 phòng trong cùng 1 session
    UNIQUE(session_id, supervisor1_id),
    UNIQUE(session_id, supervisor2_id)
);

CREATE INDEX idx_ra_session ON room_assignments(session_id);
CREATE INDEX idx_ra_supervisor1 ON room_assignments(supervisor1_id);
CREATE INDEX idx_ra_supervisor2 ON room_assignments(supervisor2_id);
```

---

### 3.5 `supervisor_room_history` — Lịch sử phòng đã coi (C1)

Materialized view của room_assignments để query nhanh.

```sql
CREATE TABLE supervisor_room_history (
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (supervisor_id, room_id)   -- C1: chỉ coi 1 phòng 1 lần
);

CREATE INDEX idx_srh_supervisor ON supervisor_room_history(supervisor_id);
CREATE INDEX idx_srh_room       ON supervisor_room_history(room_id);
```

**Dùng cho**:
```sql
-- C1 check: supervisor s đã coi phòng r chưa?
SELECT 1 FROM supervisor_room_history
WHERE supervisor_id = ? AND room_id = ?
LIMIT 1;
```

---

### 3.6 `assignment_pairs` — Lịch sử cặp đôi đã ghép (C2)

```sql
CREATE TABLE assignment_pairs (
    sup_a_id    INTEGER NOT NULL REFERENCES supervisors(id),
    sup_b_id    INTEGER NOT NULL REFERENCES supervisors(id),
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    room_id     INTEGER NOT NULL REFERENCES rooms(id),
    PRIMARY KEY (sup_a_id, sup_b_id),   -- C2: cặp chỉ gặp nhau 1 lần
    
    -- Enforce canonical ordering: sup_a_id < sup_b_id
    CHECK (sup_a_id < sup_b_id)
);

CREATE INDEX idx_ap_pair ON assignment_pairs(sup_a_id, sup_b_id);
```

**Dùng cho**:
```sql
-- C2 check: cặp (a, b) đã từng ghép chưa? (luôn dùng min/max để normalize)
SELECT 1 FROM assignment_pairs
WHERE sup_a_id = MIN(?, ?) AND sup_b_id = MAX(?, ?)
LIMIT 1;
```

---

### 3.7 `hallway_assignments` — Phân công giám sát hành lang (C4)

Một record = 1 cán bộ giám sát coi 1 hoặc nhiều phòng trong ca này.

```sql
CREATE TABLE hallway_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_ids_json   TEXT NOT NULL,   -- JSON array of room IDs (1 phần tử ở mô hình B, nhiều ở mô hình A)
    display_label   TEXT NOT NULL,   -- "Từ 128 đến 131" (A liên tiếp) | "128, 130" (A rời) | "128" (B)

    UNIQUE(session_id, supervisor_id)   -- 1 giám sát viên chỉ có 1 nhiệm vụ/ca
);

CREATE INDEX idx_ha_session    ON hallway_assignments(session_id);
CREATE INDEX idx_ha_supervisor ON hallway_assignments(supervisor_id);
```

> **Lưu ý mô hình hybrid**:
> - Mô hình A (`s < n`): mỗi record có nhiều `room_ids` trong `room_ids_json`. Có thể nhiều record cùng `session_id` khác `supervisor_id` (mỗi người 1 dãy).
> - Mô hình B (`s >= n`): mỗi record có đúng 1 `room_id` trong `room_ids_json`. Nhiều record có thể trỏ về cùng 1 phòng (do nhiều người cùng giám sát).

---

### 3.8 `hallway_room_history` — Lịch sử phòng giám sát (C4)

```sql
CREATE TABLE hallway_room_history (
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (supervisor_id, room_id)   -- C4: không giám sát lại phòng
);

CREATE INDEX idx_hrh_supervisor ON hallway_room_history(supervisor_id);
```

**Dùng cho**:
```sql
-- C4 check: giám sát s đã giám sát phòng r chưa?
SELECT 1 FROM hallway_room_history
WHERE supervisor_id = ? AND room_id = ?
LIMIT 1;
```

---

### 3.9 `hallway_pairs` — Lịch sử cặp giám sát chung (C5)

```sql
CREATE TABLE hallway_pairs (
    sup_a_id    INTEGER NOT NULL REFERENCES supervisors(id),
    sup_b_id    INTEGER NOT NULL REFERENCES supervisors(id),
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (sup_a_id, sup_b_id),
    CHECK (sup_a_id < sup_b_id)
);
```

---

### 3.10 `upload_logs` — Log upload file

```sql
CREATE TABLE upload_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    filename    TEXT,
    filesize    INTEGER,
    checksum    TEXT,         -- MD5/SHA256 của file
    status      TEXT,         -- 'ok' | 'error' | 'warn'
    warnings    TEXT,         -- JSON array
    supervisors_added   INTEGER DEFAULT 0,
    supervisors_updated INTEGER DEFAULT 0,
    rooms_added         INTEGER DEFAULT 0,
    rooms_updated       INTEGER DEFAULT 0,
    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

### 3.11 `result_files` — Lưu trữ file Excel đã tạo

```sql
CREATE TABLE result_files (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    file_type   TEXT NOT NULL,   -- 'PHANCONG' | 'GIAMSAT'
    filename    TEXT NOT NULL,
    file_data   BLOB NOT NULL,   -- file Excel binary (hoặc lưu path)
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

> **Lưu ý**: Nếu file lớn, thay `BLOB` bằng đường dẫn filesystem (`file_path TEXT`).

---

## 4. Queries quan trọng

### 4.1 Lấy tập phòng giám thị s chưa coi

```sql
SELECT r.id, r.ma_phong, r.ghi_chu
FROM rooms r
WHERE r.id NOT IN (
    SELECT room_id FROM supervisor_room_history
    WHERE supervisor_id = :supervisor_id
)
ORDER BY r.id;
```

### 4.2 Lấy tập cặp của supervisor s đã dùng

```sql
SELECT sup_b_id AS partner_id FROM assignment_pairs WHERE sup_a_id = :s
UNION
SELECT sup_a_id AS partner_id FROM assignment_pairs WHERE sup_b_id = :s;
```

### 4.3 Đếm số ca đã thực hiện

```sql
SELECT COUNT(*) FROM sessions WHERE status = 'done';
```

### 4.4 Feasibility check: supervisor nào đã coi hết n phòng

```sql
SELECT s.id, s.ma_gv, s.ho_ten, COUNT(srh.room_id) as rooms_done
FROM supervisors s
LEFT JOIN supervisor_room_history srh ON s.id = srh.supervisor_id
GROUP BY s.id
HAVING rooms_done >= :n_total_rooms;
```

### 4.5 Lấy danh sách phân công 1 ca để tạo Excel (PHANCONG)

```sql
SELECT
    ra.id,
    s1.ma_gv as ma_gv1, s1.ho_ten as ten_gv1,
    s2.ma_gv as ma_gv2, s2.ho_ten as ten_gv2,
    r.ma_phong, r.ghi_chu
FROM room_assignments ra
JOIN supervisors s1 ON ra.supervisor1_id = s1.id
JOIN supervisors s2 ON ra.supervisor2_id = s2.id
JOIN rooms r ON ra.room_id = r.id
WHERE ra.session_id = :session_id
ORDER BY r.ma_phong;
```

### 4.6 Lấy danh sách giám sát 1 ca để tạo Excel (GIAMSAT)

```sql
SELECT
    ha.id,
    s.ma_gv, s.ho_ten,
    ha.display_label
FROM hallway_assignments ha
JOIN supervisors s ON ha.supervisor_id = s.id
WHERE ha.session_id = :session_id
ORDER BY ha.id;
```

### 4.7 Kiểm tra EC-P0: m > 5*n

```sql
-- Thực hiện ở application layer trước khi insert session:
-- IF m > 5 * n THEN set too_many_warn = 1, thêm warning vào response
```

---

## 5. Migration / Init script

```sql
-- Chạy khi khởi động server lần đầu
PRAGMA journal_mode = WAL;       -- tốt hơn cho concurrent read
PRAGMA foreign_keys = ON;
PRAGMA synchronous = NORMAL;

-- Tạo tất cả bảng như trên ...

-- Seed: không cần data mặc định, chờ client upload
```

---

## 6. Tóm tắt mapping Ràng buộc → Bảng / Logic

| Ràng buộc | Bảng / nơi kiểm tra | Loại check |
|---|---|---|
| C1: Không coi lại phòng | `supervisor_room_history` | EXISTS query |
| C2: Không lặp cặp GT | `assignment_pairs` | EXISTS query |
| C3: 2 GT/phòng | `room_assignments` UNIQUE | DB constraint |
| C4: Không giám sát lại phòng | `hallway_room_history` | EXISTS query |
| C5: Không lặp cặp giám sát | `hallway_pairs` | EXISTS query |
| EC-U4: Trùng Mã GV | `supervisors` UNIQUE(ma_gv) | Upsert logic |
| EC-U5: Trùng phòng | `rooms` UNIQUE(ma_phong) | Upsert logic |
| EC-U11: Header cột sai whitespace | Application layer | normalize + fuzzy match |
| EC-P0: m > 5*n | `sessions.too_many_warn` | Application pre-check → WARN |
| EC-P1: m < 2*n | Application layer | Pre-check → ERR |
| EC-P3: n > số phòng DB | `COUNT(rooms)` | Pre-check → ERR |
| EC-P4: m > số CB DB | `COUNT(supervisors)` | Pre-check → ERR |