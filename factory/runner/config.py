"""Runner settings, read from the environment.

RUNNER_TOKEN  shared secret n8n sends as header X-Factory-Token (required; empty = every request is 401)
STATE_DIR     directory for jobs.json (default: factory/runner/state)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RUNNER_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    runner_token: str
    state_dir: Path


def load_settings() -> Settings:
    return Settings(
        runner_token=os.environ.get("RUNNER_TOKEN", ""),
        state_dir=Path(os.environ.get("STATE_DIR") or RUNNER_DIR / "state"),
    )
