# dws Runtime

This skill depends on the `dws` command-line entry.

## Command Boundary

- `dws`: the only command to execute for DingTalk workspace operations.
- Compatibility is capability-based. The version is diagnostic information and must not be used as an exact or upper-bound gate.

## Check Availability

Windows PowerShell:

```powershell
Get-Command dws -ErrorAction SilentlyContinue
dws version --format json
dws schema --format json
dws auth status --format json
```

Cross-platform shell:

```bash
command -v dws
dws version --format json
dws schema --format json
dws auth status --format json
```

Prefer `dws schema --format json` to discover available products. For each operation selected by the published AI index, inspect its current tool schema with `dws schema --cli-path "<command path>" --format json` before assuming flags or fields that may have changed.

Schema discovery can be incomplete for lazily discovered or plugin-provided services. If a required path is absent from the schema listing, probe the exact command with its non-mutating `--help` form before declaring the capability missing, then validate the real command's JSON response. If the capability still cannot be established, stop only the affected DingTalk route and report the missing operation; do not reject DWS merely because its version number changed.

## Codex macOS Sandbox Authentication

In the Codex App on macOS, a `workspace-write` sandbox can make the default DWS state directory `~/.dws` readable but not writable. DWS authentication status needs read-write access to `~/.dws/.data.lock` and may also need macOS Keychain access. A sandboxed status check can therefore report `authenticated=false` even when the user's normal DWS session is still valid.

Treat `authenticated=false` as reliable only after DWS can access its default state directory and Keychain normally:

1. When running inside a Codex macOS sandbox, request permission for `dws` to run outside the sandbox before the first DWS authentication acceptance check. Prefer a persistent command permission scoped to `["dws"]` when the host supports it.
2. After permission is granted, run:

```bash
dws profile list --format json
dws auth status --format json
```

3. If a sandboxed command reports `.data.lock: operation not permitted`, `acquiring file lock`, or `opening lock file`, classify the result as `DWS_LOCAL_STATE_PERMISSION_DENIED`. Do not classify it as unauthenticated.
4. If `dws auth status --format json` returns `authenticated=false` before the out-of-sandbox acceptance check has succeeded, treat the result as indeterminate and do not start login. First repeat `dws profile list --format json` and `dws auth status --format json` with normal state-directory and Keychain access.
5. Start one official login flow only when an out-of-sandbox status check succeeds without local file or Keychain permission errors and explicitly returns unauthenticated.
6. Never skip, delete, edit, chmod, or manually create `~/.dws/.data.lock`; it protects concurrent token refresh and profile updates.
7. Do not set `DWS_CONFIG_DIR` or `DWS_DISABLE_KEYCHAIN=1` to work around `.data.lock` write permission. `DWS_DISABLE_KEYCHAIN=1` is allowed only when the user explicitly accepts the file-DEK security tradeoff for a separate reason.

If the environment cannot grant out-of-sandbox execution, stop the DingTalk route and explain that DWS authentication could not be trusted because the local state directory or Keychain was inaccessible.

## Install If Missing

If `dws` is not found, install the npm package when Node.js/npm is available:

```powershell
npm install -g dingtalk-workspace-cli --registry=https://registry.npmmirror.com
```

Then verify capabilities and authentication:

```powershell
dws version --format json
dws schema --format json
dws auth status --format json
```

If npm is unavailable, stop and tell the user that Node.js/npm or another approved installation channel is required. Do not invent an alternative binary, package name, or download URL.

## Login

Use interactive login on a local desktop:

```powershell
dws auth login
```

Use device login for headless or remote environments:

```powershell
dws auth login --device
```

Do not attempt phone/password, raw token guessing, curl, browser scraping, or direct HTTP API access.

## Authentication Coordination

Treat DWS as the only DingTalk authentication entry and keep it independent from HWS:

1. Run `dws auth status --format json` before DingTalk retrieval, applying the macOS sandbox authentication rule above when relevant.
2. Run one `dws auth login` only when the trusted status result explicitly shows unauthenticated; wait for the interactive flow to finish.
3. Run `dws auth status --format json` again before retrieval. If it still fails, stop the DingTalk route and report the observed result.

Do not infer HWS status from a DWS failure or login. Do not start a second DWS login, HWS login, or DingTalk retrieval while DWS login is in progress. Network, permission, capability, service, local state-directory, and Keychain failures are not evidence that DWS needs another login.
