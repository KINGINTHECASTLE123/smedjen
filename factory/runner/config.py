"""Runner settings, read from the environment.

RUNNER_TOKEN  shared secret n8n sends as header X-Factory-Token (required; empty = every request is 401)
STATE_DIR     directory for jobs.json (default: factory/runner/state)
AGENT_CMD     agent command line (default: unset = real Claude Code, see agent.py);
              tests set it to `python fake_agent.py`. The prompt is appended as last argument.
AGENT_TIMEOUT_S  seconds before the agent is killed (default 1800)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    runner_token: str
    state_dir: Path
    agent_cmd: str | None = field(default_factory=lambda: os.environ.get("AGENT_CMD") or None)
    agent_timeout_s: float = field(default_factory=lambda: float(os.environ.get("AGENT_TIMEOUT_S") or 1800))


def load_settings() -> Settings:
    return Settings(
        runner_token=os.environ.get("RUNNER_TOKEN", ""),
        state_dir=Path(os.environ.get("STATE_DIR") or RUNNER_DIR / "state"),
    )
