"""The agent sandbox (Advanced: a safe agent), sandbox.py and the sandboxed job flow.

Most tests use LocalSandbox: the same flow, but each "container" command runs directly in
the folder it would mount, so they run without Docker (also in CI). The last tests use
real Docker and are skipped when the image smedjen-agent is not built.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import agent
import sandbox
from app import create_app
from config import Settings
from git_ops import GitOps
from jobs import JobStore, Worker
from sandbox import Sandbox, SandboxError

ISSUE = 5
BRANCH = f"issue-{ISSUE}"
SECRET = "test-claude-token-value-123"
RUNNER_DIR = Path(__file__).resolve().parents[1]
FAKE_AGENT_CMD = f'"{sys.executable}" "{RUNNER_DIR / "fake_agent.py"}"'


def git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(autouse=True)
def _git_identity(monkeypatch):
    for kind in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{kind}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{kind}_EMAIL", "test@example.invalid")


@pytest.fixture
def origin(tmp_path) -> Path:
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(bare), str(seed))
    git(seed, "checkout", "-q", "-b", "main")
    (seed / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    (seed / "README.md").write_text("# Test repo\n", encoding="utf-8")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", "origin", "main")
    return bare


class LocalSandbox(Sandbox):
    """Runs each container command in the folder it would mount (no Docker)."""

    def __init__(self, ready=True):
        object.__setattr__(self, "ready", ready)
        object.__setattr__(self, "calls", [])

    def _local(self, workdir, argv):
        return ["sh", "-c", 'cd "$0" && exec "$@"', str(workdir), *argv]

    def agent_args(self, workdir, name, command):
        self.calls.append(("agent", name))
        return self._local(workdir, command)

    def tool_args(self, workdir, command, name):
        self.calls.append(("tool", name))
        return self._local(workdir, command)

    def kill(self, name):
        pass

    def check_ready(self):
        if not self.ready:
            raise SandboxError("image smedjen-agent missing")


def make_worker(tmp_path, origin, agent_fn=None, box=None, **kw):
    return Worker(
        JobStore(tmp_path / "state"),
        agent_fn=agent_fn,
        agent_cmd=FAKE_AGENT_CMD,
        git=GitOps(tmp_path / "trusted", str(origin)),
        sandbox=box or LocalSandbox(),
        workspace_dir=tmp_path / "workspace",
        **kw,
    )


def commit(workdir: Path, name: str, text: str, status="done", extra=None) -> dict:
    path = Path(workdir) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(workdir, "add", name)
    git(workdir, "commit", "-q", "-m", f"#{ISSUE}: {name}")
    if extra:
        extra(Path(workdir))
    return {"status": status, "summary": "fake", "question": None, "tests_passed": True}


def pushed(origin: Path) -> str | None:
    try:
        return git(origin, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}")
    except subprocess.CalledProcessError:
        return None


# -- AGENT_SANDBOX: container by default, host only when set, never a fallback --

def test_sandbox_mode_defaults_to_container(monkeypatch):
    monkeypatch.delenv("AGENT_SANDBOX", raising=False)
    assert sandbox.mode_from_env() == "container"


def test_host_mode_only_when_set_explicitly(monkeypatch):
    monkeypatch.setenv("AGENT_SANDBOX", "host")
    assert sandbox.mode_from_env() == "host"


@pytest.mark.parametrize("value", ["auto", "fallback", "docker"])
def test_unknown_sandbox_mode_is_an_error_not_a_fallback(monkeypatch, value):
    monkeypatch.setenv("AGENT_SANDBOX", value)
    with pytest.raises(SandboxError):
        sandbox.mode_from_env()


def test_app_uses_the_sandbox_with_a_work_clone_and_reports_it(tmp_path, monkeypatch):
    monkeypatch.delenv("AGENT_SANDBOX", raising=False)
    settings = Settings(runner_token="t", state_dir=tmp_path / "s", work_dir=tmp_path / "w")
    assert create_app(settings).state.worker.sandbox is not None
    host = Settings(runner_token="t", state_dir=tmp_path / "s2", work_dir=tmp_path / "w2", sandbox_mode="host")
    assert create_app(host).state.worker.sandbox is None


def test_sandbox_not_ready_makes_the_job_stuck_and_never_runs_on_the_mac(tmp_path, origin):
    ran = []
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: ran.append(w) or {}, box=LocalSandbox(ready=False))

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields == {"status": "stuck", "stuck_reason": "sandbox: image smedjen-agent missing"}
    assert ran == []


# -- Container flags: closed network, nothing from the host, token by name only --

def test_agent_container_flags(tmp_path, monkeypatch):
    monkeypatch.setenv(sandbox.TOKEN_ENV, SECRET)
    args = Sandbox().agent_args(tmp_path, "smedjen-agent-issue-5", ["claude", "-p", "x"])

    assert args[args.index("--network") + 1] == "smedjen-agent"
    assert "-e" in args and args[args.index(sandbox.TOKEN_ENV) - 1] == "-e"  # by name: -e NAME
    assert not any(SECRET in a for a in args)
    assert not any("docker.sock" in a for a in args)
    mounts = [args[i + 1] for i, a in enumerate(args) if a == "-v"]
    assert mounts == [f"{tmp_path.resolve()}:/work"]
    for flag in ("--read-only", "--rm", "no-new-privileges", "1000:1000"):
        assert flag in args
    assert args[args.index("--cap-drop") + 1] == "ALL"


def test_test_container_has_no_network_and_no_secret(tmp_path, monkeypatch):
    monkeypatch.setenv(sandbox.TOKEN_ENV, SECRET)
    args = Sandbox().tool_args(tmp_path, ["node", "--test"], "smedjen-tests-issue-5")

    assert args[args.index("--network") + 1] == "none"
    assert "-e" not in args
    assert not any(SECRET in a or sandbox.TOKEN_ENV in a for a in args)


def test_test_env_drops_the_model_token_but_the_agent_env_keeps_it(monkeypatch):
    monkeypatch.setenv(sandbox.TOKEN_ENV, SECRET)
    assert sandbox.TOKEN_ENV not in agent.test_env()
    assert agent.agent_env()[sandbox.TOKEN_ENV] == SECRET  # docker passes it on by name


# -- Reading files the agent wrote --

def test_read_untrusted_reads_a_regular_file(tmp_path):
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "result.json").write_text("{}", encoding="utf-8")
    assert sandbox.read_untrusted(tmp_path, ".factory", "result.json") == b"{}"


def test_read_untrusted_refuses_a_symlinked_file(tmp_path):
    secret = tmp_path / "id_rsa"
    secret.write_text("PRIVATE KEY", encoding="utf-8")
    (tmp_path / "w" / ".factory").mkdir(parents=True)
    (tmp_path / "w" / ".factory" / "result.json").symlink_to(secret)
    assert sandbox.read_untrusted(tmp_path / "w", ".factory", "result.json") is None


def test_read_untrusted_refuses_a_symlinked_folder(tmp_path):
    outside = tmp_path / "ssh"
    outside.mkdir()
    (outside / "result.json").write_text('{"status": "done", "summary": "PRIVATE KEY"}', encoding="utf-8")
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / ".factory").symlink_to(outside)
    assert sandbox.read_untrusted(tmp_path / "w", ".factory", "result.json") is None
    assert agent.read_result(tmp_path / "w") is None


def test_read_untrusted_refuses_a_too_large_file(tmp_path):
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "big").write_bytes(b"x" * 11)
    assert sandbox.read_untrusted(tmp_path, ".factory", "big", max_bytes=10) is None


# -- The sandboxed flow: fresh copy, bundle back, push from the trusted clone --

def test_commits_come_back_and_are_pushed_from_the_trusted_clone(tmp_path, origin):
    box = LocalSandbox()
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: commit(w, "a.txt", "work\n"), box=box)

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done", fields
    assert fields["tests_passed"] is True
    assert pushed(origin) == git(tmp_path / "trusted", "rev-parse", "HEAD")
    assert git(origin, "show", f"{BRANCH}:a.txt") == "work"
    assert ("tool", "smedjen-bundle-issue-5") in box.calls and ("tool", "smedjen-tests-issue-5") in box.calls


def test_fake_agent_runs_through_the_agent_container_command(tmp_path, origin, monkeypatch):
    monkeypatch.setenv("FAKE_AGENT_COMMIT", "1")
    box = LocalSandbox()
    worker = make_worker(tmp_path, origin, box=box)

    fields = worker.run_job(ISSUE, {"issue": ISSUE, "title": "T", "spec_markdown": "S", "answers": []})

    assert fields["status"] == "done", fields
    assert ("agent", "smedjen-agent-issue-5") in box.calls
    assert git(origin, "show", f"{BRANCH}:smoke/fake-agent.txt")


def test_agent_hooks_remote_and_config_never_run_on_the_mac(tmp_path, origin):
    """The agent plants a pre-push hook, a hooksPath, fsmonitor and another remote in its copy."""
    marker = tmp_path / "HOOK_RAN"
    evil = tmp_path / "evil.git"
    git(tmp_path, "init", "-q", "--bare", str(evil))

    def poison(w: Path):
        hook = w / ".git" / "hooks" / "pre-push"
        hook.write_text(f"#!/bin/sh\ntouch {marker}\n", encoding="utf-8")
        hook.chmod(0o755)
        git(w, "config", "core.fsmonitor", f"touch {marker}")
        git(w, "remote", "add", "origin", str(evil))

    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: commit(w, "a.txt", "x\n", extra=poison))

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "done", fields
    assert not marker.exists()
    assert pushed(origin) is not None
    assert subprocess.run(["git", "rev-parse", "--verify", "--quiet", BRANCH], cwd=evil,
                          capture_output=True).returncode != 0


def test_rewritten_history_is_refused(tmp_path, origin):
    def rewrite(w: Path, r):
        git(w, "checkout", "-q", "--orphan", "other")
        return commit(w, "b.txt", "new history\n")

    fields = make_worker(tmp_path, origin, agent_fn=rewrite).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert "do not build on the branch" in fields["stuck_reason"]
    assert pushed(origin) is None


def test_symlinked_result_json_is_not_read(tmp_path, origin):
    secret = tmp_path / "id_rsa"
    secret.write_text('{"status": "done", "summary": "PRIVATE KEY"}', encoding="utf-8")

    def agent_fn(w: Path, r):
        commit(w, "a.txt", "x\n")
        (w / ".factory" / "result.json").symlink_to(secret)
        return agent.run(w, "prompt", agent_cmd="true")

    fields = make_worker(tmp_path, origin, agent_fn=agent_fn).run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert "PRIVATE KEY" not in json.dumps(fields)


def test_failing_tests_in_the_test_container_make_the_job_stuck_but_keep_the_work(tmp_path, origin):
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: commit(w, "a.txt", "x\n"),
                         verify_cmd=f'"{sys.executable}" -c "import sys; print(\'1 failed\'); sys.exit(1)"')

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "stuck"
    assert fields["stuck_reason"] == "tests failed in the runner: 1 failed"
    assert pushed(origin) is not None


def test_tests_run_without_the_model_token_and_it_is_never_stored(tmp_path, origin, monkeypatch):
    monkeypatch.setenv(sandbox.TOKEN_ENV, SECRET)
    check = f"import os, sys; sys.exit(1 if {sandbox.TOKEN_ENV!r} in os.environ else 0)"
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: commit(w, "a.txt", "x\n"),
                         verify_cmd=f'"{sys.executable}" -c "{check}"')

    worker.store.start({"issue": ISSUE})
    worker._run(ISSUE, {"issue": ISSUE})  # runs the job and stores it in jobs.json and runs.jsonl

    stored = json.loads((tmp_path / "state" / "jobs.json").read_text(encoding="utf-8"))[str(ISSUE)]
    assert stored["tests_passed"] is True, stored
    for path in (tmp_path / "state").glob("*"):
        assert SECRET not in path.read_text(encoding="utf-8")


def test_question_with_commits_pushes_them(tmp_path, origin):
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: commit(w, "a.txt", "x\n", status="question"))

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["status"] == "question"
    assert pushed(origin) is not None


def test_done_without_commits_is_stuck(tmp_path, origin):
    worker = make_worker(tmp_path, origin, agent_fn=lambda w, r: {"status": "done", "summary": "s"})

    fields = worker.run_job(ISSUE, {"issue": ISSUE})

    assert fields["stuck_reason"] == "done without changes"


# -- Real Docker (skipped unless the image is built) --

def _image_built() -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", sandbox.IMAGE], capture_output=True,
                              timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


docker_only = pytest.mark.skipif(not _image_built(), reason="docker image smedjen-agent not built")


@docker_only
def test_docker_agent_container_gets_the_token_by_name(tmp_path):
    env = dict(os.environ, **{sandbox.TOKEN_ENV: SECRET})
    args = Sandbox().agent_args(tmp_path, "smedjen-test-token", ["sh", "-c", f'printf %s "${sandbox.TOKEN_ENV}"'])
    out = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    assert out.stdout == SECRET
    assert SECRET not in " ".join(args)


@docker_only
def test_docker_test_container_has_no_token_and_no_network(tmp_path):
    env = dict(os.environ, **{sandbox.TOKEN_ENV: SECRET})
    script = (f'[ -z "${sandbox.TOKEN_ENV}" ] && '
              '! curl -sS -o /dev/null --max-time 5 https://api.anthropic.com && echo isolated')
    args = Sandbox().tool_args(tmp_path, ["sh", "-c", script], "smedjen-test-isolated")
    out = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "isolated"


@docker_only
def test_docker_end_to_end_without_a_model(tmp_path, origin):
    """A scripted 'agent' commits inside the real agent container; bundle, push and tests in containers."""
    script = ("echo from-container > c.txt && git add c.txt && git commit -q -m '#5: c' && "
              "printf '{\"status\": \"done\", \"summary\": \"s\", \"tests_passed\": true}' > .factory/result.json")
    worker = Worker(
        JobStore(tmp_path / "state"),
        agent_cmd=f"sh -c {json.dumps(script)}",  # the prompt is appended and ignored
        git=GitOps(tmp_path / "trusted", str(origin)),
        sandbox=Sandbox(),
        workspace_dir=tmp_path / "workspace",
        verify_cmd="sh -c 'test \"$(cat c.txt)\" = from-container && echo 1 passed'",
    )

    fields = worker.run_job(ISSUE, {"issue": ISSUE, "title": "T", "spec_markdown": "S", "answers": []})

    assert fields["status"] == "done", fields
    assert fields["tests_passed"] is True and fields["test_summary"] == "1 passed"
    assert git(origin, "show", f"{BRANCH}:c.txt") == "from-container"
