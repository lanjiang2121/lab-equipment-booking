---
title: 'D 故事 3.4 整站业务状态与重约验收'
type: 'feature'
created: '2026-12-09'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

用正式入口验证全部状态转换与重约：通过后继续占用、驳回与三种取消后释放、进行中与结束后取消的不同结论、旧取消重放无效、关闭时段的前置条件，以及取消与驳回在「我的预约」中分别保留。

- 每笔状态变化同时核对四处：C 的安排视图、D 的「我的预约」、A 的可约列表、数据库 `bookings` 终态。
- 所有请求经真实登录（`POST /login` + CSRF），不使用测试后门或直接改库。

## 验收断言与证据

| # | 断言要点 | 用例 | 结果 |
| --- | --- | --- | --- |
| 1 | 通过后 C/D 均为 `APPROVED`，乙只见本人，A 不列该时段，乙提交 `409` | `test_01_approval_keeps_occupancy_and_is_visible_everywhere` | 通过 |
| 2 | 驳回后 C/D 为 `REJECTED`，A 重新列出，另一学生 `201 PENDING` 且 ID 不同 | `test_02_rejection_releases_slot_and_allows_a_new_booking` | 通过 |
| 3 | 本人取消待审批、管理员取消待审批、管理员取消已通过，三次都能重约 | `test_03_all_three_cancel_paths_release_the_slot_for_rebooking` | 通过 |
| 4 | 时钟固定在开始瞬间与进行中，管理员取消均 `409 BOOKING_IN_PROGRESS`，状态与占用不变 | `test_04_admin_cancel_is_refused_during_the_slot` | 通过 |
| 5 | 到 `ends_at` 时 D 显示原状态 + 「已结束」；取消后 D 同时显示「已取消」「已结束」，A 仍不列，提交 `409` | `test_05_cancel_at_ends_at_shows_cancelled_and_ended` | 通过 |
| 6 | 旧取消重放 `409 BOOKING_STATE_CONFLICT`，丙提交 `409 SLOT_OCCUPIED`，乙的预约仍唯一有效 | `test_06_replaying_an_old_cancel_cannot_touch_the_new_booking` | 通过 |
| 7 | 关闭从未预约与仅有已取消记录的时段均 `200 CLOSED`，A 不列，提交 `409 SLOT_CLOSED` | `test_07_closing_slots_without_active_bookings` | 通过 |
| 8 | `PENDING` 与 `APPROVED` 占用的时段关闭均 `409 SLOT_HAS_ACTIVE_BOOKING`，时段仍 `OPEN`，状态不变 | `test_08_closing_is_refused_while_bookings_are_active` | 通过 |
| 9 | 同一学生两笔记录分别「已取消」「已驳回」，两条都保留 | `test_09_cancelled_and_rejected_history_stay_separate` | 通过 |

## 结论

九条断言在首次执行中全部通过，未发现 C 的审批/驳回/取消/关闭入口与 B 的提交/取消接口、A 的查询、D 的页面之间的行为差异。状态机与接口契约一致：`PENDING`、`APPROVED` 占用；`CANCELLED`、`REJECTED` 释放；关闭只受有效占用限制；`is_ended` 由 `now >= ends_at` 派生且不改变状态。

## 遗留

- 断言 4、5 的「进行中」「已结束」判定依赖 `unixepoch()` 覆盖，属接口级验证；真实时钟下的浏览器走查仍待执行（与 3.3 的待办合并）。
- 断言 7 的 `409 SLOT_CLOSED` 与断言 5 的 `409 SLOT_NOT_BOOKABLE` 仅断言状态码，未断言 `error.code`；两者在当前实现中都由关闭/过期路径触发，若后续需要精确错误码，可补充断言。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `tests/test_acceptance_business_states.py` | 九条断言的整站验收用例 |
| `app/admin.py` | 被验证的审批、驳回、取消、关闭入口（只读使用，未改动） |
| `app/me.py` | 被验证的「我的预约」视图 |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_acceptance_business_states.py -q
uv run --with flask --with pytest python -m pytest tests --ignore=tests/browser -q
```

结果：3.4 用例 9 passed；全量回归 108 passed、88 subtests passed。