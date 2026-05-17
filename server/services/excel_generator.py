"""
server/services/excel_generator.py — Tạo file Excel kết quả phân công.

Input:  AssignmentResult, SessionMeta, session_number
Output: (phancong_bytes, giamsat_bytes) — 2 file XLSX dạng bytes

Tạo 2 file:
- DANHSACHPHANCONG.xlsx: 15 phòng/trang (30 dòng), cols: STT|Mã GV|Họ tên|GT1|GT2|Phòng thi
- DANHSACHGIAMSAT.xlsx:  30 cán bộ/trang, cols: STT|Mã GV|Họ tên|Phòng được giám sát

Cả 2 file có header block giống nhau: tên đơn vị, quốc hiệu, tiêu đề, session_label.
"""

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from io import BytesIO

from server.models.entities import (
    SessionMeta, RoomAssignment, HallwayAssignment,
)

# ── Constants ────────────────────────────────────────────────────────────────

ROWS_PER_PAGE = 30               # số dòng dữ liệu / trang A4
PHANCONG_ROWS_PER_ROOM = 2       # GT1 + GT2
ROOMS_PER_PAGE_PHANCONG = ROWS_PER_PAGE // PHANCONG_ROWS_PER_ROOM   # = 15
HEADER_ROWS = 8                  # số dòng header block (trước bảng data)

# Column widths — chia sao cho header trái (tên trường) và phải (Quốc hiệu)
# có pixel width ≈ nhau → "gấp đôi giấy".
# Phân công: A:C = 6+14+30 = 50 ; D:F = 12+12+26 = 50
# Giám sát:  A:C = 6+14+30 = 50 ; D    = 50
COL_WIDTH_STT       = 6
COL_WIDTH_MA_GV     = 14
COL_WIDTH_HO_TEN    = 30
COL_WIDTH_GT        = 12   # cũ 8 — tăng để nửa phải đủ rộng cho Quốc hiệu 1 dòng
COL_WIDTH_PHONG     = 26   # cũ 12 — tăng để D+E+F ≈ A+B+C
COL_WIDTH_PHONG_GS  = 50   # cột "Phòng thi được giám sát" rộng hơn

# Style constants
THIN_BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin'),
)
HEADER_FILL = PatternFill(start_color='D9D9D9', end_color='D9D9D9', fill_type='solid')
FONT_DEFAULT = Font(name='Times New Roman', size=11)
FONT_BOLD = Font(name='Times New Roman', size=11, bold=True)
FONT_BOLD_13 = Font(name='Times New Roman', size=13, bold=True)
FONT_BOLD_12 = Font(name='Times New Roman', size=12, bold=True)
FONT_UNDERLINE = Font(name='Times New Roman', size=11, underline='single')
ALIGN_CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
ALIGN_LEFT = Alignment(horizontal='left', vertical='center', wrap_text=True)
ALIGN_RIGHT = Alignment(horizontal='right', vertical='center', wrap_text=True)
# Header dòng 1-2 (tên trường / khoa / Quốc hiệu) — KHÔNG wrap để giữ 1 dòng
ALIGN_CENTER_NOWRAP = Alignment(horizontal='center', vertical='center', wrap_text=False)


class ExcelGenerator:
    """Tạo file Excel kết quả phân công giám thị."""

    # ── Public API ───────────────────────────────────────────────────────

    def generate_phancong(
        self,
        assignments: list[RoomAssignment],
        meta: SessionMeta,
        session_number: int,
    ) -> bytes:
        """Tạo file PHÂN CÔNG GIÁM THỊ COI THI.

        Mỗi sheet = tối đa ROOMS_PER_PAGE_PHANCONG (15) phòng = 30 dòng.
        """
        wb = openpyxl.Workbook()
        pages = self._chunk(assignments, ROOMS_PER_PAGE_PHANCONG)
        for i, page in enumerate(pages):
            ws = wb.create_sheet(f"Trang {i + 1}")
            self._write_header(
                ws, meta, session_number,
                title="PHÂN CÔNG GIÁM THỊ COI THI",
                left_range=('A', 'C'),
                right_range=('D', 'F'),
                title_range=('A', 'F'),
            )
            self._write_phancong_table(ws, page, start_row=HEADER_ROWS + 1)
            self._set_print_area(ws)
        # Remove default empty sheet
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
        buf = BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def generate_giamsat(
        self,
        assignments: list[HallwayAssignment],
        meta: SessionMeta,
        session_number: int,
    ) -> bytes:
        """Tạo file DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG.

        Mỗi sheet = tối đa ROWS_PER_PAGE (30) cán bộ.
        """
        wb = openpyxl.Workbook()
        pages = self._chunk(assignments, ROWS_PER_PAGE)
        for i, page in enumerate(pages):
            ws = wb.create_sheet(f"Trang {i + 1}")
            self._write_header(
                ws, meta, session_number,
                title="DANH SÁCH CÁN BỘ GIÁM SÁT HÀNH LANG",
                left_range=('A', 'C'),
                right_range=('D', 'D'),
                title_range=('A', 'D'),
            )
            self._write_giamsat_table(ws, page, start_row=HEADER_ROWS + 1)
            self._set_print_area(ws)
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
        buf = BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # ── Header Block ─────────────────────────────────────────────────────

    def _write_header(
        self,
        ws,
        meta: SessionMeta,
        session_number: int,
        title: str,
        left_range: tuple[str, str],
        right_range: tuple[str, str],
        title_range: tuple[str, str],
    ):
        """Viết header block Quốc hiệu + Tiêu đề cho 1 sheet.

        *_range là (col_start, col_end) để merge — tuỳ file phân công (A-F)
        hay giám sát (A-D), tránh tràn cột thừa làm lệch layout.

        Row layout:
            Row 1: institution_name (bold, center) — Quốc hiệu (bold, center)
            Row 2: institution_unit  (center)      — Độc lập - Tự do - Hạnh phúc (underline, center)
            Row 3: trống
            Row 4: title (bold, 13pt, center)
            Row 5: session_label (bold, center)
            Row 6: "Ca: {session_number}" (bold, center)
            Row 7: trống
            Row 8: bảng header
        """
        l0, l1 = left_range
        r0, r1 = right_range
        t0, t1 = title_range

        # Row 1: TÊN TRƯỜNG (in hoa, bold, center) — Quốc hiệu (bold, center).
        # Cả 2 ô dùng wrap_text=False để giữ trên 1 dòng; cột đã đủ rộng.
        ws.merge_cells(f'{l0}1:{l1}1')
        cell_left1 = ws[f'{l0}1']
        cell_left1.value = (meta.institution_name or '').upper()
        cell_left1.font = FONT_BOLD
        cell_left1.alignment = ALIGN_CENTER_NOWRAP

        ws.merge_cells(f'{r0}1:{r1}1')
        cell_right1 = ws[f'{r0}1']
        cell_right1.value = 'CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM'
        cell_right1.font = FONT_BOLD
        cell_right1.alignment = ALIGN_CENTER_NOWRAP

        # Row 2: tên khoa (center, nowrap) — Độc lập... (underline, center, nowrap)
        ws.merge_cells(f'{l0}2:{l1}2')
        cell_left2 = ws[f'{l0}2']
        cell_left2.value = meta.institution_unit or ''
        cell_left2.font = FONT_DEFAULT
        cell_left2.alignment = ALIGN_CENTER_NOWRAP

        ws.merge_cells(f'{r0}2:{r1}2')
        cell_right2 = ws[f'{r0}2']
        cell_right2.value = 'Độc lập - Tự do - Hạnh phúc'
        cell_right2.font = FONT_UNDERLINE
        cell_right2.alignment = ALIGN_CENTER_NOWRAP

        # Row 3: empty

        # Row 4: title
        ws.merge_cells(f'{t0}4:{t1}4')
        cell_title = ws[f'{t0}4']
        cell_title.value = title
        cell_title.font = FONT_BOLD_13
        cell_title.alignment = ALIGN_CENTER

        # Row 5: session_label
        ws.merge_cells(f'{t0}5:{t1}5')
        cell_label = ws[f'{t0}5']
        cell_label.value = meta.session_label or ''
        cell_label.font = FONT_BOLD
        cell_label.alignment = ALIGN_CENTER

        # Row 6: Ca
        ws.merge_cells(f'{t0}6:{t1}6')
        cell_ca = ws[f'{t0}6']
        cell_ca.value = f"Ca: {session_number}"
        cell_ca.font = FONT_BOLD_12
        cell_ca.alignment = ALIGN_CENTER

        # Row 7: empty

        # Row heights — row 1-2 không wrap nên cao chuẩn 1 dòng là đủ
        ws.row_dimensions[1].height = 20
        ws.row_dimensions[2].height = 20
        ws.row_dimensions[4].height = 22
        ws.row_dimensions[5].height = 22
        ws.row_dimensions[6].height = 22

    # ── Phân công table ──────────────────────────────────────────────────

    def _write_phancong_table(
        self,
        ws,
        page: list[RoomAssignment],
        start_row: int,
    ):
        """Viết bảng phân công phòng.

        Layout (start_row = row 9 for first page):
            Col A: STT        Col D: GT1
            Col B: Mã GV      Col E: GT2
            Col C: Họ và tên  Col F: Phòng thi

        Mỗi RoomAssignment → 2 dòng (GT1 + GT2).
        STT và Phòng thi merge theo chiều dọc cho 2 dòng của cùng 1 phòng.
        """
        # Column widths
        ws.column_dimensions['A'].width = COL_WIDTH_STT
        ws.column_dimensions['B'].width = COL_WIDTH_MA_GV
        ws.column_dimensions['C'].width = COL_WIDTH_HO_TEN
        ws.column_dimensions['D'].width = COL_WIDTH_GT
        ws.column_dimensions['E'].width = COL_WIDTH_GT
        ws.column_dimensions['F'].width = COL_WIDTH_PHONG

        # Write table header row
        headers = ['STT', 'Mã GV', 'Họ và tên', 'Giám thị 1', 'Giám thị 2', 'Phòng thi']
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col_idx, value=h)
            cell.font = FONT_BOLD
            cell.alignment = ALIGN_CENTER
            cell.border = THIN_BORDER
            cell.fill = HEADER_FILL

        # Write data rows
        row = start_row + 1
        stt = 1
        for assignment in page:
            gt1 = assignment.supervisor1
            gt2 = assignment.supervisor2
            room = assignment.room

            # Row for GT1
            r_gt1 = row
            ws.cell(row=r_gt1, column=1, value=stt).alignment = ALIGN_CENTER
            ws.cell(row=r_gt1, column=2, value=gt1.ma_gv).alignment = ALIGN_CENTER
            ws.cell(row=r_gt1, column=3, value=gt1.ho_ten).alignment = ALIGN_LEFT
            ws.cell(row=r_gt1, column=4, value='X').alignment = ALIGN_CENTER
            ws.cell(row=r_gt1, column=5, value='').alignment = ALIGN_CENTER
            ws.cell(row=r_gt1, column=6, value=room.ma_phong).alignment = ALIGN_CENTER

            # Row for GT2
            r_gt2 = row + 1
            ws.cell(row=r_gt2, column=2, value=gt2.ma_gv).alignment = ALIGN_CENTER
            ws.cell(row=r_gt2, column=3, value=gt2.ho_ten).alignment = ALIGN_LEFT
            ws.cell(row=r_gt2, column=4, value='').alignment = ALIGN_CENTER
            ws.cell(row=r_gt2, column=5, value='X').alignment = ALIGN_CENTER

            # Merge STT (col A) and Phòng thi (col F) vertically for 2 rows
            ws.merge_cells(start_row=r_gt1, start_column=1, end_row=r_gt2, end_column=1)
            ws.merge_cells(start_row=r_gt1, start_column=6, end_row=r_gt2, end_column=6)

            # Apply borders + font to all cells in both rows
            for r in (r_gt1, r_gt2):
                for c in range(1, 7):
                    cell = ws.cell(row=r, column=c)
                    cell.border = THIN_BORDER
                    if cell.font == Font():  # only override default font
                        cell.font = FONT_DEFAULT

            # Row heights
            ws.row_dimensions[r_gt1].height = 20
            ws.row_dimensions[r_gt2].height = 20

            row += 2
            stt += 1

    # ── Giám sát table ───────────────────────────────────────────────────

    def _write_giamsat_table(
        self,
        ws,
        page: list[HallwayAssignment],
        start_row: int,
    ):
        """Viết bảng danh sách giám sát hành lang.

        Layout:
            Col A: STT
            Col B: Mã GV
            Col C: Họ và tên
            Col D: Phòng thi được giám sát
        """
        # Column widths
        ws.column_dimensions['A'].width = COL_WIDTH_STT
        ws.column_dimensions['B'].width = COL_WIDTH_MA_GV
        ws.column_dimensions['C'].width = COL_WIDTH_HO_TEN
        ws.column_dimensions['D'].width = COL_WIDTH_PHONG_GS

        # Write table header
        headers = ['STT', 'Mã GV', 'Họ và tên', 'Phòng thi được giám sát']
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col_idx, value=h)
            cell.font = FONT_BOLD
            cell.alignment = ALIGN_CENTER
            cell.border = THIN_BORDER
            cell.fill = HEADER_FILL

        # Write data rows
        row = start_row + 1
        for stt, assignment in enumerate(page, 1):
            sup = assignment.supervisor
            ws.cell(row=row, column=1, value=stt).alignment = ALIGN_CENTER
            ws.cell(row=row, column=2, value=sup.ma_gv).alignment = ALIGN_CENTER
            ws.cell(row=row, column=3, value=sup.ho_ten).alignment = ALIGN_LEFT
            ws.cell(row=row, column=4, value=assignment.display_label).alignment = ALIGN_LEFT

            # Apply borders + font
            for c in range(1, 5):
                cell = ws.cell(row=row, column=c)
                cell.border = THIN_BORDER
                if cell.font == Font():
                    cell.font = FONT_DEFAULT

            ws.row_dimensions[row].height = 20
            row += 1

    # ── Print setup ──────────────────────────────────────────────────────

    def _set_print_area(self, ws):
        """Thiết lập in: A4, portrait, fit to 1 page wide."""
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
        ws.page_setup.fitToPage = True
        ws.page_setup.fitToWidth = 1

    # ── Utility ──────────────────────────────────────────────────────────

    def _chunk(self, lst: list, size: int) -> list[list]:
        """Chia list thành các chunk kích thước *size*."""
        if not lst:
            return [[]]
        return [lst[i:i + size] for i in range(0, len(lst), size)]
