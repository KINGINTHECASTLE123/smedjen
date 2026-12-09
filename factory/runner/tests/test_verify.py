"""The runner verifies the agent's "done" itself (#69): own test run and flags.

`origin` is a local bare repository in a temp dir, so no test touches GitHub. The
verify command is a tiny Python command, so no real pytest runs in the test repo.
"""

import shlex
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import verify
from app import create_app
from config import Settings
from git_ops import GitOps
from jobs import JobStore, Worker

ISSUE = 5
BRANCH = f"issue-{ISSUE}"
PY = f'"{sys.executable}"'


def git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def commit_file(repo: Path, name: str, text: str, message: str) -> str:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture(autouse=True)
def _git_identity(monkeypatch):
    for kind in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{kind}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{kind}_EMAIL", "test@example.invalid")


@pytest.fixture
def origin(tmp_path) -> Path:
    """Bare repo with main: README.md, app.py, mybudget/tests/a.test.js and a .gitignore for .factory/."""
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(bare), str(seed))
    git(seed, "checkout", "-q", "-b", "main")
    (seed / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    (seed / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (seed / "mybudget" / "tests").mkdir(parents=True)
    (seed / "mybudget" / "tests" / "a.test.js").write_text("// test a\n", encoding="utf-8")
    git(seed, "add", ".gitignore", "app.py", "mybudget/tests/a.test.js")
    commit_file(seed, "README.md", "# Test repo\n", "initial")
    git(seed, "push", "-q", "origin", "main")
    return bare


@pytest.fixture
def ops(origin, tmp_path) -> GitOps:
    return GitOps(tmp_path / "work", str(origin))


def remote_sha(origin: Path, ref: str) -> str | None:
    try:
        return git(origin, "rev-parse", "--verify", "--quiet", ref)
    except subprocess.CalledProcessError:
        return None


def print_cmd(text: str, exit_code: int = 0) -> str:
    return f"{PY} -c \"import sys; print('collecting ...'); print({text!r}); sys.exit({exit_code})\""


def make_worker(tmp_path, ops, agent_fn, verify_cmd=None, verify_timeout_s=60) -> Worker:
    return Worker(
        JobStore(tmp_path / "state"),
        agent_fn=agent_fn,
        git=ops,
        verify_cmd=verify_cmd or print_cmd("3 passed in 0.10s"),
        verify_timeout_s=verify_timeout_s,
    )


def committing_agent(files=None, status="done", tests_passed=True):
    files = files or {"agent.txt": "agent work\n"}

    def agent_fn(workdir: Path, request: dict) -> dict:
        for name, text in files.items():
            commit_file(workdir, name, text, f"#{request['issue']}: {name}")
        return {"status": status, "summary": "fake", "question": None, "tests_passed": tests_passed}

    return agent_fn


def test_runner_test_result_replaces_agent_claim(ops, origin, tmp_path):
    worker = make_worker(tmp_path, ops, committing_agent(tests_passed=True), verify_cmd=print_cmd("1 failed, 2 passed", 1))

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert fields["tests_passed"] is False
    assert fields["agent_tests_passed"] is True
    assert fields["test_summary"] == "1 failed, 2 passed"
    assert fields["flags"] == ["tests failed in the runner"]
    assert remote_sha(origin, BRANCH) == git(ops.work_dir, "rev-parse", "HEAD")


def test_passing_tests_give_no_flags(ops, tmp_path):
    worker = make_worker(tmp_path, ops, committing_agent(tests_passed=False), verify_cmd=print_cmd("3 passed in 0.10s"))

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert fields["tests_passed"] is True
    assert fields["agent_tests_passed"] is False
    assert fields["test_summary"] == "3 passed in 0.10s"
    assert fields["flags"] == []


def test_changed_existing_test_is_flagged(ops, tmp_path):
    agent_fn = committing_agent({
        "mybudget/tests/a.test.js": "// test a, changed\n",
        "mybudget/tests/b.test.js": "// test b\n",
    })

    fields = make_worker(tmp_path, ops, agent_fn).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert fields["flags"] == ["changed existing test: mybudget/tests/a.test.js"]


def test_github_change_is_flagged(ops, tmp_path):
    agent_fn = committing_agent({".github/workflows/x.yml": "name: x\n"})

    fields = make_worker(tmp_path, ops, agent_fn).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert fields["flags"] == ["changed .github: .github/workflows/x.yml"]


def test_flags_order_and_renamed_or_deleted_test(ops, tmp_path):
    def agent_fn(workdir, request):
        git(workdir, "mv", "mybudget/tests/a.test.js", "mybudget/tests/renamed.test.js")
        git(workdir, "commit", "-q", "-m", "rename")
        commit_file(workdir, ".github/ci.yml", "x\n", "ci")
        return {"status": "done", "summary": "fake", "question": None, "tests_passed": True}

    fields = make_worker(tmp_path, ops, agent_fn, verify_cmd=print_cmd("boom", 2)).run_job(ISSUE, {"issue": ISSUE})

    assert fields["flags"] == [
        "tests failed in the runner",
        "changed existing test: mybudget/tests/a.test.js",
        "changed .github: .github/ci.yml",
    ]


def test_no_verification_unless_done(ops, tmp_path):
    marker = tmp_path / "verify-ran"
    cmd = f"{PY} -c \"open({str(marker)!r}, 'w').write('x'); print('1 passed')\""
    store = JobStore(tmp_path / "state")

    for status in ("question", "stuck"):
        worker = Worker(store, agent_fn=committing_agent(status=status), git=ops, verify_cmd=cmd, verify_timeout_s=60)
        store.start({"issue": ISSUE})
        worker._run(ISSUE, {"issue": ISSUE})
        job = store.get(ISSUE)
        assert job["status"] == status
        assert job["flags"] is None
        assert job["agent_tests_passed"] is None
        assert job["test_summary"] is None
        store.ack(ISSUE)

    assert not marker.exists()


def test_verify_timeout(ops, tmp_path, monkeypatch):
    monkeypatch.setenv("VERIFY_TIMEOUT_S", "1")
    monkeypatch.setenv("VERIFY_CMD", f"{PY} -c \"import time; time.sleep(30)\"")
    worker = Worker(JobStore(tmp_path / "state"), agent_fn=committing_agent(), git=ops)

    started = time.monotonic()
    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert time.monotonic() - started < 20
    assert fields["status"] == "done"
    assert fields["tests_passed"] is False
    assert fields["test_summary"] == "tests timed out after 1 s"
    assert fields["flags"] == ["tests failed in the runner"]


def test_verify_runs_without_secrets(ops, tmp_path, monkeypatch):
    monkeypatch.setenv("RUNNER_GIT_TOKEN", "ghp_SECRET")
    cmd = f"{PY} -c \"import os; print(os.environ.get('RUNNER_GIT_TOKEN', 'no token'))\""

    fields = make_worker(tmp_path, ops, committing_agent(), verify_cmd=cmd).run_job(ISSUE, {"issue": ISSUE})

    assert fields["test_summary"] == "no token"


def test_long_summary_is_cut_to_200_chars(ops, tmp_path):
    fields = make_worker(tmp_path, ops, committing_agent(), verify_cmd=print_cmd("x" * 500)).run_job(ISSUE, {"issue": ISSUE})
    assert fields["test_summary"] == "x" * 200


def test_new_job_fields_present(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_SLEEP", "1")
    monkeypatch.setenv("FAKE_AGENT_STATUS", "done")
    headers = {"X-Factory-Token": "test-token"}
    app = create_app(Settings(runner_token="test-token", state_dir=tmp_path / "state"))
    with TestClient(app) as client:
        assert client.post("/jobs", json={"issue": 21, "title": "T"}, headers=headers).status_code == 202
        job = client.get("/jobs/21", headers=headers).json()
        assert job["status"] == "running"
        for name in ("agent_tests_passed", "test_summary", "flags"):
            assert name in job and job[name] is None

        deadline = time.monotonic() + 15
        while client.get("/jobs/21", headers=headers).json()["status"] == "running":
            assert time.monotonic() < deadline
            time.sleep(0.05)


def test_default_verify_cmd_runs_product_and_factory_tests():
    argv = shlex.split(verify.DEFAULT_VERIFY_CMD)
    assert argv[:2] == ["sh", "-c"] and len(argv) == 3
    script = argv[2]
    assert script.startswith("node --test 'mybudget/tests/**/*.test.js' && ")
    assert script.endswith("-m pytest factory/runner/tests -q")
    assert "mybudget/tests" in verify.TEST_DIRS
