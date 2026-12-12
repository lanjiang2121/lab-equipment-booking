# 课题组共享器材预约

四人 BMAD 课程项目。首版支持器材与时段查询、预约与取消、管理员开放时段和处理预约，以及查看我的预约。

[GitHub 公开仓库](https://github.com/lanjiang2121/lab-equipment-booking)

## 小组分工

| 编号 | 成员 | 主要职责 | 交付记录 |
| --- | --- | --- | --- |
| A | 江永岚（组长） | 发起项目并统筹分工，主责产品简报、PRD 定稿、史诗与故事拆分、就绪检查及冲刺规划，协调 A 模块与共享接口对齐。实现器材列表、可约时段查询与预约页面（1.4、1.7、2.3），补充模块与浏览器测试。交叉评审 C 管理端并复核旧库兼容，复跑 D 的整站验收。组织实验 B，分析变更影响、实现并验证故事 2.8。汇总四位成员的决策、AI 证据、验收与回顾，整理录屏入口和两版 README，负责最终交付。 | [启动 Issue #1](https://github.com/lanjiang2121/lab-equipment-booking/issues/1) · [简报 #2](https://github.com/lanjiang2121/lab-equipment-booking/pull/2) · [PRD #3](https://github.com/lanjiang2121/lab-equipment-booking/pull/3) · [史诗与冲刺 #5](https://github.com/lanjiang2121/lab-equipment-booking/pull/5) · [实现 #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) · [C 模块复核 #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10#pullrequestreview-6276850853) · [整站复验 #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984) · [实验 B 与交付 #14](https://github.com/lanjiang2121/lab-equipment-booking/pull/14) |
| B | 张建鑫 | 维护共享预约服务与事务，实现提交、学生取消及供管理端调用的审批服务（1.1、2.1、2.2、2.5）。汇总架构与接口约定，复核联调。 | [架构与实现 #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [联调交接 #6](https://github.com/lanjiang2121/lab-equipment-booking/pull/6) · [状态服务复验 #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [联调修复 #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) |
| C | 李绍光 | 负责 Flask 应用入口、数据库初始化、样例数据及登录会话管理（1.2、1.3）。实现管理员器材登记、时段开放与关闭、预约安排查询及审批、驳回和取消功能（1.5、1.6、2.4、2.6、2.7）。负责关闭时段与学生预约的并发控制及旧数据库兼容性修复。参与跨模块接口联调、代码交叉评审及实验 B 专项复验，整理 12 条人机决策记录与 AI 使用证据，完成系统回归复验。 | [应用与登录 #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [器材与时段 #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9) · [预约管理 #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [并发控制 #11](https://github.com/lanjiang2121/lab-equipment-booking/pull/11) · [12 条决策 #18](https://github.com/lanjiang2121/lab-equipment-booking/pull/18) · [联调与复验证据 #24](https://github.com/lanjiang2121/lab-equipment-booking/pull/24) · [C 的会话与联调记录](_bmad-output/implementation-artifacts/ai-evidence.md#c-的关键会话与交付证据) |
| D | 陈晋松 | 实现「我的预约」和学生取消入口（3.1、3.2）。负责四模块首次联调与整站业务状态、并发、权限验收（3.3–3.6），编写首版验收记录，执行实验 A 的规划深度对照并整理对照结果，维护 D 的故事规格与决策记录。 | [PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) · [决策日志 27 条](decision-log.md#四位成员的决策索引) · [首版验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md#8-提交前验收) · [实验 A 回顾](retrospective.md#实验-a--规划深度对照) · [故事规格 3.3–3.6](_bmad-output/implementation-artifacts/spec-3-3-four-module-integration.md) · [AI 与模型证据](_bmad-output/implementation-artifacts/ai-evidence.md#d-的关键会话与交付证据) · [演示录屏 #20](https://github.com/lanjiang2121/lab-equipment-booking/pull/20) |

### 早期规划与交接

| 记录 | 主责 | 产物与贡献 |
| --- | --- | --- |
| [Issue #1](https://github.com/lanjiang2121/lab-equipment-booking/issues/1) | A · 江永岚 | 建立组员分工草案，提出时段冲突、取消权限等讨论项，写明首次联调闭环。 |
| [PR #2](https://github.com/lanjiang2121/lab-equipment-booking/pull/2) | A · 江永岚 | 起草一页产品简报，界定目标用户、首版边界与本地验收。 |
| [PR #3](https://github.com/lanjiang2121/lab-equipment-booking/pull/3) | A · 江永岚，B 参与评审 | 主导首版 PRD 定稿，协调确认时段边界和预约状态。根据 B 的评审补入旧取消重放、不同器材同时段和学生直访管理入口的验收。 |
| [PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) | B · 张建鑫 | 汇总七条架构决策与接口约定，交付共享预约、取消、状态服务及事务测试。 |
| [PR #5](https://github.com/lanjiang2121/lab-equipment-booking/pull/5) | A · 江永岚 | 基于定稿 PRD 和共享架构，将首版拆成「器材与时段」「预约与审批」「我的预约与集成验收」三个史诗、20 条故事。为每条故事明确主责、依赖与可测试断言，确定 14 个首次联调必需项。完成就绪检查并提交冲刺计划和初始状态。实验 B 后新增故事 2.8，最终共 21 条。 |
| [PR #6](https://github.com/lanjiang2121/lab-equipment-booking/pull/6) | B · 张建鑫 | 在预约模块说明中补齐 A、C、D 接入所需的共享数据库、接口与 ID、事务边界、冲突码和联调步骤。 |

A 在交付阶段汇集四位成员的规划与实施文件，整理 README 的交付索引，将决策日志、整站验收、AI 使用证据、实验 A/B 回顾和演示录屏汇入同一仓库。[最终交付 PR #14](https://github.com/lanjiang2121/lab-equipment-booking/pull/14)

A 在拆故事时逐条对照已有 B 模块、架构主干和接口契约。就绪检查将 B 的四项已合入能力和 24 项模块测试记入基线，正式登录与四模块联调留给后续真实验证。[史诗与故事](_bmad-output/planning-artifacts/epics.md) · [冲刺计划与就绪检查](_bmad-output/planning-artifacts/sprint-plan.md) · [四位成员的决策索引](decision-log.md#四位成员的决策索引)

### 小组线下会议

2026 年 12 月 4 日，小组线下会议现场。器材借用的现场模拟于 12 月 12 日进行，结果见[产品简报](_bmad-output/planning-artifacts/briefs/brief-BMAD-2026-12-03/brief.md#场景走查与真实核实)。

![2026 年 12 月 4 日小组线下会议](_bmad-output/implementation-artifacts/team-meeting-2026-12-04.jpg)

## 首次联调目标

管理员开放时段，成员查看并预约，在「我的预约」看到记录，取消后另一位成员可以预约该时段。

## BMad 工作流

使用 BMad Method 6.12.4。Windows 用户如需在 Codex 中运行 BMad，请在仓库根目录执行：

```powershell
npx.cmd --yes bmad-method@6.12.4 install --yes --modules bmm --tools codex --communication-language 'Chinese (Simplified)' --document-output-language 'Chinese (Simplified)'
```

在 Codex 中打开此仓库目录，运行 `$bmad-help`。BMad 规划与实施产物写入 `_bmad-output/`，按实际进度随对应 PR 提交。

## 我和 BMAD 智能体的交互过程

以下由江永岚、李绍光和陈晋松分别记录如何向智能体说明需求、评审实现并验证结果。

### A · 江永岚（组长）

1. **启动与需求。** 先用 bmad-help 检查已有产物，再以产品简报进入快速 PRD。我提供学生和管理员两种角色、首版范围与验收重点。B 在评审中指出三项遗漏，我据此将旧取消请求重放、不同器材同时段预约、学生直接请求管理员入口补入验收条件。[简报 PR #2](https://github.com/lanjiang2121/lab-equipment-booking/pull/2) · [PRD 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3#pullrequestreview-6184932984)
2. **架构与拆分。** 把定稿 PRD、B 汇总的共用架构和接口约定交给拆故事与冲刺规划工作流。我确认 3 个史诗、20 条初始故事和 14 个首次联调必需项，请智能体保留主责、依赖和可测试断言，并明确区分 B 模块测试和四模块联调的进度。[架构 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [规划 PR #5](https://github.com/lanjiang2121/lab-equipment-booking/pull/5)
3. **开发与人工评审。** 用 bmad-build 实现 A 的故事 1.4、1.7 和 2.3。我要求沿用共享接口，预约冲突时刷新时段并由学生重选。C 发现初版查询链接只在临时落地页，请求将它移到管理员实际进入的页面。修订后复查了管理员入口与关闭时段后的学生查询结果。[Build 对话和原始评审](_bmad-output/implementation-artifacts/build-chat-evidence.md) · [对应决策](decision-log.md#d-035-2026-12-10-c-对器材查询联调先要求修改后接受)
4. **变更与验收。** 实验 B 使用小组自拟的 CR-B01。我先用 bmad-correct-course 核对影响，再实现和验证 2.8「查看当前器材的待审批预约」。D 完成实验 A 对照与整站验收，我汇总四位成员的产物。最终 21 条故事均完成。C 后续复验通过 122 项 Python 测试和 3 项管理页 JavaScript 测试。[项目回顾](retrospective.md) · [C 的复验](https://github.com/lanjiang2121/lab-equipment-booking/pull/24)

### C · 李绍光

1. **架构与接口。** 我先整理四个模块共用的接口约定和 7 条架构决策草稿，交给 B 在 `bmad-architecture` 工作流中汇总。我和 B 约定，管理员端与学生端共用一套预约服务，审批、驳回和取消都由同一处校验预约状态。[架构决策](_bmad-output/planning-artifacts/architecture/booking/architecture.md)
2. **开发与自查。** 我在 Codex 中用 `bmad-build` 从故事 1.2 开始搭建 Flask 应用，要求四个模块共用一个数据库，重复初始化时保留已有数据和密码。随后完成登录、器材登记、时段开放、预约查询与处理、时段关闭。7 条故事的规格都记录了验收条件、实现和评审结果。[故事 1.2](_bmad-output/implementation-artifacts/spec-1-2-app-bootstrap.md) · [7 条故事记录](_bmad-output/implementation-artifacts/ai-evidence.md#c-的故事与联调记录)
3. **修复与联调。** A 发现旧库能初始化，驳回预约时却报错。我请 Codex 复核，确认旧表不支持“已驳回”状态。我采用初始化前检查表结构的补丁，验证不兼容的旧库原样保留、新库能正常驳回。处理故事 2.7 时，我把占用检查和关闭时段放进同一事务，D 复验了学生先预约和管理员先关闭两种顺序。[旧库修复](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) · [并发验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888)
4. **交叉评审与变更验收。** 我发现 A 的查询入口只在临时页，要求移到管理员登录后的正式页面，复验通过后才批准。实验 B 中，组长用 `bmad-correct-course` 分析变更影响，我复核了“查看本器材待审批”入口，确认只显示当前器材的申请，审批后该记录从列表移出。最后我整理了 12 条决策，复跑的 122 项 Python 测试和 3 项管理页 JavaScript 测试全部通过。[两轮评审](_bmad-output/implementation-artifacts/build-chat-evidence.md#人工要求修改将查询入口移到正式管理页) · [决策与复验](_bmad-output/implementation-artifacts/ai-evidence.md#c-的跨模块评审与决策)

### D · 陈晋松

我负责「我的预约」与整站验收（3.1–3.6），全程使用 SCNet 客户端的 `SCNet-Max`。

1. **规格先行。** 用 `bmad-build` 逐条故事生成 `spec-3-1`～`spec-3-6`，把接口字段、四态语义、验收断言和验证命令写进规格，再进 `bmad-dev-story` 实现；每个故事一个提交，规格随代码同提交。
2. **逐条否决。** 智能体提出的 27 条决策里我否决或实质修改了 22 条。典型如：未登录跳转我坚持 302 而不是它给的 303；「已结束」判据从 `starts_at` 改为 `ends_at` 且只做派生不落库；3.6 的页面 403 用例初版命中了 CSS 里的 `2rem`，属假失败，改为只断言语义；首版验收不接受「本机跑通」，改为干净克隆按 README 真实启动并记录状态码与跳转。
3. **评审闭环。** B 在 PR #13 要求补齐 3.5 的三端视图断言与整行快照，改动落在 `00ae1b4`。#13 已合并，智能体提议重开 PR，我否掉，改走只含测试文件的补丁提交，最终由组长以 `6acf74c` 录入交付分支，随 #14 进 main，两份 diff 逐行相同。
4. **实验 A。** 用 `bmad-retrospective` 对照两个故事的规划深度：X 走完整 BMAD，Y 只口述需求且白名单只读 `app/` 与其它测试。五项指标差值全为零，唯一差异在成本维度——3.6 上 Y 自发写出 19 例（39 subtests），X 为 4 例（8 subtests）。
5. **验证口径。** 常规回归 119 项 + 98 子断言、浏览器 3 项通过；含实验 A 对照文件时复跑为 125 项 + 100 子断言。细节见[首版验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md)与[决策日志](decision-log.md#四位成员的决策索引)。

## 最终项目文件结构

主分支的主要文件和目录如下。四个模块运行在同一个 Flask 应用中，共用 SQLite 数据库。

| 路径 | 用途 |
| --- | --- |
| `README.md`、`README.docx` | 项目说明、BMAD 交互过程、运行与验收入口。 |
| `app/` | Flask 应用入口、登录与数据库初始化、器材查询、管理员端和「我的预约」。页面模板在 `app/templates/`，脚本在 `app/static/`。 |
| `booking/` | 共享预约服务、学生接口、预约状态变更和 SQLite 事务。 |
| `tests/` | 模块与整站回归，覆盖权限、状态一致性和并发。`tests/browser/` 存放浏览器用例。 |
| `_bmad-output/planning-artifacts/` | 产品简报、PRD、架构与接口契约、史诗与故事、冲刺计划及实验 B 变更提案。 |
| `_bmad-output/implementation-artifacts/` | 故事规格、冲刺状态、验收记录、AI 与评审证据及线下会议照片。 |
| `_bmad-output/project-context.md` | 开发和代码评审使用的技术版本与实现规则。 |
| `decision-log.md`、`decision.md` | 根目录汇总四位成员的决策。B 的完整方案及验证在 D-044，旧路径保留跳转。 |
| `retrospective.md` | 交付度量、实验 A 的对照结果和实验 B 的影响分析。 |
| `demo/` | 课程演示录屏。 |
| `requirements.txt`、`requirements-dev.txt` | 运行依赖与开发测试依赖。 |

## C 模块 · 应用启动和样例数据库

在仓库根目录使用 Python 3.12 或以上版本运行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BOOKING_SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m flask --app app init-db --demo
.\.venv\Scripts\python.exe -m flask --app app run
```

打开 `http://127.0.0.1:5000/` 检查 Flask 是否能响应，预期返回 `{"data":{"status":"ok"}}`。数据库位置以 `init-db` 输出的绝对路径为准，默认为项目下的 `instance/booking.sqlite3`。如需指定同一份联调库，运行命令前设置 `BOOKING_DATABASE`。应用启动时会把配置解析为绝对路径，A、B、C、D 共用此数据库。

`init-db --demo` 添加 `demo_admin`、`demo_student1`、`demo_student2` 和一台样例相机。首次新增账号时，终端显示其随机生成的临时密码，数据库保存密码哈希。重复执行保留已有数据和密码。需要空库时，将 `BOOKING_DATABASE` 指向一个新文件，再运行 `init-db`。

若早期联调库的预约状态约束不兼容（例如不允许 `REJECTED`），初始化会停止并保留原文件。仅需新建演示库时，将 `BOOKING_DATABASE` 指向尚不存在的 SQLite 文件，再运行 `init-db --demo`；需要保留旧数据时，请另行备份和迁移。

启动后访问 `http://127.0.0.1:5000/login`，用初始化时显示的样例账号及密码登录。管理员进入 `/admin`，输入器材名称和选填描述后点击「登记器材」。成功后页面刷新，「已登记器材」会选中新器材。学生登录后进入 `/equipment`，器材查询由 A 的故事 1.4 接入。

在 `/admin` 选择器材并点击「查看时段」，按北京时间填写未来的起止时间。开放成功后，在该器材的安排里查看新时段及占用。时段冲突按器材判断，允许首尾相接。管理员安排保留已关闭时段。已有数据库可以再次运行 `init-db`，补充时段与预约查询索引并保留数据。

对没有待审批或已通过预约的开放时段，可在安排中点击「关闭时段」。关闭后保留时段和历史预约，学生无法再预约该时段。

已安装 Node.js 时，可用 `node --test tests/admin-actions.test.js` 复验管理页的提交与刷新逻辑。

点击「查看预约安排」进入 `/admin/bookings`。可以按器材、预约状态或两者组合筛选。器材管理页的「查看本器材待审批」直接打开当前器材的待审批列表。管理员 API `GET /api/admin/bookings` 支持相同的 `equipment_id` 与 `status` 参数。

在预约安排中，管理员可通过、驳回或取消待审批的预约，也可取消已通过的预约。提交后页面保留当前筛选并提示结果。处于使用时段的预约由服务端拒绝取消。

A、C、D 新增页面时可复用 `app.auth.page_login_required` 和 `base.html`。同源 JSON 写请求使用该页面的 `meta[name=csrf-token]` 值作为 `X-CSRF-Token`。A 的器材列表可调用 `app.equipment.list_equipment(db)`，与管理员选择器读取相同记录。切换 SQLite 数据库文件后重新登录。

## A 模块 · 查询器材

学生登录后可在 `/equipment` 看到「样例相机」，管理员从 `/admin` 点击「查询器材」可打开同一列表。在同一登录会话访问 `GET /api/equipment` 可读取按 `id` 排序的 `data.items`。C 的器材选择器可使用 `app.equipment.list_equipment(db)`，传入同一请求的 SQLite 连接。

## B 模块 · 预约、取消与架构

使用 Python 3.12 或以上版本，在仓库根目录执行以下命令。测试用临时数据库，会在测试中创建会话和样例数据。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- [B 模块接入与测试](booking/README.md)列出学生接口、共享查询和 C 可复用的状态服务。
- [架构决策与联调](<_bmad-output/planning-artifacts/architecture/booking/architecture.md>)收录七条决策的备选、取舍及验收依据。[接口约定](<_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md>)给出四方字段、错误码及并发结果。
- [项目规约](_bmad-output/project-context.md)列出可检查的实现规则。驳回、历史和时段重叠按定稿 PRD 执行。联调采用开始时刻截止预约及通过审批，页面按北京时间（UTC+08:00）显示。

## D 模块 · 我的预约与整站验收

学生登录后从器材页进入「我的预约」或打开 `/me/bookings`。管理员登记器材并开放未来时段后，可用两个学生会话验证「甲预约并取消 → 乙重约」。要复跑整站验收，请在 PowerShell 执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests --ignore=tests/browser -q
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest tests/browser -q
node --test tests/admin-actions.test.js
```

浏览器套件中 A 的用例需要已安装 Google Chrome，D 的用例默认使用 Playwright Chromium。完整场景和终态见[首版验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md)。

## 课程交付索引

| 产物 | 查看入口 |
| --- | --- |
| 课程提交说明 | [Word 版 README](README.docx) |
| 分析与需求 | [产品简报](_bmad-output/planning-artifacts/briefs/brief-BMAD-2026-12-03/brief.md) · [定稿 PRD](_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) |
| 设计与规约 | [架构决策](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [接口约定](_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) · [项目规约](_bmad-output/project-context.md) |
| 敏捷过程 | [史诗和故事](_bmad-output/planning-artifacts/epics.md) · [冲刺计划](_bmad-output/planning-artifacts/sprint-plan.md) · [冲刺状态](_bmad-output/implementation-artifacts/sprint-status.yaml) |
| 证据与回顾 | [人机决策日志](decision-log.md) · [NFR 验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md) · [项目回顾](retrospective.md) |
| 实验 B 与 AI 证据 | [自拟变更 CR-B01](_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-11.md) · [专项复验](_bmad-output/implementation-artifacts/spec-2-8-pending-booking-shortcut.md) · [工具、模型和会话证据](_bmad-output/implementation-artifacts/ai-evidence.md) · [Build 对话与评审原文](_bmad-output/implementation-artifacts/build-chat-evidence.md) |

最终验收快照 [`6acf74ca`](https://github.com/lanjiang2121/lab-equipment-booking/commit/6acf74caee2e6f9953c1bb7137059f13a888a6b9) 的回归与启动结果见[提交前验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md#8-提交前验收)，B 的取舍与验证见[B 方复核记录](_bmad-output/implementation-artifacts/b-review-2026-12-11.md)。

**需求抽查。** FR-05 → 架构 AD-3、AD-4 → 故事 2.1、3.5 → [同一时段并发测试](tests/test_acceptance_concurrency.py)。FR-11 → 架构 AD-2、AD-4 → 故事 2.2、3.4 → [取消后重约与旧请求重放测试](tests/test_acceptance_business_states.py)。两条均可从[逐场景验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md#3-nfr-02-状态一致性)查到断言和结果。

## AI 使用声明与模型版本

本仓库按 BMad Method 6.12.4 的流程产出规划与实施文档，AI 参与范围、模型版本和复核方式如下。

- **工具链**：BMad Method 6.12.4，技能安装于 `.agents/skills`（`--tools codex`），产物统一写入 `_bmad-output/`。
- **工具与模型版本**：A 的启动、PRD、架构、拆故事、冲刺规划、故事 1.4、1.7、2.3 及实验 B 使用 OpenAI Codex，会话配置为 `gpt-6.2-sol`。D 自报使用 SCNet 客户端和 SCNet-Max。B 已核实方案 A 确认和 12 月 11 日复核会话使用 OpenAI Codex，配置为 `gpt-6.2-sol`。C 的 Codex 使用与关键会话已记录，精确历史模型版本待核实。B 更早的架构回合版本待核实。 [已核实记录与会话摘录](_bmad-output/implementation-artifacts/ai-evidence.md)
- **AI 参与的环节**：故事拆分与验收条件起草、实现方案对比、测试用例生成、评审意见整理、验收记录初稿。
- **人工把关**：状态机语义、错误码、页面文案与合并冲突由对应模块成员逐条复核；任何 AI 生成的用例必须在本机跑通、结果写入提交后才计入验收。
- **可追溯的记录**：
  - [`decision-log.md`](decision-log.md)：既有人机决策及本轮自拟变更的范围取舍和复验证据。
  - `_bmad-output/implementation-artifacts/spec-3-*.md`：每条故事的意图、验收断言、代码位置与验证命令。
  - [`acceptance-record-v1.md`](_bmad-output/implementation-artifacts/acceptance-record-v1.md)：NFR-01 权限与 NFR-02 状态一致性的逐场景证据，标注被测提交号。
- **演示录屏**：[共享器材预约演示](demo/lab-equipment-demo.mp4)，10 分 11 秒。保留本地预约闭环，更新最终冲刺与验收数据、待审批快捷入口，以及实验 A、B 的结果。配音使用 Windows 中文合成语音。
