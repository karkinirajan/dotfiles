#!/usr/bin/env python3
"""Draw 01-foundations/diagrams/agent-stack-flow.svg, the flow of the whole stack.

The route table in part 1 is read from 05-ai/agents/routes.json, so a changed
route shows up after a re-run. Everything else is text in this file, taken from
the chapters of this folder.

    python3 agentic-ai-local-dev-setup/scripts/flow_diagram.py

Standard library only.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
ROUTES = HUB.parent / "05-ai" / "agents" / "routes.json"
OUT = HUB / "01-foundations" / "diagrams" / "agent-stack-flow.svg"

W, H = 2350, 3080 + 124
DROP = 124  # parts 2 and 3 were drawn for six role rows; the ladder row pushes them down
INK, MUTED, LINE, ACCENT = "#1b2430", "#4d5967", "#55616f", "#0b66c3"
# agent: (label, fill, stroke)
AGENTS = {
    "claude": ("Claude Code", "#fde5d8", "#b9501f"),
    "codex": ("Codex", "#d8f1e4", "#1c7a52"),
    "agy": ("agy (Gemini)", "#dce8fc", "#2a5fbd"),
    "hermes": ("Hermes", "#eadff9", "#6a3db3"),
    "openclaw": ("OpenClaw", "#fbdce4", "#ae2849"),
    "local": ("Local model", "#e4e8ec", "#46525f"),
}
RULES = {
    "vision": ["image, PDF, audio", "or video file?"],
    "review": ["review, audit, critique,", "pull request, diff?"],
    "plan": ["plan, design, strategy,", "trade-off, RFC...?"],
    "long": ["entire / whole / all of", "a repo, codebase or log?"],
    "code": ["fix, test, write, add,", "build, update...?"],
}
out: list[str] = []


def text(x, y, s, size=14, weight=400, fill=INK, anchor="middle"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')


def lines(cx, cy, rows, size=14, lead=19, bold_first=False, fill=INK):
    y = cy - (len(rows) - 1) * lead / 2 + size * 0.35
    for i, row in enumerate(rows):
        head = bold_first and i == 0
        text(cx, round(y + i * lead, 1), row, size + (2 if head else 0), 700 if head else 400, fill)


def box(x, y, w, h, rows, fill="#ffffff", stroke=LINE, bold_first=True, dash=False, size=14):
    extra = ' stroke-dasharray="7 5"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="1.8"{extra}/>')
    lines(x + w / 2, y + h / 2, rows, size, bold_first=bold_first)


def diamond(cx, cy, w, h, rows):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    out.append(f'<polygon points="{pts}" fill="#fff6d6" stroke="#94700a" stroke-width="1.8"/>')
    lines(cx, cy, rows, 14, 18)


def path(points, colour=LINE, arrow=True, dash=False, width=2.0, halo=False):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    if halo:  # a gap in the line underneath, so a crossing does not read as a join
        out.append(f'<path d="{d}" fill="none" stroke="#ffffff" stroke-width="9"/>')
    marker = f' marker-end="url(#{"accent" if colour == ACCENT else "arrow"})"' if arrow else ""
    extra = ' stroke-dasharray="7 5"' if dash else ""
    out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}"{extra}{marker}/>')


def label(x, y, s, anchor="middle", fill=MUTED):
    text(x, y, s, 13, 600, fill, anchor)


def panel(y, h, title, sub):
    out.append(f'<rect x="14" y="{y}" width="{W - 28}" height="{h}" rx="14" fill="none" '
               f'stroke="#c5ccd4" stroke-width="1.5"/>')
    text(440, y + 40, title, 25, 700, anchor="start")
    text(440, y + 66, sub, 15, 400, MUTED, "start")


def step(x, cy, c):
    name, fill, stroke = AGENTS[c["agent"]]
    model = c.get("model") or "its default model"
    if model.startswith("~z-ai/glm"):
        model = "free GLM"
    if c.get("effort"):
        model += f' {c["effort"]}'
    detail = model + (f' · {c["mode"]}' if c.get("mode") else "")
    box(x, cy - 31, 214, 62, [name, detail], fill, stroke, size=13)


def part_one(cfg):
    panel(16, 1516 + DROP, "1. Ask: how ai picks an agent",
          "Rules are checked from the top; the first match wins. Routes come from 05-ai/agents/routes.json.")
    cx = 230
    box(80, 90, 300, 62, ["You", "terminal, editor or chat app"], "#e9eef4", INK)
    path([(cx, 152), (cx, 190)])
    box(80, 190, 300, 62, ['ai "prompt"  [-i file]', "or a prompt piped in"], "#e3effb", ACCENT)
    path([(cx, 252), (cx, 290)])
    diamond(cx, 336, 300, 92, ["--agent given?"])
    label(384, 328, "yes", "start")
    path([(380, 336), (450, 336)])
    box(450, 305, 330, 62, ["That agent only", "no rules, no fallback; it may edit files"])
    label(cx + 10, 400, "no", "start")
    path([(cx, 382), (cx, 422)])
    diamond(cx, 468, 300, 92, ["--role given?"])
    label(384, 460, "yes", "start")
    path([(380, 468), (450, 468)])
    box(450, 437, 330, 62, ["Use that role", "the rules are skipped"])
    path([(615, 499), (615, 530)])

    order = [r["role"] for r in cfg["rules"]]
    rows = [r for r in cfg["roles"] if r not in order] + order
    top, pitch = 616, 124
    ys = {role: top + i * pitch for i, role in enumerate(rows)}
    last = ys[rows[-1]]
    out.append(f'<rect x="438" y="532" width="1194" height="{last - 532 + 52}" rx="10" fill="#f5f7f9"/>')
    text(525, 562, "Role", 15, 700, MUTED)
    text(655, 562, "Route: the agents, in the order they are tried", 15, 700, MUTED, "start")
    collector = 1650
    prev = 468
    for role in rows:
        y = ys[role]
        if role in order:
            rule = next(r for r in cfg["rules"] if r["role"] == role)
            words = RULES.get(role) or [f'{rule.get("maxWords", "?")} words or fewer?']
            label(cx + 10, prev + 62, "no", "start")
            path([(cx, prev + 46), (cx, y - 46)])
            diamond(cx, y, 300, 92, words)
            label(384, y - 8, "yes", "start")
            path([(380, y), (450, y)])
            prev = y
        box(450, y - 24, 150, 48, [role], "#ffffff", INK)
        if role not in order:
            text(525, y + 42, "only with --role", 13, 400, MUTED)
        out.append(f'<rect x="628" y="{y - 43}" width="992" height="86" rx="8" fill="#ffffff" '
                   f'stroke="#c5ccd4" stroke-width="1.4"/>')
        path([(600, y), (628, y)])
        for i, c in enumerate(cfg["roles"][role]["route"]):
            x = 640 + i * 252
            if i:
                path([(x - 38, y), (x, y)])
                label(x - 19, y - 8, "then")
            step(x, y, c)
        path([(1620, y), (collector, y)], arrow=False)

    # no rule matched: the default role
    default = cfg["default_role"]
    label(cx + 10, last + 62, "no", "start")
    path([(cx, last + 46), (cx, last + 78)])
    box(80, last + 78, 300, 50, [f"Default role: {default}"])
    path([(380, last + 103), (414, last + 103), (414, ys[default])], arrow=False)
    for role in rows[rows.index(default) + 1:]:  # the line crosses the arrows of the later rules
        path([(414, ys[role] - 10), (414, ys[role] + 10)], arrow=False, halo=True)
    out.append(f'<circle cx="414" cy="{ys[default]}" r="4.5" fill="{LINE}"/>')

    # run loop
    path([(collector, last), (collector, 336)], arrow=False)
    path([(780, 336), (1720, 336)])
    out.append(f'<circle cx="{collector}" cy="336" r="4.5" fill="{LINE}"/>')
    text(1870, 282, "Run loop", 17, 700)
    lx = 1870
    box(1720, 305, 300, 62, ["Take the next agent", "in the route"])
    path([(lx, 367), (lx, 408)])
    diamond(lx, 460, 300, 104, ["Installed, and able", "to take the input?"])
    text(2034, 446, "Hermes is skipped", 13, 400, MUTED, "start")
    text(2034, 464, "when a file is attached", 13, 400, MUTED, "start")
    label(lx + 10, 532, "yes", "start")
    path([(lx, 512), (lx, 556)])
    path([(1720, 460), (1698, 460), (1698, 1144), (1720, 1144)])
    label(1714, 450, "no", "end")
    box(1720, 556, 300, 72, ["Run it without its interface", "output streams straight to you"], "#e3effb", ACCENT)
    path([(1720, 592), (1674, 592), (1674, 1654 + DROP)], ACCENT, arrow=False, width=2.8)
    path([(1712, 592), (1686, 592)], ACCENT, arrow=False, width=2.8, halo=True)
    path([(lx, 628), (lx, 670)])
    diamond(lx, 716, 300, 92, ["Stopped with Ctrl-C?"])
    path([(2020, 716), (2084, 716)])
    label(2024, 708, "yes", "start")
    box(2084, 688, 196, 56, ["Stop everything", "exit 130"])
    label(lx + 10, 784, "no", "start")
    path([(lx, 762), (lx, 806)])
    diamond(lx, 852, 300, 92, ["Exit code 0?"])
    path([(1720, 852), (1698, 852)], arrow=False)
    out.append(f'<circle cx="1698" cy="852" r="4.5" fill="{LINE}"/>')
    label(1704, 842, "no", "start")
    label(lx + 10, 920, "yes", "start")
    path([(lx, 898), (lx, 942)])
    diamond(lx, 994, 300, 104, ["--check passes,", "or none was given?"])
    path([(2020, 994), (2084, 994)])
    label(2024, 986, "yes", "start")
    box(2084, 966, 196, 56, ["Done", "the answer is yours"], "#d8f1e4", "#1c7a52")
    label(lx + 10, 1066, "no: hand over the error", "start")
    path([(lx, 1046), (lx, 1096)])
    diamond(lx, 1144, 300, 96, ["Another agent", "in the route?"])
    path([(2020, 1144), (2308, 1144), (2308, 336), (2020, 336)])
    label(2024, 1136, "yes", "start")
    label(lx + 10, 1214, "no", "start")
    path([(lx, 1192), (lx, 1236)])
    box(1720, 1236, 300, 62, ["ai fails", "with an error exit code"], "#fbdce4", "#ae2849")

    text(1720, 1364, "Key", 17, 700, anchor="start")
    for i, (name, fill, stroke) in enumerate(AGENTS.values()):
        x, y = 1720 + (i % 2) * 290, 1382 + (i // 2) * 34
        out.append(f'<rect x="{x}" y="{y}" width="34" height="22" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        text(x + 46, y + 16, name, 14, anchor="start")
    path([(1720, 1502), (1768, 1502)], ACCENT, width=2.8)
    text(1780, 1507, "ai starts an agent", 14, anchor="start")
    path([(2010, 1502), (2058, 1502)])
    text(2070, 1507, "next step", 14, anchor="start")
    out.append(f'<rect x="1720" y="1526" width="48" height="22" rx="5" fill="#ffffff" stroke="{LINE}" '
               f'stroke-width="1.8" stroke-dasharray="7 5"/>')
    text(1780, 1542, "not connected", 14, anchor="start")
    text(1720, 1582, "read: asked not to edit.  write: may edit the workspace.", 14, anchor="start")


def part_two():
    top = 1552
    panel(top, 872, "2. Run: how each agent works",
          "Each agent loops: ask the model, check the tool it wants, run it, send the result back.")
    x0, pitch, w = 78, 378, 316
    xs = {a: x0 + i * pitch for i, a in enumerate(AGENTS)}
    bus_you, bus_ai = 1640, 1672
    heads = {
        "claude": ["Claude Code", "the main driver", "17 plugins, 53 skills, 11 subagents,",
                   "delegate tiers, /discover, /shipcheck"],
        "codex": ["Codex", "first choice for code", "31 skills"],
        "agy": ["agy (Antigravity CLI)", "first choice for files and long input", "88 skills"],
        "hermes": ["Hermes", "terminal, desktop app, Telegram, WhatsApp", "99 skills; first choice for quick",
                   "Discord login fails (401)"],
        "openclaw": ["OpenClaw", "command line, Control UI, scheduled jobs", "bundled skills; no chat channel yet"],
        "local": ["Local model", "qwen, qwen-think, qwen-server", "aliases in .zshrc"],
    }
    guards = {
        "claude": ["Permission check", "auto mode with 17 deny rules", "(sudo, git push, .env...); sandbox off"],
        "codex": ["Sandbox", "read-only or workspace-write,", "set by ai on each call"],
        "agy": ["Turbo preset", "runs commands eagerly, no sandbox;", "ai adds plan mode for read roles"],
        "hermes": ["Approvals: smart", "ai passes it no read-only flag"],
        "openclaw": ["Approvals: ask", "files stay in its workspace; side", "sessions run in Docker, no network"],
    }
    tools = {
        "claude": ["Tools", "files, shell and MCP servers:", "Context7, Playwright, Chrome DevTools,",
                   "Vercel, Mailspring, 55 connectors"],
        "codex": ["Tools", "files, shell and MCP servers:", "Cloudflare, Vercel, Mailspring"],
        "agy": ["Tools", "files, shell and MCP servers:", "Playwright, Chrome DevTools, Context7,", "Data Cloud (3 servers)"],
        "hermes": ["Tools", "MCP servers: Cloudflare, Vercel;", "Mailspring refuses it (401, no token)"],
        "openclaw": ["Tools", "files, shell", "no MCP servers set"],
    }
    models = {
        "claude": ["Anthropic", "Claude Opus, Sonnet, Haiku"],
        "codex": ["OpenAI", "gpt-6.2-sol for everyday work", "gpt-6.3-astra for plan and review"],
        "agy": ["Google", "Gemini 4 Neon high, medium, low"],
    }
    hy, my, gy, ty = 1712, 1866, 2106, 2250
    path([(80, 121 - DROP), (44, 121 - DROP), (44, bus_you), (xs["local"] + 98, bus_you)], arrow=False)
    label(60, bus_you - 10, "you open one directly", "start")
    path([(1674, bus_you - 14), (1674, bus_you + 14)], ACCENT, arrow=False, width=2.8, halo=True)
    path([(1674, bus_you - 14), (1674, bus_ai), (xs["claude"] + 218, bus_ai)], ACCENT, arrow=False, width=2.8)
    label(1690, 1625, "started by ai", "start", ACCENT)
    for a, x in xs.items():
        _, fill, stroke = AGENTS[a]
        if a in ("claude", "codex", "agy", "hermes"):
            path([(x + 218, bus_ai), (x + 218, hy)], ACCENT, width=2.8)
        path([(x + 98, bus_you), (x + 98, hy)], halo=a not in ("openclaw", "local"))
        path([(x + 90, bus_you), (x + (98 if a == "local" else 106), bus_you)], arrow=False)
        box(x, hy, w, 104, heads[a], fill, stroke)
        c = x + w / 2
        path([(c, hy + 104), (c, my)])
        label(c + 10, hy + 133, {"hermes": "OpenRouter key", "openclaw": "same key",
                                 "local": "no account"}.get(a, "own sign-in"), "start")
        if a in models:
            box(x, my, w, 190, models[a], "#ffffff", stroke)
        if a == "local":
            box(x, my, w, 190, ["llama.cpp on Vulkan", "Qwen3.5 9B (Q6_K)", "on the RX 6700 XT, 12 GB",
                                "qwen-server: 127.0.0.1:8080"], "#ffffff", stroke)
            path([(c, my + 190), (c, gy)], dash=True)
            box(x, gy, w, 96, ["No agent uses it yet", "connecting one is an open choice"], "#ffffff", stroke, dash=True)
            box(x, ty, w, 118, ["ComfyUI", "separate: wan or comfy", "starts run-wan.sh"], fill, stroke)
            continue
        path([(c, my + 190), (c, gy)])
        label(c + 10, my + 220, "wants a tool", "start")
        box(x, gy, w, 96, guards[a], "#fff6d6", "#94700a")
        path([(c, gy + 96), (c, ty)])
        label(c + 10, gy + 125, "allowed", "start")
        box(x, ty, w, 118, tools[a], "#ffffff", stroke)
        # result goes back to the agent; Hermes returns on its left, OpenRouter spans its right
        side, edge = (x - 18, x) if a == "hermes" else (x + w + 20, x + w)
        path([(edge, ty + 59), (side, ty + 59), (side, hy + 52), (edge, hy + 52)])
    label(xs["claude"] + w + 28, 2224, "result", "start")

    x, wide = xs["hermes"], pitch + w
    out.append(f'<rect x="{x}" y="{my}" width="{wide}" height="190" rx="8" fill="#ffffff" stroke="#6a3db3" stroke-width="1.8"/>')
    text(x + wide / 2, my + 25, "OpenRouter, free preset (20 requests a minute, 50 a day)", 16, 700)
    for y, kind, first, why, second in (
        (my + 42, "text", "GLM latest :free", "if busy (429)", "openrouter/free"),
        (my + 114, "images", "Nemotron 3.5 VL :free", "OpenClaw only", "Gemma 4 31B :free"),
    ):
        text(x + 20, y + 33, kind, 14, 600, MUTED, "start")
        box(x + 84, y, 216, 56, [first], "#f5f7f9", LINE, size=13)
        path([(x + 300, y + 28), (x + 452, y + 28)])
        label(x + 372, y + 19, why)
        box(x + 452, y, 216, 56, [second], "#f5f7f9", LINE, size=13)


def chain(y, title, items):
    """One left-to-right row: (width, rows, arrow label to the next box)."""
    text(60, y + 40, title, 17, 700, anchor="start")
    x = 250
    for i, (w, rows, then) in enumerate(items):
        box(x, y, w, 72, rows)
        if i < len(items) - 1:
            gap = 96 if then else 44
            path([(x + w, y + 36), (x + w + gap, y + 36)])
            if then:
                label(x + w + gap / 2 - 3, y + 27, then)
            x += w + gap


def part_three():
    top = 2444
    panel(top, 616, "3. Keep: configuration, key and updates",
          "The dotfiles repository is the source of truth; these rows feed the agents above.")
    y = 2540
    text(60, y + 64, "Configuration", 17, 700, anchor="start")
    box(250, y + 24, 270, 72, ["Edit in ~/dotfiles", "05-ai/, 01-system/, 03-terminal/"])
    path([(520, y + 60), (564, y + 60)])
    box(564, y + 24, 250, 72, ["install.sh", "reads manifest.conf"])
    path([(814, y + 60), (860, y + 60), (860, y + 24), (926, y + 24)])
    path([(860, y + 60), (860, y + 98), (926, y + 98)])
    label(893, y + 16, "link")
    label(893, y + 118, "seed")
    box(926, y - 8, 560, 62, ["Symlink: an edit is live at once",
                              "~/.claude/*, ai, openrouter-activate, llama-server, topgrade.toml"], size=13)
    box(926, y + 68, 560, 62, ["Copied once: the program rewrites its own copy", "~/.openclaw/openclaw.json"], size=13)
    path([(1486, y + 23), (1540, y + 23), (1540, y + 60), (1580, y + 60)])
    path([(1486, y + 99), (1540, y + 99), (1540, y + 60)], arrow=False)
    diamond(1710, y + 60, 260, 92, ["install.sh status:", "drift?"])
    path([(1840, y + 60), (1920, y + 60)])
    label(1876, y + 51, "yes")
    box(1920, y + 24, 380, 72, ["install.sh pull or restore", "live file into the repo, or repo over the live file"], size=13)

    chain(2696, "OpenRouter key", [
        (290, ["openrouter-oauth.mjs start", "approve the link it prints"], "code"),
        (290, ["openrouter-oauth.mjs finish", "swaps the code for a key"], ""),
        (200, [".env", "git-ignored, mode 600"], ""),
        (260, ["openrouter-activate", "checks key, applies preset"], ""),
    ])
    y = 2696
    path([(1474, y + 36), (1497, y + 36), (1497, y + 13), (1520, y + 13)])
    path([(1497, y + 36), (1497, y + 71), (1520, y + 71)])
    box(1520, y - 14, 540, 52, ["OpenClaw: key and models set, gateway restarted"],
        AGENTS["openclaw"][1], AGENTS["openclaw"][2], size=13)
    box(1520, y + 46, 540, 52, ["Hermes: asks first, backs up config.yaml, then sets both"],
        AGENTS["hermes"][1], AGENTS["hermes"][2], size=13)
    path([(2060, y + 12), (2090, y + 12), (2090, y + 36), (2130, y + 36)])
    path([(2060, y + 72), (2090, y + 72), (2090, y + 36)], arrow=False)
    box(2130, y, 170, 72, ["ai doctor", "key and models"])

    y = 2826
    text(60, y + 40, "Updates", 17, 700, anchor="start")
    box(250, y, 420, 72, ["topgrade", "system packages, plugins, Codex, Hermes, skills"])
    path([(670, y + 36), (714, y + 36)])
    box(714, y, 270, 72, ["ai update openclaw", "installs the newer version"])
    path([(984, y + 36), (1028, y + 36)])
    diamond(1158, y + 36, 260, 92, ["Config still valid?"])
    path([(1288, y + 36), (1350, y + 36)])
    label(1316, y + 27, "yes")
    box(1350, y, 220, 72, ["Restart the gateway", "openclaw-gateway"])
    path([(1158, y + 82), (1158, y + 132), (1350, y + 132)])
    label(1168, y + 106, "no", "start")
    box(1350, y + 106, 220, 52, ["Gateway not restarted"], size=13)
    path([(1570, y + 36), (1614, y + 36)])
    box(1614, y, 220, 72, ["ai doctor", "versions and models"])
    path([(1834, y + 36), (1878, y + 36)])
    box(1878, y, 200, 72, ["snapshot.py", "removes secrets"])
    path([(2078, y + 36), (2122, y + 36)])
    box(2122, y, 178, 72, ["inventory/*.md", "this folder"])

    y = 2944
    text(60, y + 40, "Shared skills", 17, 700, anchor="start")
    box(250, y, 420, 72, ["~/.agents/skills", "find-skills, humanizer"])
    path([(670, y + 36), (790, y + 36)])
    label(726, y + 27, "symlinked")
    box(790, y, 290, 72, ["Claude Code and Hermes", "one copy serves both"])


def main() -> None:
    cfg = json.loads(ROUTES.read_text(encoding="utf-8"))
    part_one(cfg)
    out.append(f'<g transform="translate(0,{DROP})">')
    part_two()
    part_three()
    out.append("</g>")
    markers = "".join(
        f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="{s}" markerHeight="{s}" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
        for i, c, s in (("arrow", LINE, 7), ("accent", ACCENT, 5.5)))
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-labelledby="t" font-family="Inter, \'Noto Sans\', \'DejaVu Sans\', Arial, sans-serif">\n'
            f'<!-- GENERATED by scripts/flow_diagram.py. Do not edit by hand. -->\n'
            f'<title id="t">Flow of the agent stack: how ai picks an agent, how each agent runs, '
            f'and how the setup is kept up to date</title>\n<defs>{markers}</defs>\n'
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>\n')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(head + "\n".join(out) + "\n</svg>\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(HUB)}")


if __name__ == "__main__":
    main()
