# AI Harness 共享资源

这个目录存放 AI harness 技能套件共享使用的支撑文件。

## 目录结构

- `references/`
  - 稳定原则和状态机说明
  - `review-checks.md`：审核、诊断与验证按风险选用的专项检查及问题复核要求
- `templates/`
  - 可复用的 Markdown 和 JSON 模板，包括计划、brief、验证记录和 AGENTS 地图
- `examples/evals/`
  - 用于测试 harness 行为本身的 starter eval 用例

## 设计意图

这 6 个 harness skill 是刻意做成小而专的。共享材料放在这里，目的是：

- 让状态机在所有技能之间保持一致
- 让证据模板不发生漂移
- 让 AGENTS 优先的路由规则只定义一次
- 让示例 eval 用例可复用、可扩展

## 最重要的一条规则

默认深层规则目录是 `docs/`，但如果目标仓库的 `AGENTS.md` 明确声明了其他位置，harness 必须遵循该仓库的声明，不能强行写死成 `docs/`。

通用技能的项目分发版由 [单源构建工具](../../workflow-package/README.md) 生成，仅转换名称与相对路径；不要在分发包里维护第二份技能正文。示例和模板按需使用，不是任务的必经阶段。
