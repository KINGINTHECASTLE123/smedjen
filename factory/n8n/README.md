# factory/n8n

Exported n8n workflows (`workflows/00-04*.json`). The repo must always match what runs in n8n. Workflows live in the n8n folder **Personal / smedjen**.

- **Interactive sessions:** workflows may be created/updated in n8n directly (n8n-mcp), then exported with `factory/scripts/export_workflow.sh <id> <file>.json`.
- **Factory tasks:** change only the JSON in a PR; Jacob imports it by hand (Workflows → Import from file, replace).

## Workflows

| File | n8n id | Trigger | Status |
|------|--------|---------|--------|
| `00-set-state.json` | `WcGWbQ4rOyMFPPo3` | Execute Workflow Trigger (`issue_number`, `state`) | active; always returns one item (`issue_number`, `state`) |
| `01-refine.json` | `EWkY5jvRGrrViU4N` | Schedule, every 2 min | active |
| `02-start-task.json` | `Sm02StartTask001` | Schedule, every 2 min | active (`auto`) |
| `03-collect-results.json` | `Sm03CollectRes01` | Schedule, every minute | active |
| `04-track-prs.json` | `Sm04TrackPRs0001` | Schedule, every 2 min | active |

01 to 04 call 00 by id. Importing into another n8n instance means re-selecting "00 Set state" in every `Set state: …` node.

## Credentials

- **GitHub smedjen** (type GitHub API), restricted to `api.github.com`. Every GitHub HTTP node uses Authentication → Predefined Credential Type → GitHub API → "GitHub smedjen".
- **Smedjen runner** (type Header Auth): header `X-Factory-Token` = `RUNNER_TOKEN` from `factory/runner/.env`. Used by every runner call in 02 and 03 (Authentication → Generic Credential Type → Header Auth).
- **GitHub project board** (type Header Auth), restricted to `api.github.com`: header `Authorization` = `Bearer <classic PAT with the project scope>`. Used by `Get board` in 02 (GraphQL, the project board).
- Ollama needs no credential (`http://host.docker.internal:11434`).

## Config (01 Refine)

| Field | Value | Notes |
|-------|-------|-------|
| `owner`, `repo` | `KINGINTHECASTLE123`, `smedjen` | |
| `human_login` | `KINGINTHECASTLE123` | only issues/comments by this user are processed |
| `ollama_url`, `model` | `http://host.docker.internal:11434`, `qwen3:14b` | |
| `prompt_ref` | `main` | branch/tag the prompt and schema are read from (`factory/prompts/refine-*.{md,json}`) |
| `only_issues` | empty | limits which issues are worked on; empty = all |
| `scope_label` | `MyBudget` | only open issues with this label are refined; factory tasks have no scope label and are built directly in VS Code |
| `state_labels` | array | the nine state labels |
| `constraints_product` | array | guard rails Render spec always puts in the spec, replacing the model's own versions |
| `constraints_factory` | array | no longer rendered (every spec is a product spec); Build request still strips these lines from the latest spec before sending it to the model |
| `test_cmd_product` | `node --test 'mybudget/tests/**/*.test.js'` | shown under the acceptance criteria as the command the automatic criteria run with |
| `test_cmd_factory` | `python -m pytest factory/runner/tests -q` | not used since refinement v3 |

**Spec format (refinement v3).** The model writes WHAT and WHY: goal, why, requirements and acceptance criteria (Given, When, Then) with `check` "test" or "manual". It names no files, functions or test names; Claude Code decides HOW. Render spec numbers the criteria (tests first, manual last), shows "Checked by: Automatic test" or "Manual", inserts the standard constraints and the test command, and always writes `kind=product` into the marker. More than 7 automatic or 3 manual criteria gives a note in the spec, not a retry. Details: `docs/spec-template.md`.

## Config (02 Start task)

| Field | Value | Notes |
|-------|-------|-------|
| `owner`, `repo`, `human_login`, `state_labels` | as in 01 | |
| `mode` | `auto` | `manual` (Basic A): set `Building` and comment the command `./factory/scripts/manual_start.sh N`. `auto` (Basic B): POST the job to the runner first; only on 202 set `Building` and post `<!-- smedjen:status start mode=auto attempt=A -->`. On 409 or no connection nothing changes, and the issue is tried again next run |
| `runner_url` | `http://host.docker.internal:8787` | the runner on the Mac (LaunchAgent, `factory/scripts/install_runner_service.sh`) |
| `only_issues` | empty | limits which `Approved` issues may start; the `Building` lock always looks at all issues |
| `project_number` | `1` | the [project board](https://github.com/users/KINGINTHECASTLE123/projects/1) read by `Get board` |

**Drag to Approved.** 02 first reads the project board. A card that Jacob dragged to the `Approved` column, whose issue is open, opened by `human_login` and still labelled `Ready for approval`, `Stuck` or `Your QA` (send back: comment on the issue first, then drag), gets `Approved` through **00 Set state**; after a 3 s wait the normal run below sees it. Drags to other columns do nothing (the board is a view of the labels; `.github/workflows/project-sync.yml` puts the card back at the next label change). If the board cannot be read, `Board drags` records `board_error` and 02 carries on as before. `only_issues` does not limit this step, only which `Approved` issue may start.

02 starts at most one task: nothing starts while any open issue is `Building`. It takes the oldest `Approved` issue whose newest spec marker has only closed issues in `depends=`; an issue without a spec, or with an unknown dependency number, is skipped.

In `auto` mode the job's `spec_markdown` is the newest spec without its marker line, and `answers` holds, in order, the issue text, every comment by `human_login` without a marker, and the agent's earlier questions (`smedjen:question`), so an answer always has its question next to it. `attempt` is the number of earlier start comments + 1.

## 03 Collect results (Basic B)

**Results**: GET runner `/jobs?unacked=1`, one item per finished job.

| Job status | GitHub | State |
|------------|--------|-------|
| `done` | open a PR from `issue-N` (`#N: <title>`, body: `<!-- smedjen:pr issue=N mode=auto attempt=A -->`, summary, tests, minutes, turns, cost, `Closes #N`); if an open PR already exists (retry), comment on it instead | `Your QA` |
| `question` | `<!-- smedjen:question attempt=A -->` comment with the question; 01 moves the issue to `Approved` when Jacob answers | `Waiting for you` |
| `stuck` | `<!-- smedjen:status stuck attempt=A -->` comment with the reason | `Stuck` |

The runner checks every `done` itself (`verify.py`). If its own test run fails, it reports the job as `stuck` with the reason `tests failed in the runner: <summary>`, so no PR is opened; the branch is still pushed and `Approved` retries on it. Other flags (changed existing test, `.github/`) keep `done` and add the `Flagged` label.

Order: GitHub write → POST `/jobs/N/ack` → 00 Set state. A failed GitHub write is retried next minute, because the job is still unacked.

**Watchdog**: open `Building` issues whose newest start comment has `mode=auto` (Basic A issues are skipped) → GET `/jobs/N`:

| Runner says | Action |
|-------------|--------|
| 404 | comment + `Stuck` (runner lost the job) |
| `running` for more than `watchdog_minutes` (35) | comment + `Stuck` |
| finished and acked more than 3 min ago | set the state from the job's status without a comment (repairs a failed 00 call) |
| finished, not acked | nothing (the results branch handles it) |

Runner offline: both runner calls go to their error output, and nothing changes.

## 04 Track PRs

One GET of all issues and one of all PRs. Only PRs by `human_login` from a branch `issue-N` in this repo count (never forks); the newest PR per branch wins.

| Issue | Newest PR from `issue-N` | New state |
|-------|--------------------------|-----------|
| open, `Building` | open, manual (`mode=manual`) | `Your QA`. Auto PRs (`mode=auto`) are moved by 03, so a PR still open from an earlier attempt does not end a rebuild after a send-back |
| open, `Building` or `Your QA` | merged | `Done` |
| open, `Your QA` | closed without merge | `Stuck` + one comment (decided 6 Dec instead of "comment, keep label": the label change keeps it to one comment) |
| closed as completed, not `Done` | – | `Done` |
| closed as not planned | – | left alone |

## Basic A: `factory/scripts/manual_start.sh N`

Run from the repo root after 02 has moved the issue to `Building`. It checks the issue (opened by `human_login`, open, `Building`), renders `.factory/prompt.md` from `factory/prompts/agent-task.md` with the newest spec and **all** of Jacob's comments without a marker, switches to `issue-N` (from `origin/main`, or the existing branch), and starts an interactive `claude --model claude-opus-5-5 --strict-mcp-config` session. Afterwards it shows `.factory/result.json` and the new commits and asks before it pushes `issue-N` and opens the PR (`#N: <title>`, `Closes #N`). `--dry-run` only renders the prompt.
