"""Test double for the coding agent.

Usage (as AGENT_CMD): python fake_agent.py [--status S] [--sleep N] [PROMPT]

At start it writes .factory/fake_agent_seen.json (its pid, the prompt it got and the
names of its environment variables, never values). Then it sleeps FAKE_AGENT_SLEEP
seconds and writes .factory/result.json in the current working directory with the
status from FAKE_AGENT_STATUS (done, question, stuck; "none" writes no file and
"invalid" writes broken JSON). Finally it prints a Claude-like JSON result on stdout.

With FAKE_AGENT_COMMIT=1 (or --commit) and status done or question, it first commits
one file, smoke/fake-agent.txt, in the current git checkout. That lets an end-to-end
test with the runner's work clone reach "pushed" and a PR instead of
"done without changes".
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("done", "question", "stuck", "none", "invalid")
CLAUDE_OUTPUT = {"type": "result", "subtype": "success", "num_turns": 7, "duration_ms": 4321, "total_cost_usd": 0.12}


def build_result(status: str) -> dict:
    if status == "done":
        return {"status": "done", "summary": "Fake agent: work done.", "question": None, "tests_passed": True}
    if status == "question":
        return {
            "status": "question",
            "summary": "Fake agent: stopped to ask.",
            "question": "Fake agent question?",
            "tests_passed": False,
        }
    return {"status": "stuck", "summary": "Fake agent: stuck on purpose.", "question": None, "tests_passed": False}


def commit_smoke_file(workdir: Path, prompt: str | None) -> None:
    """Write and commit smoke/fake-agent.txt; the commit message uses the task number from the prompt."""
    number = "?"
    if prompt and "# Task #" in prompt:
        number = prompt.split("# Task #", 1)[1].split(":", 1)[0].strip()
    smoke = workdir / "smoke" / "fake-agent.txt"
    smoke.parent.mkdir(parents=True, exist_ok=True)
    smoke.write_text(f"Fake agent smoke commit for #{number} at {datetime.now(timezone.utc).isoformat()}\n", encoding="utf-8")
    subprocess.run(["git", "add", str(smoke)], cwd=workdir, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", f"#{number}: fake agent smoke commit"], cwd=workdir, check=True, capture_output=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", default=os.environ.get("FAKE_AGENT_STATUS", "done"), choices=STATUSES)
    parser.add_argument("--sleep", type=float, default=float(os.environ.get("FAKE_AGENT_SLEEP", "0")))
    parser.add_argument("--commit", action="store_true", default=os.environ.get("FAKE_AGENT_COMMIT") == "1")
    parser.add_argument("prompt", nargs="?", default=None)
    args = parser.parse_args(argv)

    factory = Path.cwd() / ".factory"
    factory.mkdir(parents=True, exist_ok=True)
    seen = {"pid": os.getpid(), "prompt": args.prompt, "env_keys": sorted(os.environ)}
    (factory / "fake_agent_seen.json").write_text(json.dumps(seen), encoding="utf-8")

    time.sleep(max(args.sleep, 0.0))
    if args.commit and args.status in ("done", "question"):
        commit_smoke_file(Path.cwd(), args.prompt)
    out = factory / "result.json"
    if args.status == "invalid":
        out.write_text("{not json", encoding="utf-8")
    elif args.status != "none":
        out.write_text(json.dumps(build_result(args.status)), encoding="utf-8")
    print(json.dumps(CLAUDE_OUTPUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
