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

Measured from the proxy log (`docker logs smedjen-agent-proxy-1`), Claude Code 2.1.337:

| When | Token | Hosts requested | Refused |
|------|-------|-----------------|---------|
| 9 Dec, before the runner used it | dummy | `api.anthropic.com` (with and without `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`) | none |
| 9 Dec, first real job (#102, 23 turns, 1.6 min) | real (`claude setup-token`) | `api.anthropic.com` only, 3 CONNECTs | none |

So `proxy/allowlist` stays one line. The image sets
`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, which keeps telemetry and update checks
off. If a later Claude Code version needs another host, the job fails at the model call
and the proxy log shows the refused host. Then add it to `proxy/allowlist` on purpose,
with a reason.

## How the runner uses it (`factory/runner/sandbox.py`, `jobs.py`)

`AGENT_SANDBOX=container` is the default. Per job:

1. The trusted clone (`WORK_DIR`, never mounted) fetches and checks out `issue-N`.
2. A fresh copy goes to `WORKSPACE_DIR` (default `~/smedjen-sandbox`); hooks and remote
   are not copied, and the runner never runs git there again.
3. The agent runs in `smedjen-agent` on the closed network. It gets the proxy address and
   `CLAUDE_CODE_OAUTH_TOKEN`, passed by name (`-e NAME`), so the value is never on a
   command line, in a log, in `jobs.json` or in a PR.
4. A container with no network packs the agent's commits into a git bundle. The runner
   reads it without following symlinks, fetches it into the trusted clone and refuses
   commits that do not build on the branch it gave out.
5. The runner pushes from the trusted clone (hooks and fsmonitor off, remote URL checked).
6. A clean copy of what was pushed is tested in a container with no network and no
   secrets. Failing tests make the job `Stuck`.

If Docker, the image or the network is missing, the job is `Stuck` ("sandbox: ...").
The runner never falls back to the Mac; that needs `AGENT_SANDBOX=host` in `.env`
(`start_runner.sh --fake` sets it, because the fake agent is a script on the Mac).
