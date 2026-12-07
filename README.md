# Smedjen

A small software factory, built as an individual exam project in *AI-agenter og automatisering* (EK, autumn 2026).

GitHub issues are tasks, labels are states, n8n orchestrates, a local model writes the specification, and a coding agent (Claude Code) implements it on its own branch. Every change reaches `main` only through a pull request that a human reviews and merges.

The product the factory builds is **carcost** (`carcost/`): a Python 3.12 command-line tool that calculates what a car really costs, per km and per month. All prices and data are entered by the user; there is no network access.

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
| B | oldest `Refining` | asks Ollama `qwen3:14b` for a spec (JSON schema, one retry), renders it as a comment, moves the issue to `Ready for approval` |
| C | `Ready for approval` + a newer comment from Jacob | back to `Refining` for a new revision |
| D | `Waiting for you` + a newer comment from Jacob | to `Approved` |

The prompt and schema live in `factory/prompts/` and are read from `main` at runtime, so changing the prompt is an ordinary PR. Guard rails are not left to the model: n8n decides whether a task is a product or factory task, inserts the standard constraints, numbers the acceptance criteria and adds the test command.

## Status (6 December 2026)

| Part | Status |
|------|--------|
| Repo, labels, CI, issues F1 to F3 (#1 to #3) and P1 to P10 (#21 to #30) | done |
| Workflow 00 Set state, 01 Refine | built, tested by hand; 01 not yet scheduled |
| Prompt v1 → v2 + guard rails in n8n | done; results in [`docs/eval-log.md`](docs/eval-log.md) |
| Workflow 02 Start task (manual mode), `manual_start.sh`, agent prompt | live; four tasks (#21, #1 to #3) through Basic A |
| Workflow 04 Track PRs | live; moves tasks to Your QA and Done |
| Runner (`factory/runner/`) | built by the factory itself (#1 to #3); live since 6 Dec (`factory/scripts/start_runner.sh`) |
| Workflow 03 Collect results, 02 auto mode | live; #22 and #23 went through Basic B on 6 Dec |

The full plan, design decisions and schedule are in [`PLAN.md`](PLAN.md).

## Repository layout

```
carcost/              the product (stdlib only, tests with pytest)
factory/
  n8n/                exported n8n workflows + import notes
  prompts/            prompts for the AI step and the coding agent
  runner/             FastAPI runner that starts the coding agent (planned)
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
4. Import `factory/n8n/workflows/00-set-state.json`, then `01-refine.json` and `02-start-task.json` and `04-track-prs.json`. See [`factory/n8n/README.md`](factory/n8n/README.md) for the Config fields (for example `only_issues`).
5. Write an issue, give it the label `Ideas`, and run 01 Refine.

After changing a workflow in n8n, export it with `factory/scripts/export_workflow.sh <workflow-id> <file>.json` so the repo matches what runs.

Product tests: `python -m pytest carcost/tests -q`.

## Safety

- Tokens live only in n8n credentials and `factory/runner/.env` (git-ignored). They are never committed.
- The coding agent runs with `--strict-mcp-config` (no MCP servers), works only on its `issue-N` branch, and cannot push, merge or approve.
- Every change is reviewed by a human before it reaches `main`.
