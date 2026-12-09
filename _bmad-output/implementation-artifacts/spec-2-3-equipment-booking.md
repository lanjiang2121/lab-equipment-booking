---
title: 'A 故事 2.3 从器材页面提交预约'
type: 'feature'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['_bmad-output/implementation-artifacts/epic-2-context.md', '_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md']
---

<frozen-after-approval>

## Intent

学生可在器材详情选择一个可约时段，并通过 B 的正式接口提交预约。

- 给定已登录的学生选择时段，提交向 `POST /api/bookings` 发送该项的整数 `slot_id` 和公共模板提供的 `X-CSRF-Token`，请求使用 `application/json`。等待期间禁用提交，防止重复请求。管理员保留对同一时段列表的查看能力。
- 给定 B 返回 `201`，页面显示「预约已提交，待审批」和 `/me/bookings` 入口。目标页面通行由故事 3.3 联调确认。
- 给定 B 返回 `409`，页面按业务码显示占用、关闭或已不可预约的原因。保留当前器材，以 1.7 查询刷新时段，并等待学生重新选择。其他错误采用共享接口的业务提示。

</frozen-after-approval>

## Implementation Notes

- 基线为 `29b95d1a1b6f444ca7ffbf2c64a36e353b009541`，故事来自冲刺规划 `9967680b096c92935a2fb75807829ead3ce4c1f7`。详情页复用 1.7 时段列表、当前会话角色和公共模板的 CSRF 令牌。B 的预约写入口和 1.7 的查询接口沿用现有契约。
- 学生表单以精确的十进制整数发送所选时段 ID。等待响应时暂停操作。B 返回 `201` 后显示确认和「我的预约」链接。`409` 后清除当前选择，以同一器材的查询接口更新时段。查询失败可在当前页重试。请求超时提示提交结果未知，由学生核对。
- 3.3 联调待验证。使用同一 SQLite 文件，由 C 从正式入口开放时段，A 经实际登录提交，经 D 的 `/me/bookings` 查看本人记录，并与 C 的管理安排核对同一个 `booking_id` 和 `PENDING` 状态。随后用第二个学生会话核对占用及冲突刷新，并走通从 D 取消后经 A 重约。

### 验证命令及结果

浏览器测试需安装系统 Chrome。Playwright 仅在测试命令中加载，常规 Python 测试按原命令执行。

```powershell
uv run --no-project --python 3.12 --with-requirements requirements.txt --with playwright==1.65.3 python -B -m unittest discover -s tests/browser -v
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -p test_app_auth.py -k equipment -v
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -p test_equipment_slots.py -v
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -v
```

Chrome `158.0.8127.89` 浏览器测试 5 项通过，包含真实 `201`、三类 `409`、实际 JSON 和 CSRF 请求头、提交防重、刷新失败恢复及超时。1.4、1.7 与 Python 全套依次通过 5、6、48 项。

## Review Triage Log

- medium，大整数刷新原先依赖 JSON 解析回调的第三个参数。现从 JSON 文本保留编号，浏览器验收刷新后仍可提交 `9007199254740993`。
- medium，旧库若存在非正整数时段编号，会显示不可提交的选项。现从学生页面选项中排除，原查询契约可供其他调用方继续使用。
- medium，冲突查询失败后无法在页面内恢复。已加入重新查询，并验证恢复到空列表时的结果。
- medium，迟迟未响应会使表单一直不可操作。现设置请求等待期限，POST 超时提示结果未知，浏览器测试覆盖真实写入可晚于客户端超时的场景。
- low，冲突刷新会丢失键盘焦点。已验证焦点落到首个新选项、空状态或重新查询按钮，保留未选择状态。
- low，浏览器用例需要单独运行。上方已记录独立入口、依赖和普通回归命令。
