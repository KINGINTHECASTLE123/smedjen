"""Runner settings, read from the environment.

RUNNER_TOKEN  shared secret n8n sends as header X-Factory-Token (required; empty = every request is 401)
STATE_DIR     directory for jobs.json (default: factory/runner/state)
AGENT_CMD     agent command line (default: unset = real Claude Code, see agent.py);
              tests set it to `python fake_agent.py`. The prompt is appended as last argument.
AGENT_TIMEOUT_S  seconds before the agent is killed (default 1800)
WORK_DIR      git work clone for the agent (default ~/smedjen-work); see git_ops.py
REPO_URL      repository the work clone fetches from and pushes to
              (default https://github.com/KINGINTHECASTLE123/smedjen.git)
RUNNER_GIT_TOKEN  GitHub token, used only in the URL of one fetch/push command
VERIFY_CMD    the runner's own test command after the agent says "done", run in the work
              clone without secret variables (default: sh -c "node --test
              'mybudget/tests/**/*.test.js' && <python> -m pytest factory/runner/tests -q");
              see verify.py
VERIFY_TIMEOUT_S  seconds before the verify command is killed (default 600)
AGENT_SANDBOX container (default): agent and tests in containers, see sandbox.py;
              host: the old way on the Mac, only when set explicitly (never a fallback)
WORKSPACE_DIR the agent's fresh copy per job in the sandbox (default ~/smedjen-sandbox);
              WORK_DIR is then the runner's trusted clone, never mounted into a container
CLAUDE_CODE_OAUTH_TOKEN  from `claude setup-token`; only passed (by name) to the agent container

load_settings() also reads factory/runner/.env (KEY=VALUE lines); variables already
set in the environment win. Settings(...) built directly (tests) has no work clone:
the agent then runs in a temporary directory without git.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import sandbox
import verify

RUNNER_DIR = Path(__file__).resolve().parent
ENV_FILE = RUNNER_DIR / ".env"
DEFAULT_WORK_DIR = "~/smedjen-work"
DEFAULT_REPO_URL = "https://github.com/KINGINTHECASTLE123/smedjen.git"
DEFAULT_WORKSPACE_DIR = "~/smedjen-sandbox"


@dataclass(frozen=True)
class Settings:
    runner_token: str
    state_dir: Path
    agent_cmd: str | None = field(default_factory=lambda: os.environ.get("AGENT_CMD") or None)
    agent_timeout_s: float = field(default_factory=lambda: float(os.environ.get("AGENT_TIMEOUT_S") or 1800))
    work_dir: Path | None = None
    repo_url: str = DEFAULT_REPO_URL
    git_token: str | None = field(default=None, repr=False)
    verify_cmd: str = field(default_factory=verify.verify_cmd_from_env)
    verify_timeout_s: float = field(default_factory=verify.verify_timeout_from_env)
    sandbox_mode: str = field(default_factory=sandbox.mode_from_env)
    workspace_dir: Path = field(
        default_factory=lambda: Path(os.environ.get("WORKSPACE_DIR") or DEFAULT_WORKSPACE_DIR).expanduser())


def load_env_file(path: Path = ENV_FILE) -> None:
    """Put KEY=VALUE lines from path into os.environ (existing variables win)."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def load_settings() -> Settings:
    load_env_file()
    return Settings(
        runner_token=os.environ.get("RUNNER_TOKEN", ""),
        state_dir=Path(os.environ.get("STATE_DIR") or RUNNER_DIR / "state"),
        work_dir=Path(os.environ.get("WORK_DIR") or DEFAULT_WORK_DIR).expanduser(),
        repo_url=os.environ.get("REPO_URL") or DEFAULT_REPO_URL,
        git_token=os.environ.get("RUNNER_GIT_TOKEN") or None,
    )
