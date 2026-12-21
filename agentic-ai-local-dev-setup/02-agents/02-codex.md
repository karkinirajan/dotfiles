---
title: Codex
topic: agentic-ai-local-dev-setup
chapter: "04"
last_verified: 2026-12-21
status: current
---

# Codex

Codex is OpenAI's coding agent. Here it is the first choice for `code` tasks in the [`ai` router](../04-orchestration/01-ai-router.md) and a second opinion for reviews. Its configuration is not tracked in this repository, because `~/.codex/config.toml` holds a list of trusted project paths and a token. A sanitized copy is regenerated into [`inventory/configs.md`](../inventory/configs.md).

## Install

| Copy | Location | Version |
|---|---|---|
| Standalone install, first on the `PATH` | `~/.local/bin/codex`, releases under `~/.codex/packages/standalone/releases/` | 0.179.0 |
| pacman package `openai-codex` | `/usr/lib/openai-codex/bin/codex` | 0.179.0 |

`codex update` updates the standalone copy, and Topgrade runs it. `codex doctor` diagnoses the installation, config, sign-in and runtime.

## Files in `~/.codex/`

| Path | Holds |
|---|---|
| `config.toml` | Model, effort, MCP servers, plugins, per-tool approvals, trusted projects |
| `skills/` | 31 skills; seven under `.system/`, the rest named for Cloudflare products |
| `rules/default.rules` | A 48-line rules file; its contents were not read for this chapter |
| `plugins/cache/` | `openai-curated` and `openai-curated-remote` plugin caches |

The sign-in is managed by Codex (`codex login`, `codex logout`).

## What `config.toml` sets

| Setting | Value on 2026-12-22 |
|---|---|
| `model` | `gpt-6.2-sol`, for everyday work. `ai` asks for `gpt-6.3-astra` on harder roles |
| `model_reasoning_effort` | Not set, so each model uses its default: `low` for Sol and Astra. Raise it for one run with `-c model_reasoning_effort=high` |
| MCP servers | `cloudflare` (`https://mcp.cloudflare.com/mcp`), `vercel` (`https://mcp.vercel.com`), `mailspring` (`http://127.0.0.1:2587/mcp`) |
| Mailspring tools | `list_accounts`, `get_identity`, `search_mail`, `get_thread`, `reply_to_thread`, all set to `approve` |
| Plugin | `vercel@openai-curated`, enabled |
| GitHub app tools | `create_tree` and `create_commit` set to `approve` |
| Trusted projects | 8 entries (paths omitted from the inventory) |
| `[notice.model_migrations]` | Records the move from `gpt-6.2-astra` to `gpt-6.3-astra`; neither is the default now |

One item needs the owner:

- The Mailspring entry stores its token in plain text in `http_headers`. Codex accepts `bearer_token_env_var` for an HTTP MCP server, which keeps the value out of the file. Not changed.

## Running it without the interface

`codex exec` is the non-interactive mode. The prompt must come before `-i`, which takes a list of files and otherwise swallows the prompt. The first and third forms were run live on 2026-12-21. The second is the form `ai` builds for `code` tasks and was only exercised against stand-in programs, because the live run would have edited a repository.

```sh
codex exec --skip-git-repo-check -s read-only "explain what this repo does"
codex exec --skip-git-repo-check -m gpt-6.2-sol -s workspace-write "fix the failing test in tools/tests"
codex exec --skip-git-repo-check -s read-only "what colour is this" -i shot.png
```

| Flag | Meaning |
|---|---|
| `-m`, `--model` | Model for this run |
| `-s`, `--sandbox` | `read-only` or `workspace-write` (the router uses these two) |
| `-i`, `--image FILE...` | Attach images; goes after the prompt |
| `-C`, `--cd DIR` | Working directory |
| `--add-dir DIR` | Extra writable directory |
| `-c key=value` | Override a config value for one run |
| `-p`, `--profile` | Use a named config profile |
| `--oss`, `--local-provider` | Use a local open-source provider; listed in `--help`, not tried here |
| `--worktree`, `--cloud`, `--subagents` | Listed in `--help`, not tried here |

`--dangerously-bypass-approvals-and-sandbox` and `--approve-for-me` exist and are not used.

Other subcommands seen in `codex --help`: `review` (non-interactive code review), `resume`, `fork`, `agents`, `mcp` (manage MCP servers), `plugin`, `sandbox`, `features`, `doctor`, `login`, `logout`, `update`.

## Skills

The 31 skills are mostly Cloudflare product guides, for example `workers-best-practices`, `durable-objects`, `wrangler`, `agents-sdk`, `turnstile-spin` and `web-perf`. They load when a task names that product. Hermes has a `codex-imports` folder of 24 skills under `~/.hermes/skills/`. See [Skills](../04-orchestration/02-skills.md).

## Role in the router

| Role | Position |
|---|---|
| `code` | First, with `-s workspace-write` |
| `plan` | Third, read-only |
| `review` | Second, read-only, as an independent opinion from another model family |
| `vision` | Third, read-only; image input verified with a generated red square |
