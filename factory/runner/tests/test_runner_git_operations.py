"""Tests for git_ops.py and the worker's git flow (#3).

`origin` is a local bare repository in a temp dir, so no test touches GitHub.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from config import load_env_file
from git_ops import GitOps, auth_url
from jobs import JobStore, Worker

ISSUE = 5
BRANCH = f"issue-{ISSUE}"
TOKEN = "ghp_TESTTOKEN1234567890"


def git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def commit_file(repo: Path, name: str, text: str, message: str) -> str:
    (repo / name).write_text(text, encoding="utf-8")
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
    """Bare repo with main: README.md, app.py and a .gitignore for .factory/."""
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(bare), str(seed))
    git(seed, "checkout", "-q", "-b", "main")
    (seed / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    (seed / "app.py").write_text("print('hi')\n", encoding="utf-8")
    git(seed, "add", ".gitignore", "app.py")
    commit_file(seed, "README.md", "# Test repo\n", "initial")
    git(seed, "push", "-q", "origin", "main")
    return bare


@pytest.fixture
def seed(origin, tmp_path) -> Path:
    return tmp_path / "seed"


@pytest.fixture
def ops(origin, tmp_path) -> GitOps:
    return GitOps(tmp_path / "work", str(origin))


def remote_sha(origin: Path, ref: str) -> str | None:
    try:
        return git(origin, "rev-parse", "--verify", "--quiet", ref)
    except subprocess.CalledProcessError:
        return None


def make_worker(tmp_path, ops, agent_fn) -> Worker:
    return Worker(JobStore(tmp_path / "state"), agent_fn=agent_fn, git=ops)


def committing_agent(status="done"):
    def agent_fn(workdir: Path, request: dict) -> dict:
        commit_file(workdir, "agent.txt", "agent work\n", f"#{request['issue']}: agent work")
        return {"status": status, "summary": "fake", "question": None, "tests_passed": True}

    return agent_fn


def test_work_clone_created(ops, origin):
    workdir = ops.prepare(ISSUE)
    assert workdir == ops.work_dir
    assert git(workdir, "rev-parse", "--abbrev-ref", "HEAD") == BRANCH
    assert git(workdir, "rev-parse", "HEAD") == remote_sha(origin, "main")
    assert sorted(git(workdir, "ls-files").splitlines()) == [".gitignore", "README.md", "app.py"]
    assert (workdir / "README.md").read_text() == "# Test repo\n"
    # The origin remote of the work clone is the plain URL.
    assert git(workdir, "remote", "get-url", "origin") == str(origin)


def test_existing_issue_branch_preserved(ops, origin, seed):
    git(seed, "checkout", "-q", "-b", BRANCH)
    earlier = commit_file(seed, "earlier.txt", "earlier run\n", "earlier work")
    git(seed, "push", "-q", "origin", BRANCH)

    workdir = ops.prepare(ISSUE)
    assert git(workdir, "rev-parse", "--abbrev-ref", "HEAD") == BRANCH
    assert git(workdir, "rev-parse", "HEAD") == earlier
    assert (workdir / "earlier.txt").exists()


@pytest.mark.parametrize("status", ["done", "question"])
def test_work_clone_pushed(ops, origin, tmp_path, status):
    worker = make_worker(tmp_path, ops, committing_agent(status))
    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == status
    pushed = remote_sha(origin, BRANCH)
    assert pushed == git(ops.work_dir, "rev-parse", "HEAD")
    assert "agent.txt" in git(origin, "ls-tree", "--name-only", BRANCH).splitlines()


def test_push_skipped_no_new_commits(ops, origin, tmp_path):
    def idle_agent(workdir, request):
        return {"status": "done", "summary": "nothing", "question": None, "tests_passed": True}

    fields = make_worker(tmp_path, ops, idle_agent).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert fields["stuck_reason"] == "done without changes"
    assert remote_sha(origin, BRANCH) is None


def test_question_without_commits_is_not_pushed(ops, origin, tmp_path):
    def asking_agent(workdir, request):
        return {"status": "question", "summary": "asking", "question": "Which unit?", "tests_passed": False}

    fields = make_worker(tmp_path, ops, asking_agent).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "question"
    assert remote_sha(origin, BRANCH) is None


def test_same_issue_preserves_commit(ops, origin, tmp_path):
    worker = make_worker(tmp_path, ops, committing_agent("question"))
    worker.run_job(ISSUE, {"issue": ISSUE})
    first = remote_sha(origin, BRANCH)

    # Second prepare in the same work clone, after leftovers from the first run.
    (ops.work_dir / "untracked.tmp").write_text("junk", encoding="utf-8")
    workdir = ops.prepare(ISSUE)
    assert git(workdir, "rev-parse", "HEAD") == first
    assert (workdir / "agent.txt").exists()
    assert not (workdir / "untracked.tmp").exists()

    # A fresh work clone for the same issue keeps it too.
    fresh = GitOps(tmp_path / "work2", str(origin)).prepare(ISSUE)
    assert git(fresh, "rev-parse", "HEAD") == first


def test_push_with_valid_token(origin, tmp_path):
    ops = GitOps(tmp_path / "work", str(origin), token=TOKEN)
    fields = make_worker(tmp_path, ops, committing_agent("done")).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert remote_sha(origin, BRANCH) == git(ops.work_dir, "rev-parse", "HEAD")
    assert TOKEN not in (ops.work_dir / ".git" / "config").read_text()

    # For GitHub the token goes only into the URL of the command, never into git config.
    url = "https://github.com/owner/smedjen.git"
    assert auth_url(url, TOKEN) == f"https://x-access-token:{TOKEN}@github.com/owner/smedjen.git"
    assert auth_url(url, None) == url
    assert auth_url(str(origin), TOKEN) == str(origin)
    gh = GitOps(tmp_path / "gh-work", url, token=TOKEN)
    gh.ensure_clone()
    config = (gh.work_dir / ".git" / "config").read_text()
    assert url in config and TOKEN not in config


def test_push_failure_stuck_with_token_removed(origin, tmp_path):
    ops = GitOps(tmp_path / "work", str(origin), token=TOKEN)
    bad_remote = tmp_path / f"missing-{TOKEN}" / "repo.git"

    def agent_then_remote_gone(workdir, request):
        fields = committing_agent("done")(workdir, request)
        ops.repo_url = str(bad_remote)  # the push now fails, with the token in git's message
        return fields

    fields = make_worker(tmp_path, ops, agent_then_remote_gone).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    reason = fields["stuck_reason"]
    assert reason.startswith("git: push: ")
    assert TOKEN not in reason
    assert "***" in reason
    assert len(reason) <= 210
    assert remote_sha(origin, BRANCH) is None


def test_prepare_failure_is_stuck(tmp_path):
    ops = GitOps(tmp_path / "work", str(tmp_path / "nowhere.git"), token=TOKEN)
    fields = make_worker(tmp_path, ops, committing_agent()).run_job(ISSUE, {"issue": ISSUE})
    assert fields["status"] == "stuck"
    assert fields["stuck_reason"].startswith("git: fetch: ")


def test_factory_directory_is_empty_after_prepare(ops):
    ops.prepare(ISSUE)
    factory = ops.work_dir / ".factory"
    (factory / "result.json").write_text(json.dumps({"status": "done"}), encoding="utf-8")
    (factory / "sub").mkdir()
    (factory / "sub" / "x.txt").write_text("old", encoding="utf-8")

    ops.prepare(ISSUE)
    assert factory.is_dir()
    assert list(factory.iterdir()) == []


def test_load_env_file_keeps_existing_variables(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# comment\nSMEDJEN_TEST_A=from-file\nSMEDJEN_TEST_B='quoted'\n\n", encoding="utf-8")
    monkeypatch.setenv("SMEDJEN_TEST_A", "from-env")
    monkeypatch.delenv("SMEDJEN_TEST_B", raising=False)
    load_env_file(env)
    assert os.environ["SMEDJEN_TEST_A"] == "from-env"
    assert os.environ["SMEDJEN_TEST_B"] == "quoted"
    monkeypatch.delenv("SMEDJEN_TEST_B")


def test_non_empty_work_dir_without_git_is_refused(origin, tmp_path):
    work = tmp_path / "not-a-clone"
    work.mkdir()
    keep = work / "keep.txt"
    keep.write_text("must survive\n", encoding="utf-8")
    worker = make_worker(tmp_path, GitOps(work, str(origin)), committing_agent())

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert fields["stuck_reason"].startswith("git: WORK_DIR")
    assert keep.read_text(encoding="utf-8") == "must survive\n"
    assert not (work / ".git").exists()


def test_empty_work_dir_is_used(origin, tmp_path):
    work = tmp_path / "empty"
    work.mkdir()
    assert GitOps(work, str(origin)).prepare(ISSUE) == work
    assert git(work, "rev-parse", "--abbrev-ref", "HEAD") == BRANCH


def test_fake_agent_commit_mode_reaches_push(origin, tmp_path, monkeypatch):
    """start_runner.sh --fake: the real agent path with fake_agent.py committing one file."""
    from conftest import FAKE_AGENT_CMD

    monkeypatch.setenv("FAKE_AGENT_COMMIT", "1")
    worker = Worker(JobStore(tmp_path / "state"), agent_cmd=FAKE_AGENT_CMD, git=GitOps(tmp_path / "work", str(origin)))

    fields = worker.run_job(ISSUE, {"issue": ISSUE, "title": "Smoke", "spec_markdown": "spec"})

    assert fields["status"] == "done"
    assert remote_sha(origin, f"refs/heads/{BRANCH}") is not None
    assert git(origin, "log", "-1", "--format=%s", BRANCH) == f"#{ISSUE}: fake agent smoke commit"


def test_push_failure_keeps_agent_fields(origin, tmp_path):
    ops = GitOps(tmp_path / "work", str(origin))

    def agent_then_remote_gone(workdir, request):
        fields = committing_agent("done")(workdir, request)
        fields["agent_turns"] = 9
        ops.repo_url = str(tmp_path / "missing" / "repo.git")
        return fields

    fields = make_worker(tmp_path, ops, agent_then_remote_gone).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert fields["stuck_reason"].startswith("git: push: ")
    assert fields["summary"] == "fake"
    assert fields["agent_turns"] == 9
