---
title: 'C 故事 1.5 管理员登记器材'
type: 'feature'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

让管理员从 `/admin` 登记器材并在选择器选中它，为 A 的器材查询及后续开放时段提供同一个器材 ID。对应故事 1.5、FR-01 与 AC-01.1。

- 给定已登录管理员，向 `POST /api/admin/equipment` 提交带首尾空白的有效 `name` 并省略 `description` 后，返回 `201` 和 `data.id,name,description,status`，数据库保存修剪后的名称与空描述，状态返回 `REGISTERED`。管理页重新加载后选中新器材。
- 给定空白名称或不符合约定的 JSON 字段，在通过身份和 CSRF 校验后返回 `422 VALIDATION_ERROR`，器材记录数不变。
- 给定匿名请求、学生会话或无效 CSRF 的管理员会话，写入分别返回 `401 UNAUTHENTICATED`、`403 FORBIDDEN`、`403 CSRF_INVALID`，器材记录数不变。管理页沿用登录跳转与角色限制。
- 给定 A 的 1.4 已接入，学生器材列表与管理员选择器能查到同一个登记 ID 和名称。开放时段归入 1.6，跨页面场景在 A 和 C 接好后验收。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `d03ee10d9c688d939c61ac535ef09666883b4a92`，故事依据 A 的 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。A 的 1.4 查询入口在本分支尚未接入，先交付可共享的只读查询函数。
- `app/admin.py` 注册管理页和登记接口。JSON 写入复用 B 的角色、CSRF 和错误响应校验，拿到共享写锁后复查角色，使用事务提供的 UTC 秒写入 `created_at`。
- `app/equipment.py` 提供按 ID 排序的 `list_equipment(db)`，供管理员选择器与 A 的后续读入口共用。器材公开状态统一派生为 `REGISTERED`。
- `python -B -m unittest discover -s tests` 共 42 项通过。另以实际 HTTP 请求确认登录、CSRF、登记、响应跳转地址和 HTML 转义，用独立的 JavaScript 运行检查表单成功、校验失败和登录失效路径。A 的学生查询页与 C 的管理页联调仍待 1.4 接入。

## Review Triage Log

- medium，只有控制字符的器材名此前可登记。名称校验增加控制字符检查并覆盖 NUL，出错时事务前返回 `422`。
- medium，同名器材在选择器里此前无法区分。选项显示器材 ID，已验证两个同名记录可按 ID 分辨。
- medium，浏览器解析大于安全整数范围的数字会舍入。`201` 响应提供由服务端生成的选择器地址，前端直接使用该地址，测试覆盖 SQLite ID `9007199254740993`。
- medium，导航发出后按钮此前会立即恢复。成功或跳转登录后保持禁用，校验或网络失败后才重新启用。用 JavaScript 复验三个分支。
- medium，直接 POST 接口无法覆盖表单发送行为。HTTP 测试跟随实际响应地址，另运行模板脚本并核对 JSON、CSRF 请求头、页面跳转及禁用状态。
- low，README 对 `/admin` 的描述仍为占位页。已更新为登记和选中新器材的操作步骤，并补充 A 的查询函数入口。
