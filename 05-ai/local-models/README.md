---
title: Local models (llama.cpp, llmfit, ComfyUI)
part: "05"
chapter: "03"
topic: local-models
last_verified: 2026-12-09
status: current
---

# Local models

How local inference is run on this workstation now that Ollama is not installed
([`../ollama/`](../ollama/README.md) is the older recipe).

| Piece | Where it lives | Tracked here |
|---|---|---|
| llama.cpp binaries | `~/.local/share/llama.cpp/` | no (downloaded builds) |
| `llama-server`, `llama-cli` wrappers | `~/.local/bin/` | [`llama-server.sh`](llama-server.sh), [`llama-cli.sh`](llama-cli.sh), linked by [`manifest.conf`](../../manifest.conf) |
| `llmfit` (model fitting and runner) | pacman package `llmfit` | package snapshot only |
| Models | `~/.cache/llmfit/models/` | no |
| ComfyUI | `~/ComfyUI/` (its own clone and virtualenv) | no, only its launcher |
| ComfyUI launcher | `~/ComfyUI/run-wan.sh` | [`comfyui-run-wan.sh`](comfyui-run-wan.sh), a reference copy |

The `qwen`, `qwen-think`, `qwen-server`, `wan` and `comfy` aliases are in
[`../../03-terminal/zsh/.zshrc`](../../03-terminal/zsh/.zshrc).

## The wrappers

Both add flags unless you pass your own: `-fit off`, `-fa on`, `-rea $LLAMA_REASONING`
(default `off`), `-ctk q8_0`, `-ctv q8_0`, and for the server `-np 1`. `llama-cli` also
drops `-cnv`.

## ComfyUI launcher

The reference copy sets the ROCm overrides for the RX 6700 XT before starting ComfyUI.
It is not linked on purpose: a link inside `~/ComfyUI/` would create that directory on a
new machine and block cloning ComfyUI into it. After cloning, copy it back:

```sh
cp 05-ai/local-models/comfyui-run-wan.sh ~/ComfyUI/run-wan.sh
```
