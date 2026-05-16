"""
client/views/main_window.py — Root window của client application.

- CTk root window: title, icon, fixed size từ config
- Frame container: swap giữa upload_view / assign_view / result_view
- Status bar: hiển thị trạng thái kết nối server
- Menu bar (optional): File > Kết nối server, Thoát
"""
import customtkinter as ctk

from client.network.client_socket import ExamClient
from client.views.upload_view import UploadView
from client.views.assign_view import AssignView
from client.views.result_view import ResultView


class MainWindow(ctk.CTk):
    """Root window của Exam Supervisor Client.

    Quản lý:
    - Kết nối socket đến server (ExamClient).
    - Navigation giữa 3 màn hình: Upload → Assign → Result.
    - Status bar hiển thị trạng thái kết nối.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 9999):
        super().__init__()

        # ── Window config ───────────────────────────────────────────────
        self.title("Phân công Giám thị Coi thi")
        self.geometry("900x650")
        self.resizable(False, False)

        # Lưu lại host/port để dùng trong status bar
        self._host = host
        self._port = port

        # ── ExamClient (network layer) ──────────────────────────────────
        self.client = ExamClient(host, port)

        # ── Frame container (stack layout) ──────────────────────────────
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        # Tạo tất cả frames và place chồng lên nhau
        self.frames: dict[str, ctk.CTkFrame] = {}

        for FrameClass in (UploadView, AssignView, ResultView):
            frame = FrameClass(self.container, self)
            self.frames[FrameClass.__name__] = frame
            frame.place(relwidth=1, relheight=1)

        # ── Status bar ──────────────────────────────────────────────────
        self.status_bar = ctk.CTkLabel(
            self,
            text="⚪ Chưa kết nối",
            anchor="w",
            height=28,
            font=ctk.CTkFont(size=12),
        )
        self.status_bar.pack(fill="x", side="bottom", padx=10, pady=(0, 5))

        # ── Startup ─────────────────────────────────────────────────────
        self.show_frame("UploadView")

        # Auto-connect sau 500ms (cho UI kịp render)
        self.after(500, self._try_connect)

    # ── Navigation ──────────────────────────────────────────────────────

    def show_frame(self, name: str) -> None:
        """Hiển thị frame theo tên class.

        Args:
            name: Tên class của frame cần hiển thị
                  ('UploadView', 'AssignView', 'ResultView').

        Raises:
            KeyError: Nếu *name* không tồn tại trong self.frames.
        """
        if name not in self.frames:
            raise KeyError(
                f"Frame '{name}' không tồn tại. "
                f"Các frame hiện có: {list(self.frames.keys())}"
            )
        self.frames[name].tkraise()

    # ── Connection status ───────────────────────────────────────────────

    def update_status(self, connected: bool) -> None:
        """Cập nhật status bar với trạng thái kết nối.

        Thread-safe: dùng self.after(0, ...) để chạy trên main thread.

        Args:
            connected: True nếu đã kết nối đến server.
        """
        def _update():
            if connected:
                self.status_bar.configure(
                    text=f"🟢 Đã kết nối {self._host}:{self._port}",
                    text_color="#4CAF50",
                )
            else:
                self.status_bar.configure(
                    text="🔴 Mất kết nối server",
                    text_color="#F44336",
                )
        self.after(0, _update)

    def _try_connect(self) -> None:
        """Thử kết nối đến server.

        Nếu thất bại, tự động retry sau 5 giây.
        Phương thức này chạy trên main thread (gọi qua self.after).
        """
        ok = self.client.connect()
        self.update_status(ok)

        if not ok:
            # Retry sau 5 giây
            self.after(5000, self._try_connect)
        else:
            # Sau khi kết nối thành công, định kỳ kiểm tra kết nối
            self.after(10000, self._check_connection)

    def _check_connection(self) -> None:
        """Định kỳ kiểm tra trạng thái kết nối."""
        if not self.client.is_connected():
            self.update_status(False)
            self.after(5000, self._try_connect)
        else:
            self.after(10000, self._check_connection)
