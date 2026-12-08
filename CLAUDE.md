# CLAUDE.md: Smedjen

**Smedjen** is a small software factory (exam project, AI-Agenter og Automatisering, EK E2026, individual). GitHub issues are tasks, labels are states, n8n orchestrates, a Python runner starts a coding agent, and every change reaches `main` only through a PR that Jacob reviews. **Carcost** (`carcost/`) is the product the factory builds: a Python 3.12 CLI that calculates what a car really costs, per km and per month (all data entered by the user, no network). Full plan: `PLAN.md`.

## Architecture (short)
- **GitHub**: issues, labels, comments, branches `issue-N`, PRs, Actions CI (pytest).
- **n8n** (Docker): polls GitHub every 1 to 2 min; workflows `factory/n8n/workflows/00-04*.json`. Reaches the host at `host.docker.internal` (Ollama :11434, runner :8787).
- **AI step**: Ollama `qwen3:14b`, prompt `factory/prompts/refine-system.md`, JSON schema `refine-schema.json`.
- **Runner** (`factory/runner/`, FastAPI): `POST /jobs` → 202, background thread, 30-min timeout, work clone on `issue-N`, pushes the branch; n8n polls `GET /jobs?unacked=1` and calls `/ack`.
- **Coding agent**: Claude Code headless (`claude -p --model claude-opus-5-5 --strict-mcp-config`, so no MCP servers; `sonnet` only as fallback when usage limits hit), prompt `factory/prompts/agent-task.md`.

## State labels (exactly one per open issue)
`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building` → `Your QA` → `Done`, plus `Waiting for you` and `Stuck`. Extra label: `Flagged`. Only Jacob sets `Approved` and merges. n8n changes labels only via `00-set-state`.

## Conventions
- Branch per task: `issue-N`. PR title `#N: <title>`, body contains `Closes #N`.
- Factory comments start with a hidden marker `<!-- smedjen:spec|question|status ... -->`. A comment without a marker by `KINGINTHECASTLE123` is a human comment. Only issues/comments by that user are processed.
- Specs declare dependencies in the marker: `depends=3,4`. A task does not start before its dependencies are closed.
- n8n workflows live as JSON in `factory/n8n/workflows/`. The repo must always match n8n.
- **Interactive sessions (Jacob building the factory):** you may create and update workflows in n8n directly via n8n-mcp, in the folder **Personal → smedjen** (if the API can't place a workflow in a folder, say so). After every change, export the workflow to `factory/n8n/workflows/` so the repo matches n8n. Validate before creating/updating, test afterwards.
- **Factory tasks (issues run by the runner):** change only the workflow JSON, via PR. Jacob imports it into n8n by hand after review. Never assume a workflow change is live.
- Product code: stdlib only, source in `carcost/src/carcost/`, tests in `carcost/tests/`. Run `python -m pytest carcost/tests -q` before committing.
- Secrets: `factory/runner/.env` and n8n credentials only. **Never read, print or commit `factory/runner/.env` or any token.** `.factory/`, `factory/runner/state/` are git-ignored.

## When you are the agent running a task
- Work only on the current `issue-N` branch. Commit; **do not push, open PRs, merge, or switch branches.**
- Follow the spec's constraints. Do not modify `factory/`, `.github/` or existing tests unless the spec explicitly says so.
- Do not install packages or use the network.
- Ask instead of guessing. Before you stop, write `.factory/result.json`: `{"status": "done"|"question"|"stuck", "summary": "...", "question": "..."|null, "tests_passed": true|false}`.

## When you are helping Jacob build the factory interactively
- Keep things minimal: the runner is one FastAPI app, one worker thread, one JSON state file.
- Test the runner with `fake_agent.py`, not the real agent.
- Nothing merges without Jacob's review.

## Current phase
**Phases 1 and 2 (3 to 8 Dec) are done:** F1 to F3 (#1 to #3, the runner) and P1 to P10 (#21 to #30, the carcost product) all merged; P1 through Basic A, P2 to P10 through Basic B, with the question (#25) and stuck (#24) paths shown on purpose. Project board with label sync and drag to `Approved` in 02. **Phase 3 (9 to 13 Dec) Advanced:** supervision 9 Dec; F7 runner robustness (409 while a finished job is unacked, merge `origin/main` before each attempt), F4 runner verification + `Flagged`, F5 `metrics.py`, a spare Idea P11 for the demo; feature freeze Sun 13 Dec 18:00. **Phase 4 (14 to 18 Dec):** report 14 to 15 Dec, supervisor feedback 16 Dec, polish 17 Dec, **hand-in Fri 18 Dec 2026**. Update this line when the phase changes.
