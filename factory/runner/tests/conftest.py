import sys
from pathlib import Path

import pytest

# The runner modules (app, jobs, config, fake_agent) live one level up.
RUNNER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUNNER_DIR))

FAKE_AGENT_CMD = f'"{sys.executable}" "{RUNNER_DIR / "fake_agent.py"}"'


@pytest.fixture(autouse=True)
def _never_real_claude(monkeypatch):
    """Tests never start the real Claude Code: AGENT_CMD defaults to the fake agent."""
    monkeypatch.setenv("AGENT_CMD", FAKE_AGENT_CMD)
