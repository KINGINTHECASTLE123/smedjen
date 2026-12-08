"""POST /jobs refuses a new job while the issue's last job is finished but not acked (#68)."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from app import create_app
from config import Settings

TOKEN = "test-token"
HEADERS = {"X-Factory-Token": TOKEN}
PAYLOAD = {"issue": 21, "title": "Test task", "spec_markdown": "## Spec", "answers": [], "attempt": 1}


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


def finished_job(client, issue=21) -> dict:
    assert client.post("/jobs", json={**PAYLOAD, "issue": issue}, headers=HEADERS).status_code == 202
    job = wait_finished(client, issue)
    assert job["status"] == "done"
    assert job["acked"] is False
    return job


def test_post_jobs_409_while_finished_job_unacked(client, state_dir):
    before = finished_job(client)
    stored_before = json.loads((state_dir / "jobs.json").read_text())

    r = client.post("/jobs", json={**PAYLOAD, "attempt": 2}, headers=HEADERS)

    assert r.status_code == 409
    assert r.json()["detail"] == "issue 21 has a finished job that is not acked yet"
    assert client.get("/jobs/21", headers=HEADERS).json() == before
    assert json.loads((state_dir / "jobs.json").read_text()) == stored_before


def test_post_jobs_allowed_after_ack(client):
    finished_job(client)
    assert client.post("/jobs/21/ack", headers=HEADERS).status_code == 200

    r = client.post("/jobs", json={**PAYLOAD, "attempt": 2}, headers=HEADERS)

    assert r.status_code == 202
    job = wait_finished(client, 21)
    assert job["attempt"] == 2


def test_unacked_job_does_not_block_other_issue(client):
    finished_job(client, 21)

    r = client.post("/jobs", json={**PAYLOAD, "issue": 22}, headers=HEADERS)

    assert r.status_code == 202
    wait_finished(client, 22)
