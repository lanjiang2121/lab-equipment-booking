# 故事 2.8 · 查看当前器材的待审批预约

[FR-07 / AC-07.2](../planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md#fr-07-查看预约安排) · [变更提案 CR-B01](../planning-artifacts/sprint-change-proposal-2026-12-11.md) · [AI 协作证据](ai-evidence.md)

## 验收范围

- 在器材管理页选择器材并刷新后，从实际渲染的「查看本器材待审批」链接进入预约安排。该链接带当前器材 ID 和 PENDING 筛选。默认选中首台器材时也可使用。
- 用两台器材及混合状态检验筛选交集。原「查看预约安排」入口保留原有筛选行为。审批通过后，从待审批结果移除这笔记录，原入口仍可查阅。空结果正常显示。无器材或指定器材不存在时，页面不显示快捷入口。
- 学生访问快捷链接目标返回 403，未登录访问跳转至登录。读取前后预约和时段快照一致。

## 变更前后对照及回归

2026-12-11，Windows，Python 3.12。先提交影响分析 b3de8d4，再在该基线保留新增测试、使用旧模板验证缺口。实现提交为 8c3e7a0。下表保留本次运行输出的关键行。

| 阶段 | 命令或条件 | 实测 |
| --- | --- | --- |
| 红灯 | 专项命令，旧模板 | 器材管理页缺少待审批快捷入口。3 failed, 1 passed, 11 deselected in 0.61s |
| 绿灯 | 同一专项命令，新模板 | 1 passed, 11 deselected, 3 subtests passed in 0.47s |
| 常规回归 | pytest tests --ignore=tests/browser -q | 121 passed, 101 subtests passed in 36.39s |
| 浏览器回归 | pytest tests/browser -q | 8 passed, 3 subtests passed in 18.92s |
| 管理页 Node 回归 | node --test tests/admin-actions.test.js | ℹ pass 3，ℹ fail 0 |

专项用例 [test_selected_equipment_pending_shortcut_reuses_read_only_schedule](../../tests/test_admin_bookings.py) 从真实模板提取链接，并通过应用的正式路由验证。

```powershell
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m pytest tests/test_admin_bookings.py -k pending_shortcut --tb=line -q
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m pytest tests --ignore=tests/browser -q
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m pytest tests/browser -q
node --test tests/admin-actions.test.js
```

原录屏对应变更前版本。本次新增行为通过专项测试留证，故事状态为 review。组员评审以交付 PR 为准。
