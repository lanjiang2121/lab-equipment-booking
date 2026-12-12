# B 成员决策记录

成员为张建鑫（GitHub `tuski-yy`），负责共享架构、预约与取消。记录依据为本次项目会话、已合入的架构和实现、对应 PR 及验收记录。B-01 为本人明确确认的方案。B-02 至 B-12 为 B 汇总或负责落地的架构与业务取舍。B-13 至 B-16 记录 B 的修复决定或交叉评审结论。编号用于本文件索引。原共享编号和归属见 [决策日志](../decision-log.md) 和 [B 的会话证据](../_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验)。

## B-01 采用方案 A，B 维护预约状态服务，C 接入管理员入口

- **触发** 2026-12-05 开始复核故事 2.1、2.2、2.5 前，需要明确与 C 的 2.6 怎样衔接。
- **备选** 方案 A 由 B 维护学生写接口和共享状态命令，C 负责正式管理页面、路由、角色校验与请求校验。方案 B 把正式管理员入口也交给 B，并重新划分 C 的接入职责。
- **本人确认** 「同意A 帮我把决策写入decision.md 接下来 帮我进行实现 完成后放入我们小组的仓库」。采用方案 A。通过、驳回、取消与提交都沿用一套状态和占用规则，管理入口可以沿用 C 的应用与会话。
- **落地** B 负责 2.1 的提交、2.2 的本人取消和 2.5 的 `approve_booking`、`reject_booking`、`cancel_admin_booking`。C 的 2.6 每次合法处理请求调用对应命令一次。依据 FR-04、FR-05、FR-08 至 FR-11、NFR-01、NFR-02。
- **验证** PR #8 通过 25 项模块测试。C 接入后，正式入口验证了管理员通过和学生取消的两种先获锁顺序。一方返回 `200`，另一方返回 `409 BOOKING_STATE_CONFLICT`，占用随胜方状态变化。 [共享决策 D-044](../decision-log.md#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由) · [PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) · [并发验收](test_acceptance_concurrency.py)

## B-02 至 B-08 共享架构取舍

B 在 PR #4 汇总并交付 AD-1 至 AD-7。备选与测试依据来自架构稿和模块交付记录。 [架构决策原稿](../_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [架构主干](../_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md) · [B 架构与实现 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4)

| 编号 | 备选 | 取舍与依据 | 落地与验证 |
| --- | --- | --- | --- |
| B-02 · AD-1 应用结构 | 独立前后端或拆服务 | 首版采用 Flask、Jinja 和同源 JSON 的分层模块化单体，减少部署与跨服务身份传递。 | C 的应用统一注册各模块。四模块联调覆盖正式登录、登记、开放、预约、取消和重约。[整站联调](test_integration_flow.py) |
| B-03 · AD-2 共享可约判定 | 持久化 `is_bookable`，或由页面各自判断 | 从时段开关、时间和 `PENDING` / `APPROVED` 占用即时派生可约性。 | A 与 B 共用 `slot_unavailable_reason`，C 关闭时段共用有效占用判定。A 查询与提交冲突后的刷新已复核。[A 接入 PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) |
| B-04 · AD-3 事务内复查 | 写事务外预读，或在单个应用进程内加锁 | 共用 `BEGIN IMMEDIATE`，取得写锁后重读状态并采样 UTC 时间。以提交成功为准，失败回滚。 | 同一时段抢约、关闭与预约、审批与学生取消各自的竞争结果已复验。[并发测试](test_acceptance_concurrency.py) |
| B-05 · AD-4 有效预约唯一 | 对 `slot_id` 全量唯一，或只由应用层先查后写 | 对 `PENDING`、`APPROVED` 建部分唯一索引。预约状态操作按 `booking_id` 和当前状态定位，保留历史与重约能力。 | 同时段最多一笔有效预约，不同器材可各自预约。重约得到新 ID，两种旧取消请求重放均有回归。[模块测试](test_booking.py) |
| B-06 · AD-5 身份与权限 | 依据页面按钮判断权限，或另建令牌体系 | Flask 同源会话识别身份，服务端读取角色并校验归属，写请求校验 CSRF。 | 有效学生会话可预约。越权访问、错误或失效令牌及退出后的请求已复验。[B 方联调](../_bmad-output/implementation-artifacts/b-review-2026-12-11.md) · [权限测试](test_acceptance_permissions.py) |
| B-07 · AD-6 错误语义 | 所有失败返回通用提示 | 使用统一错误结构。业务冲突返回 `409` 和对应业务码，锁等待超时返回 `503 DB_BUSY`。提交时按关闭、时间不可约、占用的顺序判断。 | A 对冲突保留当前器材并刷新；并发测试核对响应与数据库终态。[接口约定](../_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) · [B 方验收复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) |
| B-08 · AD-7 单库与连接生命周期 | 各模块单独存库，或多个请求共用连接 | 统一 SQLite 文件，按请求建立并关闭连接，开启外键。B 提供写事务适配，C 管理数据库配置与初始化。 | 真实集成入口与独立会话复用同一测试库，锁竞争按不同连接验证。[B 接入说明](../booking/README.md) · [整站验收](../_bmad-output/implementation-artifacts/acceptance-record-v1.md) |

## B-09 至 B-12 规则确认与预约回归

| 编号 | 原问题或备选 | B 执行的判断 | 验证 |
| --- | --- | --- | --- |
| B-09 · 预约与审批时间边界 | 预约和通过审批的截止点、进行中取消限制，以及页面时间展示口径。 | 联调以开始时刻截止预约和通过审批。管理员可在开始前或到达结束时取消有效预约，进行中 `[starts_at, ends_at)` 返回 `409 BOOKING_IN_PROGRESS`。数据库保存 UTC 秒。联调页面按 `Asia/Shanghai` 展示是原架构建议。 | 模块测试核对开始与结束边界，正式管理员路由另验取消规则。[接口约定](../_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) |
| B-10 · 区分取消与驳回 | 早期草案把未批准记为管理员取消，定稿 PRD 要求单独保留驳回结果。 | 按定稿保留四态。待审批可通过或驳回，通过后继续占用，驳回与取消释放占用并保留原记录。学生仅能取消本人待审批记录。 | PR #4 通过 24 项测试，含驳回后重约、已通过记录不可驳回。D 随后验证四态和历史展示。[PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [共享 D-003](../decision-log.md#d-003-2026-12-04-驳回状态回归四态否决无-rejected) |
| B-11 · 同器材时段重叠和关闭 | 是否接受时间段交集，以及关闭与学生提交同时发生时的结果。 | 沿用定稿规则，在写事务内拒绝同器材时段重叠，允许相邻区间和跨器材相同时间。关闭先提交，预约返回 `SLOT_CLOSED`。预约先提交，关闭返回 `SLOT_HAS_ACTIVE_BOOKING`。开放与关闭的入口由 C 持有。 | B 核对了开放、有效占用和两种关闭竞态的终态。[PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9) · [PR #11](https://github.com/lanjiang2121/lab-equipment-booking/pull/11) · [B 方联调](../_bmad-output/implementation-artifacts/b-review-2026-12-11.md) |
| B-12 · 重约后重放旧取消 | 原补测覆盖学生的旧取消请求。管理员取消已通过预约之后的旧请求也需要覆盖。 | 在故事 2.1、2.2、2.5 的复核中补管理员旧取消回归。用旧 ID 重发请求应返回 `409 BOOKING_STATE_CONFLICT`，并保留新 ID 对应的有效占用。 | PR #8 新增该用例，25 项模块测试全部通过。[PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [模块测试](test_booking.py) |

## B-13 至 B-16 交叉评审和处置

| 编号 | 原问题 | B 的判断与处置 | 事后证据 |
| --- | --- | --- | --- |
| B-13 · 大写表名旧库 | 缺少 `REJECTED` 的旧预约表使用大写表名时，兼容检查可能漏检。 | 沿用 C 已确定的不兼容旧库阻断策略，按 SQLite 表名规则识别旧表。检测到不兼容时停止初始化并保留原文件。 | PR #15 补旧库回归，检查初始化报错和文件字节保持。[修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) · [旧库测试](test_app_bootstrap.py) |
| B-14 · 管理页慢请求期间切换筛选 | 登记器材或开放时段的请求尚未完成时，筛选提交可能导航离开结果页。 | 写请求期间暂停筛选并在提交处理处拦截，响应后恢复。 | PR #15 用 Chrome 挂起两类真实写请求，检查等待期间拦截和响应后恢复。该分支通过 80 项 Python、6 项 Chrome、3 项 Node.js 测试。[修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) · [浏览器测试](browser/test_equipment_booking.py) |
| B-15 · 竞态验收核对三端 | PR #13 的回归已覆盖双方响应与数据库终态，评审还需核对页面各自读到的结果。 | B 复跑六项并发与锁超时用例，并另行核对 A、C、D 正式 API。评审建议将每种竞态的三端读回、胜者预约 ID 和状态、锁超时前后完整行纳入验收断言。 | B 在 #13 留下评论。最终候选的复验另见交付记录。[B 方评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) · [验收记录](../_bmad-output/implementation-artifacts/acceptance-record-v1.md) |
| B-16 · 实验 B 待审批快捷入口 | CR-B01 由组长授权。组长分工下的方案保留原预约安排，并从器材管理直达该器材的待审批列表。 | B 复核故事 2.8 的预约接口接入，确认快捷入口复用已有器材与 `PENDING` 筛选。复核通过，原方案归属见共享 D-025。 | 在 `46e1136` 复跑器材隔离、空结果、审批后列表变化和学生请求 `403` 等专项，并通过 121 项 Python 与 3 项 Node.js 测试。B 已提交评审，PR #14 已合并。[共享 D-025](../decision-log.md#d-025-2026-12-11-实验-b-保留原预约安排并增加待审批快捷入口) · [B 方评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/14#pullrequestreview-6293800151) |

## 补充证据

- 会话摘录、实际工具和已核实的模型版本见 [AI 使用证据](../_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验)。
- 12 月 11 日 B 补齐共享决策 D-003、D-004、D-010、D-020、D-025 的验证来源，并校正共享架构编号引用。各决策的原判断人以共享日志为准。 [补录提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/d491f4b93e9191348fc659542e52680713ec345b) · [共享日志的证据补记](../decision-log.md#五条取舍的证据补记)
