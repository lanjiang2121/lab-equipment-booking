---
title: 'C 故事 1.6 管理员开放时段和查看安排'
type: 'feature'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

让管理员从 `/admin` 选中已登记器材、开放未来的预约时段，并查看该器材的时段和有效占用。对应故事 1.6 和 FR-02，提供 A 可查询的同一时段 ID。

- 给定管理员和已登记器材，向 `POST /api/admin/equipment/<equipment_id>/slots` 提交带时区且精确到秒的 RFC 3339 起止时间，写事务内核对 `now < starts_at < ends_at` 后创建 `OPEN`。返回 `201` 及 `id,equipment_id,starts_at,ends_at,status`，以 UTC `Z` 返回时间。
- 给定同一器材已有相交的左闭右开区间，拒绝新记录并返回 `409 SLOT_OVERLAP`。重复区间及与已关闭历史区间相交同样拒绝。首尾相接、不同器材的相同区间均允许。区间判断和插入在同一写锁内。
- 给定管理员请求 `GET /api/admin/slots`，返回 `data.items`，支持按 `equipment_id` 筛选，保留 `CLOSED`。`has_active_booking` 是布尔值，仅待审批和已通过计为有效占用。管理页与该 API 复用查询，开放成功后刷新对应安排。
- 给定格式错误、开始已到或结束不晚于开始，返回 `422 VALIDATION_ERROR`。有效请求指定不存在的器材返回 `404 NOT_FOUND`。读写管理员接口沿用 `401/403` 及统一错误体，写操作还须通过 CSRF 校验。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `cb2b7ef6602a397e8e666b936910accd8b663840`，验收依据 A 的 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。1.6 使用 1.5 的器材选择器和共用数据库，关闭时段、学生可约列表分别由 2.7、A 的 1.7 接入。
- `app/slots.py` 在 B 的共享事务中复查角色、器材、未来时间和重叠条件后插入。管理页与列表 API 用同一查询及 B 的占用状态条件。管理列表指定未登记的有效正整数 ID 时返回空数组。
- 页面用北京时间填写起止时间，支持到秒。API 同时接受 UTC `Z` 和有明确偏移的输入，统一保存 UTC 整数秒并返回 `Z`。时间展示超出本地日期范围时，该行的两个时间同时使用 UTC。
- `python -B -m unittest discover -s tests` 共 51 项通过。用实际 HTTP 和渲染后的表单脚本复验管理员开放、刷新安排及 B 的学生预约。两个并发开放相同区间的请求分别得到 `201` 和 `409 SLOT_OVERLAP`。
- `EXPLAIN QUERY PLAN` 确认筛选与重叠检查使用时段索引。已有库重新执行 `init-db` 可以补齐索引，并保留时段状态和历史。

## Review Triage Log

- medium，选择器切换后，旧器材的表单仍可提交。确认查看新器材前禁用旧表单，用 JavaScript 检查切换和切回。
- medium，显式传入无效器材时页面曾自动选中第一台。现在提示重新选择并隐藏开放时段表单，测试覆盖格式错误与不存在的 ID。
- medium，日期控件默认按分钟步进，无法精确开放首尾相接的时段。控件调整为秒精度，脚本验证保留输入的秒数。
- low，换算北京时间超出日期表示范围时，同一区间曾混合两种时区。改为该行两个端点一起使用 UTC，测试覆盖最大年份边界。
- low，直接写 SQL 可以形成超出接口日期范围的旧记录。该类记录会返回统一服务错误并记录日志，修正历史数据需要核实原始时间。正式入口仅写入符合接口范围的时间。
- medium，筛选安排及锁内检查原先扫描全部时段。补充按器材和开始时间的索引，并验证已有库升级。
- medium，数据库独占锁曾导致管理页返回通用 500。当前页面与 API 均返回 503，页面提供重新加载入口，测试覆盖释放锁后恢复。
