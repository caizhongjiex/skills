# HWS 访问申请编排

私有文档无法下载、目录候选需要申请查阅、用户要求申请权限或查询申请状态时使用本流程。当前通过 HWS 的 `hnc` 命令组执行。

## 安全边界

- 自动构建申请草案属于只读编排；提交申请属于写操作。
- 用户只要求查询、读取或下载时，自动生成草案并等待确认，不自动提交。
- 只有用户本轮明确要求“无权限时自动申请”等同义指令，且目标、权限、理由均已确定时，才可不再二次确认直接提交。
- 不得代替用户审批、冒充审批人、提升为管理员、创建公开分享或把待审批状态说成已经获得权限。
- 审批通过前不得重试下载；不存在或不可见无法区分时，不得改写成明确权限拒绝。

## 1. 确定目标和失败类型

每次只使用一种目标定位：

| 已有证据 | 目标定位 | 说明 |
|---|---|---|
| 普通来源 ID `files__default: <fileId>` | `--source-id` | 来源已可识别。 |
| 当前用户文件根目录下的精确相对路径 | `--user-path` | 目标来自当前用户可见路径。 |
| 本轮目录语义召回返回、且位于受控申请根目录下的精确路径 | `--catalog-path` | 目标可能对申请人完全不可见，不表示已经枚举目录。 |

失败状态必须保守解释：

- `HNC_SOURCE_DOWNLOAD_FORBIDDEN`：Nextcloud 明确拒绝下载，可以生成下载或同步权限申请草案。
- `HNC_SOURCE_NOT_FOUND`：来源不存在或当前账号不可见，无法区分。
- `HNC_CATALOG_SOURCE_NOT_FOUND`：候选不存在或当前账号不可见，无法区分。
- 只有目录候选时，`originalAccess=unknown`；它是申请线索，不是权限拒绝证据。

`--catalog-path` 只能使用本轮召回或可信 ai-index 条目返回的精确路径。不得猜测、跨根目录归一化或根据标题重建路径。

## 2. 查询申请能力

先探测 HWS 当前能力，再查询服务端提供的选项和目标权限：

```powershell
hws hnc --machine-readable --format json access options
hws hnc --machine-readable --format json access permissions <唯一目标定位>
```

以权限响应为准判断当前有效权限、可申请权限、下载/同步支持和有效期上限。不得申请超出用户任务所需的权限：

- 阅读文档只申请 `read`。
- 已可阅读但需要下载时只申请下载/同步能力，不追加更新、创建、删除或分享权限。
- 同时需要阅读和下载，且服务端均允许申请时，才同时申请二者。

## 3. 自动构建申请草案

草案必须包含：

- 文档标题和精确来源 ID 或相对路径；
- 已观察状态：明确拒绝下载、来源不存在或不可见且无法区分、目录候选权限未知；
- 申请范围：阅读、下载与同步或二者；
- 与用户当前工作目的直接相关的申请理由；
- 申请有效期，未指定时写“按审批规则默认有效期”；
- 下一步：等待确认、准备提交或因规则/目标不可申请而受阻。

统一话术：

```text
已定位到“[文档名称]”。当前状态：[明确拒绝下载/来源不存在或当前账号不可见，无法区分/目录候选原文权限未知]。

访问申请草案：
- 目标：[sourceId/userPath/catalogPath]
- 申请权限：[阅读/read；下载与同步/downloadSync]
- 申请理由：[与当前任务直接相关的理由]
- 有效期：[日期/按审批规则默认有效期]

[请确认是否提交该申请。/你已明确授权无权限时申请，准备提交。]
```

不得编造业务理由。用户没有提供足够工作目的时，保留其它草案内容并询问一句简短理由。

## 4. 授权后提交

获得授权后，根据权限响应和实际需要选择一种申请形式：

```powershell
hws hnc --machine-readable --format json access request <唯一目标定位> --permissions read --reason "<申请理由>"
hws hnc --machine-readable --format json access request <唯一目标定位> --download-sync --reason "<申请理由>"
hws hnc --machine-readable --format json access request <唯一目标定位> --permissions read --download-sync --reason "<申请理由>" --expires-at "<日期或 ISO8601>"
```

报告机器结果中的申请 ID、状态、权限范围、目标和有效期。`pending` 只表示已进入审批，不表示已经获得权限。

稳定结果处理：

- `HNC_ACCESS_TARGET_NOT_REQUESTABLE`：目标不存在、超出受控根目录或不可申请；不得猜测路径重试。
- `HNC_ACCESS_RULE_NOT_FOUND`：没有启用的审批规则覆盖目标，提示管理员配置规则。
- `HNC_ACCESS_PERMISSION_INVALID` 或 `HNC_ACCESS_PERMISSION_NOT_ALLOWED`：只按服务端允许且任务必需的权限修正草案，不得扩大权限。
- `HNC_ACCESS_EXPIRY_INVALID`：按服务端上限缩短或移除有效期，展示修正后的草案再提交。
- `HNC_ACCESS_ALREADY_GRANTED`：刷新有效权限后重试原读取或下载操作一次。
- `HNC_ACCESS_DUPLICATE_REQUEST`：查询并报告已有待审批申请，不重复提交。

## 5. 审批后再重试

使用申请 ID 查询：

```powershell
hws hnc --machine-readable --format json access show --id <requestId>
```

只有返回明确证明申请已批准，且有效权限包含所需操作时，才重试目录解析、原文读取或下载。申请待审批、被拒绝或已取消时，报告状态并停止。
