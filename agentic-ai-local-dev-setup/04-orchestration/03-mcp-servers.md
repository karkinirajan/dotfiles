---
title: MCP servers
topic: agentic-ai-local-dev-setup
chapter: "11"
last_verified: 2026-12-21
status: current
---

# MCP servers

An MCP server gives an agent tools: mail, a browser, documentation lookup, a cloud account. Each agent keeps its own list, so a server must be added to each one that should have it. The live table is regenerated into [`inventory/mcp-servers.md`](../inventory/mcp-servers.md); only hosts are shown, never headers or tokens.

## Per agent

| Agent | Where configured | Servers |
|---|---|---|
| Claude Code | Each enabled plugin brings its own; servers you add yourself are kept in `~/.claude.json` (not read for this chapter) | From plugins: `context7`, `playwright`, `chrome-devtools-mcp`, `vercel`. A `mailspring-mcp` server and many account-level connectors also appear in sessions; their definitions are not in this repository |
| Codex | `~/.codex/config.toml`, `[mcp_servers.*]` | `cloudflare` (`https://mcp.cloudflare.com/mcp`), `vercel` (`https://mcp.vercel.com`), `mailspring` (`http://127.0.0.1:2587/mcp`) |
| `agy` | `~/.gemini/config/mcp_config.json` | `notebooks`, `visualization`, `data-agent-kit` (Antigravity IDE Data Cloud extension), `playwright`, `chrome-devtools`, `context7` |
| Hermes | `mcp_servers` in `~/.hermes/config.yaml` | `mailspring-mcp`, `mailspring` (both `http://127.0.0.1:2587`), `cloudflare`, `vercel` |
| OpenClaw | `openclaw.json` | None set in the seed |
| This repository | `.mcp.json` at the repository root (git-ignored, so it exists on this machine only) | Empty |

Claude Code's own list is the one to check in a session with `/mcp`. The GitHub plugin's server was switched off on 2026-12-21.

## The Mailspring server

Mailspring runs a local MCP server on `127.0.0.1:2587`. It exposes mail, calendar and draft tools (listing accounts and threads, searching, drafting, replying, sending, moving, labelling and calendar events).

| Agent | State |
|---|---|
| Codex | Connected with a token stored in plain text in `config.toml`; five tools are set to `approve`: `list_accounts`, `get_identity`, `search_mail`, `get_thread`, `reply_to_thread` |
| Hermes | Two entries, both answering HTTP 401 because they send no token. Left that way on purpose |
| Claude Code | Present in sessions as `mailspring-mcp` |

Giving Hermes a token would let a bot that answers on Telegram and WhatsApp read and send mail. That is the owner's decision. Hermes accepts `${VAR}` in an MCP entry's `headers`, which keeps the token out of the config file.

## Add a server

| Agent | How |
|---|---|
| Claude Code | `claude mcp add NAME COMMAND_OR_URL`, or `claude mcp add-json NAME JSON`; `/mcp` inside a session; for a repository-wide server use `.mcp.json` |
| Codex | `codex mcp list`, `get`, `add`, `remove`, `login`, `logout`, or add a `[mcp_servers.NAME]` table to `config.toml` |
| `agy` | Add an entry to `~/.gemini/config/mcp_config.json`, with `command` and `args`, or `serverUrl` |
| Hermes | `mcp_servers` in `config.yaml`; `hermes config set` edits it |

These were read from each program's help and config. Only the existing entries were checked, and no new server was added for this chapter.

## Rules

- Prefer a bearer token read from an environment variable over a value written into a config file.
- A server with write tools (send mail, deploy) should have approvals on, as Codex's Mailspring tools do.
- Check a remote server's terms before pointing an agent that reads client code at it.
