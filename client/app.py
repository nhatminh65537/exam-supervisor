"""
client/app.py — Entry point của client application.

- Đọc client/config.ini
- Khởi tạo customtkinter app với theme từ config
- Tạo MainWindow, khởi động UI loop
"""
import configparser
import os
import sys

# Đảm bảo thư mục gốc dự án nằm trong sys.path để import được
# các package cùng cấp (client, server, shared).
# Hỗ trợ cả 2 cách chạy:
#   python -m client.app          (sys.path[0] = project root)
#   python client/app.py          (sys.path[0] = client/)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import customtkinter as ctk

from client.views.main_window import MainWindow


def load_config() -> dict:
    """Đọc file client/config.ini và trả về dict các thiết lập.

    File config.ini được đặt cùng thư mục với app.py (client/).

    Returns:
        Dict với các key: host, port, window_width, window_height,
        theme, color_theme.

    Raises:
        SystemExit: Nếu file config.ini không tồn tại hoặc không đọc được.
    """
    # Đường dẫn tới client/config.ini (cùng thư mục với file này)
    config_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(config_dir, "config.ini")

    if not os.path.isfile(config_path):
        print(f"[FATAL] Không tìm thấy file cấu hình: {config_path}")
        sys.exit(1)

    cfg = configparser.ConfigParser()
    try:
        cfg.read(config_path, encoding="utf-8")
    except configparser.Error as e:
        print(f"[FATAL] Lỗi đọc file cấu hình: {e}")
        sys.exit(1)

    return {
        "host": cfg.get("server", "host", fallback="127.0.0.1"),
        "port": cfg.getint("server", "port", fallback=9999),
        "window_width": cfg.getint("ui", "window_width", fallback=900),
        "window_height": cfg.getint("ui", "window_height", fallback=650),
        "theme": cfg.get("ui", "theme", fallback="dark"),
        "color_theme": cfg.get("ui", "color_theme", fallback="blue"),
    }


def main():
    """Hàm main — entry point của client application."""
    config = load_config()

    # ── Cấu hình customtkinter ──────────────────────────────────────────
    ctk.set_appearance_mode(config["theme"])       # "dark" hoặc "light"
    ctk.set_default_color_theme(config["color_theme"])  # "blue", "green", ...

    # ── Khởi tạo MainWindow ─────────────────────────────────────────────
    app = MainWindow(
        host=config["host"],
        port=config["port"],
    )

    # Ghi đè window size từ config (nếu khác default 900x650)
    app.geometry(f"{config['window_width']}x{config['window_height']}")

    # ── Chạy UI main loop ───────────────────────────────────────────────
    app.mainloop()


if __name__ == "__main__":
    main()
