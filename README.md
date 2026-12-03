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

在 Codex 中打开此仓库目录，运行 `$bmad-help`。BMad 规划与实施产物写入 `_bmad-output/`，按实际进度随对应 PR 提交。应用启动和测试步骤将在首个可运行版本完成后补充。
