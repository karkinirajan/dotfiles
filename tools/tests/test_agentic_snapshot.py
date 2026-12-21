"""agentic-ai-local-dev-setup/scripts/snapshot.py: redaction rules and a run against a throwaway HOME.

Every secret below is invented. The point is that none of them can reach the generated pages.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from _lib import repo_root, split_frontmatter

SCRIPT = repo_root() / "agentic-ai-local-dev-setup" / "scripts" / "snapshot.py"

FAKE_BEARER = "Bearer fakeBearerValue1234567890"
FAKE_SK = "sk-or-v1-fakekey0123456789abcdef"
FAKE_UUID = "123e4567-e89b-12d3-a456-426614174000"
FAKE_LONG = "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"


@pytest.fixture(scope="module")
def snap():
    spec = importlib.util.spec_from_file_location("agentic_snapshot", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True  # do not leave a __pycache__ folder inside the hub
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = keep
    return module


# ---- redaction ---------------------------------------------------------------


@pytest.mark.parametrize("secret", [FAKE_BEARER, FAKE_SK, FAKE_UUID, FAKE_LONG])
def test_secret_shapes_are_replaced(snap, secret):
    assert secret not in snap.redact_line(f"value is {secret} here")


def test_assignments_to_sensitive_keys_lose_their_value(snap):
    for line in (
        'api_key = "plainvalue"',
        '"password": "plainvalue"',
        "export MY_TOKEN=plainvalue",
        'http_headers = { "Authorization" = "plainvalue" }',
    ):
        assert "plainvalue" not in snap.redact_line(line), line


def test_ordinary_text_survives(snap):
    # Policy names, hyphenated model ids and short words carry no digit-and-letter run of 32+ characters.
    for text in ("AGENT_SETTING_POLICY_ALWAYS_PROCEED", "gemini-4-neon-high", "supabase-postgres-best-practices", "model = gpt"):
        assert snap.redact_line(text) == text


def test_home_directory_becomes_tilde(snap):
    line = f"node {snap.HOME}/.antigravity-ide/x.js"
    assert str(snap.HOME) not in snap.redact_line(line)
    assert "~/.antigravity-ide/x.js" in snap.redact_line(line)


def test_trusted_project_blocks_are_omitted_and_counted(snap):
    toml = (
        'model = "m"\n'
        '[projects."/home/someone/secret-client-work"]\n'
        'trust_level = "trusted"\n'
        "\n"
        '[projects."/home/someone/another"]\n'
        'trust_level = "trusted"\n'
        "\n"
        "[tui]\nx = 1\n"
    )
    out = snap.redact_text(toml)
    assert "secret-client-work" not in out and "another" not in out
    assert "2 trusted project entries omitted" in out
    assert "[tui]" in out and 'model = "m"' in out


def test_json_redaction_drops_identifying_keys_and_hides_sensitive_values(snap):
    data = {
        "userSettings": {"remoteControlHostname": "my-machine", "customThemeSeedsDark": {"a": 1}, "mode": "TURBO"},
        "servers": {"x": {"env": {"API_KEY": "plainvalue"}, "token": "plainvalue", "url": "https://example.test/mcp"}},
    }
    drop = __import__("re").compile(r"theme|remotecontrol|hostname", __import__("re").I)
    out = json.dumps(snap.redact_json(data, drop))
    assert "my-machine" not in out and "customTheme" not in out
    assert "plainvalue" not in out
    assert "TURBO" in out and "https://example.test/mcp" in out


def test_synced_skill_rows_hide_account_ids_and_do_not_link(snap):
    where = f"synced/{FAKE_UUID}_{FAKE_UUID}/demo"
    path = snap.REPO / "05-ai/claude-code/skills" / where / "SKILL.md"
    table = snap.skills_table([{"name": "demo", "description": "d", "where": where, "path": str(path)}], snap.REPO)
    assert FAKE_UUID not in table
    assert "`synced/demo`" in table
    assert "](" not in table


def test_skill_rows_link_only_to_files_git_keeps(snap, tmp_path: Path, monkeypatch):
    """An ignored skill exists on this machine only, so a link to it breaks in a fresh checkout."""
    for name in [k for k in os.environ if k.startswith("GIT_")]:
        monkeypatch.delenv(name)  # a run from a git hook must not point git at the real repository
    repo = tmp_path.resolve()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / ".gitignore").write_text("skills/local-only\n")
    rows = []
    for name in ("kept", "local-only"):
        skill = repo / "skills" / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(f"---\nname: {name}\n---\n")
        rows.append({"name": name, "description": "d", "where": name, "path": str(skill)})
    monkeypatch.setattr(snap, "REPO", repo)
    table = snap.skills_table(rows, repo)
    assert "](skills/kept/SKILL.md)" in table
    assert "`local-only`" in table
    assert "skills/local-only" not in table


def test_table_cells_are_single_line_without_pipes_or_dashes(snap):
    cell = snap.cell("a | b\nc \u2014 d \u2013 e")
    assert "|" not in cell and "\n" not in cell and "\u2014" not in cell and "\u2013" not in cell


# ---- a whole run -------------------------------------------------------------


def test_run_with_a_fake_home_writes_valid_pages_without_secrets(tmp_path: Path):
    home = tmp_path / "home"
    (home / ".codex").mkdir(parents=True)
    (home / ".codex" / "config.toml").write_text(
        'model = "m"\n'
        '[projects."/clients/private-name"]\ntrust_level = "trusted"\n\n'
        "[mcp_servers.mail]\n"
        'url = "http://127.0.0.1:2587/mcp"\n'
        f'http_headers = {{ "Authorization" = "{FAKE_BEARER}" }}\n'
    )
    (home / ".gemini" / "config").mkdir(parents=True)
    (home / ".gemini" / "config" / "config.json").write_text(
        json.dumps({"userSettings": {"remoteControlHostname": "fake-host", "permissionPreset": "TURBO"}})
    )
    empty_bin = tmp_path / "bin"
    empty_bin.mkdir()
    out = tmp_path / "out"

    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--out", str(out), "--date", "2030-01-02"],
        env={"HOME": str(home), "PATH": str(empty_bin)},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr

    pages = sorted(out.glob("*.md"))
    assert [p.name for p in pages] == [
        "claude-plugins-agents.md", "configs.md", "local-models.md", "mcp-servers.md", "skills.md", "tools.md",
    ]
    everything = "\n".join(p.read_text() for p in pages)
    for secret in (FAKE_BEARER, "fakeBearerValue", "private-name", "fake-host", str(home)):
        assert secret not in everything, secret
    assert "TURBO" in everything  # an ordinary setting is kept

    for page in pages:
        meta, _ = split_frontmatter(page.read_text())
        assert {"title", "topic", "last_verified", "status"} <= set(meta), page.name
        assert str(meta["last_verified"]) == "2030-01-02"
        assert "\u2014" not in page.read_text()
