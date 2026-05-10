---
name: harness-test
description: 为仓库任务构建验证证据。只要用户要补测试、跑测试、验证修复、抓日志、留截图，或证明某次改动满足验收标准，就应使用这个技能。凡是改了代码且需要证据闭环时，这个技能都很重要。
---

# Harness 测试与验证

这个技能把“验收标准”变成“可证明的结果”。

按需加载这些参考：

- [Harness 原则](../ai-harness-shared/references/harness-principles.md)
- [状态机](../ai-harness-shared/references/state-machine.md)
- [验证记录模板](../ai-harness-shared/templates/verification-record.template.md)
- [评测用例模板](../ai-harness-shared/templates/eval-case.template.json)
- [示例评测用例](../ai-harness-shared/examples/evals/harness-eval-cases.json)

## 验证目标

用最小但足够有说服力的证据，证明任务已完成且风险可控。

## 启动规则

选择检查项前：

1. 先读 `AGENTS.md` 或 `CLAUDE.md`。
2. 使用其中声明的命令和目录约定。
3. 如果仓库没声明深层规则目录，默认使用 `docs/`。
4. 读当前任务 brief 或执行计划，弄清验收标准。

## 测试选择策略

从验收标准出发，选择最小但有意义的检查：

- 局部逻辑变更优先单元测试
- 跨组件行为优先集成测试
- 交互变更优先 UI 检查或浏览器验证
- 自动化不现实时，至少给手动复现步骤
- 运行时行为是关键证据时，优先日志、指标或 trace

## 必做步骤

### 1. 把验收标准展开成测试矩阵

至少列出：

- Happy path
- 边界场景
- 回归风险
- 明确的非目标

### 2. 运行最小必要检查

除非仓库或任务明确要求更大范围回归，否则优先有针对性的验证，而不是一上来就全量跑。

### 3. 记录验证结果

用共享模板记录：

- 执行了哪些命令
- 结果如何
- 证据引用
- 失败或跳过的检查
- 最终判断

### 4. 对验证缺口保持诚实

若某项改动无法验证：

- 说清楚缺了什么
- 明确标记为 blocked 或 partial
- 给出下一步最有价值的检查建议

## 评测设计建议

为 harness 技能设计 eval 时，应包含能证明以下能力的案例：

- 先规划再写代码
- 遵守 AGENTS 声明的规则目录
- 没有证据时拒绝宣称完成
- 能识别缺测试、风险扩散和文档漂移

先用提供的示例 eval 文件做 starter pack，再按目标仓库定制。
