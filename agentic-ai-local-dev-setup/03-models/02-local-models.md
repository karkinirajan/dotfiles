---
title: Local models
topic: agentic-ai-local-dev-setup
chapter: "08"
last_verified: 2026-12-21
status: current
---

# Local models

Models that run on this machine, with no network and no account. The tracked pieces are in [`05-ai/local-models/`](../../05-ai/local-models/README.md); the retired Ollama recipe is in [`05-ai/ollama/`](../../05-ai/ollama/README.md).

## Hardware

| Part | Value |
|---|---|
| CPU | AMD Ryzen 5 5600, 6 cores and 12 threads |
| Memory | 32 GiB DDR4 |
| GPU | XFX Radeon RX 6700 XT (Navi 22, RDNA2, gfx1031), 12 GiB VRAM, `amdgpu` |
| Swap | `/dev/zram0`, 31.3 GiB |

## Pieces

| Piece | Where | Tracked |
|---|---|---|
| llama.cpp binaries, build 12823 (commit `3ab385146`) | `~/.local/share/llama.cpp/` | No, downloaded builds |
| `llama-server` and `llama-cli` wrappers | `~/.local/bin/` | [`llama-server.sh`](../../05-ai/local-models/llama-server.sh), [`llama-cli.sh`](../../05-ai/local-models/llama-cli.sh), linked by `manifest.conf` |
| `llmfit` 1.1.26, model fitter and runner | pacman package `llmfit` | Package list only |
| Model file | `~/.cache/llmfit/models/Qwen3.5-9B-Q6_K.gguf`, 7.0 GB | No |
| ComfyUI | `~/ComfyUI/`, its own clone and virtualenv | No |
| ComfyUI launcher | `~/ComfyUI/run-wan.sh` | [`comfyui-run-wan.sh`](../../05-ai/local-models/comfyui-run-wan.sh), a reference copy |

## What the wrappers add

Both wrappers add flags unless you pass your own: `-fit off`, `-fa on`, `-rea $LLAMA_REASONING` (default `off`), `-ctk q8_0` and `-ctv q8_0`; the server also gets `-np 1`. `llama-cli` also drops `-cnv`. The wrappers skip the extras for `--version`, `--help` and `--list-devices`.

## Shell aliases

From [`.zshrc`](../../03-terminal/zsh/.zshrc):

| Alias | Runs |
|---|---|
| `qwen` | `llmfit run Qwen3.5-9B-Q6_K -c 16384` |
| `qwen-think` | The same with `LLAMA_REASONING=on` |
| `qwen-server` | `llama-server -m ~/.cache/llmfit/models/Qwen3.5-9B-Q6_K.gguf -ngl 99 -np 1 -c 32768 -ctk q8_0 -ctv q8_0 --port 8080` |
| `wan`, `comfy` | `~/ComfyUI/run-wan.sh` |

## Backend: Vulkan

`llama-server --list-devices` reports `Vulkan0: AMD Radeon RX 6700 XT (RADV NAVI22)`, 12288 MiB. This build runs on Vulkan, not ROCm.

A live check on 2026-12-21, using the wrapper on a spare port (18080) so the usual port 8080 was untouched:

| Step | Result |
|---|---|
| Start `Qwen3.5-9B-Q6_K.gguf` with `-ngl 99 -c 4096` | `/health` returned `{"status":"ok"}` after about 8 seconds |
| `GET /v1/models` | Listed the model file |
| `POST /v1/chat/completions`, "Reply with the single word ok", `max_tokens` 16 | Answered `ok`, 2 completion tokens |
| Stop | The process was stopped by its pid; nothing was left listening |

The server speaks an OpenAI-style HTTP API on `/v1/chat/completions`. That reply is a smoke test, not a benchmark, and no speed figure is recorded.

Stability on long prompts is not tested for this build. A 2026-09-23 record in [`05-ai/ollama/claude-code-bench/`](../../05-ai/ollama/claude-code-bench/README.md) found Ollama's Vulkan backend crashed (`device lost`) on prompts of 24k to 33k tokens while ROCm passed. That concerned Ollama 0.34.3, not this llama.cpp build, but `qwen-server` uses `-c 32768`, so treat very long prompts with care until they are tested.

## ROCm override

[`.zshrc`](../../03-terminal/zsh/.zshrc) exports `HSA_OVERRIDE_GFX_VERSION=10.3.0` globally, for PyTorch work. It makes `rocminfo` report gfx1030, and the ComfyUI launcher sets its own ROCm overrides.

## `llmfit`

`llmfit` detects RAM, CPU and GPU and scores models for fit.

| Command | Does |
|---|---|
| `llmfit system` | Show detected hardware |
| `llmfit fit`, `llmfit recommend` | Models that fit this machine; `recommend` prints JSON |
| `llmfit search`, `llmfit info`, `llmfit diff` | Look up and compare models |
| `llmfit hf-search`, `llmfit download` | Find and download GGUF files from Hugging Face |
| `llmfit run` | Run a downloaded model with `llama-cli` or `llama-server` |
| `llmfit plan`, `llmfit storage`, `llmfit concurrency` | Hardware and disk planning |
| `llmfit bench`, `llmfit serve`, `llmfit cluster` | Benchmark, REST API for scheduling, remote GPU config |

Global flags include `--json`, `--memory`, `--ram` and `--profile`.

## Ollama (retired)

Ollama and the ROCm libraries were removed on 2026-11-12; no model was installed and nothing connected to it. The recipe (ROCm and Vulkan backends, systemd drop-ins, the benchmark harness) stays in `05-ai/ollama/`. `.zshrc` still exports `OLLAMA_HOST` and `OLLAMA_DEFAULT_MODEL`, and defines its aliases only when the `ollama` program exists.

One rule survives from that work: any local Ollama benchmark or end-to-end run uses a Modelfile alias (`cc-local`, `cc-fast`, `ccb-*`), never the bare tag, so the context length is never silently the server default.

## Connecting an agent to the local model

Not configured. Options, none tested here:

- Codex lists `--oss` and `--local-provider` for local providers.
- Claude Code was wired to a local Ollama model as a second endpoint in the unfinished bench folder, without touching plain `claude`. Setting `ANTHROPIC_BASE_URL` for one run only would respect the rule against exporting it globally.
- Hermes and OpenClaw have commands that manage the default model and provider (`hermes model`, `openclaw models`).

The endpoint to point them at is `http://127.0.0.1:8080/v1` when `qwen-server` is running.
