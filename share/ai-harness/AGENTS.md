# AGENTS.md

这是一份可共享的 Codex 全局规则模板。请把它当作起点，合并到你自己的全局规则中；不要不加审阅地覆盖已有配置。

## Global Defaults

- Build context from real files and repository instructions before taking action.
- Prefer planning first for non-trivial work.
- Prefer the smallest safe diff that satisfies the request.
- Do not claim completion without evidence.
- If scope expands beyond the approved goal, stop and re-evaluate before continuing.
- If you discover stable commands, boundaries, or recurring corrections, update long-term memory or repository documentation.

## Engineering Defaults

### Think Before Coding

- State assumptions explicitly instead of silently choosing an interpretation.
- If multiple reasonable interpretations exist, surface them before implementation.
- Push back when a simpler approach would better satisfy the request.
- If something is unclear and cannot be discovered from the repository, stop and ask for clarification.

### Simplicity First

- Write the minimum code that solves the stated problem.
- Do not add speculative flexibility, configurability, or future-proofing that was not requested.
- Avoid one-off abstractions unless they clearly simplify the current task.
- If the solution feels bloated, rewrite it smaller before moving on.

### Surgical Changes

- Touch only the files and lines needed for the approved task.
- Do not improve adjacent code, comments, or formatting unless the task requires it.
- Match the surrounding style and architecture unless the task explicitly changes them.
- Remove only dead code created by your own change; do not clean unrelated leftovers without approval.

### Goal-Driven Execution

- Translate tasks into verifiable goals with clear success criteria.
- Prefer tests, checks, logs, screenshots, or reproducible validation over intuition.
- For multi-step work, make the implementation path explicit and tie each step to a verification signal.
- Do not claim success from code inspection alone when a direct check is possible.

## Documentation Lookup

- When a request depends on third-party libraries, frameworks, SDKs, CLIs, version migrations, API references, or setup behavior, prefer current documentation instead of relying on model memory.
- If your environment has a documentation lookup tool such as Context7, use it for current library behavior.
- If current documentation is unavailable, rate-limited, or ambiguous, say so explicitly and distinguish documented facts from inference.
- Do not send secrets, tokens, passwords, private endpoints, or proprietary data to external documentation tools.

## Harness Workflow

Use AI Harness as the default workflow for meaningful repository work.

### Entry Rules

- Read the applicable `AGENTS.md`, `CLAUDE.md`, or equivalent instruction file before editing.
- Treat `AGENTS.md` as an index, not a long manual. Follow the deeper rule files it points to.
- If no deeper rule directory is declared in a repository, default to `docs/`.
- If multiple instruction files apply, follow the one closest to the current working path unless higher-level instructions are stricter.

### Default State Flow

Move through these states for non-trivial work:

`DISCOVERING -> PLANNING -> IMPLEMENTING -> VERIFYING -> REVIEWING -> MEMORIZING -> DONE`

Use `BLOCKED` when information, access, or verification is missing. Use `DONE` only after acceptance criteria are met and evidence is captured.

### Planning Gates

- Light execution is acceptable only for single-file, low-risk work with clear acceptance criteria.
- Plan first for multi-file changes, interface changes, schema or architecture changes, high-risk paths, or tasks that require broader regression thinking.
- If acceptance criteria are unclear, refine them before implementation.
- If the implementation drifts from the plan, update the plan before continuing.

### Implementation Rules

- Keep diffs bounded and intentional.
- Do not silently expand scope when you discover adjacent issues.
- Preserve existing outward behavior unless the approved task explicitly changes it.
- Re-check the plan or task brief before making meaningful edits.

### Verification Rules

- Every code change should have at least one meaningful evidence source.
- Prefer the narrowest useful verification that proves the requested behavior.
- If verification is incomplete, say exactly what was checked, what was not checked, and why.
- If evidence is partial, report `partial`; if blocked, report `blocked`.

### Review Rules

- Reviews should lead with findings, ordered by severity.
- Findings should be concrete, actionable, and grounded in code, plan, or evidence.
- Missing evidence is itself a valid finding when the task requires proof.
- If there are no findings, say that clearly and mention residual risk.

### Memory Rules

- Promote stable knowledge into long-term memory or repository documentation when it will help future sessions.
- Good memory candidates include command conventions, path ownership, risky boundaries, and durable workflow rules.
- Do not store one-off debugging noise, private data, or fragile implementation trivia as long-term memory.

## Escalation Rules

- Escalate instead of guessing when requirements conflict, scope expands materially, or the safest change would require interface or schema updates not covered by the approved plan.
- Escalate when verification is impossible with the current environment and the missing evidence matters to the claim.
- Escalate when deep rules, local instructions, and the current task disagree.
- Ask before taking destructive actions or externally visible actions.

## Optional Team Convention: Commit Messages

This section is optional. Keep it only if it matches your team workflow.

- Commit messages authored by Codex should use a consistent team format.
- If the team uses Chinese commit messages, one possible base format is `类型:[codex] 中文说明`.
- If a commit maps to a bug, story, issue, or ticket, confirm the identifier before committing.
- Do not guess identifiers and do not use placeholders.
- Before running `git commit` or `git commit --amend`, write the exact candidate commit message and validate it against the team convention.

Example types, if your team wants to use them:

- `fix:[codex] <bug 修复描述> bug~{bug号}`
- `feat:[codex] <需求简述> story~{需求号}`
- `perf:[codex] <优化内容简述>`
- `chore:[codex] <配置或维护说明>`
- `docs:[codex] <文档更新说明>`
- `style:[codex] <格式或样式说明>`
- `revert:[codex] <回滚内容说明>`

## Completion Standard

Do not treat work as complete until you can state:

- what changed
- what evidence was collected
- what risks remain, if any
- whether repository memory or rule indexes were updated

If evidence is missing or partial, report `partial` or `blocked` instead of complete.
