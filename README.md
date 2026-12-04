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

在 Codex 中打开此仓库目录，运行 `$bmad-help`。BMad 规划与实施产物写入 `_bmad-output/`，按实际进度随对应 PR 提交。B 模块可按下方命令单独验收，整站入口由 C 在集成后补充。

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