# 适配器维护与帮助

本页只处理 `dws` 和 `hws` 的本机运行时维护，不参与公司知识检索，不读取 AI 索引，也不发布 `ai-index` 或 `hope-knowledge`。用户说“检查/安装/更新 hnc”时，将其视为 HWS 当前 `hnc` 命令组的兼容问法，实际维护对象仍是 `hws-cli`。

## 内置帮助

当用户询问“hope-knowledge 怎么用”“帮助”“适配器更新帮助”时，说明以下入口：

- `检查 dws 更新`：只检查本机与 npm 最新版本，不修改环境。
- `检查 hws 更新` 或 `检查 hnc 更新`：检查同一个 `hws-cli` 包，不修改环境。
- `更新 dws` 或 `更新 hws/hnc`：先执行检查并报告版本差异；必须在用户再次确认目标版本后才安装。
- `安装 dws` 或 `安装 hws/hnc`：仅在命令缺失时使用，安装前说明将写入全局 npm 环境并请求确认。
- `检查 dws/hws/hnc 状态`：检查命令、版本、能力和登录状态，不修改环境。

帮助应明确：`dws` 与 `hws` 独立授权，更新不自动登录、不转移 Token；更新 CLI 不会自动发布或更新 `hope-knowledge`、`ai-index`。

## 固定信任来源

只允许检查和安装下列固定包与仓库；不得接受用户输入的包名、registry、npm 参数或脚本作为维护指令。

| 适配器 | npm 包 | registry |
| --- | --- | --- |
| `dws` | `dingtalk-workspace-cli` | `https://registry.npmmirror.com` |
| `hws`（含当前 `hnc` 命令组） | `hws-cli` | `http://192.168.10.116:8081/` |

不得使用 `npm update -g`、`--force`、任意版本范围、任意 registry 或清理/卸载命令。

## 检查更新

检查操作只读，不安装、不登录、不修改 npm 配置。

1. 确认 `node --version` 和 `npm --version` 可用；任一缺失时说明无法检查。
2. 读取当前版本：`dws` 使用 `dws version --format json`；`hws` 当前使用 `hws hnc --version`。命令不存在时标注“未安装”，不把检查操作变成安装操作。
3. 使用对应固定 registry 执行 `npm view <固定包名> version --registry <固定 registry>` 查询最新版本。
4. 仅按语义版本比较当前版本和最新版本，输出“当前版本、最新版本、检查结果、未执行安装”。不能仅因版本不同而断言运行时不兼容。

如果 registry 不可访问或返回的版本无法解析，报告检查未完成，不猜测最新版本，也不尝试替代下载源。

## 更新与确认

“更新 dws/hws/hnc”首先只执行上述检查。若发现可用更新，必须给出明确的目标版本和影响提示，例如：

```text
检测到 hws-cli 可从 0.3.0 更新至 0.3.1。
更新将写入本机全局 npm 环境；不会自动重新登录或发布其它组件。
如需继续，请回复：确认更新 hws 到 0.3.1。
```

只有用户在版本差异已展示后，明确确认“确认更新 <适配器> 到 <目标版本>”，才执行精确安装：

```powershell
npm install -g dingtalk-workspace-cli@<已确认版本> --registry=https://registry.npmmirror.com
npm install -g hws-cli@<已确认版本> --registry=http://192.168.10.116:8081/
```

确认时应再次查询 registry，确保确认版本仍是该固定包的最新可用版本；若版本已变化，重新展示差异并重新请求确认。安装失败时报告错误，不自动重试、降级、卸载或回滚。

## 安装缺失命令

用户明确要求“安装 dws/hws/hnc”时，先确认 `hws` 命令确实缺失并说明目标包、固定 registry 以及全局安装影响，再请求确认。确认后执行与更新相同的精确安装方式，并回读已安装版本。

## 更新后的回归检查

安装成功后，必须检查目标适配器；认证失效时只报告，不自动触发登录：

- `dws`：执行 `dws version --format json`、`dws schema --format json`、`dws auth status --format json`。
- `hws`：执行 `hws hnc --version`、`hws hnc --machine-readable --format json status`，并探测 `ask --help`、`search --help`、`retrieve --help`、`catalog ask --help`、`catalog resolve --help`、`source read --help`、`source download --help`、`access permissions --help` 和 `access request --help`；随后按实际返回校验所需机器可读能力。

最终报告应包含安装版本、能力检查结果、认证状态和未完成项；不得将版本号作为运行许可或版本上限。
