"""05-ai/agents/ai.mjs and routes.json, run against stand-ins for the agent CLIs."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from _lib import repo_root

AGENTS_DIR = repo_root() / "05-ai" / "agents"
SCRIPT = AGENTS_DIR / "ai.mjs"
ROUTES = AGENTS_DIR / "routes.json"

# Records every call as "name arg arg ..." on one line, and exits with $STUB_<NAME>_EXIT.
STUB = """#!/usr/bin/env bash
name=$(basename "$0")
{ printf '%s' "$name"; printf ' %q' "$@"; echo; } >>"$CALLS"
echo "$name ${ENABLE_CLAUDEAI_MCP_SERVERS:-unset}" >>"$CALLS.env"
var="STUB_$(echo "$name" | tr a-z A-Z)_EXIT"
code="${!var:-0}"
if [ "$code" = "SIGINT" ]; then kill -INT $$; fi
exit "$code"
"""


@pytest.fixture
def lab(tmp_path: Path):
    bin_dir, calls = tmp_path / "bin", tmp_path / "calls"
    bin_dir.mkdir()
    calls.touch()
    # The test PATH holds only the stand-ins and the system tools they use, so a test can
    # never reach a real agent that happens to be installed in /usr/bin.
    for tool in ("node", "bash", "env", "basename", "tr", "cat"):
        os.symlink(shutil.which(tool), bin_dir / tool)

    def install(*names: str) -> None:
        for name in names:
            (bin_dir / name).write_text(STUB)
            (bin_dir / name).chmod(0o755)

    install("claude", "codex", "agy", "hermes")

    def run(*args: str, stdin: str = "", env: dict[str, str] | None = None, routes: Path | None = None):
        full = {"PATH": str(bin_dir), "HOME": str(tmp_path), "CALLS": str(calls), **(env or {})}
        if routes:
            full["AI_ROUTES_FILE"] = str(routes)
        return subprocess.run(
            [str(bin_dir / "node"), str(SCRIPT), *args], input=stdin, env=full, capture_output=True, text=True, timeout=60
        )

    def called() -> list[str]:
        return [line.split()[0] for line in calls.read_text().splitlines()]

    return run, called, calls, bin_dir, install


@pytest.mark.parametrize(
    ("prompt", "role"),
    [
        ("review the last commit for bugs", "review"),
        ("design the caching layer and weigh the trade-offs", "plan"),
        ("fix the failing login test", "code"),
        ("update the readme", "code"),
        ("summarise the whole codebase", "long"),
        ("what is a mutex", "quick"),
        ("explain in detail how the request lifecycle in this framework works across middleware and handlers", "code"),
    ],
)
def test_the_role_comes_from_the_prompt(lab, prompt, role):
    run, *_ = lab
    result = run("--dry-run", prompt)
    assert result.returncode == 0, result.stderr
    assert f"role {role} " in result.stderr


def test_a_media_file_sends_the_task_to_the_vision_route(lab):
    run, *_ = lab
    result = run("--dry-run", "-i", "/tmp/shot.png", "what is wrong here")
    assert "role vision" in result.stderr
    lines = result.stdout.splitlines()
    codex = next(line for line in lines if line.startswith("codex"))
    # -i takes a list of files, so the prompt has to come before it.
    assert codex.index("'what is wrong here'") < codex.index("-i /tmp/shot.png")
    assert not any(line.startswith("hermes") for line in lines)  # Hermes cannot take the image


def test_a_path_to_a_pdf_in_the_prompt_counts_as_media(lab):
    run, *_ = lab
    assert "role vision" in run("--dry-run", "summarise ~/docs/spec.pdf").stderr


def test_the_next_agent_runs_only_when_the_first_one_fails(lab):
    run, called, *_ = lab
    result = run("fix the failing login test", env={"STUB_CODEX_EXIT": "1"})
    assert result.returncode == 0, result.stderr
    assert called() == ["codex", "claude"]
    assert "trying the next candidate" in result.stderr


def test_a_working_first_agent_ends_the_run(lab):
    run, called, *_ = lab
    assert run("fix the failing login test").returncode == 0
    assert called() == ["codex"]


def test_when_every_agent_fails_the_last_exit_code_is_returned(lab):
    run, called, *_ = lab
    result = run("--role", "free", "hi", env={"STUB_HERMES_EXIT": "2"})
    assert result.returncode == 2
    assert called() == ["hermes", "hermes"]


def test_a_missing_agent_is_skipped(lab):
    run, called, _, bin_dir, _ = lab
    (bin_dir / "codex").unlink()
    result = run("fix the failing login test")
    assert result.returncode == 0
    assert "skipping codex: not installed" in result.stderr
    assert called() == ["claude"]


def test_ctrl_c_in_an_agent_does_not_start_another(lab):
    run, called, *_ = lab
    result = run("fix the failing login test", env={"STUB_CODEX_EXIT": "SIGINT"})
    assert result.returncode == 130
    assert called() == ["codex"]


def test_read_only_turns_every_write_route_into_a_read_route(lab):
    run, *_ = lab
    out = run("--dry-run", "--read-only", "fix the failing login test").stdout
    assert "-s read-only" in out and "workspace-write" not in out
    assert "--permission-mode plan" in out and "--mode plan" in out and "accept-edits" not in out


def test_write_routes_can_edit(lab):
    run, *_ = lab
    out = run("--dry-run", "fix the failing login test").stdout
    assert "-s workspace-write" in out and "--mode accept-edits" in out


def test_choosing_an_agent_skips_routing(lab):
    run, called, *_ = lab
    result = run("--agent", "claude", "--model", "opus", "what is a mutex")
    assert result.returncode == 0
    assert called() == ["claude"]


def test_model_without_agent_is_refused(lab):
    run, *_ = lab
    assert run("--model", "opus", "hi").returncode == 2


def test_the_prompt_can_come_from_standard_input(lab):
    run, _, calls, _, _ = lab
    assert run("--role", "free", stdin="why is the build red\n").returncode == 0
    assert "why\\ is\\ the\\ build\\ red" in calls.read_text()


def test_a_prompt_that_starts_with_a_subcommand_word_is_still_a_prompt(lab):
    run, *_ = lab
    result = run("--dry-run", "update the readme")
    assert "role code" in result.stderr


def test_a_route_that_names_an_unknown_agent_is_refused(lab, tmp_path):
    run, *_ = lab
    bad = json.loads(ROUTES.read_text())
    bad["roles"]["code"]["route"][0]["agent"] = "gpt-in-a-box"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad))
    result = run("--dry-run", "hi", routes=path)
    assert result.returncode == 2 and "unknown agent" in result.stderr


def test_the_shipped_routes_only_use_known_agents_and_have_no_dead_rules():
    cfg = json.loads(ROUTES.read_text())
    assert cfg["default_role"] in cfg["roles"]
    for rule in cfg["rules"]:
        assert rule["role"] in cfg["roles"]
    for role in cfg["roles"].values():
        assert role["route"] and all(c["agent"] in {"claude", "codex", "agy", "hermes"} for c in role["route"])


# ---- ai --check ----------------------------------------------------------------


def test_a_passing_check_stops_at_the_first_agent(lab):
    run, called, *_ = lab
    result = run("--check", "true", "fix the failing login test")
    assert result.returncode == 0, result.stderr
    assert called() == ["codex"] and "check passed" in result.stderr


def test_a_failed_check_hands_the_task_and_the_error_to_the_next_agent(lab, tmp_path):
    run, called, calls, *_ = lab
    # Fails after the first agent, passes after the second.
    check = f"test -e {tmp_path}/seen || {{ : >{tmp_path}/seen; echo expected-200-got-500; exit 1; }}"
    result = run("--check", check, "fix the failing login test")
    assert result.returncode == 0, result.stderr
    assert called() == ["codex", "claude"]
    first, second = calls.read_text().splitlines()
    assert "expected-200-got-500" not in first
    assert "expected-200-got-500" in second and "fix the failing login test" in second


def test_when_no_agent_satisfies_the_check_the_run_fails(lab):
    run, called, *_ = lab
    result = run("--role", "ladder", "--check", "false", "fix it")
    assert result.returncode == 1
    assert called() == ["claude", "claude", "codex"]


def test_only_a_route_that_says_so_starts_claude_without_account_connectors(lab):
    run, _, calls, *_ = lab
    run("--role", "ladder", "--check", "true", "fix it")
    run("--role", "review", "look at it")
    assert Path(f"{calls}.env").read_text().splitlines() == ["claude false", "claude unset"]


def test_the_next_agent_sees_only_the_end_of_a_long_check(lab):
    run, _, calls, *_ = lab
    run("--check", "for ((i = 1; i <= 500; i++)); do echo line-$i-; done; false", "fix the failing login test")
    second = calls.read_text().splitlines()[1]
    assert "line-500-" in second and "line-400-" not in second


def test_a_check_that_cannot_run_stops_instead_of_escalating(lab):
    run, called, *_ = lab
    result = run("--check", "no-such-command", "fix the failing login test")
    assert result.returncode == 2 and "could not run" in result.stderr
    assert called() == ["codex"]


def test_the_ladder_raises_effort_and_needs_a_check(lab):
    run, *_ = lab
    refused = run("--role", "ladder", "--dry-run", "fix it")
    assert refused.returncode == 2 and "needs --check" in refused.stderr
    lines = run("--role", "ladder", "--dry-run", "--check", "npm test", "fix it").stdout.splitlines()
    assert "--effort low" in lines[0] and "--effort high" in lines[1]
    assert lines[2].startswith("codex") and lines[-1] == "check: npm test"


def test_effort_reaches_codex(lab, tmp_path):
    run, *_ = lab
    cfg = json.loads(ROUTES.read_text())
    cfg["roles"]["code"]["route"][0]["effort"] = "low"
    path = tmp_path / "effort.json"
    path.write_text(json.dumps(cfg))
    assert "-c model_reasoning_effort=low" in run("--role", "code", "--dry-run", "hi", routes=path).stdout


@pytest.mark.parametrize("args", [("--check", " "), ("--check", "true", "--read-only")])
def test_a_check_that_makes_no_sense_is_refused(lab, args):
    run, called, *_ = lab
    assert run(*args, "fix the failing login test").returncode == 2
    assert called() == []


# ---- ai update openclaw ------------------------------------------------------


def _openclaw_lab(lab, installed: str, latest: str):
    run, _, calls, bin_dir, install = lab
    install("systemctl")
    (bin_dir / "openclaw").write_text(
        "#!/usr/bin/env bash\n"
        'echo "openclaw $*" >>"$CALLS"\n'
        f'[ "$1" = "--version" ] && echo "OpenClaw {installed} (abc)"\n'
        "exit 0\n"
    )
    (bin_dir / "npm").write_text(
        f'#!/usr/bin/env bash\necho "npm $*" >>"$CALLS"\n[ "$1" = "view" ] && echo "{latest}"\nexit 0\n'
    )
    for name in ("openclaw", "npm"):
        (bin_dir / name).chmod(0o755)
    return run, calls, {"AI_NPM": str(bin_dir / "npm")}


def test_update_does_nothing_when_openclaw_is_current(lab):
    run, calls, env = _openclaw_lab(lab, "2026.12.15", "2026.12.15")
    result = run("update", "openclaw", env=env)
    assert result.returncode == 0 and "is current" in result.stdout
    assert "npm install" not in calls.read_text()


def test_update_installs_validates_and_restarts_in_that_order(lab):
    run, calls, env = _openclaw_lab(lab, "2026.12.15", "2026.12.99")
    result = run("update", "openclaw", env=env)
    assert result.returncode == 0, result.stderr
    log = calls.read_text()
    assert "npm install -g --prefix" in log and "openclaw@2026.12.99" in log and "--allow-scripts=openclaw" in log
    assert log.index("npm install") < log.index("openclaw config validate") < log.index("systemctl --user restart")


def test_update_does_not_restart_when_the_new_version_rejects_the_config(lab):
    run, calls, env = _openclaw_lab(lab, "2026.12.15", "2026.12.99")
    bin_dir = Path(env["AI_NPM"]).parent
    (bin_dir / "openclaw").write_text(
        '#!/usr/bin/env bash\necho "openclaw $*" >>"$CALLS"\n'
        '[ "$1" = "--version" ] && echo "OpenClaw 2026.12.15 (abc)" && exit 0\n'
        '[ "$1" = "config" ] && exit 1\nexit 0\n'
    )
    result = run("update", "openclaw", env=env)
    assert result.returncode == 1 and "NOT restarted" in result.stderr
    assert "systemctl" not in calls.read_text()


def test_update_dry_run_installs_nothing(lab):
    run, calls, env = _openclaw_lab(lab, "2026.12.15", "2026.12.99")
    result = run("update", "openclaw", "--dry-run", env=env)
    assert result.returncode == 0 and "openclaw@2026.12.99" in result.stdout
    assert "npm install" not in calls.read_text()


# ---- ai doctor ---------------------------------------------------------------


class _FakeOpenRouter(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - http.server API
        if self.path == "/key":
            body = {"data": {"usage": 0.01, "limit": 10, "expires_at": "2099-01-01T00:00:00Z",
                             "free_model_daily_requests": {"used": 48, "limit": 50, "remaining": 2}}}
        else:
            body = {"data": [{"id": "openrouter/free"}]}  # the GLM model is "missing"
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):  # noqa: A002 - keep the test output quiet
        pass


def test_doctor_flags_low_free_requests_and_models_missing_from_the_live_list(lab):
    run, _, _, bin_dir, install = lab
    install("systemctl", "openclaw", "topgrade")
    (bin_dir / "agy").write_text(
        "#!/usr/bin/env bash\n"
        '[ "$1" = "models" ] && printf "gemini-4-neon-high\\tx\\n" && exit 0\n'
        "echo 1.0\n"
    )
    (bin_dir / "agy").chmod(0o755)
    server = HTTPServer(("127.0.0.1", 0), _FakeOpenRouter)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        result = run(
            "doctor",
            env={"OPENROUTER_API_KEY": "sk-or-test", "OPENROUTER_BASE_URL": f"http://127.0.0.1:{server.server_port}"},
        )
    finally:
        server.shutdown()
    out = result.stdout
    assert "sk-or-test" not in out + result.stderr
    assert "free requests today: 48 used, 2 left of 50" in out and "WARN" in out
    assert "~z-ai/glm-latest:free is not in OpenRouter's list" in out
    assert "gemini-4-neon-medium is not in" in out  # the stub agy lists only the "high" model
    assert result.returncode == 1
