---
title: Antigravity CLI (agy) and Gemini
topic: agentic-ai-local-dev-setup
chapter: "05"
last_verified: 2026-12-21
status: current
---

# Antigravity CLI (`agy`) and Gemini

`agy` is Google's Antigravity command-line agent. It is how Gemini is reached on this machine: there is no separate `gemini` program, and `~/.gemini/` holds Antigravity's data. In the [`ai` router](../04-orchestration/01-ai-router.md) it is first for `vision` and `long`, because it reads images, and by the model list also audio and video, and takes very large inputs.

Nothing about `agy` is tracked in this repository. Sanitized copies of its config are regenerated into [`inventory/configs.md`](../inventory/configs.md).

## Install

| Copy | Location | Version |
|---|---|---|
| User install, first on the `PATH` | `~/.local/bin/agy` | 1.6.1 |
| pacman package `antigravity-cli` | `/usr/bin/agy` | 1.6.1 |

The user copy reported 1.5.32 at 13:40 on 2026-12-21 and 1.6.1 at 13:58, so it appears to update itself. Topgrade's built-in Antigravity steps (`antigravity`, `antigravity_cli`, `antigravity_ide`) are switched off in [`topgrade.toml`](../../01-system/topgrade/topgrade.toml). Sign in with `agy login`; `agy logout` clears it.

## Folders under `~/.gemini/`

| Path | Holds |
|---|---|
| `settings.json` | Only `{"mcpServers": {}}`; the live MCP list is in `config/mcp_config.json` |
| `config/config.json` | Plugins and user settings (see below) |
| `config/mcp_config.json` | The six MCP servers |
| `config/skills/` | 68 skills |
| `config/plugins/`, `config/projects/`, `config/sidecars/` | Plugin files, per-project state, helper processes |
| `skills/` | Empty |
| `antigravity/` | Conversations, summaries database, `brain/`, `builtin/` (20 built-in skills), caches, logs, daemon state |
| `antigravity-cli/`, `antigravity-ide/` | Separate state for the command line and the editor |

## Models

`agy models` on 2026-12-21 returned 23 entries. Pass the left-hand id to `--model`.

| Family | Ids | Notes |
|---|---|---|
| Gemini Neon | `gemini-4-neon-low`, `-medium`, `-high`, `-xhigh` | The router uses low, medium and high |
| Gemini Carbon | `gemini-4-carbon-low`, `-medium`, `-high` | Not used by the router |
| Gemini Helium | `gemini-helium-low`, `-medium`, `-high`, `-xhigh` | Not used |
| Gemini Hydrogen | `gemini-4-hydrogen-low`, `-medium`, `-high`, `-xhigh` | Not used |
| Orchestrators | `gemini-pro-orchestrator-neon`, `gemini-pro-orchestrator` | Not used |
| Claude | `claude-opus-5-5-low`, `-medium`, `-high`; `claude-sonnet-5-5-low`, `-medium`, `-high` | Claude models served through Antigravity; not used by the router |

The router checks its model ids against this list in `ai doctor`.

## Settings that decide how freely it acts

From `config/config.json`, `userSettings`:

| Key | Value |
|---|---|
| `permissionPreset` | `AGENT_PERMISSION_PRESET_TURBO` |
| `autoExecutionPolicy` | `CASCADE_COMMANDS_AUTO_EXECUTION_EAGER` |
| `browserJsExecutionPolicy` | `BROWSER_JS_EXECUTION_POLICY_TURBO` |
| `artifactReviewMode` | `ARTIFACT_REVIEW_MODE_TURBO` |
| `enableTerminalSandbox` | `false` |
| `nonWorkspaceFileAccessPolicy` | `AGENT_SETTING_POLICY_ALLOW` |

Read together, this is the most permissive profile of the five agents: commands run eagerly, there is no terminal sandbox, and files outside the workspace are reachable. The router counters it for its own calls by passing `--mode plan` for read-only roles. See [Security](../06-operations/03-security.md).

## Running it without the interface

Print mode (`agy -p`) was run live on 2026-12-21 and exited 0, for a text question and for an image question. These are the forms `ai` builds:

```sh
agy -p "explain this error" --model gemini-4-neon-medium --mode plan
agy -p "what colour is in /path/shot.png" --model gemini-4-neon-medium --mode plan
```

| Flag | Meaning |
|---|---|
| `-p`, `--print` | One prompt, non-interactive |
| `--model` | A model id from `agy models` |
| `--mode` | `plan` (read-only), `accept-edits` or `auto`; the router uses `plan` for read and `accept-edits` for write |
| `--effort` | `none`, `low`, `medium`, `high`, `xhigh` or `max` |
| `--output-format` | `text`, `json` or `stream-json` |
| `--json-schema` | Enforce structured output |
| `--input-format stream-json` | Read NDJSON messages from standard input |
| `--print-timeout` | Time limit for print mode; 0 waits |
| `--add-dir` | Add a directory to the workspace |
| `--settings` | JSON of `settings.json` keys for this session only |
| `-c`, `--continue`; `-r`, `--conversation` | Resume the last or a named conversation |
| `--hub`, `--hub-port` | Serve a web UI instead of the terminal UI; port 0 means 4400 |
| `--sandbox` | Run with terminal restrictions |
| `--dangerously-skip-permissions` | Auto-approve everything; not used |

Subcommands seen in `agy --help` include `models`, `login`, `logout`, `install`, `agents`, `agentview`, `conversations`, `changelog` and `acp` (an Agent Client Protocol server over standard input and output).

Image input was verified with a generated red square (answer: `Red`). PDF, audio and video are not verified through `agy`.

## MCP servers and plugin

| Server | Starts with |
|---|---|
| `notebooks`, `visualization`, `data-agent-kit` | `node` on a proxy bundle inside the `googlecloudtools.datacloud` Antigravity IDE extension |
| `playwright` | `npx @playwright/mcp@latest` |
| `chrome-devtools` | `npx chrome-devtools-mcp@1.11.0 --autoConnect` |
| `context7` | `https://mcp.context7.com/mcp` |

The installed plugin is `data-agent-kit-plugin` 1.1.0 from `antigravity-plugins-official`.

## Skills

88 skills: 68 in `config/skills/` (a mix of Google Cloud and data skills and general ones such as `algorithmic-art`, `brand-guidelines`, `canvas-design`, `built-in-browser` and `chrome-browser`) and 20 built in. The list is in [`inventory/skills.md`](../inventory/skills.md).

## Role in the router

| Role | Position and model |
|---|---|
| `vision` | First, `gemini-4-neon-medium` |
| `long` | First, `gemini-4-neon-medium` |
| `plan` | Second, `gemini-4-neon-high` |
| `review` | Third, `gemini-4-neon-high` |
| `code` | Third, `gemini-4-neon-medium`, `--mode accept-edits` |
| `quick` | Third, `gemini-4-neon-low` |
