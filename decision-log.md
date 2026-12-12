# 决策日志

记录小组在本仓库中参与的实际决策：智能体提了什么、我们怎么判断、依据哪条 FR/NFR/AD/PC、改动了哪些产物、事后是否被验证。

共 44 条 D 编号记录。A 相关 4 条（D-025、D-041～D-043），B 1 条（D-044），C 12 条（D-026～D-037），D 27 条（D-001～D-024、D-038～D-040）。D 的 27 条中**否决或实质修改智能体输出 22 条**（D-003、D-004、D-005、D-006、D-007、D-008、D-009、D-010、D-012、D-013、D-016、D-017、D-018、D-019、D-020、D-021、D-022、D-023、D-024、D-038、D-039、D-040）。

> 说明：`验证` 一栏只写已经跑过的证据（测试、提交、文件），未发生或未完成的写明「待验证」，不以计划代替结果。

---

## 四位成员的决策索引

按成员列出可定位的实际判断、实现取舍或评审结论。完整决策记录及原编号见下文。A 的 Build 记录区分了成员在实施前给出的约束和智能体自查后的修订。C 对 A 初版的人工修改要求和复审见 [D-035](#d-035-2026-12-10-c-对器材查询联调先要求修改后接受)。[Build 对话与评审原文](_bmad-output/implementation-artifacts/build-chat-evidence.md)

| 成员 | 决策与依据 | 落地及复验 |
| --- | --- | --- |
| A · 江永岚（组长） | 老师未下发本组具体变更时，授权采用自拟变更开展实验 B。D-025 记录了 Codex 拟定并实施的具体取舍：保留原入口，复用已有器材与待审批筛选，暂缓工作台和提醒。 | [变更提案](_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-11.md) · [故事 2.8 的前后对照](_bmad-output/implementation-artifacts/spec-2-8-pending-booking-shortcut.md) · [A 的 Build 摘录](_bmad-output/implementation-artifacts/build-chat-evidence.md#故事-14查询器材列表) |
| B · 张建鑫 | 选定方案 A，由 B 维护预约状态服务，C 接入正式管理员入口，避免页面和服务分别维护同一套状态及占用规则。 | [B 的原始分工决定](#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由) · [B 的架构取舍与评审](#b-成员的决策与评审记录) · [分工与回归 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) |
| C · 李绍光 | 在应用初始化路径识别不兼容的早期数据库。如果旧表缺少 `REJECTED` 等必需状态，停止初始化并保留原库。 | [C 的决策与复验](_bmad-output/implementation-artifacts/ai-evidence.md#c-的跨模块评审与决策) · [C 的应用初始化 PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [旧库回归](tests/test_app_bootstrap.py) · [B 后续补测大写表名](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) |
| D · 陈晋松 | 将「已结束」的判定从 `starts_at` 改为 `ends_at`，并保留预约的原状态（D-004）。到达实际结束时刻才追加标记，历史仍能区分审批、取消和驳回。 | [「我的预约」PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) · [结束时刻与历史回归](tests/test_me_bookings.py) · [实验 A 回顾](retrospective.md#实验-a--规划深度对照) |

## D-001 2026-12-04 BMAD 版本取仓库 README 口径

- **触发**：安装 BMAD 时，讲义封面写 6.12.1，仓库 README 写 6.12.4。
- **建议**：按讲义版本安装，保证与课程材料一致。
- **判断**：采用 6.12.4。依据是仓库 README 是团队唯一生效的安装说明，且后续所有人的技能目录必须同版本才能复现。
- **结果**：仓库内安装 6.12.4（`--tools codex`，中文），技能写入 `.agents/skills`，共 29 个。
- **验证**：3.1、3.2 的 spec 均由该版本的 `bmad-build` 产出，frontmatter 含 `route: oneshot`。

## D-002 2026-12-04 工具目标选 codex

- **触发**：README 提示 Windows 用户可在 Codex 中运行 BMAD；本机没有 Cursor / VSCode / Claude Code。
- **建议**：改用 Claude Code 目标，获得更完整的技能加载。
- **判断**：仍按 README 用 `--tools codex`。依据是团队约定优先于个人环境偏好，否则各人产物路径不一致。
- **结果**：技能落在 `.agents/skills`，与 A、B、C 的目录一致。
- **验证**：四个分支的技能目录同构，`bmad-build`、`bmad-architecture` 可正常渲染。

## D-003 2026-12-04 驳回状态回归四态（否决「无 REJECTED」）

- **触发**：C 转发的 `Booking_Rules_Decisions.md` v1.0 定「不批准走管理员取消，无 `REJECTED`」；随后 PR #3 合并，PRD 的 Q-04 改为支持驳回。
- **建议**：维持三态，把「不批准」并入管理员取消，理由是状态机更简单。
- **判断**：否决三态。依据 PRD FR-06「取消和驳回记录均保留并分别显示」、FR-08「驳回后立即释放占用」、Q-04。语义上「老师拒绝」与「学生撤回」是两种事实，合并会丢失信息。
- **结果**：D 文档由 v2 改为 v3；架构骨架的继承项改写；`decision-log.md` 记录首次。
- **验证**：`tests/test_me_bookings.py` 断言四态分别呈现；`test_cancelling_a_rejected_booking_is_a_state_conflict` 断言驳回后不可再取消。

## D-004 2026-12-04 「已结束」判据改为 ends_at（修改我的原判据）

- **触发**：D 侧初稿把 `is_ended` 写成 `now >= starts_at`。
- **建议**：以开始时刻作为「已结束」起点，理由是开始后不可再预约。
- **判断**：否决。依据 `INTERFACE-CONTRACT.md` 的 D 行 `is_ended = now >= ends_at`、PC-07、以及 FR-10「进行中不允许管理员取消」——若开始即标已结束，会与「进行中」互相矛盾。
- **结果**：`app/me.py` 按 `ends_at` 计算；spec-3-1 的 AC 改为在 `ends_at` 边界翻转。
- **验证**：`test_booking_in_progress_is_not_marked_ended`、`test_is_ended_flips_exactly_at_ends_at` 通过。

## D-005 2026-12-04 D 的验收不复刻 service 层并发用例

- **触发**：D 初计划把 B 的并发、重放、锁用例在页面层重写一遍。
- **建议**：页面层同样逐条覆盖，形成独立验收。
- **判断**：否决。依据 `tests/test_booking.py` 已有 24 项覆盖部分唯一索引、写锁超时、旧取消重放；重复实现只增加维护成本，D 的增量在真实登录、双会话、三处刷新与库内终态（NFR-01、NFR-02）。
- **结果**：D 只保留页面/会话层用例，3.1 十项、3.2 十项。
- **验证**：全量 `pytest tests` 87 passed、84 subtests，无用例重复。

## D-006 2026-12-04 D 切片架构改为继承团队 spine（否决另立 AD 体系）

- **触发**：D 先产出一份独立架构骨架，含 AD-1～AD-9。
- **建议**：D 保留完整 AD 编号，自成体系便于评审。
- **判断**：否决。依据 `bmad-architecture` 的继承规则与 AD-1（分层模块化单体）：父级 AD 必须只读继承、不重新编号，否则同一约束出现两套措辞必然漂移。
- **结果**：`ARCHITECTURE-SPINE.md` 改为继承 `booking/ARCHITECTURE-SPINE.md` 的 AD-1、AD-3、AD-4、AD-5、AD-7，只保留 D 自有的 9 条。
- **验证**：`lint_spine.py` 输出 `total_findings: 0`。

## D-007 2026-12-08 未登录跳转改用 302（否决我自己的 303 断言）

- **触发**：3.1 测试断言未登录页面跳转 `303`，实测返回 `302`。
- **建议**：改 C 的 `page_login_required` 加 `code=303`，与登录成功跳转保持一致。
- **判断**：否决改 C 的代码。依据契约只写「未登录跳转 `/login`」未规定状态码，且 A 在 `test_equipment_slots.py` 已按 302 断言；为一个未规定的差异去改别人模块，成本大于收益。
- **结果**：改 `tests/test_me_bookings.py` 断言为 302，`app/auth.py` 未动。
- **验证**：3.1 用例 10 passed。

## D-008 2026-12-08 取消入口只看状态不看时间

- **触发**：初稿按「时段未开始」控制取消按钮是否出现。
- **建议**：已开始的待审批预约隐藏取消入口，避免无效操作。
- **判断**：否决。依据 FR-09「学生只能取消本人的待审批预约」，学生取消不受时间限制；隐藏入口会让已结束但仍待审批的记录无法处理。
- **结果**：模板按 `item.status == "PENDING"` 渲染，不看 `is_ended`。
- **验证**：`test_page_offers_cancel_only_for_own_pending_rows` 断言只有待审批行有入口。

## D-009 2026-12-08 取消成功后整页重载，不做局部更新

- **触发**：取消返回 200 后，前端可以直接改当前行状态，避免刷新。
- **建议**：局部更新 DOM，体验更顺滑。
- **判断**：否决。依据 NFR-02 状态一致：局部更新需要前端自行维护状态机，一旦与库内状态不一致就无法发现；重载由服务端重新渲染，天然与数据库一致。
- **结果**：`me-bookings.js` 在 200 后 `location.reload()`；`409`/`404` 提示后延迟重载。
- **验证**：`test_owner_cancels_pending_and_page_shows_cancelled` 断言刷新后页面显示「已取消」且入口消失。

## D-010 2026-12-08 错误文案取接口返回，不自建映射表

- **触发**：取消失败需要中文提示，D 侧可以自建 code→文案表。
- **建议**：在前端维护一份映射，覆盖常见的 409。
- **判断**：不采纳。依据共享架构 AD-6（共用响应语义）与 PC-09。错误码到文案由后端统一提供，前端另建映射会出现同一码两种说法。
- **结果**：`me-bookings.js` 直接展示 `error.message`。
- **验证**：待浏览器联调（当前只有服务端测试）。

## D-011 2026-12-08 我的预约响应显式 no-store

- **触发**：页面与接口都返回他人不可见的学生数据。
- **建议**：沿用 Flask 默认缓存策略即可。
- **判断**：采纳 no-store。依据 PC-09「已登录业务数据使用 `Cache-Control: no-store`」。
- **结果**：`my_bookings_api` 与页面响应均设置 `no-store`。
- **验证**：`test_session_responses_are_not_cached`、`test_cancel_response_is_not_cached` 通过。

## D-012 2026-12-08 评审 A：`json_read` 不应放在 B 的 `booking/http.py`

- **触发**：审阅 A 的分支 `codex/equipment-query`，发现 A 在 `booking/http.py` 新增 `json_read` 并重排整个文件。
- **建议**：A 认为只读封装与写入口对称，放在同一文件最自然。
- **判断**：否决该位置。依据 AD-1 模块所有权与 PC-03：`booking/` 由 B 维护，A 的改动会在合并时与 `main` 冲突；且 PR #9 的冲突清单里没有这一项，容易漏掉。
- **结果**：评审意见已整理为 PR 评论（P1），待提交到 PR #12。
- **验证**：待 A 回复与合并结果。

## D-013 2026-12-08 评审 A：`METHOD_NOT_ALLOWED` 应登记共享错误码

- **触发**：A 的 `equipment_method_not_allowed` 直接返回私有码 `METHOD_NOT_ALLOWED`。
- **建议**：A 认为 405 属于框架层，单独处理即可。
- **判断**：当时建议统一登记。依据共享架构 AD-6（共用响应语义）与 PC-09，调用者应收到统一的错误响应结构和明确文案。
- **结果**：评审意见（P2）曾整理。现有合并版由器材模块在 405 处理器内返回 `METHOD_NOT_ALLOWED` 和中文提示，共享码表仍未登记该码。
- **验证**：`test_equipment_api_returns_json_for_unsupported_method` 验证 405 保持约定的错误响应结构。没有可核实的后续重构提交。 [PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12)

## D-014 2026-12-08 评审 A：可约查询的读事务补状态断言

- **触发**：`get_equipment_availability` 直接 `BEGIN`，未检查连接是否已在事务中。
- **建议**：A 认为 GET 路径不会遇到嵌套事务。
- **判断**：建议补断言。依据 B 的 `write_transaction` 已有同类断言，且 SQLite 在事务内再 `BEGIN` 会直接抛错变成 500。
- **结果**：评审意见（P2）已整理，待提交。
- **验证**：待 A 处理。

## D-015 2026-12-08 3.3 联调拆成接口级与页面级两步

- **触发**：Epic 3 的 3.3 要求「C 开放 → A 两个学生视图 → 甲提交 → D 查看 → 取消 → 乙重约」，但 A 的器材页面尚未合并。
- **建议**：按单条故事一次验收。
- **判断**：建议拆分。依据：`origin/codex/equipment-query` 之外没有任何 A 的代码进入 `main`，页面级联调必然阻塞；接口级联调现在就能做。
- **结果**：已向组长提出 3.3a（接口级）/ 3.3b（页面级），待会上确认后写回 `epics.md`。
- **验证**：待确认。

## D-016 2026-12-08 实验 A 选题锁定 3.5 与 3.6

- **触发**：实验 A 需要两条难度相当的故事做对照。
- **建议**：用 3.1 与 3.5，一文一武，覆盖更广。
- **判断**：不采纳。依据：3.1 是写代码的实现类故事，3.5 是只读验收类，工作量与认知负荷不可比，会污染对照结果。3.5（并发与事务验收）与 3.6（权限与验收记录）都只读、都用现成入口，最接近。
- **结果**：实验 A 选题范围锁定 3.5 / 3.6，待 epics 定稿后填正式编号。
- **验证**：待实验执行。

## D-017 2026-12-08 每个故事一个提交，spec 随代码同提交

- **触发**：3.1 与 3.2 可以合并为一次提交，减少历史噪音。
- **建议**：合并提交，PR 更简洁。
- **判断**：不采纳。依据课程要求按故事评审，且 spec 的 triage log 需要与对应代码同源可查。
- **结果**：`91f69ca`（3.1）、`c1feea1`（3.2），各自包含代码、测试与 spec。
- **验证**：提交历史与 `spec-3-1`、`spec-3-2` 一一对应。

## D-018 2026-12-09 3.3 联调补管理端器材入口（改 C 的模板，不改 A 的用例）

- **触发**：合并 A 的 `codex/equipment-query` 后跑全量，A 的 `test_equipment_list_matches_json_for_student_and_admin` 失败：管理员落地页没有 `href="/equipment"`。
- **建议**：把 A 的用例改成只断言学生端可见，绕过管理端入口，改动最小。
- **判断**：否决改用例。依据 A 的 1.4 验收条件「管理员从 `/admin` 可打开同一器材列表」：入口缺失是产品缺口，不是用例过严；改测试等于把缺口写进验收基线。
- **结果**：`app/templates/admin/equipment.html` 在「查看预约安排」旁补「查询器材」链接一行，`app/equipment.py` 与蓝图注册保持 A 的实现。
- **验证**：全量 99 passed；3.4 完成后 108，3.5、3.6 完成后 118 passed（88→96 subtests）。

## D-019 2026-12-09 3.4 九条断言一条一用例，不合并

- **触发**：3.4 的九条断言可以合并成三个综合用例（状态转换、管理员侧、历史保留），减少用例数与运行时间。
- **建议**：合并，运行时更短、结构更紧凑。
- **判断**：不采纳。依据 NFR-02 的可复查要求：验收用例必须能反查到具体 AC，合并后一条失败无法定位是哪条断言失效。
- **结果**：`tests/test_acceptance_business_states.py` 九个方法，方法名即断言要点，spec 中按编号建表对应。
- **验证**：9 passed，19.57 秒；断言 1～9 与 `spec-3-4` 表格逐行对应。

## D-020 2026-12-09 3.5 竞争复用 B 的 Barrier 与 trace 手法

- **触发**：3.5 需要让两个请求按指定顺序抢同一把写锁，才能分别验证「通过先手」「取消先手」「关闭先手」「预约先手」。
- **建议**：自写线程池加 `sleep` 抢占，代码更短、不依赖 B 的实现细节。
- **判断**：否决自造。依据 B 的 `tests/test_booking.py` 已用 `Barrier` + 覆盖 `unixepoch()` 阻塞 + `set_trace_callback` 观察 `BEGIN IMMEDIATE` 得到确定性顺序；`sleep` 方案在慢机器上必然偶发，且与既有用例手法分裂。
- **结果**：`tests/test_acceptance_concurrency.py` 复用同一手法，新增 `leader` 参数指定先手；`503 DB_BUSY` 用外部持锁连接触发，不改生产的 `timeout=3.0`。
- **验证**：单跑 6 passed（11.27 秒）；两次全量回归均通过，未出现时序抖动。

## D-021 2026-12-09 3.6 页面 403 只断言语义，不锁定 C 的文案

- **触发**：初版断言「403 页面不含 `str(booking_id)`」，预约 ID 为 `2` 时命中 CSS 里的 `2rem`，用例假失败。
- **建议**：改成按预约 ID 拼接多个字符串逐一排除。
- **判断**：否决按字符串匹配他人页面。依据模块所有权：`app/templates/auth/forbidden.html` 属 C，措辞与样式可变；D 应验证语义（有权限提示、无业务数据），不是文案快照。
- **结果**：断言改为「含『没有访问此页面的权限』」+「不含 `yi`、待审批、已通过」。
- **验证**：4 passed、8 subtests；假失败已消除，未改动 C 的任何模板。

## D-022 2026-12-09 首版验收记录以干净克隆真实启动为准

- **触发**：3.6 断言 5 要求「按 README 初始化、启动并执行首版必测场景，记录启动结果、提交与环境」。
- **建议**：用测试客户端的响应结果充当启动证据，省去建 venv 与装依赖的时间。
- **判断**：不采纳。依据 NFR-01 与记录的可复查性：测试客户端不经过 WSGI 服务、不读 README 里的 `BOOKING_SECRET_KEY` 与 `BOOKING_DATABASE`，无法证明「照 README 能起来」。
- **结果**：本地 `git clone` 到独立目录（HEAD `1f9c665`）→ `python -m venv` → `pip install -r requirements.txt` → `init-db --demo` → `flask --app app run --port 5057`，用 HTTP 实测并保留服务日志。
- **验证**：`GET /` 200 `{"data":{"status":"ok"}}`；`GET /login` 200；`POST /login` 303 → `/equipment` 200；`GET /me/bookings` 200；学生会话 `/admin` 与 `/api/admin/bookings` 均 403。

## D-023 2026-12-09 浏览器验收用自带 chromium，不依赖本机 Chrome

- **触发**：补装 Playwright 后，先尝试跑 A 的 `tests/browser/test_equipment_booking.py`，5 个用例全部 ERROR：`Chromium distribution 'chrome' is not found`。
- **建议**：按 A 的写法用 `channel="chrome"`，保持两边用例一致。
- **判断**：不采纳。依据：本机未安装 Google Chrome，`playwright install chrome` 实测失败（需管理员权限）；把验收绑在“本机恰好装有 Chrome”上，无法在别人机器上复现。自带 chromium 由 `playwright install chromium` 一次装好，与 `requirements-dev.txt` 中的版本锁定一致。
- **结果**：新增 `tests/browser/test_me_bookings_browser.py`，`playwright.chromium.launch()` 无 channel；A 的用例未改动，问题转为评审意见反馈给 A。
- **验证**：D 的 3 个用例 3 passed（9.84 秒）；A 的 5 个用例仍因缺 Chrome 无法在本机执行，已如实记录于 `acceptance-record-v1.md` 遗留第 1 条。

## D-024 2026-12-09 浏览器用例单独跑，不进入常规回归

- **触发**：装好 Playwright 后，`pytest tests` 可以把 `tests/browser` 一起收集。
- **建议**：取消 `--ignore=tests/browser`，一条命令跑全部。
- **判断**：不采纳。依据：`requirements.txt` 只含 Flask 与 Jinja2，评审者不一定装了浏览器；让默认回归依赖 150MB 的浏览器下载，会把“拉下代码就能跑”的底线抬高。
- **结果**：新增 `requirements-dev.txt`（`-r requirements.txt` + `pytest` + `playwright==1.65.3`），常规回归保持 `--ignore=tests/browser`，浏览器用例用带 `--with playwright` 的命令单独跑。
- **验证**：常规回归 118 passed、96 subtests；浏览器用例 3 passed；两条命令均已写入 `spec-3-3` 与验收记录。

## B 模块分工的原始记录

B 确认由 B 维护预约服务和共享事务，C 接入正式管理员入口，D 用同一套入口验证状态和占用。分工备选与 B 的 25 项模块回归保留在 [PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) 和[原始分工决定](#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由)。正式路由的后续结果见[首版验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md)。

## 五条取舍的证据补记

原建议和成员判断见对应编号。下表补上可定位的实现、提交和事后证据。D-012 的 `json_read` 仍位于 `booking/http.py`，D-013 的 405 仍由器材模块返回，这两条已有建议按当前实现记载。

| 记录 | 取舍落地 | 已有事后证据 |
| --- | --- | --- |
| D-003 | 保留驳回和取消两种不同历史。B 提供状态转换，D 读取四态。 | [B 实现](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [D 状态与历史验收](tests/test_acceptance_business_states.py) · [C 交叉复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) |
| D-004 | 把「已结束」从开始判据改为结束边界。 | [D 接口实现](app/me.py) · [开始及结束瞬间的测试](tests/test_me_bookings.py#L88) |
| D-010 | 页面消费接口的中文提示，沿用共享错误结构。 | [预约页脚本](app/static/me-bookings.js) · [浏览器冲突提示测试](tests/browser/test_me_bookings_browser.py#L124) |
| D-020 | 用同步信号与实际写锁控制先后，覆盖四种先获锁顺序。 | [六项并发测试](tests/test_acceptance_concurrency.py#L140) · [B 复跑与三端断言建议](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) |
| D-025 | 在同一预约安排新增带器材和待审批筛选的快捷入口，保留原入口。 | [影响分析提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/b3de8d4) · [实现提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/8c3e7a0) · [专项测试](tests/test_admin_bookings.py#L122) |

## D-025 2026-12-11 实验 B 保留原预约安排并增加待审批快捷入口

- **触发** 组长授权自拟实验 B，模拟器材管理员提出 FR-07 的新入口。 [会话与来源](_bmad-output/implementation-artifacts/ai-evidence.md)
- **建议** Codex 提议从器材管理页进入当前器材的待审批列表。备选为新工作台或改变旧入口的默认筛选。
- **判断** 本轮采用现有筛选直达。延后实时提醒和工作台，舍弃替换旧入口。依据 FR-07、NFR-01、NFR-02、AD-1、AD-5，及 12 月 12 日截止的工期。由组长授权自行选题和执行，具体取舍由 Codex 提出并落实，待组员评审。
- **结果** 追加 AC-07.2、故事 2.8 和冲刺状态。先提交影响分析 b3de8d4，再提交模板和测试 8c3e7a0。
- **验证** 旧模板专项测试失败，新模板专项通过。两台器材和多种状态的交集正确。拒绝学生、审批完成后移出、无记录空态及读操作快照均通过。 [提案与取舍表](_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-11.md) · [验证输出](_bmad-output/implementation-artifacts/spec-2-8-pending-booking-shortcut.md)

## D-026 2026-12-04 C 采用统一的应用入口和数据库

- **触发** 故事 1.2 开工。B 已有预约服务，C 要提供 A、B、C、D 都能使用的启动与建库入口。
- **方案** 架构评审比较了单 Flask 应用、独立前后端和拆分服务。
- **判断** 接受单 Flask 应用与共享 SQLite 文件。C 按 AD-1、PC-05 落地，以减少本地演示时的部署和跨服务鉴权工作。
- **结果** C 注册 B 的预约蓝图，交付 `init-db` 和样例数据，供各模块使用同一数据库。
- **验证** 故事 1.2 阶段共 31 项测试通过。临时库初始化后，实际启动 Flask 并收到首页 HTTP 200。[故事 1.2](./_bmad-output/implementation-artifacts/spec-1-2-app-bootstrap.md) · [PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7)

## D-027 2026-12-04 C 修改登录会话的数据库隔离

- **触发** 故事 1.3 实现复核。切换 SQLite 文件后，两套库里可能碰巧有相同的用户 ID。
- **方案** 原有会话签名如果只依赖相同的应用密钥，切库后旧会话存在被另一套库接受的风险。
- **判断** 修改原做法。依据 NFR-01 和 PC-05，按数据库绝对路径隔离会话签名，使会话对应实际使用的库。
- **结果** 继续沿用 Flask 会话和数据库角色校验，补上不同数据库之间的会话隔离。
- **验证** 用同一个密钥和两个数据库复测，旧会话无法通过另一套库的页面及 B 预约接口鉴权。故事 1.3 阶段 38 项测试通过。[故事 1.3](./_bmad-output/implementation-artifacts/spec-1-3-session-auth.md)

## D-028 2026-12-04 C 接受统一的预约起止边界

- **触发** C 在交接中整理 Q-02，A、B、C、D 需要对开始和结束瞬间使用相同口径。
- **方案** 采用左闭右开区间 `[starts_at, ends_at)`。开始时停止新约与审批，结束时在页面派生「已结束」，保留预约的业务状态。
- **判断** 接受这套边界。依据 FR-08、FR-10、PC-07，开始瞬间已属于使用中，结束瞬间允许管理员取消仍有效的预约。
- **结果** 写入定稿 PRD，由 B 的共享服务执行时间规则，C 的管理员入口沿用，D 负责整点验收。
- **验证** 验收覆盖开始瞬间取消被拒、结束瞬间取消成功，以及结束后仍不可重约。[PRD 定稿](https://github.com/lanjiang2121/lab-equipment-booking/pull/3) · [验收记录](./_bmad-output/implementation-artifacts/acceptance-record-v1.md)

## D-029 2026-12-05 C 修改器材登记后的页面跳转

- **触发** 故事 1.5 自审发现，SQLite 的大整数器材 ID 经浏览器解析后可能被舍入，登记完成后可能选错器材。
- **方案** 前端根据响应里的数字 ID 拼接地址，或者直接使用服务端生成的选择器地址。
- **判断** 修改前端拼地址的做法，采用服务端生成的地址。依据 FR-01 的验收要求，登记成功后应选中刚创建的器材。
- **结果** `201` 响应提供跳转地址。选择器也展示器材 ID，便于区分同名记录。
- **验证** 用器材 ID `9007199254740993` 验证跳转，并检查两个同名器材可按 ID 区分。[故事 1.5](./_bmad-output/implementation-artifacts/spec-1-5-admin-equipment.md) · [PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9)

## D-030 2026-12-05 C 接受同器材时段的事务内重叠检查

- **触发** 故事 1.6 实现 Q-05。管理员可能同时给同一台器材提交两个有交集的开放时段。
- **方案** 写入前在事务外检查，或者先取得共享写锁，把重叠检查和插入放进同一个事务。
- **判断** 拒绝事务外先查再写，采用锁内检查。依据 AC-02.2、AD-3 和 PC-03，事务外读取可能让两次并发操作同时基于旧数据通过。
- **结果** C 在 `app/slots.py` 按器材检查开放时段的重叠。允许首尾相接，也允许不同器材开放相同时间段。
- **验证** 并发开放重叠时段得到一项 `201` 和一项 `409 SLOT_OVERLAP`。PR #9 阶段 51 项 Python 测试通过。[故事 1.6](./_bmad-output/implementation-artifacts/spec-1-6-admin-slots.md) · [PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9)

## D-031 2026-12-05 C 拒绝把异常筛选退回为全量查询

- **触发** 故事 2.4 自审发现，重复传入器材或状态参数时，原处理可能退化为无筛选。
- **方案** 继续使用默认查询，或者明确拒绝重复参数并告诉管理员哪个字段有问题。
- **判断** 拒绝默认查全部，采用 `422`。依据 FR-07，管理员发出的筛选条件应与页面和 API 的实际结果对应。
- **结果** 预约页面与 API 共用查询。重复值返回 `422`，页面保留另一项有效选择，并提示出错字段。
- **验证** 测试覆盖单项筛选、组合筛选、重复参数，以及学生访问管理入口返回 `403`。故事 2.4 阶段 56 项 Python 测试通过。[故事 2.4](./_bmad-output/implementation-artifacts/spec-2-4-admin-booking-schedule.md)

## D-032 2026-12-07 C 接受管理入口与共享预约服务的分工

- **触发** 故事 2.6 开始接入通过、驳回和管理员取消，需要确定正式路由与状态服务由谁维护。
- **方案** 方案 A 由 C 维护管理员页面、路由和校验，由 B 维护共享状态服务。方案 B 由 B 同时实现正式管理入口。
- **判断** 接受小组确认的方案 A。依据 FR-08 至 FR-11 和 PC-10，C 可沿用管理员鉴权，审批、驳回和取消都走 B 的统一状态与占用规则。
- **结果** C 的三个正式管理操作分别调用对应的 B 服务。成功或遇到状态冲突后，页面按当前筛选刷新。
- **验证** 管理员审批与学生本人取消并发时，一方返回 `200`，另一方返回 `409 BOOKING_STATE_CONFLICT`，数据库终态与胜方一致。[分工原始决定](#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10)

## D-033 2026-12-07 C 接受关闭与预约共用写锁并保留历史

- **触发** 故事 2.7 要处理管理员关闭时段与学生预约同时发生的情况。
- **方案** C 复用 B 的写事务和有效占用判断，在同一把 SQLite 写锁内复查状态并关闭时段。
- **判断** 接受。依据 AC-12.3、AD-3 和 NFR-02，关闭决定必须依据锁内读到的当前占用。关闭后保留时段 ID 及历史预约的关联。
- **结果** 仅当开放时段没有有效预约时，C 才把时段改为 `CLOSED`。
- **验证** D 分别复验了两种锁序。关闭先成功时学生收到 `409 SLOT_CLOSED`。预约先成功时管理员收到 `409 SLOT_HAS_ACTIVE_BOOKING`，时段保持开放。[PR #11](https://github.com/lanjiang2121/lab-equipment-booking/pull/11) · [D 的并发验收](https://github.com/lanjiang2121/lab-equipment-booking/pull/11#issuecomment-7581141888)

## D-034 2026-12-09 C 拒绝让不兼容的旧数据库继续初始化

- **触发** A 在 PR #7 复现了旧 SQLite 库初始化显示成功，但管理员驳回预约时返回 `500`。旧表的状态约束缺少 `REJECTED`。
- **方案** A 提出升级可迁移的旧结构，或提前拒绝不兼容的旧库。Codex 协助复核并给出提前检查的修复补丁。
- **判断** C 接受提前检查和报错的方案，旧库迁移留给单独的备份与验证流程。依据 FR-08、NFR-02，初始化应尽早发现违反状态约定的问题，并保留已有数据。
- **结果** C 将补丁应用为提交 `055c313`。后来 A 在 PR #10 恢复了合并中被移除的检查，B 在 PR #15 补上了大写表名的边界。
- **验证** 两种初始化命令均能拒绝旧库，原文件字节保持一致。C 报告 39 项测试通过，A 复审通过。[C 的修复回复](https://github.com/lanjiang2121/lab-equipment-booking/pull/7#issuecomment-7546607731) · [PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)

## D-035 2026-12-10 C 对器材查询联调先要求修改、后接受

- **触发** C 在 12 月 8 日评审 A 的 PR #12，发现「查询器材」链接加在临时落地页。接入 C 后，管理员实际进入由正式模板渲染的 `/admin`。
- **方案** 将链接移到正式管理页，合并时同时保留管理员、器材两个蓝图，并让两端共用 `list_equipment`。
- **判断** C 首轮提交 `Request changes`。依据故事 1.4 的验收条件，管理员必须能在实际进入的页面打开器材查询。修复后，C 提交 `Approve`。相关入口缺口也见 D-018。
- **结果** 正式 `/admin` 提供「查询器材」入口，管理端和学生端读取同一器材与时段标识。
- **验证** C 验证了登记、开放、学生查询及关闭后的刷新。旧时段提交返回 `409 SLOT_CLOSED`。C 本地复跑 77 项 Python 测试和 3 项管理页 JavaScript 测试，全部通过。[修改要求原文](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6235570552) · [复审原文](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6274189034)

## D-036 2026-12-11 C 接受管理员安排与我的预约的联调结果

- **触发** D 提交 PR #13 后，C 需要复核管理员安排与学生「我的预约」是否反映同一条业务记录。
- **方案** 使用正式入口，对照同一预约 ID、变更后的状态、分别保留的驳回与取消历史、结束标记及越权拒绝结果。
- **判断** C 复核后接受。依据 FR-06、FR-08、NFR-01 和 NFR-02，两端状态一致，学生越权请求也应保持预约及占用原样。
- **结果** C 在 PR #13 提交 `Approve`，保留跨模块复核意见。
- **验证** C 在 `d5d9faf` 复跑 119 项常规测试全部通过，并核对学生访问管理接口返回 `403`。[PR #13 的 C 侧复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13)

## D-037 2026-12-11 C 接受实验 B 专项结果并保留后续改进

- **触发** 实验 B 的故事 2.8 给管理页增加「查看本器材待审批」。C 检查新入口与现有管理流程能否共存。
- **方案** 快捷入口复用原预约安排，预设当前器材和待审批状态。原入口继续用于查看各类状态。
- **判断** C 接受 AC-07.2 的专项验收结果。另提出非阻塞建议：登记或开放时段的请求还在处理中时，也应限制快捷链接跳转，避免管理员错过操作反馈。
- **结果** C 在 PR #14 提交专项通过意见。组长在提交前验收中将快捷链接的等待处理列为后续改进。实验 B 的原始选型见 D-025。
- **验证** 核对跨器材隔离、审批后从待审批列表移出、空结果和学生访问返回 `403`。故事 2.8 随交付完成。[PR #14 的 C 侧评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/14) · [提交前验收](./_bmad-output/implementation-artifacts/acceptance-record-v1.md#8-提交前验收)

## D-038 2026-12-11 评审意见在已合并 PR 之后怎么落地

- **触发** B 在 #13 复核中要求补齐 3.5 的三端视图断言与整行快照，但 #13 已于 `d5d9faf` 合并，`main` 同时前进到 `d06c266`（含 #15）。
- **建议** 智能体提议把改动追加到 `d/integration-3-3`，再请 GitHub 重新打开 #13。
- **判断** 不采纳。已关闭的 PR 不能当作同一评审闭环重开；且直接改写已合并历史会让组长的复验记录失效。改为保留分支上的提交，另开只含测试文件的补丁 PR。
- **结果** 断言先落在 `00ae1b4`，只改 `tests/test_acceptance_concurrency.py`，与 `d06c266` 试合并无冲突；随后由组长以 `6acf74c` 录入交付分支，内容与 `00ae1b4` 逐行相同，最终随 #14 合并进入 `main`。
- **验证** `git diff 6acf74c^ 6acf74c` 与 `git diff 00ae1b4^ 00ae1b4` 文本完全一致（各 4213 字符）；3.5 用例 6 passed；常规回归 125 passed / 100 subtests（含实验 A 对照文件，未跟踪）。

## D-039 2026-12-11 实验 A 对照组的信息隔离边界

- **触发** 实验 A 的 Y 路径要求“干净会话只口述需求”，但仓库里同时存在 X 的 spec、决策日志与实现代码。
- **建议** 智能体提议在仓库内另建目录执行，不限制可读文件。
- **判断** 不采纳。对照组一旦能读 `_bmad-output/`、`decision-log.md`、`project-context.md` 或 X 的用例，就成了照抄，对照会失效。改为白名单：只允许读 `app/` 与其它测试。
- **结果** 两条故事的 Y 产出 `tests/test_concurrent_acceptance.py`（473 行 6 例）与 `tests/test_permission_acceptance.py`（422 行 19 例），`app/` 一行未改。
- **验证** `git status` 只显示这两个未跟踪文件；6 passed / 2 subtests、19 passed / 39 subtests。

## D-040 2026-12-11 3.6 对照组用例更多时不回填 X

- **触发** Y 的 3.6 写出 19 例 / 39 subtests，X 的 `tests/test_acceptance_permissions.py` 只有 4 例 / 8 subtests。
- **建议** 智能体建议把 Y 的用例并入 X 的 3.6，提高覆盖率。
- **判断** 不采纳。X 的 3.6 按四类验收要求分组，例数不是质量指标；并入会让实验 A 的两组数据失去独立性，也混淆“同一标准评审”的口径。差异只记入回顾，作为“缺少故事卡约束时用例会自行扩张”的证据；要提升覆盖率另立故事。
- **结果** X 的 3.6 用例未改，Y 文件保持未跟踪的实验产物。
- **验证** `git diff -- tests/test_acceptance_permissions.py` 为空；[回顾](retrospective.md)的“实验 A”一节已记录 19 对 4 的差异。

## D-041 2026-12-04 故事 1.4 复用真实登录验证器材查询

- **触发** A 在 Build 会话第 1 轮要求同步主分支并实施 1.4。主分支已有预约服务，C 的建库和登录当时在独立提交上。
- **建议** Codex 提议沿用现有 Flask 契约和 C 的实际登录流程，在 HTML 和 JSON 中共用器材查询。首轮测试后，独立评审指出 README 仍把查询页写成占位页，原排序测试也会被 SQLite 的默认遍历顺序掩盖。
- **判断** A 指定以同步后的代码开展实施。Codex 在此次实施中采用 C 的依赖和共用查询，随后按智能体评审修正说明和测试。共用数据与会话对应 FR-01、FR-03、NFR-01、AD-1 和 AD-5。
- **结果** 登录后的学生与管理员读到同一器材列表，以 ID 顺序展示。发布前同步启动说明，覆盖异常角色、登记后刷新和错误响应。
- **验证** Build 会话记录复跑 42 项通过，代码见 [d759e5f](https://github.com/lanjiang2121/lab-equipment-booking/commit/d759e5f)。C 随后在正式管理端联调提出入口修正，记录于 D-035。[会话摘录](_bmad-output/implementation-artifacts/build-chat-evidence.md#故事-14查询器材列表)

## D-042 2026-12-05 故事 1.7 保留 A 基线并共用可约判定

- **触发** A 在 Build 会话第 2 轮交接 C 的 1.5、1.6，要求保留现有 1.4 提交。涉及合并、重放或共享契约差异时，先说明影响并等 A 确认。
- **建议** Codex 预检发现直接合入 C 会导致路由注册、测试和 README 冲突，现有结构与契约已能实现查询。建议先在当前分支以样例库验收，并标明正式入口待联调。AI 评审随后建议缩小过期候选范围并补事务和序列化边界。
- **判断** A 明确要求页面与 API 在同一读快照内采样一次 UTC 时间，调用 B 的判定，提交业务留给 2.3。Codex 依据该约束保留基线并落实评审修订。对应 FR-03、FR-11、NFR-02、AD-2 和 AD-7。
- **结果** 列表排除关闭、已开始及有效占用的时段，取消或驳回后仍满足条件的时段可再次显示。事务结束后再渲染或序列化。
- **验证** Build 回合记录 1.7 六项、1.4 五项及全套 48 项通过。同一测试模拟另一连接提交，当前读快照保持一致，下一次查询看到新占用。见 [29b95d1](https://github.com/lanjiang2121/lab-equipment-booking/commit/29b95d1) 和 [C 的正式联调复审](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6274189034)。[会话摘录](_bmad-output/implementation-artifacts/build-chat-evidence.md#故事-17查询当前可约时段)

## D-043 2026-12-05 故事 2.3 冲突后刷新并由学生重选

- **触发** A 在 Build 会话第 3 轮交接 B 的预约接口。页面需要处理学生打开后，时段被另一个请求占用、关闭或到达开始时刻的情况。
- **建议** Codex 提议复用详情页和既有接口。其独立评审发现刷新失败时缺少原页重试入口，初版读取大整数时段 ID 依赖新版浏览器的解析特性。
- **判断** A 明确要求 409 后保留当前器材并要求学生重选，提交成功以 B 的响应为准。Codex 按该边界实现，随后按智能体评审加入刷新重试和精确 ID 处理。依据 FR-03 至 FR-05、NFR-02、AD-5 和 AD-6。
- **结果** 页面等待提交时禁用按钮。收到 201 后展示待审批，收到不同业务 409 后提示原因并刷新可约列表，等待学生重新选择。
- **验证** Build 当轮 5 项 Chrome 测试和 48 项 Python 测试通过。B 后来在 PR #12 复核三类冲突、精确 ID 与 CSRF，并链接 D 的「我的预约」浏览器联调。见 [91ef4e3](https://github.com/lanjiang2121/lab-equipment-booking/commit/91ef4e3) 和 [B 的复验](https://github.com/lanjiang2121/lab-equipment-booking/pull/12#pullrequestreview-6293476401)。[会话摘录](_bmad-output/implementation-artifacts/build-chat-evidence.md#故事-23从器材页面提交预约)

## D-044 2026-12-05 B 维护状态服务并由 C 接入管理员路由

- **记录日期** 2026-12-05
- **状态** B 成员已确认方案 A
- **触发** 开始复核故事 2.1、2.2、2.5 前，确认它们与故事 2.6 的责任边界。[史诗与故事](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/epics.md#epic-2-预约与审批)

**智能体建议** Codex 推荐方案 A，将业务状态和事务保留在已合入的共享服务，由 C 接入正式管理员页面与路由。[B 的方案确认](_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验)

| 备选 | 取舍 |
| --- | --- |
| A · B 维护共享服务，C 接入管理员入口 | 2.1、2.2 的学生写接口由 B 持有。2.5 的通过、驳回和管理员取消命令由 B 持有。C 在 2.6 负责管理路由、鉴权、请求格式与页面，合法请求调用对应的 B 命令一次。 |
| B · B 同时实现正式管理员入口 | B 可直接交付管理操作的 HTTP 流程，同时需要调整 2.6 归属，与 C 重新划分管理员蓝图、登录和页面的集成职责。 |

**成员决定与依据** 采用 A。先复用已合入的 B 实现。学生取消和管理员审批都要以同一笔预约的当前状态为准，并在同一套 SQLite 写事务规则下争用。通过审批会保留占用，取消和驳回会释放占用。由 C 接入正式管理入口可以沿用 C 的角色校验和页面，B 负责状态、占用与事务。对应 FR-04、FR-05、FR-08 至 FR-11、NFR-01、NFR-02，以及 AD-2 至 AD-6。[架构主干](_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md)

**交付与验证**

| 故事 | B 现有入口 | 核对方法 |
| --- | --- | --- |
| 2.1 提交并占用 | `POST /api/bookings` → `create_booking` | 核对 `201 PENDING` 及归属。同一时段并发一笔成功，另一笔返回 `409 SLOT_OCCUPIED`；不同器材的同一时间可分别预约。 |
| 2.2 学生取消 | `POST /api/bookings/<booking_id>/cancel` → `cancel_student_booking` | 本人待审批可取消，他人及已通过状态分别拒绝。取消后由另一人重约，再重放旧请求，核对新预约继续占用。 |
| 2.5 管理员共享服务 | `approve_booking`、`reject_booking`、`cancel_admin_booking` | 核对通过后的占用、驳回后的释放、管理员取消的起止边界，以及管理员取消后重约和旧请求重放。 |

**B 当轮验证** 本轮运行 `python -m unittest discover -s tests -v`，25 项测试通过。新增用例确认管理员取消已通过预约后，另一位学生可以重约。对旧 ID 重发管理员取消请求返回 `409 BOOKING_STATE_CONFLICT`，新预约仍有效。B 的测试覆盖实际学生写路由和测试管理员路由。C 和 D 使用正式入口联调时，把服务端时钟固定在时段开始前，对同一笔待审批预约同时发起管理员通过和学生本人取消，两种先获锁的顺序均应出现一个 `200` 和一个 `409 BOOKING_STATE_CONFLICT`。审批先提交时终态为 `APPROVED`，有效占用为 1。取消先提交时终态为 `CANCELLED`，有效占用为 0。B 记录这条决策时，正式入口的联调结果待复核。[模块测试](tests/test_booking.py) · [四模块接口约定](_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)

**后续正式入口验证** 管理员审批和学生取消争用同一预约时，整站测试覆盖两种先获锁的顺序。一方返回 200，另一方返回 409，数据库终态和三端读回与胜方一致。[并发验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md#3-nfr-02-状态一致性) · [B 的复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/10)

[人机确认原文](_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验) · [PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8)

## B 成员的决策与评审记录

张建鑫（GitHub `tuski-yy`）负责共享架构、预约与取消。B-01 对应原有 D-044。B-02 至 B-12 是 B 汇总或参与落地的架构与业务取舍，B-13 至 B-16 记录 B 的修复决定及交叉评审结论。原有 44 条 D 编号用于追溯小组决策。

### B-01 采用方案 A，B 维护预约状态服务，C 接入管理员入口

2026-12-05，B 本人确认「同意A 帮我把决策写入decision.md 接下来 帮我进行实现 完成后放入我们小组的仓库」。分工备选、三条故事的验收及后续正式入口联调见 D-044。 [原始决策](#d-044-2026-12-05-b-维护状态服务并由-c-接入管理员路由) · [会话证据](_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验)

### B-02 至 B-08 共享架构取舍

B 在 PR #4 汇总并交付 AD-1 至 AD-7。备选与测试依据来自架构稿和模块交付记录。 [架构决策原稿](_bmad-output/planning-artifacts/architecture/booking/architecture.md) · [架构主干](_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md) · [B 架构与实现 PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4)

| 编号 | 备选 | 取舍与依据 | 落地与验证 |
| --- | --- | --- | --- |
| B-02 · AD-1 应用结构 | 独立前后端或拆服务 | 首版采用 Flask、Jinja 和同源 JSON 的分层模块化单体，减少部署与跨服务身份传递。 | C 的应用统一注册各模块。四模块联调覆盖正式登录、登记、开放、预约、取消和重约。[整站联调](tests/test_integration_flow.py) |
| B-03 · AD-2 共享可约判定 | 持久化 `is_bookable`，或由页面各自判断 | 从时段开关、时间和 `PENDING` / `APPROVED` 占用即时派生可约性。 | A 与 B 共用 `slot_unavailable_reason`，C 关闭时段共用有效占用判定。A 查询与提交冲突后的刷新已复核。[A 接入 PR #12](https://github.com/lanjiang2121/lab-equipment-booking/pull/12) |
| B-04 · AD-3 事务内复查 | 写事务外预读，或在单个应用进程内加锁 | 共用 `BEGIN IMMEDIATE`，取得写锁后重读状态并采样 UTC 时间。以提交成功为准，失败回滚。 | 同一时段抢约、关闭与预约、审批与学生取消各自的竞争结果已复验。[并发测试](tests/test_acceptance_concurrency.py) |
| B-05 · AD-4 有效预约唯一 | 对 `slot_id` 全量唯一，或只由应用层先查后写 | 对 `PENDING`、`APPROVED` 建部分唯一索引。预约状态操作按 `booking_id` 和当前状态定位，保留历史与重约能力。 | 同时段最多一笔有效预约，不同器材可各自预约。重约得到新 ID，两种旧取消请求重放均有回归。[模块测试](tests/test_booking.py) |
| B-06 · AD-5 身份与权限 | 依据页面按钮判断权限，或另建令牌体系 | Flask 同源会话识别身份，服务端读取角色并校验归属，写请求校验 CSRF。 | 有效学生会话可预约。越权访问、错误或失效令牌及退出后的请求已复验。[B 方联调](_bmad-output/implementation-artifacts/b-review-2026-12-11.md) · [权限测试](tests/test_acceptance_permissions.py) |
| B-07 · AD-6 错误语义 | 所有失败返回通用提示 | 使用统一错误结构。业务冲突返回 `409` 和对应业务码，锁等待超时返回 `503 DB_BUSY`。提交时按关闭、时间不可约、占用的顺序判断。 | A 对冲突保留当前器材并刷新；并发测试核对响应与数据库终态。[接口约定](_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) · [B 方验收复核](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) |
| B-08 · AD-7 单库与连接生命周期 | 各模块单独存库，或多个请求共用连接 | 统一 SQLite 文件，按请求建立并关闭连接，开启外键。B 提供写事务适配，C 管理数据库配置与初始化。 | 真实集成入口与独立会话复用同一测试库，锁竞争按不同连接验证。[B 接入说明](booking/README.md) · [整站验收](_bmad-output/implementation-artifacts/acceptance-record-v1.md) |

### B-09 至 B-12 规则确认与预约回归

| 编号 | 原问题或备选 | B 执行的判断 | 验证 |
| --- | --- | --- | --- |
| B-09 · 预约与审批时间边界 | 预约和通过审批的截止点、进行中取消限制，以及页面时间展示口径。 | 联调以开始时刻截止预约和通过审批。管理员可在开始前或到达结束时取消有效预约，进行中 `[starts_at, ends_at)` 返回 `409 BOOKING_IN_PROGRESS`。数据库保存 UTC 秒。联调页面按 `Asia/Shanghai` 展示是原架构建议。 | 模块测试核对开始与结束边界，正式管理员路由另验取消规则。[接口约定](_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) · [PR #10](https://github.com/lanjiang2121/lab-equipment-booking/pull/10) |
| B-10 · 区分取消与驳回 | 早期草案把未批准记为管理员取消，定稿 PRD 要求单独保留驳回结果。 | 按定稿保留四态。待审批可通过或驳回，通过后继续占用，驳回与取消释放占用并保留原记录。学生仅能取消本人待审批记录。 | PR #4 通过 24 项测试，含驳回后重约、已通过记录不可驳回。D 随后验证四态和历史展示。[PR #4](https://github.com/lanjiang2121/lab-equipment-booking/pull/4) · [共享 D-003](#d-003-2026-12-04-驳回状态回归四态否决无-rejected) |
| B-11 · 同器材时段重叠和关闭 | 是否接受时间段交集，以及关闭与学生提交同时发生时的结果。 | 沿用定稿规则，在写事务内拒绝同器材时段重叠，允许相邻区间和跨器材相同时间。关闭先提交，预约返回 `SLOT_CLOSED`。预约先提交，关闭返回 `SLOT_HAS_ACTIVE_BOOKING`。开放与关闭的入口由 C 持有。 | B 核对了开放、有效占用和两种关闭竞态的终态。[PR #9](https://github.com/lanjiang2121/lab-equipment-booking/pull/9) · [PR #11](https://github.com/lanjiang2121/lab-equipment-booking/pull/11) · [B 方联调](_bmad-output/implementation-artifacts/b-review-2026-12-11.md) |
| B-12 · 重约后重放旧取消 | 原补测覆盖学生的旧取消请求。管理员取消已通过预约之后的旧请求也需要覆盖。 | 在故事 2.1、2.2、2.5 的复核中补管理员旧取消回归。用旧 ID 重发请求应返回 `409 BOOKING_STATE_CONFLICT`，并保留新 ID 对应的有效占用。 | PR #8 新增该用例，25 项模块测试全部通过。[PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) · [模块测试](tests/test_booking.py) |

### B-13 至 B-16 交叉评审和处置

| 编号 | 原问题 | B 的判断与处置 | 事后证据 |
| --- | --- | --- | --- |
| B-13 · 大写表名旧库 | 缺少 `REJECTED` 的旧预约表使用大写表名时，兼容检查可能漏检。 | 沿用 C 已确定的不兼容旧库阻断策略，按 SQLite 表名规则识别旧表。检测到不兼容时停止初始化并保留原文件。 | PR #15 补旧库回归，检查初始化报错和文件字节保持。[修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) · [旧库测试](tests/test_app_bootstrap.py) |
| B-14 · 管理页慢请求期间切换筛选 | 登记器材或开放时段的请求尚未完成时，筛选提交可能导航离开结果页。 | 写请求期间暂停筛选并在提交处理处拦截，响应后恢复。 | PR #15 用 Chrome 挂起两类真实写请求，检查等待期间拦截和响应后恢复。该分支通过 80 项 Python、6 项 Chrome、3 项 Node.js 测试。[修复 PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) · [浏览器测试](tests/browser/test_equipment_booking.py) |
| B-15 · 竞态验收核对三端 | PR #13 的回归已覆盖双方响应与数据库终态，评审还需核对页面各自读到的结果。 | B 复跑六项并发与锁超时用例，并另行核对 A、C、D 正式 API。评审建议将每种竞态的三端读回、胜者预约 ID 和状态、锁超时前后完整行纳入验收断言。 | B 在 #13 留下评论。最终候选的复验另见交付记录。[B 方评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6293477498) · [验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md) |
| B-16 · 实验 B 待审批快捷入口 | CR-B01 由组长授权。组长分工下的方案保留原预约安排，并从器材管理直达该器材的待审批列表。 | B 复核故事 2.8 的预约接口接入，确认快捷入口复用已有器材与 `PENDING` 筛选。复核通过，原方案归属见共享 D-025。 | 在 `46e1136` 复跑器材隔离、空结果、审批后列表变化和学生请求 `403` 等专项，并通过 121 项 Python 与 3 项 Node.js 测试。B 已提交评审，PR #14 已合并。[共享 D-025](#d-025-2026-12-11-实验-b-保留原预约安排并增加待审批快捷入口) · [B 方评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/14#pullrequestreview-6293800151) |

### 补充证据

- 会话摘录、实际工具和已核实的模型版本见 [AI 使用证据](_bmad-output/implementation-artifacts/ai-evidence.md#b-成员的方案取舍与复验)。
- 12 月 11 日 B 补齐共享决策 D-003、D-004、D-010、D-020、D-025 的验证来源，并校正共享架构编号引用。各决策的原判断人以共享日志为准。 [补录提交](https://github.com/lanjiang2121/lab-equipment-booking/commit/d491f4b93e9191348fc659542e52680713ec345b) · [共享日志的证据补记](#五条取舍的证据补记)
