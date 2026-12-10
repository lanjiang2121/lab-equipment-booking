---
title: 'C 故事 2.7 管理员关闭时段'
type: 'feature'
created: '2026-12-07'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

管理员在器材时段安排中关闭未被有效预约占用的开放时段。对应故事 2.7、FR-12 和 AC-12.1 至 AC-12.3。

- 给定管理员会话、合法 CSRF 和空 JSON 对象，`POST /api/admin/slots/<slot_id>/close` 可关闭从未预约或仅有失效历史预约的开放时段。返回 `200` 和 `data.id,status`，保留 ID 并更新为 `CLOSED`，预约历史仍可读。学生提交已关闭时段返回 `409 SLOT_CLOSED`。
- 给定仍有待审批或已通过预约的时段，返回 `409 SLOT_HAS_ACTIVE_BOOKING`。到达结束时刻仍按预约状态判断。已关闭优先返回 `409 SLOT_ALREADY_CLOSED`，不存在返回 `404 NOT_FOUND`。失败前后数据一致。
- 给定管理员关闭与学生提交同时触发，关闭检查与更新在共享写事务内执行。关闭先提交则学生失败且无新增预约。预约先提交则关闭失败，时段保持开放与已占用。
- 给定管理页行操作，当前可关闭的时段有关闭入口。成功或状态冲突后按当前器材刷新安排并显示结果，复用预约处理的页面刷新交互。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `f8d901f76656a05aa139f90689cd48fffeba0e32`，验收依据组员 A 的规划 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。
- 正式关闭接口复用管理员鉴权、CSRF、空 JSON 对象和正整数 ID 校验。在共享写锁内复查管理员角色、时段状态和 `has_active_booking` 后更新时段，预约行保持原状。
- 67 项 Python 测试与 3 项 Node.js 测试通过。用正式路由和独立会话分别控制两种写锁先后，检查冲突码、时段状态和预约数量。实际 HTTP 复验关闭成功、预约请求被拒绝、关闭冲突后刷新，以及 2.6 驳回入口的刷新。

## Review Triage Log

- medium，关闭请求处理中，登记器材或开放时段可能先跳转，页面显示旧状态并丢失关闭结果。现暂停相关提交，登记或开放时也暂停关闭。验证两个页面操作先后都不会发出冲突的第二笔请求。
- medium，原有测试依靠 HTML 与单独 GET，无法捕捉提交、反馈和筛选刷新之间的回归。增加执行共享页面脚本的 Node.js 测试，覆盖关闭成功、占用冲突与已有预约驳回。
