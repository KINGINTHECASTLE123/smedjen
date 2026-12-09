# Agent sandbox (Advanced: a safe agent)

The coding agent runs in its own container on a closed Docker network. It can reach the
model and nothing else. Only the runner (on the Mac) holds the GitHub token and pushes.

```
 Mac: runner (GitHub token, trusted clone, push)
   │ docker run per job (PR 2)
   ▼
 ┌──────── network smedjen-agent (internal: no route out) ────────┐
 │ agent container                proxy container ────────────────┼──► api.anthropic.com
 │ Claude Code, node, python, git  allows only the allowlist       │   (everything else refused)
 │ /work = this job's copy only                                    │
 └─────────────────────────────────────────────────────────────────┘
 test container: same image, --network none, no secrets
```

| File | What it is |
|------|------------|
| `Dockerfile` | the agent image: Node 24, Python + the runner's test dependencies, git, Claude Code (pinned version), user `node` (uid 1000). Telemetry, error reports and self-updates are off. |
| `proxy/` | tinyproxy: HTTPS (CONNECT 443) only to hosts in `proxy/allowlist`; logs every requested host |
| `compose.yml` | the two networks and the proxy (restarts with Docker); builds both images |

## Use

```
docker compose -f factory/agent/compose.yml --profile build-only build   # build images
docker compose -f factory/agent/compose.yml up -d proxy                  # start the proxy
factory/scripts/check_sandbox.sh                                         # prove the rules
```

`check_sandbox.sh` runs throwaway containers with the runner's flags (`--read-only`,
`--cap-drop ALL`, `no-new-privileges`, pid and memory limits, only `/work` mounted) and
checks: the model is reachable; github.com, google.com and the Mac are not; the proxy
cannot be bypassed; not root; no Docker socket, host home or SSH keys; image files
read-only; the test container has no network and no token.

## Which hosts Claude Code needs

Measured from the proxy log (9 Dec, Claude Code 2.1.337, dummy token): only
`api.anthropic.com`, with or without `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`. A dummy
token stops early, so the measurement is repeated with the real token in PR 3; any new
host that is really needed is added to `proxy/allowlist` on purpose, with a reason.

## Not yet (PR 2)

The runner does not use the sandbox yet. PR 2 makes it start the agent and the tests
here, pass only `CLAUDE_CODE_OAUTH_TOKEN` (by name, never on the command line) to the
agent container, and push from a trusted clone. Running on the Mac then needs an
explicit `AGENT_SANDBOX=host`.
