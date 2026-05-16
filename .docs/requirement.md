# Tài liệu Tổng hợp Yêu cầu
## Hệ thống Phân công Giám thị Coi thi (Exam Supervisor Assignment System)

---

## 1. Bối cảnh bài toán

Hệ thống hỗ trợ phân công giám thị coi thi qua nhiều **ca thi** (session), đảm bảo:
- Không lặp cặp đôi giám thị trong cùng phòng.
- Không lặp giám thị coi cùng phòng qua các ca.
- Phân công cán bộ giám sát hành lang không lặp dãy phòng và không lặp cặp đôi.

Bài toán thuộc lớp **scheduling / constraint satisfaction** — giải bằng random shuffle không lặp (yêu cầu của giảng viên).

---

## 2. Tham số đầu vào

| Tham số | Ý nghĩa | Ràng buộc |
|---|---|---|
| `m` | Tổng số cán bộ coi thi | Số nguyên dương |
| `n` | Tổng số phòng thi | `n >= 1000` |
| File XLSX | Danh sách cán bộ + danh sách phòng (2 sheet) | Định dạng chuẩn |

---

## 3. Phân loại cán bộ

Mỗi ca thi:
- **Giám thị phòng**: `2 * n` người — coi thi trực tiếp trong phòng (GT1 và GT2).
- **Giám sát hành lang**: `m - 2*n` người — tuần tra dãy phòng.

> Nếu `m < 2*n`: **không đủ người** → báo lỗi về client, yêu cầu điều chỉnh `m` hoặc `n`.
> Nếu `m == 2*n`: không có cán bộ giám sát hành lang (hợp lệ, cần thông báo).

---

## 4. Luật phân công

### 4.1 Giám thị phòng (per session)

| STT | Ràng buộc | Mô tả |
|---|---|---|
| C1 | Không coi lại phòng | Giám thị A đã coi phòng P ở ca trước → không được coi phòng P ở ca này |
| C2 | Không lặp cặp | Giám thị A và B đã từng cùng phòng → không được ghép lại |
| C3 | Mỗi phòng đúng 2 người | GT1 và GT2 phân biệt rõ vai trò |

### 4.2 Giám sát hành lang (per session)

| STT | Ràng buộc | Mô tả |
|---|---|---|
| C4 | Không lặp dãy phòng | Cán bộ A đã giám sát dãy C101–C110 → không giám sát lại dãy đó |
| C5 | Không lặp cặp giám sát | Nếu có nhiều người/dãy: cặp (A, B) không giám sát chung dãy đã từng giám sát |

### 4.3 Phân bổ giám sát hành lang (Hybrid theo `s` và `n`)

Gọi `s = m - 2*n` (số cán bộ giám sát).

Hệ thống chọn **một trong hai mô hình** dựa vào tương quan `s` vs `n`:

**Mô hình A — "1 người / dãy phòng" (khi `0 < s < n`)**
- Chia n phòng thành `s` dãy liên tiếp (gần đều nhau).
- Mỗi cán bộ giám sát đúng 1 dãy.
- `s` dãy đầu có `ceil(n/s)` phòng, còn lại có `floor(n/s)` phòng. (Hoặc cách phân bổ tương đương sao cho tổng = n.)
- Output: `"Từ <phòng_đầu> đến <phòng_cuối>"` (hoặc liệt kê nếu không liên tiếp).
- **C5 không áp dụng** (mỗi dãy chỉ có 1 người).

**Mô hình B — "nhiều người / 1 phòng" (khi `s >= n`)**
- Mỗi phòng có `floor(s/n)` người; `s % n` phòng đầu có thêm 1 người.
- Output: mỗi người 1 dòng, cột "Phòng thi được giám sát" = `<ma_phong>` (1 phòng duy nhất).
- **C5 áp dụng**: cặp (A, B) cùng giám sát chung 1 phòng không được lặp lại ở ca sau.

**Trường hợp đặc biệt**:
- `s == 0`: không có giám sát hành lang (hợp lệ, file GIAMSAT rỗng + warning).

---

## 5. Định dạng file đầu vào (Upload từ Client)

File `CANBO_PHONGTHI.xlsx` — **2 sheet**:

### Sheet 1: `CANBOCOITHI`

Thứ tự cột **chính xác** (header case-insensitive, trim whitespace khi đọc):

| TT | Mã GV | Họ Tên | Ngày sinh | Đơn vị công tác |
|---|---|---|---|---|
| 1 | 105150103 | Võ Năm | 10/06/1997 | Trường Đại học Bách Khoa |
| 2 | 101170001 | Nguyễn Văn An | 26/06/1999 | Trường Đại học Sư phạm |
| 3 | 101170002 | Lê Văn Anh | 21/01/1999 | Trường Đại học Ngoại Ngữ |
| 4 | 101170003 | Phan Hữu Bình | 12/06/1998 | Trường Đại học Sư phạm kỹ thuật |

> **Lưu ý quan trọng**:
> - Cột `TT` (không phải `STT`) — parser nhận cả hai tên.
> - `Mã GV` là chuỗi số (ví dụ `105150103`), **không** phải `GV1`, `GV2`. Đây là natural key duy nhất.
> - Tên cột `Đơn vị côngtác` (không có khoảng trắng trong file gốc) → parser phải normalize: strip + lowercase match trước khi map.
> - Thứ tự cột: TT → Mã GV → Họ Tên → Ngày sinh → Đơn vị công tác.

### Sheet 2: `PHONGTHI`

| STT | Phòng thi | Ghi chú |
|---|---|---|
| 1 | 128 | Đà nẵng |
| 2 | 129 | Đà nẵng |
| 3 | 130 | Đà nẵng |
| 4 | 131 | Đà nẵng |

> **Lưu ý**: Cột thứ 3 là `Ghi chú` (thay vì `Địa điểm` như đề cũ). Nội dung là địa điểm/ghi chú tuỳ ý. Parser dùng tên cột thực tế trong file, không hardcode tên.

---

## 6. Định dạng file đầu ra (Server tạo → Client tải về)

Cả 2 file đầu ra đều có **cấu trúc header giống nhau** theo mẫu thực tế (hình Image 3):

```
[Tên đơn vị — căn trái]              [CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM]
[Tên phân viện / khoa — căn trái]     [Độc lập - Tự do - Hạnh phúc]
                                       [Dấu gạch chân]

        [TIÊU ĐỀ VĂN BẢN — in hoa, in đậm, căn giữa]
        [Dòng phụ: session_label, ví dụ "Học kỳ I 2023-2024"]

[Ca: <session_number>]
```

> **Lưu ý**: Đã đơn giản hoá — bỏ các trường `exam_date`, `shift` (Sáng/Chiều) và `ca` riêng. `session_number` do server tự đánh, hiển thị thành "Ca: 1", "Ca: 2"...

### File 1: `DANHSACHPHANCONG.xlsx`

Mỗi sheet = 1 trang in A4 (15 phòng = 30 dòng dữ liệu / trang). Header mỗi sheet:
- **Trái**: Tên đơn vị + tên phân viện/khoa
- **Phải**: Quốc hiệu + tiêu ngữ "Độc lập - Tự do - Hạnh phúc"
- **Giữa**: Tiêu đề "PHÂN CÔNG GIÁM THỊ COI THI, THƯ KÝ GỌI TÊN" + `session_label`
- Dòng phụ: "Ca: <session_number>"

Nội dung bảng:

| STT | Mã GV | Họ và tên | Giám thị 1 (X) | Giám thị 2 (X) | Phòng thi |
|---|---|---|---|---|---|

### File 2: `DANHSACHGIAMSAT.xlsx`

**Cũng có đầy đủ Quốc hiệu, tiêu ngữ, tên đơn vị và tiêu đề** — cấu trúc header giống hệt File 1, chỉ khác tiêu đề:
- Tiêu đề: "DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG" + `session_label`

Nội dung bảng (30 dòng / trang A4):

| STT | Mã GV | Họ và tên | Phòng thi được giám sát |
|---|---|---|---|
| 01 | 105150103 | Võ Năm | Từ 128 đến 131 |

> Cột "Phòng thi được giám sát":
> - Mô hình A (1 người/dãy): `"Từ X đến Y"` hoặc `"X, Y, Z"` (không liên tiếp).
> - Mô hình B (nhiều người/1 phòng): `"<mã_phòng>"` duy nhất.

---

## 7. Edge Cases và cách xử lý

### 7.1 Upload file

| Edge Case | Mô tả | Xử lý |
|---|---|---|
| EC-U1 | File không đúng định dạng XLSX | Server trả lỗi với mô tả cụ thể |
| EC-U2 | Thiếu sheet / sai tên sheet | Liệt kê sheet nào thiếu, yêu cầu upload lại |
| EC-U3 | Thiếu cột bắt buộc | Chỉ rõ cột nào thiếu ở sheet nào. Cột bắt buộc Sheet 1: `TT/STT`, `Mã GV`, `Họ Tên`. Cột bắt buộc Sheet 2: `STT/TT`, `Phòng thi`. |
| EC-U4 | `Mã GV` trùng lặp trong file | **Deduplicate**: giữ bản ghi đầu tiên, log cảnh báo dòng nào bị bỏ |
| EC-U5 | `Phòng thi` trùng lặp trong file | Tương tự, giữ bản đầu, cảnh báo |
| EC-U6 | Ngày sinh sai format | Thử parse: `dd/mm/yyyy`, `d/m/yyyy`, `yyyy-mm-dd`; nếu không được → `NULL` + cảnh báo |
| EC-U7 | `Mã GV` đã tồn tại trong DB (upload lần 2) | **Upsert**: cập nhật `Họ Tên`, `Ngày sinh`, `Đơn vị công tác` |
| EC-U8 | File rỗng / sheet rỗng (chỉ có header) | Báo lỗi ngay |
| EC-U9 | STT/TT không liên tục hoặc không bắt đầu từ 1 | Bỏ qua, đánh lại từ DB |
| EC-U10 | Tên cán bộ / đơn vị có whitespace dư, encoding lạ | Normalize Unicode NFC, collapse whitespace, trim |
| EC-U11 | Tên cột bị dính liền (ví dụ `côngtác`) | So sánh sau khi strip + lowercase: `"đơn vị côngtác"` → match `"đơn vị công tác"` |

### 7.2 Phân công (nhận m, n từ client)

| Edge Case | Mô tả | Xử lý |
|---|---|---|
| EC-P0 | `m > 5*n` | **Cảnh báo** (không lỗi): "Số cán bộ (`m`) vượt quá 5 lần số phòng (`5*n = X`). Có thể giảm `m` để hợp lý hơn." — server vẫn tiếp tục xử lý nếu client không điều chỉnh |
| EC-P1 | `m < 2*n` | Trả lỗi: "Không đủ giám thị. Cần ít nhất `2*n = X` người, hiện có `m`" |
| EC-P2 | `m` hoặc `n` = 0 | Trả lỗi tham số không hợp lệ |
| EC-P3 | `n` > số phòng trong DB | Trả lỗi: "Yêu cầu `n` phòng nhưng DB chỉ có `k` phòng" |
| EC-P4 | `m` > số cán bộ trong DB | Trả lỗi tương tự |
| EC-P5 | Số ca thi quá nhiều → không thể thỏa C1/C2 | Trả lỗi: "Không thể tạo ca `k` do hết tổ hợp hợp lệ. Gợi ý: tăng `m` hoặc giảm `n`" |
| EC-P6 | Không đủ giám sát hành lang (`s < n`) | Cảnh báo: "Ca này có `s` cán bộ giám sát, `n - s` phòng không có giám sát" |
| EC-P7 | Thuật toán timeout sau max_retry lần | Trả partial result + log, báo client |
| EC-P8 | Chỉ 1 cán bộ giám sát | Hợp lệ: giám sát 1 mình toàn bộ hành lang |

### 7.3 Ràng buộc không thể thỏa (Infeasibility)

Ví dụ cụ thể: n=2 phòng, m=4 người → sau ca 1 cả 4 người đã coi cả 2 phòng, **ca 2 là không thể**. Server phải detect và thông báo rõ:

> "Không thể tạo ca 2 vì toàn bộ cán bộ đã coi hết tất cả phòng thi (ràng buộc C1 không thể thỏa). Yêu cầu bổ sung cán bộ hoặc phòng thi."

---

## 8. Giao tiếp Client-Server

### 8.1 Các lệnh (Commands)

| Command | Client → Server | Mô tả |
|---|---|---|
| `UPLOAD` | File XLSX binary | Upload danh sách cán bộ + phòng |
| `ASSIGN` | `{m, n, session_label, metadata}` | Yêu cầu tạo danh sách phân công |
| `DOWNLOAD` | `{result_id, file_type}` | Tải file kết quả về |
| `STATUS` | `{task_id}` | Kiểm tra trạng thái xử lý |
| `RESET` | — | Xóa lịch sử phân công (admin) |

### 8.2 Metadata phân công (gửi cùng ASSIGN)

```json
{
  "m": 500,
  "n": 200,
  "session_label": "Học kỳ I 2023-2024",
  "institution_name": "Học viện Thanh Thiếu Niên Việt Nam",
  "institution_unit": "Phân viện Miền Nam"
}
```

> **Đã đơn giản hoá**: client chỉ cần gửi `m`, `n` và 3 trường text hiển thị trên Excel header. `session_number` (số thứ tự ca) **do server tự đánh** dựa trên các session đã tạo trước đó.

---

## 9. Yêu cầu phi chức năng

| NFR | Mô tả |
|---|---|
| NFR-1 | Server xử lý phân công cho n=1000 trong < 30 giây |
| NFR-2 | File upload tối đa 10MB |
| NFR-3 | Server ghi log toàn bộ edge case đã xử lý |
| NFR-4 | Client nhận progress update qua socket trong khi server xử lý |
| NFR-5 | Kết quả được lưu DB, có thể tải lại bất kỳ lúc nào |