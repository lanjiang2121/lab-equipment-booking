"""供管理员页面和 API 复用的预约安排查询。"""

from .slots import format_utc_time


BOOKING_STATUS_LABELS = {
    "PENDING": "待审批",
    "APPROVED": "已通过",
    "CANCELLED": "已取消",
    "REJECTED": "已驳回",
}


def list_booking_schedule(db, equipment_id=None, status=None):
    conditions, parameters = [], []
    if equipment_id is not None:
        conditions.append("s.equipment_id = ?")
        parameters.append(equipment_id)
    if status is not None:
        conditions.append("b.status = ?")
        parameters.append(status)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    rows = db.execute(
        f"""SELECT b.id, b.student_id, b.slot_id, s.equipment_id, e.name AS equipment_name,
                   s.starts_at, s.ends_at, b.status
            FROM bookings AS b
            JOIN slots AS s ON s.id = b.slot_id
            JOIN equipment AS e ON e.id = s.equipment_id
            {where}
            ORDER BY s.starts_at, b.id""",
        parameters,
    )
    return [
        dict(row, starts_at=format_utc_time(row["starts_at"]), ends_at=format_utc_time(row["ends_at"]))
        for row in rows
    ]
