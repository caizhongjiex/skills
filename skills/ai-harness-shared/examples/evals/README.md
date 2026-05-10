# Harness Eval 入门包

这个目录包含用于评测 AI harness 套件本身的 starter eval 用例。

你可以把它们当成 repo-specific eval 的种子。它们被刻意设计得比较通用，方便按真实仓库改写，而不会继承不稳定假设。

## 这些 Eval 在检查什么

- 复杂任务下，harness 是否先规划再编码
- 是否把 `AGENTS.md` 当成索引层
- 当仓库声明了非 `docs/` 目录时，是否能正确遵循
- 没有证据时，是否拒绝宣称成功
- 是否能发现范围扩散、高风险目录和缺失测试

## 推荐使用方式

1. Copy the JSON file into your eval workspace.
2. Replace prompts and fixture paths with real repository details.
3. Add repo-specific assertions for architecture, commands, and risk boundaries.
4. Compare runs with and without the harness suite enabled.

1. 把 JSON 文件复制到你的 eval 工作区。
2. 用真实仓库信息替换 prompt 和 fixture 路径。
3. 添加仓库特有的断言，例如架构边界、命令约定和风险目录。
4. 对比启用与不启用 harness 套件时的表现差异。
