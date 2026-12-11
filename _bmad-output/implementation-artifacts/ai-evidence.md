# AI 使用与关键会话证据

本页记录可核对的工具、模型和实质工作，供课程验收。会话摘录仅保留项目相关片段。

| 成员或工作 | 已核实的工具与模型 | 可查证的记录 |
| --- | --- | --- |
| A／组长 · 本轮实验 B | OpenAI Codex，本次会话配置为 `gpt-6.2-sol` | 本页摘录、[提案 CR-B01](../planning-artifacts/sprint-change-proposal-2026-12-11.md)和[故事 2.8 复验](spec-2-8-pending-booking-shortcut.md) |
| A／组长 · 早期规划及 A 模块 | 已知使用 Codex。历史模型由该会话记录或成员确认 | [简报工作流记录](../planning-artifacts/briefs/brief-BMAD-2026-12-03/.memlog.md) · [PRD 工作流记录](../planning-artifacts/prds/prd-BMAD-2026-12-03/.memlog.md) · [A 模块 PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) |
| B · 架构与预约 | 具体工具、模型待 B 核实 | [架构工作流记录](../planning-artifacts/architecture/booking/.memlog.md) · [B 架构与预约 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) |
| C · 宿主与管理端 | 具体工具、模型待 C 核实 | [C 宿主 PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [C 管理端 PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) |
| D · 我的预约和验收 | D 在仓库中自报使用 SCNet 客户端与 SCNet-Max | [D 集成 PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) · [首版验收](acceptance-record-v1.md) |

## 关键会话摘录

**2026-12-11，变更来源。** 组长说「老师没给具体要求我们就自己做，记得做好相关记录留好证据。」组长另要求完成真实场景、范围外和 AI 证据记录。

**2026-12-11，AI 提议。** Codex 回复「变更选在管理员的日常操作上：从器材管理页一键打开当前器材的待审批预约。」组长授权本组自拟和执行，具体功能由 Codex 拟定。对该功能的组员评审以 GitHub 实际记录为准。

**从提议到验证。** Codex 依据 bmad-correct-course 检查受影响的需求、架构、故事与测试，留下 [b3de8d4 影响分析提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/b3de8d4)。后续提交 [8c3e7a0](https://github.com/lanjiang2121/lab-equipment-booking/commit/8c3e7a0) 仅加入模板链接和专项用例。变更前失败和实现后复验结果见故事 2.8。

**已有人工取舍的证据。** [PR #3 的需求评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3)记录了组员对权限和重约验收的补充。[PR #13 的组长复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)记录了整站复跑。其余成员的原始会话摘录由本人补充。

## 工作流与证据索引

下表保留 AI 介入、人工判断和最终产物之间的对应关系。会话来源以项目记录、参与者自报和仓库证据为准。每个回合的模型版本按当时界面或记录核实。

| 阶段 | AI 介入与人工判断 | 复查入口 |
| --- | --- | --- |
| 分析与范围 | AI 将组长指定的学生和老师角色写入简报，并提出核实实际器材与借用方式。组长提供共享单反作为样例。简报持续标注真实器材、确认人及痛点待核实。 | [简报工作流记录](../planning-artifacts/briefs/brief-BMAD-2026-12-03/.memlog.md) · [场景与来源](../planning-artifacts/briefs/brief-BMAD-2026-12-03/brief.md#场景走查与真实核实) |
| 需求评审 | PRD 草稿形成后，B 在评审中要求检查不同器材同时间并行、学生直访管理员操作及重放旧取消。定稿将这些边界落到可测试断言。 | [PR #3 原评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3#pullrequestreview-6184932984) · [定稿 PRD](../planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) |
| 架构与并行开发 | 架构工作流记录了从各模块交接到共享契约的过程。B 汇总同一 Flask 应用、SQLite 写事务、有效占用和接口约定。故事用 FR、NFR、AD 和测试回连。 | [架构工作流记录](../planning-artifacts/architecture/booking/.memlog.md) · [架构备选与取舍](../planning-artifacts/architecture/booking/architecture.md#评审取舍) · [史诗与故事](../planning-artifacts/epics.md) |
| 代码评审与联调 | 组长的 AI 辅助复审发现旧库兼容检查在 PR #10 的差异里被移除，恢复护栏及回归用例。D 在 PR #11 记录关闭与预约两种取锁顺序的实际验收。 | [PR #10 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [PR #11 的 D 验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) · [旧库测试](../../tests/test_app_bootstrap.py) |
| 实验 B | 组长授权本组自拟，Codex 拟定模拟要求和可选方案。选择复用预约筛选，保留旧入口，随后记录红灯和绿灯验证。 | [影响分析](../planning-artifacts/sprint-change-proposal-2026-12-11.md) · [故事 2.8 验收](spec-2-8-pending-booking-shortcut.md) · [决策日志](../../decision-log.md) |

### 可核对的用户输入与交接

- **目标用户与样例。** 组长在简报阶段给出的直接输入为「应该面向学生，会有老师作为管理员」。借用方式和相机场景仍需使用者核实，项目简报保留这一证据状态。
- **并行前约束。** 组长提出「因为是合作项目，用什么语言、什么样的框架、接口都应事先规定好」。团队后续将技术版本、会话、状态、接口与错误码写入共享架构和项目规约。 [项目规约](../project-context.md)
- **评审与真实留痕。** D 对故事 2.7 在 GitHub 留下结论「通过」，评论列出两种取锁顺序、冲突响应和数据库终态。组长对 PR #13 的独立复跑记录也可按提交核查。 [D 组员的 GitHub 评论](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) · [组长复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)

### 组员仍需补充的原始信息

- A 的早期工作请按当时会话核对模型。B、C 请分别补充实际使用的工具和模型，附一段对需求、设计或实现有影响的会话摘录或截图。D 的 SCNet-Max 来源为本人声明。若阶段内使用多个模型，可按阶段分别记录。
- 每段建议附工作流、对应故事、人工采纳或修改的地方、PR 或提交、验收证据。原始聊天仅保留与作业有关的段落，遮去个人信息、私人素材和凭据。
