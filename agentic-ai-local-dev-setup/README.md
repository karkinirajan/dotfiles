---
title: Agentic AI local dev setup (hub)
topic: agentic-ai-local-dev-setup
chapter: "00"
last_verified: 2026-12-21
status: current
---

# Agentic AI local dev setup

This folder is the map of every AI tool on this workstation: the five agent programs (Claude Code, Codex, the Antigravity CLI `agy`, Hermes Agent and OpenClaw), the providers behind them, the `ai` router that chooses between them, the skills and MCP servers they load, the variables and files that configure them, and the terminal commands that drive them.

It explains and indexes. The working files stay where [`manifest.conf`](../manifest.conf) links them from, so reading or editing this folder cannot change the live setup. The tracked sources are [`05-ai/claude-code/`](../05-ai/claude-code/README.md), [`05-ai/agents/`](../05-ai/agents/README.md), [`05-ai/local-models/`](../05-ai/local-models/README.md) and [`01-system/topgrade/`](../01-system/topgrade/README.md).

Everything here was checked on 2026-12-21 unless a chapter marks it "not verified".

## The stack in one table

| Program                | What it is                                                              | Version seen                             | Models it uses                         | Chapter                                                 |
| ---------------------- | ----------------------------------------------------------------------- | ---------------------------------------- | -------------------------------------- | ------------------------------------------------------- |
| Claude Code            | Anthropic's coding agent, the main driver                               | 2.1.353                                  | Claude (Opus, Sonnet, Haiku)           | [02-agents/01](02-agents/01-claude-code.md)             |
| Codex                  | OpenAI's coding agent                                                   | 0.179.0                                  | `gpt-6.2-sol`, `gpt-6.3-astra`         | [02-agents/02](02-agents/02-codex.md)                   |
| `agy`                  | Antigravity CLI, Google's agent (there is no separate `gemini` program) | 1.6.1                                    | Gemini, and Claude Opus and Sonnet 5.5 | [02-agents/03](02-agents/03-antigravity-agy.md)         |
| Hermes Agent           | Chat and terminal agent with a messaging gateway                        | v1.0.8 (user copy), v1.0.7 (pacman copy) | Anything on OpenRouter; now free GLM   | [02-agents/04](02-agents/04-hermes-and-openclaw.md)     |
| OpenClaw               | Gateway for chat channels and scheduled jobs                            | 2026.12.16                               | Anything on OpenRouter; now free GLM   | [02-agents/04](02-agents/04-hermes-and-openclaw.md)     |
| `ai`                   | This repository's router over the four coding agents                    | linked from `05-ai/agents/ai.mjs`        | Chooses per task                       | [04-orchestration/01](04-orchestration/01-ai-router.md) |
| llama.cpp and `llmfit` | Local inference on the RX 6700 XT                                       | build 12823, llmfit 1.1.26               | Qwen3.5 9B (Q6_K)                      | [03-models/02](03-models/02-local-models.md)            |

Exact versions and owners of each copy are regenerated into [`inventory/tools.md`](inventory/tools.md).

## Contents

| Part             | Chapter                                                               | What it answers                                                |
| ---------------- | --------------------------------------------------------------------- | -------------------------------------------------------------- |
| 1. Foundations   | [Architecture](01-foundations/01-architecture.md)                     | How the pieces fit, and the rules the design follows           |
|                  | [Providers and accounts](01-foundations/02-providers-and-accounts.md) | Who supplies which model, how each is signed in, what it costs |
| 2. Agents        | [Claude Code](02-agents/01-claude-code.md)                            | Settings, plugins, subagents, commands, headless use           |
|                  | [Codex](02-agents/02-codex.md)                                        | Config, MCP servers, approvals, `codex exec`                   |
|                  | [Antigravity (`agy`)](02-agents/03-antigravity-agy.md)                | Models, modes, autonomy settings, data folders                 |
|                  | [Hermes and OpenClaw](02-agents/04-hermes-and-openclaw.md)            | The two chat-and-gateway agents on one key                     |
| 3. Models        | [OpenRouter](03-models/01-openrouter.md)                              | The shared key, presets, free limits, scripts                  |
|                  | [Local models](03-models/02-local-models.md)                          | llama.cpp, `llmfit`, ComfyUI, the retired Ollama recipe        |
| 4. Orchestration | [The `ai` router](04-orchestration/01-ai-router.md)                   | Task kinds, routing rules, fallback, `doctor`                  |
|                  | [Skills](04-orchestration/02-skills.md)                               | Where each agent loads skills from, and how to add one         |
|                  | [MCP servers](04-orchestration/03-mcp-servers.md)                     | Which tool servers each agent has                              |
|                  | [Token-efficient workflow](04-orchestration/04-token-efficient-workflow.md) | What fills the context, when more agents pay, check and escalate |
| 5. Reference     | [Variables and files](05-reference/01-variables-and-files.md)         | Every variable, path, link, service and port                   |
|                  | [Terminal commands](05-reference/02-terminal-commands.md)             | The commands, grouped by task                                  |
| 6. Operations    | [Setup from scratch](06-operations/01-setup-from-scratch.md)          | Rebuild this on a new machine, in order                        |
|                  | [Update and maintain](06-operations/02-update-and-maintain.md)        | Updates, backups, gates, refreshing this folder                |
|                  | [Security](06-operations/03-security.md)                              | Permissions, secrets, exposure, known risks                    |
|                  | [Troubleshooting](06-operations/04-troubleshooting.md)                | Symptoms seen on this machine, with causes and fixes           |

## Start here

| If you want to                                | Read                                                                                                       |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Ask a question and let the right agent answer | [The `ai` router](04-orchestration/01-ai-router.md), then [commands](05-reference/02-terminal-commands.md) |
| Send a screenshot, PDF, audio or video        | [Router, multimodal input](04-orchestration/01-ai-router.md)                                               |
| See the whole stack in one picture | [Flow diagram](01-foundations/diagrams/agent-stack-flow.svg) |
| Spend fewer tokens without losing quality | [Token-efficient workflow](04-orchestration/04-token-efficient-workflow.md) |
| Understand why a model was chosen or switched | [Architecture](01-foundations/01-architecture.md) and [router](04-orchestration/01-ai-router.md)           |
| Add credits or change the free preset         | [OpenRouter](03-models/01-openrouter.md)                                                                   |
| Run a model on your own GPU                   | [Local models](03-models/02-local-models.md)                                                               |
| Add a skill or an MCP server                  | [Skills](04-orchestration/02-skills.md), [MCP servers](04-orchestration/03-mcp-servers.md)                 |
| Rebuild the setup on a new machine            | [Setup from scratch](06-operations/01-setup-from-scratch.md)                                               |
| Find out what is risky                        | [Security](06-operations/03-security.md)                                                                   |
| Fix something that broke                      | [Troubleshooting](06-operations/04-troubleshooting.md)                                                     |

## Folder layout

```text
agentic-ai-local-dev-setup/
├── README.md                          this page: contents and reading order
├── 01-foundations/
│   ├── 01-architecture.md             layers, request path, design rules
│   ├── 02-providers-and-accounts.md   who supplies which models, how each is signed in
│   └── diagrams/agent-stack-flow.svg  generated flow diagram of the whole stack
├── 02-agents/
│   ├── 01-claude-code.md
│   ├── 02-codex.md
│   ├── 03-antigravity-agy.md
│   └── 04-hermes-and-openclaw.md
├── 03-models/
│   ├── 01-openrouter.md
│   └── 02-local-models.md
├── 04-orchestration/
│   ├── 01-ai-router.md
│   ├── 02-skills.md
│   ├── 03-mcp-servers.md
│   └── 04-token-efficient-workflow.md
├── 05-reference/
│   ├── 01-variables-and-files.md
│   └── 02-terminal-commands.md
├── 06-operations/
│   ├── 01-setup-from-scratch.md
│   ├── 02-update-and-maintain.md
│   ├── 03-security.md
│   └── 04-troubleshooting.md
├── inventory/                         generated from the live machine, never edited by hand
│   ├── tools.md  skills.md  claude-plugins-agents.md
│   └── mcp-servers.md  local-models.md  configs.md
└── scripts/
    ├── snapshot.py                    regenerates inventory/
    └── flow_diagram.py                regenerates the flow diagram
```

## Where the working files live

| Topic                                                           | Tracked in this repository                                                                      | Live location                                                                                               |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Claude Code settings, instructions, subagents, commands, skills | [`05-ai/claude-code/`](../05-ai/claude-code/README.md)                                          | `~/.claude/` (links)                                                                                        |
| `ai` router and its routes                                      | [`05-ai/agents/ai.mjs`](../05-ai/agents/ai.mjs), [`routes.json`](../05-ai/agents/routes.json)   | `~/.local/bin/ai` (link)                                                                                    |
| OpenRouter key and presets                                      | [`05-ai/agents/`](../05-ai/agents/README.md)                                                    | `~/.local/bin/openrouter-activate` (link), key files in `.env`                                              |
| OpenClaw settings                                               | [`05-ai/agents/openclaw/openclaw.json`](../05-ai/agents/openclaw/openclaw.json)                 | `~/.openclaw/openclaw.json` (seed copy)                                                                     |
| llama.cpp wrappers, aliases                                     | [`05-ai/local-models/`](../05-ai/local-models/README.md), [`.zshrc`](../03-terminal/zsh/.zshrc) | `~/.local/bin/llama-server`, `~/.local/bin/llama-cli` (links)                                               |
| Update run                                                      | [`01-system/topgrade/topgrade.toml`](../01-system/topgrade/topgrade.toml)                       | `~/.config/topgrade.toml` (link)                                                                            |
| Codex, `agy`, Hermes configs                                    | not tracked (they hold paths, tokens or are rewritten by the program)                           | `~/.codex/`, `~/.gemini/`, `~/.hermes/`; sanitized copies in [`inventory/configs.md`](inventory/configs.md) |

## Keeping this folder true

[`scripts/snapshot.py`](scripts/snapshot.py) rewrites everything under `inventory/` from the live machine. It replaces secrets, the home directory, host names and the list of trusted project paths before writing. Tests for that are in [`tools/tests/test_agentic_snapshot.py`](../tools/tests/test_agentic_snapshot.py).

```sh
python3 agentic-ai-local-dev-setup/scripts/snapshot.py
```

The chapters are written by hand from what was observed. When a chapter and the inventory disagree, the inventory is newer.
