---
title: 'D 故事 3.2 在「我的预约」取消'
type: 'feature'
created: '2026-12-08'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

学生可以在「我的预约」取消本人仍在待审批的预约，取消动作调用 B 的正式接口。

- 给定本人有一笔 `PENDING`，页面在该行显示取消入口；`APPROVED`、`REJECTED`、`CANCELLED` 行不显示。
- 给定学生取消本人 `PENDING`，请求携带路径参数 `booking_id` 与有效 `X-CSRF-Token`，返回 `200` 且状态为 `CANCELLED`；刷新后该行显示「已取消」且取消入口消失。
- 给定学生对自己 `APPROVED` 或 `REJECTED` 的预约发起取消，返回 `409 BOOKING_STATE_CONFLICT`，状态与占用不变。
- 给定学生取消他人预约，返回 `403 FORBIDDEN`，原预约仍为 `PENDING` 并继续占用。
- 给定请求缺少或携带错误令牌、未登录、使用管理员会话、目标不存在，分别返回 `403 CSRF_INVALID`、`401 UNAUTHENTICATED`、`403 FORBIDDEN`、`404 NOT_FOUND`，均不改变数据。
- 已结束的 `PENDING` 仍可取消：学生取消不受时间限制，入口不按 `is_ended` 隐藏。

## Review Triage Log

- medium，初稿按「未开始」控制入口可见性。学生取消不受时间限制，已按状态而非时间判定，已结束的待审批仍保留入口。
- low，无 JS 时按钮无法提交且没有说明。已补 `<noscript>` 提示。
- low，冲突后页面会停留在旧状态。`409`/`404` 时展示业务提示并延迟重载，使页面回到数据库的真实状态。
- low，需求未区分「他人预约」和「状态不符」。已按 B 的实际实现分别断言 `403 FORBIDDEN` 与 `409 BOOKING_STATE_CONFLICT`。

## Implementation Notes

- 不新增路由：取消复用 B 的 `POST /api/bookings/<booking_id>/cancel`（`booking/http.py` 的 `json_write("STUDENT")` 已处理会话、角色、CSRF、请求格式与错误体）。D 只负责入口、调用与文案。
- 模板按 `item.status == "PENDING"` 渲染取消按钮，`data-cancel-url` 由 `url_for('booking.cancel', booking_id=item.id)` 生成，避免手拼路径。
- `app/static/me-bookings.js` 用事件委托绑定 `[data-cancel-url]`，`POST` 空 JSON 体、带 `X-CSRF-Token`，15 秒超时；`200` 后整页重载，让服务端重新渲染，避免前端自行维护状态。
- 错误文案直接使用接口返回的 `error.message`，不另建映射表；`409`/`404` 在提示后 1.2 秒重载。
- 取消成功后 3.1 的查询自然反映新状态，页面无需额外接口。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `app/templates/me/bookings.html` | 操作列、取消按钮、错误提示区、`noscript` 提示 |
| `app/static/me-bookings.js` | 取消请求、超时、冲突后重载 |
| `tests/test_me_cancel.py` | 10 个用例：入口可见性、取消成功、冲突、越权、令牌、未登录、管理员、404、no-store |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_me_cancel.py -q
uv run --with flask --with pytest python -m pytest tests -q
```

结果：3.2 用例 10 passed；全量回归 87 passed、84 subtests passed。

## 待办

- 3.3 联调：取消后由另一名学生重新预约，核对可约查询与管理员安排同步。
- 合并后把 `sprint-status.yaml` 中 `3-2-在-我的预约-取消` 置为 `done`。
