---
name: harness-implement
description: 以有边界、重证据的方式实施仓库改动。只要用户要在规划之后真正改代码，或者任务虽小但范围和验收条件足够清晰，都应使用这个技能。适合功能开发、bug 修复、重构，以及按已批准计划继续推进的实现工作。
---

# Harness 实施

这个技能在真正改代码时，依然保持 harness 对范围、证据和仓库规则的纪律性。

按需加载这些参考：

- [Harness 原则](../ai-harness-shared/references/harness-principles.md)
- [状态机](../ai-harness-shared/references/state-machine.md)
- [执行计划模板](../ai-harness-shared/templates/exec-plan.template.md)
- [验证记录模板](../ai-harness-shared/templates/verification-record.template.md)

## 前置条件

开始编辑前：

1. 先读 `AGENTS.md` 或适用的指令文件。
2. 从中解析深层规则目录；若未声明，则默认 `docs/`。
3. 确认以下二者至少满足其一：
   - 已有明确计划
   - 任务虽小，但范围和验收标准已经清晰

如果缺少验收标准，先补齐，再动手写代码。

## 实施规则

### 范围纪律

- 只改计划真正需要的文件。
- 优先小 diff，不要大范围重写。
- 除非计划明确要求，否则要保持对外行为稳定。
- 遵守仓库记忆中声明的受保护目录、归属规则和禁改路径。

### 变更纪律

- 遵循现有命名、结构和架构模式。
- 除非计划明确要求，否则不要擅自改接口。
- 如果发现隐性范围扩大，应暂停并更新计划。

### 证据纪律

不能拿出证据，就不算真正完成。证据可以包括：

- 通过的测试
- 有针对性的静态检查
- 修改前后的复现步骤
- 日志或指标
- 截图或录屏

## 推荐循环

1. Re-read the relevant plan section.
2. Inspect the target files and adjacent code.
3. Apply the smallest viable diff.
4. Run the narrowest useful verification.
5. Record what changed and what evidence was produced.
6. Hand off to `harness-review` or `harness-test` if more validation is needed.

1. 重新阅读相关计划段落。
2. 检查目标文件和相邻代码。
3. 施加最小可行 diff。
4. 运行最小必要验证。
5. 记录改了什么，以及拿到了哪些证据。
6. 如需更严格验证，交给 `harness-review` 或 `harness-test`。

## 升级处理规则

以下情况不要猜，应该升级处理：

- 深层规则文件与当前计划冲突
- 验收标准无法验证
- 最小安全改动也不得不改接口或 schema，但计划里没提
- 任务意外进入更高风险目录

## 完成标准

一次实现结果应至少说明：

- 改了什么
- 影响了哪些文件或表面
- 收集到了哪些证据
- 还剩下哪些风险或 follow-up
