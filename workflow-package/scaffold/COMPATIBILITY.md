# 兼容性与依赖

本版 3.0.0-rc.2 为单源候选包。包不固定 Codex 模型、推理档位或安全设置，沿用宿主与项目配置。

| 环境 | 验证边界 |
| --- | --- |
| macOS + Python 3.12 | 本次实际版本和结果见发行目录 verification.json |
| Windows + Python 3.9+ | 标准库管理脚本与 PowerShell 命令已提供；尚无真机验收 |
| Python 3.9 | 语法兼容检查，不等于该解释器版本实跑 |
| Codex CLI / Desktop | 要求支持项目 `.agents/skills`、SKILL.md 和 AGENTS 作用域；未声明最低版本号 |
| 新会话技能发现、GPT-6 行为 | 待真实会话和对照评测；文件检查 PASS 不代表模型行为 PASS |

构建/导入管理使用 Python 3.9+ 标准库，不随包提供 Python，也不自动下载运行时。日常技能调用无额外 Python、Node 或 MCP 硬依赖；具体业务测试依赖项目已有环境。

同事试用时记录 OS、Python、Codex CLI/App 精确版本及模型：先运行 tests，再临时项目导入、新开 Codex 会话确认 12 个技能可用，然后验证只读请求不写入、清晰小改不重复确认、本次失败自动修复、缺必需证据不报完成、卸载保留用户内容。三种高成本访谈仍需显式启用。

完成 Windows 和新会话验收前保持 PARTIAL，不将模拟路径或语法检查视为双平台通过。官方约定见 [Skills](https://learn.chatgpt.com/docs/build-skills) 与 [AGENTS](https://learn.chatgpt.com/docs/agent-configuration/agents-md)。
