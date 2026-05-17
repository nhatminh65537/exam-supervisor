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

from client.controllers.assign_controller import AssignController


class AssignView(ctk.CTkFrame):
    """Màn hình 2: Nhập tham số và yêu cầu phân công."""

    DEFAULT_M = "500"
    DEFAULT_N = "200"
    DEFAULT_UNIT = "Đại học Bách khoa Đà Nẵng"
    DEFAULT_DEPT = "Khoa Công nghệ Thông tin"
    DEFAULT_SESSION = "Học kỳ 2 — Năm học 2024-2025"

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        self.controller = AssignController(self, main_window)
        self._metadata = {}  # Lưu metadata để dùng lại khi "Tạo ca tiếp theo"

        self._build_ui()
        self._apply_defaults()

    # ── Build UI ────────────────────────────────────────────────────────

    def _build_ui(self):
        # Title
        ctk.CTkLabel(
            self,
            text="⚙️ Tạo danh sách phân công",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(30, 10))

        # ── Content frame (centered, max width 600) ─────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=100, pady=(10, 20))

        # m / n inputs row
        mn_frame = ctk.CTkFrame(content, fg_color="transparent")
        mn_frame.pack(fill="x", pady=(0, 5))

        # Left: m
        left_col = ctk.CTkFrame(mn_frame, fg_color="transparent")
        left_col.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(left_col, text="Số cán bộ (m):", anchor="w",
                     font=ctk.CTkFont(size=14)).pack(anchor="w")
        self.m_entry = ctk.CTkEntry(left_col, height=36, font=ctk.CTkFont(size=14))
        self.m_entry.pack(fill="x")
        self.m_entry.bind("<KeyRelease>", lambda e: self.controller.on_mn_changed())

        # Right: n
        right_col = ctk.CTkFrame(mn_frame, fg_color="transparent")
        right_col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(right_col, text="Số phòng (n):", anchor="w",
                     font=ctk.CTkFont(size=14)).pack(anchor="w")
        self.n_entry = ctk.CTkEntry(right_col, height=36, font=ctk.CTkFont(size=14))
        self.n_entry.pack(fill="x")
        self.n_entry.bind("<KeyRelease>", lambda e: self.controller.on_mn_changed())

        # Warning label
        self.warn_label = ctk.CTkLabel(
            content, text="", anchor="w",
            font=ctk.CTkFont(size=13),
        )
        self.warn_label.pack(fill="x", pady=(2, 10))

        # Separator
        ctk.CTkFrame(content, height=1, fg_color="gray").pack(
            fill="x", pady=(5, 10))

        # Metadata fields
        self.unit_entry = self._make_meta_row(content, "Tên đơn vị:")
        self.dept_entry = self._make_meta_row(content, "Phân viện / Khoa:")
        self.session_entry = self._make_meta_row(content, "Học kỳ / Năm học:")

        # Hint label
        ctk.CTkLabel(
            content,
            text="(Server tự đánh số ca — không cần nhập)",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(anchor="w", pady=(2, 10))

        # ── Progress section ────────────────────────────────────────────
        self.progress_frame = ctk.CTkFrame(content, fg_color="transparent")

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame)
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame, text="",
            font=ctk.CTkFont(size=12), text_color="gray",
        )
        self.progress_label.pack(anchor="w", pady=(2, 0))

        # Initially hide progress
        self.progress_frame.pack_forget()

        # ── Buttons ─────────────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))

        self.back_btn = ctk.CTkButton(
            btn_frame, text="← Quay lại", width=120, height=36,
            fg_color="gray", hover_color="#555555",
            command=self.controller.on_back,
        )
        self.back_btn.pack(side="left")

        self.assign_btn = ctk.CTkButton(
            btn_frame, text="Tạo danh sách phân công", width=220, height=36,
            fg_color="#2E7D32", hover_color="#1B5E20",
            command=self.controller.on_assign,
        )
        self.assign_btn.pack(side="right")

    def _make_meta_row(self, parent, label_text):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(3, 3))
        ctk.CTkLabel(row, text=label_text, anchor="w",
                     font=ctk.CTkFont(size=14), width=120).pack(side="left")
        entry = ctk.CTkEntry(row, height=34, font=ctk.CTkFont(size=14))
        entry.pack(side="left", fill="x", expand=True)
        return entry

    # ── Public API ──────────────────────────────────────────────────────

    def get_metadata(self):
        """Trả về dict metadata từ form."""
        return {
            'unit': self.unit_entry.get().strip(),
            'department': self.dept_entry.get().strip(),
            'session_label': self.session_entry.get().strip(),
        }

    def set_metadata(self, metadata: dict):
        """Điền sẵn metadata vào form (dùng khi 'Tạo ca tiếp theo')."""
        self._metadata = metadata
        self.unit_entry.delete(0, "end")
        self.unit_entry.insert(0, metadata.get('unit', ''))
        self.dept_entry.delete(0, "end")
        self.dept_entry.insert(0, metadata.get('department', ''))
        self.session_entry.delete(0, "end")
        self.session_entry.insert(0, metadata.get('session_label', ''))

    def get_m_n(self):
        """Trả về (m, n) đã nhập."""
        try:
            m = int(self.m_entry.get())
        except ValueError:
            m = 0
        try:
            n = int(self.n_entry.get())
        except ValueError:
            n = 0
        return m, n

    def show_progress(self, show: bool = True):
        """Hiện/ẩn progress bar."""
        if show:
            self.progress_frame.pack(
                fill="x", pady=(5, 10), before=self.back_btn.master)
        else:
            self.progress_frame.pack_forget()

    def set_progress(self, pct: float, msg: str = ""):
        """Cập nhật progress bar và label."""
        self.progress_bar.set(pct / 100.0)
        if msg:
            self.progress_label.configure(text=msg)

    def set_warning(self, text: str, color: str = "gray"):
        """Cập nhật warning label."""
        self.warn_label.configure(text=text, text_color=color)

    def set_assign_enabled(self, enabled: bool):
        """Bật/tắt nút Assign."""
        state = "normal" if enabled else "disabled"
        self.assign_btn.configure(state=state)

    def disable_inputs(self):
        """Khóa toàn bộ input trong khi đang phân công."""
        for entry in [self.m_entry, self.n_entry, self.unit_entry,
                      self.dept_entry, self.session_entry]:
            entry.configure(state="disabled")
        self.assign_btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")

    def enable_inputs(self):
        """Mở khóa input sau khi phân công xong."""
        for entry in [self.m_entry, self.n_entry, self.unit_entry,
                      self.dept_entry, self.session_entry]:
            entry.configure(state="normal")
        # Re-validate m/n để set đúng trạng thái nút
        self.controller.on_mn_changed()
        self.back_btn.configure(state="normal")

    def reset(self):
        """Reset toàn bộ form về trạng thái ban đầu (giữ defaults)."""
        self.m_entry.delete(0, "end")
        self.n_entry.delete(0, "end")
        self.unit_entry.delete(0, "end")
        self.dept_entry.delete(0, "end")
        self.session_entry.delete(0, "end")
        self.warn_label.configure(text="")
        self.show_progress(False)
        self.set_progress(0)
        self._metadata = {}
        self._apply_defaults()

    def _apply_defaults(self):
        """Pre-fill các giá trị mặc định khi mở form lần đầu / reset."""
        self.m_entry.insert(0, self.DEFAULT_M)
        self.n_entry.insert(0, self.DEFAULT_N)
        self.unit_entry.insert(0, self.DEFAULT_UNIT)
        self.dept_entry.insert(0, self.DEFAULT_DEPT)
        self.session_entry.insert(0, self.DEFAULT_SESSION)
        # Trigger validation để bật/tắt nút Assign theo m/n mặc định
        self.controller.on_mn_changed()
