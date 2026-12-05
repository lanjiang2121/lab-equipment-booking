---
title: 'A 故事 1.7 查询当前可约时段'
type: 'feature'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-1-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

学生和管理员可以从器材列表进入详情，或调用 `GET /api/equipment/<equipment_id>/slots`，查看当前可约的时段。两个入口调用同一个只读查询。

- 给定同一器材有多条时段，当查询时，只出现开放、尚未开始且不被待审批或已通过预约占用的时段，按 `starts_at,id` 排列。JSON 项包含 `id,equipment_id,starts_at,ends_at,status,is_bookable`，时间为秒精度 UTC `Z`，状态为 `OPEN`，可约标记为布尔值 `true`。
- 给定未来开放时段的预约已取消或驳回且无有效占用，当刷新时，原时段重新出现。
- 给定已登记器材没有可约时段，当查询时返回 `200` 和空的 `data.items`，页面提示暂无可约时段。给定合法 ID 对应的器材不存在，API 返回 `404 NOT_FOUND`，页面返回 `404` 并提示找不到器材。
- 给定一次查询有多个候选时段，当调用 B 的 `booking.service.slot_unavailable_reason` 时，所有调用使用同一连接、同一读快照和同一个服务端 UTC 秒。渲染页面或生成 JSON 之前结束读事务。
- 给定未登录或会话失效，当打开详情页时转到登录页，当访问 API 时收到 `401 UNAUTHENTICATED`。已登录业务响应带 `Cache-Control: no-store`。

</frozen-after-approval>

## Implementation Notes

- 实现与验证基线是 A 的 `d759e5fb47a7e174b7aa21d29193003ea08293cb`。故事取自冲刺规划 `9967680b096c92935a2fb75807829ead3ce4c1f7`。C 的 1.5 `cb2b7ef6602a397e8e666b936910accd8b663840` 是 1.6 `a56ceaf0093ec13149f8240bd7839635ebeade52` 的祖先，两者与 A 共享基线 `d03ee10d9c688d939c61ac535ef09666883b4a92`。
- `app/equipment.py` 在请求连接上显式开启 SQLite 读事务，先查询器材，再采样一次 `unixepoch()`。候选时段按开始时间和 ID 排序，每项由 B 复用判定。关闭事务后组装响应。器材详情通常按北京时间显示，转换超出日期范围时该区间显示 UTC。
- C 的 1.6 增加了按器材和开始时间的索引。当前不合入 C 分支，保留 A 的原始 1.4 提交。正式开放入口到 A 查询的联调状态为**待验证**。
- 样例库复验使用 `test_lists_only_available_slots_in_stable_order_for_both_roles`。测试初始化正式表结构，以固定时钟插入样例器材、时段和占用，断言两个角色从页面与 API 看到同一组时段 ID 和约定的时间格式。

### 验证命令及结果

环境为 Python 3.12.2、SQLite 3.43.1、Flask 3.1.3、Jinja2 3.1.6。

```powershell
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -p test_equipment_slots.py -v
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -p test_app_auth.py -k equipment -v
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -v
```

三个命令依次通过 6、5 和 48 项测试。事务用例在 WAL 测试库中由另一连接提交预约，验证当前请求保持原快照，并确认页面渲染与 JSON 序列化开始前已结束事务。

## Review Triage Log

- medium，旧库若直接写入超出 RFC 3339 年份范围的时段，列表原先无法序列化。候选查询跳过这些行，并验证合法年份上限的页面显示和 JSON。
- medium，历史过期行原先逐条调用 B。现在用本次采样时间跳过已开始的行，B 仍逐项检查候选时段，测试确认过期行不进入判定。
- medium，原 JSON 断言只在响应处理完成后检查会话连接。现于 JSON provider 的序列化入口检查事务状态。
- low，初稿缺少样例库复验和联调状态。实现说明已记录复验用例及 C 正式开放入口待验证。
