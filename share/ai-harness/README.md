# AI Harness Skills 共享包

这份共享包用于把 AI Harness 工程化技能安装到同事自己的 Codex/agent 环境里。它包含 6 个可触发的技能和 1 个共享资源目录：

- `ai-harness-orchestrator`: 真实代码仓库工程任务的统一入口。
- `harness-plan`: 任务 brief、执行计划、风险分析。
- `harness-implement`: 按明确范围实施代码改动。
- `harness-test`: 设计并记录验证证据。
- `harness-review`: 审查方案、diff、范围和回归风险。
- `harness-memory`: 维护仓库级 agent 规则、命令和长期记忆。
- `ai-harness-shared`: 模板、状态机、原则和 eval 示例。这个目录不是直接触发的技能，但必须和其他 harness skill 保持同级。

## 放到哪个目录

解压 `ai-harness-skills.zip` 后，会得到：

```text
ai-harness-skills/
  AGENTS.md
  README.md
  skills/
    ai-harness-orchestrator/
    ai-harness-shared/
    harness-implement/
    harness-memory/
    harness-plan/
    harness-review/
    harness-test/
```

推荐把 `ai-harness-skills/skills/*` 复制到自己本机的 agent skills 目录，例如：

```bash
mkdir -p ~/.agents/skills
cp -R ai-harness-skills/skills/* ~/.agents/skills/
```

如果团队有统一的 skills 目录或插件分发方式，按团队约定放置即可。关键要求是：这 7 个目录必须保持同级关系，因为技能文件会通过相对路径读取 `ai-harness-shared` 里的共享模板和参考资料。

## AGENTS.md 怎么用

zip 顶层的 `AGENTS.md` 是一份全局规则模板，目的是帮助你完善自己的 Codex 全局规则。

建议做法：

1. 打开自己本机已有的全局 Codex/agent 规则文件。
2. 对照 `ai-harness-skills/AGENTS.md`，把适合自己团队的规则合并进去。
3. 不建议直接覆盖已有规则，避免丢失你自己的模型、插件、项目或团队约定。
4. 如果你们团队已有提交信息、评审、测试规范，请以团队规范为准。

这份模板不会包含个人路径、密钥、本机项目列表或插件配置。它只保留可迁移的工程协作原则。

## 适用场景

适合在真实代码仓库中处理这些任务：

- 功能设计、执行计划、风险分析。
- Bug 修复、重构、跨文件改动。
- 测试补充、运行验证、记录证据。
- Code review、方案 review、范围 review。
- 更新仓库级 `AGENTS.md`、命令说明、架构说明和长期记忆。

不适合用它替代具体业务知识。Harness 负责工作流和工程纪律，业务判断仍然需要结合目标仓库、产品需求和团队规则。

## 使用说明

最推荐的触发方式是先让总控技能接管任务：

```text
使用 ai-harness-orchestrator，帮我先规划再实现这个改动，并留下验证证据。
```

也可以按阶段直接触发子技能：

```text
使用 harness-plan，先把这个需求整理成可执行计划。
使用 harness-implement，按已有计划实现这个修复。
使用 harness-test，为这次改动设计并运行最小必要验证。
使用 harness-review，像质量闸门一样 review 这份 diff。
使用 harness-memory，把新发现的仓库规则沉淀到 AGENTS.md。
```

在目标代码仓库里，建议额外维护一个仓库级 `AGENTS.md`。它应该保持简短，用作索引层，指向真实的深层规则、命令说明、计划目录、风险路径和验证入口。

## 推荐的仓库级 AGENTS.md 内容

每个项目可以放一份自己的 `AGENTS.md`，大致包含：

- 仓库地图：主要代码、测试、脚本、文档目录。
- 深层规则：架构说明、执行计划、命令说明在哪里。
- 命令入口：安装、测试、lint、启动应用。
- 风险边界：迁移、鉴权、支付、基础设施等高风险路径。
- 验证入口：快速本地检查和完整回归路径。
- 工作规则：多文件或高风险任务先规划，重要改动必须有证据。

## 验收标准

安装后，可以用一个小任务验证：

```text
使用 ai-harness-orchestrator，阅读这个仓库的 AGENTS.md，总结当前任务应该如何规划和验证，不要修改文件。
```

如果 Codex 能识别 harness 总控技能，并开始按 `DISCOVERING -> PLANNING -> VERIFYING` 等状态思路工作，就说明安装基本成功。
