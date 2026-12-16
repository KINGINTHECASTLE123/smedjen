#!/usr/bin/env bash
# Basic B: start the runner (factory/runner) on 127.0.0.1:8787 in the foreground.
#
# Usage: factory/scripts/start_runner.sh [--fake]
#   --fake  use fake_agent.py instead of Claude Code; it commits one smoke file so a job
#           can reach push + PR (end-to-end test of workflows 02 and 03 without cost)
#
# The runner reads its secrets (RUNNER_TOKEN, RUNNER_GIT_TOKEN) from factory/runner/.env
# itself (config.py); this script only checks that the file exists, it never reads it.
# n8n reaches the runner at http://host.docker.internal:8787. Stop with Ctrl+C.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)/factory/runner"
[[ -f .env ]] || { echo "start_runner: factory/runner/.env is missing (copy .env.example and fill it in)" >&2; exit 1; }
python3 -c "import fastapi, uvicorn" 2>/dev/null || { echo "start_runner: run: python3 -m pip install -r factory/runner/requirements.txt" >&2; exit 1; }

if [[ "${1:-}" == "--fake" ]]; then
  export AGENT_CMD="python3 $PWD/fake_agent.py"
  export AGENT_SANDBOX=host  # the fake agent is a script on the Mac: an explicit choice, not a fallback
  export FAKE_AGENT_COMMIT=1
  export FAKE_AGENT_SLEEP="${FAKE_AGENT_SLEEP:-5}"
  echo "start_runner: FAKE agent (commits smoke/fake-agent.txt, status ${FAKE_AGENT_STATUS:-done}, sleeps ${FAKE_AGENT_SLEEP} s)"
else
  echo "start_runner: real agent (Claude Code, see agent.py)"
fi
echo "start_runner: work clone ${WORK_DIR:-~/smedjen-work} (unless WORK_DIR is set in .env), state in factory/runner/state/"
exec python3 -m uvicorn app:create_app --factory --host 127.0.0.1 --port "${RUNNER_PORT:-8787}"
