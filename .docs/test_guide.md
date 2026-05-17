# TASK-18: Integration Testing + Edge Case Validation — Hướng dẫn chi tiết

## A. Chuẩn bị trước khi test

### 1. Tạo dữ liệu test

Bạn cần tạo các file XLSX test cho từng scenario:

| File | Mục đích | Dữ liệu |
|---|---|---|
| `test_happy_20_5.xlsx` | Happy path | 20 cán bộ, 5 phòng (sạch, không lỗi) |
| `test_duplicate.xlsx` | EC-U4 | 20 cán bộ, có 2 Mã GV trùng |
| `test_bad_date.xlsx` | EC-U6 | Có 1-2 dòng ngày sinh sai format |
| `test_dinh_col.xlsx` | EC-U11 | Tên cột `"Đơn vị côngtác"` bị dính |
| `test_missing_sheet.xlsx` | EC-U2 | Chỉ có 1 sheet (thiếu sheet PHONGTHI) |

### 2. Kiểm tra môi trường

```powershell
pip install -r requirements.txt
```

---

## B. 6 Scenario Test — Checklist chi tiết

### SCENARIO 1 — Happy Path (luồng chuẩn)

| Bước | Thao tác | Điểm cần kiểm tra |
|---|---|---|
| 1 | Start server: `python server/app.py` | Server in "listening on 0.0.0.0:9999", không crash |
| 2 | Start client: `python client/app.py` | Cửa sổ GUI mở, status bar sau vài giây: 🟢 Đã kết nối |
| 3 | Chọn file `test_happy_20_5.xlsx` → Upload | Progress bar chạy, hiện kết quả: số cán bộ/phòng đã thêm |
| 4 | Sang AssignView → nhập m=20, n=5 | Validation xanh "✓ Hợp lệ" |
| 5 | Nhập metadata: Tên đơn vị, Phân viện, Học kỳ | Nút Assign sáng |
| 6 | Click "Tạo danh sách phân công" | Progress bar: "Kiểm tra tham số..." → "Phân công phòng..." → ... → "Hoàn tất" |
| 7 | Chuyển sang ResultView | ✅ "Phân công hoàn tất" (xanh), stats đúng: 5 phòng, 10 giám thị, 10 giám sát |
| 8 | Tải `DANHSACHPHANCONG.xlsx` về | File mở được trong Excel, header Quốc hiệu đúng |
| 9 | Tải `DANHSACHGIAMSAT.xlsx` về | File mở được, header đúng |
| 10 | Tạo ca 2: Click "+ Tạo ca tiếp theo" → Assign | Metadata giữ nguyên. File mới tạo ra, kiểm tra bằng tay: không có cặp (A,B) nào lặp lại từ ca 1, không ai coi lại phòng cũ (C1, C2) |

**Điểm dễ bug**:
- `session_number` server tự đánh có tăng không? File ca 2 có ghi "Ca: 2" không?

---

### SCENARIO 2 — Edge Cases Upload

| STT | Test case | Thao tác | Kết quả mong đợi |
|---|---|---|---|
| 2.1 | Duplicate Mã GV | Upload `test_duplicate.xlsx` | ⚠ Warning: "Mã GV trùng lặp...", data chỉ có bản ghi đầu |
| 2.2 | Ngày sinh sai | Upload `test_bad_date.xlsx` | ⚠ Warning: "Ngày sinh không hợp lệ...", ô đó = NULL, không crash |
| 2.3 | Tên cột dính | Upload `test_dinh_col.xlsx` | Parse đúng, `Đơn vị côngtác` → map thành `don_vi` |
| 2.4 | Thiếu sheet | Upload `test_missing_sheet.xlsx` | ❌ Error: "Thiếu sheet PHONGTHI", message rõ ràng |
| 2.5 | Upload 2 lần cùng file | Upload file hợp lệ → Upload lại | Upsert: `supervisors_updated > 0`, không duplicate |

**Điểm dễ bug**:
- Tên cột `"côngtác"` không được strip dấu → phải normalize whitespace + lowercase
- File thiếu sheet: server phải trả `ERR_FORMAT` chứ không crash

---

### SCENARIO 3 — Edge Cases Assign

| STT | Test case | Thao tác | Kết quả mong đợi |
|---|---|---|---|
| 3.1 | `m < 2*n` | Nhập m=5, n=10 | 🔴 Label đỏ: "m phải ≥ 20", nút Assign bị disable |
| 3.2 | `m > 5*n` | Nhập m=600, n=100 | 🟠 Label cam: "m > 500", nút Assign vẫn enable |
| 3.3 | `m == 2*n` (s=0) | Assign với m=10, n=5 | ⚠ Warning: "Không có cán bộ giám sát hành lang". File GIAMSAT tải về → rỗng hoặc nút disabled |
| 3.4 | `s < n` (Mode A) | Assign m=11, n=5 (s=1) | ⚠ Warning: "4 phòng không có giám sát". GIAMSAT: mỗi cán bộ 1 dãy "Từ X đến Y" |
| 3.5 | `s >= n` (Mode B) | Assign m=25, n=5 (s=15) | GIAMSAT: mỗi phòng 3 người, mỗi người 1 phòng duy nhất |

**Điểm dễ bug**:
- `s=0` → server trả `hallway_mode='NONE'`, client hiển thị đúng, không crash khi download GIAMSAT
- Mode A display_label: `"Từ 128 đến 131"` nếu liên tiếp, `"128, 130, 132"` nếu rời rạc

---

### SCENARIO 4 — Infeasibility (không thể phân công)

| Bước | Thao tác | Kết quả mong đợi |
|---|---|---|
| 1 | Upload file có 4 cán bộ, 2 phòng | OK |
| 2 | Assign m=4, n=2 → Ca 1 thành công | OK |
| 3 | Assign lần 2 (Ca 2) | ❌ Server trả `ERR_INFEASIBLE`: "Không thể tạo ca 2 vì..." |
| 4 | Client hiển thị | ❌ "Phân công thất bại" (đỏ), message rõ ràng, không crash |

**Điểm dễ bug**:
Server phải detect từ `precheck()` — không được để thuật toán chạy 200 lần rồi mới báo lỗi.

---

### SCENARIO 5 — Network Resilience

| STT | Test case | Thao tác | Kết quả mong đợi |
|---|---|---|---|
| 5.1 | Server chưa chạy | Mở client trước | 🔴 Status bar đỏ: "Mất kết nối", retry mỗi 5s |
| 5.2 | Mất kết nối giữa chừng | Đang upload → kill server | ❌ `on_error` gọi, message rõ, UI không freeze |
| 5.3 | Server restart | Kill server → start lại | 🟢 Sau ≤5s client tự reconnect |
| 5.4 | 2 client đồng thời | Mở 2 client, cùng assign | Mỗi client thread riêng, không conflict, kết quả đúng |

**Điểm dễ bug**:
Client dùng `after(0, ...)` để update UI từ background thread. Nếu quên → treo UI.

---

### SCENARIO 6 — Excel Output

| STT | Test case | Điểm kiểm tra |
|---|---|---|
| 6.1 | 31+ phòng (phân trang) | PHANCONG có 3 sheets: Trang 1, Trang 2, Trang 3 |
| 6.2 | Header block | Mỗi sheet đều có: tên đơn vị (trái), Quốc hiệu (phải), tiêu đề (giữa), "Ca: X" |
| 6.3 | GT1/GT2 merge | Mỗi phòng 2 dòng: STT merge dọc, Phòng thi merge dọc |
| 6.4 | Column width | Không bị `#####` (cột quá hẹp), font Times New Roman/Arial 11 |
| 6.5 | Print preview | Mở Excel → Print Preview → vừa 1 trang A4, không tràn |

**Điểm dễ bug**:
- `ROWS_PER_PAGE = 30`, `ROOMS_PER_PAGE_PHANCONG = 15`
- Khi số phòng không tròn 15 → sheet cuối ít hơn 15 phòng vẫn phải đúng
- File GIAMSAT cũng phải có Quốc hiệu (dễ bị bỏ sót)

---

## C. Kế hoạch làm việc chi tiết (3 buổi)

### Buổi 1: Setup + Scenario 1, 2

| TT | Công việc | Mô tả |
|---|---|---|
| C1 | Tạo dữ liệu test | Tạo 5 file XLSX test như bảng trên. Viết 1 script Python nhỏ bằng `openpyxl` để tạo nhanh. |
| C2 | Chạy Scenario 1 | Happy path 20 cán bộ, 5 phòng, 2 ca. Ghi log server, chụp màn hình kết quả. |
| C3 | Fix bug Scenario 1 | Nếu có lỗi → đọc log server → fix → chạy lại. |
| C4 | Chạy Scenario 2 | 5 edge case upload. Tập trung vào EC-U4 (duplicate), EC-U11 (cột dính). |
| C5 | Fix bug Scenario 2 | Đặc biệt kiểm tra `file_parser.py`: `_match_column()` có nhận diện được `"đơn vị côngtác"` không? |

### Buổi 2: Scenario 3, 4, 5

| TT | Công việc | Mô tả |
|---|---|---|
| C6 | Chạy Scenario 3 | 5 edge case assign: m<2n, m>5n, s=0, s<n (Mode A), s>=n (Mode B). |
| C7 | Fix bug Scenario 3 | Kiểm tra `assign_view.py`: validation realtime đúng không? `assign_handler.py`: đúng mode chưa? |
| C8 | Chạy Scenario 4 | n=2, m=4 → 2 ca. Ca 2 phải báo `ERR_INFEASIBLE`. |
| C9 | Fix bug Scenario 4 | Kiểm tra `feasibility.py`: `precheck()` có detect đúng? `assign_handler.py`: có gọi `precheck()` trước khi chạy engine? |
| C10 | Chạy Scenario 5 | 4 test case network: offline, disconnect, reconnect, 2 clients. |
| C11 | Fix bug Scenario 5 | Kiểm tra `client_socket.py`: retry logic, lock, thread safety. |

### Buổi 3: Scenario 6 + Tổng kiểm tra

| TT | Công việc | Mô tả |
|---|---|---|
| C12 | Chạy Scenario 6 | Excel output: phân trang, header, merge cell, print. |
| C13 | Fix bug Scenario 6 | Kiểm tra `excel_generator.py`: `_write_header()`, phân trang, style. |
| C14 | Chạy 3 ca liên tiếp | n=10, m=25 → 3 ca. Kiểm tra C1/C2 bằng tay trong file. |
| C15 | Kiểm tra log server | Đọc `server.log`: không có Exception uncaught. |
| C16 | Tổng kết | Verify tất cả checkbox trong Definition of Done của Task 18. |

---

## D. Những điểm dễ gặp bug nhất (cần focus)

1. **`result_view.py`**: Khi `s=0` (không giám sát), nút download GIAMSAT có bị disable đúng không? Hiện tại code có check `result.giamsat_result_id` — cần đảm bảo server gửi `giamsat_result_id=0` khi s=0.

2. **`file_parser.py`**: Hàm `_match_column()` — tên cột `"Đơn vị côngtác"` sau khi normalize whitespace vẫn là `"đơn vị côngtác"` (không có dấu cách). Cần fuzzy match.

3. **`feasibility.py`**: `precheck()` phải kiểm tra C1 (có ai đã coi hết n phòng) và C2 (cặp đã dùng hết). Nếu thiếu 1 trong 2 → ca 2 không thể tạo nhưng server vẫn chạy 200 lần rồi crash `RetryExhaustedError`.

4. **`assign_handler.py`**: Phải gọi `FeasibilityChecker.validate_params()` trước khi gọi engine. Nếu quên → server xử lý request không hợp lệ.

5. **`client_socket.py`**: `download_file_async` có xử lý đúng không? Có dùng `after(0, ...)` để update UI không?

6. **`excel_generator.py`**: Header block có xuất hiện trên mọi sheet không? (dễ chỉ viết header cho sheet 1).

---

## E. Definition of Done (phải đạt tất cả)

- [ ] Tất cả 6 scenario pass, không crash
- [ ] Không có `Exception` uncaught nào trong `server.log`
- [ ] Cả 2 file Excel mở được và in được
- [ ] Chạy 3 ca liên tiếp (n=10, m=25) → C1/C2 không vi phạm ở ca nào
