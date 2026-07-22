# Harness 状态机

用这些状态让多步骤仓库任务保持清晰可追踪。

## 状态定义

- `DISCOVERING`
  - 读取仓库、指令文件和相关上下文
  - 判断是直接进入规划，还是显式使用 `grill-me`、`grill-with-docs` 或 `wayfinder`
  - `wayfinder` 只消除跨会话决策迷雾；完成后进入 `PLANNING`，不能直接进入实现
- `PLANNING`
  - 产出或完善任务 brief 与执行计划
  - 如果用户要求 plan-only，只能做只读探索和方案输出
- `IMPLEMENTING`
  - 实施有边界的代码改动
- `VERIFYING`
  - 运行测试并收集证据
- `REVIEWING`
  - 检查计划质量、范围、回归风险和证据
- `MEMORIZING`
  - 更新 AGENTS 地图和长期仓库记忆
- `BLOCKED`
  - 缺信息、缺权限、缺工具或无法验证
- `FAIL`
  - 验证证明当前结果不满足验收标准
- `DONE`
  - 验收标准已满足且证据已记录

## 必要闸门

### 离开 `DISCOVERING` 前

至少应知道：

- agent 指令文件在哪里
- 目标文件或目标系统是什么
- 什么叫任务成功
- 若使用 Wayfinder，开放决策和 `Not yet specified` 已清空，且地图位于 `docs/agents/<effort>/`

### 离开 `PLANNING` 前

至少应具备：

- 清晰范围
- 验收标准
- 验证策略
- 明确假设

### 离开 `IMPLEMENTING` 前

至少应具备：

- 有边界的 diff
- 没有未解决的规则冲突
- 至少一个已规划的证据路径

### 离开 `VERIFYING` 前

至少应具备：

- 已记录的命令或步骤
- 通过/失败结果
- 对未验证部分的诚实说明

若验证失败，应进入 `FAIL`，再回到 `IMPLEMENTING` 或 `PLANNING`；若缺少环境、权限、数据或关键输入，应进入 `BLOCKED`。不能从失败验证直接进入 `DONE`。

### 离开 `REVIEWING` 前

应能明确工作属于以下哪类：

- approved
- approved with residual risk
- changes requested
- blocked

### 离开 `MEMORIZING` 前

至少应完成：

- 如果发现了新长期知识，已更新索引层或事实层
- 没把一次性聊天噪音写进记忆
- 没把 token、密码、个人路径、临时账号或私有端点写进记忆
- 已检查记忆内容是否能被未来 agent 稳定复用

## 并行规则

只对彼此独立的子任务做并行。若后一步依赖前一步结果，就应保持在主路径上顺序执行。
