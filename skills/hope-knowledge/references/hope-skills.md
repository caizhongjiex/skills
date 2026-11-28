# HopeSkills Adapter

Use this reference only for questions about the internal skill repository, available skills, skill descriptions, versions, repositories, tags, or downloads.

## Entry

- Name: `HopeSkills`
- UI: `http://192.168.10.116:13100/`
- AI index entry: `http://192.168.10.116:13100/llms.txt`
- Structured API docs: `http://192.168.10.116:13100/api/docs.json`

## Query Rules

1. Confirm the HopeSkills entry through the AI index route or internal resource navigation.
2. Read `llms.txt` first. Treat it as the service-owned AI index for supported endpoints and installation flow.
3. If endpoint details are needed, read `/api/docs.json` instead of guessing request or response shapes.
4. Search skills with the endpoint recommended by `llms.txt`, currently `/api/search?q={keyword}&limit=10`.
5. Read skill details with `/api/skills/{name}` before answering version, description, tags, changelog, or `skillMd` questions.
6. Use `/api/skills/download/{name}` only when the user asks to download or install a skill.
7. Summarize only returned fields. Do not infer missing versions, descriptions, authors, repositories, changelogs, or install instructions.
8. If the service is unavailable or returns no match, state that no matching skill was found or the repository is temporarily unavailable.

## Response Fields

For each relevant skill, return the useful subset of:

- `name`
- `description`
- `repository`
- `tags`
- `latestVersion`
- `versionCount`
- `totalDownloads`
- `createdAt`

Prefer a short table for multiple matches. For one match, give the name, latest version, repository, tags, and concise description.

## Installation

When asked to install a skill:

1. Request `/api/skills/download/{name}`.
2. Read the returned `downloadUrl`.
3. Join it with `http://192.168.10.116:13100`.
4. Download the zip and install it according to the target AI tool's skill installation rules.
