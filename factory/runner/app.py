"""Smedjen runner: FastAPI endpoints and token check.

Start with factory/scripts/start_runner.sh (or as a LaunchAgent, install_runner_service.sh):
    python3 -m uvicorn app:app --host 127.0.0.1 --port 8787
It listens on the Mac's loopback only; n8n in Docker reaches it at host.docker.internal:8787.
"""

from __future__ import annotations

import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from config import Settings, load_settings
from git_ops import GitOps
from sandbox import Sandbox
from jobs import BusyError, JobStore, UnackedError, Worker
import verify


class JobRequest(BaseModel):
    issue: int = Field(gt=0)
    title: str = ""
    spec_markdown: str = ""
    answers: list[str] = []
    attempt: int = 1


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = JobStore(settings.state_dir)  # marks jobs left running as stuck
    git = GitOps(settings.work_dir, settings.repo_url, settings.git_token) if settings.work_dir else None
    # The sandbox needs the git work clone (it becomes the trusted clone). AGENT_SANDBOX=host
    # is the only way to run the agent on the Mac; nothing switches to it automatically.
    box = Sandbox() if git and settings.sandbox_mode == "container" else None
    verify_cmd = settings.verify_cmd
    if box and not os.environ.get("VERIFY_CMD"):
        verify_cmd = verify.CONTAINER_VERIFY_CMD
    worker = Worker(
        store,
        agent_cmd=settings.agent_cmd,
        timeout_s=settings.agent_timeout_s,
        git=git,
        verify_cmd=verify_cmd,
        verify_timeout_s=settings.verify_timeout_s,
        sandbox=box,
        workspace_dir=settings.workspace_dir if box else None,
    )

    def check_token(x_factory_token: str | None = Header(default=None)) -> None:
        if not settings.runner_token or not x_factory_token or not hmac.compare_digest(
            x_factory_token.encode(), settings.runner_token.encode()
        ):
            raise HTTPException(status_code=401, detail="missing or wrong X-Factory-Token")

    app = FastAPI(title="Smedjen runner", dependencies=[Depends(check_token)])
    app.state.store = store
    app.state.worker = worker

    @app.get("/health")
    def health() -> dict:
        return {"ok": True, "busy": store.busy(), "agent": "custom" if settings.agent_cmd else "claude",
                "sandbox": "container" if box else "host"}

    @app.post("/jobs", status_code=202)
    def post_job(req: JobRequest) -> dict:
        try:
            job = worker.submit(req.model_dump())
        except BusyError:
            raise HTTPException(status_code=409, detail="a job is already running")
        except UnackedError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        return {"issue": job["issue"], "status": job["status"]}

    @app.get("/jobs")
    def list_jobs(unacked: int = 0) -> list[dict]:
        return store.list(unacked=bool(unacked))

    @app.get("/jobs/{issue}")
    def get_job(issue: int) -> dict:
        job = store.get(issue)
        if job is None:
            raise HTTPException(status_code=404, detail=f"no job for issue {issue}")
        return job

    @app.post("/jobs/{issue}/ack")
    def ack_job(issue: int) -> dict:
        job = store.get(issue)
        if job is None:
            raise HTTPException(status_code=404, detail=f"no job for issue {issue}")
        if job["status"] == "running":
            raise HTTPException(status_code=409, detail="job is still running")
        return store.ack(issue)

    return app


_app: FastAPI | None = None


def __getattr__(name: str):
    # `uvicorn app:app` builds the app on first access, so importing this module
    # (e.g. in tests) never touches the real state/jobs.json.
    global _app
    if name == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(name)
