---
title: Troubleshooting
topic: agentic-ai-local-dev-setup
chapter: "18"
last_verified: 2026-12-21
status: current
---

# Troubleshooting

Symptoms seen on this machine, with the cause found and the fix. Start with `ai doctor`; it checks the key, the models, the services and duplicate installs in one go.

## Models and limits

| Symptom | Cause | Fix |
|---|---|---|
| Hermes exits 2, or OpenClaw returns an error, with HTTP 429 from free GLM | The model's host is throttled for everyone: the body says `limit_source: upstream_provider_shared_pool`. Seen from 13:29 to at least 13:38 on 2026-12-21. The account counter was fine (6 of 50) | Wait, or let the fallback `openrouter/free` take over. Check the counter with `ai doctor`. For a paid route, add credits and run `openrouter-activate --paid --key-file .env` |
| 429 and the counter is at its daily limit | 50 free requests a day until $10 of credits are bought | Wait for the next day, or buy credits |
| HTTP 402 | No credits on a paid model | Add credits; do not retry the paid call |
| An OpenClaw one-shot hit a 100 second timeout on the first request | A slow first response while GLM was throttled; the gateway kept retrying the killed run until it stopped by itself | Use a longer timeout; check `openclaw models status` |
| `ai` chose the wrong agent | Routing is by keyword | `ai --dry-run "..."` to see the choice, then `--role` or `--agent` |
| `ai doctor` says a model name does not exist | A name in `routes.json` was retired | Edit `routes.json` to a name from `agy models` or OpenRouter's list |

## Command-line pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| `codex exec -i FILE "prompt"` ignores the prompt | `-i` takes a list of files and swallows what follows | Put the prompt first: `codex exec "prompt" -i FILE` |
| `topgrade --no-retry` is rejected | Not a flag | `topgrade -n` for a dry run, or `--no-ask-retry` |
| `hermes chat -q ... --image` never finishes | Image input through Hermes did not complete in two minutes with the free vision model | Use `ai -i`, which sends images to `agy`, Claude or Codex |
| `ps -e` prints a different table | `ps` is aliased to `procs` | `/usr/bin/ps -e` |
| A command hangs on an overwrite prompt | `cp` is aliased to `cp -i` | `/usr/bin/cp -f` |
| `PIPESTATUS` is empty in a script | zsh names it `pipestatus` | Use `$pipestatus` or run the script in bash |
| A command with a heredoc and an `rm` of a variable path is refused | The automatic permission check cannot parse it | Write the script to a file first, and do the removal yourself |

## Services

| Symptom | Cause | Fix |
|---|---|---|
| OpenClaw says "Connectivity check: failed" right after a restart | The gateway needs about 15 seconds | Wait, then `openclaw models status` |
| OpenClaw is not running after a reboot | The service starts at login, not at boot | Log in. Enabling systemd lingering for the user is the standard way to start user services at boot; it was not tried here |
| Hermes' log fills with "GPT-Live: the ChatGPT sign-in is unavailable" | About 150 times in six minutes while the app is open, although voice mode is `chained`. Cause not found | Harmless noise so far; ignore, or close the app |
| Hermes Discord: HTTP 401, "Improper token" | The bot token is invalid | New token in the Discord Developer Portal, into `~/.hermes/.env` as `DISCORD_BOT_TOKEN`, then `hermes gateway restart` |
| Hermes Mailspring entries: HTTP 401 | They send no token, on purpose | See [MCP servers](../04-orchestration/03-mcp-servers.md) |
| Claude Code showed `plugin:github:github (400): Authorization header is badly formatted` at every start | The GitHub plugin's MCP server sent a malformed header | The plugin is switched off in `settings.json` (`github@claude-plugins-official: false`). The message can persist in a session started before the change. Use `gh` for GitHub |
| `plugin:brand-voice:granola` connected but its tool list failed to load | Seen on 2026-12-21; not investigated | Re-run `/mcp` to reconnect |

## Installs

| Symptom | Cause | Fix |
|---|---|---|
| `ai doctor` warns about duplicate copies of `claude`, `codex`, `agy` and `hermes` | A user copy and a pacman copy each. The first on the `PATH` wins | Remove the user copy in `~/.local/bin`, or the pacman package. For Hermes the pacman copy is newer by date, and it is what the running gateway uses |
| `claude update` prints "Updates are disabled by your administrator" | The pacman package disables self-update | Update through `paru` (Topgrade does) |
| npm says it blocked install scripts of three packages while installing OpenClaw | Intended: `--allow-scripts` names only `openclaw` | None |
| OpenClaw prints a Node security warning | The shell uses Node 26.13.1 | The service runs on the system Node. Update the nvm Node |
| `graft: command not found` while following `AGENTS.md` | Another repository still holds the block; it was removed here on 2026-12-22 | Delete everything between `graft:start` and `graft:end` in that file |
| An agent cannot read `~/.openclaw/.env` or `./.env` | A deny rule blocks it, on purpose | Use `ai doctor`, which reads the key in-process |

## Local models

| Symptom | Cause | Fix |
|---|---|---|
| `llama-server` fails to start | Port 8080 is in use, or the model path is wrong | `ss -ltn \| grep 8080`; check `~/.cache/llmfit/models/` |
| Very long prompts crash the server | Not tested on this build; Ollama's Vulkan backend crashed at 24k to 33k tokens in a 2026-09 record | Lower `-c`, or test the prompt size first |
| `rocminfo` reports gfx1030 | `HSA_OVERRIDE_GFX_VERSION=10.3.0` is exported on purpose for PyTorch | None |

## When nothing here matches

1. `ai doctor`, then read each warning.
2. `systemctl --user status openclaw-gateway.service hermes-gateway.service`.
3. `./install.sh status` for a broken link.
4. `python3 agentic-ai-local-dev-setup/scripts/snapshot.py`, then compare `inventory/` with the chapter that disagrees.
