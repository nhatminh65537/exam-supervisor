"""
client/controllers/assign_controller.py — Logic cho màn hình Assign.

- Validate input: m, n > 0, m >= 2*n
- Hiển thị warning realtime nếu m > 5*n
- Gọi ExamClient.assign_async() với progress callback
- Nhận PROG updates → cập nhật progress bar + label
- Xử lý DONE response → chuyển sang ResultView
"""
from tkinter import messagebox

from client.models.dto import AssignResult, ProgressUpdate


class AssignController:
    """Controller cho AssignView — xử lý validation và gọi assign."""

    def __init__(self, view, main_window):
        self.view = view
        self.main_window = main_window
        self._last_metadata: dict | None = None

    # ── Validation ──────────────────────────────────────────────────────

    def on_mn_changed(self):
        """Realtime validation khi người dùng thay đổi m hoặc n."""
        m, n = self.view.get_m_n()

        if m == 0 or n == 0:
            self.view.set_warning("")
            self.view.set_assign_enabled(False)
            return

        if n <= 0:
            self.view.set_warning(
                "❌ n phải là số dương", "red")
            self.view.set_assign_enabled(False)
            return

        if m < 2 * n:
            self.view.set_warning(
                f"❌ m phải ≥ 2×n = {2 * n}", "red")
            self.view.set_assign_enabled(False)
        elif m > 5 * n:
            self.view.set_warning(
                f"⚠ m > 5×n = {5 * n}: quá nhiều cán bộ", "orange")
            self.view.set_assign_enabled(True)
        else:
            self.view.set_warning("✓ Hợp lệ", "green")
            self.view.set_assign_enabled(True)

    # ── Assign ──────────────────────────────────────────────────────────

    def on_assign(self):
        """Gửi yêu cầu phân công lên server."""
        m, n = self.view.get_m_n()
        metadata = self.view.get_metadata()

        # Validate m, n
        if m == 0 or n == 0:
            messagebox.showwarning(
                "Thiếu thông tin", "Vui lòng nhập số cán bộ (m) và số phòng (n).")
            return
        if m < 2 * n:
            messagebox.showwarning(
                "Không hợp lệ",
                f"m ({m}) phải ≥ 2×n = {2 * n}. Vui lòng điều chỉnh lại.")
            return

        # Validate metadata
        if not metadata.get('unit'):
            messagebox.showwarning(
                "Thiếu thông tin", "Vui lòng nhập Tên đơn vị.")
            return
        if not metadata.get('session_label'):
            messagebox.showwarning(
                "Thiếu thông tin", "Vui lòng nhập Học kỳ / Năm học.")
            return

        # Save metadata for "Tạo ca tiếp theo"
        self.view._metadata = metadata
        self._last_metadata = metadata

        # Disable inputs, show progress
        self.view.disable_inputs()
        self.view.show_progress(True)
        self.view.set_progress(0, "Đang kết nối đến server...")

        # Build payload (schema khớp server.SessionMeta.from_dict)
        payload = {
            'm': m,
            'n': n,
            'session_label': metadata['session_label'],
            'institution_name': metadata['unit'],
            'institution_unit': metadata.get('department', ''),
        }

        # Call async
        client = self.main_window.client
        client.assign_async(
            payload=payload,
            on_progress=self._on_progress,
            on_success=self._on_success,
            on_error=self._on_error,
        )

    def _on_progress(self, update: ProgressUpdate):
        """Callback nhận PROG updates từ server (chạy trên background thread)."""
        self.view.after(0, lambda: self._apply_progress(update))

    def _apply_progress(self, update: ProgressUpdate):
        """Cập nhật progress bar trên main thread."""
        self.view.set_progress(update.pct, update.msg)

    def _on_success(self, result: AssignResult):
        """Callback khi server trả về kết quả cuối cùng (background thread)."""
        self.view.after(0, lambda: self._handle_result(result))

    def _handle_result(self, result: AssignResult):
        """Xử lý kết quả phân công trên main thread."""
        self.view.enable_inputs()
        self.view.show_progress(False)

        if not result.ok:
            messagebox.showerror(
                "Lỗi phân công",
                result.error_message or "Phân công thất bại với lỗi không xác định."
            )
            return

        # Show result view with data + form metadata để giữ khi "Tạo ca tiếp theo"
        result_view = self.main_window.frames.get("ResultView")
        if result_view is not None:
            result_view.show_result(result, self._last_metadata)

        self.main_window.show_frame("ResultView")

    def _on_error(self, error_msg: str):
        """Callback khi có lỗi kết nối (background thread)."""
        self.view.after(0, lambda: self._handle_error(error_msg))

    def _handle_error(self, error_msg: str):
        """Xử lý lỗi trên main thread."""
        self.view.enable_inputs()
        self.view.show_progress(False)
        messagebox.showerror("Lỗi kết nối", error_msg)

    # ── Navigation ──────────────────────────────────────────────────────

    def on_back(self):
        """Quay lại màn hình Upload."""
        self.main_window.show_frame("UploadView")

    # ── Download (TASK-17) ──────────────────────────────────────────────

    def on_download(
        self,
        result_id: int,
        save_path: str,
        on_success: callable = None,
        on_error: callable = None,
    ) -> None:
        """Tải file Excel kết quả từ server.

        Args:
            result_id: ID của file kết quả (phancong_result_id hoặc giamsat_result_id).
            save_path: Đường dẫn đầy đủ để lưu file tải về.
            on_success: Callback không tham số, gọi khi tải thành công.
            on_error: Callback(error_msg: str), gọi khi tải thất bại.
        """
        client = self.main_window.client

        def _on_success():
            if on_success:
                self.main_window.after(0, on_success)

        def _on_error(error_msg: str):
            if on_error:
                self.main_window.after(0, lambda: on_error(error_msg))

        client.download_file_async(
            result_id=result_id,
            save_path=save_path,
            on_success=_on_success,
            on_error=_on_error,
        )
