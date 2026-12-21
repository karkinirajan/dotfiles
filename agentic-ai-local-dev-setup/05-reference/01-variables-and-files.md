---
title: Variables, files, services and ports
topic: agentic-ai-local-dev-setup
chapter: "13"
last_verified: 2026-12-21
status: current
---

# Variables, files, services and ports

Names and places only. No value here is a secret.

## Environment variables

| Variable | Set in | Read by | Meaning |
|---|---|---|---|
| `OPENROUTER_API_KEY` | `.env` at the repository root, `~/.openclaw/.env`, `~/.hermes/.env` | `ai doctor`, `openrouter-check.mjs`, Hermes, OpenClaw | The OpenRouter key. Never exported in a shell file |
| `OPENROUTER_BASE_URL` | Optional | `ai.mjs`, `openrouter-oauth.mjs`, `openrouter-check.mjs` | Another API address; the tests use it |
| `AI_ROUTES_FILE` | Optional | `ai.mjs` | A different routes file |
| `AI_NPM` | Optional | `ai.mjs` | npm used by `ai update openclaw`; default `/usr/bin/npm` |
| `HERMES_HOME` | Optional | `activate-openrouter.sh` | Hermes data folder, normally `~/.hermes` |
| `OPENCLAW_STATE_DIR`, `OPENCLAW_CONFIG_PATH` | Optional | `activate-openrouter.sh`, OpenClaw | OpenClaw state folder and config path; `--profile NAME` moves both under `~/.openclaw-NAME` |
| `OPENCLAW_CONTAINER` | Optional | `openclaw` | Run the OpenClaw CLI inside a named container |
| `DISCORD_BOT_TOKEN` | `~/.hermes/.env` | Hermes | Discord login. The current one is rejected with HTTP 401 |
| `LLAMA_REASONING` | Shell | `llama-server` and `llama-cli` wrappers | `-rea` value; default `off`, `on` in `qwen-think` |
| `HSA_OVERRIDE_GFX_VERSION` | [`.zshrc`](../../03-terminal/zsh/.zshrc), `10.3.0` | ROCm and PyTorch | Makes the RX 6700 XT look like gfx1030 |
| `OLLAMA_HOST`, `OLLAMA_DEFAULT_MODEL` | `.zshrc`, `127.0.0.1:11434` and `llama3.2:3b` | Ollama | Retired; still exported |
| `TOKEN_QUOTA_DAILY` | `settings.json`, `env` block, `999999999999` | A synced plugin's quota hooks (`enforce_quota.py`, `quota_status.py`) | Daily token quota; at this value it never binds |
| `DELEGATE_MAX_CONCURRENT_AGENTS` | Plugin setting | The `delegate` plugin | Cap on subagents at once; its value is not recorded here |
| `PATH` | `.zshrc` puts `~/.local/bin` first | All | Where `claude`, `codex`, `agy`, `hermes`, `openclaw` and `ai` are found |
| `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY` | Nowhere | Claude Code | Must never be exported globally, in `~/.zshrc`, `~/.bashrc`, `/etc/environment` or elsewhere |

## Links and seeds from `manifest.conf`

A `link` makes the live path a symlink into the repository. A `seed` copies once, because the program rewrites its own file.

| Kind | Repository path | Live path |
|---|---|---|
| link | `05-ai/claude-code/CLAUDE.md` | `~/.claude/CLAUDE.md` |
| link | `05-ai/claude-code/settings.json` | `~/.claude/settings.json` |
| link | `05-ai/claude-code/agents` | `~/.claude/agents` |
| link | `05-ai/claude-code/skills` | `~/.claude/skills` |
| link | `05-ai/claude-code/commands` | `~/.claude/commands` |
| link | `05-ai/agents/ai.mjs` | `~/.local/bin/ai` |
| link | `05-ai/agents/activate-openrouter.sh` | `~/.local/bin/openrouter-activate` |
| seed | `05-ai/agents/openclaw/openclaw.json` | `~/.openclaw/openclaw.json` |
| link | `05-ai/local-models/llama-server.sh` | `~/.local/bin/llama-server` |
| link | `05-ai/local-models/llama-cli.sh` | `~/.local/bin/llama-cli` |
| link | `01-system/topgrade/topgrade.toml` | `~/.config/topgrade.toml` |

`./install.sh status` reports each as ok, drift, seed-drift, missing or error. Seed drift is normal. `./install.sh pull` copies seeded files back into the repository; `./install.sh restore` pushes them out.

## Per-agent folders (not tracked)

| Agent | Folder | Notable contents |
|---|---|---|
| Claude Code | `~/.claude/`, `~/.local/share/claude/versions/` | Linked files above, plugins, sessions, the sign-in |
| Codex | `~/.codex/` | `config.toml`, `skills/`, `rules/default.rules`, `plugins/cache/`, `packages/standalone/releases/` |
| `agy` | `~/.gemini/` | `settings.json`, `config/` (config, MCP, skills, plugins), `antigravity/` (conversations, built-ins), `antigravity-cli/`, `antigravity-ide/` |
| Hermes | `~/.hermes/` | `config.yaml`, `.env`, `SOUL.md`, `skills/`, `memories/`, `sessions/`, `cron/`, `state.db`, `kanban.db`, `backups/` |
| OpenClaw | `~/.openclaw/` | `openclaw.json` (and `.bak` copies), `.env`, `workspace/`, `agents/`, `sandboxes/`, `plugin-skills/`, `completions/` |
| Shared skills | `~/.agents/skills/` | `find-skills`, `humanizer`, `supabase`, `supabase-postgres-best-practices` |
| Local models | `~/.cache/llmfit/models/`, `~/.local/share/llama.cpp/`, `~/ComfyUI/` | The GGUF file, llama.cpp builds, ComfyUI |

## Services

| Unit (systemd, user) | State on 2026-12-21 | Start | Log |
|---|---|---|---|
| `openclaw-gateway.service` | active | At login, not at boot | `journalctl --user -u openclaw-gateway` |
| `hermes-gateway.service` | active | At login | `journalctl --user -u hermes-gateway`; Hermes also writes under `~/.hermes/logs/` |

## Ports

| Address | What | When |
|---|---|---|
| `127.0.0.1:18789` and `[::1]:18789` | OpenClaw gateway and Control UI | Always, while the service runs |
| `127.0.0.1:2587` | Mailspring MCP server | While Mailspring runs |
| `127.0.0.1:8080` | `llama-server` from the `qwen-server` alias | On demand |
| `127.0.0.1:11434` | Ollama | Retired |
| `4400` | `agy --hub` web UI | Only with `--hub` and the default port |

## Git-ignored files at the repository root

| File | Why it exists |
|---|---|
| `.env` | The OpenRouter key (mode 600). `.env.*` is ignored too, and `.env.example` is allowed by the ignore rules |
| `.openrouter-pkce` | The one-time sign-in verifier |
| `.claude/`, `.gemini/` | Git-ignored project settings for Claude Code and `agy` |

## Generated files in this hub

`inventory/*.md` is written by [`scripts/snapshot.py`](../scripts/snapshot.py). Never edit it by hand.
