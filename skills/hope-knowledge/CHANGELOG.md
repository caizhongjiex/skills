# 变更说明

## 0.3.0 - 2026-08-24

- 新增 HWS 文件名精确/模糊搜索编排；用户查找、打开或下载指定文件时固定执行 `search → catalog resolve → source download`，不再依赖 `ask` 命中。
- 新增 `retrieve` 正文问答与文件名搜索双通道处理，单通道失败时保留另一条结果，并保持正文证据与文件名候选分层。
- 保留 `catalog ask` 作为无法提取稳定文件名或路径关键词时的目录语义候选入口，避免用确定性搜索替代宽泛语义发现。
- 补充 `catalog_name` 证据、搜索完整性、候选歧义、受控解析和下载后的正文采信边界。
- 更新 HWS 能力探测、稳定错误处理和适配器升级回归检查，并修正当前版本查询入口为 `hws hnc --version`。
- 增加指定文件下载、模糊候选确认、`retrieve` 单链路失败和目录语义回退测试场景。

## 0.2.4 - 2026-08-16

- 将 HWS 明确为公司私有能力统一入口，`hnc` 仅作为当前 Nextcloud 命令组，不再作为独立适配器。
- 新增显式来源单路召回：私有来源只走 HWS，钉钉来源只走 DWS；无明确来源关键词时保持 DWS + HWS 双路召回。
- 明确读取《AI索引知识库》属于控制面动作，不计入业务召回；多源按本次实际选择并查询的已登记来源数量判断，不依赖索引标记。
- 私有文档下载受限或目录候选需要查阅时，自动生成权限申请草案，只有用户明确授权后才提交。

## 0.2.3 - 2026-08-06

- 保留 0.2.1 的 DWS/HNC 独立认证编排规则，继续避免两个适配器互相推断登录态或触发重复登录。
- 新增 macOS Codex 沙箱下的 DWS 可信认证验收规则：`.data.lock` 或 Keychain 权限错误不得判定为未登录。
- 禁止通过删除、修改、手工创建 `.data.lock`、改写 `DWS_CONFIG_DIR` 或默认设置 `DWS_DISABLE_KEYCHAIN=1` 规避 DWS 状态目录权限问题。

## 0.2.2 - 2026-07-26

- 将 HNC 的发布包说明更新为 `hws-cli`，保留 `hnc` 作为运行时兼容命令。
- 明确当前 `hws outline` 仅提供人工关键词候选检索，未登记为公司知识问答来源，Skill 不得自动调用。

## 0.2.1 - 2026-07-23

- 修正 DWS 与 HNC 的联合认证编排：分别依据各自状态判断，DWS 未登录不得推断 HNC 未登录。
- 将交互登录改为串行且登录后验收；只有确定为双路路由后才检查和登录 HNC，登录完成前不发起检索。
- 限制故障恢复：普通登录后只重试原请求一次，网络、权限、服务和能力错误不再触发重复登录；`hnc login --force` 仅响应用户明确的切换账号或强制重新认证请求。
- 增加目录候选受控解析边界：仅在运行时发现 `catalog resolve` 能力后，将精确候选路径交给 HNC 服务端按当前用户权限解析为可下载来源；下载权限仍不等于已读取正文。

## 0.2.0 - 2026-07-20

- 新增 `dws`、`hnc` 适配器维护入口：支持检查更新、更新、安装和状态检查等自然语言请求。
- 新增内置帮助说明，明确可用请求示例和两个适配器独立授权的边界。
- 更新检查只读取本机版本和固定 npm 仓库的最新版本，不修改环境。
- 实际升级改为“展示版本差异后确认精确版本”的两步流程；仅允许固定包名和固定 registry，禁止泛化 `npm update -g`、任意 registry 或自动登录。
- 升级后增加命令、能力和认证状态回归检查；不自动发布 `ai-index` 或 `hope-knowledge`。
- 将已验证的 HNC 运行时实现记录更新为 `0.5.1`，仍只用于诊断，不构成版本绑定。

## 0.1.0 - 2026-07-18

- 正式建立基于钉钉《AI索引知识库》的公开知识与私有知识双路召回能力。
- 保留 `dws` 作为钉钉公司内部公开知识入口，新增 `hnc` 作为 Nextcloud 公司私有知识适配器。
- 明确双路边界：通用 `dws` 正文知识路由默认追加 `hnc`；HopeSkills、研发组件库、UI 设计稿、内部导航等专用来源保持独立。
- 适配 `hnc-cli 0.5.0`，将私有知识流程更新为同轮 `hnc ask + catalog ask`，随后只对正文问答来源执行 `source read`。
- 增加 Provider 隔离校验：正文问答限定为 `files__default/document_vector`，目录问答限定为 `hope_catalog__catalog/catalog_vector`，禁止跨 Provider 混用或读取目录分片。
- 增加 Context Chat 向量回答、私有知识原文、目录候选的证据分级和权限说明；目录结果固定按 `originalAccess=unknown`、`exhaustive=false` 处理。
- 目录召回改由 Context Chat 的 Hope Catalog Provider 完成，不再下载超大目录文件或执行本地文件名匹配；目录分支失败时仍禁止表述为无候选或已完成两层召回。
- 更新 `hnc` 运行环境、登录和 Nextcloud 私有知识调用参考；兼容性改为能力探测与返回契约校验，CLI 版本号只用于诊断，不与 Skill 版本绑定。
- 明确 AI 索引与运行时适配器的职责边界：AI 索引维护业务路由、检索范围和权限，适配器维护当前命令与返回契约，避免 `hope-knowledge`、`hnc`、`dws` 被迫同步发版。
- 新增 DWS 与 HNC 的联合登录说明：在本机同一浏览器 Profile 中，先完成 DWS 的钉钉登录，再由 HNC 经 Keycloak 发起独立的 OIDC + PKCE 授权；可复用钉钉浏览器会话以避免再次扫码，但两端 Token 保持独立、严禁互传。明确设备流、无头环境、不同浏览器 Profile、会话过期或 IdP 同意策略变化时仍可能需要额外交互，以及两次无操作回调完成页的预期行为。

## 2026-07-05

### hope-knowledge Skill 更新

版本：`hope-knowledge 0.0.5`，本次 Skill 侧只调整运行逻辑边界，不复制 AI 索引内容。

- 明确 `hope-knowledge` 不再自行维护知识源清单、来源优先级、workspace 绑定、业务路由或检索命令优先级。
- 明确上述流程信息全部以钉钉《AI索引知识库》已发布内容为准。
- 保留 Skill 的职责范围：触发公司知识问题、读取 AI 索引入口、检查 `dws` 运行环境、执行证据采信纪律、处理权限受限和已登记适配器的通用调用。

## 0.0.4 - 2026-07-02

基于当前待打包变更和近期 `git log` 汇总：

- 补充本技能基本使用说明入口，支持“这个技能怎么用”等使用类问题。
- 强化证据规则，区分检索召回、正文证据、结构化接口、搜索片段和元数据。
- 补充数量统计和分类汇总流程，要求 `aisearch` 命中后逐个候选读取正文或在线表格数据，再去重、分类和计数。
- 明确 `dws doc read` 使用 `--content-format markdown` 读取正文。
- 补充钉钉在线电子表格 `axls` 的读取路径：先 `dws sheet list` 获取 `sheetId`，再 `dws sheet range read` 采信表格数据。
- 补充文档读取受限时的回答口径，避免把文件名、目录或搜索命中误当作完整正文。
- 更新索引契约说明，强调运行时只通过钉钉《AI索引知识库》进入索引。

近期提交参考：

- `84dc826`: docs: document ai-index maintenance rules
- `ac4cbfa`: feat(skill): update hope-knowledge adapter rules
- `2ff35fe`: feat(ai-index): add versioned HopeSkills routing
- `0b791eb`: feat: init

## 0.0.3 - 2026-07-01

基于近期日常 `git log` 汇总：

- `84dc826`: docs: document ai-index maintenance rules
- `ac4cbfa`: feat(skill): update hope-knowledge adapter rules
- `2ff35fe`: feat(ai-index): add versioned HopeSkills routing
- `0b791eb`: feat: init

## 说明

- 本文件用于随 Skill 发布包提供版本说明。
- 每次发布 Skill 前，根据日常 `git log` 汇总新增版本记录。
- 版本号必须与 `VERSION` 文件和打包命令中的 `--version` 一致。
