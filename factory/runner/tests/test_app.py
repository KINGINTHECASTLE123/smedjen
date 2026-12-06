import json
import time

import pytest
from fastapi.testclient import TestClient

from app import create_app
from config import Settings

TOKEN = "test-token"
HEADERS = {"X-Factory-Token": TOKEN}
PAYLOAD = {
    "issue": 21,
    "title": "Test task",
    "spec_markdown": "## Spec",
    "answers": ["a comment"],
    "attempt": 1,
}


@pytest.fixture
def state_dir(tmp_path):
    return tmp_path / "state"


@pytest.fixture
def client(state_dir, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "0")
    monkeypatch.setenv("FAKE_AGENT_STATUS", "done")
    app = create_app(Settings(runner_token=TOKEN, state_dir=state_dir))
    with TestClient(app) as c:
        yield c


def wait_finished(client, issue, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/jobs/{issue}", headers=HEADERS).json()
        if job["status"] != "running":
            return job
        time.sleep(0.05)
    raise AssertionError(f"job {issue} still running after {timeout} s")


def test_post_jobs_creates_new_job(client, state_dir):
    r = client.post("/jobs", json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 202
    assert r.json() == {"issue": 21, "status": "running"}
    stored = json.loads((state_dir / "jobs.json").read_text())
    assert stored["21"]["issue"] == 21
    wait_finished(client, 21)


def test_post_jobs_returns_409_if_job_running(client, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "1")
    assert client.post("/jobs", json=PAYLOAD, headers=HEADERS).status_code == 202
    r = client.post("/jobs", json={**PAYLOAD, "issue": 22}, headers=HEADERS)
    assert r.status_code == 409
    wait_finished(client, 21)


def test_get_jobs_returns_current_job_state(client, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "1")
    client.post("/jobs", json=PAYLOAD, headers=HEADERS)
    r = client.get("/jobs", headers=HEADERS)
    assert r.status_code == 200
    jobs = r.json()
    assert len(jobs) == 1
    assert jobs[0]["issue"] == 21
    assert jobs[0]["status"] == "running"
    wait_finished(client, 21)


@pytest.mark.parametrize("status", ["done", "question", "stuck"])
def test_fake_agent_is_called_when_job_runs(client, monkeypatch, status):
    monkeypatch.setenv("FAKE_AGENT_STATUS", status)
    client.post("/jobs", json=PAYLOAD, headers=HEADERS)
    job = wait_finished(client, 21)
    assert job["status"] == status
    assert job["summary"].startswith("Fake agent")
    assert job["finished_at"] is not None
    if status == "question":
        assert job["question"] == "Fake agent question?"
    else:
        assert job["question"] is None


def test_get_health_returns_200(client):
    r = client.get("/health", headers=HEADERS)
    assert r.status_code == 200
    assert r.json()["ok"] is True


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/health"),
        ("post", "/jobs"),
        ("get", "/jobs"),
        ("get", "/jobs/21"),
        ("post", "/jobs/21/ack"),
    ],
)
@pytest.mark.parametrize("headers", [{}, {"X-Factory-Token": "wrong"}])
def test_missing_token_returns_401(client, method, path, headers):
    kwargs = {"json": PAYLOAD} if path == "/jobs" and method == "post" else {}
    r = getattr(client, method)(path, headers=headers, **kwargs)
    assert r.status_code == 401


def test_runner_restart_marks_job_as_stuck(state_dir):
    state_dir.mkdir(parents=True)
    (state_dir / "jobs.json").write_text(
        json.dumps({"21": {"issue": 21, "status": "running", "acked": False}})
    )
    app = create_app(Settings(runner_token=TOKEN, state_dir=state_dir))
    with TestClient(app) as c:
        job = c.get("/jobs/21", headers=HEADERS).json()
    assert job["status"] == "stuck"
    assert job["stuck_reason"] == "runner restarted"
    stored = json.loads((state_dir / "jobs.json").read_text())
    assert stored["21"]["status"] == "stuck"


def test_get_jobs_unacked_returns_finished_jobs(client):
    client.post("/jobs", json=PAYLOAD, headers=HEADERS)
    wait_finished(client, 21)
    r = client.get("/jobs", params={"unacked": 1}, headers=HEADERS)
    assert r.status_code == 200
    assert [j["issue"] for j in r.json()] == [21]
    client.post("/jobs/21/ack", headers=HEADERS)
    assert client.get("/jobs", params={"unacked": 1}, headers=HEADERS).json() == []


def test_post_jobs_ack_marks_job_as_acknowledged(client, state_dir):
    client.post("/jobs", json=PAYLOAD, headers=HEADERS)
    wait_finished(client, 21)
    r = client.post("/jobs/21/ack", headers=HEADERS)
    assert r.status_code == 200
    assert r.json()["acked"] is True
    assert client.get("/jobs/21", headers=HEADERS).json()["acked"] is True
    assert json.loads((state_dir / "jobs.json").read_text())["21"]["acked"] is True


def test_get_jobs_unknown_issue_returns_404(client):
    assert client.get("/jobs/999", headers=HEADERS).status_code == 404
