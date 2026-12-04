---
title: 'C 故事 1.3 登录、退出与会话保护'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/project-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

让管理员和学生用正式样例账户进入相应受保护页面，并通过同一 Flask 会话调用 B 的预约 JSON 接口。范围对应故事 1.3。器材查询、管理员业务页面和我的预约由各自故事实现。

- 给定有效样例账户与表单 CSRF 令牌，登录返回 `303`。管理员跳转 `/admin`，学生跳转 `/equipment`。清除登录前的会话数据，以整数记录 `user_id` 并轮换 `csrf_token`。页面提供新令牌。凭据错误统一返回 `401`。
- 给定有效会话和表单令牌，退出后返回 `303 /login`。原客户端再次访问受保护页面跳转登录，访问受保护 JSON 接口得到 `401 UNAUTHENTICATED`。
- 给定正确角色登录后提交无效令牌，受保护写请求返回 `403 CSRF_INVALID`，预约和时段快照保持不变。

</frozen-after-approval>

## Implementation Notes

- 代码基线 `58c2aa2793176a50a409c0c5d6ecd461c9d10755`，故事来源为 A 的 PR #5 提交 `9967680b096c92935a2fb75807829ead3ce4c1f7`。
- `app/auth.py` 与 `app/templates` 负责表单登录、退出、共用页面令牌和角色守卫。沿用 `booking/db.py` 的连接和已有密码哈希，B 的 JSON 写接口沿用现有校验。
- `/admin` 与 `/equipment` 暂以限定路径的登陆后入口承接跳转。后续精确路由可直接接管这两个路径。设备入口允许学生与管理员，管理入口限管理员。
- `tests/test_app_auth.py` 使用正式初始化后的样例账户和实际 B 写接口验收。`README.md` 说明启动后如何进入登录页。
- 登录使用数据库密码哈希与实时角色，错误凭据使用统一提示。退出以表单提交，会话清除后访问 B 的预约接口返回 `401`。
- 在 Python 3.13.17、SQLite 3.50.4、Flask 3.1.3、Jinja2 3.1.6 环境运行 `python -B -m unittest discover -s tests -v`，38 项全部通过。另以真实 HTTP 验证登录跳转、令牌轮换、退出和退出后的 JSON 鉴权。

## Review Triage Log

- low，已签发的 Flask 签名会话由当前浏览器在退出后清除。真实客户端和 B 接口的测试覆盖此语义。跨客户端主动撤销需要不同的会话架构，当前为本地样例验收。
- medium，指定新数据库时整数用户 ID 可能重复。已按数据库绝对路径隔离会话签名，并验证相同密钥、不同数据库的会话无法通过页面或 B 接口鉴权。
- medium，删除了登录查询对用户名的首尾空白变换，使查找与 SQLite 的原用户名一致。已增加真实登录测试。
- low，当前验收以本地主机样例应用为范围，登录节流留待后续部署条件明确。
- low，已为失效的表单令牌和角色拒绝提供中文提示和登录页入口。已用错误令牌验证状态码及恢复链接。
