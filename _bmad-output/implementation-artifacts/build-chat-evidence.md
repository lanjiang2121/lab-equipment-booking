# Build 关键会话与人工评审原文

A 的三轮摘自同一个 Codex Build 会话，模型配置为 `gpt-6.2-sol`。按实际发言顺序保留相关原句，省略本机路径、无关消息与工具输出。GitHub 评审正文整段收录并附原链接。括注和结果索引是本次整理。

## 故事 1.4：查询器材列表

**A · 实施指示（省略技能链接）**

> 先同步最新main，然后做1.4内容

**Codex · 依赖取舍**

> 1.4 依赖的建库和登录还在 C 的分支上。我会把 `codex/equipment-query` 快进到这个依赖提交，再接入真实的器材页面。刚复跑的 `main` 基线 24 项测试全部通过。

**Codex · 自查修订**

> 首轮 40 项测试全部通过。评审指出启动说明仍把器材页写成占位页，排序测试也会被 SQLite 的默认遍历顺序掩盖。我会修正这两处，并补验异常角色、登记后刷新和 API 的错误响应。

当轮结果记录 42 项测试通过。 [D-041](../../decision-log.md#d-041-2026-12-04-故事-14-复用真实登录验证器材查询) · [实施提交 d759e5f](https://github.com/lanjiang2121/lab-equipment-booking/commit/d759e5f)

## 故事 1.7：查询当前可约时段

**A · 分支与共享规则（节录）**

> 先用几行说明准备怎么接入、会改哪些文件、怎么验收。检查 C 的 1.5 和 1.6
> 远端分支及依赖关系，保留我已有的 1.4 提交。若需要合并或重放队友分支，
> 或者发现共享字段、接口和故事不一致，先说明建议和影响，等我确认。
> 依赖和契约都清楚时，给完短方案就继续实现。
>
> 本次实现器材详情页 /equipment/\<equipment_id> 和
> GET /api/equipment/\<equipment_id>/slots。页面和 API 共用查询服务，
> 在同一读快照内用同一连接和同一个 UTC 时间点，复用 B 的
> booking.service.slot_unavailable_reason。预约提交属于故事 2.3，留到后续。
>

**Codex · 冲突预检及处理**

> C 的 1.6 提交 `a56ceaf` 已包含 1.5，和 A 的 1.4 提交 `d759e5f` 从共同基线分叉。预检显示，直接合入会在应用注册、器材模块、测试和 README 产生冲突。两边的器材字段、时段状态和 UTC 时间约定一致，现有数据库结构足够实现 1.7。我会保留当前分支，用样例库验收查询，并把 C 正式开放入口到 A 查询的联调标为待验证。1.4 的基线回归已通过 5 项。

**Codex · 自查修订**

> 评审发现两处边界可以收紧：大量过期时段会触发多余的逐条查询，旧库里超出 RFC 3339 日期范围的记录也可能拖垮整个列表。我会先缩小候选范围，继续由 B 判定可约性，并把事务结束的断言移到 JSON 序列化入口。

当轮结果记录 1.7 六项、1.4 五项与全套 48 项测试通过。 [D-042](../../decision-log.md#d-042-2026-12-05-故事-17-保留-a-基线并共用可约判定) · [实施提交 29b95d1](https://github.com/lanjiang2121/lab-equipment-booking/commit/29b95d1)

## 故事 2.3：从器材页面提交预约

**A · 页面冲突处理（节录）**

> 收到 409 时按业务码区分时段已被占用、已关闭或已不可预约，
> 保留当前器材，复用 1.7 的接口刷新可约时段。
> 刷新后让学生重新选择，不自动提交。其他失败按共享接口约定提示。
> 预约是否成功以 B 的响应为准。
>
> 本次只做 A 页面接入。复用 B 的预约写接口和 1.7 的查询接口。
> 取消功能和「我的预约」页面由对应故事交付。
>

**Codex · 接入计划**

> 现有接口足够完成 2.3，我会沿用当前分支基线。详情页只给学生显示预约控件，提交和冲突刷新都走现有接口。我会用简短实施计划控制改动范围，并用 Chrome 在隔离库上跑实际的 `201` 和 `409` 请求。

**Codex · 自查修订**

> 评审找到了两个值得修的边界：刷新失败时应能在当前页重试，读取大整数时段 ID 时也不能依赖新版浏览器的解析特性。我会补上这两处，并验证键盘重选和请求超时后的页面反馈。

当轮结果记录 5 项 Chrome 测试及 48 项 Python 测试通过。 [D-043](../../decision-log.md#d-043-2026-12-05-故事-23-冲突后刷新并由学生重选) · [实施提交 91ef4e3](https://github.com/lanjiang2121/lab-equipment-booking/commit/91ef4e3) · [B 的复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6293476401)

## 人工要求修改：将查询入口移到正式管理页

Codex 的 1.4 初版将链接加在临时落地页。C 联调发现管理员通过真实入口登录后看不到该链接，并在 GitHub 提出两项具体修改。以下为两轮人工评审的完整正文。

**C · 2026-12-08 要求修改**

> 从 C 管理员端联调复核了 1.4 和 1.7。临时接上 A/C 两边的路由后，管理员登记的器材能在查询页看到，开放时段后学生能看到同一个 slot_id，关闭后该时段从可约列表移除，提交旧 slot_id 会返回 409 SLOT_CLOSED。
>
> 合并前请处理两点：
>
> 1. 「查询器材」入口目前加在 auth/landing.html，但接入 C 后管理员登录会进入正式的 /admin，由 admin/equipment.html 渲染，页面上看不到这个入口。请在正式管理页加上「查询器材」链接，并用管理员账号登录验证能跳转到 /equipment。
> 2. 和 C 分支集成时，README.md、app/__init__.py、app/equipment.py、tests/test_app_auth.py 有冲突。请合并时保留 equipment_bp 和 admin_bp，让器材列表和管理员端共用同一个 list_equipment 查询，然后重跑两边的路由和权限测试。

[GitHub 评审原文](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6235570552)

**C · 2026-12-10 复审通过**

> C 侧复审通过。管理员登录后可以从正式管理页进入器材查询。管理员登记器材、开放时段后，学生端能查到相同的器材 ID 和时段 ID；关闭后该时段从可约列表移除，提交旧时段返回 409 SLOT_CLOSED。本地 77 条 Python 测试和 3 条管理页 JavaScript 测试通过。

[GitHub 评审原文](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6274189034)

改动与验证见 [D-035](../../decision-log.md#d-035-2026-12-10-c-对器材查询联调先要求修改后接受)和[PR #12 合并差异](https://github.com/lanjiang2121/lab-equipment-booking/pull/12/files)。

## 规划阶段的两次人工介入

**A 核定规划稿和联调口径。** 下方为拆分史诗与故事会话的相关人机发言。A 确认本轮 3 个史诗、20 条故事和分工，要求按实际验证状态记录。

> **A**：C。我确认这 3 个史诗、20 个故事和当前分工。请将核对稿写入 BMAD-sprint 工作区的 epics.md，保留首次联调标记、依赖和验收断言。B 已有的模块测试按实际记录，四模块联调继续标为待验证。
>
> **Codex**：我会把已确认的 3 个史诗、20 个故事写入 BMAD-sprint 的规划文档，并核对负责人、依赖、验收断言和 14 个首次联调标记。B 的模块测试与四模块联调会保留各自的状态。

A 随后要求逐条对照实际架构，再把修订提交 GitHub。[规划 PR #5](https://github.com/lanjiang2121/lab-equipment-booking/pull/5)

**B 要求改动 AI 辅助起草的 PRD。** B 对草稿提交正式的修改请求，说明旧取消重放、直访管理入口及不同器材同时预约三个缺口。原评审明确标注当轮尚未运行应用。A 在定稿补入 AC-11.3、NFR-01 服务端权限断言及 AC-05.3，后续测试覆盖这些路径。[B 的评审原文](https://github.com/lanjiang2121/lab-equipment-booking/pull/3#pullrequestreview-6184932984) · [PRD 定稿差异](https://github.com/lanjiang2121/lab-equipment-booking/commit/4c121eda44279c5167fdfac00a3260e85705daf1) · [首版验收](acceptance-record-v1.md)

## 其他成员的来源索引

- [B 对共享状态服务与正式路由分工的确认](ai-evidence.md#b-成员的方案取舍与复验)，以及 [B 的备选、依据与复验](../../decision-log.md#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由)。
- [C 的旧数据库兼容性修复与复审](ai-evidence.md#c-的关键会话与交付证据)。
- [D 自记的否决和实质修改案例](ai-evidence.md#ai-提议被否决或实质修改的四例)。D 的案例可从日志追到用例及提交。D 的 SCNet 对话原件待成员提供。
