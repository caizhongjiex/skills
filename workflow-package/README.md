# 通用工作流单源构建

唯一行为源为本仓库 `skills/` 下的 12 个通用技能及 `ai-harness-shared` 中被入口引用的共享文件。本机通过现有技能目录直接使用这些文件；项目分发版只由 `build.py` 转换技能名及相对路径，不维护另一套技能正文。

## 构建与核对

在本仓库根目录执行，Python 3.9+，无需第三方包：

```sh
python3 -B workflow-package/build.py --output /absolute/path/to/new-release
python3 -B workflow-package/build.py --check /absolute/path/to/new-release/hope-part3-coding-workflow
python3 -B -m unittest discover -s workflow-package/tests -v
python3 -B -m unittest discover -s /absolute/path/to/new-release/hope-part3-coding-workflow/tests -v
```

Windows 使用已有 `py -3`/`python` 与相应路径。输出目录必须不存在，旧包不会被覆盖。源工作文件有未提交修改时允许构建，PROVENANCE.json 记录每个源文件摘要；commit 仅作参考。生成后改动源文件或包文件，`--check` 必须报差异。修改技能后需重新生成新版，不能手工补丁分发技能。

`scaffold/` 仅维护安装器、管理测试和交付说明，不保存通用技能正文。build.py 中的 NAMES、PATHS 和 SHARED 是显式转换/资源清单；新增依赖必须纳入闭包。源文件与生成文件应能反向转换后逐字节一致。

## 本机约定与范围

个人提交格式保存在本机普通规则文件，不随包分发。WebGIS 的 AGENTS、领域技能、清单、profile、测试及业务代码不由此构建维护。扩展技能保留本机旧名称，WebGIS 引用不用改。

首次接入已有工作流的项目前先核对入口，避免同时声明两个生命周期。当前构建不向任何项目执行 install，不改 Codex 模型、权限、MCP 或全局插件配置。

结构/一致性测试不等于模型行为评测。小型回归场景在 `evals.json` 中；只有实际执行并记录环境、工具轨迹、产物和结果后才能记为通过。暂不默认运行额外模型或代理。

`evals.json` 的 `review_comparison` 包含审核专项的匿名化文本场景。比较时给修改前后规则相同的 request/context，不把 checks 提供给执行者；保存回答后按 checks 逐条给证据评分。分别报告文本判断与真实仓库操作的覆盖范围，单轮小样本不能证明实际漏报率或成本改善。顶层原有工作流案例与新增文本案例独立记录执行状态。

3.0.0-rc.3 增加审核专项引用、多轮复审与跨层诊断要求。本机 `code-review` 是通用审核的兼容入口，继续只在本机维护；分发包的 12 个技能通过 `hope-part3-review` 提供同一核心审核能力。
