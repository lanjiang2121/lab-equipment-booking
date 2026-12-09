# Epic 3 Context: 我的预约与集成验收

来源：冲刺规划 `codex/sprint-plan`（`epics.md`，提交 `9967680`）、定稿 PRD `c81633e`、接口约定 `INTERFACE-CONTRACT.md`、项目规约 `PC-01`～`PC-10`。

## 范围

学生追踪并取消本人的预约；D 用正式入口核对四个模块的数据与权限。

## 故事

| 编号 | 标题 | 主责 | 状态 |
| --- | --- | --- | --- |
| 3.1 | 查看本人预约、历史及结束标注 | D | done |
| 3.2 | 在「我的预约」取消 | D | done |
| 3.3 | 首次四模块联调 | D | done（接口级，浏览器待验） |
| 3.4 | 整站业务状态与重约验收 | D | backlog |
| 3.5 | 整站并发与事务验收 | D | backlog |
| 3.6 | 整站权限与首版验收记录 | D | backlog |

## 对本 Epic 有约束力的既有决定

- 预约状态为四态：`PENDING`、`APPROVED`、`CANCELLED`、`REJECTED`；`CANCELLED` 与 `REJECTED` 分别保留、分别显示（PRD FR-06、Q-04）。
- 「已结束」是派生标记 `is_ended = now >= ends_at`，不落库、不改变状态（PRD Q-02、PC-07）。
- 我的预约读取只按服务端会话用户过滤，路径参数不携带学生身份（AD-5、PC-01）。
- 查询响应 `Cache-Control: no-store`（PC-09）。
- 取消走 B 的 `POST /api/bookings/<booking_id>/cancel`，D 不实现状态机（AD-1、AD-4）。

## 既有代码位置

| 关注点 | 位置 |
| --- | --- |
| 应用工厂与蓝图注册 | `app/__init__.py` |
| 会话与页面角色守卫 | `app/auth.py`（`page_login_required`、`current_user`） |
| 连接与事务 | `booking/db.py`（`get_db`、`write_transaction`） |
| 业务错误码 | `booking/errors.py` |
| 状态中文文案 | `app/admin_bookings.py:BOOKING_STATUS_LABELS` |
| UTC 格式化与北京时间显示 | `app/slots.py`（`format_utc_time`、`display_slot_period`） |
| 表结构 | `app/schema.sql` |
| 测试夹具范式 | `tests/test_admin_bookings.py`（临时库、`init-db`、`unixepoch` 固定时钟） |
