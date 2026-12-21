---
title: Update and maintain
topic: agentic-ai-local-dev-setup
chapter: "16"
last_verified: 2026-12-21
status: current
---

# Update and maintain

## Update everything

`topgrade` updates the whole machine. The steps that matter for this stack:

| Step | What it updates |
|---|---|
| System (`paru`) | The pacman copies of Claude Code, Codex, `agy`, Hermes, Topgrade and `llmfit` |
| Claude Code plugins | The 17 enabled plugins |
| Codex | `codex update`, the standalone copy |
| Hermes | `hermes update`, the user copy |
| Skills | Installed skills |
| `OpenClaw` (custom) | `ai update openclaw`: installs a newer version with the system Node, runs `openclaw config validate`, restarts the gateway only if the config is accepted |
| npm | The nvm Node's globals only. It does not see OpenClaw in `~/.local`, which is why OpenClaw has its own step |

Switched off in [`topgrade.toml`](../../01-system/topgrade/topgrade.toml): `claude_code` (the update command only prints that updates are disabled), the Antigravity steps (the CLI updates itself), `self_update`, `cursor`, `helm` and `github_cli_skills`.

```sh
topgrade -n       # dry run first: lists every step, changes nothing
topgrade
```

`topgrade --no-retry` is not a valid flag; use `-n` for a dry run or `--no-ask-retry`.

After an update, confirm the result:

```sh
ai doctor
openclaw models status
hermes status
```

Right after an OpenClaw restart, its connectivity check can say "failed" for about 15 seconds.

## Back up

| What | Command | Notes |
|---|---|---|
| Tracked configs | `git` in `~/dotfiles` | Claude Code, router, presets, wrappers, Topgrade |
| OpenClaw | `openclaw backup create` | Archive contains credentials |
| Hermes | `hermes backup` | Archive contains credentials |
| Hermes config before a preset | Automatic: `~/.hermes/config.yaml.bak-<date>` | Written by `openrouter-activate` |
| OpenClaw config | Automatic: `~/.openclaw/openclaw.json.bak*` and `.last-good` | Kept by OpenClaw |
| Seeded files | `./install.sh pull` | Copies live files back into the repository |

Keep backup archives out of the repository.

## Undo

| Change | How |
|---|---|
| Hermes preset | Copy the `config.yaml.bak-<date>` file that `openrouter-activate` named back over `~/.hermes/config.yaml` |
| OpenClaw config | Restore from `openclaw.json.last-good`, or `./install.sh restore` to push the seed |
| A Claude Code setting | `git diff` and `git checkout` in `~/dotfiles`, since the live file is a link |
| A route | Edit `routes.json` and run `ai doctor` |

## Remove

| | OpenClaw | Hermes |
|---|---|---|
| Remove | `openclaw uninstall --service --state --workspace`, then `npm uninstall -g --prefix ~/.local openclaw` | Remove the two `hermes-agent` packages, then `~/.hermes` |

## Refresh this folder

```sh
python3 agentic-ai-local-dev-setup/scripts/snapshot.py
```

This rewrites `inventory/*.md` from the live machine in a few seconds. It runs the programs' `--version` and a few read-only `config get` and `models status` commands, reads the Codex and `agy` configs and replaces secrets, the home directory, host names and trusted project paths before writing. To write somewhere else: `--out DIR`. To stamp another date: `--date YYYY-MM-DD`.

After a change to `routes.json` or to the stack, redraw the flow diagram. The routes are read from the file; the other text is in the script:

```sh
python3 agentic-ai-local-dev-setup/scripts/flow_diagram.py
```

Then update the hand-written chapters whose facts changed, and bump their `last_verified`.

## Gates

Run these before calling a change done. All must pass.

| Gate | Command |
|---|---|
| Tests (the whole suite) | `uv run --with-requirements tools/requirements.txt python -m pytest tools/tests -q` |
| Style: no em dashes, front matter, fenced languages | `python tools/check_style.py` |
| Links and anchors | `python tools/check_links.py` |
| Config files parse | `python tools/check_configs.py` |
| Versions | `python tools/check_versions.py` |
| Generated index is current | `python tools/gen_index.py --check` (run `python tools/gen_index.py` to fix) |
| Python lint | `uvx ruff check tools` |
| Markdown lint | `npx --yes markdownlint-cli2@0.24.0` |

Run the Python checks through `uv run --with-requirements tools/requirements.txt python ...`. Never `pip install` into the system Python.

`tools/tests/test_ai_router.py` tests the router on a `PATH` of stand-ins, `test_activate_openrouter.py` tests the preset script, and `test_agentic_snapshot.py` checks that no fake secret can reach a generated page.

## Calendar

| When | Do |
|---|---|
| Before 2027-01-20 | Replace the OpenRouter key; it expires then |
| When credits are added | `openrouter-activate --paid --key-file .env` |
| After a Codex update | Run `codex debug models` and compare it with `model` in `config.toml` and the Codex steps in `routes.json` |
