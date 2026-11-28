# HWS Runtime

HWS 是公司私有能力的统一适配器入口。当前 Nextcloud 私有知识通过 `hws hnc` 命令组提供；`hnc` 不是与 HWS 并列的适配器。只有显式私有来源或无来源关键词的默认 `DWS + HWS` 双路召回才检查 HWS，专用 `llms`、`api`、`index` 路由不自动调用 HWS。

## 运行契约

- npm 包：`hws-cli`
- 适配器命令：`hws`
- 当前 Nextcloud 命令组：`hws hnc`
- Agent 输出：始终使用 `--machine-readable --format json`

兼容性按能力判断，不按版本号设门槛。当前私有知识分支需要：

- 机器可读身份状态；
- 普通文件正文问答；
- 确定性的文件名和相对路径精确/模糊搜索；
- 正文问答与文件名搜索的独立双路召回；
- 目录语义候选问答；
- 原文分页读取；
- 目录候选受控解析与文件下载；
- 有效权限查询、访问申请和申请状态查询；
- 可区分正文向量、目录向量、原文和权限状态的稳定返回语义。

优先使用未来的机器可读能力接口；尚未提供时，用无副作用的帮助命令探测当前命令面，再校验真实 JSON 返回：

```powershell
hws hnc --machine-readable --format json ask --help
hws hnc --machine-readable --format json search --help
hws hnc --machine-readable --format json retrieve --help
hws hnc --machine-readable --format json catalog ask --help
hws hnc --machine-readable --format json catalog resolve --help
hws hnc --machine-readable --format json source read --help
hws hnc --machine-readable --format json source download --help
hws hnc --machine-readable --format json access permissions --help
hws hnc --machine-readable --format json access request --help
```

缺少某项能力或返回契约无法验证时，只停止受影响的 HWS 分支，保留其它分支已核验的证据。不要因为版本变化拒绝 HWS，也不要维护版本上限。

## 可用性与登录态

Windows PowerShell：

```powershell
Get-Command hws -ErrorAction SilentlyContinue
hws hnc --version
hws hnc --machine-readable --format json status
```

跨平台 shell：

```bash
command -v hws
hws hnc --version
hws hnc --machine-readable --format json status
```

要求退出码成功、`success=true`、`body.authenticated=true` 且 `actorUserId` 非空。

HWS 登录态属于当前操作系统用户与服务器地址，不属于 Codex 项目目录或任务。改变工作目录不应创建新登录。不得在项目配置、任务环境变量或命令中设置 `HNC_CONFIG_DIR` 或 `HNC_OIDC_TOKEN_SET`；这类覆盖会读取另一份身份状态并造成重复登录。

当前 HWS 的 Nextcloud profile 绑定服务器地址。默认服务器状态成功、显式 `--server` 状态失败时，应先报告服务器地址不一致，不能直接判断用户未登录。

## 安装与登录

Node.js 20 或更高版本和 npm 可用时，安装固定包：

```powershell
npm install -g hws-cli --registry http://192.168.10.116:8081/
```

本机桌面环境中的普通登录：

```powershell
hws hnc login
```

只有用户明确要求切换账号或重新认证时才使用 `hws hnc login --force`。普通登录后必须再次运行状态命令验收，再重试原请求一次。网络超时、服务故障、能力缺失、Provider 越界或来源权限错误都不代表需要重新登录。

不得把 Access Token、Refresh Token 或 `HNC_OIDC_TOKEN_SET` 写入 Skill、日志、回答或仓库。不得猜测密码、App Password、提取浏览器 Token 或抓取网页登录内容。

## 与 DWS 协调

读取钉钉《AI索引知识库》是控制面动作，不计入 DWS 业务召回。双路调用时：

1. 按 `dws-runtime.md` 完成 DWS 可信认证验收并读取 AI 索引。macOS Codex 沙箱内的 `.data.lock` 或 Keychain 权限错误不得判定为未登录。
2. 用户显式指定钉钉来源时，不检查或登录 HWS；用户显式指定私有来源或没有明确来源关键词时，检查 HWS 状态。
3. HWS 未登录时只执行一次普通登录并复查状态。
4. 登录阶段保持串行；状态都通过后，DWS 与 HWS 业务召回可以并行。

DWS 与 HWS 只可能复用同一浏览器中的钉钉登录会话，各自仍持有独立、与客户端绑定的 Token。不得复制、导出、导入、注入或交换双方 Token。

## 稳定失败处理

- `HNC_LOGIN_REQUIRED`：若本轮尚未登录，执行一次普通登录、验收状态后重试私有分支一次；否则报告 HWS 分支不可用。
- `HNC_SOURCE_NOT_FOUND`：来源不存在或当前用户不可见，无法区分具体原因。
- `HNC_SOURCE_DOWNLOAD_FORBIDDEN`：Nextcloud 明确拒绝当前用户下载；转入 `access-request.md` 自动构建申请草案。
- `HNC_SEARCH_QUERY_INVALID`、`HNC_SEARCH_MODE_INVALID` 或 `HNC_SEARCH_LIMIT_INVALID`：修正本次文件名查询参数，不重试登录。
- `HNC_CATALOG_SEARCH_FORBIDDEN`：当前用户没有目录发现权限；停止文件名搜索，不能据此判断具体原文件权限。
- `HNC_CATALOG_INDEX_UNAVAILABLE`：尚无成功生成的文件名搜索目录；报告搜索层未完成，不改用猜测的路径或 ID。
- `HNC_SEARCH_FAILED`：文件名搜索未完成；保留独立成功的正文或其它知识源证据。
- `HNC_RETRIEVE_FAILED`：正文问答和文件名搜索均失败；如果只失败一条链路，命令整体仍可成功，必须按 `warnings` 保留另一条结果。
- `HNC_CATALOG_SOURCE_NOT_FOUND`：目录候选不存在或当前用户不可见，无法区分具体原因；精确候选可查询是否可申请，但不能断言已拒绝访问。
- `HNC_CATALOG_ASK_FAILED` 或 `catalogEvidenceAvailable=false`：目录候选层未完成，保留独立成功的正文问答和原文证据。
- `HNC_PROVIDER_SCOPE_VIOLATION`：停止越界分支，不合并或读取越界来源。
- `HNC_CATALOG_SOURCE_NOT_READABLE`：目录 Provider 来源只是索引分片，不能作为原文读取或下载。
- 超时或服务故障：报告 HWS 分支未完成，保留其它分支已核验证据。

HWS 失败时不得改用裸 WebDAV、管理员账号、猜测的 HTTP 接口、数据库或原始向量索引。
