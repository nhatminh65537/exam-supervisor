"""
server/app.py — Entry point của TCP socket server.

- Đọc config.ini (port, db_path, ...)
- Gọi db.init_db() nếu DB chưa tồn tại
- Tạo socket, bind, listen
- Loop: accept() → threading.Thread(target=handle_client, args=(conn,))
- handle_client(): đọc frame → dispatch đến đúng handler theo CMD
"""
# TODO: Implement in TASK-12
pass
