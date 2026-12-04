# 四模块接口与联调约定

2026 年 12 月 4 日小组评审稿。基线为 GitHub `main` 的已合并简报 `72daf54`。PR #3 的 FR、AC 和评审补充用例供对照。先确认小组待决项。 [架构与决策](ARCHITECTURE-SPINE.md) · [PR #3 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3#pullrequestreview-6184932984)

## 数据与状态

| 实体 | 共有字段 | 约束 |
| --- | --- | --- |
| 器材 `equipment` | `id`、`name`、`description`、`created_at` | 名称去掉首尾空白后必须有值。省略描述时保存空字符串。已登记器材的公开 `status` 派生为 `REGISTERED`。 |
| 时段 `slots` | `id`、`equipment_id`、`starts_at`、`ends_at`、`status`、`created_at` | `equipment_id` 外键关联器材。结束必须晚于开始。持久化状态只有 `OPEN`、`CLOSED`。 |
| 预约 `bookings` | `id`、`slot_id`、`student_id`、`status`、`created_at`、`updated_at`、`updated_by_user_id` | 学生和最后操作者关联 `users.id`，器材由 `slot_id → equipment_id` 查得。创建时最后操作者为当前学生，审批或取消时更新为实际操作者。 |
| 账号 `users` | `id`、`username`、`password_hash`、`role` | 用户名唯一。角色为 `STUDENT` 或 `ADMIN`。密码哈希仅供认证使用。 |

ID 为正整数。字段名用 `snake_case`。主键、必填外键和状态设数据库约束。时间由服务端统一处理，数据库保存 UTC 整数秒，API 接受带时区、秒精度的 RFC 3339 时间（`Z` 或明确偏移），返回 UTC `Z`。显示时区由 Q-02 决定。每个判定用一次服务端时间，写操作在取得写锁后取时间，同一次查询也使用同一个时间点。

| 谁发起 | 变化 | 生效条件 |
| --- | --- | --- |
| C 开放时段 | 创建 `OPEN` | 管理员操作，器材存在且时间范围有效。评审稿建议同一器材同一起止只允许一条开放记录。Q-05 确认重复、部分重叠和关闭后重开的规则。 |
| C 关闭时段 | `OPEN → CLOSED` | 管理员操作，时段无有效预约。关闭后保留原时段 ID。 |
| B 学生预约 | 创建 `PENDING` | 学生操作。时段已开放、满足时间规则且无有效占用，提交后立即占用。 |
| C 审批通过 | `PENDING → APPROVED` | 管理员操作，预约仍待审批，继续占用。审批截止点见 Q-02。 |
| B 学生取消 | `PENDING → CANCELLED` | 预约属于当前学生。释放占用。 |
| C 管理员取消 | `PENDING` 或 `APPROVED → CANCELLED` | 管理员操作，系统当前时间在该预约时段之外，释放占用。起止瞬间见 Q-02。 |

有效占用为 `PENDING` 或 `APPROVED`。取消后保留预约行，新的预约取得新 ID。`CANCELLED` 及可能新增的 `REJECTED` 历史展示见 Q-04。A、B 共享可约判定，C 与它们共享有效占用判定。`is_bookable` 为即时查询结果，数据库保存前表中的状态字段。

## 读写与所有权

| 模块 | 读 | 写及调用 |
| --- | --- | --- |
| A 器材查询 | 器材、时段及有效占用查询结果 | 领域数据只读。浏览器将所选时段的 `id` 作为 `slot_id` 传给 B。 |
| B 预约与取消 | 当前学生、目标时段、有效占用、预约状态与归属 | 负责预约状态服务和 B 的路由。提交时创建 `PENDING`，学生取消更新本人预约。为 C 提供审批与管理员取消服务，与 C 共用写事务入口。 |
| C 管理员端 | 器材、时段、管理员可见的全量预约数据 | 负责器材登记、时段开放和关闭、登录退出、数据库初始化。管理员审批或取消时由路由调用 B 的共享预约服务，时段关闭使用同一事务入口。 |
| D 我的预约与验收 | 当前学生的预约及关联器材和时段 | 页面调用 B 的取消接口。D 负责真实请求验收、不同会话和数据库终态核对。 |

A 的 Jinja 页面和 JSON 路由调用同一个查询服务。B 维护共享判定 `slot_unavailable_reason(db, slot_id, now_utc)`。调用方以同一连接确认时段存在后调用，传入 UTC 整数秒，函数返回 `None` 或首个不可约的业务码。A 查询与 B 提交使用它，C 复用有效占用查询 `has_active_booking(db, slot_id)`。查询和判定函数只读。A 在同一读快照取得一份结果，若用多条 SQL，则在只读事务结束后渲染或返回。C 的器材选择器调用器材查询服务。D 的读取按服务端会话用户过滤。已登录页面和 API 返回 `Cache-Control: no-store`。

## HTTP 接口

JSON 接口的成功体为 `{"data": {...}}`，列表为 `{"data":{"items":[]}}`，错误体为 `{"error":{"code":"...","message":"..."}}`。创建成功返回 `201`，其他 JSON 成功返回 `200`。以下路径中的尖括号代表路径参数。

| 模块与入口角色 | 方法和路径 | 输入 | 成功时的 `data` |
| --- | --- | --- | --- |
| A · 学生、管理员 | `GET /api/equipment` | 无 | `items`，每项为 `id,name,description,status` |
| A · 学生、管理员 | `GET /api/equipment/<equipment_id>/slots` | 器材 ID | `items`，仅含可约时段，每项为 `id,equipment_id,starts_at,ends_at,status,is_bookable` |
| B · 学生 | `POST /api/bookings` | `{"slot_id":21}` | `id,slot_id,status`，状态为 `PENDING` |
| B · 学生本人 | `POST /api/bookings/<booking_id>/cancel` | `{}` | `id,slot_id,status`，状态为 `CANCELLED` |
| C · 管理员 | `POST /api/admin/equipment` | `name`、可选 `description` | `id,name,description,status` |
| C · 管理员 | `POST /api/admin/equipment/<equipment_id>/slots` | `starts_at,ends_at` | `id,equipment_id,starts_at,ends_at,status`，状态为 `OPEN` |
| C · 管理员 | `GET /api/admin/slots` | 可选查询参数 `equipment_id` | `items`，每项为 `id,equipment_id,starts_at,ends_at,status,has_active_booking`，包含已关闭时段。占用字段为 JSON 布尔值 |
| C · 管理员 | `POST /api/admin/slots/<slot_id>/close` | `{}` | `id,status`，状态为 `CLOSED` |
| C · 管理员 | `GET /api/admin/bookings` | 可选查询参数 `equipment_id,status` | `items`，每项为 `id,student_id,slot_id,equipment_id,equipment_name,starts_at,ends_at,status` |
| C · 管理员 | `POST /api/admin/bookings/<booking_id>/approve` | `{}` | `id,slot_id,status`，状态为 `APPROVED` |
| C · 管理员 | `POST /api/admin/bookings/<booking_id>/cancel` | `{}` | `id,slot_id,status`，状态为 `CANCELLED` |
| D · 学生 | `GET /api/me/bookings` | 无 | `items`，每项为 `id,slot_id,equipment_id,equipment_name,starts_at,ends_at,status` |

列表均可为空。A 的器材列表按 `id` 升序，时段按 `starts_at,id` 升序。对同一已登记器材，无可约结果返回 `200` 和空数组，器材不存在返回 `404`。可约时段列表中的 `status` 为 `OPEN`、`is_bookable` 为 `true`，两字段与 C 的来稿兼容。以 UTC+08:00 为例，`14:00–15:00` 对应接口的 `06:00:00Z–07:00:00Z`。

C 提供 `GET /login`、表单 `POST /login` 与表单 `POST /logout`。登录允许匿名会话，表单提交 `username,password,csrf_token`。成功后清除登录前的会话数据、写入用户 ID、轮换 CSRF 令牌，再按角色 `303` 跳转至 `/equipment` 或 `/admin`。凭据错误返回 `401` 和统一提示。退出需要登录及表单 `csrf_token`，清除会话后 `303` 到登录页。已登录 Jinja 页面通过共用模板提供 `<meta name="csrf-token" content="…">`。JSON POST 使用 `Content-Type: application/json`，从该位置取令牌写入 `X-CSRF-Token`。会话密钥由本地配置提供，Jinja 保持自动转义。 [Flask Web 安全](https://flask.palletsprojects.com/en/stable/web-security/) · [Flask Jinja 设置](https://flask.palletsprojects.com/en/stable/templating/)

受保护的 HTML 页面在未登录时跳转 `/login`，角色不符时返回 `403`。学生从 `/equipment` 进入器材详情 `/equipment/<equipment_id>`，提交时只传 `slot_id`。成功提示「预约已提交，待审批」，页面可跳转 `/me/bookings`。冲突时保留所选器材并重新查时段。D 页面取消成功后重新查询本人预约，返回查询页时使用新的可约结果。C 的管理页面变更成功后重新查询安排。

## 拒绝与冲突

业务 API 的校验顺序为会话 → 路由角色 → 写请求 CSRF → 请求格式 → 目标存在与归属 → 状态和时间规则。写请求在事务中执行目标读取、归属、状态和时间规则。学生接口只接收预约目标，操作者取自会话。路径参数由路由按字符串接收后统一校验正整数，非法 ID 返回 `422`。审批或取消先检查当前预约状态，再检查该操作适用的时间条件。B 提交按已关闭、时间不可约、已占用的顺序判断。C 关闭先查已关闭，再查占用。业务拒绝均无领域状态变化。所有 API 错误套用统一错误体，包括 Flask 产生的 JSON 解析和媒体类型错误。 [Flask JSON 请求](https://flask.palletsprojects.com/en/stable/api/#flask.Request.get_json)

| HTTP | `error.code` | 含义和页面行为 |
| --- | --- | --- |
| `400` | `INVALID_JSON` | 请求体无法解析为 JSON。 |
| `401` | `UNAUTHENTICATED` | 登录失效或缺失，提示重新登录。 |
| `403` | `FORBIDDEN` / `CSRF_INVALID` | 角色不匹配、预约非本人或令牌校验失败。角色拒绝发生在资源读取之前。 |
| `404` | `NOT_FOUND` | 通过入口校验后，目标资源不存在。 |
| `413` | `PAYLOAD_TOO_LARGE` | 请求超过宿主配置的正文大小限制。 |
| `415` | `UNSUPPORTED_MEDIA_TYPE` | JSON 写请求未使用约定的媒体类型。 |
| `422` | `VALIDATION_ERROR` | 请求体、字段、ID 或时间格式、时间范围不符合接口约定。 |
| `409` | `SLOT_CLOSED` / `SLOT_NOT_BOOKABLE` / `SLOT_OCCUPIED` | B 提交时分别发现关闭、时间不可约或已有有效占用。A 提示具体原因并重新查询。 |
| `409` | `SLOT_ALREADY_CLOSED` / `SLOT_HAS_ACTIVE_BOOKING` | C 关闭时发现已关闭或仍有有效占用，刷新安排。 |
| `409` | `SLOT_OVERLAP` | 相同器材已开放同一起止的时段。Q-05 若禁止部分重叠，此码也用于相交区间。 |
| `409` | `BOOKING_STATE_CONFLICT` / `BOOKING_IN_PROGRESS` / `BOOKING_TIME_CONFLICT` | 审批或取消状态不符、管理员取消时正处于预约时段，或超过已确定的审批截止点。 |
| `503` | `DB_BUSY` | 写事务启动、执行或提交时在等待上限内仍遇 SQLite 锁竞争。若事务仍开启则回滚，提示刷新后重试。 |
| `500` | `INTERNAL_ERROR` | 未预期的数据库或服务异常，详情仅记录到服务端。 |

## 并发设计与验收

B 和 C 的写操作在同一个数据库文件、不同的请求连接上争用 SQLite 写锁。B 交付 booking.db 中的请求连接与事务适配，C 负责配置、建库及宿主接入。每个领域写命令只进入一次。C 的审批和取消路由直接调用 B 的写命令，由 B 的命令进入事务。连接用 `autocommit=True`、`timeout=3.0`，开启外键。写事务的第一条业务 SQL 是 `BEGIN IMMEDIATE`。之后读取目标行和有效占用。第二个写者取得锁后重读第一个已提交的结果。提交与回滚使用 SQL 语句。检测到忙超时且仍处于事务时先回滚。只有明确识别为预约插入时违反下列唯一约束的失败才映射成 `409 SLOT_OCCUPIED`。 [SQLite 事务](https://www.sqlite.org/lang_transaction.html) · [Python sqlite3](https://docs.python.org/3.14/library/sqlite3.html#transaction-control)

```sql
CREATE UNIQUE INDEX ux_bookings_active_slot
ON bookings(slot_id)
WHERE status IN ('PENDING', 'APPROVED');
```

| 场景 | 两方接口预期 | 数据库终态 |
| --- | --- | --- |
| 两名学生同时预约同一开放空闲时段（AC-05.1、AC-05.2） | 一方 `201 PENDING`，另一方 `409 SLOT_OCCUPIED` | 时段仍 `OPEN`，只有胜者的一笔 `PENDING` |
| 管理员关闭与学生预约并发，关闭先完成（AC-12.3） | 管理员 `200 CLOSED`，学生 `409 SLOT_CLOSED` | 时段 `CLOSED`，无有效预约 |
| 同一场竞争，预约先完成（AC-12.3） | 学生 `201 PENDING`，管理员 `409 SLOT_HAS_ACTIVE_BOOKING` | 时段 `OPEN`，一笔有效 `PENDING` |
| 管理员审批和拥有者取消并发 | 一方成功，另一方 `409 BOOKING_STATE_CONFLICT` | 审批先完成仍占用。取消先完成则释放 |
| 甲取消后乙重约，甲重放旧取消并再次尝试预约 | 旧请求 `409 BOOKING_STATE_CONFLICT`，甲重试预约 `409 SLOT_OCCUPIED` | 旧行仍 `CANCELLED`，新行仍 `PENDING` |
| 两个学生同一时间分别预约不同器材 | 两笔均 `201 PENDING` | 两个时段各有一笔有效预约 |
| 同一学生会话访问管理员安排，或调用管理员取消入口处理已通过预约 | 两个请求均 `403 FORBIDDEN`，响应体无预约资料 | 原预约保持 `APPROVED`，继续占用 |

D 用两个独立已登录会话发送请求，同一测试信号触发两个请求。测试时固定时钟在开始前，另测管理员取消的开始前、进行中和结束后。指定顺序时在测试中等预定请求取得写锁，再放行另一请求。记录双方 HTTP 状态、业务码、数据库终态，以及 A 可约列表、C 管理安排、D 本人预约的刷新结果。另验本人取消待审批预约、本人取消已通过预约被拒、取消他人预约被拒、学生直访 C 的登记、开放、关闭、审批及管理查询和取消接口，以及关闭已被 `PENDING` 或 `APPROVED` 占用的时段。旧请求重放和权限检查来自 PR #3 的评审意见。 [PR #3 评审](https://github.com/lanjiang2121/lab-equipment-booking/pull/3)

### 数据库验证与本次 HTTP 验证

附件记录了两套 Python / SQLite 环境合计 120 次数据库探针结果。原探针和原始运行日志未随附件提交，这个数字仅作为前期设计输入。B 本轮以仓库中的实现、独立临时库和 Flask 测试客户端复验。运行步骤见[B 模块说明](../../../../booking/README.md)。D 整站验收时另记录真实登录、三个页面刷新和各自可见的数据。

## 小组待决项

| 问题 | 评审建议 | 受影响的交接 |
| --- | --- | --- |
| Q-02 时间与过期 | 建议业务时区为 `Asia/Shanghai`，进行中按 `[开始, 结束)`，仅开始前可提交，开始后从 A 的可约列表移除。小组决定审批截止点和结束后的状态。若采用自动结束状态，需明确生效方式及 AC-10.3 中时段已结束但预约仍有效的情况。 | A、B 共用时间判断，C 按同一边界审批或取消，D 增加起止瞬间与已结束用例。若使用 Python 的 `zoneinfo` 显示 IANA 时区，Windows 环境补上 `tzdata` 并验 UTC 转换。 |
| Q-04 驳回与取消历史 | 建议先保留取消行。小组决定取消记录是否展示、首版是否支持驳回。若支持，建议仅待审批可驳回，转为 `REJECTED` 并立即释放占用。 | B、C 更新状态服务及响应，D 更新历史查询，A 复用有效占用判定。 |
| Q-05 同器材的重叠时段 | 建议首尾相邻可以开放，开放区间有交集则拒绝，其中也包括起止完全相同。若允许部分重叠，先明确一个器材是否能在交叠时刻被多笔预约，以及谁负责跨时段判断。关闭后是否允许用相同起止新建时段，也由小组确认。 | C 在开放写事务校验重叠。若需跨时段排他，B 在同一写事务加入判断，A 共用查询口径，D 增加跨时段用例。 |
| Q-06 真实场景 | A 核实真实器材、现有预约方式、确认人和主要痛点。 | 决定首版展示字段和演示场景。 |
| Q-07 课程要求 | 组长核对学校账号、真实数据、线上部署和 12 月 12 日的具体提交时刻。 | 影响 C 的初始化、部署和交付排期。 |

## A 模块发给 B、C、D 的联调确认

> 我负责 A 的器材查询。建议沿用 C 草稿的 `GET /api/equipment` 和 `GET /api/equipment/<equipment_id>/slots`。器材列表展示已登记器材，详情只列当前可约时段。提交时把该时段的 `id` 作为 `slot_id` 交给 B。请 B 一起确认共用可约判断，以及返回关闭、占用或时间冲突后由 A 重查列表。
>
> 请 C 提供联调用的器材、账号和时段，并确认登记或开放后 A 能查到同一个器材和时段 ID。请 D 一起验收开放后出现、提交待审批后消失、有效预约取消且仍可约时重新出现、关闭后消失，并对照「我的预约」和管理员安排。时区、时间边界和过期展示、同器材时段重叠，请组内按 Q-02 和 Q-05 确认。B 主责汇总共享架构，这段是 A 的接口和联调反馈。
