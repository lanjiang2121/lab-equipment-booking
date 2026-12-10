---
title: 'C 故事 2.6 管理员处理预约'
type: 'feature'
created: '2026-12-07'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

管理员在 `/admin/bookings` 处理预约后能看到操作结果和最新安排。对应故事 2.6、FR-08、FR-10 和 FR-11。

- 给定管理员会话、有效 CSRF 和空 JSON 对象，分别向 `/api/admin/bookings/<booking_id>/approve`、`/reject`、`/cancel` 发送 POST，正式路由各调用一次 B 的对应命令。成功返回 `200` 和 `data.id,slot_id,status`，状态分别为 `APPROVED`、`REJECTED`、`CANCELLED`。B 的服务拥有写事务和时间校验。
- 给定预约安排页，待审批行提供通过、驳回和取消，已通过行提供取消。操作成功或状态冲突后重新读取当前筛选下的管理安排，保留筛选并显示结果。并发改变状态或时间跨过边界时由服务端返回业务冲突。
- 给定多余字段、无效预约 ID、不存在的预约、学生会话或错误的 CSRF，分别返回对应的 `422`、`404` 或 `403`，拒绝前后的预约与时段数据一致。
- 给定独立的管理员和预约者会话，审批与学生取消同时触发时只有一个请求成功，最终预约状态和占用随胜出的操作一致。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `bf0dd5079ed0168d4402178d9b40165d3e8cd9ca`，故事来自组员 A 的规划 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`，领域命令来自已合并的 B 模块 PR #4。
- 三条 POST 复用 `json_write("ADMIN")` 校验会话、角色和 CSRF。C 校验空 JSON 对象和预约 ID，再调用对应的 B 命令。B 在事务内复查当前状态、权限和时间。
- 页面沿用当前器材与状态筛选。成功或冲突后只刷新预约表和操作按钮，状态变化后不再符合当前筛选的预约由结果提示说明。等候中暂停筛选提交。请求与跟随读取限时 15 秒，刷新失败时提供重新加载入口。
- `python -B -m unittest discover -s tests` 共 62 项通过。实际 HTTP 验证三条成功路径和审批后的同条件刷新。独立前端脚本验证 409 刷新、权限和令牌失效、刷新失败与超时恢复。两个独立会话提交正式审批与学生取消时，响应分别为 `200` 和 `409 BOOKING_STATE_CONFLICT`，最终状态和占用一致。

## Review Triage Log

- medium，提交期间筛选导航可能让新页面读到旧状态。写请求与刷新期间暂停筛选提交，脚本验证结束后恢复。
- medium，写入成功而刷新失败时旧操作区无法继续使用。保留已完成的结果提示，并提供保留筛选条件的重新加载入口。
- medium，等待中缺少反馈且无网络截止时间。页面提示正在处理，同时设置超时恢复。串行提交避免多个刷新结果覆盖当前安排。
- medium，会话角色改变后，`403 FORBIDDEN` 曾保留旧操作区。现在重新加载并由管理页重新鉴权。CSRF 失效时提示重新加载页面。
- medium，仅手动获取结果页面无法验证前端的原筛选刷新。补充实际 HTTP 结合页面脚本及独立 409 脚本复验。
- medium，正式路由最初少测匿名请求和已通过申请的学生取消。补充 401、403、错误请求校验顺序与数据未变断言。
- medium，正式路由少测开始前取消待审批及补位。已验证旧行保留为 `CANCELLED`，另一会话能取得新的预约 ID。
