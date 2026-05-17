"""
server/services/file_parser.py — Parse file XLSX danh sách cán bộ & phòng thi.

Input:  bytes (nội dung file .xlsx)
Output: ParseResult(supervisors: list[Supervisor], rooms: list[Room], warnings: list[str])

Xử lý:
- openpyxl load từ BytesIO
- Validate sheet names (case-insensitive)
- Normalize headers: strip, lowercase, collapse whitespace
- Parse sheet CANBOCOITHI → list Supervisor (map: TT, Mã GV, Họ Tên, Ngày sinh, Đơn vị)
- Parse sheet PHONGTHI → list Room (map: STT, Phòng thi, Ghi chú)
- Deduplicate + upsert logic
- Multi-format date parsing

Edge cases handled:
- EC-U1: File không đúng định dạng XLSX → ParseError
- EC-U2: Thiếu sheet / sai tên sheet → ParseError với tên sheet thiếu
- EC-U3: Thiếu cột bắt buộc → ParseError, chỉ rõ cột nào ở sheet nào
- EC-U4: Mã GV trùng lặp → giữ bản ghi đầu, cảnh báo
- EC-U5: Phòng thi trùng lặp → giữ bản ghi đầu, cảnh báo
- EC-U6: Ngày sinh sai format → NULL + cảnh báo
- EC-U8: File/sheet chỉ có header → ok=True, list rỗng
- EC-U10: Whitespace dư, encoding lạ → Unicode NFC normalize
- EC-U11: Tên cột dính liền → normalize trước khi match
"""

import re
import unicodedata
from datetime import date
from io import BytesIO
from typing import Optional

import openpyxl

from server.models.entities import ParseResult, Supervisor, Room, ParseError


# ── Column alias maps ────────────────────────────────────────────────────────

# Mỗi canonical name map tới một tập các alias có thể gặp trong header file Excel.
# Các alias đã được strip, lowercase, collapse whitespace (do _normalize_header xử lý).
CANONICAL_COLUMN_ALIASES: dict[str, set[str]] = {
    'stt':          {'tt', 'stt'},
    'ma_gv':        {'mã gv', 'ma gv', 'mãgv', 'magv', 'mã số gv', 'ma so gv', 'mã số giáo viên'},
    'ho_ten':       {'họ tên', 'ho ten', 'họtên', 'hoten', 'họ và tên', 'ho va ten', 'họ tên gv'},
    'ngay_sinh':    {'ngày sinh', 'ngay sinh', 'ngàysinh', 'ngaysinh', 'ngày tháng năm sinh', 'date of birth'},
    'don_vi':       {'đơn vị công tác', 'đơn vị côngtác', 'don vi cong tac', 'donvicongtac',
                     'đơn vị', 'don vi', 'đơn vị ct', 'khoa', 'phòng ban'},
    'phong_thi':    {'phòng thi', 'phong thi', 'phòngthi', 'phongthi', 'phòng', 'phong'},
    'ghi_chu':      {'ghi chú', 'ghi chu', 'ghichú', 'ghichu', 'địa điểm', 'đia điểm',
                     'diadiem', 'địa chỉ', 'dia chi', 'note', 'notes', 'địa điểm thi'},
}


# ── Acceptable sheet names (case-insensitive, stripped) ──────────────────────

CANBO_SHEET_NAMES = {'canbocoithi', 'cán bộ coi thi', 'canbo', 'cán bộ', 'danh sách cán bộ',
                     'danh sach can bo', 'canbocoithi ', 'danh sách cán bộ'}
PHONG_SHEET_NAMES = {'phongthi', 'phòng thi', 'phong', 'phòng', 'danh sách phòng thi',
                     'danh sach phong thi', 'phongthi ', 'ds phong thi'}


# ── Date parsing patterns ────────────────────────────────────────────────────

DATE_PATTERNS = [
    (re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{4})$'), 'dmy'),   # dd/mm/yyyy, d/m/yyyy
    (re.compile(r'^(\d{4})-(\d{1,2})-(\d{1,2})$'), 'ymd'),   # yyyy-mm-dd
    (re.compile(r'^(\d{1,2})-(\d{1,2})-(\d{4})$'), 'dmy'),   # dd-mm-yyyy
    (re.compile(r'^(\d{4})/(\d{1,2})/(\d{1,2})$'), 'ymd'),   # yyyy/mm/dd
    (re.compile(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$'), 'dmy'), # dd.mm.yyyy
]


class FileParser:
    """Parse file XLSX danh sách cán bộ coi thi và phòng thi.

    Usage:
        parser = FileParser()
        result = parser.parse(file_bytes)  # ParseResult
    """

    # ── Public API ───────────────────────────────────────────────────────────

    def parse(self, file_bytes: bytes) -> ParseResult:
        """Parse nội dung file XLSX và trả về ParseResult.

        Args:
            file_bytes: Nội dung nhị phân của file .xlsx.

        Returns:
            ParseResult chứa danh sách supervisors, rooms và warnings.

        Raises:
            ParseError: Nếu file không hợp lệ (sai định dạng, thiếu sheet,
                        thiếu cột bắt buộc).
        """
        # EC-U1: validate file là XLSX hợp lệ
        try:
            wb = openpyxl.load_workbook(BytesIO(file_bytes), read_only=True,
                                        data_only=True)
        except Exception as e:
            raise ParseError(f"File không đúng định dạng XLSX: {e}") from e

        try:
            # EC-U2: tìm và validate sheet names
            canbo_ws = self._find_sheet(wb, CANBO_SHEET_NAMES, 'CANBOCOITHI')
            phong_ws = self._find_sheet(wb, PHONG_SHEET_NAMES, 'PHONGTHI')

            # Parse từng sheet
            supervisors, canbo_warnings = self._parse_sheet_canbo(canbo_ws)
            rooms, phong_warnings = self._parse_sheet_phongthi(phong_ws)

            all_warnings = canbo_warnings + phong_warnings

            return ParseResult(
                supervisors=supervisors,
                rooms=rooms,
                warnings=all_warnings,
                ok=True,
            )
        finally:
            wb.close()

    # ── Sheet lookup ─────────────────────────────────────────────────────────

    def _find_sheet(self, wb: openpyxl.Workbook,
                    acceptable_names: set[str],
                    sheet_label: str) -> openpyxl.worksheet.worksheet.Worksheet:
        """Tìm sheet theo tên (case-insensitive, strip whitespace).

        Raises ParseError nếu không tìm thấy sheet phù hợp.
        """
        for ws_name in wb.sheetnames:
            normalized = ws_name.strip().lower()
            if normalized in acceptable_names:
                return wb[ws_name]

        raise ParseError(
            f"Thiếu sheet '{sheet_label}'. "
            f"Các sheet hiện có: {', '.join(wb.sheetnames)}. "
            f"Tên sheet hợp lệ cho {sheet_label}: {sorted(acceptable_names)}"
        )

    # ── Header normalization & matching ──────────────────────────────────────

    def _normalize_header(self, raw: str) -> str:
        """Normalize header string: strip, lowercase, collapse whitespace.

        KHÔNG strip dấu tiếng Việt — chỉ normalize whitespace.
        VD: "Đơn vị côngtác" → "đơn vị côngtác"
        """
        if not raw:
            return ''
        # Strip + lowercase
        s = raw.strip().lower()
        # Collapse multiple whitespace characters into single space
        s = re.sub(r'\s+', ' ', s)
        return s

    def _match_column(self, normalized_header: str) -> Optional[str]:
        """Fuzzy match normalized header → canonical column name.

        Returns canonical name (e.g. 'ma_gv', 'ho_ten') hoặc None nếu
        không match được cột nào.
        """
        if not normalized_header:
            return None

        for canonical, aliases in CANONICAL_COLUMN_ALIASES.items():
            if normalized_header in aliases:
                return canonical
        return None

    # ── Date parsing ─────────────────────────────────────────────────────────

    def _parse_date(self, raw: str) -> Optional[date]:
        """Thử parse nhiều format ngày tháng.

        Hỗ trợ: dd/mm/yyyy, d/m/yyyy, yyyy-mm-dd, dd-mm-yyyy, yyyy/mm/dd,
                dd.mm.yyyy.

        Returns date object hoặc None nếu không parse được (EC-U6).
        """
        if not raw:
            return None

        raw = str(raw).strip()

        for pattern, fmt in DATE_PATTERNS:
            m = pattern.match(raw)
            if m:
                try:
                    if fmt == 'dmy':
                        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                    elif fmt == 'ymd':
                        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except ValueError:
                    # Ngày không hợp lệ (VD 32/13/2000)
                    continue

        return None

    # ── Sheet parsers ────────────────────────────────────────────────────────

    def _parse_sheet_canbo(self,
                           ws: openpyxl.worksheet.worksheet.Worksheet
                           ) -> tuple[list[Supervisor], list[str]]:
        """Parse sheet CANBOCOITHI → (supervisors, warnings).

        Xử lý:
        - Tìm dòng header (dòng đầu tiên không rỗng)
        - Map columns với _match_column
        - Validate cột bắt buộc: ma_gv, ho_ten (EC-U3)
        - Parse từng data row → Supervisor
        - Normalize Unicode NFC + strip values (EC-U10)
        - Deduplicate by ma_gv (EC-U4)
        - Skip row nếu ma_gv rỗng
        """
        supervisors: list[Supervisor] = []
        warnings: list[str] = []

        # Đọc tất cả rows (read_only mode → cần list hóa)
        rows = list(ws.iter_rows(min_row=1, values_only=True))

        if not rows:
            return supervisors, warnings

        # Tìm dòng header: dòng đầu không rỗng hoàn toàn
        header_row_idx = None
        header_raw = None
        for i, row in enumerate(rows):
            if any(cell is not None and str(cell).strip() != '' for cell in row):
                header_row_idx = i
                header_raw = [str(c).strip() if c is not None else '' for c in row]
                break

        if header_row_idx is None:
            # Sheet hoàn toàn rỗng
            return supervisors, warnings

        # Normalize & map headers
        normalized_headers = [self._normalize_header(h) for h in header_raw]
        col_map: dict[str, int] = {}  # canonical_name → column index
        for idx, nh in enumerate(normalized_headers):
            matched = self._match_column(nh)
            if matched:
                col_map[matched] = idx

        # EC-U3: validate cột bắt buộc
        required_canbo = ['ma_gv', 'ho_ten']
        missing = [c for c in required_canbo if c not in col_map]
        if missing:
            readable_missing = {
                'ma_gv': 'Mã GV',
                'ho_ten': 'Họ Tên',
            }
            missing_names = [readable_missing.get(c, c) for c in missing]
            raise ParseError(
                f"Sheet CANBOCOITHI thiếu cột bắt buộc: {', '.join(missing_names)}. "
                f"Các cột tìm thấy: {header_raw}"
            )

        # Parse data rows (bắt đầu sau header)
        seen_ma_gv: set[str] = set()
        ma_gv_col = col_map['ma_gv']
        ho_ten_col = col_map['ho_ten']
        ngay_sinh_col = col_map.get('ngay_sinh')
        don_vi_col = col_map.get('don_vi')

        for row_idx in range(header_row_idx + 1, len(rows)):
            row = rows[row_idx]

            # Lấy mã GV
            ma_gv_raw = str(row[ma_gv_col]).strip() if ma_gv_col < len(row) and row[ma_gv_col] is not None else ''
            if not ma_gv_raw:
                # Skip row nếu ma_gv rỗng
                continue

            # EC-U10: Unicode NFC normalize
            ma_gv = unicodedata.normalize('NFC', ma_gv_raw)

            # EC-U4: Deduplicate
            if ma_gv in seen_ma_gv:
                warnings.append(
                    f"Mã GV '{ma_gv}' trùng lặp ở dòng {row_idx + 1} — bỏ qua, "
                    f"giữ bản ghi đầu tiên"
                )
                continue
            seen_ma_gv.add(ma_gv)

            # Họ Tên
            ho_ten_raw = str(row[ho_ten_col]).strip() if ho_ten_col < len(row) and row[ho_ten_col] is not None else ''
            ho_ten = unicodedata.normalize('NFC', ho_ten_raw)

            # Ngày sinh (EC-U6)
            ngay_sinh: Optional[date] = None
            if ngay_sinh_col is not None and ngay_sinh_col < len(row):
                ns_raw = row[ngay_sinh_col]
                if ns_raw is not None:
                    # Nếu openpyxl đã parse sẵn thành datetime
                    if isinstance(ns_raw, date):
                        ngay_sinh = ns_raw
                    else:
                        ngay_sinh = self._parse_date(str(ns_raw))
                        if ngay_sinh is None and str(ns_raw).strip():
                            warnings.append(
                                f"Ngày sinh '{ns_raw}' của Mã GV '{ma_gv}' "
                                f"(dòng {row_idx + 1}) không đúng định dạng — đặt NULL"
                            )

            # Đơn vị công tác (EC-U11: normalize whitespace đã xử lý ở header match)
            don_vi: Optional[str] = None
            if don_vi_col is not None and don_vi_col < len(row):
                dv_raw = row[don_vi_col]
                if dv_raw is not None:
                    don_vi = unicodedata.normalize('NFC', str(dv_raw).strip())
                    # Collapse whitespace trong giá trị
                    don_vi = re.sub(r'\s+', ' ', don_vi)

            supervisors.append(Supervisor(
                ma_gv=ma_gv,
                ho_ten=ho_ten,
                ngay_sinh=ngay_sinh,
                don_vi=don_vi,
            ))

        return supervisors, warnings

    def _parse_sheet_phongthi(self,
                              ws: openpyxl.worksheet.worksheet.Worksheet
                              ) -> tuple[list[Room], list[str]]:
        """Parse sheet PHONGTHI → (rooms, warnings).

        Xử lý:
        - Tìm header row
        - Map columns với _match_column
        - Validate cột bắt buộc: phong_thi (EC-U3)
        - Parse data rows → Room
        - Normalize Unicode NFC (EC-U10)
        - Deduplicate by ma_phong (EC-U5)
        - Skip row nếu ma_phong rỗng
        """
        rooms: list[Room] = []
        warnings: list[str] = []

        rows = list(ws.iter_rows(min_row=1, values_only=True))

        if not rows:
            return rooms, warnings

        # Tìm dòng header (dòng đầu không rỗng)
        header_row_idx = None
        header_raw = None
        for i, row in enumerate(rows):
            if any(cell is not None and str(cell).strip() != '' for cell in row):
                header_row_idx = i
                header_raw = [str(c).strip() if c is not None else '' for c in row]
                break

        if header_row_idx is None:
            return rooms, warnings

        # Normalize & map headers
        normalized_headers = [self._normalize_header(h) for h in header_raw]
        col_map: dict[str, int] = {}
        for idx, nh in enumerate(normalized_headers):
            matched = self._match_column(nh)
            if matched:
                col_map[matched] = idx

        # EC-U3: validate cột bắt buộc
        required_phong = ['phong_thi']
        missing = [c for c in required_phong if c not in col_map]
        if missing:
            raise ParseError(
                f"Sheet PHONGTHI thiếu cột bắt buộc: 'Phòng thi'. "
                f"Các cột tìm thấy: {header_raw}"
            )

        # Parse data rows
        seen_ma_phong: set[str] = set()
        phong_thi_col = col_map['phong_thi']
        ghi_chu_col = col_map.get('ghi_chu')

        for row_idx in range(header_row_idx + 1, len(rows)):
            row = rows[row_idx]

            # Mã phòng
            ma_phong_raw = str(row[phong_thi_col]).strip() if phong_thi_col < len(row) and row[phong_thi_col] is not None else ''
            if not ma_phong_raw:
                continue

            ma_phong = unicodedata.normalize('NFC', ma_phong_raw)

            # EC-U5: Deduplicate
            if ma_phong in seen_ma_phong:
                warnings.append(
                    f"Phòng thi '{ma_phong}' trùng lặp ở dòng {row_idx + 1} — "
                    f"bỏ qua, giữ bản ghi đầu tiên"
                )
                continue
            seen_ma_phong.add(ma_phong)

            # Ghi chú
            ghi_chu: Optional[str] = None
            if ghi_chu_col is not None and ghi_chu_col < len(row):
                gc_raw = row[ghi_chu_col]
                if gc_raw is not None:
                    ghi_chu = unicodedata.normalize('NFC', str(gc_raw).strip())
                    ghi_chu = re.sub(r'\s+', ' ', ghi_chu)

            rooms.append(Room(
                ma_phong=ma_phong,
                ghi_chu=ghi_chu,
            ))

        return rooms, warnings
