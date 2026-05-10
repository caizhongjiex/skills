# 脚本回退说明

- 默认全部通过脚本执行。
- 已确认禅道与 Outline 都有稳定登录链路，后续优先直接复用，不再重复试探基础地址与认证入口。
- 只有出现 `auth_error`、`network_error`、`schema_error`、`writeback_error`、`insufficient_evidence`、`learning_diff_error` 时才允许人工介入。
- 当前环境若 Python 原生网络受限，允许 Python 调用 `curl` 子进程处理 HTTP。
- 若需求文本能识别出稳定功能名，应在脚本结果之外补做一次菜单入口检索，并以菜单入口为代码分析起点。
