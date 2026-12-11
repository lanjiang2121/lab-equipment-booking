# 决策日志

记录小组在本仓库中参与的实际决策：智能体提了什么、我们怎么判断、依据哪条 FR/NFR/AD/PC、改动了哪些产物、事后是否被验证。

历史基线 24 条，另附 D-025 自拟实验记录。历史基线中**否决或实质修改智能体输出 19 条**（D-003、D-004、D-005、D-006、D-007、D-008、D-009、D-010、D-012、D-013、D-016、D-017、D-018、D-019、D-020、D-021、D-022、D-023、D-024）。

> 说明：`验证` 一栏只写已经跑过的证据（测试、提交、文件），未发生或未完成的写明「待验证」，不以计划代替结果。

---

## 四位成员的决策索引

按成员列出可定位的实际判断、实现取舍或评审结论。完整决策记录及原编号见下文。

| 成员 | 决策与依据 | 落地及复验 |
| --- | --- | --- |
| A · 江永岚（组长） | 老师未下发本组具体变更时，授权采用自拟变更开展实验 B。D-025 记录了 Codex 拟定并实施的具体取舍：保留原入口，复用已有器材与待审批筛选，暂缓工作台和提醒。 | [变更提案](_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-11.md) · [故事 2.8 的前后对照](_bmad-output/implementation-artifacts/spec-2-8-pending-booking-shortcut.md) |
| B · 张建鑫 | 选定方案 A，由 B 维护预约状态服务，C 接入正式管理员入口，避免页面和服务分别维护同一套状态及占用规则。 | [B 的原始决策](decision.md) · [分工与回归 PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) |
| C · 李绍光 | 在应用初始化路径识别不兼容的早期数据库。如果旧表缺少 `REJECTED` 等必需状态，停止初始化并保留原库。 | [C 的应用初始化 PR #7](https://github.com/lanjiang2121/lab-equipment-booking/pull/7) · [旧库回归](tests/test_app_bootstrap.py) · [B 后续补测大写表名](https://github.com/lanjiang2121/lab-equipment-booking/pull/15) |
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

B 确认由 B 维护预约服务和共享事务，C 接入正式管理员入口，D 用同一套入口验证状态和占用。分工备选与 B 的 25 项模块回归保留在 [PR #8](https://github.com/lanjiang2121/lab-equipment-booking/pull/8) 和[原始分工决定](decision.md)。正式路由的后续结果见[首版验收记录](_bmad-output/implementation-artifacts/acceptance-record-v1.md)。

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
