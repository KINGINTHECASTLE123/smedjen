import sys
from pathlib import Path

import pytest

# The runner modules (app, jobs, config, fake_agent) live one level up.
RUNNER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUNNER_DIR))

FAKE_AGENT_CMD = f'"{sys.executable}" "{RUNNER_DIR / "fake_agent.py"}"'
PASSING_VERIFY_CMD = f'"{sys.executable}" -c "print(\'1 passed in 0.01s\')"'


@pytest.fixture(autouse=True)
def _never_real_claude(monkeypatch):
    """Tests never start the real Claude Code: AGENT_CMD defaults to the fake agent."""
    monkeypatch.setenv("AGENT_CMD", FAKE_AGENT_CMD)


@pytest.fixture(autouse=True)
def _passing_verify(monkeypatch):
    """The runner's own check passes by default: the test repos have no real test suite.
    Tests of the check itself (test_verify.py) set VERIFY_CMD or verify_cmd themselves."""
    monkeypatch.setenv("VERIFY_CMD", PASSING_VERIFY_CMD)
