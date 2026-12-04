---
title: B 预约与取消
type: feature
created: 2026-12-04
status: done
route: dispatch
context: ['_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
baseline_commit: 72daf543f5586b376e37bad296e7a35e955a409e
---
<frozen-after-approval>

## Intent

在小组 Flask 应用中提供可直接注册的 B 模块，交付两个学生写接口、供 C 调用的审批与管理员取消服务、A/C 可复用的可约与占用判定，以及可复跑的独立连接并发测试。A、C、D 各自持有其页面和集成职责。

## Boundaries & Constraints

沿用七条架构决策、接口约定及已合并简报。Q-02、Q-04、Q-05 的实现建议必须显式标注，禁止把接口示例、架构设计和自动化测试写成组员投票或现场验收。数据库在取得写锁后采样一次服务端 UTC 时间，状态归属和占用都在事务内复查。取消只操作 booking_id，历史行保留。服务端从会话和数据库取身份。

## I/O & Edge-Case Matrix

| 条件与操作 | 预期 |
| --- | --- |
| 两人预约同一开放未来时段 | 一次 201；另一次 409 SLOT_OCCUPIED |
| 同时关闭与预约 | 两种合法结果分别为 CLOSED 无占用、OPEN 有一笔待审批 |
| 审批与学生取消竞争 | 一方生效，失败方收到 BOOKING_STATE_CONFLICT |
| 取消后重约，重放旧取消 | 新行保留占用，旧取消返回冲突 |
| 同一时间预约不同器材 | 两人均成功 |
| 未登录、身份不符或 CSRF 错误 | 在数据变化前返回 401 或 403 |

</frozen-after-approval>

## Code Map

已有 main 只有 README 与简报。B 实现位于 `booking/`，文档位于 `_bmad-output/planning-artifacts/architecture/booking/`。复用 C 附件中的字段、事务和接口约定。

## Tasks & Acceptance

- [x] 新增预约状态服务和两个 Flask 写路由；给定合法学生会话，提交及取消后在同一数据库读到相应终态。
- [x] 提供可供宿主采用的连接、鉴权及错误边界；给定非法请求，拒绝前后数据一致。
- [x] 以临时文件库与两个客户端执行竞争，断言返回结果及数据库终态，记录建议时间边界、重复取消、超时和权限。
- [x] 交付 B 端接入说明。队友可以按 README 复跑测试并确认各自持有的接口。

## Verification

`python -m unittest discover -s tests -v`。


## 评审与复验

回归测试补充了写锁等待期间角色变动、学生在开始瞬间取消本人待审批预约、正文超限返回 413。单时段查询现在使用一条 SQL 同时读取开放与占用。C 端测试适配只验证 B 服务的对接；正式管理员入口的多余字段、资源不存在和重复关闭仍由 C/D 联调验收。