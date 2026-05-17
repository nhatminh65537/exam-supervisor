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

from client.controllers.upload_controller import UploadController


class UploadView(ctk.CTkFrame):
    """Màn hình 1: Upload file XLSX lên server."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window

        # ── Controller ──────────────────────────────────────────────────
        self.controller = UploadController(self, main_window)

        # ── Grid layout ─────────────────────────────────────────────────
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(7, weight=1)  # Preview area mở rộng

        current_row = 0

        # ── Title ───────────────────────────────────────────────────────
        self._title_label = ctk.CTkLabel(
            self,
            text="\U0001F4E4 Upload danh sách",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self._title_label.grid(
            row=current_row, column=0, pady=(30, 5), padx=40, sticky="w"
        )
        current_row += 1

        self._subtitle_label = ctk.CTkLabel(
            self,
            text="Chọn file Excel chứa danh sách cán bộ và phòng thi.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        )
        self._subtitle_label.grid(
            row=current_row, column=0, pady=(0, 15), padx=40, sticky="w"
        )
        current_row += 1

        # ── File picker row ─────────────────────────────────────────────
        file_frame = ctk.CTkFrame(self, fg_color="transparent")
        file_frame.grid(
            row=current_row, column=0, padx=40, pady=(0, 10), sticky="ew"
        )
        file_frame.grid_columnconfigure(0, weight=1)

        self._filepath_entry = ctk.CTkEntry(
            file_frame,
            placeholder_text="Chưa chọn file...",
            height=36,
            font=ctk.CTkFont(size=13),
        )
        self._filepath_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        # Read-only: disable typing nhưng vẫn cho phép copy
        self._filepath_entry.configure(state="disabled")

        self._choose_btn = ctk.CTkButton(
            file_frame,
            text="Chọn file",
            width=110,
            height=36,
            command=self.controller.on_choose_file,
        )
        self._choose_btn.grid(row=0, column=1)

        # Nút Reset DB — đặt cạnh "Chọn file", màu đỏ để tránh bấm nhầm
        self._reset_btn = ctk.CTkButton(
            file_frame,
            text="\U0001F5D1 Reset DB",
            width=110,
            height=36,
            fg_color="#B00020",
            hover_color="#7F0017",
            command=self.controller.on_reset,
        )
        self._reset_btn.grid(row=0, column=2, padx=(8, 0))
        current_row += 1

        # ── Upload button ───────────────────────────────────────────────
        self._upload_btn = ctk.CTkButton(
            self,
            text="\u2B06 Upload lên Server",
            height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.controller.on_upload,
        )
        self._upload_btn.grid(
            row=current_row, column=0, padx=40, pady=(5, 10), sticky="ew"
        )
        current_row += 1

        # ── Progress bar + label ────────────────────────────────────────
        progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        progress_frame.grid(
            row=current_row, column=0, padx=40, pady=(0, 5), sticky="ew"
        )
        progress_frame.grid_columnconfigure(0, weight=1)

        self._progress_bar = ctk.CTkProgressBar(
            progress_frame, height=12, progress_color="#4CAF50"
        )
        self._progress_bar.grid(row=0, column=0, sticky="ew")
        self._progress_bar.set(0)

        self._progress_label = ctk.CTkLabel(
            progress_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            width=80,
            anchor="e",
        )
        self._progress_label.grid(row=0, column=1, padx=(8, 0))
        current_row += 1

        # ── Status message ──────────────────────────────────────────────
        self._status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            wraplength=800,
        )
        self._status_label.grid(
            row=current_row, column=0, padx=40, pady=(0, 5), sticky="w"
        )
        current_row += 1

        # ── Preview area ────────────────────────────────────────────────
        self._preview_frame = ctk.CTkScrollableFrame(
            self,
            label_text="Xem trước nội dung file",
            height=160,
            fg_color=("gray95", "gray13"),
        )
        self._preview_frame.grid(
            row=current_row, column=0, padx=40, pady=(5, 5), sticky="nsew"
        )
        # Khung chứa preview labels bên trong scrollable frame
        self._preview_inner = ctk.CTkFrame(
            self._preview_frame, fg_color="transparent"
        )
        self._preview_inner.pack(fill="both", expand=True, padx=5, pady=5)
        current_row += 1

        # ── Warnings area ───────────────────────────────────────────────
        self._warnings_frame = ctk.CTkScrollableFrame(
            self,
            label_text="",
            height=80,
            fg_color=("gray95", "gray13"),
        )
        self._warnings_frame.grid(
            row=current_row, column=0, padx=40, pady=(0, 5), sticky="ew"
        )
        self._warnings_inner = ctk.CTkFrame(
            self._warnings_frame, fg_color="transparent"
        )
        self._warnings_inner.pack(fill="both", expand=True, padx=5, pady=5)
        # Ẩn warnings frame khi chưa có cảnh báo
        self._warnings_frame.grid_remove()
        current_row += 1

        # ── Stats label ─────────────────────────────────────────────────
        self._stats_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#4CAF50",
        )
        self._stats_label.grid(
            row=current_row, column=0, padx=40, pady=(0, 5), sticky="w"
        )
        current_row += 1

        # ── Next button ─────────────────────────────────────────────────
        self._next_btn = ctk.CTkButton(
            self,
            text="Tiếp theo \u2192",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.controller.on_next,
        )
        self._next_btn.grid(
            row=current_row, column=0, padx=40, pady=(10, 25), sticky="ew"
        )
        current_row += 1

        # ── Initial state ───────────────────────────────────────────────
        self._hide_progress()

    # ── Public API (gọi từ controller) ──────────────────────────────────

    def set_filepath(self, path: str) -> None:
        """Hiển thị đường dẫn file đã chọn trong entry.

        Args:
            path: Đường dẫn tuyệt đối tới file .xlsx.
        """
        self._filepath_entry.configure(state="normal")
        self._filepath_entry.delete(0, "end")
        self._filepath_entry.insert(0, path)
        self._filepath_entry.configure(state="disabled")
        # Reset trạng thái cũ
        self._clear_status()

    def get_filepath(self) -> str:
        """Lấy đường dẫn file hiện tại từ entry.

        Returns:
            Đường dẫn file đã chọn, hoặc '' nếu chưa chọn.
        """
        try:
            return self._filepath_entry.get()
        except Exception:
            # Entry ở trạng thái disabled có thể raise khi gọi .get()
            return ""

    def show_preview(self, preview_data: dict[str, list[list]]) -> None:
        """Hiển thị preview 5 dòng đầu của mỗi sheet.

        Args:
            preview_data: Dict {sheet_name: [[cell, ...], ...]}.
        """
        # Xóa nội dung preview cũ
        for widget in self._preview_inner.winfo_children():
            widget.destroy()

        if not preview_data:
            ctk.CTkLabel(
                self._preview_inner,
                text="(Không đọc được nội dung file)",
                font=ctk.CTkFont(size=12),
                text_color="gray",
            ).pack(anchor="w")
            return

        for sheet_name, rows in preview_data.items():
            # Sheet header
            ctk.CTkLabel(
                self._preview_inner,
                text=f"\u25B6 {sheet_name}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#64B5F6",
            ).pack(anchor="w", pady=(4, 2))

            if not rows:
                ctk.CTkLabel(
                    self._preview_inner,
                    text="  (Sheet rỗng)",
                    font=ctk.CTkFont(size=12),
                    text_color="gray",
                ).pack(anchor="w")
                continue

            # Hiển thị từng dòng (giới hạn 5 dòng)
            for row in rows:
                row_text = " | ".join(str(cell) for cell in row)
                # Cắt bớt nếu quá dài
                if len(row_text) > 120:
                    row_text = row_text[:117] + "..."
                ctk.CTkLabel(
                    self._preview_inner,
                    text=f"  {row_text}",
                    font=ctk.CTkFont(size=11),
                    text_color=("gray30", "gray80"),
                ).pack(anchor="w")

    def set_uploading(self, uploading: bool) -> None:
        """Bật/tắt trạng thái đang upload.

        Args:
            uploading: True để hiển thị progress bar và disable các nút.
        """
        if uploading:
            self._progress_bar.set(0)
            self._progress_label.configure(text="0%")
            self._progress_bar.grid()
            self._progress_label.grid()
            self._choose_btn.configure(state="disabled")
            self._reset_btn.configure(state="disabled")
            self._upload_btn.configure(
                text="\u23F3 Đang upload...", state="disabled"
            )
            self._next_btn.configure(state="disabled")
            self._status_label.configure(text="", text_color="gray")
            self._stats_label.configure(text="")
            self._clear_warnings()
        else:
            self._hide_progress()
            self._choose_btn.configure(state="normal")
            self._reset_btn.configure(state="normal")
            self._upload_btn.configure(
                text="\u2B06 Upload lên Server", state="normal"
            )

    def set_resetting(self, resetting: bool) -> None:
        """Bật/tắt trạng thái đang reset DB.

        Args:
            resetting: True để disable các nút trong lúc gửi RSET.
        """
        if resetting:
            self._choose_btn.configure(state="disabled")
            self._upload_btn.configure(state="disabled")
            self._next_btn.configure(state="disabled")
            self._reset_btn.configure(
                text="⏳ Đang reset...", state="disabled"
            )
            self._status_label.configure(
                text="Đang reset DB...", text_color="gray"
            )
        else:
            self._choose_btn.configure(state="normal")
            self._upload_btn.configure(state="normal")
            self._reset_btn.configure(
                text="\U0001F5D1 Reset DB", state="normal"
            )

    def reset_ui(self) -> None:
        """Đưa toàn bộ UI trở lại trạng thái 'mới' sau khi reset DB thành công."""
        self._filepath_entry.configure(state="normal")
        self._filepath_entry.delete(0, "end")
        self._filepath_entry.configure(state="disabled")

        for widget in self._preview_inner.winfo_children():
            widget.destroy()

        self._clear_status()
        self._hide_progress()

    def update_progress(self, pct: int, msg: str) -> None:
        """Cập nhật thanh tiến độ upload.

        Args:
            pct: Phần trăm (0-100).
            msg: Mô tả trạng thái (vd "Đang gửi... 75%").
        """
        self._progress_bar.set(pct / 100.0)
        self._progress_label.configure(text=f"{pct}%")
        self._status_label.configure(text=msg)

    def show_error(self, message: str) -> None:
        """Hiển thị thông báo lỗi (màu đỏ).

        Args:
            message: Nội dung thông báo lỗi.
        """
        self._status_label.configure(text=message, text_color="#F44336")

    def show_stats(self, text: str) -> None:
        """Hiển thị thống kê sau khi upload thành công.

        Args:
            text: Chuỗi thống kê.
        """
        self._stats_label.configure(text=text, text_color="#4CAF50")

    def show_warnings(self, warnings: list[str]) -> None:
        """Hiển thị danh sách cảnh báo trong khung scrollable.

        Args:
            warnings: Danh sách chuỗi cảnh báo.
        """
        self._clear_warnings()

        if not warnings:
            self._warnings_frame.grid_remove()
            return

        self._warnings_frame.configure(
            label_text=f"\u26A0 Cảnh báo ({len(warnings)})"
        )
        self._warnings_frame.grid()

        for w in warnings:
            ctk.CTkLabel(
                self._warnings_inner,
                text=f"\u2022 {w}",
                font=ctk.CTkFont(size=11),
                text_color="#FF9800",
                wraplength=750,
                justify="left",
            ).pack(anchor="w", pady=(1, 1))

    def enable_next(self, enabled: bool) -> None:
        """Bật/tắt nút "Tiếp theo".

        Args:
            enabled: True để enable nút.
        """
        if enabled:
            self._next_btn.configure(state="normal", text="Tiếp theo \u2192")
        else:
            self._next_btn.configure(state="disabled")

    # ── Private helpers ─────────────────────────────────────────────────

    def _hide_progress(self) -> None:
        """Ẩn thanh tiến độ."""
        self._progress_bar.grid_remove()
        self._progress_label.grid_remove()

    def _clear_status(self) -> None:
        """Xóa các thông báo trạng thái cũ."""
        self._status_label.configure(text="")
        self._stats_label.configure(text="")
        self._clear_warnings()
        self.enable_next(False)

    def _clear_warnings(self) -> None:
        """Xóa danh sách cảnh báo."""
        for widget in self._warnings_inner.winfo_children():
            widget.destroy()
        self._warnings_frame.grid_remove()
