---
title: Claude Code
topic: agentic-ai-local-dev-setup
chapter: "03"
last_verified: 2026-12-21
status: current
---

# Claude Code

Claude Code is the main driver on this machine. Its configuration is tracked in [`05-ai/claude-code/`](../../05-ai/claude-code/README.md) and linked into `~/.claude/`, so editing either side edits one file.

## Install

| Copy | Location | Version |
|---|---|---|
| Native install, first on the `PATH` | `~/.local/bin/claude`, versions under `~/.local/share/claude/versions/` | 2.1.353 |
| pacman package `claude-code` | `/usr/bin/claude` | 2.1.353 |

Both exist; `ai doctor` warns about the pair. `claude update` only prints "Updates are disabled by your administrator", so Topgrade's `claude_code` step is switched off in [`topgrade.toml`](../../01-system/topgrade/topgrade.toml) and the plugins still update through its Claude Code plugins step. `claude doctor` checks the installation.

## Files

| Repository path | Live path | Holds |
|---|---|---|
| [`05-ai/claude-code/CLAUDE.md`](../../05-ai/claude-code/CLAUDE.md) | `~/.claude/CLAUDE.md` | Global instructions loaded in every session |
| [`05-ai/claude-code/settings.json`](../../05-ai/claude-code/settings.json) | `~/.claude/settings.json` | Permissions, plugins, behaviour toggles |
| [`05-ai/claude-code/agents/`](../../05-ai/claude-code/agents) | `~/.claude/agents` | 11 subagents |
| [`05-ai/claude-code/commands/`](../../05-ai/claude-code/commands) | `~/.claude/commands` | `/discover`, `/shipcheck` |
| [`05-ai/claude-code/skills/`](../../05-ai/claude-code/skills) | `~/.claude/skills` | Skills, loaded on demand |

The sign-in and session history are managed by Claude Code and are not tracked.

## What `CLAUDE.md` tells every session

- A permanent git rule: no AI attribution of any kind in any commit, and remote git commands (`push`, `pull`, `fetch`) are handed to the owner as text, never run.
- The owner's engineering profile and the architecture rules: reuse existing abstractions, follow the project's own conventions, and never reach the database from the frontend.
- When to run `/discover` (entering an unfamiliar repository) and `/shipcheck` (before calling work done).
- Which specialised subagents exist, and that security review and exploration are already covered by plugins.
- That other agents are reached through `ai`, and that `--role code` must not be used on a repository the current session is editing.
- A structured status format for handoffs, and standing rules such as never running `sudo`, never inventing numbers, and never lowering a quality gate silently.

## `settings.json` key map

| Key | Value or meaning on 2026-12-21 |
|---|---|
| `permissions.defaultMode` | `auto` |
| `permissions.deny` | 17 rules: `sudo`; `git push`, `pull`, `fetch`, `remote` and `config --global` (each also with `-C` and `-c` forms); reading `./.env`, `./.env.*` and `~/.claude/.credentials.json` |
| `permissions.allow` | One rule: `Bash(node dist/cli.js:*)` |
| `enabledPlugins` | 17 enabled, 220 listed as disabled; see below |
| `env` | `TOKEN_QUOTA_DAILY` set to `999999999999`. A synced plugin's quota hooks read it, and at that value the limit never binds |
| `effortLevel` | `medium`; `modelSettings` overrides it per model: Sonnet 5.5 `xhigh`, Opus 5.5 `medium` |
| `sandbox` | `enabled: false`, `allowUnsandboxedCommands: true` |
| `hooks` | Empty: no hooks are defined in this file. Plugins bring their own, for example the synced quota plugin |
| `statusLine` | A command that runs a script from a synced plugin |
| `voice` | `enabled: true`, `mode: hold` (hold to talk) |
| `autoMode` | Text describing the environment (organization, cloud providers, repository visibility) for the automatic permission check |
| `worktree` | `baseRef: head` |
| Toggles | `outputStyle` Concise, `tui` fullscreen, `theme`, `editorMode`, `verbose`, `autoCompactEnabled`, `switchModelsOnFlag`, `enableWorkflows`, `remoteControlAtStartup`, `crossSessionInbound` and a few notification switches |

The full deny list is printed in [`inventory/claude-plugins-agents.md`](../inventory/claude-plugins-agents.md).

## Plugins

17 are enabled, all from `claude-plugins-official`. The GitHub plugin was switched off on 2026-12-21 because its MCP server failed at every start with "Authorization header is badly formatted"; `gh` covers GitHub.

| Group | Plugins |
|---|---|
| Workflow | `superpowers`, `feature-dev`, `code-review`, `code-simplifier`, `commit-commands`, `pr-review-toolkit`, `claude-md-management`, `claude-code-setup`, `security-guidance` |
| Language servers | `typescript-lsp`, `pyright-lsp` |
| Docs and browser | `context7`, `playwright`, `chrome-devtools-mcp` |
| Frontend and deploy | `frontend-design`, `vercel` |
| Session notes | `remember` |

Manage plugins with `claude plugin list`, `install`, `enable` and `disable`.

## Subagents

Eleven live in `05-ai/claude-code/agents/`. Each description starts with "Use for" so Claude Code can pick one by the task.

| Lane | Subagents |
|---|---|
| Backend and data | `backend-engineer`, `database-engineer`, `data-ml-engineer` |
| AI features | `ai-agent-engineer` |
| Frontend | `frontend-engineer`, `frontend-engineer-kit`, `frontend-auditor`, `frontend-verifier` |
| Quality and release | `qa-engineer`, `release-engineer` |
| Whole-repository work | `repo-modernizer` |

Sessions on this machine also list `delegate:runner`, `delegate:mechanic`, `delegate:builder-lite`, `delegate:builder` and `delegate:reviewer`. That is the `delegate` plugin, which sends work to a cost tier: Haiku for scripted commands, Sonnet for mechanical and small changes, Opus for design-heavy changes and read-only review. It is not in this repository's `enabledPlugins`, so it comes from another settings layer.

## Skills

53 skills are reachable from `~/.claude/skills` (counted by the snapshot, following links). Skills load only when a task matches their description, which keeps the context small. The list, with descriptions, is in [`inventory/skills.md`](../inventory/skills.md); the mechanics are in [Skills](../04-orchestration/02-skills.md).

## Running it without the interface

The `--model haiku --permission-mode plan` form was run live on 2026-12-21 and exited 0. The other two are valid forms from `claude --help`; `--add-dir` is what `ai` passes for an attached file.

```sh
claude -p "summarise this repo in three lines"
claude -p --model haiku --permission-mode plan "what does this function do"
claude -p --model sonnet --add-dir ../other-repo "compare the two config loaders"
```

`claude --help` also lists `--effort`, `--fallback-model`, `--agent`, `--bare`, `--bg` (background session, then `claude agents` and `claude attach`), `--cloud`, `--continue` and `--resume`. Those were not run here.

## Local models

A branch of work wires a local Ollama model into Claude Code as a second endpoint, without touching plain `claude`. It is unfinished and Ollama is no longer installed. See [`05-ai/ollama/claude-code-bench/`](../../05-ai/ollama/claude-code-bench/README.md) and [Local models](../03-models/02-local-models.md).

## Maintaining it

- Edit the repository file, not the live one, though the link makes them the same.
- After changing `settings.json`, run `python3 tools/check_configs.py` to confirm it still parses.
- Plugin and skill updates arrive through Topgrade. See [Update and maintain](../06-operations/02-update-and-maintain.md).
