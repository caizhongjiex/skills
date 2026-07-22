---
name: harness-plan
description: 为仓库任务做 plan、task brief、风险分析和 decision-complete 执行计划。用户要求先出方案、只分析、plan-only 或 no file edits 时使用；不负责实现。
---

# Harness 规划

这个技能把仓库任务整理成可执行、决策完整的工程计划。

按需加载这些参考：

- [Harness 原则](../ai-harness-shared/references/harness-principles.md)
- [状态机](../ai-harness-shared/references/state-machine.md)
- [执行计划模板](../ai-harness-shared/templates/exec-plan.template.md)
- [任务 brief 模板](../ai-harness-shared/templates/task-brief.template.md)

## 规划目标

输出的计划应满足：

- 基于真实仓库，而不是想象
- 明确目标和非目标
- 明确接口与约束
- 对风险和未知保持诚实
- 让后续实现不再需要隐含决策

## 需求发现输入

计划可以从当前对话直接开始，也可以承接已经完成的需求发现工件：

- `docs/agents/CONTEXT.md`：单上下文仓库的统一领域语言
- `docs/agents/CONTEXT-MAP.md`：多上下文仓库的上下文索引
- `docs/agents/adr/`：已经确定、值得长期保留的关键决策
- `docs/agents/<effort>/map.md`：Wayfinder 的低分辨率决策地图
- `docs/agents/<effort>/issues/`：需要按需展开的单项决策详情

读取 Wayfinder 工件时，先确认地图的开放决策和 `Not yet specified` 已经清空。若路线仍有迷雾，继续 `wayfinder`，不要把未决问题伪装成执行计划。路线清晰后，本技能负责把已确定的目标、边界和决策综合为 task brief 与执行计划；引用原始工件，不复制出第二份决策事实源。

## 规划流程

### 1. 建立上下文

写计划前：

1. 先读 `AGENTS.md` 或 `CLAUDE.md`。
2. 解析它指向的深层规则目录。
3. 如果没写，则默认用 `docs/`。
4. 只读理解当前任务所需的最小文件集合。
5. 如果 `docs/agents/` 存在，按需读取相关的领域词汇、ADR 或 Wayfinder 工件。

可通过仓库、配置、类型、测试或文档发现的事实，先自己查，不要问用户。只有产品意图、取舍偏好或无法从仓库确认的关键条件，才向用户澄清。

### 2. Plan-only 模式

如果用户要求“先出方案”“不动文件”“只分析”或 no file edits：

- 只做只读探索和方案输出。
- 不创建文件、不编辑文件、不打包、不执行实现。
- 计划仍要足够决策完整，能交给后续实现者直接执行。

### 3. 先产出任务 brief

按任务 brief 结构整理任务：

- Goal
- Context
- Boundaries
- Non-goals
- Assumptions
- Acceptance
- Evidence Needed

如果用户没给齐，尽量根据仓库上下文补全。若仍然缺少关键条件，就在 assumptions 里明确写出来。

### 4. 判断计划深度

以下情况用轻量计划：

- 单文件、低风险改动
- 复现路径清晰的局部 bug 修复
- 纯机械性重构

以下情况用完整执行计划：

- 跨文件改动
- 接口变更
- schema 或工作流变更
- 任何需要测试、上线说明或记忆更新的任务

### 5. 填写执行计划

计划至少应覆盖：

- 目标与最终结果
- 当前状态
- 范围与排除项
- 假设
- 实施步骤
- 风险
- 验证策略
- 回滚或降级路径

### 6. 实现前自检

准备交给实现前，检查：

- 验收标准是否可验证
- 完成所需证据是否已写清楚
- 高风险目录和命令是否被点名
- 是否告诉实现者深层规则放在哪里

## 输出标准

较大任务优先生成正式计划文档，而不是只在回复里写几句。

若任务很小，回复可以短一些，但仍需包含：

- Goal
- Boundaries
- Assumptions
- Acceptance
- Verification

## 规划启发式规则

- 计划的作用是约束行为，而不是替代码逐行下命令。
- 优先选择最小且安全的改动集合。
- 如果某类任务反复失败，规划里应考虑改进环境、规则或文档，而不是只改代码。
- 把 plan drift 当成 bug。若实现中发现与计划有实质偏差，应先更新计划再继续。
