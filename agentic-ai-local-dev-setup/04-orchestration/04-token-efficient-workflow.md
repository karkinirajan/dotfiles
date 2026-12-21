---
title: Token-efficient multi-agent workflow
topic: agentic-ai-local-dev-setup
chapter: "12"
last_verified: 2026-12-22
status: current
---

# Token-efficient multi-agent workflow

What this setup was missing, measured on this machine and checked against current sources on 2026-12-22. The short version: more agents is not the gap. The gaps are a very large starting context, sessions that run too long, and no automatic check that decides when to use a stronger model.

## What was measured here

| Finding | Number | How it was read |
|---|---|---|
| Context before the first word of work, all account connectors loaded | 153,044 and 185,578 tokens in two runs | `claude -p` with a one-word task, Sonnet |
| The same, when the connectors had not all loaded in time | 89,691 and 93,941 tokens | The first two runs; connectors load in the background, so the start varies |
| The same, only the 11 connectors in regular use | 92,331 tokens, twice | With `deniedMcpServers`, see below |
| The same, no account connectors | 55,293 tokens, twice | `ENABLE_CLAUDEAI_MCP_SERVERS=false` |
| Account connectors connected, and ever called | 55 connected, 13 called | `claude mcp list`; 187 transcripts from 2026-10-29 to 2026-12-21 |
| Share of main-session spend in the single longest session | 42.4% (1,262 turns) | `agent-cost`, since 2026-12-08 |
| Spend on turns that came back to an expired cache | 13.1% of main-session spend, 28 of 29 turns after more than an hour | The same report |
| Turns that made only one tool call | 69.9% of main-session turns | The same report |

The one-word test is a small sample. `agent-cost` weights a cache read at 0.1 of the input price, while Anthropic lists 0.05 for Opus 5.5 and Sonnet 5.5, so read its shares as approximate.

## What the evidence says

| Question | Answer | Source |
|---|---|---|
| Do more agents save tokens? | Only for work larger than one context window, or routine work with a long cost tail. For one dependent chain, a single strong model at lower effort won in every case Anthropic measured on earlier models | [Anthropic, cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) |
| What is the cheapest way to keep quality? | Start at low effort and re-run only the failures at high effort: about 97% solved for about $0.17 a task, against 95.3% for $0.29 with everything at high (Opus 5.5, a SWE-bench Pro subset). It needs a check that can fail | The same page |
| Is a cheaper model cheaper? | Not by much once failures count: Opus 5.5 at low cost about 7% more per solved task than Sonnet 5.5 at its default, with about the same share solved | The same page |
| What drives the bill? | Turns. Turn count explained 84% of the variance in log cost over 600 runs, and the size of tool output 4%. Output compressors target the small part | [TurnCost](https://arxiv.org/abs/2610.15093) |
| Which way should a handoff go? | From the strong model to the cheap one, once, at a good moment. Cheap to strong mostly did not pay in that study. `ladder` differs: it keeps the same strong model, changes its effort, and moves up only on a failed check | [AgentBaton](https://arxiv.org/abs/2610.35959) |
| Is multi-agent better at equal thinking budget? | Not on multi-hop reasoning: one agent matched or beat the groups | [Tran and Kiela](https://arxiv.org/abs/2604.02460) |
| How should savings be measured? | Cost per solved task, with cache reads counted, on more than one kind of task | [Six Pitfalls](https://arxiv.org/abs/2612.15434) |

No study was found that tests Claude Code, Codex and Gemini routed together. For this exact mix, your own results are the only evidence. The four papers are preprints, read as abstracts only.

## Gaps and their state

| Gap | State |
|---|---|
| Nothing checked an agent's work before `ai` accepted it | **Closed.** `ai --check COMMAND`, see below |
| No low-effort-first route | **Closed.** `ai --role ladder` |
| Account connectors fill most of a fresh context | **Closed.** The lean list is in `settings.json` since 2026-12-22 |
| Long sessions and cold returns | Habit, see below |
| `review` runs one reviewer. Codex and Gemini run only if Claude fails, so there is no second opinion by default | Ask for it on risky changes, see below |
| `AGENTS.md` and `GEMINI.md` told every agent to use `graft`, which was not installed | **Closed.** Removed on 2026-12-22, with its skill |
| Codex ran an older model at high effort for everything | **Closed.** `gpt-6.2-sol` at its default effort for everyday work, `gpt-6.3-astra` at high effort for plan, review and the last `ladder` step, as [OpenAI suggests](https://developers.openai.com/codex/models) |
| No test set for the routes | Open. Ten real tasks with a check each would show whether a route change helps |

## Check, then escalate

```sh
ai --role ladder --check "npm test" "fix the failing login test"
ai --check "uv run pytest tests/test_auth.py -q" "fix the token refresh bug"
```

1. The first agent works. `ladder` starts with Opus at low effort.
2. `ai` runs the check itself in the current folder. If it passes, the run ends.
3. If it fails, the next agent gets the task, the check and the end of its output (at most 60 lines), and continues from the files as they are. `ladder` goes to Opus at high effort, then Codex, so the last attempt comes from another model family.
4. If no agent passes the check, `ai` exits 1.

The saving is only as good as the check: one that passes bad work accepts bad work. Without a useful check, use the normal roles. `ladder` starts Claude without account connectors, so it suits code, not mail or cloud consoles.

It was run live once in a scratch repository: the low-effort attempt failed the check, the high-effort attempt was given the error and passed it, in 29 seconds.

## Daily use

| Situation | Do |
|---|---|
| Ordinary coding | One Claude Code session, Opus at medium effort. Raise the effort for a hard step before adding agents |
| A task a command can judge | `ai --role ladder --check ...` |
| A new, unrelated task | `/clear`. Do not continue yesterday's session: after an hour idle, the whole context is written to the cache again |
| A long task that must continue tomorrow | Save a short handoff note, `/clear`, and start from the note |
| Large searches, logs, test runs | A subagent, so the output stays out of the main context. It protects the context; it does not make the work free |
| Work larger than one context | Split it, one subagent per part, Sonnet below Opus |
| A risky change (security, money, data loss) | Add a reviewer from another family: `ai --agent codex --read-only "review the uncommitted changes"` |
| Several edits at once | One git worktree per agent |
| Before switching model, effort or MCP servers | Do it at the start or right after `/compact`. A change mid-session can rebuild the cache ([what breaks it](https://code.claude.com/docs/en/prompt-caching)) |

## The lean connector list

`deniedMcpServers` in [`settings.json`](../../05-ai/claude-code/settings.json) blocks the connectors that are not used, in every session. It keeps Supabase, Firecrawl, Exa, Vercel, Cloudflare, Neon, Unsplash, Upwork, AWS, Hugging Face and Resend. It blocks 44: 42 that were never called, the account copy of Context7 (the plugin provides the same tools) and the Cloudflare Developer Platform server, which announces itself as deprecated. Gmail, Slack, Notion, Google Drive and GitHub are among the blocked ones. To bring one back, delete its entry and start a new session. Nothing was removed from the claude.ai account.

## Looked at and left out

| Idea | Why not |
|---|---|
| Claude Code's advisor | Deprecated; it turns off for subscriptions on [2027-01-05](https://code.claude.com/docs/en/advisor). Anthropic measured about 2.1 times the cost for a gain near noise |
| Agent teams by default | About [7 times the tokens](https://code.claude.com/docs/en/costs) when teammates run in plan mode |
| Tool-output compressors | They target the 4%, and can hide the line that matters |
| A model that classifies each prompt | An extra call on every prompt, with no evidence for this mix. `--role` is exact and free |
| The local 9B model as a coding step | No agent uses it, and it was not tested for this. It stays for offline and private text |

## Measure again

```sh
ccusage daily --breakdown
claude -p "Reply with the single word ok." --model sonnet --output-format json
```

`ccusage` reads Claude Code, Codex, `agy` and Hermes in one report; it has no price for some models and leaves them out of the cost. In the second command, add the three input counts under `usage` to get the starting context. Inside Claude Code, `/usage` and `/context` show the same per session, and the `delegate:agent-cost` skill gives the full report.
