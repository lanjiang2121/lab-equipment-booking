# 首版项目回顾

2026-12-11 更新。最终验收快照为 [`6acf74ca`](https://github.com/lanjiang2121/lab-equipment-booking/commit/6acf74caee2e6f9953c1bb7137059f13a888a6b9)，覆盖四模块、实验 B 和 D 的 3.5 补测。实验 A 的对照结果见下文。

## 交付度量

| 度量 | 结果 | 证据 |
| --- | --- | --- |
| 故事数量与状态 | 3 个史诗、21 个故事，提交前验收后均标为 `done`。 | [史诗和故事](_bmad-output/planning-artifacts/epics.md) · [冲刺状态](_bmad-output/implementation-artifacts/sprint-status.yaml) |
| 架构与实现约束 | 7 条架构决策，10 条可检查的实现规则。 | [架构](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [规约](_bmad-output/project-context.md) |
| 需求覆盖 | 12 项功能需求和 2 项非功能需求。权限和状态一致性都有整站用例。 | [PRD](_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) · [验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md) |
| 人机判断 | 当前收录四位成员的 44 条记录。D 记录 27 条，其中成员自标 22 条涉及否决或实质修改。A 的 Build 补记区分了人工约束与智能体自查。 | [决策日志](decision-log.md) |
| 提交前回归 | 122 项常规测试（101 个子测试）、9 项浏览器测试（5 个子测试）和 3 项 Node.js 测试通过。干净快照也通过样例库初始化、登录及权限验证。 | [提交前验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md#8-提交前验收) |

## 实验 A · 规划深度对照

D 在决策 D-016 中把 3.5（并发事务验收）和 3.6（权限验收）列为对照候选，并否掉了 3.1+3.5 的一写一读组合——两者工作量与认知负荷不可比，会污染对照。两条都是只读验收型故事、都走现成 HTTP 入口、都不新增业务代码。 [D-016](decision-log.md#d-016-2026-12-08-实验-a-选题锁定-35-与-36)

| 指标 | 完整 BMAD（X） | 直接实现（Y） | 统一取数口径 |
| --- | --- | --- | --- |
| 平均单故事会话数 | 1.0（3.5、3.6 各 1 次） | 1.0（各 1 次） | 从开工到 done 实际开的会话数 |
| 首轮评审通过率 | 2/2 | 2/2 | 首次 code review 无变更请求的故事数 ÷ 2 |
| 违反 project-context 次数 | 0 | 0 | 按同一评审 lens 计命中的 PC 条目 |
| 与 ADR 冲突的实现次数 | 0 | 0 | 按评审或集成中查实的架构偏离计数 |
| 返工故事数 | 0 | 0 | 置 done 后又被改动过代码的故事数 |

**原始记录。** X 侧：`spec-3-5` → `tests/test_acceptance_concurrency.py`（6 例，`0ac90d6`）、`spec-3-6` → `tests/test_acceptance_permissions.py`（4 例 / 8 subtests，`7dc21b1`）。Y 侧：另开会话，只投喂需求描述，禁止读 `_bmad-output/`、`decision-log.md`、`project-context.md` 与 X 的两个用例文件，允许读 `app/` 与其它测试；各用一次会话完成，产出 `tests/test_concurrent_acceptance.py`（473 行、6 例，6 passed / 2 subtests / 19.21 秒）与 `tests/test_permission_acceptance.py`（422 行、19 例 / 39 subtests，19 passed / 39 subtests / 36.07 秒），`app/` 一行未改。同口径评审：两条均 0 条变更请求，仅非阻塞建议（冗余错误码、`sleep(3.4)` 耦合 `timeout=3.0`、`INSERT INTO users VALUES` 依赖列顺序）。

**差多少。** 五项指标全部为零差值。

**差异来自哪类上下文。** 没有来自需求、架构或项目规约的差异：这两个故事的“规范”就写在 `app/` 里——错误码集合、`BEGIN IMMEDIATE` 短事务边界、`connect(timeout=3.0)`、PC-06 的“先验角色再验 CSRF 与请求体”。对照组读源码就能得到等价信息，`project-context.md` 与 ADR 未提供额外约束。唯一可见的差异在成本维度而不在质量：3.6 上 Y 自发拆出 19 个用例，X 只写 4 例 / 8 subtests，少了故事卡与验收标准的约束，Y 会按攻击面自行扩张用例并多跑约 36 秒。

**按 12 个故事折算。** 两个故事都零收益，按此比例外推无法收回规划投入。但该样只覆盖「实现已完成、只剩验收代码」的故事，不能外推到 3.1、3.2 这类从零实现、需要确定接口与状态边界的故事——那一段本实验未测量。要得出净收益结论，需在实现型故事上再做一次同口径对照。

**测量可信度与限制。** 同一模型、同一宿主、同日完成，符合控制变量要求；但 Y 可读 `app/` 与其它测试，仓库既有实现构成对照组的知识来源，Y 的锁内暂停手法又与 X 同构（`unixepoch` 在 `booking/db.py:40` 可见，属该架构下的收敛解，不构成抄袭），两条路径并非完全独立；样本只有两个故事，不构成统计结论。

## 实验 B · 变更注入

本组最终使用自拟变更 CR-B01 作为实验 B。组长于 2026-12-11 授权开展，2026-12-12 确认以本次实际执行和复验记录作为交付依据。CR-B01 模拟管理员新增「查看本器材待审批」入口。先提交 BMAD 影响分析，再实现并验收。 [提案与模拟原文](_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-11.md)

| 影响项 | 观察结果 |
| --- | --- |
| 需求与故事 | FR-07 新增 AC-07.2。由 2.8 承接，依赖 1.6 与 2.4。原历史查询入口继续可用。 |
| 架构与质量 | 筛选通过现有路由和 SQLite 查询完成。专项用例检验两个器材的隔离、审批后移出、403、登录跳转及读前后数据一致，对应 NFR-01、NFR-02。 |
| 范围取舍 | 接受只读快捷入口，延后工作台与提醒，舍弃改写现有默认筛选。截止前把改动控制在一个模板入口和验收链内。 |
| 工作量与收益 | 提案预估 45–75 分钟，含确认、实施和回归。保留了提交顺序和测试耗时，人时未单独计量。按界面流程，快捷入口省去预约安排页上的一次状态选择和提交。没有用户实地用量数据。 |
| 实际结果 | 基线专项测试因入口缺失而失败，实现后通过。常规回归 121 passed, 101 subtests passed in 36.39s。浏览器回归 8 passed, 3 subtests passed in 18.92s。Node ℹ pass 3，ℹ fail 0。该轮验证后进入 `review`。提交前复验通过，状态已更新为 `done`。 |

[前后测试与复验命令](_bmad-output/implementation-artifacts/spec-2-8-pending-booking-shortcut.md) · [范围取舍](decision-log.md#d-025-2026-12-11-实验-b-保留原预约安排并增加待审批快捷入口)

故事 2.8 已通过 B、C 复核。[提交前验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md#8-提交前验收)同时覆盖待审批入口、B 的慢请求筛选保护及 D 的并发断言补强。

## 已观察到的取舍

- **同一时段抢约。** FR-05 → AD-3、AD-4 → 故事 2.1、3.5 → `test_01_same_slot_race_keeps_exactly_one_pending`。事务在取得写锁后重读状态，部分唯一索引只约束有效预约。两人抢同一时段时，一方成功且另一方得到 409。 [架构](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [并发用例](tests/test_acceptance_concurrency.py)
- **审批驳回。** FR-06、FR-08 → AD-2、AD-4 → 故事 2.6、3.4 → `test_02_rejection_releases_slot_and_allows_a_new_booking`。定稿选择保留 `REJECTED` 记录并释放占用，学生仍能辨认取消与驳回。在 PR #10 复审中恢复了旧库初始化护栏，旧状态约束不兼容时停止并保留原文件。 [PRD 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [状态用例](tests/test_acceptance_business_states.py)
- **规约落实到验收。** PC-07 对应 D-004 的结束边界修正，`ends_at` 到达时派生「已结束」且保留原状态。PC-08 将 `409` 业务冲突和 `503 DB_BUSY` 分开，并用写锁超时用例检查数据库快照。 [决策日志](decision-log.md) · [并发用例](tests/test_acceptance_concurrency.py)

当前证据支持优先为跨模块的状态、权限和并发规则做规划。单次项目观察无法量化净收益。故事更少、成员熟悉域规则且很少变更时，准备文档的投入可能占比更高。下次从开工起随 PR 更新状态，由故事主责记录会话、首次评审和返工证据。
