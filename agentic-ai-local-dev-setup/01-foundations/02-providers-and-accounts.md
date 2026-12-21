---
title: Providers and accounts
topic: agentic-ai-local-dev-setup
chapter: "02"
last_verified: 2026-12-21
status: current
---

# Providers and accounts

A provider is whoever serves a model. An account is how you are allowed to call it. This chapter lists both, what each agent can reach, and where each credential lives. It never contains a credential.

## Providers

| Provider | Supplies | Reached through | Signed in with | Credential kept in |
|---|---|---|---|---|
| Anthropic | Claude Opus, Sonnet, Haiku | Claude Code; `agy` lists Claude Opus 5.5 and Sonnet 5.5 too; OpenRouter (paid preset) | Claude Code's own login | Managed by Claude Code itself |
| OpenAI | Codex models `gpt-6.2-sol` (default) and `gpt-6.3-astra` | Codex; OpenRouter (paid fallback `~openai/gpt-terra-latest`) | Codex's own login (`codex login`) | Managed by Codex itself |
| Google | Gemini Neon, Carbon, Helium and Hydrogen families | `agy` | `agy login` | Managed by `agy` itself |
| OpenRouter | One key to many models; free `:free` models | Hermes, OpenClaw, and the `ai` router's Hermes entries | A key made by `openrouter-oauth.mjs` | `.env` in this repository (git-ignored, mode 600), `~/.openclaw/.env`, `~/.hermes/.env` |
| Z.ai (via OpenRouter) | GLM, the default text model | OpenRouter | The OpenRouter key | The same |
| NVIDIA and Google (via OpenRouter) | Free vision-capable models: `nvidia/nemotron-3.5-super-vl:free`, `google/gemma-4-31b-it:free` | OpenRouter | The OpenRouter key | The same |
| Nous Portal | Hermes' provider before the OpenRouter switch on 2026-12-21 | Hermes | Hermes' own login | Managed by Hermes itself |
| Local weights | Qwen3.5 9B (Q6_K) | `llama-server` on this machine | Nothing | A 7.0 GB file in `~/.cache/llmfit/models/` |

Plan tiers, prices of the Anthropic, OpenAI and Google subscriptions and their renewal dates are not recorded in this repository.

## Which agent can use which models

| Agent | Models it can reach | Currently set to |
|---|---|---|
| Claude Code | Claude only; `--fallback-model` and `--model` pick among Claude models | Account default, with per-model effort in `settings.json` (Sonnet 5.5 xhigh, Opus 5.5 medium) |
| Codex | OpenAI models | `gpt-6.2-sol` at its default effort; `ai` asks for `gpt-6.3-astra` at high effort for plan, review and the last `ladder` step |
| `agy` | Gemini families, plus Claude Opus 5.5 and Sonnet 5.5 (listed by `agy models`) | Router uses `gemini-4-neon-high`, `-medium` and `-low` |
| Hermes | Any OpenRouter model, or Nous Portal | OpenRouter, `~z-ai/glm-latest:free`, fallback `openrouter/free` |
| OpenClaw | Any OpenRouter model | The same, set in `agents.defaults` |
| `llama-server` | The one local GGUF | Not connected to any agent |

`agy models` is the live list. On 2026-12-21 it returned 23 entries: Gemini Neon, Carbon, Helium and Hydrogen at several effort levels, two Orchestrator entries, and Claude Opus 5.5 and Sonnet 5.5 at low, medium and high. The router does not use the Claude entries, since Claude Code is the better route to those models.

## Cost state on 2026-12-21

| Route | Cost |
|---|---|
| Claude Code, Codex, `agy` | Covered by their own sign-ins; no per-token cost seen from this machine |
| OpenRouter free models | 0, limited to 20 requests a minute and 50 a day until $10 of credits are bought, then 1000 a day |
| OpenRouter paid models | Not in use. The account has no credits, and the key has a $10 spending limit and expires on 2027-01-20 |
| Local model | Electricity only |

Free models may log prompts. That was not looked up, so check a model's terms before an agent reads mail, secrets or client code through one. See [Security](../06-operations/03-security.md).

## Remote tool servers that need their own sign-in

These are not model providers, but agents reach them over the network and each needs its own authorization: Cloudflare (`https://mcp.cloudflare.com`) and Vercel (`https://mcp.vercel.com`) from Codex and Hermes, and Context7 (`https://mcp.context7.com/mcp`) from `agy`. The list per agent is in [MCP servers](../04-orchestration/03-mcp-servers.md).

## Rules that apply to every provider

- A key never goes on a command line, in a shell rc file, or in a commit. Scripts here read it from a file or from standard input.
- `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_API_KEY` are never exported globally.
- A paid call that returned HTTP 402 is not retried. Add credits first.
- A throttled free model (HTTP 429 with `limit_source: upstream_provider_shared_pool`) is a host problem, not an account limit. See [Troubleshooting](../06-operations/04-troubleshooting.md).
