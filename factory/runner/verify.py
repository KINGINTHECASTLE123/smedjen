"""The runner's own check of the agent's work, after the agent says "done" (#69).

It runs the verify command in the work clone (without the secret variables) and
uses its exit code instead of the agent's tests_passed. It also lists changes Jacob
should look at: existing test files that were modified, deleted or renamed, and
anything under .github/. If the runner's tests fail, the job becomes "stuck" (no PR;
Jacob sets Approved to retry). The branch is still pushed so the work is kept. Other
flags are for review only: the job stays "done" and gets the Flagged label.
"""

from __future__ import annotations

import os
import re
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
# In the sandbox's test container Python is the image's `python`, not the runner's.
CONTAINER_VERIFY_CMD = "sh -c " + shlex.quote(f"{PRODUCT_TEST_CMD} && python -m pytest factory/runner/tests -q")
DEFAULT_VERIFY_TIMEOUT_S = 600.0
TEST_DIRS = ("mybudget/tests", "factory/runner/tests")
MAX_SUMMARY = 200

FLAG_TESTS_FAILED = "tests failed in the runner"

# Node's test runner ends with count lines ("ℹ pass 2" with the spec reporter, "# pass 2"
# with TAP), then "duration_ms", then the details of any failing test.
NODE_COUNT_RE = re.compile(r"^(?:ℹ|#) (tests|pass|fail) (\d+)$")
NODE_END_RE = re.compile(r"(?m)^(?:ℹ|#) duration_ms\b.*$")


def verify_cmd_from_env() -> str:
    return os.environ.get("VERIFY_CMD") or DEFAULT_VERIFY_CMD


def verify_timeout_from_env() -> float:
    return float(os.environ.get("VERIFY_TIMEOUT_S") or DEFAULT_VERIFY_TIMEOUT_S)


def _last_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1][:MAX_SUMMARY] if lines else ""


def _node_counts(text: str) -> dict[str, int]:
    counts = {}
    for line in (text or "").splitlines():
        m = NODE_COUNT_RE.match(line.strip())
        if m:
            counts[m.group(1)] = int(m.group(2))
    return counts


def summarize(stdout: str, stderr: str, returncode: int) -> str:
    """One line for the PR text. Only text: passed/failed comes from the exit code.

    With Node's counts in stdout: "node: P passed, F failed", and when no Node test
    failed, "; " plus the last line after Node's output (the factory's pytest summary).
    Without them (any other command): the last line of stdout, else of stderr.
    """
    counts = _node_counts(stdout)
    if "pass" not in counts or "fail" not in counts:
        return _last_line(stdout) or _last_line(stderr) or f"exit code {returncode}"
    node = f"node: {counts['pass']} passed, {counts['fail']} failed"
    if counts["fail"]:
        return node[:MAX_SUMMARY]  # the rest of stdout is Node's failure details
    rest = _last_line(NODE_END_RE.split(stdout)[-1])
    if not rest and returncode != 0:
        rest = _last_line(stderr) or f"exit code {returncode}"
    return (f"{node}; {rest}" if rest else node)[:MAX_SUMMARY]


def _format_seconds(seconds: float) -> str:
    return f"{seconds:g}"


def run_tests(workdir: Path, cmd: str, timeout_s: float, wrap=None, on_timeout=None) -> tuple[bool, str]:
    """Run cmd in workdir without secrets. Returns (passed, summary); passed means exit code 0.

    wrap(argv) -> argv runs it in the sandbox's test container; on_timeout() removes it.
    """
    try:
        argv = shlex.split(cmd)
        proc = subprocess.Popen(
            wrap(argv) if wrap else argv,
            cwd=workdir,
            env=agent.test_env(),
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
        if on_timeout:
            on_timeout()
        return False, f"tests timed out after {_format_seconds(timeout_s)} s"
    return proc.returncode == 0, summarize(stdout, stderr, proc.returncode)


def change_flags(git: GitOps) -> list[str]:
    """Flags for changed existing tests and for any change under .github/ (origin/main...HEAD)."""
    flags = [f"changed existing test: {p}" for p in git.changed_files(*TEST_DIRS, diff_filter="MDR")]
    flags += [f"changed .github: {p}" for p in git.changed_files(".github")]
    return flags


def verify(workdir: Path, git: GitOps, fields: dict, cmd: str, timeout_s: float, wrap=None, on_timeout=None) -> dict:
    """Job fields from the runner's own check: tests_passed, agent_tests_passed, test_summary, flags.

    Failing tests also set status "stuck" with the reason, so 03 does not open a PR.
    """
    passed, summary = run_tests(workdir, cmd, timeout_s, wrap, on_timeout)
    flags = [] if passed else [FLAG_TESTS_FAILED]
    flags += change_flags(git)
    result = {
        "tests_passed": passed,
        "agent_tests_passed": fields.get("tests_passed"),
        "test_summary": summary,
        "flags": flags,
    }
    if not passed:
        result.update(status="stuck", stuck_reason=f"{FLAG_TESTS_FAILED}: {summary}")
    return result
