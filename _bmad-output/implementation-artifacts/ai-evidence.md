# AI 使用与关键会话证据

本页汇总四位成员的工具、模型、关键会话、评审和复验来源。正式决策统一保存在[根目录决策日志](../../decision-log.md#四位成员的决策索引)，可按成员追查判断和验证。

| 成员或工作 | 已核实的工具与模型 | 可查证的记录 |
| --- | --- | --- |
| A／组长 · 本轮实验 B | OpenAI Codex，本次会话配置为 `gpt-6.2-sol` | 本页摘录、[提案 CR-B01](../planning-artifacts/sprint-change-proposal-2026-12-11.md)和[故事 2.8 复验](spec-2-8-pending-booking-shortcut.md) |
| A／组长 · 早期规划及 A 模块 | OpenAI Codex。启动检查、PRD、架构、拆故事、冲刺规划及故事 1.4、1.7 与 2.3 的 Build 会话显示模型配置为 `gpt-6.2-sol`。 | [Build 对话与评审原文](build-chat-evidence.md) · [简报工作流记录](../planning-artifacts/briefs/brief-BMAD-2026-12-03/.memlog.md) · [PRD 工作流记录](../planning-artifacts/prds/prd-BMAD-2026-12-03/.memlog.md) · [A 模块 PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) |
| B · 架构、预约回归与交叉评审 | OpenAI Codex，通过 BMAD 架构、实现与代码评审工作流，使用 GitHub 插件核对仓库。下文所摘的方案 A 确认及 12 月 11 日 B 方评审会话配置为 `gpt-6.2-sol`。更早架构回合的精确模型版本待核实。 | [架构工作流记录](../planning-artifacts/architecture/booking/.memlog.md) · [B 架构与预约 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [B 决策与回归 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [B 联调修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) |
| C · 宿主与管理端 | OpenAI Codex，用于 PR 复核、修复补丁和 Git 操作排查。历史模型版本待 C 核对。 | [C 的关键会话与交付证据](#c-的关键会话与交付证据) · [PR #7 修复与复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) |
| D · 我的预约、整站验收与实验 A | SCNet 客户端内置智能体，模型 `SCNet-Max`；BMAD 6.12.4 的 `bmad-build`、`bmad-dev-story`、`bmad-retrospective` 产出规格、实现与回顾。D 记录 27 条，其中 22 条由 D 标为否决或实质修改智能体输出 | [D 的关键会话与交付证据](#d-的关键会话与交付证据) · [D 集成 PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) · [首版验收](acceptance-record-v1.md) · [决策日志](../../decision-log.md) |

## 关键会话摘录

[Build 对话与评审原文](build-chat-evidence.md)保留 A 的实施指示、Codex 的提案与自查，以及 C 要求修改器材查询入口并随后复审通过的 GitHub 原文。

**2026-12-11，变更来源。** 组长说「老师没给具体要求我们就自己做，记得做好相关记录留好证据。」组长另要求完成真实场景、范围外和 AI 证据记录。

**2026-12-11，AI 提议。** Codex 回复「变更选在管理员的日常操作上：从器材管理页一键打开当前器材的待审批预约。」组长授权本组自拟和执行，具体功能由 Codex 拟定。对该功能的组员评审以 GitHub 实际记录为准。

**从提议到验证。** Codex 依据 bmad-correct-course 检查受影响的需求、架构、故事与测试，留下 [b3de8d4 影响分析提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/b3de8d4)。后续提交 [8c3e7a0](https://github.com/lanjiang2121/lab-equipment-booking/commit/8c3e7a0) 仅加入模板链接和专项用例。变更前失败和实现后复验结果见故事 2.8。

**已有人工取舍的证据。** [PR #3 的需求评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3)记录了组员对权限和重约验收的补充。[PR #13 的组长复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)记录了整站复跑。其余成员的原始会话摘录由本人补充。

### B 成员的方案取舍与复验

- **AI 建议（2026-12-05）** 「我的建议是选方案 A：B 维护预约状态服务，C 负责正式管理员入口。」
- **B 人工决定** 「同意A 帮我把决策写入decision.md 接下来 帮我进行实现 完成后放入我们小组的仓库」。B 选择保留故事 2.5 与 2.6 的责任边界。Codex 更新决策记录并扩展管理员旧请求回归，验证重新预约后重放旧取消返回 `409 BOOKING_STATE_CONFLICT`，新预约仍占用。25 项测试通过。 [决策原文](../../decision-log.md#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由) · [已合入的 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8)
- **后续评审（2026-12-11）** Codex 按 B 的交接范围复验 PR #13 的两组锁序及 `503 DB_BUSY`，并在 GitHub 留下三端读取断言的改进建议。另将大写表名旧库漏检、管理页慢请求可切换筛选的复现及修复证据提交到 PR #15。 [B 方真实评审记录](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) · [修复与回归](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)

## C 的关键会话与交付证据

### PR #7 旧数据库兼容性修复

1. **人工评审与会话输入。** A 用早期 SQLite 数据库复现了驳回失败。旧表的状态约束缺少 `REJECTED`，初始化显示成功，随后正式驳回接口返回 `500 INTERNAL_ERROR`。C 在项目对话中请 Codex 复核：「我的PR7根据A的评审修改了一下，你检查一下」。[A 的复现步骤](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#pullrequestreview-6234117591) · [C 的回复](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731)
2. **AI 协助与 C 的取舍。** Codex 协助复核并提供修复补丁。C 采用在建库命令执行数据库结构脚本前检查旧表的方案。遇到不兼容的旧库，命令停止并提示另建演示库，保留原文件。C 在本地通过 `git am` 应用补丁，形成提交 `055c313`。[修复提交与代码差异](https://github.com/lanjiang2121/lab-equipment-booking/commit/055c313e65b9b989a8038f9860188cea4b986597)
3. **测试与人工复审。** 回归测试覆盖 `init-db` 和 `init-db --demo`，检查不兼容旧库在退出前后字节完全一致，并用新库验证驳回成功。C 在 PR 中报告本地 39 项测试通过，A 复审通过。B 随后复现了大写表名仍会漏检的边界，并在独立 PR 补修。[C 的测试反馈](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) · [A 的复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#pullrequestreview-6264023150) · [B 的后续复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)

C 在项目会话中贴出的终端回显节选如下。第一行记录补丁应用，第二行确认本地分支已指向修复提交。远端复审和合并状态可在 [PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) 核对。

```text
Applying: fix: reject legacy booking status schema before initialization
055c313 (HEAD -> codex/c-app-bootstrap) fix: reject legacy booking status schema before initialization
```

### C 的故事与联调记录

| 故事 | 实现与复核 | 证据 |
| --- | --- | --- |
| 1.2、1.3 应用启动与登录 | 四个模块共用 Flask 应用入口、SQLite 数据库和登录会话。用真实请求验证角色跳转、学生登录后预约和退出后访问受保护接口被拒绝。 | [PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [1.2 规格](spec-1-2-app-bootstrap.md) · [1.3 规格](spec-1-3-session-auth.md) |
| 1.5、1.6 器材登记与开放时段 | 在写事务内检查同一器材的时段重叠，允许首尾相接。联调核对管理员开放后学生可预约，管理安排能读到同一时段的占用。 | [PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9) · [1.5 规格](spec-1-5-admin-equipment.md) · [1.6 规格](spec-1-6-admin-slots.md) |
| 2.4、2.6 预约安排与管理操作 | 页面和 API 共用查询，通过、驳回和取消接入 B 的共享状态服务。D 对照「我的预约」验证两端预约 ID、状态和历史记录一致。 | [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [2.4 规格](spec-2-4-admin-booking-schedule.md) · [2.6 规格](spec-2-6-admin-booking-actions.md) · [D 的联调记录](https://github.com/lanjiang2121/lab-equipment-booking/pull/10#issuecomment-7580602891) |
| 2.7 关闭时段 | 关闭与预约共用写事务机制。D 分别验证关闭先取得写锁和预约先取得写锁，逐项核对响应码、时段状态和有效预约数量。 | [2.7 规格](spec-2-7-admin-close-slots.md) · [D 的并发验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) |

### C 的跨模块评审与决策

[PR #18](https://github.com/lanjiang2121/lab-equipment-booking/pull/18) 将 C 的 12 条决策写入[决策日志](../../decision-log.md#d-026-2026-12-04-c-采用统一的应用入口和数据库)（D-026～D-037）。以下三项可对照原始评审复查。

- **器材查询入口（D-035）。** C 在项目会话中提出「#9需要更新什么，你更新一下」。[A 对 #9 的评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/9#pullrequestreview-6234118048)指出合并时需要保留两个模块的路由和共用查询。C 在 [#12 首轮评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6235570552)要求将查询入口移到正式管理页。修订后，双方核对了同一时段 ID，确认关闭后学生列表移除该时段，旧请求返回 `409 SLOT_CLOSED`。[C 复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6274189034) · [A 复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/9#pullrequestreview-6276713910)
- **预约历史（D-036）。** [C 对 #13 的复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6292058918)按预约 ID 比对管理端和「我的预约」。驳回与取消分别保留历史，学生越权访问返回 `403`，原预约状态和占用均保持不变。
- **实验 B（D-037）。** [C 对 #14 的专项评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/14#pullrequestreview-6293821705)确认快捷入口按当前器材和待审批状态筛选，原入口保留。登记或开放时段请求尚未返回时，管理员仍可点击快捷链接离开页面，可能错过操作反馈。[提交前验收](acceptance-record-v1.md#8-提交前验收)将这一点列为后续改进。

**2026-12-12 复验。** 在 [`3ac9cfb`](https://github.com/lanjiang2121/lab-equipment-booking/commit/3ac9cfbfd080d09251cf37ce5f8388c9f04874b2) 的应用和测试文件上，使用 Python 3.13.17 执行 `python -B -m unittest discover -s tests -q`，122 项通过。使用 Node.js 24.22.2 执行 `node --test tests/admin-actions.test.js`，3 项通过。本轮未复跑浏览器用例，浏览器结果见上方提交前验收记录。

## D 的关键会话与交付证据

D 的 6 个故事（3.1–3.6）与整站验收均由 **SCNet 客户端内置智能体**完成，模型版本为 `SCNet-Max`，与仓库 README 的「AI 使用声明与模型版本」一致；原始会话未导出，可按提交、决策日志与 PR 记录核对。工具链是 BMAD 6.12.4：`bmad-build` 产出 `spec-3-1`～`spec-3-6` 并直接落到实现与用例，`bmad-dev-story` 逐故事执行，`bmad-retrospective` 用于交付回顾。每个故事一个提交、规格与代码同提交（D-017）。

### AI 提议被否决或实质修改的四例

| 决策 | AI 的原提议 | D 的判断 | 可查证结果 |
| --- | --- | --- | --- |
| D-003 | 预约状态只保留 PENDING／APPROVED／CANCELLED | 否决，补 `REJECTED` 成四态 | 驳回释放占用且保留历史，见 [状态验收](../../tests/test_acceptance_business_states.py) |
| D-007 | 未登录访问受保护页面断言 303 | 否决自己的断言改为 302，且不为一个断言改动 C 的 `auth.py` | 与 C 的登录跳转一致，见 [决策日志](../../decision-log.md) |
| D-021 | 页面 403 用例用 `str(booking_id)` 断言页面内容 | 否决：初版命中了 CSS 里的 `2rem`，是假失败。改为只断言语义 | [权限验收](../../tests/test_acceptance_permissions.py) 4 例 / 8 subtests |
| D-022 | 以本机跑通测试作为首版验收 | 否决：改为干净克隆按 README 真实启动，记录状态码与跳转 | [首版验收](acceptance-record-v1.md) |

同类的还有 D-023（浏览器用例改用 Playwright 自带 chromium，不依赖本机 Chrome）与 D-024（浏览器用例不进常规回归）。成员分布与累计数量见[根目录决策日志](../../decision-log.md)。D 的记录为 D-001～D-024、D-038～D-040。D 的 27 条中，22 条属于否决或实质修改智能体输出。

### D 的故事与验收证据

| 故事 | 交付 | 证据 |
| --- | --- | --- |
| 3.1 查看本人预约 | `app/me.py`、`me/bookings.html`、`me-bookings.js`，10 例 | 提交 `91f69ca` · [规格](spec-3-1-my-bookings.md) |
| 3.2 取消本人待审批预约 | 页面取消调 B 的 `POST /api/bookings/<id>/cancel`，10 例 | `c1feea1` · [规格](spec-3-2-my-bookings-cancel.md) |
| 3.3 四模块联调 | 开放→查询→提交→查看→取消→重约，2 例；补 C 管理页「查询器材」入口 | `05a658e` · [规格](spec-3-3-four-module-integration.md) |
| 3.4 业务状态 | 九条断言一条一用例，9 例 | `1f9c665` · [规格](spec-3-4-business-state-acceptance.md) |
| 3.5 并发与事务 | 复用 B 的 Barrier 与 trace 锁序手法，6 例 | `0ac90d6` · [规格](spec-3-5-concurrency-acceptance.md) |
| 3.6 权限 | 4 例 / 8 subtests，页面 403 只断言语义 | `7dc21b1` · [规格](spec-3-6-permission-acceptance.md) |
| 浏览器级 | 提交、取消、重约、过期页 409，3 例（自带 chromium） | `1273c67` |

常规回归 119 项 + 98 子断言、浏览器 3 项通过，记录在 [首版验收](acceptance-record-v1.md)；B 复核后补断言的分支复跑为 125 项 + 100 子断言（含对照实验文件）。

### 实验 A · 规划深度对照的执行记录

- **对照范围**：按 D-016 锁定 3.5 与 3.6（都是只读验收、都走现成 HTTP 入口），否掉 3.1+3.5 的一写一读组合，理由是一写一读的工作量与认知负荷不可比。
- **X 路径（完整 BMAD）**：`spec-3-5` → `tests/test_acceptance_concurrency.py`（6 例，`0ac90d6`）；`spec-3-6` → `tests/test_acceptance_permissions.py`（4 例 / 8 subtests，`7dc21b1`）。
- **Y 路径（直接实现）**：另开会话，只投喂需求描述，禁止读取 `_bmad-output/`、`decision-log.md`、`project-context.md` 与 X 的两个用例文件，允许读 `app/` 与其它测试。两个故事各用一次会话完成：`tests/test_concurrent_acceptance.py`（473 行、6 例，6 passed / 2 subtests / 19.21 秒）与 `tests/test_permission_acceptance.py`（422 行、19 例 / 39 subtests，19 passed / 39 subtests / 36.07 秒，Python 3.12.16 / Flask 3.1.3 / pytest 9.2.0），`app/` 一行未改。
- **同口径评审**：两个 Y 产出均走与 X 相同的 review lens，0 条变更请求，只列非阻塞建议（冗余错误码；`sleep(3.4)` 硬编码耦合 `connect` 的 `timeout=3.0`；`INSERT INTO users VALUES` 依赖列顺序）。
- **五项指标**：会话数 1.0/1.0（两故事各一次）、首轮评审通过率 2/2 与 2/2、违反 PC 0/0、与 ADR 冲突 0/0、返工故事数 0/0，差值全为零。
- **结论**：3.5 与 3.6 的「规范」就是 `app/` 里已写好的错误码、事务边界与 `timeout=3.0`，`project-context` 的 PC-03、PC-05、PC-06、PC-08 未提供额外约束；规划产物在这类「实现已完成、只剩验收代码」的故事上边际价值接近零。唯一可见差异在成本维度：3.6 上 Y 自发拆出 19 个用例（X 为 4 例 / 8 subtests），少了故事卡与验收标准的约束，Y 按攻击面自行扩张用例。结论不外推到 3.1、3.2 这类从零实现的故事。
- **测量限制**：同一模型、同一宿主、同日完成；但 Y 可读 `app/` 与其它测试，仓库既有实现构成对照组的知识来源，且 Y 的锁内暂停手法与 X 同构，属该架构下的收敛解，不构成抄袭；单故事样本，不构成统计结论。
- **后续**：B 在 PR #13 复核中要求补齐三端视图断言与整行快照，改动落在 `00ae1b4`；#13 已于 `d5d9faf` 合并，组长以 `6acf74c` 把同一改动录入交付分支，随 #14 合并进入 `main`。决策日志另增 D-038～D-040 三条记录，按成员分段展示，保留原有编号不变。

## 工作流与证据索引

下表保留 AI 介入、人工判断和最终产物之间的对应关系。会话来源以项目记录、参与者自报和仓库证据为准。每个回合的模型版本按当时界面或记录核实。

| 阶段 | AI 介入与人工判断 | 复查入口 |
| --- | --- | --- |
| 分析与范围 | AI 将组长指定的学生和老师角色写入简报，并提出核实实际器材与借用方式。组长提供共享单反作为样例。据组长转述，2026 年 12 月 12 日，当事人使用与示例一致的单反相机完成现场模拟，反馈结果与示例一致并达到预期。简报记载了反馈来源，同时保留日常借用细节的待核实状态。 | [简报工作流记录](../planning-artifacts/briefs/brief-BMAD-2026-12-03/.memlog.md) · [场景与来源](../planning-artifacts/briefs/brief-BMAD-2026-12-03/brief.md#场景走查与真实核实) |
| 需求评审 | PRD 草稿形成后，B 在评审中要求检查不同器材同时间并行、学生直访管理员操作及重放旧取消。定稿将这些边界落到可测试断言。 | [PR #3 原评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3#pullrequestreview-6184932984) · [定稿 PRD](../planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) |
| 架构与并行开发 | 架构工作流记录了从各模块交接到共享契约的过程。B 汇总同一 Flask 应用、SQLite 写事务、有效占用和接口约定。故事用 FR、NFR、AD 和测试回连。 | [架构工作流记录](../planning-artifacts/architecture/booking/.memlog.md) · [架构备选与取舍](../planning-artifacts/architecture/booking/architecture.md#评审取舍) · [史诗与故事](../planning-artifacts/epics.md) |
| 代码评审与联调 | 组长的 AI 辅助复审发现旧库兼容检查在 PR #10 的差异里被移除，恢复护栏及回归用例。D 在 PR #11 记录关闭与预约两种取锁顺序的实际验收。 | [PR #10 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [PR #11 的 D 验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) · [旧库测试](../../tests/test_app_bootstrap.py) |
| 实验 B | 组长授权本组自拟，Codex 拟定模拟要求和可选方案。选择复用预约筛选，保留旧入口，随后记录红灯和绿灯验证。 | [影响分析](../planning-artifacts/sprint-change-proposal-2026-12-11.md) · [故事 2.8 验收](spec-2-8-pending-booking-shortcut.md) · [决策日志](../../decision-log.md) |

### 可核对的用户输入与交接

- **目标用户与样例。** 组长在简报阶段给出的直接输入为「应该面向学生，会有老师作为管理员」。借用方式和相机场景仍需使用者核实，项目简报保留这一证据状态。
- **并行前约束。** 组长提出「因为是合作项目，用什么语言、什么样的框架、接口都应事先规定好」。团队后续将技术版本、会话、状态、接口与错误码写入共享架构和项目规约。 [项目规约](../project-context.md)
- **评审与真实留痕。** D 对故事 2.7 在 GitHub 留下结论「通过」，评论列出两种取锁顺序、冲突响应和数据库终态。组长对 PR #13 的独立复跑记录也可按提交核查。 [D 组员的 GitHub 评论](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888) · [组长复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)

### 组员仍需补充的原始信息

- A、B 的更早工作请按当时会话核对模型。C 的关键会话见上文，历史模型版本待按当时会话核对。D 的模型与工作流见「D 的关键会话与交付证据」，原始会话未导出，可按提交、决策日志与 PR 核对。若阶段内使用多个模型，可按阶段分别记录。
- 每段建议附工作流、对应故事、人工采纳或修改的地方、PR 或提交、验收证据。原始聊天仅保留与作业有关的段落，遮去个人信息、私人素材和凭据。
