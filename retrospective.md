# 首版项目回顾

2026 年 12 月 10 日整理。交付基线复验使用本地整合提交 `1500bd4`，包含已合入的 PR #5、#6、#8 和在审的 PR #13。两项课程实验的资料状态见下文。

## 交付度量

| 度量 | 结果 | 证据 |
| --- | --- | --- |
| 故事数量与状态 | 3 个史诗、20 个故事。12 月 10 日更新时，14 个已合入，D 的 6 个处于评审。 | [史诗和故事](_bmad-output/planning-artifacts/epics.md) · [冲刺状态](_bmad-output/implementation-artifacts/sprint-status.yaml) |
| 架构与实现约束 | 7 条架构决策，10 条可检查的实现规则。 | [架构](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [规约](_bmad-output/project-context.md) |
| 需求覆盖 | 12 项功能需求和 2 项非功能需求。权限和状态一致性都有整站用例。 | [PRD](_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) · [验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md) |
| 人机判断 | 日志收录 24 条，作者标注其中 19 条涉及否决或实质修改。 | [决策日志](decision-log.md) |
| 交付基线回归 | 120 项常规、8 项浏览器和 3 项 Node 测试通过。 | [验收记录第 6 节](_bmad-output/implementation-artifacts/acceptance-record-v1.md#6-组长交叉复验2026-12-10) |

## 实验 A · 规划深度对照

D 在决策 D-016 中把 3.5（并发）和 3.6（权限）列为候选。两条故事都需要真实会话和数据库终态断言，但 3.5 另需协调并发和控制取锁顺序，3.6 需覆盖多个管理入口。候选的等难度和实际分组须由执行者确认。当前可见记录为选题和整站验收，尚缺同一人、同一天、同一宿主和模型下两条路径的全过程记录。 [D-016](decision-log.md#d-016-2026-12-08-实验-a-选题锁定-35-与-36)

| 指标 | 完整 BMAD | 直接实现 | 统一取数口径 |
| --- | --- | --- | --- |
| 平均单故事会话数 | 待补 | 待补 | 从开工到 done 统计实际开的会话数 |
| 首轮评审通过率 | 待补 | 待补 | 首次 code review 无变更请求的故事数 ÷ 本组故事数 |
| 违反 project-context 次数 | 待补 | 待补 | 按同一评审标准计命中的 PC 条目 |
| 与 ADR 冲突的实现次数 | 待补 | 待补 | 按评审或集成中查实的架构偏离计数 |
| 返工故事数 | 待补 | 待补 | 计已经置 done 后又被改动的故事 |

两条路径的实测差值、差异主要来自哪类上下文，以及按 12 个故事折算能否覆盖规划投入，待两组原始记录齐全后分析。整站测试数是交付度量。估算投入和收益时，分别记录实际规划用时和返工用时。

## 实验 B · 变更注入

截至 2026 年 12 月 10 日，组长暂未找到老师给本组的变更原文，待核实。PRD 定稿时加入驳回和历史区分是项目中可追溯的需求变化，见下节。实验 B 的正式影响分析以本组下发原文为输入。

若收到变更，先记录原文、基线和剩余工期，使用 `bmad-correct-course` 对 FR、NFR、ADR、故事和测试逐项分析并重估工作量。小组确认新增、延后或舍弃的范围与理由后，再更新决策日志、产物链及验收证据。

## 已观察到的取舍

- **同一时段抢约。** FR-05 → AD-3、AD-4 → 故事 2.1、3.5 → `test_01_same_slot_race_keeps_exactly_one_pending`。事务在取得写锁后重读状态，部分唯一索引只约束有效预约。两人抢同一时段时，一方成功且另一方得到 409。 [架构](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [并发用例](tests/test_acceptance_concurrency.py)
- **审批驳回。** FR-06、FR-08 → AD-2、AD-4 → 故事 2.6、3.4 → `test_02_rejection_releases_slot_and_allows_a_new_booking`。定稿选择保留 `REJECTED` 记录并释放占用，学生仍能辨认取消与驳回。在 PR #10 复审中恢复了旧库初始化护栏，旧状态约束不兼容时停止并保留原文件。 [PRD 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [状态用例](tests/test_acceptance_business_states.py)
- **规约落实到验收。** PC-07 对应 D-004 的结束边界修正，`ends_at` 到达时派生「已结束」且保留原状态。PC-08 将 `409` 业务冲突和 `503 DB_BUSY` 分开，并用写锁超时用例检查数据库快照。 [决策日志](decision-log.md) · [并发用例](tests/test_acceptance_concurrency.py)

当前证据支持优先为跨模块的状态、权限和并发规则做规划。单次项目观察无法量化净收益。故事更少、成员熟悉域规则且很少变更时，准备文档的投入可能占比更高。下次从开工起随 PR 更新状态，由故事主责记录会话、首次评审和返工证据。
