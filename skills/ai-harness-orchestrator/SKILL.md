---
name: ai-harness-orchestrator
description: 仓库工程任务的 AI harness 默认入口，用于 repository work 的 plan、implement、test、review、memory 路由。用户要在真实项目里规划、改代码、验证、评审或更新 AGENTS 时使用；plan-only 请求只路由到规划。
---

# AI Harness 总控器

把这个技能当作仓库工程任务的统一入口。它的目标不是“一次性把代码写出来”，而是让 AI 按工程 harness 的方式工作。

harness 的基本原则很简单：

- 人类负责给方向、约束和验收标准。
- Agent 负责收集上下文、生成计划、在边界内执行，并产出证据。
- 仓库本身是最终记录系统。

做重要工作前，优先加载这些共享参考：

- [Harness 原则](../ai-harness-shared/references/harness-principles.md)
- [状态机](../ai-harness-shared/references/state-machine.md)
- [AGENTS 模板](../ai-harness-shared/templates/AGENTS.template.md)

## 启动顺序

### 1. 先基于仓库事实建立上下文

在提出实现细节或代码修改前：

1. 查找 `AGENTS.md` 或 `CLAUDE.md`。
2. 如果存在，把它当成索引层，而不是完整规则本体。
3. 从里面解析深层规则目录。
4. 如果没有声明，则默认使用 `docs/` 作为规则和记忆目录。
5. 只读取与当前任务最相关的深层文件。

如果存在多个 agent 指令文件，优先使用最贴近当前工作路径、适用范围最具体的那个。

### 2. 判断需求发现入口

需求发现和工程执行是两层流程。普通、明确、可在当前会话内完成的任务，不额外启动访谈；下面三个高成本入口都要求用户显式调用，或在 Agent 推荐后由用户确认。Codex 使用 `$skill-name`，Claude 使用其对应的 `/skill-name` 命令：

- **无仓库的独立需求**：用 `grill-me` 深挖目标、约束和取舍。
- **已有仓库、且需要把领域语言和关键决策沉淀为文档**：用 `grill-with-docs`。文档统一维护在 `docs/agents/`。
- **范围巨大、路径模糊、明显跨多个会话**：推荐 `wayfinder`，把决策地图维护在 `docs/agents/<effort>/`。

默认文档布局：

```text
docs/agents/
├── CONTEXT.md
├── CONTEXT-MAP.md        # 仅多上下文仓库需要
├── adr/
└── <effort>/
    ├── map.md
    └── issues/
        └── 01-<decision>.md
```

目录和文件都按需创建。Wayfinder 只负责消除决策迷雾；地图完成后必须交给 `harness-plan` 形成可执行计划，不能直接跳到实现。

### 3. 给任务分类

按任务形态决定后续子技能：

- 需要目标澄清、权衡分析、接口设计或任务拆解：用 `harness-plan`
- 已有计划，需要实际改代码：用 `harness-implement`
- 需要测试、验证、截图、日志或验证记录：用 `harness-test`
- 需要代码评审、方案评审、范围评审或风险审查：用 `harness-review`
- 需要更新 `AGENTS.md`、决策记录、命令说明或项目记忆：用 `harness-memory`

复杂任务通常会串行调用多个子技能。

如果多个子技能都可能命中，先由总控判断当前阶段，再选择最小必要子技能，不要同时把任务推向多个阶段。

如果用户明确要求“先出方案”“只分析”“不动文件”或 plan-only，只进入 `harness-plan`，不进入实现、打包或写文件。

### 4. 判断是否必须先规划

只要满足以下任一条件，就必须先规划：

- 改动跨多个文件或多个层次
- 任务涉及接口、schema 或架构变化
- 用户明确要设计方案或执行方案
- 任务需要测试、回归或上线思考
- 仓库存在明显风险边界
- 当前工作区存在未知改动、用户已有改动或高风险目录

对很小、低风险的改动，回复里的轻量计划就够了。对较大任务，应创建或更新执行计划文档。

## 路由规则

### 默认流程

除非任务极小，否则默认按下面的状态流转：

1. `DISCOVERING`
2. `PLANNING`
3. `IMPLEMENTING`
4. `VERIFYING`
5. `REVIEWING`
6. `MEMORIZING`
7. `DONE`

阶段切换规则：

- 计划完成后才进入实现。
- 实现后必须进入验证，或至少记录明确的证据路径。
- 验证失败不能进入 `DONE`，应回到实现、回到计划，或标记 blocked。
- 只有发现稳定、可复用的新规则或命令时，才进入 memory，不要每次任务都强行写记忆。

### 护栏

- 不要在没有建立仓库上下文前直接开始改代码。
- 不要把 `AGENTS.md` 写成大百科；它应该是导航地图。
- 如果 `AGENTS.md` 明确指向别的目录，就不要硬编码只认 `docs/`。
- 没有至少一个证据产物时，不要宣称任务已完成。
- 如果问题明显出在环境、文档或工具层，不要只会重复尝试同一段代码。

## 必要产物

每个 harness 驱动的任务，应该尽可能留下这些产物：

- 任务 brief
- 轻量或完整执行计划
- 有边界的代码 diff
- 验证记录
- 评审结论或 findings 列表
- 如果发现了新规则或新命令，则补记忆更新

优先使用这些模板：

- [任务 brief](../ai-harness-shared/templates/task-brief.template.md)
- [执行计划](../ai-harness-shared/templates/exec-plan.template.md)
- [验证记录](../ai-harness-shared/templates/verification-record.template.md)
- [评测用例](../ai-harness-shared/templates/eval-case.template.json)

## 示例触发语句

- “先帮我设计这个功能的 rollout plan，再按安全方式实现。”
- “修这个 bug，跑最小必要测试，并告诉我你拿到了哪些证据。”
- “像 harness 质量闸门一样 review 这份 diff。”
- “更新这个仓库的记忆，让后续 agent 知道前端规则放在哪里。”
