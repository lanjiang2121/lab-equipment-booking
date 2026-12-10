---
title: 'D 故事 3.3 首次四模块联调'
type: 'feature'
created: '2026-12-08'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

四个模块在同一个应用里走通一条完整路径：管理员开放时段 → 学生查到 → 提交待审批 → 「我的预约」看到 → 取消 → 另一名学生重新预约，且三处视图与数据库终态一致。

- 给定管理员登记器材并开放未来时段，两名学生都能在器材列表与时段接口看到同一 `equipment_id` 与 `slot_id`。
- 给定甲提交该时段，返回 `201 PENDING`；甲「我的预约」显示待审批，A 的可约列表移除该时段，C 的预约安排显示同一笔。
- 给定甲取消，返回 `200 CANCELLED`；页面显示「已取消」；乙刷新后该时段重新可约。
- 给定乙重新预约，产生新 `booking_id`；三处视图与数据库一致——该时段只有乙一笔有效预约，甲旧记录保持 `CANCELLED`。
- 给定同一器材 14:00–15:00 已开放，再开 15:00–16:00 成功（首尾相接）；两台器材开同一时间窗均成功，两名学生各约一台均 `201`。

## 联调中发现的真实缺口

1. **合并冲突 4 处**：`README.md`、`app/__init__.py`、`app/equipment.py`、`tests/test_app_auth.py`，与 PR #9 的预判一致。`app/__init__.py` 需同时注册 `admin`、`equipment`、`me` 三个蓝图；`app/equipment.py` 取 A 的完整实现（含 `list_equipment`，C 的管理页也依赖它）。
2. **管理页缺少器材查询入口**：A 的故事 1.4 要求「管理员从 `/admin` 可打开同一器材列表」，但 C 的管理页只有「查看预约安排」。联调时 A 的用例直接失败，已在 `app/templates/admin/equipment.html` 补「查询器材」链接。
3. **浏览器用例会被 pytest 收集**：`tests/browser/test_equipment_booking.py` 导入 `playwright`，未安装时 `pytest tests` 直接收集中断。常规回归需 `--ignore=tests/browser`，已在验证命令中固定。

## Implementation Notes

- 为完成本故事，本地建立 `d/integration-3-3` 分支并合并 `origin/codex/equipment-query`（提交 `dfab67f`）；该分支只用于联调验证，不进入 D 的交付 PR。
- 新增 `tests/test_integration_flow.py`：用真实登录表单（`POST /login` + CSRF）建立管理员、甲、乙三个会话，全部走正式接口，不使用测试后门。
- 时钟用 `before_request` 覆盖 SQLite 的 `unixepoch()` 固定到时段开始前一小时，与 C、B 的用例保持同一手法。
- 终态核对直接读数据库：`bookings` 中该时段 `status IN ('PENDING','APPROVED')` 的行必须恰好一条且属于乙。
- 未引入浏览器自动化：A 已有 Playwright 用例覆盖提交交互，本故事先固定接口与数据一致性；真实浏览器的人工走查仍待执行。

## Code Map

| 文件 | 职责 |
| --- | --- |
| `tests/test_integration_flow.py` | 完整流程 1 条 + 首尾相接/双器材 1 条 |
| `app/templates/admin/equipment.html` | 补「查询器材」入口（1 行） |
| `app/__init__.py` | 合并后注册三个蓝图 |
| `app/equipment.py` | 合并后采用 A 的完整实现 |

## 验证命令及结果

```powershell
uv run --with flask --with pytest python -m pytest tests/test_integration_flow.py -q
uv run --with flask --with pytest python -m pytest tests --ignore=tests/browser -q
uv run --with flask --with pytest --with playwright python -m pytest tests/browser/test_me_bookings_browser.py -q
```

结果：联调用例 2 passed；全量回归 118 passed、96 subtests；浏览器用例 3 passed（9.84 秒）。

## 待办

- 真实浏览器走查已用 Playwright 自带 chromium 完成（`tests/browser/test_me_bookings_browser.py`，3 passed）；A 的 `tests/browser` 用例硬编码 `channel="chrome"`，本机无 Chrome 且 `playwright install chrome` 需管理员权限，故未能执行，已整理为评审意见。
- A、C 的分支合并进 `main` 后，在 `main` 上重跑本用例，替换当前基于本地合并的验证。
- 合并后把 `sprint-status.yaml` 中 `3-3-首次四模块联调` 置为 `done`。
