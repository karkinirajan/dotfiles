"""05-ai/agents/activate-openrouter.sh, run against stand-ins for the programs it calls."""
from __future__ import annotations

import stat
import subprocess
from pathlib import Path

import pytest
from _lib import repo_root

SCRIPT = repo_root() / "05-ai" / "agents" / "activate-openrouter.sh"
KEY = "sk-or-v1-testkey123"


def _stub(path: Path, body: str) -> None:
    path.write_text(f"#!/usr/bin/env bash\n{body}\n")
    path.chmod(0o755)


@pytest.fixture
def sandbox(tmp_path: Path):
    bin_dir, home, calls = tmp_path / "bin", tmp_path / "home", tmp_path / "calls"
    bin_dir.mkdir()
    (home / ".hermes").mkdir(parents=True)
    (home / ".openclaw").mkdir()
    (home / ".openclaw" / ".env").write_text("OPENCLAW_GATEWAY_TOKEN=abc\nOPENROUTER_API_KEY=old\n")
    (home / ".hermes" / ".env").write_text("OTHER=1")
    (home / ".hermes" / "config.yaml").write_text("model:\n  provider: nous\n")
    for name in ("hermes", "systemctl"):
        _stub(bin_dir / name, f'echo "{name} $*" >>"{calls}"; cat >/dev/null 2>&1 || true')
    # OpenClaw's config patch arrives on stdin; keep it next to the call log.
    _stub(bin_dir / "openclaw", f'echo "openclaw $*" >>"{calls}"; cat >>"{calls}.stdin" 2>/dev/null || true')
    _stub(bin_dir / "curl", f'echo "curl $*" >>"{calls}"; cat >/dev/null; echo \'{{"data":{{"limit":null}}}}\'')

    def run(stdin: str, *args: str) -> subprocess.CompletedProcess[str]:
        env = {"HOME": str(home), "PATH": f"{bin_dir}:/usr/bin:/bin"}
        return subprocess.run(["bash", str(SCRIPT), *args], input=stdin, env=env, capture_output=True, text=True, timeout=60)

    return run, home, bin_dir, calls


def test_key_is_stored_privately_for_both_agents_and_other_lines_survive(sandbox):
    run, home, _, _ = sandbox
    result = run(f"{KEY}\ny\n")
    assert result.returncode == 0, result.stderr
    openclaw_env, hermes_env = home / ".openclaw" / ".env", home / ".hermes" / ".env"
    assert openclaw_env.read_text() == f"OPENCLAW_GATEWAY_TOKEN=abc\nOPENROUTER_API_KEY={KEY}\n"
    assert hermes_env.read_text() == f"OTHER=1\nOPENROUTER_API_KEY={KEY}\n"
    for env_file in (openclaw_env, hermes_env):
        assert stat.S_IMODE(env_file.stat().st_mode) == 0o600
    assert "no spending limit" in result.stdout


def test_key_never_reaches_a_command_line_or_the_output(sandbox):
    run, _, _, calls = sandbox
    result = run(f"{KEY}\ny\n")
    assert KEY not in calls.read_text()
    assert KEY not in result.stdout + result.stderr


def test_switching_hermes_clears_the_old_endpoint_and_keeps_a_backup(sandbox):
    run, home, _, calls = sandbox
    assert run(f"{KEY}\ny\n").returncode == 0
    log = calls.read_text().splitlines()
    assert log.index("hermes config unset model.base_url") < log.index("hermes config set model.provider openrouter")
    assert "hermes config unset model.api_mode" in log
    backups = list((home / ".hermes").glob("config.yaml.bak-*"))
    assert [b.read_text() for b in backups] == ["model:\n  provider: nous\n"]


def test_declining_leaves_hermes_untouched(sandbox):
    run, home, _, calls = sandbox
    assert run(f"{KEY}\nn\n").returncode == 0
    assert (home / ".hermes" / ".env").read_text() == "OTHER=1"
    assert not any(line.startswith("hermes ") for line in calls.read_text().splitlines())


@pytest.mark.parametrize(
    ("typed", "curl_body"),
    [("sk-ant-wrong-provider", None), (KEY, "cat >/dev/null; exit 22")],
    ids=["not-an-openrouter-key", "rejected-by-openrouter"],
)
def test_a_bad_key_changes_nothing(sandbox, typed, curl_body):
    run, home, bin_dir, calls = sandbox
    if curl_body:
        _stub(bin_dir / "curl", curl_body)
    assert run(f"{typed}\ny\n").returncode != 0
    assert (home / ".openclaw" / ".env").read_text().endswith("OPENROUTER_API_KEY=old\n")
    assert (home / ".hermes" / ".env").read_text() == "OTHER=1"
    assert not calls.exists() or "openclaw" not in calls.read_text()


def test_free_preset_is_the_default_with_a_free_router_fallback_and_a_vision_model(sandbox):
    run, _, _, calls = sandbox
    assert run(f"{KEY}\ny\n").returncode == 0
    log = calls.read_text().splitlines()
    assert "hermes config set model.default ~z-ai/glm-latest:free" in log
    assert 'hermes config set fallback_providers [{"provider":"openrouter","model":"openrouter/free"}]' in log
    assert "hermes config set auxiliary.vision.model nvidia/nemotron-3.5-super-vl:free" in log
    assert not any("auxiliary.approval" in line for line in log)
    patch = Path(f"{calls}.stdin").read_text()
    assert '"primary": "openrouter/~z-ai/glm-latest:free"' in patch
    assert '"fallbacks": ["openrouter/openrouter/free"]' in patch
    assert '"utilityModel": "openrouter/~z-ai/glm-latest:free"' in patch
    assert '"imageModel": { "primary": "openrouter/nvidia/nemotron-3.5-super-vl:free"' in patch
    assert "embedding" not in patch


def test_paid_preset_sets_sonnet_with_helpers_and_embeddings(sandbox):
    run, _, _, calls = sandbox
    assert run(f"{KEY}\ny\n", "--paid").returncode == 0
    log = calls.read_text().splitlines()
    assert "hermes config set model.default ~anthropic/claude-sonnet-latest" in log
    assert "hermes config set auxiliary.approval.model ~anthropic/claude-haiku-latest" in log
    assert "hermes config set auxiliary.vision.model ~anthropic/claude-haiku-latest" in log
    patch = Path(f"{calls}.stdin").read_text()
    assert "openrouter/~anthropic/claude-sonnet-latest" in patch
    assert "openrouter/~openai/gpt-terra-latest" in patch
    assert "text-embedding-3-small" in patch
    assert "${OPENROUTER_API_KEY}" in patch  # left for OpenClaw to expand, not expanded by the shell
    assert '"imageModel": { "primary": "openrouter/~anthropic/claude-sonnet-latest"' in patch
    assert "glm" not in patch


def test_key_can_come_from_a_file_instead_of_a_prompt(sandbox, tmp_path):
    run, home, _, calls = sandbox
    key_file = tmp_path / "project.env"
    key_file.write_text(f"OTHER=1\nOPENROUTER_API_KEY={KEY}\n")
    result = run("y\n", "--key-file", str(key_file))
    assert result.returncode == 0, result.stderr
    assert (home / ".openclaw" / ".env").read_text().endswith(f"OPENROUTER_API_KEY={KEY}\n")
    assert KEY not in calls.read_text() + result.stdout + result.stderr
    assert "input hidden" not in result.stderr


def test_a_key_file_without_a_key_changes_nothing(sandbox, tmp_path):
    run, home, _, calls = sandbox
    key_file = tmp_path / "empty.env"
    key_file.write_text("OTHER=1\n")
    assert run("y\n", "--key-file", str(key_file)).returncode != 0
    assert (home / ".openclaw" / ".env").read_text().endswith("OPENROUTER_API_KEY=old\n")
    assert not calls.exists() or "openclaw" not in calls.read_text()
