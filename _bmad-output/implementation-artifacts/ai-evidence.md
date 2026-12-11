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
