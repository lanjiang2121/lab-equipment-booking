---
title: 'D 故事 3.6 整站权限与首版验收记录'
type: 'feature'
created: '2026-12-09'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

按 README 启动项目并核对权限与必测场景，交付可复查的证据：学生会话直访任何管理入口都只拿到 `403 FORBIDDEN` 且数据不变；越权取消与他人的取消一律被拒绝；已通过的预约不能被学生自己取消。

- 权限用例用真实登录（表单 + CSRF），因为这里验证的正是「会话身份 → 角色」的判定。
- 每个场景都核对数据库快照与 A、C、D 三端，而不是只看状态码。
- 首版验收记录按 README 在一个干净克隆上真实启动服务并发出 HTTP 请求，不用测试客户端代替。

## 验收断言与证据

| # | 断言要点 | 用例 / 证据 | 结果 |
| --- | --- | --- | --- |
| 1 | 学生会话请求登记、开放、关闭、管理时段查询、管理预约查询、通过、驳回、管理员取消共 8 个入口，全部 `403 FORBIDDEN`，响应仅含错误体，三类表快照不变 | `test_01_student_is_refused_by_every_admin_entrypoint`（8 subtests） | 通过 |
| 2 | 甲有 `APPROVED` 时直访 `/admin/bookings` 得 403 且页面不含他人数据；直接调管理员取消得 403；C 刷新后仍 `APPROVED` 且占用 | `test_02_student_cannot_reach_admin_schedule_or_admin_cancel` | 通过 |
| 3 | 乙取消甲的 `PENDING` 得 `403 FORBIDDEN`；C 仍 `PENDING` 占用；A 仍不列该时段 | `test_03_student_cannot_cancel_someone_elses_pending_booking` | 通过 |
| 4 | 甲取消本人 `APPROVED` 得 `409 BOOKING_STATE_CONFLICT`；仍 `APPROVED` 占用；A 仍不列 | `test_04_student_cannot_cancel_own_approved_booking` | 通过 |
| 5 | 干净克隆按 README 初始化与启动，执行首版必测场景并记录启动结果、提交与环境 | `_bmad-output/implementation-artifacts/acceptance-record-v1.md` | 通过 |

## 首版验收记录要点

- 克隆 HEAD `1f9c665`；venv + `pip install -r requirements.txt`（Flask 3.1.3 / Jinja2 3.1.6）；`init-db --demo` 建库；`flask --app app run --port 5057`。
- `GET /` → `200 {"data":{"status":"ok"}}`；`GET /login` → 200；`POST /login` → 303 → `/equipment` 200；`GET /me/bookings` → 200。
- 学生会话 `GET /admin`、`GET /api/admin/bookings` 均 403，与服务日志一致。
- 完整的 NFR-01、NFR-02 逐场景表见验收记录第 2、3 节。

## Implementation Notes

- 断言 1 先把器材、时段、预约都建好，再让学生会话去撞 8 个入口，这样 403 不会与 404 混淆；快照比较覆盖 `equipment`、`slots`、`bookings`。
- 断言 2 的页面断言只检查「权限文案存在」与「不含 `yi`、待审批、已通过」，不锁定 C 的 `forbidden.html` 具体措辞，避免 D 的用例绑死 C 的文案。
- 验收记录只用观测到的结果填表；未执行的浏览器走查在「遗留」中列明，不以计划充当证据。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `tests/test_acceptance_permissions.py` | 权限验收 4 个用例 |
| `_bmad-output/implementation-artifacts/acceptance-record-v1.md` | 首版验收记录（NFR-01 / NFR-02） |
| `README.md` | 验收所依据的启动流程（未改动） |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_acceptance_permissions.py -q
uv run --with flask --with pytest python -m pytest tests --ignore=tests/browser -q
```

结果：权限用例 4 passed、8 subtests；全量回归 118 passed、96 subtests。

## 待办

- 浏览器走查（Chrome + Playwright）仍未执行；与 3.3、3.5 的遗留合并处理。
- A、C 的分支合并进 `main` 后，本记录与用例需在 `main` 上重跑并更新被测提交号。