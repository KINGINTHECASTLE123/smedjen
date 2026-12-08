"""Evaluation table: one Markdown row per factory task, plus a Total row (#70).

    python3 factory/runner/metrics.py --issues FILE [--jobs FILE] [--runs FILE] [--only 22,24]

--issues is the output of
    gh issue list --state all --limit 500 --json number,title,state,stateReason,labels,comments
--jobs is the runner's state/jobs.json (last attempt per issue) and --runs its
state/runs.jsonl (every finished attempt). A run in both (same issue, attempt and
started_at) is counted once. Stdlib only, reads files only, no network.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent
DEFAULT_JOBS = RUNNER_DIR / "state" / "jobs.json"
DEFAULT_RUNS = RUNNER_DIR / "state" / "runs.jsonl"

STATE_LABELS = [
    "Ideas", "Refining", "Ready for approval", "Approved", "Building",
    "Your QA", "Done", "Waiting for you", "Stuck",
]

HEADER = [
    "Issue", "Title", "Spec revisions", "Questions (refinement)", "Questions (build)",
    "Attempts", "Stuck", "Result", "Agent minutes", "Turns", "Cost (USD)",
]

DASH = "–"
REV_RE = re.compile(r"\brev=(\d+)")
NUMBERED_RE = re.compile(r"^\s*\d+\.\s")


class CannotRead(Exception):
    def __init__(self, path, reason):
        super().__init__(f"cannot read {path}: {reason}")


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CannotRead(path, exc) from None


def load_issues(path: Path) -> list[dict]:
    data = _read_json(path)
    if not isinstance(data, list):
        raise CannotRead(path, "expected a JSON list of issues")
    return data


def load_runs(jobs_path: Path, runs_path: Path) -> list[dict]:
    """All runs from jobs.json and runs.jsonl, each (issue, attempt, started_at) once."""
    runs: list[dict] = []
    if Path(runs_path).exists():
        try:
            lines = Path(runs_path).read_text(encoding="utf-8").splitlines()
            runs += [json.loads(line) for line in lines if line.strip()]
        except (OSError, ValueError) as exc:
            raise CannotRead(runs_path, exc) from None
    if Path(jobs_path).exists():
        jobs = _read_json(jobs_path) or {}
        runs += list(jobs.values()) if isinstance(jobs, dict) else list(jobs)
    seen, unique = set(), []
    for run in runs:
        key = (run.get("issue"), run.get("attempt"), run.get("started_at"))
        if key not in seen:
            seen.add(key)
            unique.append(run)
    return unique


def _starts(body: str, marker: str) -> bool:
    return (body or "").lstrip().startswith(marker)


def refinement_questions(body: str) -> int:
    """Numbered lines under '### Questions for Jacob', up to the next heading."""
    count, inside = 0, False
    for line in (body or "").splitlines():
        if line.startswith("#"):
            inside = line.strip() == "### Questions for Jacob"
        elif inside and NUMBERED_RE.match(line):
            count += 1
    return count


def result(issue: dict) -> str:
    labels = [l.get("name") if isinstance(l, dict) else l for l in issue.get("labels", [])]
    state = (issue.get("state") or "").upper()
    if state == "CLOSED" and "Done" in labels:
        return "done"
    if (issue.get("stateReason") or "").upper() == "NOT_PLANNED":
        return "dropped"
    for name in labels:
        if name in STATE_LABELS:
            return name
    return state.lower() or DASH


def issue_row(issue: dict, runs: list[dict]) -> dict:
    bodies = [c.get("body") or "" for c in issue.get("comments", [])]
    specs = [b for b in bodies if _starts(b, "<!-- smedjen:spec")]
    revs = [int(m.group(1)) for b in specs for m in [REV_RE.search(b.splitlines()[0])] if m]
    mine = [r for r in runs if r.get("issue") == issue["number"]]

    def total(field):
        return sum(r[field] for r in mine if r.get(field) is not None)

    return {
        "number": issue["number"],
        "title": issue.get("title", ""),
        "revisions": max(revs, default=0),
        "q_refine": sum(refinement_questions(b) for b in specs),
        "q_build": sum(_starts(b, "<!-- smedjen:question") for b in bodies),
        "attempts": sum(_starts(b, "<!-- smedjen:status start") for b in bodies),
        "stuck": sum(_starts(b, "<!-- smedjen:status stuck") for b in bodies),
        "result": result(issue),
        "has_runs": bool(mine),
        "minutes": total("agent_duration_ms") / 60000,
        "turns": total("agent_turns"),
        "cost": total("agent_cost_usd"),
    }


def _line(cells) -> str:
    return "| " + " | ".join(str(c) for c in cells) + " |"


def render(rows: list[dict]) -> str:
    out = [_line(HEADER), "|" + "---|" * len(HEADER)]
    for r in rows:
        runner = (f"{r['minutes']:.1f}", r["turns"], f"{r['cost']:.2f}") if r["has_runs"] else (DASH,) * 3
        title = r["title"].replace("|", "\\|")
        out.append(_line([f"#{r['number']}", title, r["revisions"], r["q_refine"], r["q_build"],
                          r["attempts"], r["stuck"], r["result"], *runner]))
    n = len(rows)
    out.append(_line([
        "**Total**", f"{n} issue{'' if n == 1 else 's'}",
        *(sum(r[k] for r in rows) for k in ("revisions", "q_refine", "q_build", "attempts", "stuck")),
        f"{sum(r['result'] == 'done' for r in rows)} done",
        f"{sum(r['minutes'] for r in rows):.1f}",
        sum(r["turns"] for r in rows),
        f"{sum(r['cost'] for r in rows):.2f}",
    ]))
    return "\n".join(out) + "\n"


def build_table(issues: list[dict], runs: list[dict], only: set[int] | None = None) -> str:
    tasks = [
        i for i in issues
        if any(_starts(c.get("body"), "<!-- smedjen:spec") for c in i.get("comments", []))
        and (only is None or i["number"] in only)
    ]
    return render([issue_row(i, runs) for i in sorted(tasks, key=lambda i: i["number"])])


def _only(value: str) -> set[int]:
    try:
        return {int(x) for x in value.split(",") if x.strip()}
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected issue numbers like 22,24, got {value!r}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="metrics", description="Print the evaluation table as Markdown.")
    parser.add_argument("--issues", required=True, type=Path, help="gh issue list --json output")
    parser.add_argument("--jobs", type=Path, default=DEFAULT_JOBS, help="runner state/jobs.json")
    parser.add_argument("--runs", type=Path, default=DEFAULT_RUNS, help="runner state/runs.jsonl")
    parser.add_argument("--only", type=_only, default=None, help="comma-separated issue numbers")
    args = parser.parse_args(argv)
    try:
        issues = load_issues(args.issues)
        runs = load_runs(args.jobs, args.runs)
    except CannotRead as exc:
        print(f"metrics: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(build_table(issues, runs, args.only))
    return 0


if __name__ == "__main__":
    sys.exit(main())
