"""Job store (state/jobs.json) and the single worker thread.

One job runs at a time. The worker runs the fake agent in a temporary directory,
reads .factory/result.json and stores status, summary and question on the job.
Real Claude, timeouts and git come in #2 and #3.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

FAKE_AGENT = Path(__file__).resolve().parent / "fake_agent.py"
RESULT_STATUSES = {"done", "question", "stuck"}


class BusyError(Exception):
    """A job is already running."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class JobStore:
    """Jobs keyed by issue number, persisted as one JSON file."""

    def __init__(self, state_dir: Path):
        self.path = Path(state_dir) / "jobs.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._jobs: dict[str, dict] = {}
        if self.path.exists():
            self._jobs = json.loads(self.path.read_text(encoding="utf-8") or "{}")
        self._mark_interrupted()

    def _mark_interrupted(self) -> None:
        changed = False
        for job in self._jobs.values():
            if job.get("status") == "running":
                job.update(status="stuck", stuck_reason="runner restarted", finished_at=_now())
                changed = True
        if changed:
            self._save()

    def _save(self) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._jobs, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def get(self, issue: int) -> dict | None:
        with self._lock:
            job = self._jobs.get(str(issue))
            return dict(job) if job else None

    def list(self, unacked: bool = False) -> list[dict]:
        with self._lock:
            jobs = [dict(j) for j in self._jobs.values()]
        if unacked:
            jobs = [j for j in jobs if j["status"] != "running" and not j.get("acked")]
        return sorted(jobs, key=lambda j: j["issue"])

    def busy(self) -> bool:
        with self._lock:
            return any(j["status"] == "running" for j in self._jobs.values())

    def start(self, request: dict) -> dict:
        """Store a new running job; raise BusyError if one is already running."""
        with self._lock:
            if self.busy():
                raise BusyError()
            job = {
                "issue": request["issue"],
                "title": request.get("title", ""),
                "attempt": request.get("attempt", 1),
                "branch": f"issue-{request['issue']}",
                "status": "running",
                "summary": None,
                "question": None,
                "stuck_reason": None,
                "tests_passed": None,
                "started_at": _now(),
                "finished_at": None,
                "acked": False,
            }
            self._jobs[str(job["issue"])] = job
            self._save()
            return dict(job)

    def finish(self, issue: int, **fields) -> dict:
        with self._lock:
            job = self._jobs[str(issue)]
            job.update(fields, finished_at=_now())
            self._save()
            return dict(job)

    def ack(self, issue: int) -> dict:
        with self._lock:
            job = self._jobs[str(issue)]
            job["acked"] = True
            self._save()
            return dict(job)


def run_fake_agent(workdir: Path) -> dict:
    """Run fake_agent.py in workdir and return the fields to store on the job."""
    proc = subprocess.run(
        [sys.executable, str(FAKE_AGENT)],
        cwd=workdir,
        env=dict(os.environ),
        capture_output=True,
        text=True,
    )
    result_file = workdir / ".factory" / "result.json"
    try:
        result = json.loads(result_file.read_text(encoding="utf-8"))
        status = result["status"]
        if status not in RESULT_STATUSES:
            raise ValueError(status)
    except (OSError, ValueError, KeyError, TypeError):
        if proc.returncode != 0:
            return {"status": "stuck", "stuck_reason": f"agent exit code {proc.returncode}"}
        return {"status": "stuck", "stuck_reason": "agent gave no status"}
    return {
        "status": status,
        "summary": result.get("summary"),
        "question": result.get("question"),
        "tests_passed": result.get("tests_passed"),
        "stuck_reason": result.get("summary") if status == "stuck" else None,
    }


class Worker:
    """Starts at most one background thread at a time."""

    def __init__(self, store: JobStore, agent=run_fake_agent):
        self.store = store
        self.agent = agent

    def submit(self, request: dict) -> dict:
        job = self.store.start(request)
        threading.Thread(target=self._run, args=(job["issue"],), daemon=True).start()
        return job

    def _run(self, issue: int) -> None:
        try:
            with tempfile.TemporaryDirectory(prefix=f"smedjen-issue-{issue}-") as tmp:
                fields = self.agent(Path(tmp))
        except Exception as exc:  # never leave a job running forever
            fields = {"status": "stuck", "stuck_reason": f"runner error: {exc}"}
        self.store.finish(issue, **fields)
