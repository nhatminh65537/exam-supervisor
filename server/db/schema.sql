-- schema.sql — Database schema cho hệ thống phân công giám thị coi thi
-- Design doc: .docs/db.md

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ============================================================
-- 3.1 supervisors — Danh sách cán bộ coi thi
-- ============================================================
CREATE TABLE IF NOT EXISTS supervisors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_gv       TEXT    NOT NULL UNIQUE,   -- "105150103" (numeric string, natural key)
    ho_ten      TEXT    NOT NULL,
    ngay_sinh   DATE,                      -- NULL nếu parse thất bại (EC-U6)
    don_vi      TEXT,                      -- đơn vị công tác (normalized)
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_supervisors_ma_gv ON supervisors(ma_gv);

-- ============================================================
-- 3.2 rooms — Danh sách phòng thi
-- ============================================================
CREATE TABLE IF NOT EXISTS rooms (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_phong    TEXT    NOT NULL UNIQUE,   -- "128", "129", "130", ...
    ghi_chu     TEXT,                      -- nội dung cột Ghi chú (địa điểm)
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_rooms_ma_phong ON rooms(ma_phong);

-- ============================================================
-- 3.3 sessions — Thông tin ca thi
-- ============================================================
CREATE TABLE IF NOT EXISTS sessions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_number  INTEGER NOT NULL,      -- ca thứ mấy (1, 2, 3, ...) — server tự đánh
    session_label   TEXT,                  -- "Học kỳ I 2023-2024"
    institution_name TEXT,                 -- "Học viện Thanh Thiếu Niên Việt Nam"
    institution_unit TEXT,                 -- "Phân viện Miền Nam"
    m_requested     INTEGER NOT NULL,      -- m client gửi lên
    n_requested     INTEGER NOT NULL,      -- n client gửi lên
    s_hallway       INTEGER NOT NULL,      -- m - 2*n
    hallway_mode    TEXT NOT NULL,         -- 'A' | 'B' | 'NONE'
    too_many_warn   BOOLEAN DEFAULT 0,     -- 1 nếu m > 5*n (EC-P0)
    status          TEXT DEFAULT 'pending',-- 'pending' | 'done' | 'error'
    warnings        TEXT,                  -- JSON array of warning strings
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 3.4 room_assignments — Phân công giám thị vào phòng
-- ============================================================
CREATE TABLE IF NOT EXISTS room_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    supervisor1_id  INTEGER NOT NULL REFERENCES supervisors(id),
    supervisor2_id  INTEGER NOT NULL REFERENCES supervisors(id),

    UNIQUE(session_id, room_id),
    UNIQUE(session_id, supervisor1_id),
    UNIQUE(session_id, supervisor2_id)
);

CREATE INDEX IF NOT EXISTS idx_ra_session ON room_assignments(session_id);
CREATE INDEX IF NOT EXISTS idx_ra_supervisor1 ON room_assignments(supervisor1_id);
CREATE INDEX IF NOT EXISTS idx_ra_supervisor2 ON room_assignments(supervisor2_id);

-- ============================================================
-- 3.5 supervisor_room_history — Lịch sử phòng đã coi (C1)
-- ============================================================
CREATE TABLE IF NOT EXISTS supervisor_room_history (
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (supervisor_id, room_id)
);

CREATE INDEX IF NOT EXISTS idx_srh_supervisor ON supervisor_room_history(supervisor_id);
CREATE INDEX IF NOT EXISTS idx_srh_room       ON supervisor_room_history(room_id);

-- ============================================================
-- 3.6 assignment_pairs — Lịch sử cặp đôi đã ghép (C2)
-- ============================================================
CREATE TABLE IF NOT EXISTS assignment_pairs (
    sup_a_id    INTEGER NOT NULL REFERENCES supervisors(id),
    sup_b_id    INTEGER NOT NULL REFERENCES supervisors(id),
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    room_id     INTEGER NOT NULL REFERENCES rooms(id),
    PRIMARY KEY (sup_a_id, sup_b_id),
    CHECK (sup_a_id < sup_b_id)
);

CREATE INDEX IF NOT EXISTS idx_ap_pair ON assignment_pairs(sup_a_id, sup_b_id);

-- ============================================================
-- 3.7 hallway_assignments — Phân công giám sát hành lang
-- ============================================================
CREATE TABLE IF NOT EXISTS hallway_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_ids_json   TEXT NOT NULL,       -- JSON array of room IDs
    display_label   TEXT NOT NULL,       -- "Từ 128 đến 131" | "128, 130" | "128"

    UNIQUE(session_id, supervisor_id)
);

CREATE INDEX IF NOT EXISTS idx_ha_session    ON hallway_assignments(session_id);
CREATE INDEX IF NOT EXISTS idx_ha_supervisor ON hallway_assignments(supervisor_id);

-- ============================================================
-- 3.8 hallway_room_history — Lịch sử phòng giám sát (C4)
-- ============================================================
CREATE TABLE IF NOT EXISTS hallway_room_history (
    supervisor_id   INTEGER NOT NULL REFERENCES supervisors(id),
    room_id         INTEGER NOT NULL REFERENCES rooms(id),
    session_id      INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (supervisor_id, room_id)
);

CREATE INDEX IF NOT EXISTS idx_hrh_supervisor ON hallway_room_history(supervisor_id);

-- ============================================================
-- 3.9 hallway_pairs — Lịch sử cặp giám sát chung (C5)
-- ============================================================
CREATE TABLE IF NOT EXISTS hallway_pairs (
    sup_a_id    INTEGER NOT NULL REFERENCES supervisors(id),
    sup_b_id    INTEGER NOT NULL REFERENCES supervisors(id),
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    PRIMARY KEY (sup_a_id, sup_b_id),
    CHECK (sup_a_id < sup_b_id)
);

-- ============================================================
-- 3.10 upload_logs — Log upload file
-- ============================================================
CREATE TABLE IF NOT EXISTS upload_logs (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    filename            TEXT,
    filesize            INTEGER,
    checksum            TEXT,
    status              TEXT,           -- 'ok' | 'error' | 'warn'
    warnings            TEXT,           -- JSON array
    supervisors_added   INTEGER DEFAULT 0,
    supervisors_updated INTEGER DEFAULT 0,
    rooms_added         INTEGER DEFAULT 0,
    rooms_updated       INTEGER DEFAULT 0,
    uploaded_at         DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 3.11 result_files — Lưu trữ file Excel kết quả
-- ============================================================
CREATE TABLE IF NOT EXISTS result_files (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    file_type   TEXT NOT NULL,           -- 'PHANCONG' | 'GIAMSAT'
    filename    TEXT NOT NULL,
    file_data   BLOB NOT NULL,           -- file Excel binary
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
