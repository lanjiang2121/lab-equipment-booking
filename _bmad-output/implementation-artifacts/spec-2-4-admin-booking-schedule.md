---
title: 'C 故事 2.4 管理员查看预约安排'
type: 'feature'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

让管理员从器材管理页进入 `/admin/bookings`，查看预约、学生标识、器材、时段及状态。页面与 `GET /api/admin/bookings` 复用一份只读查询。对应故事 2.4、FR-07 和 AC-07.1。

- 给定管理员与已存在的预约，页面、API 显示同一预约 ID 和状态，保留待审批、已通过、已取消、已驳回。API 返回 `data.items`，列包括 `id,student_id,slot_id,equipment_id,equipment_name,starts_at,ends_at,status`，时间为 UTC `Z`，页面按北京时间显示。
- 给定 `equipment_id`、`status` 的任一筛选或组合筛选，两处返回相同的匹配预约。无匹配时显示空结果，非法筛选返回 `422 VALIDATION_ERROR` 或对应的页面提示。
- 给定学生会话，直接访问预约 API 返回 `403 FORBIDDEN` 和错误体，访问 HTML 页也返回 `403`。匿名 API 返回 `401`，匿名 HTML 跳转登录。已经登录的响应及 API 错误使用 `Cache-Control: no-store`。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `a56ceaf0093ec13149f8240bd7839635ebeade52`，故事来源为组员 A 的规划 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。管理审批、驳回和取消入口在故事 2.6 接入。
- 页面和 API 使用同一条关联查询，按时段开始时间与预约 ID 排序，空筛选表示全部。合法但不存在的器材 ID 返回空列表。两项筛选同时给出时同时生效。
- 管理员 JSON 列表复用 1.6 的角色校验、错误结构和缓存限制，角色校验在读取筛选条件和预约前执行。时间序列化复用 1.6 的 UTC 文本格式，页面通常展示北京时间。
- `python -B -m unittest discover -s tests` 共 56 项通过。使用实际 HTTP 验证管理员和学生登录、开放时段、B 提交预约、B 状态服务处理后，管理页与 API 筛选到同一预约，学生请求只收到 `403` 错误体。

## Review Triage Log

- medium，重复的单值筛选可能退化为无筛选。器材和状态参数各只接受一个值，重复时返回 422。
- low，一项筛选错误曾清空另一项有效选择。页面保留有效选择并指出出错字段，错误响应不展示预约行。
- low，器材页与预约页跳转时曾丢失当前器材。两处链接传递当前有效的显式器材选择。
- low，超出北京时间可表示范围的极端日期沿用 1.6 的双端 UTC 显示，表格明确标注 UTC，并覆盖日期边界测试。
- medium，按器材筛选曾可能在匹配每个时段后扫描预约表。增加覆盖 `slot_id,status` 的非唯一索引，验证筛选查询计划使用该索引，重新初始化保留已取消记录。
- medium，页面测试曾只比较各记录的 ID。补充按行核对学生、器材、起止时间及对应状态标签。
