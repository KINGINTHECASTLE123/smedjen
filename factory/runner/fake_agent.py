"""Test double for the coding agent.

Sleeps FAKE_AGENT_SLEEP seconds, then writes .factory/result.json in the current
working directory with the status from FAKE_AGENT_STATUS (done, question, stuck).
Both can also be given as arguments: fake_agent.py [--status S] [--sleep N].
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

STATUSES = ("done", "question", "stuck")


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
    args = parser.parse_args(argv)

    time.sleep(max(args.sleep, 0.0))
    out = Path.cwd() / ".factory" / "result.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_result(args.status)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
