"""Job store (state/jobs.json) and the single worker thread.

One job runs at a time. With a GitOps (git_ops.py) the worker prepares the work
clone on issue-N, runs the agent there, verifies a "done" with new commits
(verify.py: its own test run and flags) and pushes the branch afterwards; without
one (tests) the agent runs in a temporary directory. A failed git command makes
the job stuck with reason "git: <short message>" (token removed).

With a Sandbox (sandbox.py, AGENT_SANDBOX=container) the work clone is the trusted
clone: the agent runs in a container on a fresh copy (WORKSPACE_DIR), its commits come
back as a git bundle, the runner pushes from the trusted clone, and the runner's tests
run on a clean copy of what was pushed, in a container with no network and no secrets.
If the sandbox is not ready the job is stuck ("sandbox: ..."); there is no fallback.

Every finished job is also appended as one JSON line to state/runs.jsonl, the run
log that keeps every attempt (jobs.json keeps only the last one per issue).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

import agent
import prompt
import sandbox as sandbox_mod
import verify
from git_ops import GitError, GitOps
from sandbox import Sandbox, SandboxError

BUNDLE = ".factory/agent.bundle"
BUNDLE_TIMEOUT_S = 300


class BusyError(Exception):
    """A job is already running."""


class UnackedError(Exception):
    """The issue's last job is finished but not acked yet."""

    def __init__(self, issue: int):
        super().__init__(f"issue {issue} has a finished job that is not acked yet")
        self.issue = issue


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class JobStore:
    """Jobs keyed by issue number, persisted as one JSON file."""

    def __init__(self, state_dir: Path):
        self.path = Path(state_dir) / "jobs.json"
        self.runs_path = Path(state_dir) / "runs.jsonl"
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
        """Store a new running job.

        Raise BusyError if one is already running, and UnackedError if this issue's
        stored job is finished but not acked (a new job would overwrite its result).
        """
        with self._lock:
            if self.busy():
                raise BusyError()
            previous = self._jobs.get(str(request["issue"]))
            if previous and previous.get("status") != "running" and not previous.get("acked"):
                raise UnackedError(request["issue"])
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
                "agent_tests_passed": None,
                "test_summary": None,
                "flags": None,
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
            with self.runs_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(job) + "\n")
            return dict(job)

    def ack(self, issue: int) -> dict:
        with self._lock:
            job = self._jobs[str(issue)]
            job["acked"] = True
            self._save()
            return dict(job)


class Worker:
    """Starts at most one background thread at a time."""

    def __init__(
        self,
        store: JobStore,
        agent_fn=None,
        agent_cmd: str | None = None,
        timeout_s: float = 1800,
        git: GitOps | None = None,
        verify_cmd: str | None = None,
        verify_timeout_s: float | None = None,
        sandbox: Sandbox | None = None,
        workspace_dir: Path | None = None,
    ):
        """agent_fn(workdir, request) -> fields; default: render the prompt and run agent.run.

        verify_cmd / verify_timeout_s: the runner's own test run after "done" (verify.py);
        None = VERIFY_CMD / VERIFY_TIMEOUT_S from the environment, or their defaults.
        sandbox / workspace_dir: run the agent and the tests in containers (needs git).
        """
        self.store = store
        self.git = git
        self.sandbox = sandbox
        self.workspace_dir = Path(workspace_dir) if workspace_dir else None
        self.verify_cmd = verify_cmd or verify.verify_cmd_from_env()
        self.verify_timeout_s = verify_timeout_s if verify_timeout_s is not None else verify.verify_timeout_from_env()
        self.agent_cmd = agent_cmd
        self.timeout_s = timeout_s
        self.agent_fn = agent_fn or self._run_agent

    def _run_agent(self, workdir: Path, request: dict) -> dict:
        text = prompt.render_request(request)
        if self.sandbox is None:
            return agent.run(workdir, text, agent_cmd=self.agent_cmd, timeout_s=self.timeout_s)
        name = f"smedjen-agent-issue-{request['issue']}"
        self.sandbox.kill(name)  # a leftover from a crashed runner
        return agent.run(
            workdir, text, agent_cmd=self.agent_cmd, timeout_s=self.timeout_s,
            wrap=lambda argv: self.sandbox.agent_args(workdir, name, argv),
            on_timeout=lambda: self.sandbox.kill(name),
        )

    def submit(self, request: dict) -> dict:
        job = self.store.start(request)
        threading.Thread(target=self._run, args=(job["issue"], dict(request)), daemon=True).start()
        return job

    def run_job(self, issue: int, request: dict) -> dict:
        """Run one job synchronously and return the fields to store on it."""
        try:
            if self.git is None:
                with tempfile.TemporaryDirectory(prefix=f"smedjen-issue-{issue}-") as tmp:
                    return self.agent_fn(Path(tmp), request)
            if self.sandbox is not None:
                return self._run_sandboxed(issue, request)
            workdir = self.git.prepare(issue)
            fields = self.agent_fn(workdir, request)
            try:
                # Push first (done without commits becomes stuck here), then the runner's own
                # check: failing tests turn the job stuck, but the pushed work is kept.
                fields = self.git.finish(issue, fields)
                if fields.get("status") == "done":
                    fields = {**fields, **verify.verify(workdir, self.git, fields, self.verify_cmd, self.verify_timeout_s)}
                return fields
            except GitError as exc:  # keep the agent's summary, turns and cost
                return {**fields, "status": "stuck", "stuck_reason": f"git: {exc}"}
        except GitError as exc:
            return {"status": "stuck", "stuck_reason": f"git: {exc}"}
        except Exception as exc:  # never leave a job running forever
            return {"status": "stuck", "stuck_reason": f"runner error: {exc}"}

    def _run_sandboxed(self, issue: int, request: dict) -> dict:
        """The sandbox flow; the runner never runs git in the agent's folder."""
        try:
            self.sandbox.check_ready()
        except SandboxError as exc:
            return {"status": "stuck", "stuck_reason": f"sandbox: {exc}"}
        workspace = self.workspace_dir
        self.git.prepare(issue)
        base = self.git.make_workspace(workspace)
        fields = self.agent_fn(workspace, request)
        try:
            if fields.get("status") in ("done", "question"):
                self._import_agent_commits(issue, workspace, base)
            fields = self.git.finish(issue, fields)
            if fields.get("status") == "done":
                self.git.make_workspace(workspace)  # test exactly what was pushed
                name = f"smedjen-tests-issue-{issue}"
                fields = {**fields, **verify.verify(
                    workspace, self.git, fields, self.verify_cmd, self.verify_timeout_s,
                    wrap=lambda argv: self.sandbox.tool_args(workspace, argv, name),
                    on_timeout=lambda: self.sandbox.kill(name),
                )}
            return fields
        except GitError as exc:  # keep the agent's summary, turns and cost
            return {**fields, "status": "stuck", "stuck_reason": f"git: {exc}"}

    def _import_agent_commits(self, issue: int, workspace: Path, base: str) -> None:
        """Bundle the agent's commits in a container (no network), copy the file out safely, fetch it here."""
        name = f"smedjen-bundle-issue-{issue}"
        argv = self.sandbox.tool_args(workspace, ["git", "bundle", "create", BUNDLE, "HEAD", f"^{base}"], name)
        try:
            proc = subprocess.run(argv, capture_output=True, text=True, timeout=BUNDLE_TIMEOUT_S, check=False)
        except subprocess.TimeoutExpired:
            self.sandbox.kill(name)
            raise GitError("bundle: timed out") from None
        if proc.returncode != 0:
            if "empty bundle" in proc.stderr:
                return  # no new commits; finish() decides what that means
            raise GitError(f"bundle: {(proc.stderr.strip().splitlines() or ['failed'])[-1][:150]}")
        data = sandbox_mod.read_untrusted(workspace, *BUNDLE.split("/"))
        if data is None:
            raise GitError("bundle: missing, a symlink or too large")
        copy = Path(self.store.path.parent) / f"agent-issue-{issue}.bundle"
        try:
            copy.write_bytes(data)
            self.git.import_bundle(copy, base)
        finally:
            copy.unlink(missing_ok=True)

    def _run(self, issue: int, request: dict) -> None:
        self.store.finish(issue, **self.run_job(issue, request))
