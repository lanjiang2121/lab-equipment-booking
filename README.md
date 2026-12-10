# 课题组共享器材预约

四人 BMAD 课程项目。首版拟支持器材查询、预约与取消、管理员开放时段，以及查看我的预约。

## 分工草案

- A：器材查询与需求
- B：预约与取消、架构
- C：管理员端与集成
- D：我的预约、测试与实验

## 首次联调目标

管理员开放时段，成员查看并预约，在「我的预约」看到记录，取消后另一位成员可以预约该时段。

## BMad 工作流

使用 BMad Method 6.12.4。Windows 用户如需在 Codex 中运行 BMad，请在仓库根目录执行：

```powershell
npx.cmd --yes bmad-method@6.12.4 install --yes --modules bmm --tools codex --communication-language 'Chinese (Simplified)' --document-output-language 'Chinese (Simplified)'
```

在 Codex 中打开此仓库目录，运行 `$bmad-help`。BMad 规划与实施产物写入 `_bmad-output/`，按实际进度随对应 PR 提交。

## C 模块 · 应用启动和样例数据库

在仓库根目录使用 Python 3.12 或以上版本运行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BOOKING_SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m flask --app app init-db --demo
.\.venv\Scripts\python.exe -m flask --app app run
```

打开 `http://127.0.0.1:5000/` 检查 Flask 是否能响应，预期返回 `{"data":{"status":"ok"}}`。数据库位置以 `init-db` 输出的绝对路径为准，默认为项目下的 `instance/booking.sqlite3`。如需指定同一份联调库，运行命令前设置 `BOOKING_DATABASE`。应用启动时会把配置解析为绝对路径，A、B、C、D 共用此数据库。

`init-db --demo` 添加 `demo_admin`、`demo_student1`、`demo_student2` 和一台样例相机。首次新增账号时，终端显示其随机生成的临时密码，数据库保存密码哈希。重复执行保留已有数据和密码。需要空库时，将 `BOOKING_DATABASE` 指向一个新文件，再运行 `init-db`。

启动后访问 `http://127.0.0.1:5000/login`，用初始化时显示的样例账号及密码登录。管理员进入 `/admin`，输入器材名称和选填描述后点击「登记器材」。成功后页面刷新，「已登记器材」会选中新器材。学生登录后进入 `/equipment`，器材查询由 A 的故事 1.4 接入。

在 `/admin` 选择器材并点击「查看时段」，按北京时间填写未来的起止时间。开放成功后，在该器材的安排里查看新时段及占用。时段冲突按器材判断，允许首尾相接。管理员安排保留已关闭时段。已有数据库可以再次运行 `init-db`，补充时段与预约查询索引并保留数据。

对没有待审批或已通过预约的开放时段，可在安排中点击「关闭时段」。关闭后保留时段和历史预约，学生无法再预约该时段。

已安装 Node.js 时，可用 `node --test tests/admin-actions.test.js` 复验管理页的提交与刷新逻辑。

点击「查看预约安排」进入 `/admin/bookings`。可以按器材、预约状态或两者组合筛选。管理员 API `GET /api/admin/bookings` 支持相同的 `equipment_id` 与 `status` 参数。

在预约安排中，管理员可通过、驳回或取消待审批的预约，也可取消已通过的预约。提交后页面保留当前筛选并提示结果。处于使用时段的预约由服务端拒绝取消。

A、C、D 新增页面时可复用 `app.auth.page_login_required` 和 `base.html`。同源 JSON 写请求使用该页面的 `meta[name=csrf-token]` 值作为 `X-CSRF-Token`。A 的器材列表可调用 `app.equipment.list_equipment(db)`，与管理员选择器读取相同记录。切换 SQLite 数据库文件后重新登录。
启动后访问 `http://127.0.0.1:5000/login`，用初始化时显示的样例账号及密码登录。管理员进入 `/admin`，学生进入 `/equipment`。A、C、D 新增页面时可复用 `app.auth.page_login_required` 和 `base.html`。同源 JSON 写请求使用该页面的 `meta[name=csrf-token]` 值作为 `X-CSRF-Token`。切换 SQLite 数据库文件后重新登录。

## A 模块 · 查询器材

学生登录后可在 `/equipment` 看到「样例相机」，管理员从 `/admin` 点击「查询器材」可打开同一列表。在同一登录会话访问 `GET /api/equipment` 可读取按 `id` 排序的 `data.items`。C 的器材选择器可使用 `app.equipment.list_equipment(db)`，传入同一请求的 SQLite 连接。

## B 模块 · 预约、取消与架构

使用 Python 3.12 或以上版本，在仓库根目录执行以下命令。测试用临时数据库，会在测试中创建会话和样例数据。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- [B 模块接入与测试](booking/README.md)列出学生接口、共享查询和 C 可复用的状态服务。
- [架构决策与联调](<_bmad-output/planning-artifacts/architecture/booking/architecture.md>)收录七条决策的备选、取舍及验收依据。[接口约定](<_bmad-output/planning-artifacts/architecture/booking/INTERFACE-CONTRACT.md>)给出四方字段、错误码及并发结果。
- [项目规约](_bmad-output/project-context.md)列出可检查的实现规则。驳回、历史和时段重叠按定稿 PRD 执行。联调采用开始时刻截止预约及通过审批，页面显示时区待联调确认。

## AI 使用声明与模型版本

本仓库按 BMad Method 6.12.4 的流程产出规划与实施文档，AI 参与范围、模型版本和复核方式如下。

- **工具链**：BMad Method 6.12.4，技能安装于 `.agents/skills`（`--tools codex`），产物统一写入 `_bmad-output/`。
- **模型版本**：SCNet-Max（通过 SCNet 客户端运行）。
- **AI 参与的环节**：故事拆分与验收条件起草、实现方案对比、测试用例生成、评审意见整理、验收记录初稿。
- **人工把关**：状态机语义、错误码、页面文案与合并冲突由对应模块成员逐条复核；任何 AI 生成的用例必须在本机跑通、结果写入提交后才计入验收。
- **可追溯的记录**：
  - [`decision-log.md`](decision-log.md)：24 条五要素决策记录，其中 19 条否决或实质修改了 AI 建议。
  - `_bmad-output/implementation-artifacts/spec-3-*.md`：每条故事的意图、验收断言、代码位置与验证命令。
  - [`acceptance-record-v1.md`](_bmad-output/implementation-artifacts/acceptance-record-v1.md)：NFR-01 权限与 NFR-02 状态一致性的逐场景证据，标注被测提交号。
- **演示录屏**：约 10 分钟的启动与必测场景录屏见课程提交材料（仓库不存放视频文件）。
