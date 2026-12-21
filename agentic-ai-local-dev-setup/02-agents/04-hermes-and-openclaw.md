---
title: Hermes Agent and OpenClaw
topic: agentic-ai-local-dev-setup
chapter: "06"
last_verified: 2026-12-21
status: current
---

# Hermes Agent and OpenClaw

Two agents that run as services and talk to chat apps. Both use one OpenRouter key and the same models. They overlap, so a sensible split is Hermes for daily work in its app or terminal, and OpenClaw for chat channels and scheduled jobs. Do not connect the same chat bot to both, or they compete for its messages.

The full set-up story, the preset tables and the safety settings are in [`05-ai/agents/README.md`](../../05-ai/agents/README.md). This chapter is the map.

## Hermes Agent

| Item | Value |
|---|---|
| Versions | User copy `~/.local/bin/hermes`, v1.0.8 of 2026.9.24 (first on the `PATH`). pacman `hermes-agent`, v1.0.7 of 2026.12.18, in `/opt/hermes-agent`, which the running gateway uses |
| Desktop app | pacman `hermes-agent-desktop` |
| Service | `hermes-gateway.service`, a systemd user unit, active |
| Data | `~/.hermes/`, including `config.yaml`, `.env`, `SOUL.md`, `skills/`, `memories/`, `sessions/`, `plugins/`, `cron/`, `state.db`, `kanban.db`, `backups/` |
| Provider and model | OpenRouter, `~z-ai/glm-latest:free` |
| Fallback | `openrouter/free` |
| Vision helper | `nvidia/nemotron-3.5-super-vl:free` (`auxiliary.vision`) |
| Approvals | `approvals.mode: smart` |
| Voice | `voice.voice_chat_mode: chained` |
| Skills | 100, of which 28 are in `claude-code-imports` and 24 in `codex-imports` |
| MCP entries | `mailspring-mcp`, `mailspring`, `cloudflare`, `vercel` |

Two copies of the program run different code on the same `~/.hermes` data. By date the pacman copy is the newer one. Nothing was removed.

### Commands

```sh
hermes                                        # interactive chat
hermes -z "prompt" --provider openrouter -m MODEL   # one shot; exit 0 on success, 2 on HTTP 429
hermes status                                 # state of every component
hermes model                                  # choose default model and provider
hermes fallback                               # manage fallback providers
hermes config get model.default               # read one setting
hermes config set model.default "~z-ai/glm-latest:free"
hermes gateway install                        # keep it reachable from chat after reboot
hermes gateway restart
hermes update                                 # updates the user copy
hermes backup                                 # archive; contains credentials
```

`hermes --help` also lists `cron`, `webhook`, `send` (message a configured platform from scripts), `auth`, `secrets` (Bitwarden or 1Password sources), `egress`, `migrate` (move over from another agent), `moa` (mixture of agents), `proxy`, `pause` and `resume` (emergency stop) and platform helpers for WhatsApp and Slack. Options on the root command include `-m`, `--provider`, `-t` (toolsets), `--resume`, `--continue`, `--skills`, `--worktree` and `--yolo`.

`hermes chat -q ... --image` did not finish within two minutes with the free vision model, so the router never sends images to Hermes.

### Chat platforms

| Platform | State on 2026-12-21 |
|---|---|
| Telegram, WhatsApp | The gateway runs on these |
| Discord | Login fails with HTTP 401 "Improper token". Make a new bot token in the Discord Developer Portal, put it in `~/.hermes/.env` as `DISCORD_BOT_TOKEN`, then `hermes gateway restart` |

### Open items

- Both Mailspring entries answer HTTP 401 because they send no token. Left that way on purpose: with a token, a bot reachable on Telegram and WhatsApp could read and send mail.
- The log shows "GPT-Live: the ChatGPT sign-in is unavailable" about 150 times in six minutes while the app is open, although voice mode is `chained`. The cause was not found.
- The Cloudflare and Vercel entries point at their remote servers; their connection state was not checked.

## OpenClaw

| Item | Value |
|---|---|
| Version | 2026.12.16, an npm package in `~/.local` (`~/.local/bin/openclaw`) |
| Service | `openclaw-gateway.service`, a systemd user unit, listening on `127.0.0.1:18789` and `[::1]:18789`; starts at login, not at boot |
| Config | `~/.openclaw/openclaw.json`, seeded from [`openclaw.json`](../../05-ai/agents/openclaw/openclaw.json) |
| Secrets | `~/.openclaw/.env` (gateway token and `OPENROUTER_API_KEY`) |
| Workspace | `~/.openclaw/workspace/` with `AGENTS.md`, `BOOTSTRAP.md`, `IDENTITY.md`, `SOUL.md`, `USER.md` |
| Models | Default `openrouter/~z-ai/glm-latest:free`, fallback `openrouter/openrouter/free`, utility model the same as default, image model `openrouter/nvidia/nemotron-3.5-super-vl:free` with fallback `openrouter/google/gemma-4-31b-it:free` |
| Channels | None connected (`openclaw channels list`) |
| Sandbox | A Docker image, `openclaw-sandbox:trixie-slim`, for non-main sessions |
| Skills | None of its own; it uses bundled ones |

The `openrouter/openrouter/free` form is provider plus model id. OpenClaw's command line shortens it to `openrouter/free`, but a `config patch` keeps the long form.

### Safety settings in the seed

| Setting | Effect |
|---|---|
| `gateway.bind: loopback`, token auth | Only this machine can connect, and it needs the token |
| `discovery.mdns.mode: off` | Not announced on the network |
| `tools.exec.mode: ask` | A command not on the allowlist waits for approval |
| `tools.fs.workspaceOnly: true` | File tools stay inside the workspace; approved shell commands are not limited by this |
| `tools.elevated.enabled: false` | No way out of the sandbox from chat |
| `agents.defaults.sandbox.mode: non-main` | Group and channel sessions run in a container with no network |
| `session.dmScope: per-channel-peer` | Each sender gets a separate conversation |

### Commands

```sh
openclaw --version
openclaw models status                    # default, fallbacks, utility and image models
openclaw config validate                  # check the config before restarting
openclaw config get tools.exec.mode
openclaw config set tools.fs.workspaceOnly false --strict-json
openclaw infer model run --gateway --model openrouter/openrouter/free --prompt "say ok"
openclaw dashboard                        # the Control UI
openclaw channels list
openclaw channels add                     # then: openclaw pairing approve <channel> <code>
openclaw security audit
openclaw backup create                    # archive; contains credentials
openclaw gateway install --runtime-path /usr/bin/node
systemctl --user restart openclaw-gateway.service
```

`openclaw --help` also lists `agent`, `agents`, `approvals`, `attach` (attach Claude Code to a gateway session with scoped MCP tools), `audit`, `automations` (alias for `cron`), `browser`, `chat` (terminal UI), `clawbot` (legacy aliases) and `completion`. The global options `--profile NAME` and `--dev` isolate state under `~/.openclaw-<name>` and `~/.openclaw-dev`.

One job is on by default: a nightly memory consolidation at 03:00 that uses model calls. To turn it off:

```sh
openclaw config set plugins.entries.memory-core.config.dreaming.enabled false --strict-json
systemctl --user restart openclaw-gateway
```

OpenClaw prints a security warning about the Node that the shell uses, 26.13.1 ("JSON.parse can corrupt memory on malformed input"). The service itself runs on the system Node.

Do not install skills from ClawHub without reading them. A skill is code and instructions that run with the agent's access.

## Updating

`ai update openclaw` (also run by Topgrade) compares the installed and latest version, installs the new one with the system Node, runs `openclaw config validate` against it, and restarts the gateway only when the config is accepted. Right after a restart, OpenClaw's connectivity check can report "failed" for about 15 seconds before it reports "ok".
