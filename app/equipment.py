"""供器材查询和管理员选择器共用的器材数据。"""


def list_equipment(db):
    rows = db.execute(
        "SELECT id, name, description FROM equipment ORDER BY id"
    )
    return [dict(row, status="REGISTERED") for row in rows]
