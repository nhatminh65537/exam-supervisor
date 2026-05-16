"""
client/views/upload_view.py — Màn hình 1: Chọn & upload file XLSX.

Widgets:
- Label "Chọn file danh sách (.xlsx)"
- Entry (read-only) hiển thị đường dẫn file
- Button "Chọn file" → CTkFileDialog (*.xlsx)
- Frame preview: 5 dòng đầu mỗi sheet (CTkScrollableFrame)
- Button "Upload lên Server"
- CTkProgressBar (0→100)
- Label trạng thái / warnings
- Button "Tiếp theo →" (enabled sau upload OK)

Implementation: TASK-15
"""
import customtkinter as ctk


class UploadView(ctk.CTkFrame):
    """Màn hình 1: Upload file XLSX lên server."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window

        # Placeholder label
        ctk.CTkLabel(
            self,
            text="📤 Upload danh sách",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(30, 10))

        ctk.CTkLabel(
            self,
            text="Chọn file Excel chứa danh sách cán bộ và phòng thi.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack()

        # TODO: Implement full UI in TASK-15
