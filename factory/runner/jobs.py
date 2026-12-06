"""Job store (state/jobs.json) and the single worker thread.

One job runs at a time. The worker renders the prompt from the request, runs the
agent (agent.py) in a temporary directory and stores the result on the job.
The git work clone comes in #3.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

import agent
import prompt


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
                "agent_turns": None,
                "agent_duration_ms": None,
                "agent_cost_usd": None,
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


class Worker:
    """Starts at most one background thread at a time."""

    def __init__(self, store: JobStore, agent_fn=None, agent_cmd: str | None = None, timeout_s: float = 1800):
        """agent_fn(workdir, request) -> fields; default: render the prompt and run agent.run."""
        self.store = store
        self.agent_cmd = agent_cmd
        self.timeout_s = timeout_s
        self.agent_fn = agent_fn or self._run_agent

    def _run_agent(self, workdir: Path, request: dict) -> dict:
        text = prompt.render_request(request)
        return agent.run(workdir, text, agent_cmd=self.agent_cmd, timeout_s=self.timeout_s)

    def submit(self, request: dict) -> dict:
        job = self.store.start(request)
        threading.Thread(target=self._run, args=(job["issue"], dict(request)), daemon=True).start()
        return job

    def _run(self, issue: int, request: dict) -> None:
        try:
            with tempfile.TemporaryDirectory(prefix=f"smedjen-issue-{issue}-") as tmp:
                fields = self.agent_fn(Path(tmp), request)
        except Exception as exc:  # never leave a job running forever
            fields = {"status": "stuck", "stuck_reason": f"runner error: {exc}"}
        self.store.finish(issue, **fields)
