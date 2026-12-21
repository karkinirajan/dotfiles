---
title: Setup from scratch
topic: agentic-ai-local-dev-setup
chapter: "15"
last_verified: 2026-12-21
status: current
---

# Setup from scratch

The order that rebuilds this stack on a new CachyOS machine. The operating-system work is in [`fresh-setup.md`](../../fresh-setup.md); this chapter starts where the agents begin. Steps marked **owner** need a password or a browser sign-in, so an agent hands them over as text and does not run them.

This is a reconstruction, not a rehearsal on a clean machine. Steps 4, 5 and 6 repeat what was actually run, with dates in [`05-ai/agents/README.md`](../../05-ai/agents/README.md). Steps 2, 7 and 9 are written from what is installed: package names, the llama.cpp download and the plugin installs were not re-run.

| Step | Do | Who |
|---|---|---|
| 0 | Finish the operating-system phases of `fresh-setup.md`. You need Node 22 or newer from the system (`/usr/bin/node`), `git`, `uv`, `gh`, and rootless Docker for the OpenClaw sandbox | owner |
| 1 | Link the configs (below) | agent or owner |
| 2 | Install the agent programs | owner |
| 3 | Sign in to Claude Code, Codex and `agy` | owner |
| 4 | Install OpenClaw and its service | agent, with owner for the first run |
| 5 | Make the OpenRouter key and apply the free preset | owner for the browser step |
| 6 | Start the Hermes gateway | agent |
| 7 | Local models | owner for downloads |
| 8 | Topgrade | agent |
| 9 | Plugins and skills | agent |
| 10 | Verify | agent |

## 1. Link the configs

```sh
cd ~/dotfiles
./install.sh --dry-run     # shows what would change
./install.sh               # links and seeds everything in manifest.conf
./install.sh status        # expect drift 0 and missing 0; seed drift is normal
```

This puts `ai`, `openrouter-activate`, `llama-server` and `llama-cli` into `~/.local/bin/`, links Claude Code's files into `~/.claude/`, seeds `~/.openclaw/openclaw.json` and links Topgrade's config. Make sure `~/.local/bin` is first on the `PATH`; `.zshrc` does it.

## 2. Install the agent programs (owner)

| Program | Package or method |
|---|---|
| Claude Code | pacman `claude-code`, or `claude install` for the native build |
| Codex | pacman `openai-codex`; the standalone copy arrives through `codex update` |
| `agy` | pacman `antigravity-cli`; the user copy updates itself |
| Hermes | `sudo pacman -S hermes-agent hermes-agent-desktop` |
| Topgrade | pacman `topgrade-bin` |
| `llmfit` | pacman `llmfit` |

Use `paru` for any that live only in the AUR. Two copies of a program shadow each other on the `PATH` and `ai doctor` warns about them; decide which one to keep. See [Troubleshooting](04-troubleshooting.md).

## 3. Sign in (owner)

```sh
claude          # then /login inside the session
codex login
agy login
```

Each program stores its own credentials. Nothing from this step goes in the repository.

## 4. Install OpenClaw and its service

OpenClaw is installed without root, on the system Node, so the service does not depend on an nvm version. The AUR package was not used because it was flagged out of date.

```sh
PATH="/usr/bin:$PATH" /usr/bin/npm install -g --prefix "$HOME/.local" \
  --allow-scripts=openclaw openclaw@2026.12.15
```

Use the latest version; `ai update openclaw` does that later. Then:

```sh
openclaw config validate
openclaw gateway install --runtime-path /usr/bin/node
bash ~/.local/lib/node_modules/openclaw/scripts/sandbox-image-build.sh
openclaw security audit
```

The seeded `openclaw.json` holds no secrets. The gateway token is generated into `~/.openclaw/.env`. Expect one audit warning about reverse-proxy headers; it does not apply while nothing proxies the gateway. npm will say it blocked install scripts of three transitive packages; that is intended, since `--allow-scripts` names only `openclaw`.

## 5. The OpenRouter key and the free preset

```sh
node 05-ai/agents/openrouter-oauth.mjs start       # owner opens the link and approves
node 05-ai/agents/openrouter-oauth.mjs finish CODE
openrouter-activate --key-file .env                # free preset; asks before touching Hermes
```

The one-time code works once and lasts ten minutes. If the exchange fails, make a new link.

## 6. Hermes gateway

```sh
hermes gateway install
hermes status
```

Add chat platforms with the `hermes` setup helpers. Do not connect one chat bot to both Hermes and OpenClaw.

## 7. Local models

Put a llama.cpp release build in `~/.local/share/llama.cpp/` (no command for this is recorded in the repository), then fetch the model:

```sh
llmfit hf-search Qwen3.5-9B          # find the GGUF repository
llmfit download MODEL --list         # show the files without downloading
llmfit download MODEL --quant Q6_K   # --quant chooses the quantization; without it llmfit picks one that fits
# the file must end up as ~/.cache/llmfit/models/Qwen3.5-9B-Q6_K.gguf
qwen-server &                        # then: curl -s http://127.0.0.1:8080/health
```

For ComfyUI, clone it into `~/ComfyUI/` and copy the launcher back: `cp 05-ai/local-models/comfyui-run-wan.sh ~/ComfyUI/run-wan.sh`.

## 8. Topgrade

```sh
topgrade -n          # dry run; expect an OpenClaw step and no failing step
```

## 9. Plugins and skills

Start `claude` once. Its `settings.json` names 17 enabled plugins from `claude-plugins-official`; `claude plugin list` shows which are installed, and `claude plugin install NAME` adds a missing one. Skills in `05-ai/claude-code/skills/` are already live through the link. Codex, `agy` and Hermes skills are not tracked, so copy any you need from the old machine. See [Skills](../04-orchestration/02-skills.md).

## 10. Verify

```sh
ai doctor                                   # key, models, services, duplicate copies
./install.sh status
openclaw models status
hermes config get model.default
ai "what is a mutex in one sentence"        # should answer through Hermes with free GLM
ai -i some.png "what is in this picture"    # should answer through agy
python3 agentic-ai-local-dev-setup/scripts/snapshot.py
```

Expected on 2026-12-21: `ai doctor` reports four duplicate-install warnings and nothing else; the free-request counter counts only the requests you made.
