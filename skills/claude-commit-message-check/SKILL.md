---
name: claude-commit-message-check
description: Validate a Claude-authored git commit or amend message before running git commit, especially when a bug/story ID is involved and the exact fix:[claude] ... bug~123 format matters.
argument-hint: "[candidate-message]"
disable-model-invocation: true
allowed-tools:
  - Read
  - Bash
---

# Claude Commit Message Check

Mirror of `codex-commit-message-check` (Codex 侧对应物)，两边规范完全同构，仅标签不同。

## When to use

Use this before any Claude-authored:
1. `git commit`
2. `git commit --amend`

Especially use it when:
1. the user supplied a bug ID or story ID,
2. the message was drafted from natural-language user wording,
3. the repo has a history of commit-message format regressions.

Do not use this for:
1. commits created by the user without Claude involvement,
2. non-git tasks.

## Inputs / context to gather

1. The exact candidate commit message in full.
2. Whether the task maps to a bug ID, a story ID, or an explicitly confirmed no-ID case.
3. The relevant rules in `/Users/xiaoshi/.claude/memories/global-coding-guidelines.md` ("Git Commit Message Rules").

## Procedure

1. Write the full candidate commit message before running any git commit command.
2. Check that the message starts with `类型:[claude]`（类型后紧跟冒号，`[claude]` 紧跟冒号，如 `fix:[claude] 中文说明`）。
3. If the change is a bug fix, confirm the shape is `fix:[claude] <中文修复描述> bug~{bug号}`.
4. If the change is a story/requirement, confirm the shape is `feat:[claude] <需求简述> story~{需求号}` unless another approved type is more accurate.
5. Check that any `bug~...` or `story~...` appears only at the very end, exactly once.
6. If the mapping is missing or ambiguous, stop and ask before committing.
7. Only after the candidate passes all checks should `git commit` or `git commit --amend` run.

## Efficiency plan

1. Treat the written candidate message as a mandatory checkpoint; that catches most regressions before any side effect.
2. Reuse the default commit-type patterns from `global-coding-guidelines.md` instead of inventing new shapes.
3. Stop immediately if `[claude]` or the trailing identifier is missing; do not wait until after the commit.

## Pitfalls and fixes

- Symptom: a message starts with something like `BUG 95626 ...`.
  Likely cause: the user's bug number was copied as a prefix instead of a suffix.
  Fix: convert it to `fix:[claude] <中文修复描述> bug~95626`.

- Symptom: the commit is created and only then someone notices `[claude]` or the suffix is missing.
  Likely cause: validation happened after the side effect.
  Fix: never run the commit until the written candidate has been checked against the rules.

- Symptom: the agent assumes a bug/story suffix is unnecessary.
  Likely cause: identifier mapping was never explicitly confirmed.
  Fix: stop and ask unless the user already confirmed the no-ID case.

- Symptom: message uses `[claude] fix: ...` or `fix: [claude] ...`.
  Likely cause: tag position drifted from the required `类型:[claude]` shape.
  Fix: rewrite as `fix:[claude] 中文说明`; the tag must sit immediately after the type and colon.

## Verification checklist

1. The exact candidate message is written out before commit.
2. The message begins with `类型:[claude]`.
3. The identifier suffix, if required, is present exactly once at the end.
4. The final shape matches the relevant rule in `global-coding-guidelines.md`.
