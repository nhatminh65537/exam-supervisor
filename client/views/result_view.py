"""
client/views/result_view.py — Màn hình 3: Kết quả phân công & download.

Widgets:
- Status header (✅ hoặc ⚠)
- Stats box: số phòng, giám thị phòng, cán bộ giám sát, tổng ca
- CTkScrollableFrame: danh sách warnings (max 5 dòng hiển thị)
- Button "⬇ Tải DANHSACHPHANCONG.xlsx"
- Button "⬇ Tải DANHSACHGIAMSAT.xlsx"
- Button "← Upload mới"
- Button "+ Tạo ca tiếp theo"

Implementation: TASK-17
"""
import customtkinter as ctk
from tkinter import messagebox

from client.models.dto import AssignResult


class ResultView(ctk.CTkFrame):
    """Màn hình 3: Hiển thị kết quả phân công và download file."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window

        # ── Dữ liệu ─────────────────────────────────────────────────────
        self._result: AssignResult | None = None
        self._last_assign_payload: dict | None = None

        # ── Grid layout ─────────────────────────────────────────────────
        self.grid_columnconfigure(0, weight=1)

        row = 0

        # ── Title ───────────────────────────────────────────────────────
        self._title_label = ctk.CTkLabel(
            self,
            text="✅ Phân công hoàn tất",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self._title_label.grid(row=row, column=0, pady=(25, 5), padx=30, sticky="w")
        row += 1

        # ── Subtitle ────────────────────────────────────────────────────
        self._subtitle_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        )
        self._subtitle_label.grid(row=row, column=0, pady=(0, 15), padx=30, sticky="w")
        row += 1

        # ── Stats box ───────────────────────────────────────────────────
        stats_frame = ctk.CTkFrame(self, fg_color="#2B2B2B", corner_radius=10)
        stats_frame.grid(row=row, column=0, pady=(0, 10), padx=30, sticky="ew")
        stats_frame.grid_columnconfigure(0, weight=1)

        stats_header = ctk.CTkLabel(
            stats_frame,
            text="📊 Thống kê",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        stats_header.grid(row=0, column=0, pady=(12, 8), padx=15, sticky="w")

        self._stats_text = ctk.CTkLabel(
            stats_frame,
            text="",
            font=ctk.CTkFont(size=13),
            justify="left",
            anchor="w",
        )
        self._stats_text.grid(row=1, column=0, pady=(0, 12), padx=15, sticky="w")
        row += 1

        # ── Warnings box ────────────────────────────────────────────────
        self._warn_frame = ctk.CTkFrame(self, fg_color="#2B2B2B", corner_radius=10)
        self._warn_frame.grid(row=row, column=0, pady=(0, 10), padx=30, sticky="ew")
        self._warn_frame.grid_columnconfigure(0, weight=1)

        self._warn_header = ctk.CTkLabel(
            self._warn_frame,
            text="⚠️ Cảnh báo",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#FF9800",
        )
        self._warn_header.grid(row=0, column=0, pady=(12, 4), padx=15, sticky="w")

        self._warn_scroll = ctk.CTkScrollableFrame(
            self._warn_frame,
            height=100,
            fg_color="transparent",
            scrollbar_button_color="#555555",
            scrollbar_button_hover_color="#777777",
        )
        self._warn_scroll.grid(row=1, column=0, pady=(0, 10), padx=10, sticky="ew")
        self._warn_scroll.grid_columnconfigure(0, weight=1)

        self._warn_labels: list[ctk.CTkLabel] = []
        row += 1

        # ── Download buttons ────────────────────────────────────────────
        self._btn_dl_phancong = ctk.CTkButton(
            self,
            text="⬇ Tải DANHSACHPHANCONG.xlsx",
            font=ctk.CTkFont(size=14),
            height=40,
            command=self._on_download_phancong,
            state="disabled",
        )
        self._btn_dl_phancong.grid(row=row, column=0, pady=(10, 5), padx=30, sticky="ew")
        row += 1

        self._btn_dl_giamsat = ctk.CTkButton(
            self,
            text="⬇ Tải DANHSACHGIAMSAT.xlsx",
            font=ctk.CTkFont(size=14),
            height=40,
            command=self._on_download_giamsat,
            state="disabled",
        )
        self._btn_dl_giamsat.grid(row=row, column=0, pady=(0, 15), padx=30, sticky="ew")
        row += 1

        # ── Navigation buttons ──────────────────────────────────────────
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.grid(row=row, column=0, pady=(0, 15), padx=30, sticky="ew")
        nav_frame.grid_columnconfigure(0, weight=1)
        nav_frame.grid_columnconfigure(1, weight=1)

        self._btn_upload_new = ctk.CTkButton(
            nav_frame,
            text="← Upload mới",
            font=ctk.CTkFont(size=14),
            height=38,
            fg_color="#555555",
            hover_color="#666666",
            command=self._on_upload_new,
        )
        self._btn_upload_new.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self._btn_next_session = ctk.CTkButton(
            nav_frame,
            text="+ Tạo ca tiếp theo",
            font=ctk.CTkFont(size=14),
            height=38,
            fg_color="#1E88E5",
            hover_color="#1565C0",
            command=self._on_next_session,
        )
        self._btn_next_session.grid(row=0, column=1, padx=(5, 0), sticky="ew")

    # ── Public API ──────────────────────────────────────────────────────

    def show_result(self, result: AssignResult, assign_payload: dict | None = None) -> None:
        """Hiển thị kết quả phân công lên màn hình.

        Args:
            result: Đối tượng AssignResult từ server.
            assign_payload: Dict payload đã gửi khi gọi assign (m, n, ...),
                            dùng để giữ nguyên metadata khi "Tạo ca tiếp theo".
        """
        self._display(result, assign_payload)

    def display_result(self, result: AssignResult) -> None:
        """Alias cho show_result — tương thích với AssignController.

        Args:
            result: Đối tượng AssignResult từ server.
        """
        self._display(result, None)

    def _display(self, result: AssignResult, assign_payload: dict | None) -> None:
        """Internal: hiển thị kết quả lên UI."""
        self._result = result
        self._last_assign_payload = assign_payload

        # ── Title ───────────────────────────────────────────────────────
        if result.ok and not result.warnings:
            self._title_label.configure(
                text="✅ Phân công hoàn tất",
                text_color="#4CAF50",
            )
        elif result.ok and result.warnings:
            self._title_label.configure(
                text="⚠️ Phân công hoàn tất (có cảnh báo)",
                text_color="#FF9800",
            )
        else:
            self._title_label.configure(
                text="❌ Phân công thất bại",
                text_color="#F44336",
            )

        # ── Subtitle ────────────────────────────────────────────────────
        if result.ok:
            self._subtitle_label.configure(
                text=f"Ca #{result.session_id} đã được tạo thành công."
            )
        else:
            self._subtitle_label.configure(
                text=result.error_message or "Có lỗi xảy ra trong quá trình phân công.",
            )

        # ── Stats ───────────────────────────────────────────────────────
        stats = result.stats or {}
        lines = [
            f"• Số phòng: {stats.get('rooms', 0)}",
            f"• Giám thị phòng: {stats.get('supervisors_assigned', 0)}",
            f"• Cán bộ giám sát: {stats.get('hallway_monitors', 0)}",
            f"• Tổng ca đã tạo: {stats.get('total_sessions', 0)}",
        ]
        self._stats_text.configure(text="\n".join(lines))

        # ── Warnings ────────────────────────────────────────────────────
        # Xoá warning cũ
        for lbl in self._warn_labels:
            lbl.destroy()
        self._warn_labels.clear()

        all_warnings = result.warnings or []

        if all_warnings:
            self._warn_header.configure(text=f"⚠️ Cảnh báo ({len(all_warnings)})")
            for w in all_warnings:
                lbl = ctk.CTkLabel(
                    self._warn_scroll,
                    text=f"• {w}",
                    font=ctk.CTkFont(size=12),
                    justify="left",
                    anchor="w",
                    wraplength=580,
                )
                lbl.grid(pady=(1, 1), padx=5, sticky="w")
                self._warn_labels.append(lbl)
        else:
            self._warn_header.configure(text="⚠️ Cảnh báo (0)")
            placeholder = ctk.CTkLabel(
                self._warn_scroll,
                text="Không có cảnh báo nào.",
                font=ctk.CTkFont(size=12),
                text_color="gray",
            )
            placeholder.grid(pady=(5, 5), padx=5, sticky="w")
            self._warn_labels.append(placeholder)

        # ── Download buttons ────────────────────────────────────────────
        if result.ok:
            self._btn_dl_phancong.configure(state="normal")
            # GIAMSAT có thể rỗng (s=0), nhưng vẫn cho tải nếu có result_id
            self._btn_dl_giamsat.configure(
                state="normal" if result.giamsat_result_id else "disabled"
            )
        else:
            self._btn_dl_phancong.configure(state="disabled")
            self._btn_dl_giamsat.configure(state="disabled")

        # ── Navigation ──────────────────────────────────────────────────
        self._btn_next_session.configure(
            state="normal" if result.ok else "disabled"
        )

    # ── Download handlers ───────────────────────────────────────────────

    def _on_download_phancong(self) -> None:
        """Xử lý tải file DANHSACHPHANCONG.xlsx."""
        if not self._result or not self._result.phancong_result_id:
            messagebox.showwarning(
                "Không có dữ liệu",
                "Không có file phân công để tải.",
            )
            return

        save_path = ctk.filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialfile="DANHSACHPHANCONG.xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Lưu DANHSACHPHANCONG.xlsx",
        )
        if not save_path:
            return  # Người dùng huỷ

        self._btn_dl_phancong.configure(
            text="⏳ Đang tải...",
            state="disabled",
        )

        self.main_window.client.download_file_async(
            result_id=self._result.phancong_result_id,
            save_path=save_path,
            on_success=lambda: self.after(0, lambda: self._on_download_done(
                "DANHSACHPHANCONG.xlsx", save_path
            )),
            on_error=lambda e: self.after(0, lambda: self._on_download_error(
                "DANHSACHPHANCONG.xlsx", e
            )),
        )

    def _on_download_giamsat(self) -> None:
        """Xử lý tải file DANHSACHGIAMSAT.xlsx."""
        if not self._result or not self._result.giamsat_result_id:
            messagebox.showwarning(
                "Không có dữ liệu",
                "Không có file giám sát để tải.",
            )
            return

        save_path = ctk.filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialfile="DANHSACHGIAMSAT.xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Lưu DANHSACHGIAMSAT.xlsx",
        )
        if not save_path:
            return

        self._btn_dl_giamsat.configure(
            text="⏳ Đang tải...",
            state="disabled",
        )

        self.main_window.client.download_file_async(
            result_id=self._result.giamsat_result_id,
            save_path=save_path,
            on_success=lambda: self.after(0, lambda: self._on_download_done(
                "DANHSACHGIAMSAT.xlsx", save_path
            )),
            on_error=lambda e: self.after(0, lambda: self._on_download_error(
                "DANHSACHGIAMSAT.xlsx", e
            )),
        )

    def _on_download_done(self, filename: str, save_path: str) -> None:
        """Callback khi download thành công."""
        messagebox.showinfo(
            "Tải thành công",
            f"Đã lưu {filename} tại:\n{save_path}",
        )
        # Khôi phục nút
        if filename.startswith("DANHSACHPHANCONG"):
            self._btn_dl_phancong.configure(
                text="⬇ Tải DANHSACHPHANCONG.xlsx",
                state="normal",
            )
        else:
            self._btn_dl_giamsat.configure(
                text="⬇ Tải DANHSACHGIAMSAT.xlsx",
                state="normal",
            )

    def _on_download_error(self, filename: str, error_msg: str) -> None:
        """Callback khi download thất bại."""
        messagebox.showerror(
            "Lỗi tải file",
            f"Không thể tải {filename}:\n{error_msg}",
        )
        # Khôi phục nút
        if filename.startswith("DANHSACHPHANCONG"):
            self._btn_dl_phancong.configure(
                text="⬇ Tải DANHSACHPHANCONG.xlsx",
                state="normal",
            )
        else:
            self._btn_dl_giamsat.configure(
                text="⬇ Tải DANHSACHGIAMSAT.xlsx",
                state="normal",
            )

    # ── Navigation handlers ─────────────────────────────────────────────

    def _on_upload_new(self) -> None:
        """Quay về UploadView, reset toàn bộ trạng thái."""
        self._result = None
        self._last_assign_payload = None
        self.main_window.show_frame("UploadView")

    def _on_next_session(self) -> None:
        """Quay về AssignView, giữ nguyên metadata để tạo ca tiếp theo."""
        if self._last_assign_payload:
            # Lưu payload vào AssignView để giữ metadata
            assign_view = self.main_window.frames.get("AssignView")
            if assign_view and hasattr(assign_view, "set_metadata"):
                assign_view.set_metadata(self._last_assign_payload)

        self.main_window.show_frame("AssignView")

    def display_result(self, assign_result):
        """Nhận và hiển thị kết quả phân công từ AssignController.

        Được gọi bởi AssignController._handle_result() sau khi phân công
        thành công.  UI đầy đủ sẽ được implement trong TASK-17.

        Args:
            assign_result: AssignResult DTO từ client.models.dto.
        """
        self._result = assign_result
        # Full display logic sẽ implement trong TASK-17
