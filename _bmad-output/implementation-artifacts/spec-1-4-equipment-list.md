---
title: 'A 故事 1.4 查询器材列表'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-1-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

学生和管理员可以在 `/equipment` 按登记名称辨识器材。页面和 `GET /api/equipment` 使用同一个只读查询，C 的器材选择器可复用该查询。

- 给定数据库中有已登记器材，当学生或管理员查询时，JSON 返回 `200` 和 `data.items`，每项包含 `id`、`name`、`description`、`status`，按 `id` 升序排列，状态派生为 `REGISTERED`。页面按相同顺序展示同一批器材名称和已有描述。已登录的两个入口均带 `Cache-Control: no-store`。
- 给定目录为空，当已登录用户查询时，JSON 返回 `200` 和 `{"data":{"items":[]}}`，页面显示「暂无已登记器材」。
- 给定缺失或失效的会话，当访问页面时转到 `/login`，当访问 API 时返回 `401 UNAUTHENTICATED`。数据库记录的角色不在学生或管理员范围内时返回 `403`。

</frozen-after-approval>

## Implementation Notes

- 已同步的 `main` 为 `f47503f00b845f0b1f9684e7293efaa754b61100`。故事来源为冲刺规划提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。1.4 的开发基线依赖 C 的建库和登录提交 `d03ee10d9c688d939c61ac535ef09666883b4a92`。
- `app/equipment.py` 提供只读的 `list_equipment(db)`，使用同一条按 ID 排序的 SQL 给页面、JSON 和 C 的器材选择器提供数据。应用工厂注册蓝图，页面复用 `app/auth.py` 的角色守卫和基础模板，管理入口链接到同一器材列表。
- `booking/http.py` 复用 JSON 响应格式、业务错误映射及缓存控制。查询入口通过 C 的 `current_user()` 读取数据库角色。B 的写入口继续按会话、角色、CSRF 和请求格式的顺序校验。
- `tests/test_app_auth.py` 通过正式建库与登录覆盖学生、管理员、空目录和失效会话。三个器材用例在实现前因缺少 JSON 路由而失败。
- 评审后以 `uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -v` 复验。Python 3.12.2、SQLite 3.43.1、Flask 3.1.3 和 Jinja2 3.1.6 环境下 42 项通过。

## Review Triage Log

- low，器材 API 的错误方法原先返回 HTML。现返回带 `Allow` 和 `no-store` 的 JSON `405`，有自动化断言。
- low，启动说明原先把器材页列为占位入口。已说明学生的默认页、管理员的查询入口和样例相机。
- medium，SQLite 默认扫描可能掩盖排序缺失。测试连接开启反向无序扫描，临时移除排序后学生和管理员的断言均失败。
- low，原测试未覆盖不受支持的数据库角色。用隔离测试库模拟旧数据，验证页面和 API 均返回 `403`。
- low，原测试只读取预置器材。已核对另一连接提交新器材后，同一登录客户端刷新页面和 API 都能看到新名称。
