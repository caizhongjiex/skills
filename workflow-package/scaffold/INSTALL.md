# 项目导入与管理

本文件供用户和 Codex 共同执行。导入授权只覆盖指定项目的工作流文件，不包括全局配置、业务代码、提交、发布或运行任意业务测试。

## 导入前

1. 从用户当前项目确认**实际项目根目录**与包位置，读取有效 AGENTS 及相关规则，检查用户已有改动。嵌套仓库不自动沿用外层根目录；不要把用户主目录、整个工作区集合或本包目录当目标。
2. 检查包来源与 ZIP 摘要，阅读 `manage.py` 的写入边界。SHA256 只能检查一致性，不证明来源可信。解析 `manifest.json`，确认载荷完整。
3. 确认 Python 3.9+ 可用；macOS 通常用 `python3`，Windows 可用 `py -3` 或已有 `python`。可使用宿主已提供的 Python 完整路径。缺少运行时则停止并说明，不下载技能、不修改 PATH、不自动安装软件。
4. 检查根目录有效 AGENTS 及其父级、子目录覆盖规则是否冲突。若已声明 `ai-harness-orchestrator` 或其他统一生命周期，先判断是否只是同源重复：同源入口已满足需求时不追加本包；确需替换入口时由用户决定，只改获得授权的项目入口，不改全局规则。同一命名空间已被其他内容占用时先停下核对，不能强制覆盖。脚本只做文件与标记检查，语义冲突由 Codex 审阅。

本包不要求全局配置变更；正常导入仅写：项目 `.agents/skills/hope-part3-*`、`.agents/hope-part3-coding-workflow/`、安装状态文件与根目录有效 AGENTS 的一个标记块。所有技能一次性交付：无需发现缺失后联网安装。

## 执行

以下命令从**解压后的包目录**运行，替换为真实项目路径。路径始终加引号。

macOS：

```sh
python3 manage.py install --project "/absolute/path/to/project"
python3 manage.py check --project "/absolute/path/to/project"
```

Windows PowerShell：

```powershell
py -3 .\manage.py install --project "C:\path to\project"
py -3 .\manage.py check --project "C:\path to\project"
```

脚本不会调用 Shell、Git、网络、Codex 或外部包管理器。完整校验后才写入；重复导入无变化。存在非空 `AGENTS.override.md` 时写入该文件，否则用 `AGENTS.md`；原内容按字节保留。安装状态记录版本、文件摘要和标记块边界，不采用覆盖整个 AGENTS 的方式。

导入后检查实际 diff 和 `check` 结果，在该项目中**新开一个 Codex 会话**，请求列出已识别的 `hope-part3-*` 技能，并用一个只读任务确认入口加载。若未识别，检查会话 cwd、项目技能发现能力、目录规则与宿主设置；必要时重启。脚本 PASS 不等于 Codex 已加载或模型行为已验收。新会话确认入口后即可正常提开发需求；需要显式调用时用 `$hope-part3-workflow`。

## 升级、降级与卸载

保存旧版可信包。升级：从新版包运行相同 `install` 命令。降级：从旧版包运行相同命令。已存在的管理文件须与记录一致；用户改过时停止，不自动删除修改。先将自定义内容移到项目自有规则或备份处、人工完成合并，再继续管理。`check` 检出缺失文件后，可从可信原包重新执行 `install` 离线补齐；不需要全局技能安装。卸载前也先恢复缺失文件，以便完整核对所有权。

卸载：从保留的包执行 `python3 manage.py uninstall --project "项目路径"`（Windows 将 `python3` 换为 `py -3`）。没有保留解压包时，也可从项目根目录运行：

```sh
python3 .agents/hope-part3-coding-workflow/manage.py uninstall --project "."
```

卸载仅删除摘要一致的自有文件及精确标记片段，保留 AGENTS 后续其他改动和用户新增文件；本包新建且没有其他内容的 AGENTS 会移除。可能保留空目录。不要手动删除整个 `.agents`。再次导入即可恢复包文件；需要回退版本时使用旧包，不用全局配置回滚。

## 中断恢复与权限边界

开始写入前生成项目内 `.agents/hope-part3-coding-workflow.transaction.json`，内含本次受影响文件的恢复副本。普通写入失败尝试自动还原；异常终止后运行同一脚本 `recover --project "项目路径"`。恢复前核对当前内容仍是事务前/事务后版本；出现并发编辑时拒绝恢复，保留日志供人工核对。事务日志可能包含项目原 AGENTS 内容，不应对外分享。强制杀进程或断电可能残留 `.hope-part3-tmp` 文件，此时先人工核对，不自动删除未知临时文件。

仅支持单个管理进程；导入、升级和恢复期间不要同时编辑受管文件。拒绝符号链接、Windows reparse point/junction、越界载荷路径以及不受管理的目标冲突；不提供绕过保护的 force 开关。文件内容可恢复，但不承诺断电级事务、完整 ACL/扩展属性或所有目录元数据的回滚。

真实安装烟测只在临时测试项目执行。要测试真实项目或修改任何用户级设置，先取得相应授权，记录具体文件的存在性、字节摘要及必要权限，测试后还原临时改动并复核；本包无需这些全局设置。当前用户正式要求的项目导入是持久改动，不应在验证后自动卸载。

## 官方约定

项目技能发现和 AGENTS 作用域依据 [Codex skills](https://learn.chatgpt.com/docs/build-skills) 与 [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)。本包不修改宿主的指令层级。父级全局约束和子目录规则仍可影响行为，若覆盖了本包入口，应解释冲突并请求项目所有者决定，不静默重写这些规则。
