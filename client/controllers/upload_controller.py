"""
client/controllers/upload_controller.py — Logic cho màn hình Upload.

- Chọn file .xlsx qua CTkFileDialog
- Preview nội dung file (5 dòng đầu mỗi sheet)
- Gọi ExamClient.upload_file_async() với progress callback
- Xử lý response: hiển thị warnings, enable nút "Tiếp theo"
"""
import os

from client.models.dto import UploadResult


class UploadController:
    """Controller điều khiển màn hình Upload (View ↔ Network)."""

    def __init__(self, view, main_window):
        """Khởi tạo controller.

        Args:
            view: UploadView instance (CTkFrame).
            main_window: MainWindow instance (root CTk window).
        """
        self.view = view
        self.window = main_window
        self.client = main_window.client
        self.upload_done = False
        self._selected_filepath: str = ""

    # ── Properties ──────────────────────────────────────────────────────

    @property
    def selected_filepath(self) -> str:
        """Đường dẫn file đã chọn, hoặc '' nếu chưa chọn."""
        return self._selected_filepath

    # ── Public methods ──────────────────────────────────────────────────

    def on_choose_file(self) -> None:
        """Mở hộp thoại chọn file .xlsx và hiển thị preview."""
        import customtkinter as ctk

        path = ctk.filedialog.askopenfilename(
            title="Chọn file danh sách cán bộ & phòng thi",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
        )
        if not path:
            return  # Người dùng cancel

        self._selected_filepath = path
        self.view.set_filepath(path)
        self._show_preview(path)

    def on_upload(self) -> None:
        """Bắt đầu upload file đã chọn lên server."""
        filepath = self._selected_filepath

        if not filepath:
            self.view.show_error("Vui lòng chọn file trước khi upload.")
            return

        if not os.path.isfile(filepath):
            self.view.show_error(f"Không tìm thấy file: {filepath}")
            return

        # Kiểm tra kết nối server
        if not self.client.is_connected():
            self.view.show_error(
                "Chưa kết nối đến server. Vui lòng đợi kết nối hoặc "
                "kiểm tra lại server."
            )
            return

        # Bắt đầu trạng thái uploading
        self.view.set_uploading(True)

        self.client.upload_file_async(
            filepath,
            on_progress=lambda pct, msg: self.view.after(
                0, lambda: self.view.update_progress(pct, msg)
            ),
            on_success=lambda result: self.view.after(
                0, lambda: self._on_upload_success(result)
            ),
            on_error=lambda err: self.view.after(
                0, lambda: self._on_upload_error(err)
            ),
        )

    def on_next(self) -> None:
        """Chuyển sang màn hình AssignView."""
        self.window.show_frame("AssignView")

    def on_reset(self) -> None:
        """Xác nhận và gửi lệnh RSET để xóa toàn bộ dữ liệu DB."""
        from tkinter import messagebox

        if not self.client.is_connected():
            self.view.show_error(
                "Chưa kết nối đến server. Không thể reset."
            )
            return

        confirmed = messagebox.askyesno(
            title="Xác nhận Reset DB",
            message=(
                "Bạn có chắc chắn muốn XÓA TOÀN BỘ dữ liệu trên server?\n\n"
                "Toàn bộ cán bộ, phòng thi, ca thi, lịch sử phân công và "
                "file kết quả sẽ bị xóa vĩnh viễn.\n\n"
                "Hành động này KHÔNG thể hoàn tác."
            ),
            icon="warning",
            default="no",
        )
        if not confirmed:
            return

        self.upload_done = False
        self.view.set_resetting(True)

        self.client.reset_async(
            on_success=lambda payload: self.view.after(
                0, lambda: self._on_reset_success(payload)
            ),
            on_error=lambda err: self.view.after(
                0, lambda: self._on_reset_error(err)
            ),
        )

    # ── Private: callbacks từ background thread ─────────────────────────

    def _on_upload_success(self, result: UploadResult) -> None:
        """Xử lý khi upload hoàn tất (có thể có warnings).

        Được gọi từ main thread (qua self.view.after).
        """
        self.view.set_uploading(False)

        if result.ok:
            self.upload_done = True

            # Hiển thị thống kê
            stats_text = (
                f"✓ Upload thành công — "
                f"Thêm: {result.supervisors_added} cán bộ, "
                f"{result.rooms_added} phòng | "
                f"Cập nhật: {result.supervisors_updated} cán bộ"
            )
            self.view.show_stats(stats_text)

            # Hiển thị warnings nếu có
            if result.warnings:
                self.view.show_warnings(result.warnings)
            else:
                self.view.show_warnings([])

            # Enable nút "Tiếp theo"
            self.view.enable_next(True)
        else:
            # Server trả lỗi
            self.view.show_error(
                result.error_message or "Upload thất bại, lỗi không xác định."
            )

    def _on_upload_error(self, error_msg: str) -> None:
        """Xử lý khi upload gặp lỗi (network, protocol, ...).

        Được gọi từ main thread (qua self.view.after).
        """
        self.view.set_uploading(False)
        self.view.show_error(f"Lỗi upload: {error_msg}")

    def _on_reset_success(self, payload: dict) -> None:
        """Xử lý khi reset DB thành công. Được gọi từ main thread."""
        self.view.set_resetting(False)
        self.view.reset_ui()
        self._selected_filepath = ""

        total = payload.get('total', 0)
        message = payload.get('message') or f"Đã reset DB ({total} bản ghi đã xóa)."
        self.view.show_stats(f"✓ {message}")

    def _on_reset_error(self, error_msg: str) -> None:
        """Xử lý khi reset DB thất bại. Được gọi từ main thread."""
        self.view.set_resetting(False)
        self.view.show_error(f"Lỗi reset: {error_msg}")

    def _show_preview(self, filepath: str) -> None:
        """Đọc file XLSX và hiển thị preview 5 dòng đầu mỗi sheet.

        Chạy đồng bộ trên main thread vì preview thường nhanh.
        Nếu file lớn hoặc parse lâu, có thể chạy trong background thread.
        """
        try:
            import openpyxl

            wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
            sheet_names = wb.sheetnames

            preview_data = {}

            for sn in sheet_names:
                ws = wb[sn]
                rows = []
                for i, row in enumerate(ws.iter_rows(values_only=True)):
                    if i >= 5:  # Chỉ lấy 5 dòng đầu
                        break
                    # Chuyển đổi None → "" cho dễ hiển thị
                    rows.append([cell if cell is not None else "" for cell in row])
                preview_data[sn] = rows

            wb.close()
            self.view.show_preview(preview_data)

        except Exception as e:
            self.view.show_preview({})
            self.view.show_error(f"Không thể đọc file để preview: {e}")
