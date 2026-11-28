# DingTalk Adapter

Use this adapter for DingTalk knowledge bases and enterprise documents. Only `dws` is the command-line entry for retrieval commands.

All commands must include `--format json`.

Before Retrieval:

```powershell
dws auth status --format json
```

The status must be trusted according to `dws-runtime.md`. On macOS Codex sandboxes, a status result affected by `.data.lock` or Keychain permission errors is indeterminate and must not trigger login, reset, `DWS_CONFIG_DIR` changes, or DingTalk retrieval.

If unauthenticated, run:

```powershell
dws auth login
# or, for headless/remote shells:
dws auth login --device
```

Wait for the selected login flow to finish, then run `dws auth status --format json` again. Only continue when that status confirms authentication. Do not issue DingTalk retrieval commands, a second DWS login, or any HWS login while the DWS login flow is in progress. A DWS authentication failure does not indicate anything about HWS authentication.

For the default `DWS + HWS` dual recall on a local desktop, complete `dws auth login` first, then follow the coordinated HWS login procedure in `hws-runtime.md`. DWS and HWS use independent client credentials; do not export, import, pass, or reuse a DWS token for HWS or Nextcloud.

Discovery:

```powershell
dws wiki space list --format json
dws wiki space search --query "AI索引知识库" --format json
```

List documents in a knowledge base:

```powershell
dws doc list --workspace <workspaceId> --format json
```

Search known workspace:

```powershell
dws doc search --query "<query>" --workspace-ids <workspaceId> --format json
```

Semantic enterprise search:

```powershell
dws aisearch enterprise --queries "<query>" --types document --format json
```

Read a DingTalk document when supported:

```powershell
dws doc read --node <nodeId> --content-format markdown --format json
```

Inspect a candidate node before reading when the file type matters:

```powershell
dws doc info --node <nodeId> --format json
```

Read DingTalk online spreadsheets (`contentType=ALIDOC`, `extension=axls`):

```powershell
dws sheet list --node <nodeId> --format json
dws sheet range read --node <nodeId> --sheet-id <sheetId> --format json
```

PDF and binary files may not be readable through `doc read`; use enterprise search snippets or document metadata when direct reading is unavailable, and say so in the answer. DingTalk online spreadsheets (`axls`) are not body-readable with `doc read`; use `dws sheet list` and `dws sheet range read`.

## Evidence Rules

- Command selection is defined by the published AI index route. This adapter lists available `dws` operations; it does not choose source priority or retrieval priority.
- If the AI index provides a bounded source, workspace, folder, node, `llms.txt`, or structured API, use that bounded method first.
- Do not use global `dws aisearch enterprise` to override a bounded AI-index route. Global enterprise search is only auxiliary recall when the AI index explicitly allows it or when the index has no bounded retrieval method.
- Treat `dws aisearch enterprise` and `dws doc search` as recall only. They find candidates; they do not by themselves prove that full body text was read.
- Search result `snippet` fields are not full body text. Do not use snippets alone to answer count, classification, coverage, or summary questions.
- For factual answers, inspect the selected candidate with `dws doc info --node <nodeId> --format json` when the file type is uncertain.
- If the candidate is an online spreadsheet (`contentType=ALIDOC`, `extension=axls`), use `dws sheet list` to get the real `sheetId`, then `dws sheet range read` before using table contents as evidence. Do not invent `sheetId` values.
- For non-spreadsheet candidates, try `dws doc read --node <nodeId> --content-format markdown --format json` before using it as body evidence.
- If `doc read` returns body text, mark the evidence type as `正文`.
- If `sheet range read` returns table values, mark the evidence type as `在线表格数据`.
- If only search snippets, titles, file names, directories, or metadata are available, mark the evidence type as `搜索片段` or `元数据` and state that the full body was not read.
- For Word, PDF, Excel, Office files, images, attachments, or other binary nodes, do not assume full body readability. Search may find them, but body reading must be verified by the actual `doc read` result.
- Uploaded `xlsx`, `xls`, `xlsm`, or `csv` files are not `axls`; do not use `dws sheet range read` for those nodes.
- For “多少篇 / 多少个 / 有哪些 / 多少种 / 最新版本 / 分类 / 汇总” questions, deduplicate candidates by `nodeId`, inspect each relevant candidate with `doc info`, then read body text or spreadsheet values before counting. Keep unreadable candidates separate as unconfirmed; do not count them as confirmed items.

Never use curl, raw HTTP APIs, browser scraping, guessed endpoints, or broad web search for DingTalk company knowledge.
