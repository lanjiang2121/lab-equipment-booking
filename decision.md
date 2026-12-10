# 小组决策记录

## 决策 1 · B 维护预约服务，C 接入正式管理员入口

- **记录日期** 2026-12-05
- **状态** B 成员已确认方案 A
- **触发** 开始复核故事 2.1、2.2、2.5 前，确认它们与故事 2.6 的责任边界。[史诗与故事](https://github.com/lanjiang2121/lab-equipment-booking/blob/codex/sprint-plan/_bmad-output/planning-artifacts/epics.md#L191)

| 备选 | 取舍 |
| --- | --- |
| A · B 维护共享服务，C 接入管理员入口 | 2.1、2.2 的学生写接口由 B 持有。2.5 的通过、驳回和管理员取消命令由 B 持有。C 在 2.6 负责管理路由、鉴权、请求格式与页面，合法请求调用对应的 B 命令一次。 |
| B · B 同时实现正式管理员入口 | B 可直接交付管理操作的 HTTP 流程，同时需要调整 2.6 归属，与 C 重新划分管理员蓝图、登录和页面的集成职责。 |

**成员决定与依据** 采用 A。先复用已合入的 B 实现。学生取消和管理员审批都要以同一笔预约的当前状态为准，并在同一套 SQLite 写事务规则下争用。通过审批会保留占用，取消和驳回会释放占用。由 C 接入正式管理入口可以沿用 C 的角色校验和页面，B 负责状态、占用与事务。对应 FR-04、FR-05、FR-08 至 FR-11、NFR-01、NFR-02，以及 AD-2 至 AD-6。[架构主干](_bmad-output/planning-artifacts/architecture/booking/ARCHITECTURE-SPINE.md)

**交付与验证**

| 故事 | B 现有入口 | 核对方法 |
| --- | --- | --- |
| 2.1 提交并占用 | `POST /api/bookings` → `create_booking` | 核对 `201 PENDING` 及归属。同一时段并发一笔成功，另一笔返回 `409 SLOT_OCCUPIED`；不同器材的同一时间可分别预约。 |
| 2.2 学生取消 | `POST /api/bookings/<booking_id>/cancel` → `cancel_student_booking` | 本人待审批可取消，他人及已通过状态分别拒绝。取消后由另一人重约，再重放旧请求，核对新预约继续占用。 |
| 2.5 管理员共享服务 | `approve_booking`、`reject_booking`、`cancel_admin_booking` | 核对通过后的占用、驳回后的释放、管理员取消的起止边界，以及管理员取消后重约和旧请求重放。 |

**事后验证** 本轮运行 `python -m unittest discover -s tests -v`，25 项测试通过。新增用例确认管理员取消已通过预约后，另一位学生可以重约。对旧 ID 重发管理员取消请求返回 `409 BOOKING_STATE_CONFLICT`，新预约仍有效。B 的测试覆盖实际学生写路由和测试管理员路由。C 和 D 使用正式入口联调时，把服务端时钟固定在时段开始前，对同一笔待审批预约同时发起管理员通过和学生本人取消，两种先获锁的顺序均应出现一个 `200` 和一个 `409 BOOKING_STATE_CONFLICT`。审批先提交时终态为 `APPROVED`，有效占用为 1。取消先提交时终态为 `CANCELLED`，有效占用为 0。正式入口的本轮联调结果待记录。[模块测试](tests/test_booking.py) · [四模块接口约定](_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md)
