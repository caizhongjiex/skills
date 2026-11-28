# Nextcloud Private Knowledge Adapter

Use this adapter for the HWS private branch when the user explicitly selects HWS/Nextcloud/private knowledge or when a query without explicit source keywords uses the default `DWS + HWS` dual recall. Reading the AI index through DWS is a routing-control prerequisite, not a DingTalk business-content branch. Read `hws-runtime.md` first when availability, required capabilities or login is uncertain.

Use the server locator declared by the AI index. Global flags must appear before the command. All Agent calls must include `--machine-readable --format json`.

## Retrieval Flow

### 1. Check identity

```powershell
hws hnc --machine-readable --format json status
```

Require a successful exit code, `success=true`, `body.authenticated=true` and a non-empty `actorUserId`.

### 2. Choose the retrieval command from the user's intent

#### 2a. Find, open or download a named file

When the user gives a file name, relative path, project number, version, or asks to find/open/download a specific file, run deterministic name search first:

```powershell
hws hnc --machine-readable --format json search --query "<用户原话中的文件名、路径或稳定关键词>" --mode auto --limit 20
```

Do not wait for `ask` to return the target. `auto` first compares the complete name and name without extension, then falls back to fuzzy matching. Use only terms present in the user's request; do not invent a likely customer, project number, version, or extension.

Accept search results only when they carry `evidenceType=catalog_name`, `originalRead=false` and `originalAccess=unknown`. Preserve each original `name`, `relativePath`, `matchType` and `score`. `exact_name` and `exact_stem` identify exact name matches; `fuzzy` is a deterministic keyword match, not a content similarity score. Respect `truncated` and `exhaustive` from this response instead of describing every search as non-exhaustive.

A single unambiguous exact match may proceed to `catalog resolve`. If several candidates remain or the fuzzy result is ambiguous, show the candidates and ask the user to select one before downloading. A successful name match does not prove that the file still exists, that the current user can download it, or that its content has been read.

#### 2b. Ask about content and find the related file

When the user needs a content answer and has also supplied useful file-name or path terms, run the two independent channels together:

```powershell
hws hnc --machine-readable --format json retrieve --prompt "<完整自然语言问题>" --search-query "<从原话提取的文件名、路径或稳定关键词>" --mode auto --limit 20
```

Read `body.ask` and `body.search` separately. `body.successfulChannels` identifies the successful channels and `body.warnings` explains a failed channel. Keep the successful channel when the other fails; only `HNC_RETRIEVE_FAILED` means that both failed. Never present a `body.search.body.matches[]` name result as content evidence.

#### 2c. Broad semantic discovery without stable name terms

When the request is only broad semantic discovery such as “有没有某类资料” and no stable file-name or path term can be extracted, run the original question through the document and catalog semantic branches in the same round:

```powershell
hws hnc --machine-readable --format json ask --prompt "<原始问题>" --wait
hws hnc --machine-readable --format json catalog ask --prompt "<原始问题>" --limit 20
```

`catalog ask` schedules a separate Context Chat task. It does not download catalog files or perform deterministic filename matching. `--limit` only instructs the model about the maximum number of candidates to return; it is not a catalog count. Treat its answer as semantically related directory candidates, not as an exhaustive list or exact count.

Verify Provider isolation for the semantic branches before using either result:

- The document branch must return `provider=files__default`, `evidenceType=document_vector` and `originalRead=false`.
- The catalog branch must return `provider=hope_catalog__catalog`, `evidenceType=catalog_vector`, `originalRead=false`, `originalAccess=unknown` and `exhaustive=false`.
- If a branch returns evidence from the other Provider or reports `HNC_PROVIDER_SCOPE_VIOLATION`, stop that branch and do not merge its evidence.

If catalog semantic retrieval fails, times out, or returns `catalogEvidenceAvailable=false`, mark that branch as incomplete. Do not silently claim that no related catalog entries exist. Continue using independently verified `ask`, `search` or `source read` evidence.

### 3. Read answer sources

For each relevant source from an independent `ask` result or `retrieve.body.ask.body.sources[]` whose `provider` is `files__default`, whose `evidenceType` is `document_vector`, and whose ID has the form `files__default: <fileId>`:

```powershell
hws hnc --machine-readable --format json source read --id "<sources[].id>"
```

When `range.nextCursor` is not empty, continue with the returned cursor until `range.complete=true`:

```powershell
hws hnc --machine-readable --format json source read --id "<sources[].id>" --cursor <nextCursor> --max-chars 60000
```

Only matching document sources from the `ask` channel are valid direct inputs for `source read`. Search matches and sources from `hope_catalog__catalog` are not candidate original IDs. `source read` or `source download` against catalog shards must fail with `HNC_CATALOG_SOURCE_NOT_READABLE`. Never synthesize `files__default: <id>` from a folder ID, file name or relative path.

### 3a. 将文件名或目录候选受控解析为下载来源

只有运行时能力发现确认 HWS 当前 `hnc` 命令组具备目录受控解析能力时，才可将 `search` 返回的原始 `relativePath`，或兼容的 `catalog ask` 精确相对路径提交给服务端：

```powershell
hws hnc --machine-readable --format json catalog resolve --path "<候选的精确相对路径>"
```

这是文件名或目录候选转换为普通文件来源的唯一允许路径。HNC 服务端负责定位受配置约束的目录项、解析权威 Nextcloud file ID，并按当前用户再次校验 ACL；Agent 不得推导 ID。只接受 `sources[]` 中 `provider=files__default`、规范 `files__default: <fileId>`、`evidenceType=catalog_resolution`、`originalRead=false` 与 `originalAccess=granted` 的结果。该 ID 可以交给 `source download` 下载任意 MIME 文件。

`catalog_resolution` 只证明当前用户可以下载，不是正文或向量正文证据，不得据此推断内容。`HNC_CATALOG_SOURCE_NOT_FOUND` 故意不区分候选不存在和用户无下载权限。命令不可用、失败或未返回可接受来源时，按原始结果继续保留为 `catalog_name` 或 `catalog_vector`，并保持 `originalAccess=unknown`；不得伪造 ID 或 URL。

### 4. Handle binary sources

If `source read` returns `unsupported`, retain the Context Chat answer and original `sources[].url`, keep it as `document_vector` and `originalRead=false`, and state that the complete original file was not read.

For a strong factual question, download and parse the original only when the runtime has an appropriate parser and the file is necessary to verify the answer:

```powershell
hws hnc --machine-readable --format json source download --id "<sources[].id>" --output "<safe-local-path>"
```

Do not add `--force` unless overwriting that exact local target was explicitly approved. Downloading does not by itself prove that the file was parsed; record the actual parsing result separately.

### 5. Hand off permission-limited downloads

When `source download` returns `HNC_SOURCE_DOWNLOAD_FORBIDDEN`, or when the user asks to request access to an exact source or path, read `access-request.md`. If only `HNC_SOURCE_NOT_FOUND` or `HNC_CATALOG_SOURCE_NOT_FOUND` is available, preserve the ambiguity: query requestability when an exact target from this retrieval round exists, but do not claim that access was denied.

Automatically construct the access-request draft when the HWS access capability is available. Do not automatically submit it merely because the user asked to query or download a document. Submission requires explicit authorization in the current request and a valid target, permission set and reason.

## Evidence Levels

| Result | Evidence label | What it proves |
|---|---|---|
| `source read` with `originalRead=true` and complete range | 私有知识原文 | The current user read the returned text. |
| Downloaded and successfully parsed original file | 私有原文件正文 | The current user downloaded and the runtime parsed that file. |
| `ask` answer or source with `files__default/document_vector` | Context Chat 向量回答 | The answer came from the current user's authorized document Provider, but the complete original was not read. |
| `search` match with `catalog_name`, `originalAccess=unknown` | 文件名/路径候选 | Deterministic name or path matching found a candidate; existence, original access and content still require resolution or reading. |
| `catalog ask` with `hope_catalog__catalog/catalog_vector`, `originalAccess=unknown`, `exhaustive=false` | 目录语义候选 | Context Chat semantically recalled a related catalog name or path; original access/content and the complete candidate set remain unknown. |

Provider isolation narrows retrieval scope; it does not bypass the current user's permissions.

## Response Composition

Return results in this order:

1. Direct conclusion supported by readable or otherwise traceable evidence.
2. `已读取/可采信信息`: original text, parsed originals and clearly labeled Context Chat vector answers.
3. `文件名/路径候选`: deterministic `search` matches not yet resolved or read. Report whether the response was truncated or exhaustive.
4. `相关但原文权限未知的目录语义候选`: semantically recalled catalog names and relative paths that were not matched to successfully read originals. State that the list is not exhaustive.
5. Source records with source name, file or catalog entry, ID or URL/path, evidence type and limitation.

Use this wording for catalog-only candidates:

```text
目录语义检索还召回了以下可能相关的资料，但本次结果不是完整清单，当前只有名称或相对路径，原文访问权限未知，不能据此确认正文内容或相关资料总数。如需核验，可按精确目录路径查询可申请范围并生成申请草案：[候选名称/路径]。
```

Do not call catalog-only entries “无权访问” unless a separate command explicitly proved denial. Do not infer contents from names or paths.

## Dual-route Merging

- Apply this section to queries without explicit source keywords, which use the default `DWS + HWS` dual recall. Explicit HWS/private-source queries do not start a DWS business-content branch.
- Keep DWS and HWS failures independent. A failed private branch does not invalidate readable DingTalk evidence, and a failed DingTalk source does not invalidate readable private evidence.
- Deduplicate only when source identity is reliable. Similar titles alone do not prove that two results are the same document.
- Prefer complete original text, online spreadsheet data, parsed original files and structured details over snippets or vector answers.
- If public and private sources conflict, compare source version and update time. If the conflict remains, present both sources and say that the fact cannot be confirmed.
- Dedicated `llms`, `api` and `index` routes remain exclusive and do not automatically add HWS.
