"""The runner's own check of the agent's work, after the agent says "done" (#69).

It runs the verify command in the work clone (without the secret variables) and
uses its exit code instead of the agent's tests_passed. It also lists changes Jacob
should look at: existing test files that were modified, deleted or renamed, and
anything under .github/. Flags are for review only; they never block the push.
"""

from __future__ import annotations

import os
import shlex
import signal
import subprocess
import sys
from pathlib import Path

import agent
from git_ops import GitOps

# Product tests (MyBudget, Node's built-in runner; node expands the quoted glob itself),
# then the factory's own tests. shlex.split keeps the sh -c script as one argument.
PRODUCT_TEST_CMD = "node --test 'mybudget/tests/**/*.test.js'"
FACTORY_TEST_CMD = f"{shlex.quote(sys.executable)} -m pytest factory/runner/tests -q"
DEFAULT_VERIFY_CMD = "sh -c " + shlex.quote(f"{PRODUCT_TEST_CMD} && {FACTORY_TEST_CMD}")
DEFAULT_VERIFY_TIMEOUT_S = 600.0
# carcost/tests stays until carcost/ is removed, so a change to it is still flagged.
TEST_DIRS = ("mybudget/tests", "carcost/tests", "factory/runner/tests")
MAX_SUMMARY = 200

FLAG_TESTS_FAILED = "tests failed in the runner"


def verify_cmd_from_env() -> str:
    return os.environ.get("VERIFY_CMD") or DEFAULT_VERIFY_CMD


def verify_timeout_from_env() -> float:
    return float(os.environ.get("VERIFY_TIMEOUT_S") or DEFAULT_VERIFY_TIMEOUT_S)


def _last_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1][:MAX_SUMMARY] if lines else ""


def _format_seconds(seconds: float) -> str:
    return f"{seconds:g}"


def run_tests(workdir: Path, cmd: str, timeout_s: float) -> tuple[bool, str]:
    """Run cmd in workdir. Returns (passed, summary); passed means exit code 0."""
    try:
        proc = subprocess.Popen(
            shlex.split(cmd),
            cwd=workdir,
            env=agent.agent_env(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
    except (OSError, ValueError) as exc:
        return False, f"could not run tests: {exc}"[:MAX_SUMMARY]
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        return False, f"tests timed out after {_format_seconds(timeout_s)} s"
    summary = _last_line(stdout) or _last_line(stderr) or f"exit code {proc.returncode}"
    return proc.returncode == 0, summary


def change_flags(git: GitOps) -> list[str]:
    """Flags for changed existing tests and for any change under .github/ (origin/main...HEAD)."""
    flags = [f"changed existing test: {p}" for p in git.changed_files(*TEST_DIRS, diff_filter="MDR")]
    flags += [f"changed .github: {p}" for p in git.changed_files(".github")]
    return flags


def verify(workdir: Path, git: GitOps, fields: dict, cmd: str, timeout_s: float) -> dict:
    """Job fields from the runner's own check: tests_passed, agent_tests_passed, test_summary, flags."""
    passed, summary = run_tests(workdir, cmd, timeout_s)
    flags = [] if passed else [FLAG_TESTS_FAILED]
    flags += change_flags(git)
    return {
        "tests_passed": passed,
        "agent_tests_passed": fields.get("tests_passed"),
        "test_summary": summary,
        "flags": flags,
    }
