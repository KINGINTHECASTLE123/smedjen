"""Start the coding agent, enforce the timeout and read .factory/result.json.

AGENT_CMD unset -> the real Claude Code command (CLAUDE_CMD below).
AGENT_CMD set   -> that command line (split with shlex); the prompt is appended
                   as the last argument. Tests use `python fake_agent.py`.

With the sandbox, `wrap` turns the command into `docker run ...` (sandbox.py) and
`on_timeout` removes the container. result.json is read without following symlinks,
because the agent wrote the folder it is in.
"""

from __future__ import annotations

import json
import os
import shlex
import signal
import subprocess
from pathlib import Path

import sandbox

RESULT_STATUSES = {"done", "question", "stuck"}
SECRET_ENV = ("GITHUB_TOKEN", "GH_TOKEN", "RUNNER_GIT_TOKEN", "RUNNER_TOKEN")
# The runner's own tests get no secret at all, not even the model token.
TEST_SECRET_ENV = (*SECRET_ENV, sandbox.TOKEN_ENV)
KILL_GRACE_S = 10

# PLAN.md section 6: model, output, permissions and the tool allowlist.
CLAUDE_MODEL = "claude-opus-5-5"
ALLOWED_TOOLS = [
    "Read", "Edit", "Write", "Glob", "Grep",
    "Bash(python -m pytest:*)", "Bash(python3 -m pytest:*)", "Bash(pytest:*)", "Bash(node --test:*)",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git add:*)", "Bash(git commit:*)", "Bash(git log:*)",
]
DISALLOWED_TOOLS = ["Bash(git push:*)", "Bash(gh:*)", "WebFetch", "WebSearch"]


def build_command(prompt: str, agent_cmd: str | None = None) -> list[str]:
    if agent_cmd:
        return shlex.split(agent_cmd) + [prompt]
    return [
        "claude", "-p", prompt,
        "--model", CLAUDE_MODEL,
        "--output-format", "json",
        "--max-turns", "60",
        "--permission-mode", "acceptEdits",
        "--allowedTools", *ALLOWED_TOOLS,
        "--disallowedTools", *DISALLOWED_TOOLS,
        "--strict-mcp-config",
    ]


def agent_env(base: dict | None = None, remove: tuple[str, ...] = SECRET_ENV) -> dict:
    env = dict(os.environ if base is None else base)
    for name in remove:
        env.pop(name, None)
    return env


def test_env(base: dict | None = None) -> dict:
    return agent_env(base, TEST_SECRET_ENV)


def parse_claude_output(stdout: str) -> dict:
    """num_turns, duration_ms and total_cost_usd from Claude's JSON output, if present."""
    try:
        data = json.loads(stdout)
    except (TypeError, ValueError):
        return {}
    if isinstance(data, list):  # some versions print a list of messages; the result is last
        data = next((d for d in reversed(data) if isinstance(d, dict) and d.get("type") == "result"), {})
    if not isinstance(data, dict):
        return {}
    fields = {}
    for src, dst in (("num_turns", "agent_turns"), ("duration_ms", "agent_duration_ms"), ("total_cost_usd", "agent_cost_usd")):
        if isinstance(data.get(src), (int, float)) and not isinstance(data.get(src), bool):
            fields[dst] = data[src]
    return fields


def read_result(workdir: Path) -> dict | None:
    """.factory/result.json as a dict, or None. A symlink or a huge file counts as no result."""
    data = sandbox.read_untrusted(Path(workdir), ".factory", "result.json", max_bytes=1024 * 1024)
    if data is None:
        return None
    try:
        result = json.loads(data.decode("utf-8"))
    except ValueError:
        return None
    if not isinstance(result, dict) or result.get("status") not in RESULT_STATUSES:
        return None
    return result


def _kill_group(proc: subprocess.Popen) -> None:
    """SIGTERM the agent's process group, wait KILL_GRACE_S, then SIGKILL."""
    for sig, grace in ((signal.SIGTERM, KILL_GRACE_S), (signal.SIGKILL, None)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            pass
        try:
            proc.communicate(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            continue


def run(workdir: Path, prompt: str, agent_cmd: str | None = None, timeout_s: float = 1800,
        wrap=None, on_timeout=None) -> dict:
    """Run the agent in workdir and return the fields to store on the job.

    wrap(argv) -> argv runs it somewhere else (the sandbox); on_timeout() cleans up there.
    """
    command = build_command(prompt, agent_cmd)
    proc = subprocess.Popen(
        wrap(command) if wrap else command,
        cwd=workdir,
        env=agent_env(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, _ = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        if on_timeout:
            on_timeout()
        return {"status": "stuck", "stuck_reason": "timeout", "summary": None, "question": None, "tests_passed": None}

    fields = parse_claude_output(stdout)
    result = read_result(workdir)
    if result is None:
        reason = "agent gave no status" if proc.returncode == 0 else f"agent exit code {proc.returncode}"
        return {**fields, "status": "stuck", "stuck_reason": reason}
    status = result["status"]
    return {
        **fields,
        "status": status,
        "summary": result.get("summary"),
        "question": result.get("question"),
        "tests_passed": result.get("tests_passed"),
        "stuck_reason": result.get("summary") if status == "stuck" else None,
    }
