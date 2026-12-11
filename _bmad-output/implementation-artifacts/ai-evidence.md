# AI 使用与关键会话证据

本页记录可核对的工具、模型和实质工作，供课程验收。会话摘录仅保留项目相关片段。

| 成员或工作 | 已核实的工具与模型 | 可查证的记录 |
| --- | --- | --- |
| A／组长 · 本轮实验 B | OpenAI Codex，本次会话配置为 `gpt-6.2-sol` | 本页摘录、[提案 CR-B01](../planning-artifacts/sprint-change-proposal-2026-12-11.md)和[故事 2.8 复验](spec-2-8-pending-booking-shortcut.md) |
| A／组长 · 早期规划及 A 模块 | 已知使用 Codex。历史模型由该会话记录或成员确认 | [简报工作流记录](../planning-artifacts/briefs/brief-BMAD-2026-12-03/.memlog.md) · [PRD 工作流记录](../planning-artifacts/prds/prd-BMAD-2026-12-03/.memlog.md) · [A 模块 PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) |
| B · 架构、预约回归与交叉评审 | OpenAI Codex，通过 BMAD 架构、实现与代码评审工作流，使用 GitHub 插件核对仓库。下文所摘的方案 A 确认及 12 月 11 日 B 方评审会话配置为 `gpt-6.2-sol`。更早架构回合的精确模型版本待核实。 | [架构工作流记录](../planning-artifacts/architecture/booking/.memlog.md) · [B 架构与预约 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [B 决策与回归 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [B 联调修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) |
| C · 宿主与管理端 | OpenAI Codex，用于 PR 复核、修复补丁和 Git 操作排查。历史模型版本待 C 核对。 | [C 的关键会话与交付证据](#c-的关键会话与交付证据) · [PR #7 修复与复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) |
| D · 我的预约和验收 | D 在仓库中自报使用 SCNet 客户端与 SCNet-Max | [D 集成 PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) · [首版验收](acceptance-record-v1.md) |

## 关键会话摘录

**2026-12-11，变更来源。** 组长说「老师没给具体要求我们就自己做，记得做好相关记录留好证据。」组长另要求完成真实场景、范围外和 AI 证据记录。

**2026-12-11，AI 提议。** Codex 回复「变更选在管理员的日常操作上：从器材管理页一键打开当前器材的待审批预约。」组长授权本组自拟和执行，具体功能由 Codex 拟定。对该功能的组员评审以 GitHub 实际记录为准。

**从提议到验证。** Codex 依据 bmad-correct-course 检查受影响的需求、架构、故事与测试，留下 [b3de8d4 影响分析提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/b3de8d4)。后续提交 [8c3e7a0](https://github.com/lanjiang2121/lab-equipment-booking/commit/8c3e7a0) 仅加入模板链接和专项用例。变更前失败和实现后复验结果见故事 2.8。

**已有人工取舍的证据。** [PR #3 的需求评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3)记录了组员对权限和重约验收的补充。[PR #13 的组长复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)记录了整站复跑。其余成员的原始会话摘录由本人补充。

### B 成员的方案取舍与复验

- **AI 建议（2026-12-05）** 「我的建议是选方案 A：B 维护预约状态服务，C 负责正式管理员入口。」
- **B 人工决定** 「同意A 帮我把决策写入decision.md 接下来 帮我进行实现 完成后放入我们小组的仓库」。B 选择保留故事 2.5 与 2.6 的责任边界。Codex 更新决策记录并扩展管理员旧请求回归，验证重新预约后重放旧取消返回 `409 BOOKING_STATE_CONFLICT`，新预约仍占用。25 项测试通过。 [决策原文](../../decision.md#决策-1--b-维护预约服务c-接入正式管理员入口) · [已合入的 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8)
- **后续评审（2026-12-11）** Codex 按 B 的交接范围复验 PR #13 的两组锁序及 `503 DB_BUSY`，并在 GitHub 留下三端读取断言的改进建议。另将大写表名旧库漏检、管理页慢请求可切换筛选的复现及修复证据提交到 PR #15。 [B 方真实评审记录](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) · [修复与回归](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)

## C 的关键会话与交付证据

### PR #7 旧数据库兼容性修复

1. **人工评审与会话输入。** A 用早期 SQLite 数据库复现了驳回失败。旧表的状态约束缺少 `REJECTED`，初始化显示成功，随后正式驳回接口返回 `500 INTERNAL_ERROR`。C 在项目对话中请 Codex 复核：「我的PR7根据A的评审修改了一下，你检查一下」。[A 的问题复现与 C 的回复](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731)
2. **AI 协助与 C 的取舍。** Codex 协助复核并提供修复补丁。C 采用在建库命令执行数据库结构脚本前检查旧表的方案。遇到不兼容的旧库，命令停止并提示另建演示库，保留原文件。C 在本地通过 `git am` 应用补丁，形成提交 `055c313`。[修复提交与代码差异](https://github.com/lanjiang2121/lab-equipment-booking/commit/055c313e65b9b989a8038f9860188cea4b986597)
3. **测试与人工复审。** 回归测试覆盖 `init-db` 和 `init-db --demo`，检查不兼容旧库在退出前后字节完全一致，并用新库验证驳回成功。C 在 PR 中报告本地 39 项测试通过，A 复审通过。B 随后复现了大写表名仍会漏检的边界，并在独立 PR 补修。[C 的测试反馈](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) · [A 的复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [B 的后续复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)

### C 的故事与联调记录

| 故事 | 实现与复核 | 证据 |
| --- | --- | --- |
| 1.2、1.3 应用启动与登录 | 四个模块共用 Flask 应用入口、SQLite 数据库和登录会话。用真实请求验证角色跳转、学生登录后预约和退出后访问受保护接口被拒绝。 | [PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [1.2 规格](spec-1-2-app-bootstrap.md) · [1.3 规格](spec-1-3-session-auth.md) |
| 1.5、1.6 器材登记与开放时段 | 在写事务内检查同一器材的时段重叠，允许首尾相接。联调核对管理员开放后学生可预约，管理安排能读到同一时段的占用。 | [PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9) · [1.6 规格](spec-1-6-admin-slots.md) |
| 2.4、2.6 预约安排与管理操作 | 页面和 API 共用查询，通过、驳回和取消接入 B 的共享状态服务。D 对照「我的预约」验证两端预约 ID、状态和历史记录一致。 | [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [D 的联调记录](https://github.com/lanjiang2121/lab-equipment-booking/pull/10#issuecomment-7580602891) |
| 2.7 关闭时段 | 关闭与预约共用写事务机制。D 分别验证关闭先取得写锁和预约先取得写锁，逐项核对响应码、时段状态和有效预约数量。 | [2.7 规格](spec-2-7-admin-close-slots.md) · [D 的并发验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) |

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

- A、B 的更早工作请按当时会话核对模型。C 的关键会话见上文，历史模型版本待按当时会话核对。D 的 SCNet-Max 来源为本人声明。若阶段内使用多个模型，可按阶段分别记录。
- 每段建议附工作流、对应故事、人工采纳或修改的地方、PR 或提交、验收证据。原始聊天仅保留与作业有关的段落，遮去个人信息、私人素材和凭据。
