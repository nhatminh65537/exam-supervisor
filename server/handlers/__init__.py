"""
Server handlers package — Tầng network của server.

Mỗi handler chịu trách nhiệm xử lý một loại command (UPLD, ASGN, DWLD, STAT).
Kế thừa từ BaseHandler để có helper send_response chung.
"""
