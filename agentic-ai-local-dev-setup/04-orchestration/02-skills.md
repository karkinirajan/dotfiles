---
title: Skills
topic: agentic-ai-local-dev-setup
chapter: "10"
last_verified: 2026-12-21
status: current
---

# Skills

A skill is a folder with a `SKILL.md` file. The file starts with a header holding a `name` and a `description`, then the instructions. An agent reads only the descriptions at the start and loads the full text when a task matches one, so a long skill costs nothing until it is needed.

```markdown
---
name: my-skill
description: One or two sentences saying when to use it, so the agent can decide.
---

# My skill

The instructions, rules and examples. Longer reference material goes in a
`references/` folder beside this file and is read only when needed.
```

## Where each agent keeps them

Counts come from [`snapshot.py`](../scripts/snapshot.py) on 2026-12-21, following links and ignoring `references/` folders. The full lists, with descriptions, are in [`inventory/skills.md`](../inventory/skills.md).

| Agent | Count | Location | Tracked here |
|---|---|---|---|
| Claude Code | 54 | `~/.claude/skills`, a link to [`05-ai/claude-code/skills/`](../../05-ai/claude-code/skills) | Yes |
| Codex | 31 | `~/.codex/skills/`; seven under `.system/`, the rest named for Cloudflare products | No |
| `agy` | 88 | `~/.gemini/config/skills/` (68), `~/.gemini/antigravity/builtin/` (20), `~/.gemini/skills/` (0) | No |
| Hermes | 100 | `~/.hermes/skills/`, in category folders; 28 in `claude-code-imports`, 24 in `codex-imports` | No |
| OpenClaw | 0 | None of its own; it uses bundled skills | No |

## Shared store

`~/.agents/skills/` holds four skills: `find-skills`, `humanizer`, `supabase` and `supabase-postgres-best-practices`. `find-skills` and `humanizer` are symlinked into both Claude Code's and Hermes' skill folders, so one copy serves both.

## The Claude Code set

These live in the repository and are grouped here by purpose.

| Purpose | Skills |
|---|---|
| Backend frameworks | `fastapi-architecture`, `django-drf-architecture`, `flask-architecture`, `pydantic-v2-patterns`, `sqlalchemy-patterns` |
| Databases | `postgres-self-hosted-tuning`, `mysql-patterns`, `mongodb-schema-design`, `redis-patterns`, `database-migration-discipline`, `supabase`, `supabase-postgres-best-practices` |
| Security and auth | `cors-csrf-defense`, `jwt-session-management`, `oauth-flow-implementation`, `secrets-management-patterns` |
| Infrastructure | `docker-multi-stage-optimization`, `nginx-reverse-proxy-patterns` |
| Frontend | `frontend-master`, `frontend-audit`, `frontend-development-standards`, `visual-qa` |
| Process | `discover`, `shipcheck`, `modernize-repo`, `token-efficient-workflow` |
| Writing and tools | `humanizer`, `find-skills` |

`discover` and `shipcheck` are also slash commands (`/discover`, `/shipcheck`). `synced/` holds skills that arrive with synced plugins. Plugins add more skills at run time (for example `superpowers`, `frontend-design` and the Vercel and Cloudflare sets); those are not files in the repository.

## Add a skill

| Agent | Steps |
|---|---|
| Claude Code | Create `05-ai/claude-code/skills/NAME/SKILL.md` in the repository. The link makes it live at once. `python3 tools/check_configs.py` confirms nothing else broke |
| Codex, `agy`, Hermes | Put a folder with a `SKILL.md` into that agent's skill folder, matching the existing entries. Nothing tracks it, so the next machine will not have it |
| All agents | Put it in `~/.agents/skills/NAME/` and symlink it into each agent's folder, as `find-skills` and `humanizer` are |

Topgrade has a `skills` step that updates installed skills. A skill is code and instructions that run with the agent's access: read one before installing it.

## Project instruction files

These are different from skills: files an agent reads from the project root.

| File | Read by | In this repository |
|---|---|---|
| `CLAUDE.md` | Claude Code | The global one is tracked at `05-ai/claude-code/CLAUDE.md` |
| `AGENTS.md` | Codex and other agents that follow the convention | None at the root since 2026-12-22 |
| `GEMINI.md` | `agy` / Gemini | None at the root since 2026-12-22 |

Until 2026-12-22 those two and `opencode.json` only told agents to use `graft`, a program that was not installed. They were removed.
