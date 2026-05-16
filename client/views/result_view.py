"""
client/views/result_view.py — Màn hình 3: Kết quả phân công & download.

Widgets:
- Label "Phân công hoàn tất ✓" (xanh) hoặc "Cảnh báo" (cam)
- CTkScrollableFrame: danh sách warnings
- Frame thống kê: số phòng, giám thị, giám sát, số ca
- Button "Tải DANHSACHPHANCONG.xlsx"
- Button "Tải DANHSACHGIAMSAT.xlsx"
- Button "Tạo ca mới →"
- Button "Upload danh sách mới →"

Implementation: TASK-17
"""
import customtkinter as ctk


class ResultView(ctk.CTkFrame):
    """Màn hình 3: Hiển thị kết quả phân công và download file."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window

        # Placeholder label
        ctk.CTkLabel(
            self,
            text="📋 Kết quả phân công",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(30, 10))

        ctk.CTkLabel(
            self,
            text="Kết quả sẽ hiển thị ở đây sau khi phân công hoàn tất.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack()

        # TODO: Implement full UI in TASK-17
