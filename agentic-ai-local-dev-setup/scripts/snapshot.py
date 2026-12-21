#!/usr/bin/env python3
"""Rebuild agentic-ai-local-dev-setup/inventory/ from the live machine.

Writes markdown files that list the agent programs, their skills, plugins and
subagents, MCP servers, local models, and sanitized copies of configs that are
not stored in this repository. Nothing here prints a secret: values under
sensitive keys, bearer tokens, sk- keys, UUIDs and long token-like strings are
replaced with <redacted>, and the list of trusted project paths is replaced by
a count.

    python3 agentic-ai-local-dev-setup/scripts/snapshot.py
    python3 agentic-ai-local-dev-setup/scripts/snapshot.py --out /tmp/inventory

Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
REPO = HUB.parent
HOME = Path(os.environ.get("HOME", str(Path.home())))

SENSITIVE_KEY = r"(?:authorization|token|secret|passw(?:or)?d|api[_-]?key|credential|cookie)"
# key = "value" (TOML, shell) and "key": "value" (JSON), including inline-table members.
ASSIGN = re.compile(
    rf"""(?ix)("?[\w.-]*{SENSITIVE_KEY}[\w.-]*"?\s*[=:]\s*)("[^"]*"|'[^']*'|[^\s,}}\]]+)"""
)
VALUE_PATTERNS = [
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{6,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),
    # 32+ characters containing both a letter and a digit. Hyphenated words and policy names have no digit.
    re.compile(r"(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{32,}"),
]
REDACTED = "<redacted>"


# ---- redaction ---------------------------------------------------------------


def redact_line(line: str) -> str:
    line = line.replace(str(HOME), "~")
    line = ASSIGN.sub(lambda m: f'{m.group(1)}"{REDACTED}"', line)
    for pattern in VALUE_PATTERNS:
        line = pattern.sub(REDACTED, line)
    return line


def redact_text(text: str) -> str:
    """Line-based redaction for TOML, YAML-ish CLI output and similar text."""
    out: list[str] = []
    skipped = 0
    skipping = False
    for line in text.splitlines():
        if re.match(r'^\[projects\.".*"\]\s*$', line):
            skipped += 1
            skipping = True
            continue
        if skipping:
            if line.startswith("[") or not line.strip():
                skipping = False
            else:
                continue
        out.append(redact_line(line))
    if skipped:
        out.insert(0, f"# {skipped} trusted project entries omitted: the paths are private")
    return "\n".join(out) + "\n"


def redact_json(obj, drop: re.Pattern | None = None):
    if isinstance(obj, dict):
        return {
            k: (REDACTED if re.search(SENSITIVE_KEY, k, re.I) and not isinstance(v, (dict, list))
                else redact_json(v, drop))
            for k, v in obj.items()
            if not (drop and drop.search(k))
        }
    if isinstance(obj, list):
        return [redact_json(v, drop) for v in obj]
    if isinstance(obj, str):
        return redact_line(obj)
    return obj


# ---- small helpers -----------------------------------------------------------


def cell(text: str, limit: int = 130) -> str:
    """One table cell: no pipes, no newlines, no em or en dashes."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    text = text.replace("|", "/").replace("\u2014", "-").replace("\u2013", "-")
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def tilde(path: Path | str) -> str:
    return str(path).replace(str(HOME), "~", 1)


def read_frontmatter(path: Path) -> dict[str, str]:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return {}
    match = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    if not match:
        return {}
    out: dict[str, str] = {}
    key = None
    for line in match.group(1).splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km and not line.startswith((" ", "\t")):
            key, value = km.group(1), km.group(2).strip()
            out[key] = "" if value in (">", ">-", "|", "|-") else value.strip("'\"")
        elif key and line.startswith((" ", "\t")):
            out[key] = f"{out[key]} {line.strip()}".strip()
    return out


def run(args: list[str], timeout: int = 20) -> str:
    if not shutil.which(args[0]):
        return ""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return (done.stdout or done.stderr or "").strip()


def first_line(text: str) -> str:
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def which_all(name: str) -> list[Path]:
    found = []
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        candidate = Path(directory) / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            found.append(candidate)
    return found


def page(title: str, body: str, date: str) -> str:
    return (
        f"---\ntitle: {title}\ntopic: agentic-ai-local-dev-setup\nlast_verified: {date}\nstatus: reference\n---\n\n"
        f"# {title}\n\n"
        "<!-- GENERATED by agentic-ai-local-dev-setup/scripts/snapshot.py. Do not edit by hand. -->\n\n"
        f"Generated on {date} from this machine. Run `python3 agentic-ai-local-dev-setup/scripts/snapshot.py` "
        "to refresh it.\n\n" + body.rstrip() + "\n"
    )


# ---- sections ----------------------------------------------------------------

TOOLS = [
    ("claude", "Claude Code"), ("codex", "Codex"), ("agy", "Antigravity CLI (Gemini)"),
    ("hermes", "Hermes Agent"), ("openclaw", "OpenClaw"), ("ai", "ai router (this repo)"),
    ("openrouter-activate", "OpenRouter preset script (this repo)"), ("topgrade", "Topgrade"),
    ("llama-server", "llama.cpp server wrapper"), ("llama-cli", "llama.cpp CLI wrapper"),
    ("llmfit", "Local model fitter and runner"), ("gh", "GitHub CLI"), ("uv", "uv"),
    ("node", "Node.js"), ("npm", "npm"), ("paru", "paru (AUR helper)"),
]


def section_tools() -> str:
    rows = ["| Program | Role | First on PATH | Version | Owner | Other copies |", "|---|---|---|---|---|---|"]
    for name, role in TOOLS:
        paths = which_all(name)
        if not paths:
            rows.append(f"| `{name}` | {cell(role)} | not installed | | | |")
            continue
        real = list(dict.fromkeys(os.path.realpath(p) for p in paths))
        owner = "user install"
        if real[0].startswith("/usr/"):
            owned = run(["pacman", "-Qo", real[0]])
            match = re.search(r"is owned by (\S+) (\S+)", owned)
            owner = f"pacman {match.group(1)} {match.group(2)}" if match else "system"
        version = cell(first_line(run([str(paths[0]), "--version"], timeout=30)), 70)
        others = ", ".join(f"`{tilde(r)}`" for r in real[1:]) or "none"
        rows.append(f"| `{name}` | {cell(role)} | `{tilde(paths[0])}` | {version} | {cell(owner)} | {others} |")
    return "\n".join(rows)


def collect_skills(root: Path, depth: int = 5) -> list[dict[str, str]]:
    """Every SKILL.md under root, following symlinked folders, skipping reference and trash folders."""
    skills: list[dict[str, str]] = []
    if not root.exists():
        return skills
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        here = Path(dirpath)
        rel = here.relative_to(root)
        if len(rel.parts) >= depth:
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames if d not in ("references", ".trash", "node_modules"))
        if "SKILL.md" in filenames:
            meta = read_frontmatter(here / "SKILL.md")
            skills.append({
                "name": meta.get("name") or here.name,
                "description": meta.get("description", ""),
                "where": str(rel) if rel != Path(".") else ".",
                "path": str(here / "SKILL.md"),
            })
    return sorted(skills, key=lambda s: (s["where"].lower(), s["name"].lower()))


def public_folder(where: str) -> str:
    """Folder without the ID-named parts of synced plugins: they identify the account."""
    return "/".join(p for p in Path(where).parts if not re.match(r"[0-9a-f]{8}-[0-9a-f]{4}-", p)) or "."


def git_ignores(path: Path) -> bool:
    """True when the repository's .gitignore covers path.

    Such a file is on this machine only, so a page that links to it passes here and breaks in a fresh checkout.
    Outside a repository, or without git, nothing counts as ignored.
    """
    try:
        done = subprocess.run(
            ["git", "check-ignore", "-q", "--", str(path)], cwd=REPO, capture_output=True, check=False
        )
    except OSError:
        return False
    return done.returncode == 0


def skills_table(skills: list[dict[str, str]], link_base: Path | None = None) -> str:
    if not skills:
        return "None found.\n"
    rows = ["| Skill | What it is for | Folder |", "|---|---|---|"]
    for s in skills:
        where = public_folder(s["where"])
        folder = f"`{cell(where, 80)}`"
        skill_file = Path(s["path"]).resolve()
        if link_base and skill_file.is_relative_to(REPO) and not git_ignores(skill_file):
            target = os.path.relpath(skill_file, link_base)
            folder = f"[`{cell(where, 70)}`]({target})"
        rows.append(f"| `{cell(s['name'], 60)}` | {cell(s['description'])} | {folder} |")
    return "\n".join(rows) + "\n"


def section_skills(out_dir: Path) -> str:
    claude = REPO / "05-ai" / "claude-code" / "skills"
    gemini = HOME / ".gemini"
    sources = [
        (
            "Claude Code",
            "Repository: `05-ai/claude-code/skills/`, linked to `~/.claude/skills`. Some entries are links to "
            "`~/.agents/skills`, and `synced/` holds skills that arrive with synced plugins.",
            collect_skills(claude),
            out_dir,
        ),
        (
            "Codex",
            "Live: `~/.codex/skills/`. Codex system skills sit under `.system/` and the rest are named for Cloudflare "
            "products. Not stored in this repository.",
            collect_skills(HOME / ".codex" / "skills"),
            None,
        ),
        (
            "Antigravity (agy)",
            "Live: `~/.gemini/skills/`, `~/.gemini/config/skills/` and the built-in set under "
            "`~/.gemini/antigravity/builtin/`.",
            collect_skills(gemini / "skills")
            + collect_skills(gemini / "config" / "skills")
            + collect_skills(gemini / "antigravity" / "builtin"),
            None,
        ),
        (
            "Hermes Agent",
            "Live: `~/.hermes/skills/`, grouped by category. `claude-code-imports` and `codex-imports` hold "
            "copies imported from the other two agents.",
            collect_skills(HOME / ".hermes" / "skills"),
            None,
        ),
    ]
    counts = ", ".join(f"{name} {len(items)}" for name, _, items, _ in sources)
    parts = [f"Counts: {counts}. OpenClaw has no skill files of its own; it uses bundled ones.\n"]
    for name, where, items, link in sources:
        parts.append(f"## {name}\n\n{where}\n\n{len(items)} skills.\n\n" + skills_table(items, link))
    return "\n".join(parts)


def section_claude() -> str:
    settings = json.loads((REPO / "05-ai" / "claude-code" / "settings.json").read_text())
    enabled = sorted(k for k, v in settings.get("enabledPlugins", {}).items() if v)
    total = len(settings.get("enabledPlugins", {}))
    body = [f"## Enabled plugins\n\n{len(enabled)} enabled of {total} listed in `05-ai/claude-code/settings.json`.\n"]
    body.append("\n".join(f"- `{p}`" for p in enabled) + "\n")
    agents_dir = REPO / "05-ai" / "claude-code" / "agents"
    rows = ["| Subagent | Model | What it is for |", "|---|---|---|"]
    for f in sorted(agents_dir.glob("*.md")):
        meta = read_frontmatter(f)
        name, model = meta.get("name", f.stem), cell(meta.get("model", ""), 20)
        rows.append(
            f"| [`{name}`](../../05-ai/claude-code/agents/{f.name}) | {model} | {cell(meta.get('description', ''))} |"
        )
    body.append("## Subagents (`~/.claude/agents`)\n\n" + "\n".join(rows) + "\n")
    rows = ["| Command | What it is for |", "|---|---|"]
    for f in sorted((REPO / "05-ai" / "claude-code" / "commands").glob("*.md")):
        meta = read_frontmatter(f)
        rows.append(f"| [`/{f.stem}`](../../05-ai/claude-code/commands/{f.name}) | {cell(meta.get('description', ''))} |")
    body.append("## Slash commands (`~/.claude/commands`)\n\n" + "\n".join(rows) + "\n")
    perms = settings.get("permissions", {})
    denied = "\n".join(f"- `{d}`" for d in perms.get("deny", []))
    body.append(f"## Permissions\n\nDefault mode: `{perms.get('defaultMode')}`.\n\nDenied:\n\n{denied}\n")
    return "\n".join(body)


def toml_mcp(path: Path) -> list[tuple[str, str]]:
    servers = []
    if not path.exists():
        return servers
    current = None
    for line in path.read_text(errors="replace").splitlines():
        header = re.match(r"^\[mcp_servers\.([\w.-]+)\]", line)
        if header:
            current = header.group(1)
            servers.append((current, ""))
        elif current and (url := re.match(r'^url\s*=\s*"([^"]+)"', line)):
            host = re.sub(r"^(\w+://[^/]+).*$", r"\1", url.group(1))
            servers[-1] = (current, host)
        elif line.startswith("["):
            current = None
    return servers


def section_mcp() -> str:
    rows = ["| Agent | Server | Where it points |", "|---|---|---|"]
    for name, host in toml_mcp(HOME / ".codex" / "config.toml"):
        rows.append(f"| Codex | `{name}` | {host or 'local'} |")
    agy_file = HOME / ".gemini" / "config" / "mcp_config.json"
    if agy_file.exists():
        try:
            servers = json.loads(agy_file.read_text()).get("mcpServers", {})
        except json.JSONDecodeError:
            servers = {}
        for name, spec in servers.items():
            how = spec.get("url") or " ".join([spec.get("command", ""), *map(str, spec.get("args", []))][:3])
            rows.append(f"| agy | `{name}` | {cell(redact_line(how), 70)} |")
    hermes = run(["hermes", "config", "get", "mcp_servers"], timeout=30)
    name = None
    for line in hermes.splitlines():
        top = re.match(r"^([\w.-]+):\s*$", line)
        if top:
            name = top.group(1)
        elif name and (url := re.match(r"^\s+url:\s*(\S+)", line)):
            host = re.sub(r"^(\w+://[^/]+).*$", r"\1", url.group(1))
            rows.append(f"| Hermes | `{name}` | {host} |")
    rows.append("| Claude Code | plugin servers | Each enabled plugin brings its own; see `claude-plugins-agents.md` |")
    return "\n".join(rows) + "\n\nOnly the host is shown. Headers and tokens are never listed.\n"


def section_local_models() -> str:
    models_dir = HOME / ".cache" / "llmfit" / "models"
    rows = ["| File | Size |", "|---|---|"]
    files = sorted(models_dir.glob("*.gguf")) if models_dir.exists() else []
    for f in files:
        rows.append(f"| `{f.name}` | {f.stat().st_size / 1e9:.1f} GB |")
    if not files:
        rows.append("| none found | |")
    zshrc = REPO / "03-terminal" / "zsh" / ".zshrc"
    aliases = []
    if zshrc.exists():
        aliases = [
            redact_line(text)
            for text in zshrc.read_text(errors="replace").splitlines()
            if re.match(r"^alias (qwen|comfy|wan)[\w-]*=", text)
        ]
    server = first_line(run(["llama-server", "--version"], timeout=30))
    bench = sorted(p.name for p in (REPO / "05-ai" / "ollama" / "claude-code-bench" / "modelfiles").glob("*.Modelfile"))
    return (
        "## Model files in `~/.cache/llmfit/models/`\n\n" + "\n".join(rows) + "\n\n"
        f"## llama.cpp\n\n`llama-server --version`: {cell(server, 100) or 'not installed'}\n\n"
        "## Shell aliases (`03-terminal/zsh/.zshrc`)\n\n```sh\n" + "\n".join(aliases) + "\n```\n\n"
        "## Benchmark Modelfiles (`05-ai/ollama/claude-code-bench/modelfiles/`)\n\n"
        + ("\n".join(f"- `{b}`" for b in bench) or "None.") + "\n"
    )


def fenced(lang: str, text: str) -> str:
    return f"```{lang}\n{text.rstrip()}\n```\n"


def section_configs() -> str:
    parts = ["These configs live outside this repository. Secrets are replaced with `<redacted>` and the "
             "list of trusted project paths is replaced by a count.\n"]
    codex = HOME / ".codex" / "config.toml"
    if codex.exists():
        parts.append("## Codex: `~/.codex/config.toml`\n\n" + fenced("toml", redact_text(codex.read_text(errors="replace"))))
    drop = re.compile(r"theme|remotecontrol|hostname", re.I)
    for label, rel in (("agy: `~/.gemini/config/config.json`", ".gemini/config/config.json"),
                       ("agy: `~/.gemini/settings.json`", ".gemini/settings.json"),
                       ("agy: `~/.gemini/config/mcp_config.json`", ".gemini/config/mcp_config.json")):
        path = HOME / rel
        if path.exists():
            try:
                data = redact_json(json.loads(path.read_text()), drop)
            except json.JSONDecodeError:
                continue
            parts.append(f"## {label}\n\n" + fenced("json", json.dumps(data, indent=2)))
    selected = ["model.provider", "model.default", "fallback_providers", "auxiliary.vision.provider",
                "auxiliary.vision.model", "approvals.mode", "voice.voice_chat_mode", "delegation"]
    lines = []
    for key in selected:
        value = redact_text(run(["hermes", "config", "get", key], timeout=30)).strip().replace("\n", " ")
        if value:
            lines.append(f"{key}: {value}")
    if lines:
        parts.append("## Hermes: selected values from `hermes config get`\n\n" + fenced("text", "\n".join(lines)))
    oc = run(["openclaw", "models", "status"], timeout=40)
    oc_lines = [
        redact_line(item.strip()) for item in oc.splitlines() if re.match(r"^(Default|Fallbacks|Utility|Image)", item)
    ]
    if oc_lines:
        parts.append("## OpenClaw: `openclaw models status`\n\n" + fenced("text", "\n".join(oc_lines)))
    return "\n".join(parts)


def build(out: Path, date: str) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    pages = {
        "tools.md": ("Inventory - programs and versions", section_tools()),
        "skills.md": ("Inventory - skills", section_skills(out)),
        "claude-plugins-agents.md": ("Inventory - Claude Code plugins, subagents, commands", section_claude()),
        "mcp-servers.md": ("Inventory - MCP servers", section_mcp()),
        "local-models.md": ("Inventory - local models", section_local_models()),
        "configs.md": ("Inventory - sanitized configs", section_configs()),
    }
    written = []
    for name, (title, body) in pages.items():
        target = out / name
        target.write_text(page(title, body, date))
        written.append(target)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=HUB / "inventory")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    for path in build(args.out, args.date):
        print(f"wrote {path.relative_to(REPO) if path.is_relative_to(REPO) else path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
