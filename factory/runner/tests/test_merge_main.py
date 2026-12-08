"""prepare() merges origin/main into an existing issue branch before the agent starts (#68).

`origin` is a local bare repository in a temp dir, so no test touches GitHub.
"""

import subprocess
from pathlib import Path

import pytest

from git_ops import GitOps
from jobs import JobStore, Worker

ISSUE = 5
BRANCH = f"issue-{ISSUE}"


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


def issue_branch_then_newer_main(seed, issue_file="agent.txt", issue_text="agent work\n", main_file="new.txt",
                                 main_text="new on main\n") -> tuple[str, str]:
    """Push origin/issue-5 with one commit, then a newer commit on origin/main. Returns both SHAs."""
    git(seed, "checkout", "-q", "-b", BRANCH)
    issue_sha = commit_file(seed, issue_file, issue_text, f"#{ISSUE}: agent work")
    git(seed, "push", "-q", "origin", BRANCH)
    git(seed, "checkout", "-q", "main")
    main_sha = commit_file(seed, main_file, main_text, "newer main")
    git(seed, "push", "-q", "origin", "main")
    return issue_sha, main_sha


def is_ancestor(repo: Path, ancestor: str, ref: str = "HEAD") -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, ref], cwd=repo).returncode == 0


def test_prepare_merges_new_main_into_issue_branch(ops, seed):
    issue_branch_then_newer_main(seed)

    workdir = ops.prepare(ISSUE)

    assert git(workdir, "rev-parse", "--abbrev-ref", "HEAD") == BRANCH
    assert (workdir / "agent.txt").read_text() == "agent work\n"
    assert (workdir / "new.txt").read_text() == "new on main\n"
    assert is_ancestor(workdir, "origin/main")
    assert (workdir / ".factory").is_dir()


def test_merge_conflict_is_stuck_and_agent_not_started(ops, origin, seed, tmp_path):
    issue_sha, _ = issue_branch_then_newer_main(
        seed, issue_file="app.py", issue_text="print('issue')\n", main_file="app.py", main_text="print('main')\n"
    )
    called = []

    def agent_fn(workdir, request):
        called.append(request)
        return {"status": "done", "summary": "should not run", "question": None, "tests_passed": True}

    fields = Worker(JobStore(tmp_path / "state"), agent_fn=agent_fn, git=ops).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert fields["stuck_reason"] == "git: merge with origin/main has conflicts in app.py"
    assert called == []
    assert not (ops.work_dir / ".git" / "MERGE_HEAD").exists()
    assert git(ops.work_dir, "status", "--porcelain") == ""
    assert git(origin, "rev-parse", BRANCH) == issue_sha


def test_merge_commit_alone_is_not_new_work(ops, origin, seed, tmp_path):
    """The earlier agent commit counts as work, the merge commit does not (AC6, as revised by Jacob)."""
    issue_branch_then_newer_main(seed)

    workdir = ops.prepare(ISSUE)
    assert git(workdir, "rev-list", "--count", "--merges", "origin/main..HEAD") == "1"  # a real merge commit
    assert ops.new_commits() == 1

    def idle_agent(workdir, request):
        return {"status": "done", "summary": "earlier attempt did it", "question": None, "tests_passed": True}

    fields = Worker(JobStore(tmp_path / "state"), agent_fn=idle_agent, git=ops).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done"
    assert is_ancestor(origin, "main", BRANCH)  # the merge was pushed to origin/issue-5


def test_new_branch_has_no_merge_commit(ops, origin):
    workdir = ops.prepare(ISSUE)

    assert git(workdir, "rev-parse", "--abbrev-ref", "HEAD") == BRANCH
    assert git(workdir, "rev-parse", "HEAD") == git(origin, "rev-parse", "main")
    assert git(workdir, "rev-list", "--count", "--merges", "HEAD") == "0"
