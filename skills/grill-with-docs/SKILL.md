---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
disable-model-invocation: true
---

Run a `grilling` session, using the `domain-modeling` skill.

Maintain durable outputs under `docs/agents/`: domain language in `CONTEXT.md` (or `CONTEXT-MAP.md` plus `contexts/` for a multi-context repo) and qualifying decisions in `adr/`. Create the directory and files lazily as terms and decisions are actually resolved; do not use them as a scratch transcript.
