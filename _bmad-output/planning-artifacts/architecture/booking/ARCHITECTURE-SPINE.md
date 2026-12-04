---
name: '课题组共享器材预约'
type: architecture-spine
purpose: discussion
altitude: feature
paradigm: '分层模块化单体'
scope: '首版 A 器材查询、B 预约与取消、C 管理员端、D 我的预约与验收'
status: final
review_status: pending
created: '2026-12-04'
updated: '2026-12-04'
binds: [FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, NFR-01, NFR-02]
---

# 课题组共享器材预约架构评审稿

供四人小组评审。以 `main` 已合并的定稿 PRD（`c81633e`）为基线。C 的《架构与接口约定》v0.1 为设计输入。备选方案及取舍见[课程架构文档](architecture.md)。 [定稿 PRD](../../prds/prd-BMAD-2026-12-03/prd.md)


定稿 PRD 明确提交后即占用、审批通过后继续占用、学生仅可在审批前取消自己的预约、管理员可在预约时段之外取消有效预约，只有无有效预约的时段才能关闭，以及驳回待审批后立即释放时段。小组按[接口约定](INTERFACE-CONTRACT.md)联调。仓库 README 由 B 负责共享架构，A 负责器材查询与需求。 [仓库分工](https://github.com/lanjiang2121/lab-equipment-booking/blob/72daf543f5586b376e37bad296e7a35e955a409e/README.md)

## 依赖方向

```mermaid
flowchart LR
    UI["浏览器 · Jinja 页面和同源请求"] --> R["Flask 路由 · A / B / C / D"]
    R --> Q["查询服务 · 可约性 / 管理安排 / 本人预约"]
    R --> W["写服务 · B 预约状态 / C 器材时段"]
    W --> P["共享占用与可约判定"]
    Q --> P
    W --> DB[("同一个 SQLite 文件")]
    Q --> DB
```

### AD-1 分层模块化单体

- **Binds** FR-01–FR-12，A、B、C、D 和本地交付。
- **Prevents** 四个模块各自实现同一业务或依赖其他模块的页面路由。
- **Rule** 一个 Flask 应用，按模块组织路由。Jinja 的服务端渲染和 JSON 路由直接调用同一组服务。浏览器的写操作使用同源 JSON 接口。各模块按[接口约定](INTERFACE-CONTRACT.md)持有领域写入职责。

### AD-2 时段开放、预约状态和可约性

- **Binds** FR-03、FR-04、FR-08、FR-11、FR-12、NFR-02。
- **Prevents** A 的可约列表、B 的提交与 C 的关闭校验采用不同的占用定义。
- **Rule** `slots.status` 只反映开放或关闭。`bookings.status` 中仅 `PENDING` 和 `APPROVED` 计入有效占用。A 查询与 B 提交复用同一个判定，条件为时段开放、符合时段时间规则且无有效占用。C 关闭复用有效占用判定。联调建议采用 now < starts_at；开放区间由 C 在同一写事务内检查，禁止同器材时段重叠，允许首尾相接。

### AD-3 取得写锁后检查并写入

- **Binds** FR-02、FR-04、FR-05、FR-08–FR-12。
- **Prevents** 不同连接基于同一个旧状态分别成功写入。
- **Rule** B 提供共用事务适配器 `booking.db.write_transaction`。C 负责宿主数据库配置、初始化和各管理入口的接入；每个 B、C 领域写命令进入事务一次。命令在 SQL `BEGIN IMMEDIATE` 后读取当前状态、采样服务端时间、校验并写入，成功以 SQL `COMMIT` 为准。业务拒绝或异常时回滚仍开启的事务。共享判定复用命令的连接，提交由事务入口执行。登录身份和请求格式可先校验。 [SQLite 事务](https://www.sqlite.org/lang_transaction.html) · [Python sqlite3](https://docs.python.org/3.14/library/sqlite3.html#transaction-control)

### AD-4 有效预约唯一，取消以预约 ID 为目标

- **Binds** FR-05、FR-08–FR-11 及 PR #3 的旧取消重放用例。
- **Prevents** 重复有效预约、旧取消请求误影响后来产生的新预约。
- **Rule** 在 `bookings(slot_id)` 上创建仅包含 `PENDING` 和 `APPROVED` 的部分唯一索引。审批、驳回和取消均按 `booking_id` 加相应当前状态定位。每次重新预约生成新的、不会复用的预约 ID。保留并分别显示 `CANCELLED` 与 `REJECTED` 历史。D 在结束后派生标记并保留预约状态。 [SQLite 部分索引](https://www.sqlite.org/partialindex.html)

### AD-5 会话身份与服务端鉴权

- **Binds** FR-06、FR-07、FR-09、FR-10、NFR-01。
- **Prevents** 学生读取他人的预约安排，或借管理员入口绕过学生取消条件。
- **Rule** 同源登录通过 Flask 会话识别用户，角色取自数据库。入口校验角色，学生读取和取消按当前会话用户约束归属。所有 POST 校验 CSRF。视图仅使用为该角色定义的公开字段，器材查询无预约人信息。 [Flask 安全说明](https://flask.palletsprojects.com/en/stable/web-security/)

### AD-6 共用响应语义

- **Binds** AC-04.2、AC-05.1、AC-12.3、NFR-01、NFR-02。
- **Prevents** 页面把写锁超时当成业务冲突，或各模块对同一状态报不同结果。
- **Rule** 各 JSON 路由共用响应结构及错误映射。业务状态冲突使用 `409`，写事务在等待上限内仍遇 SQLite 锁竞争时使用 `503 DB_BUSY`，身份和权限失败使用 `401` 或 `403`。页面根据业务码展示结果并重新查询。接口约定定义判定顺序。

### AD-7 单文件数据库与请求级连接

- **Binds** NFR-02、本地联调、A/B/C/D。
- **Prevents** 各模块读写不同数据库，或共享连接导致事务归属混乱。
- **Rule** C 维护唯一 schema 和样例数据初始化。应用各模块使用同一 SQLite 文件的绝对路径。每个请求独立连接、连接后开启外键、请求结束关闭。C 的所有写入口与 B 使用同一套事务适配；管理员路由对一次状态更新只调用一次 B 命令。D 的每次测试使用隔离的临时文件，参与竞争的请求连接同一测试文件。 [Flask SQLite 连接模式](https://flask.palletsprojects.com/en/stable/patterns/sqlite3/) · [SQLite 外键](https://www.sqlite.org/foreignkeys.html#fk_enable)

## Stack

| Name | Version |
| --- | --- |
| CPython | 附件建议 3.14.10；本次 B 模块实测 3.12.3（使用 3.12 引入的 autocommit） |
| Flask | 3.1.3 |
| Jinja2 | 3.1.6 |
| SQLite | 由选用的 CPython 发行包提供，验收时记录 `sqlite3.sqlite_version`。本机实测 3.45.1 |

部署按已合并简报的本地验收方式设计。C 在 README 统一记录环境、数据库绝对路径配置、初始化和启动，提供 1 个管理员、2 个学生和 1 台样例相机。每个连接显式使用 Python `sqlite3` 的 `autocommit=True` 配合 SQL 事务语句。线上部署、校内鉴权和真实数据见 Q-07。 [CPython 3.14.10](https://www.python.org/downloads/release/python-31410/) · [Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/) · [Jinja2 3.1.6](https://pypi.org/project/Jinja2/3.1.6/) · [Flask 模板](https://flask.palletsprojects.com/en/stable/templating/)

## 本轮交接与待决规则

B 交付两个学生 POST 入口和供 C 调用的预约状态服务。A/C 的读服务与 B 使用相同可约和占用判定；D 用 booking_id 取消。B 的接入方法和真实执行的测试集中在[模块说明](../../../../booking/README.md)。应用工厂、登录与生产样例库归 C，三端页面归各负责人。联调以开始时刻截止预约和通过审批，显示时区采用上海时间建议；见[问题与联调安排](INTERFACE-CONTRACT.md#小组待决项)。