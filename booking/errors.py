"""B 及宿主 JSON 路由共用的业务错误。"""

import sqlite3


ERRORS = {
    "INVALID_JSON": (400, "请求体不是有效的 JSON"),
    "UNAUTHENTICATED": (401, "请重新登录"),
    "FORBIDDEN": (403, "没有执行此操作的权限"),
    "CSRF_INVALID": (403, "页面令牌已失效，请刷新"),
    "NOT_FOUND": (404, "目标不存在"),
    "PAYLOAD_TOO_LARGE": (413, "请求体超过服务端大小限制"),
    "UNSUPPORTED_MEDIA_TYPE": (415, "请使用 application/json"),
    "VALIDATION_ERROR": (422, "请求字段或 ID 不符合约定"),
    "SLOT_CLOSED": (409, "时段已关闭"),
    "SLOT_NOT_BOOKABLE": (409, "时段已开始"),
    "SLOT_OCCUPIED": (409, "时段已被预约"),
    "SLOT_ALREADY_CLOSED": (409, "时段已处于关闭状态"),
    "SLOT_HAS_ACTIVE_BOOKING": (409, "时段仍有有效预约"),
    "SLOT_OVERLAP": (409, "同一器材已有重叠时段"),
    "BOOKING_STATE_CONFLICT": (409, "预约状态已变化，请刷新"),
    "BOOKING_TIME_CONFLICT": (409, "已超过审批截止时间"),
    "BOOKING_IN_PROGRESS": (409, "使用时段内不能取消预约"),
    "DB_BUSY": (503, "数据库繁忙，请刷新后重试"),
    "INTERNAL_ERROR": (500, "服务暂时异常"),
}


class BookingError(Exception):
    def __init__(self, code):
        self.code = code
        self.status, message = ERRORS[code]
        super().__init__(message)


def is_busy(exc):
    code = getattr(exc, "sqlite_errorcode", 0)
    return code & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
