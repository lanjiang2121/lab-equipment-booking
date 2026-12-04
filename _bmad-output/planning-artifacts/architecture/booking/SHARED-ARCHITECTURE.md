# 课题组共享器材预约 · 架构文档

| 项目 | 内容 |
| --- | --- |
| 项目名 | 课题组共享器材预约（lab-equipment-booking） |
| 性质 | 四人 BMAD 课程小组作业，截止 2026-12-12 |
| 架构范式 | 分层模块化单体（一个 Flask 应用 + 一个 SQLite 文件） |
| 技术栈 | CPython 3.12+ / Flask 3.1.3 / Jinja2 3.1.6 / SQLite 3.45+（stdlib `sqlite3`，`autocommit=True`） |
| 交付形态 | 本地同源 Web 应用：Jinja 服务端渲染页面 + 同源 JSON 写接口 |
| 文档依据 | 仓库 `main` 的 [README](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/README.md)、[定稿 PRD](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md)、[架构主干](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md)、[接口约定](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)、[B 模块说明](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/booking/README.md) |
| 说明 | 本文是小组共享架构的汇总稿：目标架构（PRD + 七条决策 + 接口约定）与当前已落地代码（B 模块）分开陈述，凡未落地的部分都明确标为「待建」。 |

---

## 1. 一句话架构

> **一个 Flask 应用，四个业务模块共用一套领域服务和一套 SQLite 数据库；所有写操作在同一个「取写锁 → 取服务端时间 → 复查状态 → 写入 → 提交」的事务适配器里完成；「可约」与「占用」只有一处定义，A、B、C、D 全部复用。**

这样做换来三件事：本地一条命令即可跑起来（无需跨服务鉴权和部署）、并发竞争只有一种解释（唯一真源 + 写锁）、四人能各自独立开工又不会各写一套规则。

---

## 2. 需求基线（架构要兑现什么）

**首版范围**：学生查询器材与可约时段、提交待审批预约、在「我的预约」查看/取消；管理员登记器材、开放/关闭时段、查看安排、通过/驳回/取消预约。用本地样例数据验收（1 管理员、2 学生、1 台相机）。

**四条不可动摇的业务规则**（架构的所有取舍都围绕它们）：

1. **提交即占用**：学生提交成功的那一刻时段就被占，不需要等审批；审批通过后继续占用（FR-04、FR-05）。
2. **只有「待审批」和「已通过」算有效占用**；取消、驳回立即释放占用，且保留历史行（Q-01、Q-04）。
3. **同一器材时段不得重叠，同一时段最多一笔有效预约；不同器材可以同时段并行**（FR-02、FR-05 / AC-05.3）。
4. **时段结束不清洗状态**：状态保留，「已结束」是展示层派生标记；结束即不可约（Q-02）。

需求编号（FR-01…FR-12、NFR-01/02）与验收标准（AC-xx.y）见 [PRD](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md)。架构文档只负责回答「用什么结构保证这些 AC 成立」。

---

## 3. 分层与依赖方向

```mermaid
flowchart LR
    UI["浏览器<br/>Jinja 页面 + 同源 JSON 请求"] --> R["Flask 路由层<br/>A 查询 / B 预约 / C 管理 / D 我的预约"]
    R --> Q["查询服务<br/>可约性 · 占用 · 管理安排 · 本人预约"]
    R --> W["写服务<br/>预约状态机（B）/ 器材与时段（C）"]
    Q --> P["共享判定<br/>slot_unavailable_reason / has_active_booking"]
    W --> P
    W --> TX["事务适配器<br/>write_transaction"]
    Q --> DB[("同一个 SQLite 文件<br/>users / equipment / slots / bookings")]
    TX --> DB
```

三条依赖铁律：

- **路由层薄**：路由只做「会话 → 角色 → CSRF → 请求格式 → 路径参数」这些与业务状态无关的校验，然后调用一个服务函数；业务状态检查一律在事务内。
- **判定只有一处**：可约性（A 列表、B 提交）与占用（C 关闭、C 审批/取消前置）都走同一组函数，禁止各模块自己写 SQL 判断。
- **依赖单向向下**：A/C/D 的页面与路由可以调用 B 的服务；B 不反向依赖任何模块的页面或路由（C 通过自己的蓝图调用 B 的服务函数，而不是回调 B 的 HTTP 接口）。

---

## 4. 模块边界与写入所有权

四个人对应四个模块，**领域写入职责唯一**，这是 AD-1 的核心约束（防止四份实现互相漂移）。

| 模块 | 负责人 | 读 | 写 / 调用 | 页面与交付物 |
| --- | --- | --- | --- | --- |
| **A 器材查询** | A | 器材、时段、可约结果（只读） | 无领域写入；把选中时段的 `id` 作为 `slot_id` 交给 B | `/equipment`、`/equipment/<id>`，`GET /api/equipment`、`GET /api/equipment/<id>/slots` |
| **B 预约与取消** | B（兼共享架构） | 当前学生、目标时段、占用、预约状态与归属 | 创建 `PENDING`、学生取消；向 C 提供审批/驳回/管理员取消命令 | `booking/` 包、`POST /api/bookings`、`POST /api/bookings/<id>/cancel`、`booking/README.md`、架构文档 |
| **C 管理员端与集成** | C | 器材、时段、全量预约数据 | 器材登记、时段开放/关闭、登录退出、数据库初始化；审批与取消**调用 B 的命令** | 应用工厂、登录页、`/admin` 系列页面与 `/api/admin/*`、schema 与样例数据 |
| **D 我的预约与验收** | D | 当前学生的预约 + 关联器材时段（按会话过滤） | 调 B 的取消接口；不改领域数据 | `/me/bookings`、`GET /api/me/bookings`、并发与整站验收报告 |

**关键点**：管理员审批不是一个「C 自己的写操作」，而是 C 的路由调用 B 的 `approve_booking / reject_booking / cancel_admin_booking`。状态机的所有权属于 B，C 只拥有「入口 + 权限 + 页面」。同理，关闭时段属于 C，但「有没有有效预约」必须调用 B/A 共享的 `has_active_booking`。

---

## 5. 七条架构决策（AD-1 ~ AD-7）

| 编号 | 决策 | 主要防止的问题 | 替代方案与为什么没选 |
| --- | --- | --- | --- |
| **AD-1** | 分层模块化单体：一个 Flask 应用，按模块组织路由，Jinja 与 JSON 路由共享同一组服务 | 四个模块各自实现同一业务、或页面直接依赖别人的路由 | 独立前后端 / 拆微服务更灵活，但首版本地演示会被跨服务鉴权与部署成本拖垮 |
| **AD-2** | `slots.status` 只表示开放/关闭；占用由 `bookings` 的 `PENDING/APPROVED` 派生；可约性只有一套判定 | A 的可约列表、B 的提交、C 的关闭用了三种「占用」定义 | 存 `is_bookable` 冗余列省一次查询，但要在取消/审批/关闭四处同步，容易脏 |
| **AD-3** | 取得写锁后检查再写入：命令进入事务一次，`BEGIN IMMEDIATE` → 采样服务端时间 → 复查 → 写入 → `COMMIT` | 两个连接基于同一个旧快照各自成功，产生双写 | 事务外先读再写（依赖旧快照）、应用内互斥锁（只在单进程有效） |
| **AD-4** | 有效预约唯一 + 取消以 `booking_id` 为目标：`bookings(slot_id)` 上建只含 `PENDING/APPROVED` 的部分唯一索引；重约生成新 ID | 重复有效预约；旧取消请求误伤后来者；历史记录被覆盖 | 全量 `UNIQUE(slot_id)` 会挡住「保留历史后重约」；只靠应用先查后写抗不住并发 |
| **AD-5** | 会话身份 + 服务端鉴权：角色取自数据库，学生读写按会话用户约束归属，所有 POST 校验 CSRF | 学生看到别人的预约、或借管理员入口绕过「只能取消本人待审批预约」 | 依赖前端按钮隐藏 / 自建令牌体系，成本高且挡不住直接请求 |
| **AD-6** | 共用响应语义：统一 `data` / `error` 结构与业务码，`409` 业务冲突、`503 DB_BUSY` 暂忙、`401/403` 身份权限 | 页面把「写锁超时」当成「时段被占」，或同一状态两种报法 | 返回通用失败实现短，但前端无法正确刷新，D 也无法逐项验收竞争结果 |
| **AD-7** | 单文件数据库 + 请求级连接：全模块同一 SQLite 绝对路径，每请求一条连接，开外键，请求结束关闭 | 各模块读写不同库；共享连接导致事务归属混乱 | 线程共享连接、或每模块一个库，前者事务纠缠、后者无法互联调 |

决策的可观察后果（输入/输出/失败码）写在 [接口约定](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)，实现规则写在 [项目规约 PC-01~PC-10](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/project-context.md)。

---

## 6. 领域模型

### 6.1 实体与字段

| 实体 | 字段 | 约束 |
| --- | --- | --- |
| `equipment` | `id, name, description, created_at` | 名称去首尾空白后非空；`description` 缺省为空串；公开 `status` 派生为 `REGISTERED` |
| `slots` | `id, equipment_id, starts_at, ends_at, status, created_at` | `equipment_id` 外键；`ends_at > starts_at`；持久化状态只有 `OPEN`/`CLOSED` |
| `bookings` | `id, slot_id, student_id, status, created_at, updated_at, updated_by_user_id` | `student_id`、`updated_by_user_id` 外键 `users.id`；器材通过 `slot_id → equipment_id` 查得；ID 不复用 |
| `users` | `id, username, password_hash, role` | `username` 唯一；`role ∈ {STUDENT, ADMIN}`；`password_hash` 只用于认证 |

ID 为正整数（`0 < id ≤ 2^63-1`），字段统一 `snake_case`，时间统一 **UTC 整数秒**；API 边界上按带时区、秒精度的 RFC 3339 收发（`Z` 或明确偏移），页面建议按 `Asia/Shanghai` 展示。

### 6.2 预约状态机

```mermaid
stateDiagram-v2
    [*] --> PENDING : 学生提交（立即占用）
    PENDING --> APPROVED : 管理员通过（继续占用）
    PENDING --> REJECTED : 管理员驳回（立即释放）
    PENDING --> CANCELLED : 本人取消（释放）
    PENDING --> CANCELLED : 管理员在时段外取消
    APPROVED --> CANCELLED : 管理员在时段外取消
```

- **有效占用** = `status IN ('PENDING','APPROVED')`，其余状态不占时段但行永久保留。
- `CANCELLED` 与 `REJECTED` 在「我的预约」分别展示（Q-04）；结束时刻之后另加 `is_ended = now >= ends_at` 派生标记，**不改原状态**（Q-02）。
- 每次状态变更都以 `(booking_id, 当前状态)` 为条件，`rowcount != 1` 直接判为冲突——这是「重放旧请求」失效的根本原因。

### 6.3 时间语义（三个窗口，别混）

| 窗口 | 区间 | 谁受影响 |
| --- | --- | --- |
| 能否提交 / 能否通过审批 | `now < starts_at`（联调规则：开始时刻即截止） | B 提交、C 审批 |
| 管理员**不能**取消 | `starts_at ≤ now < ends_at`（使用中） | C 管理员取消 |
| 已结束 | `now ≥ ends_at`（只影响展示与可约性） | D 展示「已结束」、A/C 的可约判断 |

时间只从服务端与数据库取，写命令在**取得写锁之后**采样一次 `SELECT unixepoch()`，同一次判定复用同一个时间点；前端不参与时间判断（PC-07）。

### 6.4 数据库层的两道保险

```sql
-- AD-4：同一时段最多一笔有效预约，但允许历史行共存
CREATE UNIQUE INDEX ux_bookings_active_slot
ON bookings (slot_id)
WHERE status IN ('PENDING', 'APPROVED');
```

第一道是事务内的业务判定（给人看的业务码），第二道是这条部分唯一索引（兜住漏判与并发）。**只有**明确识别为「插入时违反该索引」的 `IntegrityError` 才映射成 `409 SLOT_OCCUPIED`，其余约束错误不能伪装成业务冲突。

> 建表脚本见仓库 `tests/schema.sql`；本节字段与约束以[接口约定](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)为准，正式初始化由 C 统一维护（B 只读写业务数据，不做迁移）。

---

## 7. 可约性：唯一真源

```python
ACTIVE_PREDICATE = "status IN ('PENDING', 'APPROVED')"

def has_active_booking(db, slot_id):
    return db.execute(
        f"SELECT 1 FROM bookings WHERE slot_id = ? AND {ACTIVE_PREDICATE} LIMIT 1",
        (slot_id,)).fetchone() is not None

def slot_unavailable_reason(db, slot_id, now_utc):
    # 一次 SQL 同时读开放状态 + 占用；返回 None 或首个不可约业务码
    # 判定顺序：SLOT_CLOSED → SLOT_NOT_BOOKABLE（now >= starts_at）→ SLOT_OCCUPIED
    # 时段不存在 → BookingError("NOT_FOUND")
```

| 调用方 | 用法 |
| --- | --- |
| A 的时段列表 | 在一个只读快照内，对所有候选时段传入**同一个** `now`；过滤出 `is_bookable` 的项 |
| B 的提交命令 | 在写事务内、拿到写锁和 `now` 之后调用一次，先判不可约再插入 |
| C 关闭时段 | 在 `with write_transaction(db)` 内先查已关闭，再 `has_active_booking`，最后更新 `slots.status` |

顺序固定带来可预期的用户体验：先告诉用户「这个时段关了」，其次「开始了/过期了」，最后才说「被别人抢了」。

---

## 8. 并发与事务

### 8.1 唯一的写入口

```python
@contextmanager
def write_transaction(db):
    if db.in_transaction:
        raise RuntimeError("写命令需要一个未开启事务的连接")
    try:
        db.execute("BEGIN IMMEDIATE")          # 1. 立刻拿写锁
        now = db.execute("SELECT unixepoch()").fetchone()[0]   # 2. 锁内取时间
        yield now                              # 3. 读→校验→写
        db.execute("COMMIT")                   # 4. 提交即成功
    except BaseException as exc:
        if db.in_transaction:
            db.execute("ROLLBACK")             # 5. 任何异常先回滚
        if isinstance(exc, sqlite3.Error) and is_busy(exc):
            raise BookingError("DB_BUSY") from exc
        raise
```

连接约定（`booking/db.py`）：`sqlite3.connect(绝对路径, timeout=3.0, autocommit=True)`、`PRAGMA foreign_keys=ON`、`row_factory=Row`、挂在 Flask 的 `g` 上、`teardown_appcontext` 关闭。**每个领域写命令只进入事务一次**，绝不在事务里再套事务。

### 8.2 并发竞争的预期结果（这就是验收矩阵）

| 场景 | 两方接口结果 | 数据库终态 |
| --- | --- | --- |
| 两名学生同抢一个空闲时段 | 一方 `201 PENDING`，另一方 `409 SLOT_OCCUPIED` | 时段仍 `OPEN`，仅一笔 `PENDING` |
| 关闭 vs 预约，关闭先 | 管理员 `200 CLOSED`，学生 `409 SLOT_CLOSED` | 时段 `CLOSED`，无有效预约 |
| 关闭 vs 预约，预约先 | 学生 `201 PENDING`，管理员 `409 SLOT_HAS_ACTIVE_BOOKING` | 时段 `OPEN`，一笔 `PENDING` |
| 审批 vs 本人取消 | 一方成功，另一方 `409 BOOKING_STATE_CONFLICT` | 只有一种状态落地，占用随之保留/释放 |
| 驳回后重约 | 管理员 `200 REJECTED`，他人可获新 ID 的 `PENDING` | 旧行 `REJECTED`，新行独立 |
| 甲取消 → 乙重约 → 甲重放旧取消 | 旧请求 `409 BOOKING_STATE_CONFLICT`；甲再提交 `409 SLOT_OCCUPIED` | 旧行 `CANCELLED`，新行仍 `PENDING` |
| 两人同时段抢**不同**器材 | 两笔均 `201 PENDING` | 两个时段各一笔有效预约 |
| 学生会话访问管理员入口 | `403 FORBIDDEN`，响应体不含预约数据 | 原预约与其他数据均不变 |

`DB_BUSY`（503）与业务冲突（409）必须分开：前者是「系统忙，刷新重试」，后者是「业务状态已变」，页面处理完全不同（AD-6）。

---

## 9. HTTP 接口契约

统一外壳：成功 `{"data": {...}}`（列表 `{"data":{"items":[]}}`），失败 `{"error":{"code":"...","message":"..."}}`；创建 `201`、其余成功 `200`；已登录的业务响应一律 `Cache-Control: no-store`。

| 模块 | 方法与路径 | 角色 | 输入 | 成功 `data` |
| --- | --- | --- | --- | --- |
| A | `GET /api/equipment` | 学生/管理员 | — | `items[]`: `id,name,description,status` |
| A | `GET /api/equipment/<id>/slots` | 学生/管理员 | — | `items[]`: 仅可约时段 + `is_bookable` |
| B | `POST /api/bookings` | 学生 | `{"slot_id":21}` | `id,slot_id,status=PENDING` |
| B | `POST /api/bookings/<id>/cancel` | 学生本人 | `{}` | `id,slot_id,status=CANCELLED` |
| C | `POST /api/admin/equipment` | 管理员 | `name`、可选 `description` | 器材 |
| C | `POST /api/admin/equipment/<id>/slots` | 管理员 | `starts_at,ends_at` | 时段 `status=OPEN` |
| C | `GET /api/admin/slots` | 管理员 | 可选 `equipment_id` | 全部时段 + `has_active_booking` |
| C | `POST /api/admin/slots/<id>/close` | 管理员 | `{}` | `id,status=CLOSED` |
| C | `GET /api/admin/bookings` | 管理员 | 可选 `equipment_id,status` | 全量安排（含器材名与时段） |
| C | `POST /api/admin/bookings/<id>/approve\|reject\|cancel` | 管理员 | `{}` | `status=APPROVED\|REJECTED\|CANCELLED` |
| D | `GET /api/me/bookings` | 学生 | — | 本人预约 + `is_ended` |
| C | `GET/POST /login`、`POST /logout` | 匿名/已登录 | 表单 + `csrf_token` | `303` 到 `/equipment` 或 `/admin` |

**校验顺序**（固定，便于 D 逐项验收）：会话 → 路由角色 → 写请求 CSRF → 请求格式（`application/json`、字段集合、正文大小）→ 目标存在与归属 → 状态与时间规则。角色拒绝发生在读取资源之前，避免越权探测。

业务码全集见 `booking/errors.py`（`INVALID_JSON` 400、`UNAUTHENTICATED` 401、`FORBIDDEN`/`CSRF_INVALID` 403、`NOT_FOUND` 404、`PAYLOAD_TOO_LARGE` 413、`UNSUPPORTED_MEDIA_TYPE` 415、`VALIDATION_ERROR` 422、`SLOT_CLOSED`/`SLOT_NOT_BOOKABLE`/`SLOT_OCCUPIED`/`SLOT_ALREADY_CLOSED`/`SLOT_HAS_ACTIVE_BOOKING`/`SLOT_OVERLAP`/`BOOKING_STATE_CONFLICT`/`BOOKING_TIME_CONFLICT`/`BOOKING_IN_PROGRESS` 409、`DB_BUSY` 503、`INTERNAL_ERROR` 500）。错误文案面向用户，异常详情只进服务端日志。

---

## 10. 安全模型

| 关注点 | 做法 |
| --- | --- |
| 身份 | Flask 会话；登录成功后**清除旧会话**、写入整数 `session["user_id"]`、轮换随机 `csrf_token` |
| 角色 | 从 `users.role` 读，不信前端；路由装饰器 `@json_write("STUDENT"/"ADMIN")` 先校验角色 |
| 归属 | 学生取消时校验 `bookings.student_id == session.user_id`，归属只从会话取，绝不从请求体取 |
| CSRF | 页面 `meta[name=csrf-token]` → JSON 请求放 `X-CSRF-Token`；服务端 `hmac.compare_digest` 比对 |
| 输入 | 路径参数按字符串接收后统一校验（ASCII 十进制、去前导零、长度上限）→ `422`；请求体字段集合严格相等 |
| 输出 | 视图只给该角色的公开字段（学生看不到他人预约、器材查询不含预约人）；Jinja 自动转义常开 |
| 缓存 | 已登录页面与 API 均 `no-store`，防止刷新/返回时看到过期占用状态 |
| 密码 | 只存哈希，`password_hash` 不出现在任何响应中 |

---

## 11. 代码结构与当前实现状态

```
lab-equipment-booking/
├─ README.md                       # 分工、首版目标、B 模块复跑命令
├─ requirements.txt                # Flask 3.1.3 等
├─ booking/                        # 【B 模块，已交付】
│  ├─ __init__.py                  # init_app(app)：注册蓝图 + teardown 关连接
│  ├─ db.py                        # connect / get_db / close_db / write_transaction
│  ├─ errors.py                    # BookingError、业务码→状态码与文案、is_busy
│  ├─ http.py                      # json_write 装饰器、path_id、两个学生写路由
│  ├─ service.py                   # 可约/占用判定 + 预约状态机命令
│  └─ README.md                    # 接入说明、接口表、定稿规则、验证记录
├─ tests/
│  ├─ schema.sql                   # 测试契约用表、外键、部分唯一索引
│  └─ test_booking.py              # 并发/权限/边界回归（临时文件库 + 测试会话）
└─ _bmad-output/                   # BMad 产物
   ├─ project-context.md           # PC-01~PC-10 可检查规约
   ├─ planning-artifacts/
   │  ├─ briefs/brief-BMAD-2026-12-03/
   │  ├─ prds/prd-BMAD-2026-12-03/ # 定稿 PRD、技术附录
   │  └─ architecture/booking/     # 架构主干、架构决策、接口约定
   └─ implementation-artifacts/spec-booking.md
```

**已落地（B）**：写事务适配器、可约/占用判定、预约状态机（提交 / 本人取消 / 审批 / 驳回 / 管理员取消）、`json_write` 统一入口（鉴权 + CSRF + 媒体类型 + 错误映射 + `no-store`）、两个学生写路由、可复跑的并发与权限测试、接入说明。

**待建（A/C/D）**：应用工厂与 `SECRET_KEY`/`DATABASE` 配置、登录登出、数据库初始化与样例数据（1 管理员 + 2 学生 + 1 相机）、A 的两个查询接口与页面、C 的 6 个管理接口与页面、D 的本人预约接口与页面、三端页面刷新的一致性验收、管理员路由对接 B 命令的联调测试。

---

## 12. 测试与验收策略

**自动化（B 已具备，`python -m unittest discover -s tests -v`）**：每个用例新建临时文件库、独立请求连接、Flask 测试会话；竞争用例用测试信号指定双方先后获锁，结束后用**新连接**读终态断言。覆盖：双提交只落一行、不同器材并行各落一行、关闭与预约两种合法终态、审批与取消竞争、驳回后释放并重约、越权驳回/重复驳回、旧取消重放、唯一索引兜底、会话角色与归属、CSRF、格式错误、413、锁内时间边界（开始前/开始瞬间/结束瞬间）、管理员时段外取消、写事务启动与提交超时后的回滚与重试。

**现场验收（D 负责）**：按 README 启动 → 真实登录三个账号 → 管理员开放时段 → A 查到时段 → 学生甲提交（D 显示待审批）→ 甲取消 → 乙重约拿到**新 ID** → 重放甲的旧取消 → 从 A、C、D 三处刷新核对占用与可见数据；另备第二台器材专测同时段并行。记录每步的 HTTP 结果、预约状态与时段可约状态。

**一句话判据**：每个 AC 都能被「请求 + 状态 + 数据库终态」三件套复现，而不是只截一张页面。

---

## 13. 运行与联调

```powershell
# 依赖与测试（仓库根目录）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

宿主接入（由 C 的应用工厂完成）：

```python
import booking
app.config["DATABASE"] = sqlite_file_absolute_path   # 必须绝对路径
app.config["SECRET_KEY"] = ...                       # 本地配置提供
booking.init_app(app)                                # 注册 B 蓝图与 teardown
```

管理员路由复用同一个 JSON 入口与事务：

```python
@admin.post("/api/admin/bookings/<booking_id>/approve")
@json_write("ADMIN")
def approve(db, actor, payload, booking_id):
    if payload:
        raise BookingError("VALIDATION_ERROR")
    return approve_booking(db, actor, path_id(booking_id))
```

联调约定：显示时区建议 `Asia/Shanghai`（Windows 上跑 IANA 时区需补 `tzdata`）；判断一律用 UTC；样例库与初始化脚本由 C 维护，其他人不得各自建库。

---

## 14. 风险与待决项

| 风险 / 待决 | 影响 | 处置 |
| --- | --- | --- |
| SQLite 同一时刻只允许一个写事务 | 高并发下出现 `503 DB_BUSY` | 首版接受；写事务保持「短、只在锁内做必要读写」；真要扩，升级到 WAL + 重试或换 PostgreSQL（接口层不受影响） |
| Q-06 真实场景未核实（真实器材、现有流程、确认人） | 可能改变器材字段与演示场景 | 先按相机样例交付，字段扩展留给 C 的查询/登记 |
| Q-07 课程是否要求学校账号、真实数据、线上部署 | 影响身份接口、初始化与部署方案 | 组长核对讲义与 12-12 提交时刻；架构上把身份收敛在 C 的登录层，便于替换 |
| 时区/审批截止规则由联调约定，非正式投票结论 | 文档里必须标明 | 统一按「开始时刻截止提交与审批、`[starts_at, ends_at)` 为使用区间」写，页面按上海时区展示 |
| B 的自动化测试不等价于整站验收 | 可能漏掉页面级不一致 | D 必须做真实登录 + 三端刷新的现场验收（见 §12） |
| 管理员入口的多余字段、资源不存在、重复关闭 | C 侧尚未覆盖 | 联调时逐项补测，复用 `json_write` 与 `BookingError` 即保持一致语义 |

---

## 15. 演进路径（不改变模块边界）

1. **补齐 A/C/D**：应用工厂 + 登录 + 初始化 → A 查询 → C 管理 → D 我的预约；四人共用 `write_transaction`、`slot_unavailable_reason`、`has_active_booking`。
2. **一致性加固**：把所有「读-判-写」都收敛进事务；给 C 的 6 个管理命令补并发用例（复用 B 的信号式测试骨架）。
3. **可观测与体验**：统一日志字段（业务码、`booking_id`、`slot_id`、耗时）；页面按业务码分流提示（冲突重查 / 忙重试 / 权限回登录）。
4. **规模化**：SQLite → PostgreSQL 时只换 `db.py` 的连接与事务方言（`BEGIN IMMEDIATE` → `SELECT ... FOR UPDATE`），路由、服务、判定函数不变；这也是当初选「分层模块化单体 + 单一判定入口」的回报。

---

## 附录 · 文档索引

| 文档 | 作用 |
| --- | --- |
| [README.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/README.md) | 分工、首版目标、首次联调目标、复跑命令 |
| [PRD](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/prds/prd-BMAD-2026-12-03/prd.md) | FR-01~12、AC、NFR-01/02、Q-01~Q-07 |
| [ARCHITECTURE-SPINE.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md) | AD-1~AD-7 的约束与规则原文 |
| [architecture.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/architecture.md) | 七条决策的备选、取舍与验收证据 |
| [INTERFACE-CONTRACT.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md) | 四方字段、HTTP 接口、错误码、并发终态 |
| [project-context.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/project-context.md) | PC-01~PC-10 可检查的实现规约 |
| [booking/README.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/booking/README.md) | B 模块接入步骤、接口、命令与验证记录 |
| [spec-booking.md](https://github.com/lanjiang2121/lab-equipment-booking/blob/main/_bmad-output/implementation-artifacts/spec-booking.md) | B 的 I/O 边界矩阵与验收清单 |
