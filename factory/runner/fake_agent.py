"""Test double for the coding agent.

Usage (as AGENT_CMD): python fake_agent.py [--status S] [--sleep N] [PROMPT]

At start it writes .factory/fake_agent_seen.json (its pid, the prompt it got and the
names of its environment variables, never values). Then it sleeps FAKE_AGENT_SLEEP
seconds and writes .factory/result.json in the current working directory with the
status from FAKE_AGENT_STATUS (done, question, stuck; "none" writes no file and
"invalid" writes broken JSON). Finally it prints a Claude-like JSON result on stdout.
"""

from __future__ import annotations

import argparse
import json
import os
import time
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", default=os.environ.get("FAKE_AGENT_STATUS", "done"), choices=STATUSES)
    parser.add_argument("--sleep", type=float, default=float(os.environ.get("FAKE_AGENT_SLEEP", "0")))
    parser.add_argument("prompt", nargs="?", default=None)
    args = parser.parse_args(argv)

    factory = Path.cwd() / ".factory"
    factory.mkdir(parents=True, exist_ok=True)
    seen = {"pid": os.getpid(), "prompt": args.prompt, "env_keys": sorted(os.environ)}
    (factory / "fake_agent_seen.json").write_text(json.dumps(seen), encoding="utf-8")

    time.sleep(max(args.sleep, 0.0))
    out = factory / "result.json"
    if args.status == "invalid":
        out.write_text("{not json", encoding="utf-8")
    elif args.status != "none":
        out.write_text(json.dumps(build_result(args.status)), encoding="utf-8")
    print(json.dumps(CLAUDE_OUTPUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
