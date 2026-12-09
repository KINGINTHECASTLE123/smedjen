"""#2: the runner starts the agent headless, kills it on timeout and reads .factory/result.json.

All tests run fake_agent.py via AGENT_CMD (see conftest.py); CI cannot run Claude.
"""

import json
import os
import time

import pytest
from fastapi.testclient import TestClient

import agent
import prompt
from app import create_app
from config import Settings
from conftest import FAKE_AGENT_CMD

TOKEN = "test-token"
HEADERS = {"X-Factory-Token": TOKEN}
REQUEST = {
    "issue": 42,
    "title": "Add a thing",
    "spec_markdown": "## Spec for #42\n\nDo the thing.",
    "answers": ["### Comment 1\n\nUse metres.", "### Comment 2\n\nNo network."],
    "attempt": 1,
}


@pytest.fixture
def fake_env(monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "0")
    monkeypatch.setenv("FAKE_AGENT_STATUS", "done")


@pytest.fixture
def client(tmp_path, fake_env):
    app = create_app(Settings(runner_token=TOKEN, state_dir=tmp_path / "state"))
    with TestClient(app) as c:
        yield c


def wait_finished(client, issue, timeout=30.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/jobs/{issue}", headers=HEADERS).json()
        if job["status"] != "running":
            return job
        time.sleep(0.05)
    raise AssertionError(f"job {issue} still running after {timeout} s")


def seen(workdir):
    return json.loads((workdir / ".factory" / "fake_agent_seen.json").read_text())


def run_fake(workdir, text="prompt", timeout_s=30):
    return agent.run(workdir, text, agent_cmd=FAKE_AGENT_CMD, timeout_s=timeout_s)


# AC1
def test_claude_code_starts_with_rendered_prompt(tmp_path, fake_env):
    expected = prompt.render_request(REQUEST)
    fields = run_fake(tmp_path, expected)
    assert fields["status"] == "done"
    assert seen(tmp_path)["prompt"] == expected

    # Through the API too: the worker renders the prompt from the request.
    captured = {}
    real_run = agent.run

    def spy(workdir, text, **kwargs):
        captured["prompt"] = text
        return real_run(workdir, text, **kwargs)

    app = create_app(Settings(runner_token=TOKEN, state_dir=tmp_path / "state"))
    with TestClient(app) as c:
        original = agent.run
        agent.run = spy
        try:
            assert c.post("/jobs", json=REQUEST, headers=HEADERS).status_code == 202
            job = wait_finished(c, 42)
        finally:
            agent.run = original
    assert job["status"] == "done"
    assert captured["prompt"] == expected


# AC2
def test_claude_code_killed_after_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "60")
    monkeypatch.setenv("AGENT_TIMEOUT_S", "2")
    app = create_app(Settings(runner_token=TOKEN, state_dir=tmp_path / "state"))
    assert app.state.worker.timeout_s == 2

    started = time.monotonic()
    fields = run_fake(tmp_path, timeout_s=2)
    elapsed = time.monotonic() - started
    assert fields["status"] == "stuck"
    assert fields["stuck_reason"] == "timeout"
    assert elapsed < 15
    pid = seen(tmp_path)["pid"]
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)  # the agent process is gone
    assert not (tmp_path / ".factory" / "result.json").exists()


# AC3
def test_result_done(client):
    client.post("/jobs", json=REQUEST, headers=HEADERS)
    job = wait_finished(client, 42)
    assert job["status"] == "done"
    assert job["summary"] == "Fake agent: work done."
    assert job["question"] is None
    assert job["tests_passed"] is True
    assert job["stuck_reason"] is None


# AC4
def test_result_stuck(client, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_STATUS", "stuck")
    client.post("/jobs", json=REQUEST, headers=HEADERS)
    job = wait_finished(client, 42)
    assert job["status"] == "stuck"
    assert job["summary"] == "Fake agent: stuck on purpose."
    assert job["stuck_reason"] == "Fake agent: stuck on purpose."
    assert job["tests_passed"] is False


# AC5
def test_result_question(client, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_STATUS", "question")
    client.post("/jobs", json=REQUEST, headers=HEADERS)
    job = wait_finished(client, 42)
    assert job["status"] == "question"
    assert job["question"] == "Fake agent question?"
    assert job["summary"] == "Fake agent: stopped to ask."
    assert job["tests_passed"] is False


# AC6
def test_agent_environment_has_no_secrets(tmp_path, fake_env, monkeypatch):
    for name in agent.SECRET_ENV:
        monkeypatch.setenv(name, "secret-value")
    monkeypatch.setenv("HARMLESS_VAR", "1")
    run_fake(tmp_path)
    keys = set(seen(tmp_path)["env_keys"])
    assert keys.isdisjoint({"GITHUB_TOKEN", "GH_TOKEN", "RUNNER_GIT_TOKEN", "RUNNER_TOKEN"})
    assert "HARMLESS_VAR" in keys
    assert os.environ["RUNNER_TOKEN"] == "secret-value"  # the runner's own env is untouched


# AC7
@pytest.mark.parametrize("status", ["none", "invalid"])
def test_missing_result_file_reports_stuck(tmp_path, fake_env, monkeypatch, status):
    monkeypatch.setenv("FAKE_AGENT_STATUS", status)
    fields = run_fake(tmp_path)
    assert fields["status"] == "stuck"
    assert fields["stuck_reason"] == "agent gave no status"


def test_wrong_status_value_reports_stuck(tmp_path):
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "result.json").write_text(json.dumps({"status": "maybe"}))
    assert agent.read_result(tmp_path) is None


# AC8
def test_real_claude_command_used(client, monkeypatch):
    cmd = agent.build_command("THE PROMPT")
    assert cmd[:3] == ["claude", "-p", "THE PROMPT"]
    flags = " ".join(cmd[3:])
    for part in (
        "--model claude-opus-5-5",
        "--output-format json",
        "--strict-mcp-config",
        "--permission-mode acceptEdits",
        "--max-turns 60",
    ):
        assert part in flags
    allowed = cmd[cmd.index("--allowedTools") + 1 : cmd.index("--disallowedTools")]
    assert allowed == [
        "Read", "Edit", "Write", "Glob", "Grep",
        "Bash(python -m pytest:*)", "Bash(python3 -m pytest:*)", "Bash(pytest:*)", "Bash(node --test:*)",
        "Bash(git status:*)", "Bash(git diff:*)", "Bash(git add:*)", "Bash(git commit:*)", "Bash(git log:*)",
    ]
    disallowed = cmd[cmd.index("--disallowedTools") + 1 : cmd.index("--strict-mcp-config")]
    assert disallowed == ["Bash(git push:*)", "Bash(gh:*)", "WebFetch", "WebSearch"]

    # AGENT_CMD unset -> settings and worker fall back to the real command
    monkeypatch.delenv("AGENT_CMD")
    settings = Settings(runner_token=TOKEN, state_dir=client.app.state.store.path.parent)
    assert settings.agent_cmd is None
    assert settings.agent_timeout_s == 1800
    # AGENT_CMD set -> that command, prompt as last argument
    assert agent.build_command("P", "python fake_agent.py --sleep 1") == ["python", "fake_agent.py", "--sleep", "1", "P"]


# AC9
def test_prompt_rendered_from_template(tmp_path):
    text = prompt.render_request(REQUEST)
    assert "{{" not in text
    assert "issue on the branch issue-42," in text
    assert "# Task #42: Add a thing" in text
    assert "## Spec for #42\n\nDo the thing." in text
    assert "### Comment 1\n\nUse metres.\n\n### Comment 2\n\nNo network." in text
    assert 'message that starts with "#42: "' in text
    assert prompt.TEMPLATE.name == "agent-task.md" and prompt.TEMPLATE.parent.name == "prompts"

    no_answers = prompt.render(7, "T", "S {{comments}}", [])
    assert "_None._" in no_answers
    assert "S {{comments}}" in no_answers  # placeholders inside the spec are left alone


# AC10
def test_real_claude_json_output_parsed(client):
    out = json.dumps({"type": "result", "num_turns": 23, "duration_ms": 612000, "total_cost_usd": 0.41, "result": "x"})
    assert agent.parse_claude_output(out) == {"agent_turns": 23, "agent_duration_ms": 612000, "agent_cost_usd": 0.41}
    assert agent.parse_claude_output("") == {}
    assert agent.parse_claude_output("not json") == {}
    assert agent.parse_claude_output(json.dumps({"type": "result"})) == {}
    as_list = json.dumps([{"type": "system"}, {"type": "result", "num_turns": 2}])
    assert agent.parse_claude_output(as_list) == {"agent_turns": 2}

    # End to end: the fake agent prints Claude-like JSON; the job stores it.
    client.post("/jobs", json=REQUEST, headers=HEADERS)
    job = wait_finished(client, 42)
    assert job["agent_turns"] == 7
    assert job["agent_duration_ms"] == 4321
    assert job["agent_cost_usd"] == 0.12
