---
title: Terminal commands
topic: agentic-ai-local-dev-setup
chapter: "14"
last_verified: 2026-12-21
status: current
---

# Terminal commands

Grouped by task. "Run" means it was executed on this machine on 2026-12-21 with the result described in the chapter named. "Form" means the syntax comes from the program's own help or from this repository's scripts and was not run.

## Ask something (the router)

```sh
ai "why does the login test fail"                      # router chooses agent and model
ai --role review "check the last commit"               # force a task kind
ai -i shot.png "what is wrong with this layout"        # image, PDF, audio or video
ai --dry-run "refactor the parser"                     # print the commands, run nothing
ai --agent codex --model gpt-6.3-astra "add a test"    # skip routing
ai --read-only "explain this module"                   # never edit files
git diff | ai --role review "any problems?"            # piped text is the prompt
ai routes                                              # list task kinds and agent order
ai doctor                                              # check the whole setup, exit 1 on a warning
ai update openclaw                                     # update OpenClaw safely
```

Run: a quick question, an image question, `ai routes`, `ai doctor`, `ai update openclaw`. See [The `ai` router](../04-orchestration/01-ai-router.md).

## Claude Code

```sh
claude                                    # interactive session
claude -p "question"                      # one prompt, then exit
claude -p --model haiku --permission-mode plan "question"    # run
claude -p --model sonnet --add-dir ../other "question"       # form
claude --continue                         # resume the last conversation (form)
claude doctor                             # check the installation (form)
claude mcp list                           # MCP servers (form); also add, add-json, get, remove
claude plugin list                        # installed plugins (form); also install, enable, disable
claude --bg                               # start a background session; claude agents, claude attach (form)
```

Inside a session: `/discover`, `/shipcheck`, `/mcp`, `/login`, `/security-review`, `/code-review`. See [Claude Code](../02-agents/01-claude-code.md).

## Codex

```sh
codex                                                       # interactive
codex exec --skip-git-repo-check -s read-only "question"    # run
codex exec --skip-git-repo-check -s read-only "what colour" -i shot.png   # run; prompt before -i
codex exec -m gpt-6.3-astra -s workspace-write "task"       # form
codex review                              # non-interactive code review (form)
codex login                               # sign in (form); codex logout
codex mcp list                            # MCP servers (form)
codex doctor                              # diagnose install, config, auth (form)
codex update                              # update the standalone copy; Topgrade runs it
```

See [Codex](../02-agents/02-codex.md).

## Antigravity (`agy`)

```sh
agy                                       # interactive terminal UI
agy -p "question" --model gemini-4-neon-medium --mode plan   # run
agy models                                # list model ids (run)
agy login                                 # sign in (form); agy logout
agy --continue                            # resume the last conversation (form)
agy conversations                         # manage saved conversations (form)
agy --hub                                 # web UI instead of the terminal UI (form)
agy --effort high -p "question"           # none, low, medium, high, xhigh, max (form)
```

See [Antigravity](../02-agents/03-antigravity-agy.md).

## Hermes

```sh
hermes                                    # interactive chat (or the desktop app)
hermes -z "question" --provider openrouter -m "~z-ai/glm-latest:free"   # run; exit 2 on HTTP 429
hermes status                             # state of every component (form)
hermes config get model.default           # run
hermes config set model.default "~z-ai/glm-latest:free"   # run through openrouter-activate
hermes fallback                           # manage fallback providers (form)
hermes model                              # choose default model and provider (form)
hermes gateway install                    # keep it reachable from chat after reboot
hermes gateway restart
hermes update                             # update the user copy
hermes backup                             # archive; contains credentials
```

See [Hermes and OpenClaw](../02-agents/04-hermes-and-openclaw.md).

## OpenClaw

```sh
openclaw --version                        # run
openclaw models status                    # run: default, fallbacks, utility and image models
openclaw config validate                  # run
openclaw channels list                    # run: none connected
openclaw infer model run --gateway --model openrouter/openrouter/free --prompt "say ok"   # run
openclaw dashboard                        # Control UI
openclaw security audit
openclaw backup create                    # archive; contains credentials
openclaw gateway install --runtime-path /usr/bin/node
systemctl --user status openclaw-gateway.service
systemctl --user restart openclaw-gateway.service
```

## OpenRouter

```sh
node 05-ai/agents/openrouter-oauth.mjs start         # make a key: open the link, approve
node 05-ai/agents/openrouter-oauth.mjs finish CODE
node --env-file-if-exists=.env 05-ai/agents/openrouter-check.mjs   # one real request, prints balance
openrouter-activate --key-file .env                  # free preset for Hermes and OpenClaw
openrouter-activate --paid --key-file .env           # Sonnet preset, needs credits
```

See [OpenRouter](../03-models/01-openrouter.md).

## Local models

```sh
qwen                                      # chat with Qwen3.5 9B (16k context) through llmfit
qwen-think                                # the same with reasoning on
qwen-server                               # OpenAI-style server on 127.0.0.1:8080
curl -s http://127.0.0.1:8080/health      # {"status":"ok"} when up
llama-server --list-devices               # run: Vulkan0 RX 6700 XT
llmfit system                             # detected hardware (form)
llmfit recommend                          # models that fit this machine (form)
llmfit hf-search QUERY                    # find GGUF repositories (form)
llmfit download MODEL --list              # list files; --quant picks one to download (form)
comfy                                     # start ComfyUI through run-wan.sh
```

See [Local models](../03-models/02-local-models.md).

## Services and logs

```sh
systemctl --user status openclaw-gateway.service hermes-gateway.service
journalctl --user -u openclaw-gateway -n 50 --no-pager
journalctl --user -u hermes-gateway -n 50 --no-pager
ss -ltn | grep -E "18789|8080|2587"       # who is listening
```

## Update and maintain

```sh
topgrade -n                               # dry run: list every step, change nothing (run)
topgrade                                  # update everything
./install.sh status                       # link and seed drift report (run)
./install.sh pull                         # copy seeded files back into the repository
python3 agentic-ai-local-dev-setup/scripts/snapshot.py    # refresh inventory/ (run)
```

Repository gates, from the repository root:

```sh
uv run --with-requirements tools/requirements.txt python -m pytest tools/tests -q
uv run --with-requirements tools/requirements.txt python tools/check_style.py
uv run --with-requirements tools/requirements.txt python tools/check_links.py
uv run --with-requirements tools/requirements.txt python tools/check_configs.py
uv run --with-requirements tools/requirements.txt python tools/gen_index.py --check
uvx ruff check tools
```

## Shell habits on this machine

| Habit | Why |
|---|---|
| Use `/usr/bin/ps`, not `ps` | `ps` is an alias for `procs` |
| Use `/usr/bin/cp -f`, not `cp` | `cp` is aliased to `cp -i` and waits for an answer |
| Use `pipestatus` in zsh | `PIPESTATUS` did not work there |
| Never `pip install` into system Python | Use `uv` |
| Hand `sudo` commands to the owner | Agents never run `sudo` |
