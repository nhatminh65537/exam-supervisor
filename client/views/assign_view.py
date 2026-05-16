"""
client/views/assign_view.py — Màn hình 2: Nhập tham số & gọi phân công.

Widgets:
- CTkEntry: m (số cán bộ), n (số phòng)
- CTkEntry: Tên đơn vị, Tên phân viện
- CTkEntry: session_label (vd "Học kỳ I 2023-2024")
- Label warning nếu m > 5*n (realtime)
- Button "Tạo danh sách phân công"
- CTkProgressBar + label tiến trình
- Button "← Quay lại"

Implementation: TASK-16
"""
import customtkinter as ctk


class AssignView(ctk.CTkFrame):
    """Màn hình 2: Nhập tham số và yêu cầu phân công."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window

        # Placeholder label
        ctk.CTkLabel(
            self,
            text="⚙️ Phân công giám thị",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(30, 10))

        ctk.CTkLabel(
            self,
            text="Nhập tham số m (số cán bộ), n (số phòng) và metadata.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack()

        # TODO: Implement full UI in TASK-16
