# Requirements checklist

Each requirement of the assignment, with where it is built and where it is shown working. Status: ✅ built and shown with a real task · 🟡 built and tested, not yet seen with a real task · ❌ not built.

The Advanced rows quote the assignment. The Basic rows are taken from PLAN.md sections 2, 6 and 7, not from the assignment text, and must be checked against it.

## Basic A: the factory with a human starting the agent

| Requirement | Status | Built in | Shown by |
|---|---|---|---|
| GitHub issues are tasks, labels are states, exactly one state label per open issue | ✅ | `factory/scripts/setup_labels.sh`, workflow 00 (only place that changes a state label) | every issue since #1; board with label sync (PR #53) |
| An idea is refined into a spec by an AI step in n8n | ✅ | workflow 01, Ollama `qwen3:14b`, `factory/prompts/refine-system.md` + `refine-schema.json` | specs on #1 to #3, #21 to #30, #85, #91, #96, #102 |
| The human approves the spec; only Jacob sets `Approved` | ✅ | 01 posts the spec as `Ready for approval`; only Jacob drags/labels `Approved` | eval log, every task |
| The human answers the AI's questions, and the spec is revised | ✅ | 01 replies path (comment without marker → new revision) | #85 (3 revisions), #69 and #70 (review comment → rev 2) |
| Coding agent builds on branch `issue-N`, change reaches `main` only through a reviewed PR | ✅ | `factory/scripts/manual_start.sh`, workflow 04 | #1 to #3 and #21 through Basic A (PRs #38, #39, #41) |
| `Your QA` → `Done` when the PR is merged | ✅ | workflow 04 | every merged task |

## Basic B: the factory starts the agent itself

| Requirement | Status | Built in | Shown by |
|---|---|---|---|
| A runner starts the agent headless when a task is `Approved` | ✅ | runner `factory/runner/` (FastAPI, one worker), workflow 02 auto mode | #22 to #30 (PRs #48 to #66) |
| Time limit on the agent | ✅ | `agent.py`, 30 min, then `Stuck` | #24 stuck on purpose (timeout) |
| The agent can ask a question → `Waiting for you`, the answer continues the task | ✅ | `.factory/result.json` status `question`, workflow 03 | #25 asked a real question |
| The agent can give up → `Stuck` | ✅ | status `stuck`, workflow 03 | #24 |
| Result collected and PR opened by the factory, not the agent | ✅ | workflow 03 creates the PR; the agent has no GitHub token | every task since #22 |
| Dependencies: a task does not start before the tasks it depends on are closed | ✅ | `depends=` in the spec marker, checked in 02 | #69 → #70 → #72 ran in order |
| The factory runs without someone watching | ✅ | runner as LaunchAgent (PR #92), workflows 01 to 04 on a schedule; `Get issues` reads every page (PR #103) | #91, #96, #102: Jacob acted only at approval and QA |

## Advanced part 1: check the agent's work

| Requirement (assignment text) | Status | Built in | Shown by |
|---|---|---|---|
| "When the agent stops, the runner checks for itself: is there a change in the code" | ✅ | `git_ops.py`: `done` without new commits → `Stuck` "done without changes" | `test_done_without_commits_is_stuck`, `test_runner_git_operations.py` |
| "and do the tests pass when the runner runs them? If not, the task goes to Stuck." | 🟡 | `verify.py` (PR #98); in the sandbox the tests run in a container without network | tests `test_verify.py`, `test_failing_tests_in_the_test_container_make_the_job_stuck_but_keep_the_work`; no real task has failed the runner's tests yet |
| "The real test result goes into the pull request." | ✅ | workflow 03 writes "tests (runner): …" in the PR (PR #79) | PR #104: "tests (runner): passed (node: 20 passed …)" |
| "If the pull request changes existing tests or .github/, the factory adds the label Flagged and a warning" | 🟡 | `verify.py` flags, workflow 03 adds `Flagged` + warning line (PRs #79, #99) | tests `test_verify.py` (4 tests), `test_workflow_03.py`; no real task has changed a test, so the label POST has not run against GitHub |

## Advanced part 2: a safe agent

| Requirement (assignment text) | Status | Built in | Shown by |
|---|---|---|---|
| "the agent runs in its own container" | ✅ | image `smedjen-agent` (`factory/agent/Dockerfile`), read-only, non-root, all capabilities dropped; sees only a fresh copy of the branch | #102 ran in `smedjen-agent-issue-102` |
| "on a closed Docker network, where it can reach the model and nothing else" | ✅ | internal network `smedjen-agent` + tinyproxy allow-list `api.anthropic.com` | `factory/scripts/check_sandbox.sh` (14 checks); proxy log for #102: only `api.anthropic.com` |
| "Only the runner holds the GitHub token and pushes the branch." | ✅ | commits come back as a git bundle; the runner pushes from the trusted clone with hooks off and the remote URL checked | `test_commits_come_back_and_are_pushed_from_the_trusted_clone`, `test_agent_hooks_remote_and_config_never_run_on_the_mac`; #102 pushed by the runner |
| (Jacob's own) tests run without network and without secrets; no automatic fallback to the Mac | ✅ | test container `--network none`, no token; `AGENT_SANDBOX=host` only when set | `test_docker_test_container_has_no_token_and_no_network`, `test_sandbox_not_ready_makes_the_job_stuck_and_never_runs_on_the_mac` |

## Advanced extensions (choose)

| Extension | Status | Built in | Shown by |
|---|---|---|---|
| Metrics | ✅ | `factory/runner/metrics.py`, run log `state/runs.jsonl` (PR #77) | table in `docs/eval-log.md` built from real data |
| Review comments back to the agent | 🟡 | send back from `Your QA` by dragging to `Approved`; the agent gets all of Jacob's issue comments and continues on `issue-N` (PR #95) | `test_workflow_send_back.py` (5 tests); no PR has been sent back yet |
| Memory in Neo4j | ❌ | — | — |
| MCP tool for the agent | ❌ | — | — |
| AI review | ❌ | — | — |

## Open points

1. **Basic rows:** check them against the assignment text.
2. **Runner tests fail → `Stuck`**: not yet seen with a real task.
3. **`Flagged`**: not yet seen with a real task.
4. **Send back from `Your QA`**: not yet seen with a real task.

Points 2 to 4 can be shown on purpose with a small product task, or described in the report as tested but not seen live.
