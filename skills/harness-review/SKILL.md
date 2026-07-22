---
name: harness-review
description: 对计划、diff、证据和任务范围做 findings-first review。用户要求 review、安全判断、回归风险、证据缺口、范围审查或基于 AGENTS 的质量闸门时使用；默认不改代码。
---

# Harness 评审

这个技能是 harness 工作流里的质量闸门。

按需加载这些参考：

- [Harness 原则](../ai-harness-shared/references/harness-principles.md)
- [状态机](../ai-harness-shared/references/state-machine.md)
- [执行计划模板](../ai-harness-shared/templates/exec-plan.template.md)
- [验证记录模板](../ai-harness-shared/templates/verification-record.template.md)

## 评审模式

### 方案评审

当你在审设计方案或执行计划时，重点看：

- 是否缺关键决策
- 验收标准是否不可验证
- 是否范围膨胀
- 是否存在危险假设
- 是否缺回滚或降级方案

### 代码评审

当你在审代码改动时，重点看：

- 行为回归
- 架构边界被破坏
- 测试缺失或太弱
- 违反规则或权限边界
- 偏离已批准计划

### 范围评审

当主要风险是任务越做越偏时，重点看：

- 是否改了超出预期范围的文件
- 是否有隐藏接口变化
- 行为变了但文档或记忆没更新
- 本可小改却做了大重写

## 评审流程

1. 先读 `AGENTS.md` 或适用的仓库指令文件。
2. 解析其中声明的深层规则目录；若未声明，则默认 `docs/`。
3. 对比用户任务、计划、实际改动和验证记录。
4. findings 优先，按严重程度排序。
5. 如果没有 findings，要明确说明，并补充 residual risk。

评审默认不修改代码。只有用户明确要求修复 findings 时，才进入实现阶段。

## Findings 标准

高质量 findings 应该：

- 具体
- 可执行
- 基于真实仓库或 diff
- 尽量引用文件和行号
- 有严重级别
- 对应到用户可见或系统可见的风险

缺证据、偏离计划、范围扩大、破坏仓库规则或隐藏接口变化，都可以作为 finding。

优先级顺序：

1. Incorrect behavior
2. Missing safety checks or evidence
3. Violated repository rules
4. Maintainability issues that create likely future defects

1. 错误行为
2. 缺少安全检查或证据
3. 违反仓库规则
4. 容易诱发未来缺陷的可维护性问题

## 完成标准

一份评审结论应明确属于以下之一：

- Approved
- Approved with residual risk
- Changes requested
- Blocked pending clarification or evidence
