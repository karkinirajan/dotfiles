---
title: AI agents and model routing (Claude Code, Codex, Gemini, Hermes, OpenClaw, OpenRouter)
part: "05"
chapter: "04"
topic: agents
last_verified: 2026-12-21
status: current
---

# AI agents and model routing

Six agent programs on this workstation, set up to be used together. One command,
`ai`, picks the agent and model that fit a task and falls back to the next one
when an agent fails. OpenRouter gives Hermes and OpenClaw their models and the
free tier.

## Contents

1. [Overview](#overview)
2. [Final state](#final-state)
3. [How routing and model switching work](#how-routing-and-model-switching-work)
4. [Keys and presets](#keys-and-presets)
5. [How it was set up](#how-it-was-set-up)
6. [Configuration and reasons](#configuration-and-reasons)
7. [Daily use](#daily-use)
8. [Update, back up, remove](#update-back-up-remove)
9. [Known gaps](#known-gaps)

## Overview

```text
you ──► ai "prompt" [-i file]        routes.json: task kind -> agents, in order
          │
          ├─ plan, review ──► Claude (opus) ► Gemini ► Codex ► free GLM
          ├─ code ──────────► Codex (edits) ► Claude (sonnet) ► Gemini ► free GLM
          ├─ vision, long ──► Gemini (agy) ► Claude ► Codex   (images, PDF, audio, video)
          └─ quick, free ───► Hermes ──► OpenRouter ──► GLM free ► openrouter/free
                                              ▲
OpenClaw (chat channels, scheduled jobs) ─────┘  same key, same models, own fallback list
```

Three ideas carry the design:

- **Native logins stay native.** Claude Code, Codex and Gemini (`agy`) keep their
  own sign-ins and their own models. Nothing routes them through a proxy, and
  `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_API_KEY` are never
  set globally.
- **OpenRouter is the shared, cheap layer.** Hermes and OpenClaw use one key.
  The default preset is free, so the agents work with no credits.
- **A failed agent never ends the task.** Each task kind has an ordered list of
  agents. The next one runs only when the previous one exits with an error.

## Final state

As of 2026-12-21.

| Piece | State |
|-------|-------|
| `ai` command | `05-ai/agents/ai.mjs`, linked to `~/.local/bin/ai`. Routes by task kind, runs `ai doctor` and `ai update openclaw`. 37 tests |
| Claude Code | 2.1.353. Settings, instructions, subagents and skills are linked from [`05-ai/claude-code/`](../claude-code/README.md). The `delegate` plugin already orchestrates subagents by cost tier. The failing GitHub plugin was switched off on 2026-12-21 (`gh` covers GitHub) |
| Codex | 0.179.0, signed in, model `gpt-6.2-sol` at its default effort; `ai` uses `gpt-6.3-astra` at high effort for plan, review and the last `ladder` step. Config is `~/.codex/config.toml`, which is not in this repository because it holds a trusted-project list and a token |
| Gemini (`agy`) | The Antigravity CLI 1.6.1, signed in, with the Gemini Neon, Carbon and Helium models at four effort levels. There is no separate `gemini` program |
| Hermes Agent | Provider OpenRouter, model `~z-ai/glm-latest:free`, fallback `openrouter/free`, vision helper `nvidia/nemotron-3.5-super-vl:free`. The gateway runs from the pacman package in `/opt/hermes-agent` |
| OpenClaw | 2026.12.16 from npm in `~/.local`, gateway as a systemd user service on `127.0.0.1:18789`, no chat channel connected. Same models as Hermes, set through `agents.defaults` |
| OpenRouter | One key from the sign-in flow, with a **$10 spending limit** and an expiry of 2027-01-20. Free models only until credits are added |
| Topgrade | Updates the system, Claude plugins, Codex, Hermes (user copy), skills and the rest. A custom step now updates OpenClaw, which its own npm step cannot see |

### What was checked

Everything below was run on 2026-12-21, with these results.

| Check | Result |
|-------|--------|
| `pytest` on the router and the preset script | 27 and 10 tests pass |
| `ai "what is a mutex in one sentence"` | Role quick; answered by Hermes with free GLM, exit 0 |
| `ai -i red.png "what colour"` | Role vision; answered by Gemini, `Red` |
| Image input through `codex exec`, `claude -p` and `agy -p` | Each answered `Red` for a generated 64 by 64 red square |
| One request through OpenClaw and through Hermes with the default models | Both answered through GLM, cost 0 |
| `ai update openclaw` | Ran for real: 2026.12.15 to 2026.12.16, config valid, gateway restarted and answering |
| `topgrade --dry-run` | Lists the new OpenClaw step and no failing step |
| `ai doctor` | Key valid; model names in the routes exist in OpenRouter's list and in `agy models` |

Not checked: the automatic fallback inside OpenClaw and Hermes has not fired in
a live run. GLM answered HTTP 429 from OpenRouter's shared upstream pool
(`limit_source: upstream_provider_shared_pool`) from 13:29 until at least 13:38
(+0545), and answered again at about 13:55, just after the fallback was set, so
the fallback was never needed in a test. The fallback is set and shows in `openclaw models status` and
`hermes config get fallback_providers`. Image input through Hermes also is not
confirmed: `hermes chat --image` did not finish within two minutes, so the
router never sends images to Hermes.

## How routing and model switching work

### Task kinds

[`routes.json`](routes.json) maps a task kind (a role) to an ordered list of
agents. `ai routes` prints it.

| Role | Used for | Order |
|------|----------|-------|
| `plan` | Design and trade-offs | Claude opus, Gemini high, Codex, free GLM. Read-only |
| `code` | Implementation, fixes, tests, edits | Codex, Claude sonnet, Gemini medium, free GLM. May edit the workspace |
| `ladder` | Work a command can judge, only with `--role` and `--check` | Claude opus at low effort, then at high effort, then Codex. May edit the workspace |
| `review` | Review of a diff or a design | Claude opus, Codex, Gemini high. Read-only; the later two are second opinions from other model families |
| `vision` | Screenshots, diagrams, PDF, audio, video | Gemini medium, Claude sonnet, Codex. Read-only |
| `long` | Very large inputs | Gemini medium, free GLM (both take about a million tokens) |
| `quick` | Short questions | Free GLM, `openrouter/free`, Gemini low, Claude haiku. Read-only |
| `free` | Free models only | Free GLM, `openrouter/free` |

### How the role is chosen

The first matching rule wins, and `--role` overrides all of them. This is
keyword and size matching. It is not a model classifier, so an unusual wording
can land in the wrong role; use `--role` then, and `ai --dry-run` to see the
choice first.

1. A file argument (`-i`) or a path to an image, PDF, audio or video file in the
   prompt: `vision`.
2. The words review, audit, critique, pull request or diff: `review`.
3. The words plan, design, architecture, strategy, trade-off, RFC, roadmap or
   approach: `plan`.
4. "entire", "whole" or "all of" near repo, codebase or logs: `long`.
5. An editing verb (implement, fix, add, update, edit, refactor, test, create,
   remove and similar): `code`.
6. Twelve words or fewer: `quick`.
7. Anything else: `code`.

### Fallback

`ai` runs the first agent in the route. If it exits with an error, or is not
installed, the next one runs, and so on. Pressing Ctrl-C stops everything and
does not start another agent. When an agent has already printed part of an
answer before failing, that text stays on the screen.

An agent that cannot take the input is skipped: Hermes does not get images.

### Where model switching happens

| Layer | What switches | Set in |
|-------|---------------|--------|
| Between agents | The role picks Claude, Codex, Gemini or Hermes | `routes.json` |
| Between models inside one agent | Gemini effort levels; Claude opus, sonnet and haiku; Codex model | The `model` field of each route entry |
| When a model is throttled or down | Hermes and OpenClaw fall back to `openrouter/free`, OpenRouter's free router | `openrouter-activate`, the OpenClaw seed |
| Inside Claude Code | The `delegate` plugin sends work to subagents by cost tier: runner on Haiku, mechanic and builder-lite on Sonnet, builder and reviewer on Opus | The plugin; see [`claude-code/`](../claude-code/README.md) |

OpenClaw also has a separate image model. Hermes has a vision helper model for
images that its main model cannot read.

### Multimodal input

| Input | Handled by |
|-------|------------|
| Images | Gemini, Claude and Codex, through `ai -i file`. OpenClaw and Hermes have a free vision model set |
| PDF, audio, video | Gemini first. Only images were tested through `agy`; OpenRouter's model list shows Gemini models taking audio, video and files |
| Voice | Claude Code has hold-to-talk voice on in its settings. Hermes' voice mode is chained, not GPT-Live |

## Keys and presets

The key was made with `openrouter-oauth.mjs` and is stored in three places:
`.env` at the root of this repository (mode 600, ignored by git), and the
`.env` files of OpenClaw and Hermes. Nothing prints it.

`openrouter-activate` stores a key, applies a preset to both agents and restarts
the OpenClaw gateway. It asks before it changes Hermes, and it saves Hermes'
old `config.yaml` as `config.yaml.bak-<date>`.

```sh
openrouter-activate --key-file .env            # free preset (default), from the repo root
openrouter-activate --paid --key-file .env     # Claude Sonnet preset, once credits are added
openrouter-activate                            # asks for the key, input hidden
```

| Preset | Text | Fallback | Images |
|--------|------|----------|--------|
| `--free` | `~z-ai/glm-latest:free` | `openrouter/free` | `nvidia/nemotron-3.5-super-vl:free`, then `google/gemma-4-31b-it:free` |
| `--paid` | `~anthropic/claude-sonnet-latest` | `~openai/gpt-terra-latest` | Sonnet itself |

The paid preset also sets Haiku for side tasks and turns on memory search in
OpenClaw. Both need credits; the balance is zero today.

Free-model limits, from OpenRouter's documentation: 20 requests a minute, and
50 requests a day until you have bought $10 of credits, then 1000 a day.
`ai doctor` shows today's counter. Free models can be rate limited by their
host even when your own counter is low, as happened on 2026-12-21.

Other scripts in this folder, all needing Node 22 or newer and no packages:

- `openrouter-oauth.mjs` gets a key through OpenRouter's sign-in flow. Run
  `node 05-ai/agents/openrouter-oauth.mjs start` from the repo root, open the
  link, approve, then run `... finish <code>`. A code works once and lasts ten
  minutes.
- `openrouter-check.mjs` checks a key with one real request (about $0.0001) and
  prints the balance, the serving model, the cost and live prices. Run it with
  `node --env-file-if-exists=.env 05-ai/agents/openrouter-check.mjs`.

## How it was set up

1. **2026-12-19, OpenClaw.** Hermes was already installed (on a new machine:
   `sudo pacman -S hermes-agent hermes-agent-desktop`). OpenClaw was installed
   without root on the system Node, so the service does not depend on an nvm
   version:

   ```sh
   PATH="/usr/bin:$PATH" /usr/bin/npm install -g --prefix "$HOME/.local" \
     --allow-scripts=openclaw openclaw@2026.12.15
   ```

   The AUR package was not used: it was flagged out of date.
2. [`openclaw/openclaw.json`](openclaw/openclaw.json) was written and copied to
   `~/.openclaw/openclaw.json`. It holds no secrets. The gateway token was
   generated into `~/.openclaw/.env`.
3. The service was installed with the Node path pinned
   (`openclaw gateway install --runtime-path /usr/bin/node`) and the sandbox
   image was built with the rootless Docker that was already running
   (`bash ~/.local/lib/node_modules/openclaw/scripts/sandbox-image-build.sh`).
4. Checked: the config validates, the gateway answers on loopback only, and
   `openclaw security audit` reports no critical finding and one warning about
   reverse-proxy headers, which does not apply while nothing proxies the gateway.
5. **2026-12-21, the key.** `openrouter-oauth.mjs` made the key. Its first
   one-time code failed at the exchange (invalid, expired or already used), so a
   second link was made. One real request then confirmed the key.
6. **2026-12-21, presets.** `activate-openrouter.sh` gained `--free`, `--paid`
   and `--key-file`. Free GLM was chosen because the account has no credits. GLM
   was throttled when first tried (HTTP 429, for at least nine minutes), so the
   free router was added as the fallback and a free vision model was set. GLM
   answered in both agents afterwards.
7. **2026-12-21, routing.** `ai.mjs` and `routes.json` were added, with
   `ai doctor` and `ai update openclaw`. Each agent's non-interactive mode was
   tested first: `claude -p`, `codex exec`, `agy -p` and `hermes -z` all exit 0 on
   success, and Hermes exits 2 on a 429, so exit codes are a safe fallback signal.
   Codex's `-i` flag takes a list of files and swallowed the prompt until the
   prompt was moved in front of it. A test caught the router reaching the real
   `/usr/bin/codex`, so the tests now run on a PATH that holds only stand-ins.
8. **2026-12-21, topgrade and Claude.** A topgrade step was added for OpenClaw
   (see [Update, back up, remove](#update-back-up-remove)). Claude Code's GitHub
   plugin was switched off because it sent a malformed Authorization header at
   every start, and a short pointer to `ai` was added to the global instructions.

## Configuration and reasons

### Files

| File | Live location | Purpose |
|------|---------------|---------|
| `ai.mjs` | `~/.local/bin/ai` (link) | The router, `doctor` and `update` |
| `routes.json` | read from beside `ai.mjs` | Task kinds and agent order |
| `activate-openrouter.sh` | `~/.local/bin/openrouter-activate` (link) | Key and preset for both agents |
| `openclaw/openclaw.json` | `~/.openclaw/openclaw.json` (seed) | OpenClaw's settings. It rewrites the file itself, so it is copied, not linked |
| `openrouter-oauth.mjs`, `openrouter-check.mjs` | run in place | Get and check a key |
| `../claude-code/` | `~/.claude/` (links) | Claude Code's instructions, settings, subagents, skills |
| `../../01-system/topgrade/topgrade.toml` | `~/.config/topgrade.toml` (link) | The update run |

### Models

Prices are US dollars per million tokens, input and output, from OpenRouter's
model list on 2026-12-19 (the first three) and 2026-12-21 (GLM). Names starting
with `~` follow the newest model in a family, so both the model and its price
can change without a config change.

| Role | Model | Price |
|------|-------|-------|
| Free text | `~z-ai/glm-latest:free` | 0 |
| Free fallback | `openrouter/free` (OpenRouter picks a free model) | 0 |
| Paid main | `~anthropic/claude-sonnet-latest` | 2.00 / 10.00 |
| Paid fallback | `~openai/gpt-terra-latest` | 1.00 / 5.00 |
| Short side tasks (paid) | `~anthropic/claude-haiku-latest` | 0.10 / 0.50 |
| Paid GLM, if the free one stays busy | `~z-ai/glm-latest` | 1.40 / 4.40 |
| OpenClaw memory search (paid) | `openai/text-embedding-3-small` | 0.020 input |

Free models may log prompts. That was not looked up, so check each model's
terms before an agent reads mail, secrets or client code through one.

### OpenClaw safety settings

| Setting | Effect |
|---------|--------|
| `gateway.bind: loopback`, token auth | Only this machine can connect, and needs the token |
| `discovery.mdns.mode: off` | Not announced on the local network |
| `tools.exec.mode: ask` | A command that is not on the allowlist waits for your approval |
| `tools.fs.workspaceOnly: true` | File tools stay inside `~/.openclaw/workspace`. Approved shell commands are not limited by this |
| `tools.elevated.enabled: false` | No way out of the sandbox from chat |
| `agents.defaults.sandbox.mode: non-main` | Group and channel sessions run in a container with no network. Your own main session runs on the host |
| `session.dmScope: per-channel-peer` | Each sender gets a separate conversation |

To let OpenClaw's file tools work on your projects:
`openclaw config set tools.fs.workspaceOnly false --strict-json`

Do not add skills from ClawHub without reading them first. A skill is code and
instructions that run with the agent's access.

## Daily use

| Task | Command |
|------|---------|
| Ask, and let the router choose | `ai "why does the login test fail"` |
| Force a task kind | `ai --role review "check the last commit"` |
| Image, PDF, audio or video | `ai -i shot.png "what is wrong with this layout"` |
| See the choice without running it | `ai --dry-run "..."` |
| Pick the agent yourself | `ai --agent codex --model gpt-6.3-astra "..."` |
| Never let an agent edit files | `ai --read-only "..."` |
| Pipe in context | `git diff \| ai --role review "any problems?"` (with no prompt words, the piped text is the prompt) |
| List the task kinds | `ai routes` |
| Check the whole setup | `ai doctor` |
| Update OpenClaw | `ai update openclaw` (topgrade does this too) |
| OpenClaw Control UI | `openclaw dashboard` |
| Hermes chat | `hermes`, or the desktop app |
| Connect an OpenClaw channel | `openclaw channels add`, then `openclaw pairing approve <channel> <code>` |
| Keep Hermes reachable from chat after reboot | `hermes gateway install` |

`ai doctor` checks: each program and its version, copies of a program that
shadow each other on the PATH, the OpenRouter key and its limit, expiry and
free-request counter, whether every model named in `routes.json` still exists,
the OpenClaw service and its models, and Hermes' provider and model. It exits 1
when it prints a warning.

The two chat agents overlap. A sensible split is Hermes for daily work, in its
app or terminal, and OpenClaw for channels and scheduled jobs. Do not connect
the same chat bot to both, or they will compete for its messages.

OpenClaw has one job switched on by default, a nightly memory consolidation at
03:00 that uses model calls. To turn it off:

```sh
openclaw config set plugins.entries.memory-core.config.dreaming.enabled false --strict-json
systemctl --user restart openclaw-gateway
```

To change the order or the models for a task kind, edit `routes.json` and run
`ai doctor`, which flags a model name that no longer exists.

## Update, back up, remove

`topgrade` updates all of it. Its steps for this chapter are: the system step
(`paru`, which carries the pacman copies of Claude Code, Codex, `agy`, Hermes and
topgrade itself), Claude Code plugins, Codex (`codex update`), Hermes
(`hermes update`, on the user copy), skills, and a custom step `OpenClaw` that
runs `ai update openclaw`.

`ai update openclaw` compares the installed and the latest version and does
nothing when they match. Otherwise it installs the new version with the system
Node, runs `openclaw config validate` against it, and restarts the gateway only
when the config is accepted. OpenClaw's own `openclaw update` is not used, since
its install path was not tested here.

| What | OpenClaw | Hermes |
|------|----------|--------|
| Back up | `openclaw backup create` | `hermes backup` |
| Remove | `openclaw uninstall --service --state --workspace`, then `npm uninstall -g --prefix ~/.local openclaw` | remove the two `hermes-agent` packages, then `~/.hermes` |

Backup archives contain credentials. Keep them out of this repository.

To undo the Hermes switch, copy the `config.yaml.bak-<date>` file that
`openrouter-activate` named back over `~/.hermes/config.yaml`.

## Known gaps

Items the owner has to decide, and things not verified.

- **Two copies of four programs.** `ai doctor` reports each. The first on the
  PATH wins.

  | Program | First on the PATH | Also installed |
  |---------|-------------------|----------------|
  | Claude Code | `~/.local/bin/claude`, the native install | pacman `claude-code` 2.1.353 |
  | Codex | `~/.local/bin/codex`, the standalone install | pacman `openai-codex` 0.179.0 |
  | `agy` | `~/.local/bin/agy`, 1.6.1 (it reported 1.5.32 at 13:40 and 1.6.1 at 13:58, so it appears to update itself) | pacman `antigravity-cli` 1.6.1 |
  | Hermes | `~/.local/bin/hermes`, a script for the copy under `~/.hermes`, v1.0.8 of 2026.9.24 | pacman `hermes-agent` v1.0.7 of 2026.12.18, which is what the running gateway uses |

  The Hermes copies are the one that matters: the command line and the gateway
  run different code on the same `~/.hermes` data. Topgrade's Hermes step
  updates the user copy and its system step updates the pacman copy. By date
  the pacman copy is the newer one. Removing a program's
  file in `~/.local/bin` makes the pacman copy the only one. Nothing was
  removed.
- **Hermes' Discord login fails** (HTTP 401, "Improper token"), so its gateway
  runs on Telegram and WhatsApp only. Make a new token in the Discord Developer
  Portal, put it in `~/.hermes/.env` as `DISCORD_BOT_TOKEN`, and run
  `hermes gateway restart`. The setting that turns Discord off was not found.
- **Hermes' two Mailspring entries get HTTP 401.** Both point at
  `http://127.0.0.1:2587/mcp` and send no token. Hermes accepts
  `${VAR}` in an MCP entry's `headers`. This was left broken on purpose: with a
  token, a bot that answers on Telegram and WhatsApp could read and send your
  mail. Add it only if you want that.
- **Hermes logs "GPT-Live: the ChatGPT sign-in is unavailable"** about 150 times
  in six minutes while its app is open. Its voice mode setting is `chained`; why the
  app still asks for GPT-Live was not found.
- **`~/.codex/config.toml` holds the Mailspring token in plain text.** Codex
  supports `bearer_token_env_var` for an HTTP MCP server, which keeps the value
  out of the file. Not changed.
- **The Node that the shell uses is 26.13.1**, and OpenClaw prints a security
  warning about it ("JSON.parse can corrupt memory on malformed input",
  CVE-2026-143945). The OpenClaw service runs on the system Node, which is newer.
- **The package installer rule lets the agents reach root.**
  `/etc/polkit-1/rules.d/49-cachyos-package-installer.rules` is installed, and
  polkit allows both chat agents' processes to use the installer's install
  actions with no password. The helper accepts `pacman --upgrade -- <file>`, and
  a package's install scripts run as root. Hermes' approval check passes that
  command unasked. OpenClaw is configured to ask before a command that is not on
  its allowlist. Checked on 2026-12-19 with `pkcheck` and the approval check; no
  install was run. `sudo rm` on the rule file closes this route.
- A passwordless `pacman` sudo rule was dropped on 2026-12-19 for the same
  reason. If it had been installed, remove it with
  `sudo rm /etc/sudoers.d/90-package-updates`.
- A Telegram pairing link for Nous's hosted bot was opened from Hermes. It was
  not checked whether pairing finished, and a process for it was still running
  on 2026-12-21.
- Claude Code and Codex are not routed through OpenRouter. They use their own
  sign-ins. Adding a wrapper that sets `ANTHROPIC_BASE_URL` for one run only
  would be allowed by the owner's rule against global exports, but it was not
  built or tested.
- The OpenClaw service starts when you log in, not at boot.
