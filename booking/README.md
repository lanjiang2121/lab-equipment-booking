# B 模块 · 预约与取消

本模块注册两个学生 JSON 写接口，并向 C 提供审批和管理员取消命令。A 与 B 复用可约判定，C 关闭时段复用占用判定。字段和业务码见[四模块接口约定](../_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)。

## 独立复跑

在仓库根目录运行。需要 CPython 3.12 或更高版本、SQLite 3.38 或更高版本。本次运行环境为 CPython 3.12.3、Flask 3.1.3、SQLite 3.45.1。

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

每个测试新建临时文件库，使用独立请求连接和 Flask 测试会话。竞争结束后用新连接读出终态。测试中的管理员路由只模拟 C 调 B 服务及 C 关闭时段的调用方式。D 仍需在 C 接好登录、A/C/D 页面齐备后，执行真实登录、提交、审批、取消及三端刷新验收。

## 接入同一 Flask 应用

C 负责应用工厂、登录、数据库初始化、样例账号和时段。在宿主工厂配置好 `SECRET_KEY`、同一份 SQLite 文件的绝对路径，并注册 B 一次。

```python
import booking

app.config["DATABASE"] = sqlite_file_absolute_path
booking.init_app(app)
```

登录成功后 C 清除旧会话、写入整数 `session["user_id"]`，生成随机 `session["csrf_token"]` 并通过页面的 `meta[name=csrf-token]` 提供给同源前端。角色从 `users.role` 读取。A、D 请求均发送 `Content-Type: application/json` 和 `X-CSRF-Token`。成功响应为 `{"data":{...}}`，失败为 `{"error":{"code":"...","message":"..."}}`，B 的响应统一带 `Cache-Control: no-store`。

| 调用方 | 方法与路径 | 请求体 | 成功 |
| --- | --- | --- | --- |
| A 选择时段后提交 | `POST /api/bookings` | `{"slot_id":21}` | `201`，返回预约 `id,slot_id,status=PENDING` |
| D 取消本人待审批预约 | `POST /api/bookings/<booking_id>/cancel` | `{}` | `200`，返回相同预约 ID 及 `status=CANCELLED` |

A 遇到 `409` 时保留所选器材并重查时段。D 取消后重查本人预约。重放旧取消请求返回 `409 BOOKING_STATE_CONFLICT`，后来者的预约继续占用。

### 给 A 和 C 的 Python 接口

从 `booking.db` 导入 `get_db` 和 `write_transaction`。A/B/C/D 使用同一请求级 `get_db()`，该连接开启外键并使用 `autocommit=True`；B 注册的 teardown 在请求结束时关闭它。C 也可在请求开始时提供满足同一约定的 `g.db`。初始化脚本需创建[测试契约所用的表、外键及部分唯一索引](../tests/schema.sql)。B 仅读写业务数据，初始化和迁移由 C 统一维护。

| 可从 `booking.service` 导入 | 用法 |
| --- | --- |
| `slot_unavailable_reason(db, slot_id, now_utc)` | A 在同一只读快照内对所有候选时段传入同一个 UTC 整数秒。可约时返回 `None`，否则按关闭、时间、占用顺序返回业务码。不存在的 ID 引发 `BookingError("NOT_FOUND")`。 |
| `has_active_booking(db, slot_id)` | C 关闭时段时，在自己的 `with write_transaction(db)` 块内查目标、校验状态并调用此函数，再更新时段。返回布尔值。 |
| `approve_booking(db, actor_id, booking_id)` | C 审批路由调用一次；待审批变为已通过，仍占用。 |
| `cancel_admin_booking(db, actor_id, booking_id)` | C 管理员取消路由调用一次；在使用时段之外可取消待审批或已通过预约。 |

其中两个管理员命令已包含写事务、数据库角色校验、预约状态和时间校验。C 的 HTTP 层负责按顺序校验会话、角色、CSRF 和请求格式，随后调用命令。例如，C 在自己的蓝图注册：

```python
from booking.errors import BookingError
from booking.http import json_write, path_id
from booking.service import approve_booking

@admin.post("/api/admin/bookings/<booking_id>/approve")
@json_write("ADMIN")
def approve(db, actor, payload, booking_id):
    if payload:
        raise BookingError("VALIDATION_ERROR")
    return approve_booking(db, actor, path_id(booking_id))
```

每个命令以 `BEGIN IMMEDIATE` 取得写锁，然后取一次数据库 UTC 时间，复查角色、归属、状态并提交。取得写锁、执行或提交遇锁竞争时，超过默认三秒等待上限返回 `503 DB_BUSY`，已开启的事务会回滚。其他数据库故障统一记录服务端日志并返回 `500 INTERNAL_ERROR`。预约表使用不复用的整数主键，并在 `slot_id` 上建立仅覆盖 `PENDING`、`APPROVED` 的唯一索引。

## 实现建议与待决项

| 问题 | 本轮联调采用的建议 | 小组需确认 |
| --- | --- | --- |
| Q-02 | 仅开始前可提交和审批。管理员在 `[starts_at, ends_at)` 内不可取消，到结束瞬间可取消。学生可取消本人的待审批预约。服务端存 UTC 整数秒。 | 开始即截止、过期展示、页面是否统一上海时区。 |
| Q-04 | 保留取消行。重约生成新 ID，无驳回命令。 | D 是否展示取消历史、小组是否增加驳回状态。 |
| Q-05 | B 按时段 ID 互斥。C 开放时需在同一写事务内拒绝同一器材的开放区间交集，可允许首尾相邻。 | 若允许交叠开放，先共同确定跨时段占用口径，再调整 A/B 判定与 C 开放服务。 |

## 本次自动化验证

同一时段双提交只落一行，不同器材同一时间各落一行。关闭与预约、审批与本人取消均通过测试信号指定双方先后获锁，各验证两种合法结果。其余用例涵盖旧取消重放、数据库唯一索引、会话角色及归属、CSRF、格式错误、取得锁后的时间边界、管理员在时段外取消、写事务启动及提交超时后的回滚和重试。具体断言与可运行用例见[测试代码](../tests/test_booking.py)。上述结果仅记录 B 模块的自动化验证，小组决议及 D 的整站现场验收由各负责人另行记录。
