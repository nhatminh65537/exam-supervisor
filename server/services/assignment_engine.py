"""
server/services/assignment_engine.py — Thuật toán phân công giám thị.

Input:  m (số cán bộ), n (số phòng), session_id, db_connection
Output: AssignmentResult(room_assignments, hallway_assignments, warnings)

3 Phase:
  Phase 0: Validate & precheck (EC-P0, EC-P1, feasibility)
  Phase 1: assign_rooms() — 2*n supervisors vào n rooms (C1, C2, C3)
           Fisher-Yates shuffle → validate → guided_assign → relaxed retry
  Phase 2: assign_hallway() — s = m - 2*n supervisors vào hallway (C4, C5)
           Mô hình A (1 người/dãy) hoặc Mô hình B (nhiều người/phòng)
  Phase 3: persist — ghi vào assignment_repo + hallway_repo
"""
# TODO: Implement in TASK-07 & TASK-08
pass
