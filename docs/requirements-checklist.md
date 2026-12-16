# Requirements checklist

Each requirement of the assignment (Final project, version 2, 25 November 2026), with where it is built and where it is shown working. Status: ✅ built and shown with a real task · 🟡 built and tested, not yet seen with a real task · ⚠️ differs from the assignment on purpose · ❌ not built · ⏳ to do.

The requirement column quotes or closely follows the assignment.

## Basic A: manual factory

| Requirement | Status | Built in | Shown by |
|---|---|---|---|
| "the task board is GitHub Issues … with labels as the task states" | ✅ | `factory/scripts/setup_labels.sh`; exactly one state label per open issue, changed only by workflow 00 | every issue since #1; project board with label sync (PR #53) |
| "an n8n workflow asks the task board for new tasks on a schedule and sets the state of each task" | ✅ | workflows 01 to 04 poll every 1 to 2 min; all issue pages are read (PR #103) | every task |
| "one AI step in n8n with a prompt you have written yourself": rewrites the rough task, asks questions, Refining → Ready for approval, advice as a comment | ✅ | workflow 01, Ollama `qwen3:14b`, `factory/prompts/refine-system.md` + `refine-schema.json` (v3 since 10 Dec: WHAT and WHY only); spec comment ends with "Size and advice" | specs on #1 to #3, #21 to #30, #85, #91, #96, #102, #107, #109, #114 to #117, #135 |
| Comment on Ready for approval → back to Refining | ✅ | 01 branch C | #85 and #114 (3 revisions each), #107, #109, #115 to #117, #135 (feedback → rev 2) |
| "Only you move a task to Approved. The AI advises, it never approves." | ✅ | no workflow decides to approve: Jacob sets the label himself, or drags the card to `Approved` on the board and 02 copies that drag to the label (through 00). The only other `Approved` n8n sets is after Jacob answers the agent's question (01 branch D) | every task |
| "you start the coding agent by hand, with the issue as its input. It works in its own branch" | ✅ | `factory/scripts/manual_start.sh N` (branch `issue-N`) | #1 to #3 and #21 through Basic A (PRs #38, #39, #41) |
| "the agent asks instead of guessing. You answer … in the agent's session" | ✅ | `factory/prompts/agent-task.md`, CLAUDE.md "Ask instead of guessing" | Basic A tasks, eval log |
| "the result is a pull request with a summary, and test results" | ✅ | PR body: agent summary + test result | every PR since #38 |
| "nothing is merged into main without your review" | ✅ | only Jacob merges; the n8n token has Contents: Read only, the agent has no GitHub token. A GitHub ruleset on `main` (since 16 Dec) requires a PR for every change | every PR merged by Jacob |
| Track pull requests: Your QA and Done | ✅ | workflow 04 | every merged task |

## Basic B: automated factory

| Requirement | Status | Built in | Shown by |
|---|---|---|---|
| "the factory marks an Approved task as Building and starts the coding agent itself, through a runner" | ✅ | runner `factory/runner/` (FastAPI, background thread, answers 202 at once), workflow 02 | 24 tasks: #22 to #30, #68 to #70, #72, #85, #91, #96, #102, #107, #109, #114 to #117, #135 |
| "one task at a time, and only tasks written by you" | ✅ | 02 starts nothing while an issue is `Building`; runner answers 409 when busy; only issues and comments by the owner are read | eval log |
| "the agent's questions are posted on the issue … Waiting for you. When you answer …, n8n moves the task back to Approved, and the agent starts again with your answer" | ✅ | `.factory/result.json` status `question`, workflow 03 posts it; 01 branch D; 02 sends all of Jacob's comments as `answers` | #25, #68, #135 |
| "the factory opens the pull request" | ✅ | workflow 03 | every task since #22 |
| "a task moves to Stuck if the agent fails or runs for more than 30 minutes" | ✅ | `agent.py` timeout 30 min, status `stuck` | #24 (timeout on purpose) |
| Stuck: "Move the task to Approved to retry, or close it to drop it" | ✅ | board drag from `Stuck` to `Approved` accepted by 02 | #24 retried |
| "Done — the pull request is merged or the issue is closed" | ⚠️ | 04: merged → `Done`, closed as completed → `Done`; closed as *not planned* keeps its label, so a dropped task is not counted as done | #46, #4 to #11 (closed as not planned) |
| The four workflows: refine, start, track PRs, collect results | ✅ | `factory/n8n/workflows/01` to `04` (+ `00` set state) | live in n8n, repo matches n8n |
| n8n reaches the runner at `host.docker.internal` | ✅ | Config `runner_url` | every task |

## Advanced part 1: check the agent's work

| Requirement (assignment text) | Status | Built in | Shown by |
|---|---|---|---|
| "When the agent stops, the runner checks for itself: is there a change in the code" | ✅ | `git_ops.py`: `done` without new commits → `Stuck` "done without changes" | `test_done_without_commits_is_stuck`, `test_runner_git_operations.py` |
| "and do the tests pass when the runner runs them? If not, the task goes to Stuck." | 🟡 | `verify.py` (PR #98); in the sandbox the tests run in a container without network | tests `test_verify.py`, `test_failing_tests_in_the_test_container_make_the_job_stuck_but_keep_the_work`; no real task has failed the runner's tests yet |
| "The real test result goes into the pull request." | ✅ | workflow 03 writes "tests (runner): …" in the PR (PR #79) | every PR since #79, for example PR #123: "tests (runner): passed (node: 49 passed, 0 failed; 180 passed, 4 skipped …)" |
| "If the pull request changes existing tests or .github/, the factory adds the label Flagged and a warning" | ✅ | `verify.py` flags, workflow 03 adds `Flagged` + warning line (PRs #79, #99) | tests `test_verify.py` (4 tests), `test_workflow_03.py`; #135 (PR #136): two assertions in `budget.test.js` changed with Jacob's permission → label `Flagged` and the warning in the PR |

## Advanced part 2: a safe agent

| Requirement (assignment text) | Status | Built in | Shown by |
|---|---|---|---|
| "the agent runs in its own container" | ✅ | image `smedjen-agent` (`factory/agent/Dockerfile`), read-only, non-root, all capabilities dropped; sees only a fresh copy of the branch | 8 tasks: #102 (first, `smedjen-agent-issue-102`), #107, #109, #114 to #117, #135 |
| "on a closed Docker network, where it can reach the model and nothing else" | ✅ | internal network `smedjen-agent` + tinyproxy allow-list `api.anthropic.com` | `factory/scripts/check_sandbox.sh` (14 checks); proxy log for #102: only `api.anthropic.com` |
| "Only the runner holds the GitHub token and pushes the branch." | ✅ | commits come back as a git bundle; the runner pushes from the trusted clone with hooks off and the remote URL checked | `test_commits_come_back_and_are_pushed_from_the_trusted_clone`, `test_agent_hooks_remote_and_config_never_run_on_the_mac`; #102 pushed by the runner |
| (Jacob's own) tests run without network and without secrets; no automatic fallback to the Mac | ✅ | test container `--network none`, no token; `AGENT_SANDBOX=host` only when set | `test_docker_test_container_has_no_token_and_no_network`, `test_sandbox_not_ready_makes_the_job_stuck_and_never_runs_on_the_mac` |

## Advanced extensions (choose)

| Extension | Status | Built in | Shown by |
|---|---|---|---|
| Metrics | ✅ | `factory/runner/metrics.py`, run log `state/runs.jsonl` (PR #77) | tables in `docs/eval-log.md` built from real data and used in the report's evaluation |
| Review comments back to the agent | 🟡 | send back from `Your QA` by dragging to `Approved`; the agent gets all of Jacob's issue comments and continues on `issue-N` (PR #95) | `test_workflow_send_back.py` (5 tests); no PR has been sent back yet |
| Memory in Neo4j | ❌ | — | — |
| MCP tool for the agent | ❌ | — | — |
| AI review | ❌ | — | — |

## Deliverables

| Deliverable | Status | Where |
|---|---|---|
| A working factory, including the n8n workflows and the runner | ✅ | `factory/n8n/workflows/`, `factory/runner/` |
| An architecture diagram | ✅ | `docs/architecture.md` (as built, with the sandbox); the flow as a GIF in `README.md`; the original plan diagram in `PLAN.md` section 2 |
| The specification template | ✅ | `docs/spec-template.md`; the prompt and `refine-schema.json` |
| The prompt for the AI step in n8n | ✅ | `factory/prompts/refine-system.md` |
| At least 5 tasks run through the factory, with issues and pull requests | ✅ | 28 tasks with a merged PR from `issue-N` (4 Basic A, 24 Basic B), `docs/eval-log.md` |
| Tasks not about the factory | ✅ | carcost #21 to #30; MyBudget #85, #91, #96, #102, #107, #109, #114 to #117, #135 |
| The factory builds parts of itself | ✅ | #1 to #3, #68 to #70, #72 (the factory changed its own workflow) |
| Public repository | ✅ | public on GitHub |
| Report, max 5 pages | 🟡 | kept outside this repository and handed in through WISEflow; draft written, Jacob's own revision and supervisor feedback 14 to 17 Dec |
| Oral exam: demo of a task moving through the factory | ⏳ | needs a spare MyBudget idea: no issue is open (16 Dec). Check first that Docker, n8n and the runner are running. Remember the `MyBudget` label, or 01 does not pick it up |

## Open points

1. **Runner tests fail → `Stuck`**: not yet seen with a real task.
2. **Send back from `Your QA`**: not yet seen with a real task.
3. **Dropped tasks** (closed as not planned) keep their label instead of `Done`. This is on purpose, so metrics do not count a dropped task as done. State it in the report.
4. **The ruleset on `main` requires a PR, not an approval**: n8n opens the PRs from Jacob's account, and GitHub does not let an author approve their own PR. That Jacob reads a PR before merging is a working rule.
5. **The factory acts as Jacob on GitHub**: n8n uses his token, so label events and comments all show his login. Factory comments are told apart by the hidden marker, not by the author.
6. **The agent holds its own model token** inside the container. It cannot send it anywhere but the model API, but the runner does not scan a branch for it before pushing. GitHub secret scanning and push protection are on, but it is not tested that they recognise this token, and an encoded copy would probably get through. The control is that only Jacob's own issues and comments reach the agent, and that he reviews every PR.

Points 1 and 2 can be shown on purpose with a small product task, or described in the report as tested but not seen live.
