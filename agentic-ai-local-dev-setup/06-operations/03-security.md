---
title: Security
topic: agentic-ai-local-dev-setup
chapter: "17"
last_verified: 2026-12-21
status: current
---

# Security

What each agent may do, where secrets live, what is exposed, and the risks that are known and open. Items for the owner to decide are collected at the end.

## What each agent may do on its own

| Agent | Posture on 2026-12-21 |
|---|---|
| Claude Code | `defaultMode: auto`, where an automated check reviews tool calls. 17 deny rules block `sudo`, `git push`, `pull`, `fetch`, `remote` and `config --global` (also in `-C` and `-c` forms) and reads of `./.env`, `./.env.*` and `~/.claude/.credentials.json`. Its sandbox is off (`sandbox.enabled: false`, `allowUnsandboxedCommands: true`) |
| Codex | Sandbox chosen per call (`read-only` or `workspace-write` from the router). Mail and GitHub write tools are set to `approve`. 8 trusted projects |
| `agy` | The most permissive: turbo preset, eager command execution, no terminal sandbox, files outside the workspace reachable. The router adds `--mode plan` for read-only roles |
| Hermes | `approvals.mode: smart`. Reachable from Telegram and WhatsApp |
| OpenClaw | Loopback only with token auth, `tools.exec.mode: ask`, elevated tools off, non-main sessions in a container with no network. See [Hermes and OpenClaw](../02-agents/04-hermes-and-openclaw.md) |

The git rules are standing instructions: no AI attribution in any commit, and agents never run remote git commands; they hand the exact command to the owner. Claude Code's deny list enforces the second half.

## Where secrets live

| Secret | Location | Protection |
|---|---|---|
| OpenRouter key | `.env` at the repository root | Mode 600, git-ignored (`/.env`, `/.env.*`) |
| OpenRouter key copies | `~/.openclaw/.env`, `~/.hermes/.env` | Written by `openrouter-activate`; nothing prints them |
| OpenClaw gateway token | `~/.openclaw/.env` | Generated at install |
| Discord, Telegram and other bot tokens | `~/.hermes/.env` | Owner-managed |
| Claude Code, Codex, `agy` sign-ins | Each program's own store | Managed by the program |
| Mailspring MCP token | `~/.codex/config.toml`, in plain text | Not protected; see below |
| Backup archives | Wherever `backup create` writes them | Contain credentials; keep out of the repository |

Rules the scripts follow: a key never goes on a command line, `ai doctor` reads it in-process and shows only its limit, expiry and counter, and `snapshot.py` replaces secrets, the home directory, host names and trusted project paths before it writes. `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_API_KEY` are never exported globally.

## What is reachable from the network

| Address | Exposure |
|---|---|
| `127.0.0.1:18789`, `[::1]:18789` | OpenClaw gateway; loopback only, not announced by mDNS |
| `127.0.0.1:2587` | Mailspring MCP; loopback only |
| `127.0.0.1:8080` | `llama-server`, only while running |
| Telegram, WhatsApp | Hermes' gateway makes outbound connections and takes messages from those apps |

Of the ports in this table, the two found listening on 2026-12-21 (18789 and 2587) were bound to loopback only. A full scan of every listening port was not made.

## Data that leaves the machine

- Prompts to Claude Code, Codex and `agy` go to Anthropic, OpenAI and Google under each account's terms.
- Prompts to OpenRouter go to OpenRouter and the model's host. Free models may log prompts; this was not looked up.
- **The `quick` role sends short prompts to free models first.** A twelve-word prompt that contains a secret or client code goes to free GLM unless you pass `--agent` or `--role`. The same holds for the Hermes entries in `long` and `free`.
- The local model sends nothing anywhere.

## Known risks, open

| Risk | Detail | Fix, for the owner |
|---|---|---|
| Codex config holds a token in plain text | `~/.codex/config.toml` has the Mailspring token in `http_headers`. It appeared once in the output of a session on 2026-12-21, so treat it as exposed to that transcript | Move it to `bearer_token_env_var`, and rotate the token if the transcript matters |
| Package installer rule reaches root | `/etc/polkit-1/rules.d/49-cachyos-package-installer.rules` lets both chat agents' processes use the installer's install actions without a password, and a package's install scripts run as root. Checked on 2026-12-19 with `pkcheck`; no install was run | `sudo rm /etc/polkit-1/rules.d/49-cachyos-package-installer.rules` |
| Passwordless pacman sudo rule | Dropped on 2026-12-19. If it was ever installed | `sudo rm /etc/sudoers.d/90-package-updates` |
| Hermes can send mail if given the Mailspring token | The two Hermes entries are unauthenticated on purpose | Decide whether a chat-reachable agent should have mail |
| `agy` runs with turbo settings | See the table above | Lower `permissionPreset` and `autoExecutionPolicy` if unattended runs are not needed |
| Claude Code sandbox is off | `allowUnsandboxedCommands: true` | Turn `sandbox.enabled` on if a project needs it |
| The shell's Node is 26.13.1 | OpenClaw warns: "JSON.parse can corrupt memory on malformed input" (CVE-2026-143945). The OpenClaw service runs on the system Node, which is newer | Update the nvm Node |
| Free-model logging | Not checked per model | Read each model's terms before sending sensitive input |
| Third-party skills and MCP servers | A skill is code and instructions that run with the agent's access | Read before installing; do not add ClawHub skills unread |
| Hermes Telegram pairing | A pairing link for Nous's hosted bot was opened from Hermes; whether pairing finished was not checked, and its process was still running | Check and close it |
| Duplicate installs | Two copies each of four programs | Pick one per program |

## Quick audit

```sh
ai doctor
openclaw security audit
./install.sh status
ss -ltn
```

Expect `ai doctor` to warn only about the four duplicate installs, and `ss` to show OpenClaw on loopback only.
