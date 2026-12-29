# Smedjen

A small software factory, built as an individual exam project in *AI-agenter og automatisering* (EK, autumn 2026).

A GitHub issue goes in, and a reviewed pull request comes out. A local model writes the specification, a coding agent builds it, and a human approves the spec and merges the result.

![Sådan virker Smedjen: fra issue til merget pull request](docs/smedjen-flow.gif)

## The flow

| Step | Who | What happens |
|---|---|---|
| 1 Issue | Jacob | writes the idea as a GitHub issue with the labels `Ideas` and `MyBudget` |
| 2 Refine | n8n + Ollama `qwen3:14b` | writes a spec (WHAT and WHY, acceptance criteria) as a comment |
| Approve gate | Jacob | approves the spec, or comments and gets a new revision |
| 3 Build | Claude Code (Opus) | implements the spec and its tests on the branch `issue-N` and decides HOW |
| 4 Verify | runner + GitHub Actions | runs the tests again, opens the PR, flags risky changes |
| Review gate | Jacob | checks the result in the browser and merges to `main` |

Each open issue has exactly one state label:
`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building` → `Your QA` → `Done`, plus `Waiting for you` (the agent asked a question) and `Stuck` (the build failed).

**Only Jacob approves and merges.** The AI advises; it never approves.

## What is in the repo

| Part | Where | What it is |
|---|---|---|
| MyBudget | `mybudget/` | the product: a personal budget web app in HTML, CSS and vanilla JavaScript, data in LocalStorage, a local Chart.js; tests with `node --test` |
| n8n workflows | `factory/n8n/workflows/` | `00` set state, `01` refine, `02` start task, `03` collect results, `04` track PRs; run every 1 to 2 minutes |
| Prompts | `factory/prompts/` | the refine prompt and JSON schema for Ollama, and the task prompt for Claude Code |
| Runner | `factory/runner/` | a small FastAPI app that starts the coding agent, runs the tests itself and reports back to n8n |
| Agent sandbox | `factory/agent/` | the container the agent runs in, on a closed network that can only reach the Anthropic API |
| Eval | `factory/eval/`, `docs/eval-log.md` | a replay harness for the refine step, and measurements for every task |
| Plan | `PLAN.md` | the design decisions and schedule |

## Results

28 tasks have gone through the factory, each with an issue and a merged pull request: 10 for carcost, 7 for the factory itself and 11 for MyBudget. Four ran through Basic A (agent started by hand), 24 through Basic B (the runner), and the last eight with the agent in its sandbox.

Seven MyBudget tasks went through the current version of the factory (#107, #109, #114 to #117, #135):

- Six were built in one agent run. In #135 the agent found that the spec contradicted two existing tests, stopped and asked; after Jacob's answer it finished, and the PR was `Flagged` because existing tests had changed.
- Together the eight runner jobs took 11 minutes (the agent plus the runner's own test run) and cost 4.00 USD (API-equivalent).
- MyBudget went from 20 to 68 tests.
- Every spec needed Jacob's feedback at least once, so the approval gate is a real check.

The details are in [`docs/eval-log.md`](docs/eval-log.md). Until 9 December the product was carcost, a Python CLI. Its code is in the git history, and its issues are labelled `carcost`.

## Where to find the deliverables

| Deliverable | Where |
|---|---|
| Architecture diagram | [`docs/architecture.md`](docs/architecture.md) |
| Specification template | [`docs/spec-template.md`](docs/spec-template.md) (rendered by workflow 01, node Render spec) |
| Prompt for the AI step | [`factory/prompts/refine-system.md`](factory/prompts/refine-system.md) and [`refine-schema.json`](factory/prompts/refine-schema.json) |
| n8n workflows and runner | [`factory/n8n/workflows/`](factory/n8n/workflows/), [`factory/runner/`](factory/runner/) |
| Tasks run through the factory | the closed issues and their `#N: ...` pull requests; measurements in [`docs/eval-log.md`](docs/eval-log.md) |
| Requirements, one by one | [`docs/requirements-checklist.md`](docs/requirements-checklist.md) |

## Running it

Requirements: Docker, Ollama with `qwen3:14b`, the GitHub CLI and a Claude Code token.

1. Create the labels: `factory/scripts/setup_labels.sh`.
2. Start n8n in Docker and import the workflows `00` to `04` (see [`factory/n8n/README.md`](factory/n8n/README.md)).
3. Build the agent sandbox (see [`factory/agent/README.md`](factory/agent/README.md)).
4. Fill in `factory/runner/.env` from `.env.example` and start the runner: `factory/scripts/install_runner_service.sh`.
5. Activate the workflows and write an issue.

To try MyBudget, serve the `mybudget/` folder (`python3 -m http.server 8000 --directory mybudget`) and open http://localhost:8000.

Tests: `node --test 'mybudget/tests/**/*.test.js'` and `python -m pytest factory/runner/tests -q`.

## Safety

- Tokens live only in n8n credentials and the git-ignored `factory/runner/.env`.
- The agent runs in a container on a closed network, works only on its own branch, and cannot push, merge or approve.
- Nothing reaches `main` without Jacob's review.
