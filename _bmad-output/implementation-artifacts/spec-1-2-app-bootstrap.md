---
title: 'C 故事 1.2 应用启动、建库与样例数据'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

主分支已有预约 B 模块的服务与接口。C 提供一套可启动的 Flask 宿主、正式 SQLite 初始化和样例数据，使四个模块后续使用同一套实例。范围对应 Epic 1 的故事 1.2，实际登录和管理页面归后续故事。

- 给定干净克隆与已配置的会话密钥，按 README 初始化、启动，可访问宿主入口。检查 B 蓝图只注册一次，`DATABASE` 为绝对路径。
- 给定新数据库，用正式初始化命令加载样例后，得到一位管理员、两位学生和一台相机。重复初始化保留已有数据和密码。
- 给定新的正式库，已有有效预约时数据库拒绝第二笔有效预约。已取消或已驳回的旧行可与新预约并存。

</frozen-after-approval>

## Implementation Notes

- 代码基线为 `f47503f00b845f0b1f9684e7293efaa754b61100`。故事来源是 A 的 `codex/sprint-plan` 草稿提交 `3c64d7c51d6bec207d358567ba84c04f825b8cf2` 中的 1.2。
- `app/__init__.py` 注册 `booking.init_app`，复用 `booking/db.py` 的连接及写事务。`app/schema.sql` 维护运行库，与 `tests/schema.sql` 的 B 模块契约对齐。
- `app/bootstrap.py` 提供 `init-db` 与 `--demo`。只在首次新增样例账号时生成并显示其临时密码，保存哈希。`README.md` 记录初始化和启动，`.gitignore` 忽略默认实例目录。
- `tests/test_app_bootstrap.py` 验证宿主、正式初始化与重复执行、有效预约索引，并通过真实 B 路由检查共用数据库。
- A 的 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7` 已包含故事、冲刺计划和状态表。复核后，故事 1.2 的三项验收口径与先前草案一致。PR #5 仍在独立分支评审，状态表随该 PR 合并后再同步。
- 在 Python 3.13.17、SQLite 3.50.4、Flask 3.1.3、Jinja2 3.1.6 环境运行 `python -B -m unittest discover -s tests`，全部 31 项通过，其中 24 项是原有 B 模块测试。另通过 Flask CLI 在临时库运行 `init-db --demo`，启动本地 HTTP 后收到首页 `200`。
- 当前验证覆盖正式初始化与共享数据库，以及用测试会话调用 B 的真实写入口。真实登录与管理员界面属于后续故事，四方联调等待相应模块接入。

## Review Triage Log

- medium，补齐时段时间字段的整数约束。正式库插入非数字文字时触发约束，测试覆盖该结果。
- medium，已有同名但定义不符的有效预约唯一索引时，初始化报错并保留原样。测试用只约束待审批的旧索引复现并验证拒绝。
- low，演示相机通过名称识别。重命名后再次执行初始化可能产生新的同名规则下的演示相机，当前故事和计划中的器材登记接口均无重命名功能，保留首次初始化与原样重跑的语义。
- low，已在 README 区分首页的 Flask HTTP 探测与初始化输出的实际数据库路径。
- medium，已说明需要空库时选用新路径，增加普通初始化仍为空库的验收测试。
- low，已增补使用环境变量配置的工厂测试与真实 CLI 烟雾检查，覆盖 README 启动路径。
