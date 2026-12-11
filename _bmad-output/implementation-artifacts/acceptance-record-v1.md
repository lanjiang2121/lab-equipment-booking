# 首版验收记录

- **验收日期**：2026-12-10（复跑）
- **验收范围**：Epic 3 故事 3.6（NFR-01 权限、NFR-02 状态一致性），覆盖 3.1～3.6 全部实现
- **被测提交**：`764bf1b`（`d/integration-3-3`，已合并 `main` 的 #7～#12，含 3.1～3.6 实现、验收用例与浏览器用例）
- **验收人**：D（我的预约、测试与实验）

## 1. 环境与启动

| 项目 | 实测值 |
| --- | --- |
| 操作系统 | Windows（PowerShell 5.1） |
| Python | 3.15.2（venv，`python -m venv .venv`） |
| Flask / Jinja2 | 3.1.3 / 3.1.6（`pip install -r requirements.txt`，清华镜像） |
| 数据库 | `instance/booking.sqlite3`（`init-db --demo` 新建） |
| 服务地址 | `http://127.0.0.1:5057`（`flask --app app run --port 5057`） |
| 克隆方式 | `git clone` 本地仓库到独立目录，HEAD = `764bf1b` |

启动按 README 的 C 模块流程执行，`init-db --demo` 输出：

```
数据库已初始化：...\clone\instance\booking.sqlite3
本次新增的样例账号及临时密码：
demo_admin: ****
demo_student1: ****
demo_student2: ****
```

HTTP 实测（服务日志为原始记录）：

| 请求 | 结果 |
| --- | --- |
| `GET /` | `200`，`{"data":{"status":"ok"}}` |
| `GET /login` | `200` |
| `POST /login`（demo_student1） | `303` → `GET /equipment` `200` |
| `GET /me/bookings`（学生会话） | `200`，页面含「我的预约」 |
| `GET /admin`（学生会话） | `403` |
| `GET /api/admin/bookings`（学生会话） | `403` |

## 2. NFR-01 权限

| 场景 | 关联 AC | HTTP | 业务码 | 数据结果 | 用例 |
| --- | --- | --- | --- | --- | --- |
| 学生会话请求 8 个管理入口（登记、开放、关闭、管理时段查询、管理预约查询、通过、驳回、管理员取消） | NFR-01 | 403 ×8 | `FORBIDDEN` | `slots`/`bookings`/`equipment` 快照与请求前一致；原预约仍 `PENDING` 且占用 | `test_01_student_is_refused_by_every_admin_entrypoint` |
| 甲有 `APPROVED`、乙另有记录，甲直访管理预约页 | NFR-01 | 403 | 页面错误体 | 页面不含乙与任何预约状态文案；甲仍 `APPROVED` 且占用；A 不列该时段 | `test_02_student_cannot_reach_admin_schedule_or_admin_cancel` |
| 甲直接请求管理员取消本人已通过预约 | NFR-01 | 403 | `FORBIDDEN` | 状态与占用不变 | 同上 |
| 乙用自己的会话取消甲的 `PENDING` | AC-09.1、AC-11.2 | 403 | `FORBIDDEN` | 甲仍 `PENDING`、占用保持；A 不列该时段 | `test_03_student_cannot_cancel_someone_elses_pending_booking` |
| 甲用学生会话取消本人 `APPROVED` | AC-09.3、AC-11.2 | 409 | `BOOKING_STATE_CONFLICT` | 仍 `APPROVED`、占用保持；A 不列该时段 | `test_04_student_cannot_cancel_own_approved_booking` |

## 3. NFR-02 状态一致性

| 场景 | 关联 AC | 终态 | 三端刷新 | 用例 |
| --- | --- | --- | --- | --- |
| 通过待审批 | AC-06.1、AC-08.1 | `APPROVED`，占用保持 | C 与 D 均为已通过；A 不列；乙提交 409 | `test_01_approval_keeps_occupancy_and_is_visible_everywhere` |
| 驳回 | AC-08.3 | `REJECTED`，释放 | C/D 已驳回；A 重列；新预约 ID 不同 | `test_02_rejection_releases_slot_and_allows_a_new_booking` |
| 三种取消后重约 | AC-09.2、AC-10.1、AC-11.1 | `CANCELLED` ×3，各时段各一笔新 `PENDING` | A 每次重列；新 ID 唯一有效 | `test_03_all_three_cancel_paths_release_the_slot_for_rebooking` |
| 进行中取消 | AC-10.2、AC-11.2、PC-07 | 保持 `PENDING` | 409 `BOOKING_IN_PROGRESS`；占用不变 | `test_04_admin_cancel_is_refused_during_the_slot` |
| 结束后取消 | AC-10.3、PC-07 | `CANCELLED`，释放 | D 同时显「已取消」「已结束」；A 仍不列；提交 409 | `test_05_cancel_at_ends_at_shows_cancelled_and_ended` |
| 旧取消重放 | AC-11.3 | 旧 `CANCELLED`、新 `PENDING` | 丙提交 409；乙仍唯一有效 | `test_06_replaying_an_old_cancel_cannot_touch_the_new_booking` |
| 关闭空时段 | AC-12.1 | `CLOSED` ×2 | C 显示两个 `CLOSED`；A 不列；提交 409 | `test_07_closing_slots_without_active_bookings` |
| 关闭被占用时段 | AC-12.2 | 仍 `OPEN` | 409 `SLOT_HAS_ACTIVE_BOOKING`；状态与占用不变 | `test_08_closing_is_refused_while_bookings_are_active` |
| 同人两笔历史 | AC-06.2 | `CANCELLED` + `REJECTED` | 两条都保留、分别显示 | `test_09_cancelled_and_rejected_history_stay_separate` |
| 抢约 | AC-05.1、AC-05.2 | 一笔 `PENDING` | 201/409；胜方 D 可见，败方无新增 | `test_01_same_slot_race_keeps_exactly_one_pending` |
| 通过与取消竞争 | AC-08.2 | `APPROVED` 或 `CANCELLED` | 200/409 `BOOKING_STATE_CONFLICT` | `test_02a`、`test_02b` |
| 关闭与预约竞争 | AC-12.3 | `CLOSED` 或 `OPEN`+`PENDING` | 200/409 与 201/409 两组 | `test_03a`、`test_03b` |
| 写锁超时 | AD-3、AD-6、PC-08 | 无变化 | 503 `DB_BUSY` ×2，快照一致；释放后 201/200 | `test_04_write_lock_timeout_returns_db_busy_and_data_stays_untouched` |

## 4. 汇总

| 级别 | 用例文件 | 数量 | 结果 |
| --- | --- | --- | --- |
| 首版必测（3.4） | `tests/test_acceptance_business_states.py` | 9 | 全通过 |
| 并发（3.5） | `tests/test_acceptance_concurrency.py` | 6 | 全通过 |
| 权限（3.6） | `tests/test_acceptance_permissions.py` | 4（8 subtests） | 全通过 |
| 回归 | `pytest tests --ignore=tests/browser` | 119 用例 / 98 subtests | 全通过 |
| 浏览器 | `tests/browser/test_me_bookings_browser.py` | 3 | 全通过 |

## 4.1 复跑记录（`764bf1b`，2026-12-10）

| 命令 | 结果 | 耗时 |
| --- | --- | --- |
| `uv run --with flask --with pytest python -m pytest tests --ignore=tests/browser -q` | 119 passed，98 subtests passed | 132.70s |
| `uv run --with flask --with pytest --with playwright python -m pytest tests/browser/test_me_bookings_browser.py -q` | 3 passed | 9.72s |
| 干净克隆 + `init-db --demo` + `flask --app app run` | 启动成功；`GET /` 200 `{"data":{"status":"ok"}}`、`/login` 200、登录 303、`/me/bookings` 200、学生访问管理入口 403 | — |

本文所有数字以 `764bf1b` 为准（该提交含全部代码与用例）。记录自身的后续文档提交不改变应用行为，因此未重跑；如评审要求严格到文档提交，可在 PR 头上再跑一次本节命令。此外，该提交已把 `main`（#7～#12）合入本分支，用例数由 118 增至 119。更早的 `0b04c9f`、`1f9c665` 记录均作废。

## 5. 遗留与限制

1. 浏览器级走查已用 Playwright 自带 chromium 完成（`tests/browser/test_me_bookings_browser.py`，3 passed）：提交、取消、他人重约、过期页面 409 均已验证。A 的 `tests/browser` 用例硬编码 `channel="chrome"`，本机未装 Google Chrome，`playwright install chrome` 因缺少管理员权限失败，故 A 的 5 个浏览器用例未能执行。
2. 本记录基于 `d/integration-3-3`（`764bf1b`，已将 #7～#12 合入）重跑；若 `main` 继续前进，需在最新 `main` 上再跑一次并更新被测提交号。
3. 3.6 断言 2 的页面 403 只断言语义（权限文案、无预约数据），未锁定 C 的具体文案，避免为他人页面写死字符串。

## 6. 组长交叉复验（2026-12-10）

PR #13 的组长评审覆盖 `d5d9faf`。随后本地整合当时的 `main`（`8581246`）与该 PR，在 `1500bd4` 上再次运行。以下为 Windows、Python 3.12 的结果。

| 检查 | 结果 |
| --- | --- |
| `python -m pytest tests --ignore=tests/browser -q` | 120 项通过，98 个子断言通过 |
| `tests/browser` | 8 项通过，3 个子断言通过。先用本机 Chrome 运行两套用例，待浏览器依赖下载完成后，再按默认浏览器配置重跑。两次结果相同，应用与测试代码一致。 |
| `node --test tests/admin-actions.test.js` | 3 项通过 |
| 干净克隆、`init-db --demo`、本地 HTTP 服务 | 首页 200，学生登录 303 至器材页，「我的预约」200，学生访问管理员预约 API 返回 403 `FORBIDDEN`。 |

[组长在 PR #13 的复核记录](https://github.com/lanjiang2121/lab-equipment-booking/pull/13#pullrequestreview-6278942984)

## 7. 最终交付候选复验

2026-12-11，北京时间。测试提交为 [`cbd6469a78`](https://github.com/lanjiang2121/lab-equipment-booking/commit/cbd6469a7835d85d520ee35561729f47678f40dd)。该快照包括 D 模块、B 的两项修复和实验 B 的待审批入口。`main` 已通过 [PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13)（`a3d387a19e`）与 [PR #15](https://github.com/lanjiang2121/lab-equipment-booking/pull/15)（`d06c266722`）完成代码合并，交付分支同步至 [`d06c266722`](https://github.com/lanjiang2121/lab-equipment-booking/commit/d06c2667226338a68dc0a97bb68191f0ac7d5088)。本节结论绑定候选提交。后续证据提交只更新文档和冲刺记录，应用、测试和依赖文件与被测快照一致。

| 验收 | 实测结果 | 证据 |
| --- | --- | --- |
| 常规 Python 回归 | 122 项、101 个子测试通过 | 权限、状态与并发套件，另包含旧库保护及故事 2.8 的专项断言 |
| 浏览器回归 | 9 项、5 个子测试通过 | 登记和开放慢请求期间的筛选保护，以及预约、取消与重约等既有流程 |
| 管理页 Node.js 回归 | 3 项通过 | 管理页提交与刷新逻辑 |
| 干净快照启动 | 初始化样例库，首页 200，学生与管理员登录，学生可进入「我的预约」 | 使用应用实际提供的 HTTP 入口与独立样例数据库 |
| 实验 B 与角色隔离 | 管理员从器材管理页进入待审批空列表，学生访问同一目标得到 403 | [故事 2.8 复验](spec-2-8-pending-booking-shortcut.md) · [B 方复核](b-review-2026-12-11.md) |

复验命令：`uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m pytest tests --ignore=tests/browser -q`、`uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m pytest tests/browser -q` 和 `node --test tests/admin-actions.test.js`。

B 对 3.5 的补强建议仍保留在 [PR #13](https://github.com/lanjiang2121/lab-equipment-booking/pull/13) 和 B 方复核记录中。现有整站并发套件通过，建议增加的三端读回和完整快照断言以其后实际提交为准。

## 8. 提交前验收

2026-12-11（北京时间）。最终被测提交为 [`6acf74ca`](https://github.com/lanjiang2121/lab-equipment-booking/commit/6acf74caee2e6f9953c1bb7137059f13a888a6b9)。在 PR #14 收录实验 A 后，带入 D 的 [3.5 补测提交 `00ae1b4`](https://github.com/lanjiang2121/lab-equipment-booking/commit/00ae1b467ef808843ade30914537c0985ed3cb64)，根据 B 的评审意见补齐并发结束后的读回和写锁超时完整行断言。本次保留 B、C 对故事 2.8 的通过意见，C 提出的慢请求期间快捷链接仍可跳转为非阻塞建议，列作后续改进。

| 项目 | 实测结果 |
| --- | --- |
| 常规 Python 回归 | 122 项通过，另有 101 个子测试通过 |
| 浏览器回归 | 9 项通过，另有 5 个子测试通过 |
| 管理页 Node.js 回归 | 3 项通过 |
| 干净快照 HTTP 复验 | 样例库初始化、首页、学生与管理员登录、「我的预约」、待审批空结果，以及学生访问管理入口返回 403 均通过 |

测试沿用第 7 节命令。随后提交仅整理交付记录、README 和冲刺状态。故事 2.8 已通过 B、C 复核和提交前回归，更新冲刺计划为 21 条完成。实验 A 的对照数据及限制见[项目回顾](../../retrospective.md#实验-a--规划深度对照)。
