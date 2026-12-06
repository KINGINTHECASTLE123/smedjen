import sys
from pathlib import Path

# The runner modules (app, jobs, config, fake_agent) live one level up.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
