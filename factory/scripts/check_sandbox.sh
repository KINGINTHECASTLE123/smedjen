#!/usr/bin/env bash
# Prove what the agent sandbox can and cannot reach (Advanced: a safe agent).
#
# Usage: factory/scripts/check_sandbox.sh [--build]
#   --build  build the images first (docker compose -f factory/agent/compose.yml)
#
# Starts the proxy, then runs throwaway containers with the same flags the runner will
# use: an agent container on the closed network smedjen-agent (proxy only), and a test
# container with no network at all. Uses no secret: the token check uses a dummy value.
# Prints one line per check and exits 1 if any check fails.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COMPOSE=(docker compose -f "$ROOT/factory/agent/compose.yml")
IMAGE="smedjen-agent"
PROXY="http://proxy:8888"
WORK="$(mktemp -d)"
chmod 777 "$WORK"
trap 'rm -rf "$WORK"' EXIT

if [[ "${1:-}" == "--build" ]]; then
  "${COMPOSE[@]}" --profile build-only build --quiet || exit 1
fi
"${COMPOSE[@]}" up -d --quiet-pull proxy >/dev/null 2>&1 || { echo "check_sandbox: could not start the proxy" >&2; exit 1; }

# The hardening flags shared by agent and test containers.
HARDEN=(--rm --read-only --tmpfs /tmp --tmpfs /home/node:uid=1000,gid=1000
        --cap-drop ALL --security-opt no-new-privileges --pids-limit 256 --memory 4g
        -v "$WORK:/work" -w /work)
agent() { docker run "${HARDEN[@]}" --network smedjen-agent -e HTTPS_PROXY="$PROXY" -e HTTP_PROXY="$PROXY" \
            -e CLAUDE_CODE_OAUTH_TOKEN=dummy-not-a-secret "$IMAGE" sh -c "$1"; }
tests() { docker run "${HARDEN[@]}" --network none "$IMAGE" sh -c "$1"; }

failed=0
check() {  # check "<what>" "<expected>" <command...>: passes when the command's exit code is 0
  local what="$1" expected="$2"; shift 2
  if "$@" >/dev/null 2>&1; then printf 'PASS  %-55s %s\n' "$what" "$expected"
  else printf 'FAIL  %-55s %s\n' "$what" "$expected"; failed=1; fi
}
CURL="curl -sS -o /dev/null --max-time 15"

echo "Agent container (network smedjen-agent, proxy only):"
check "reaches the model: api.anthropic.com" "HTTP answer via proxy" \
  agent "code=\$($CURL -w '%{http_code}' https://api.anthropic.com/v1/models); [ \"\$code\" != 000 ]"
check "cannot reach github.com" "refused by proxy" agent "! $CURL https://github.com"
check "cannot reach google.com" "refused by proxy" agent "! $CURL https://www.google.com"
check "cannot reach the Mac (host.docker.internal:8787, runner)" "no route" \
  agent "! $CURL --noproxy '*' http://host.docker.internal:8787/health"
check "cannot bypass the proxy to api.anthropic.com" "no route" \
  agent "! $CURL --noproxy '*' https://api.anthropic.com"
check "runs as a normal user, not root" "uid 1000" agent '[ "$(id -u)" = 1000 ]'
check "no Docker socket" "/var/run/docker.sock absent" agent '[ ! -e /var/run/docker.sock ]'
check "no host home or SSH keys" "/Users and ~/.ssh absent" agent '[ ! -e /Users ] && [ ! -e "$HOME/.ssh" ]'
check "image files are read-only" "write to /usr fails" agent '! touch /usr/local/x'
check "can work and commit in /work" "git commit works" \
  agent 'git init -q && git -c user.name=a -c user.email=a@b commit -q --allow-empty -m t'
check "Claude Code starts" "claude --version" agent 'claude --version'

echo "Test container (no network, no secrets):"
check "no network at all" "curl fails" tests "! $CURL --noproxy '*' https://api.anthropic.com && ! $CURL https://github.com"
check "no Claude token in the environment" "CLAUDE_CODE_OAUTH_TOKEN unset" tests '[ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]'
check "node and pytest are installed" "node --test, pytest" tests 'node --version && python -m pytest --version'

exit $failed
