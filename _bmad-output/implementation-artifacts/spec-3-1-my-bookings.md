---
title: 'D 故事 3.1 查看本人预约、历史及结束标注'
type: 'feature'
created: '2026-12-08'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

学生可以在 `/me/bookings` 页面或 `GET /api/me/bookings` 查看本人的预约，两个入口调用同一个只读查询。

- 给定甲、乙各有预约，当两人各自请求页面或接口时，各自只看到本人的记录；甲的预约被管理员通过后，甲刷新可见状态由「待审批」变为「已通过」。
- 给定同一学生有一笔被本人取消、一笔被管理员驳回，当查询时，两笔都保留，分别显示「已取消」「已驳回」，不合并为一种。
- 给定预约到达 `ends_at`，当查询时，该条显示「已结束」且保留结束前的预约状态；开始时刻之后仍在进行的预约不显示「已结束」。
- 给定学生没有任何预约，当查询时，接口返回 `200` 与空 `data.items`，页面显示空态文案。
- 给定未登录、角色不符或数据库异常，接口按共享错误体返回对应 `error.code`，页面跳转登录或提示不可用，均不泄露他人预约。

## Review Triage Log

- low，初稿把未登录页面跳转断言成 `303`。仓库既有实现（`page_login_required`）与 A 的用例均为 `302`，契约只要求跳转 `/login`，已改为断言 `302`，不改 C 的 `auth.py`。
- low，初稿只断言接口字段，未验证页面转义。已补 `<R&D>` 器材名在页面中被转义的断言，避免直接拼接。
- medium，结束标记的边界容易写成 `starts_at`。已用固定时钟分别验证 `ends_at - 1` 为 false、`ends_at` 为 true，且状态保持 `APPROVED`。

## Implementation Notes

- 基线为 C 的 `3a69a7e`（含 `create_app`、登录、管理员端），D 在其上新增 `me` 蓝图，不改 B 的 `booking/` 与 C 的 `auth.py`。
- 查询只在 `list_my_bookings(db, student_id)` 内取一次 `unixepoch()` 并派生 `is_ended`，页面与接口共用该函数，避免两套口径。
- 状态文案直接复用 `app/admin_bookings.py` 的 `BOOKING_STATUS_LABELS`，不另建映射表；时间格式复用 `app/slots.py` 的 `format_utc_time` 与 `display_slot_period`。
- 排序为 `b.id DESC`；字段与契约一致：`id, slot_id, equipment_id, equipment_name, starts_at, ends_at, status, is_ended`。
- 接口鉴权复用 `require_role(db, actor, "STUDENT")`：未登录 `401 UNAUTHENTICATED`，管理员 `403 FORBIDDEN`。页面用 `page_login_required("STUDENT")`。
- 两个响应都显式设置 `Cache-Control: no-store`。
- 取消入口不在本故事内，留给 3.2；页面当前不渲染取消按钮。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `app/me.py` | `list_my_bookings` 投影、`GET /api/me/bookings`、`GET /me/bookings`、异常降级 |
| `app/templates/me/bookings.html` | 四态 + 已结束标记 + 空态 |
| `app/templates/me/unavailable.html` | 读取失败的兜底页 |
| `app/__init__.py` | 注册 `me` 蓝图（3 行） |
| `tests/test_me_bookings.py` | 10 个用例：归属隔离、四态、结束边界、空态、未登录、管理员、转义、no-store |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_me_bookings.py -q
uv run --with flask --with pytest python -m pytest tests -q
```

结果：3.1 用例 10 passed；全量回归 77 passed、84 subtests passed（含 B 的 24 项、C 的登录与管理员端、A 的器材与提交测试）。

## 待办

- 3.2 在同一页面加入取消入口，复用 B 的 `POST /api/bookings/<booking_id>/cancel`。
- `sprint-status.yaml` 不在本分支，合并到 `main` 后需把 `3-1-查看本人预约-历史及结束标注` 置为 `done`。
