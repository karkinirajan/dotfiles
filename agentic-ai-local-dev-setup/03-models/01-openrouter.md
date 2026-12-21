---
title: OpenRouter
topic: agentic-ai-local-dev-setup
chapter: "07"
last_verified: 2026-12-21
status: current
---

# OpenRouter

OpenRouter is the shared model layer. One key serves Hermes and OpenClaw, and the `ai` router sends its `quick` and `free` roles to Hermes, so those roles use it too. The scripts and the full tables are in [`05-ai/agents/`](../../05-ai/agents/README.md); this chapter explains how the pieces fit.

## The key

| Fact | Value on 2026-12-21 |
|---|---|
| How it was made | `openrouter-oauth.mjs`, through OpenRouter's sign-in flow (OAuth with a PKCE code verifier) |
| Spending limit | $10 |
| Expiry | 2027-01-20 |
| Account type | Free tier; no credits bought, so only `:free` models work |
| Stored in | `.env` at the root of this repository (git-ignored, mode 600), `~/.openclaw/.env`, `~/.hermes/.env` |

Nothing prints the key. `ai doctor` and the check script read it in-process. The key prefix is `sk-or-`, and `openrouter-activate` refuses a value without it.

To make a new key, run from the repository root:

```sh
node 05-ai/agents/openrouter-oauth.mjs start      # prints a link; open it and approve
node 05-ai/agents/openrouter-oauth.mjs finish CODE
```

The one-time code works once and lasts ten minutes. Do not start a new link while another is in use. The verifier file `.openrouter-pkce` is git-ignored.

## Presets

`openrouter-activate` stores a key, applies a preset to OpenClaw and Hermes, and restarts the OpenClaw gateway. It asks before it changes Hermes and saves Hermes' old `config.yaml` as `config.yaml.bak-<date>`.

```sh
openrouter-activate --key-file .env           # free preset (default), from the repository root
openrouter-activate --paid --key-file .env    # Sonnet preset, once credits are added
openrouter-activate                           # asks for the key, input hidden
```

| Preset | Text model | Fallback | Images |
|---|---|---|---|
| `--free` | `~z-ai/glm-latest:free` | `openrouter/free` | `nvidia/nemotron-3.5-super-vl:free`, then `google/gemma-4-31b-it:free` |
| `--paid` | `~anthropic/claude-sonnet-latest` | `~openai/gpt-terra-latest` | Sonnet itself |

The paid preset also sets Haiku for side tasks and turns on OpenClaw's memory search with `openai/text-embedding-3-small`. It needs credits.

## Model names

| Form | Meaning |
|---|---|
| `vendor/model` | One specific model |
| `vendor/model:free` | The free variant of that model |
| `~vendor/family-latest` | An alias that follows the newest model in a family, so the model and its price can change without a config change |
| `openrouter/free` | A router that picks a free model for you |
| `openrouter/auto` | A router that picks a model for the prompt; exists, not used here |

Prices, in US dollars per million tokens (input and output), read from OpenRouter's list on 2026-12-19 and 2026-12-21:

| Role | Model | Price |
|---|---|---|
| Free text | `~z-ai/glm-latest:free` | 0 |
| Free fallback | `openrouter/free` | 0 |
| Paid main | `~anthropic/claude-sonnet-latest` | 2.00 / 10.00 |
| Paid fallback | `~openai/gpt-terra-latest` | 1.00 / 5.00 |
| Short side tasks (paid) | `~anthropic/claude-haiku-latest` | 0.10 / 0.50 |
| Paid GLM, if the free one stays busy | `~z-ai/glm-latest` | 1.40 / 4.40 |
| OpenClaw memory search (paid) | `openai/text-embedding-3-small` | 0.020 input |

Prices change. `ai doctor` and `openrouter-check.mjs` read live data.

## Free-tier limits

From OpenRouter's documentation: 20 requests a minute, and 50 a day until you have bought $10 of credits, then 1000 a day. `ai doctor` shows today's counter (6 used, 44 left on 2026-12-21).

A free model can answer HTTP 429 even when the counter is low. If the body says `limit_source: upstream_provider_shared_pool`, the model's host is throttled for everyone. On 2026-12-21 free GLM did that from 13:29 until at least 13:38 and answered again at about 13:55. The configured fallback is meant for exactly this; it has not fired in a live run.

## Check a key

```sh
node --env-file-if-exists=.env 05-ai/agents/openrouter-check.mjs
ai doctor
```

The check script makes one real request (about $0.0001 on a paid model) and prints the balance, the serving model, the cost and live prices.

## Where it is used

| Consumer | How |
|---|---|
| Hermes | `model.provider openrouter`, `model.default`, `fallback_providers`, `auxiliary.vision.*` |
| OpenClaw | `agents.defaults.model`, `utilityModel`, `imageModel` in `openclaw.json` |
| `ai` router | `quick` and `free` roles call `hermes -z ... --provider openrouter -m MODEL` |
| Claude Code, Codex, `agy` | Not routed through OpenRouter; they use their own sign-ins |
