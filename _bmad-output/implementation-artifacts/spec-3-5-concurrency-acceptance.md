---
title: 'D 故事 3.5 整站并发与事务验收'
type: 'feature'
created: '2026-12-09'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

用独立会话在同一临时库上触发竞争，核对正式入口的响应与提交后的数据是否一致：抢约只成功一笔、通过与本人取消互斥、关闭与预约互斥、写锁超时统一 `503 DB_BUSY` 且数据不变、释放后可重试。

- 竞争由同一 `Barrier` 信号触发，两个请求各用独立测试客户端与独立连接。
- 指定「谁先获写锁」时，先手在 `BEGIN IMMEDIATE` 之后、读取 `unixepoch()` 之前阻塞，后手在尝试 `BEGIN IMMEDIATE` 时通知先手放行，构成确定的锁顺序。
- 每次竞争结束用新连接核对 `slots`、`bookings`，并刷新 A、C、D 三个视图。

## 验收断言与证据

| # | 断言要点 | 用例 | 结果 |
| --- | --- | --- | --- |
| 1 | 同一时段抢约恰为 `201` 与 `409 SLOT_OCCUPIED`；库内与 C 只有胜方一笔 `PENDING`；胜方 D 可见，败方 D 无新增 | `test_01_same_slot_race_keeps_exactly_one_pending` | 通过 |
| 2 | 通过与本人取消竞争：先手 `200`，后手 `409 BOOKING_STATE_CONFLICT`；`APPROVED` 占用、`CANCELLED` 释放 | `test_02a_approval_wins_the_lock`、`test_02b_student_cancel_wins_the_lock` | 通过 |
| 3 | 关闭与预约竞争：关闭先手 `200 CLOSED` + 学生 `409 SLOT_CLOSED`；预约先手 `201 PENDING` + 管理员 `409 SLOT_HAS_ACTIVE_BOOKING` | `test_03a_close_wins_the_lock`、`test_03b_booking_wins_the_lock` | 通过 |
| 4 | 外部连接持有写锁时，提交与关闭均 `503 DB_BUSY`，`slots`/`bookings` 快照不变；释放后重试分别 `201 PENDING`、`200 CLOSED` | `test_04_write_lock_timeout_returns_db_busy_and_data_stays_untouched` | 通过 |
| 5 | 每组竞争后用新连接核对终态并刷新三端 | 已并入上述各用例的尾部断言 | 通过 |

## Implementation Notes

- 竞争手法沿用 B 在 `tests/test_booking.py` 的 `Barrier` + `set_trace_callback` 方案，未另造线程池抢占写法：同一手法已在 `test_same_slot_race` 验证过，重复发明只会引入新的时序不确定性。
- 会话用 `session_transaction` 预置 `user_id` 与 `csrf_token`，不再走登录表单：本故事的变量是写锁顺序，登录属于 3.3、3.6 的验证范围。
- `503 DB_BUSY` 不缩短 `connect(timeout=3.0)` 的生产配置，而是另开一个 `timeout=0` 的连接执行 `BEGIN IMMEDIATE` 持锁，让被测请求自然等满 3 秒超时；两次请求合计约 6 秒，实测整文件 11.27 秒。
- 未改任何生产代码：本故事是只读验收。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `tests/test_acceptance_concurrency.py` | 6 个竞争用例与锁超时用例 |
| `booking/db.py` | 被验证的 `write_transaction` 与 `DB_BUSY` 映射（未改动） |
| `booking/http.py` | 被验证的 503 错误响应（未改动） |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_acceptance_concurrency.py -q
```

结果：6 passed，11.27 秒。断言 1～4 全部通过，未发现与 AD-3、AD-6、AD-7 冲突的实现。

## 待办

- 断言 4 依赖 3 秒的 `busy_timeout`，在更慢的机器上会把用例拖长；若后续 CI 超时，可只在该用例临时调低超时并记录理由。
- 真实浏览器下的双标签页竞争未覆盖，属 3.3 遗留的浏览器走查范围。