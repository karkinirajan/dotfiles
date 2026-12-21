---
title: The ai router
topic: agentic-ai-local-dev-setup
chapter: "09"
last_verified: 2026-12-22
status: current
---

# The `ai` router

`ai` picks an agent and a model for a prompt, runs it, and falls back to the next agent if it fails. It is one dependency-free Node file (Node 22 or newer), [`05-ai/agents/ai.mjs`](../../05-ai/agents/ai.mjs), linked to `~/.local/bin/ai`. The order of agents is data in [`routes.json`](../../05-ai/agents/routes.json).

```text
usage: ai [options] [--] PROMPT...
       ai routes | doctor | update openclaw

  --role ROLE      plan, code, ladder, review, vision, long, quick or free (default: chosen from the prompt)
  --agent NAME     skip routing: claude, codex, agy or hermes
  --model NAME     with --agent: the model that agent should use
  -i, --image FILE attach an image, PDF, audio or video file (repeatable)
  --check COMMAND  run COMMAND in a shell after an agent finishes; when it fails, the next
                   candidate continues from there and is shown the end of the output
  --read-only      never let an agent edit files
  -n, --dry-run    print the commands and run nothing
  -h, --help       this text

With no prompt, the prompt is read from standard input.
```

## Task kinds

`ai routes` prints this. `[read]` means the agent is asked not to edit; `[write]` means it may edit the workspace.

| Role | Used for | Order |
|---|---|---|
| `plan` | Design and trade-offs | Claude (opus) `[read]`, `agy` (`gemini-4-neon-high`) `[read]`, Codex (`gpt-6.3-astra`, high effort) `[read]`, Hermes (`~z-ai/glm-latest:free`) |
| `code` | Implementation, fixes, tests | Codex `[write]`, Claude (sonnet) `[write]`, `agy` (`gemini-4-neon-medium`) `[write]`, Hermes (free GLM) |
| `ladder` | Work a command can judge; only with `--role`, and needs `--check` | Claude (opus, low effort) `[write]`, Claude (opus, high effort) `[write]`, Codex (`gpt-6.3-astra`, high effort) `[write]` |
| `review` | Review of a diff or design | Claude (opus), Codex (`gpt-6.3-astra`, high effort), `agy` (`gemini-4-neon-high`), all `[read]`; the last two are second opinions from other model families |
| `vision` | Screenshots, diagrams, PDF, audio, video | `agy` (`gemini-4-neon-medium`), Claude (sonnet), Codex, all `[read]` |
| `long` | Very large inputs | `agy` (`gemini-4-neon-medium`) `[read]`, Hermes (free GLM); both take about a million tokens |
| `quick` | Short questions | Hermes (free GLM), Hermes (`openrouter/free`), `agy` (`gemini-4-neon-low`) `[read]`, Claude (haiku) `[read]`; free models first so subscription limits are kept for real work |
| `free` | Free models only | Hermes (free GLM), Hermes (`openrouter/free`) |

## How the role is chosen

The first matching rule wins, and `--role` overrides all of them. This is keyword and size matching, not a model classifier, so an unusual wording can land in the wrong role. Use `ai --dry-run "..."` to see the choice, and `--role` to force it.

| Order | Rule | Role |
|---|---|---|
| 1 | A file given with `-i`, or a path to an image, PDF, audio or video file in the prompt | `vision` |
| 2 | review, audit, critique, pull request, diff | `review` |
| 3 | plan, design, architect or architecture, strategy, trade-off, RFC, roadmap, approach | `plan` |
| 4 | "entire", "whole" or "all of" within 30 characters of repo, repository, codebase or log | `long` |
| 5 | implement, refactor, fix, bug, test, write, add, rename, migrate, debug, build, patch, deploy, update, edit, change, modify, create, remove, delete, rewrite, generate, install, configure, commit | `code` |
| 6 | Twelve words or fewer | `quick` |
| 7 | Anything else | `code` (the default role) |

Subcommands match exactly, so a prompt such as "update the readme" still routes as a prompt.

## Fallback

- The first agent in the route runs. If it exits non-zero, or is not installed, the next one runs.
- With `--check COMMAND`, an agent that exits 0 must also pass the check. If it fails, the next agent gets the task and the end of the output, and continues from the files as they are. If the check itself cannot run (exit 126 or 127), `ai` stops with exit 2. See [Token-efficient workflow](04-token-efficient-workflow.md).
- Pressing Ctrl-C ends everything with exit 130 and starts no other agent.
- If every agent fails, `ai` exits with an error code.
- An agent that cannot take the input is skipped: Hermes is not used when files are attached, because Hermes' image input did not finish in a test.
- Text an agent already printed before failing stays on the screen.

Exit codes are a safe signal because `claude -p`, `codex exec`, `agy -p` and `hermes -z` all exit 0 on success, and Hermes exits 2 on an HTTP 429.

## What it runs

| Agent | Command `ai` builds |
|---|---|
| Claude | `claude -p PROMPT --model MODEL`, plus `--permission-mode plan` for `[read]` and `--add-dir DIR` for each attached file |
| Codex | `codex exec --skip-git-repo-check -m MODEL -s read-only` or `-s workspace-write`, then the prompt, then `-i FILE...` |
| `agy` | `agy -p PROMPT --model MODEL --mode plan` for `[read]` or `--mode accept-edits` for `[write]` |
| Hermes | `hermes -z PROMPT --provider openrouter -m MODEL` |

## Multimodal input

| Input | How |
|---|---|
| Image | `ai -i shot.png "what is wrong with this layout"`. Gemini first, then Claude, then Codex. Image input was verified live through `agy`, `claude -p` and `codex exec` with a generated red square |
| PDF, audio, video | The same flag. Gemini is first; only images were tested through `agy` |
| A prompt on standard input | `git diff \| ai --role review "any problems?"`; with no prompt words, the piped text is the prompt |

## Change the order or a model

Edit [`routes.json`](../../05-ai/agents/routes.json), then run `ai doctor`, which flags a model name that no longer exists. The shape:

```json
{
  "default_role": "code",
  "roles": {
    "review": {
      "why": "Review. Claude first, then Codex and Gemini as second opinions.",
      "route": [
        { "agent": "claude", "model": "opus", "mode": "read" },
        { "agent": "codex", "mode": "read" }
      ]
    }
  },
  "rules": [
    { "role": "vision", "media": true },
    { "role": "review", "match": "\\b(review|audit|critique|pull request|diff)\\b" },
    { "role": "quick", "maxWords": 12 }
  ]
}
```

`agent` is one of `claude`, `codex`, `agy`, `hermes`. `model` is whatever that program accepts. `mode` is `read` or `write`. `effort` (Claude and Codex only) sets the reasoning effort. `connectors: false` starts Claude without the account connectors. `needsCheck` on a role refuses to run it without `--check`. A rule uses `media`, `match` (a regular expression) or `maxWords`. An unknown agent in a route is refused.

## `ai doctor`

Prints one line per check and exits 1 when it prints a warning.

- Each program and its version.
- Copies of a program that shadow each other on the `PATH`. On 2026-12-21 this reports four: Claude Code, Codex, `agy` and Hermes each exist as a user copy and a pacman copy.
- The OpenRouter key (from the environment or the repository `.env`, read in-process and never printed), its limit and expiry, and the free-request counter.
- Whether every model named in `routes.json` exists in OpenRouter's list and in `agy models`.
- The OpenClaw service and its models, and Hermes' provider and default model.

## `ai update openclaw`

Compares the installed and latest OpenClaw version and does nothing if they match. Otherwise it installs the new one into `~/.local` with the system Node, runs `openclaw config validate`, and restarts `openclaw-gateway.service` only if the config is accepted. `--dry-run` prints the steps. Topgrade runs this as its `OpenClaw` step.

## Environment overrides

| Variable | Effect |
|---|---|
| `AI_ROUTES_FILE` | Use another routes file |
| `OPENROUTER_BASE_URL` | Another OpenRouter API address, used by the tests |
| `AI_NPM` | The npm that `ai update openclaw` uses; default `/usr/bin/npm` |

## Tests and what was not exercised

[`tools/tests/test_ai_router.py`](../../tools/tests/test_ai_router.py) has 37 tests. They run on a `PATH` that holds only stand-in programs, so no test can reach a real agent. They cover role choice, media routing, fallback only on failure, an all-fail exit code, a missing agent being skipped, Ctrl-C giving 130, `--check` and its escalation, `--read-only`, `--agent`, standard input, `update openclaw` and `doctor` against a fake local server.

Run live on 2026-12-21: a quick question (Hermes with free GLM answered) and an image question (`agy` answered). On 2026-12-22 `ladder` ran live in a scratch repository: a failed check, one escalation, then a pass. Not run live: the `code` role, the Codex step of `ladder`, and a hop after an agent error.

## Limits

- Routing is by keyword, so unusual wording can pick the wrong role.
- The router passes no read-only flag to Hermes.
- Do not use `--role code` on a repository the current session is editing: two agents would write the same files.
