# Smedjen

A small software factory, built as an individual exam project in *AI-agenter og automatisering* (EK, autumn 2026).

GitHub issues are tasks, labels are states, n8n orchestrates, a local model writes the specification, and a coding agent (Claude Code) implements it on its own branch. Every change reaches `main` only through a pull request that a human reviews and merges.

The product the factory builds is **MyBudget** (`mybudget/`): a simple personal budget web app in HTML, CSS and vanilla JavaScript, with data in the browser's LocalStorage and charts from a local copy of Chart.js. No backend, login or external APIs. The factory itself (runner, scripts) is Python.

Until 9 December the product was **carcost**, a Python command-line tool that calculates what a car really costs; P1 to P10 below and most of the eval log are about it. Its code was removed after the switch and is still in the git history; its issues are closed and labelled `carcost`. Why and how the product changed: [`PLAN.md` section 13](PLAN.md).

## How it works

```mermaid
flowchart LR
  I[Issue written by Jacob] -->|01 Refine| S[Spec comment<br/>by qwen3:14b]
  S -->|Jacob approves| B[Building]
  B -->|Claude Code on branch issue-N| PR[Pull request]
  PR -->|Jacob reviews and merges| D[Done]
```

Each open issue has exactly one state label:

`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building` → `Your QA` → `Done`, plus `Waiting for you` (the agent asked a question) and `Stuck`.

- **Only Jacob sets `Approved` and merges.** The AI advises; it never approves.
- n8n changes labels only through the sub-workflow `00 Set state`.
- Comments written by the factory start with a hidden marker (`<!-- smedjen:spec ... -->`). A comment without a marker is treated as Jacob's reply.
- Only issues and comments by the repository owner are processed, because the repository is public.
- The [project board](https://github.com/users/KINGINTHECASTLE123/projects/1) shows the issues as a kanban board with one column per state. The GitHub Action `project-sync.yml` copies each label change to the board's `Status` field; the labels stay the source of truth. It needs the repo secret `PROJECT_TOKEN` (a classic PAT with the `project` scope). One-off backfill: `gh issue list --state all --json number -q '.[].number' | REPO=... PROJECT_OWNER=... PROJECT_NUMBER=1 xargs bash .github/scripts/project_sync.sh`.

### The AI step (workflow 01 Refine)

Every two minutes n8n reads all issues and:

| Branch | When | Does |
|--------|------|------|
| A | oldest `Ideas` | moves it to `Refining` |
| B | oldest `Refining` | asks Ollama `qwen3:14b` for a spec (JSON schema, rule checks, one retry), renders it as a comment, moves the issue to `Ready for approval` |
| C | `Ready for approval` + a newer comment from Jacob | back to `Refining` for a new revision |
| D | `Waiting for you` + a newer comment from Jacob | to `Approved` |

The prompt and schema live in `factory/prompts/` and are read from `main` at runtime, so changing the prompt is an ordinary PR. The model runs with `num_ctx` 8192, which must hold both the prompt and the answer. So 01 sends only the latest spec (as JSON), Jacob's earlier and new feedback and the relevant issues, keeps the prompt under an estimated 5,500 tokens, and writes the real token use in each spec's footer. A spec that breaks a rule (more than 8 criteria, more than one or a misplaced `manual:` criterion, duplicate test names) gets one retry with the reason; if the retry still breaks it, the spec is posted with a warning. Guard rails are not left to the model: n8n decides whether a task is a product or factory task, inserts the standard constraints, numbers the acceptance criteria and adds the test command.

## Status (9 December 2026)

| Part | Status |
|------|--------|
| Repo, labels, CI, project board | done |
| Workflows 00 to 04 | built and used by hand (not scheduled) |
| Runner (`factory/runner/`) | built by the factory itself (#1 to #3); live since 6 Dec |
| Factory tasks F1 to F3 (#1 to #3) | merged, through Basic A |
| Product tasks P1 to P10 (#21 to #30) | merged; P1 through Basic A, P2 to P10 through Basic B; 9 of 10 on the first build attempt |
| Next | Advanced: runner robustness, runner verification + `Flagged`, metrics (9 to 13 Dec) |
| Product switch Carcost → MyBudget | done: factory adapted (#81), refine step (#82), first MyBudget issue #85 built (PR #87), `carcost/` removed |

Measurements per task are in [`docs/eval-log.md`](docs/eval-log.md). The full plan, design decisions and schedule are in [`PLAN.md`](PLAN.md).

## Repository layout

```
mybudget/             the product (HTML, CSS, vanilla JS; tests with node --test)
factory/
  n8n/                exported n8n workflows + import notes
  prompts/            prompts for the AI step and the coding agent
  runner/             FastAPI runner that starts the coding agent
  scripts/            label setup, workflow export
docs/
  eval-log.md         measurements and observations per task
  report/             exam report
PLAN.md               full plan
CLAUDE.md             rules for Claude Code in this repo
```

## Running it locally

Requirements: Docker (n8n), Ollama with `qwen3:14b`, the GitHub CLI.

1. Create the labels: `factory/scripts/setup_labels.sh`.
2. Start n8n in Docker. n8n reaches Ollama on the Mac at `http://host.docker.internal:11434`.
3. In n8n, create a credential of type **GitHub API** named `GitHub smedjen` (a fine-grained token with Issues and Pull requests read/write, Contents and Metadata read), restricted to `api.github.com`.
4. Import `factory/n8n/workflows/00-set-state.json`, then `01-refine.json`, `02-start-task.json`, `03-collect-results.json` and `04-track-prs.json`. See [`factory/n8n/README.md`](factory/n8n/README.md) for the Config fields (for example `only_issues`).
5. Build the agent sandbox and start its proxy: `docker compose -f factory/agent/compose.yml --profile build-only build` and `docker compose -f factory/agent/compose.yml up -d proxy`; check it with `factory/scripts/check_sandbox.sh` (see [`factory/agent/README.md`](factory/agent/README.md)). Run `claude setup-token` and put the token in `factory/runner/.env` as `CLAUDE_CODE_OAUTH_TOKEN`.
6. Start the runner: copy `factory/runner/.env.example` to `.env` and fill it in, then `factory/scripts/install_runner_service.sh`. This installs it as a macOS LaunchAgent that starts at login and restarts if it stops (log: `factory/runner/state/runner.log`; remove with `--uninstall`). For a one-off foreground run, use `factory/scripts/start_runner.sh` (`--fake` for the fake agent).
7. Activate workflows 01 to 04. Write an issue and give it the label `Ideas`; from there you only act at the human steps: approve the spec, answer questions, review and merge the PR.

After changing a workflow in n8n, export it with `factory/scripts/export_workflow.sh <workflow-id> <file>.json` so the repo matches what runs.

Product tests: `node --test 'mybudget/tests/**/*.test.js'` (Node 22 or newer). Runner tests: `python -m pytest factory/runner/tests -q`.

## Safety

- Tokens live only in n8n credentials and `factory/runner/.env` (git-ignored). They are never committed.
- The coding agent runs with `--strict-mcp-config` (no MCP servers), works only on its `issue-N` branch, and cannot push, merge or approve.
- Every change is reviewed by a human before it reaches `main`.
