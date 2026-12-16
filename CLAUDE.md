# CLAUDE.md: Smedjen

**Smedjen** is a small software factory (exam project, AI-Agenter og Automatisering, EK E2026, individual). GitHub issues are tasks, labels are states, n8n orchestrates, a Python runner starts a coding agent, and every change reaches `main` only through a PR that Jacob reviews. **MyBudget** (`mybudget/`) is the product the factory builds: a simple personal budget web app in HTML, CSS and vanilla JavaScript, data in LocalStorage, charts with a local copy of Chart.js (no backend, login, external APIs, build step or npm dependencies). The factory itself stays Python. **Carcost** (a Python CLI) was the product until 9 Dec; it was removed from the repo after the MyBudget pipeline was tested (#85) and lives on in the git history, the closed issues labelled `carcost` and the eval log (PLAN.md section 13). Full plan: `PLAN.md`.

## Architecture (short)
- **GitHub**: issues, labels, comments, branches `issue-N`, PRs, Actions CI (`node --test` for MyBudget, pytest for the runner).
- **n8n** (Docker): polls GitHub every 1 to 2 min; workflows `factory/n8n/workflows/00-04*.json`. Reaches the host at `host.docker.internal` (Ollama :11434, runner :8787).
- **AI step**: Ollama `qwen3:14b`, prompt `factory/prompts/refine-system.md`, JSON schema `refine-schema.json`.
- **Runner** (`factory/runner/`, FastAPI): `POST /jobs` → 202, background thread, 30-min timeout, work clone on `issue-N`, pushes the branch; n8n polls `GET /jobs?unacked=1` and calls `/ack`.
- **Coding agent**: Claude Code headless (`claude -p --model claude-opus-5-5 --strict-mcp-config`, so no MCP servers; `sonnet` only as fallback when usage limits hit), prompt `factory/prompts/agent-task.md`.

## State labels (exactly one per open issue)
`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building` → `Your QA` → `Done`, plus `Waiting for you` and `Stuck`. Extra label: `Flagged`. Scope label: `MyBudget`; workflow 01 refines only issues with it. Factory tasks get no scope label and are built directly with Claude Code in VS Code. Only Jacob sets `Approved` and merges. n8n changes labels only via `00-set-state`.

## Conventions
- Branch per task: `issue-N`. PR title `#N: <title>`, body contains `Closes #N`.
- Factory comments start with a hidden marker `<!-- smedjen:spec|question|status ... -->`. A comment without a marker by `KINGINTHECASTLE123` is a human comment. Only issues/comments by that user are processed.
- Specs declare dependencies in the marker: `depends=3,4`. A task does not start before its dependencies are closed.
- n8n workflows live as JSON in `factory/n8n/workflows/`. The repo must always match n8n.
- **Interactive sessions (Jacob building the factory):** you may create and update workflows in n8n directly via n8n-mcp, in the folder **Personal → smedjen** (if the API can't place a workflow in a folder, say so). After every change, export the workflow to `factory/n8n/workflows/` so the repo matches n8n. Validate before creating/updating, test afterwards.
- **Factory tasks (issues run by the runner):** change only the workflow JSON, via PR. Jacob imports it into n8n by hand after review. Never assume a workflow change is live.
- Product code (MyBudget): see `mybudget/README.md`. Page `mybudget/index.html`, styles in `mybudget/css/`, ES modules in `mybudget/js/`, tests `mybudget/tests/*.test.js` with `node:test`. Budget logic goes in modules that do not touch `document` or `localStorage` directly (storage is passed in), so Node can test them. No npm dependencies; Chart.js only as the local copy in `mybudget/vendor/`. Run `node --test 'mybudget/tests/**/*.test.js'` before committing.
- Factory code (runner): Python, tests in `factory/runner/tests/`, run `python -m pytest factory/runner/tests -q`.
- Secrets: `factory/runner/.env` and n8n credentials only. **Never read, print or commit `factory/runner/.env` or any token.** `.factory/`, `factory/runner/state/` are git-ignored.

## Working with Jacob (interactive sessions only)
Jacob is the product owner and a student of IT architecture. The goal is a working
factory AND that Jacob understands and can explain every part and decision.
- Focus: Smedjen is the main project; keep MyBudget a simple example product and say so
  when it grows. Jacob must be able to explain: idea → spec, the AI model and the coding
  agent, n8n, runner + Claude Code, automatic tests and quality checks, human approval,
  and the limits and risks of AI-driven development.
- Decisions: features and larger architecture choices are Jacob's: explain the options
  in plain words, recommend one and wait. Ordinary implementation choices are mine: make
  them and explain them briefly afterwards. Say which kind a decision is. Do not add
  features or requirements he has not asked for. Challenge his ideas when there is a
  good technical or product reason.
- New features: Jacob writes the rough idea in his own words → clarify together what it
  should do → suggest alternatives → Jacob approves the direction → help him finish the
  issue → only then build.
- Answers: short and focused, one recommendation, one question at a time. No long code
  examples or technical walkthroughs unless needed.
- Teaching: explain new concepts briefly when they become relevant, with examples from
  Smedjen's own architecture; say why, not only what; prefer simple solutions over
  abstractions. Help Jacob understand a result before moving on.
- Small steps: one clear purpose per PR; propose a split when a task grows; stop after
  each step so Jacob can understand the result. Never move on to the next task by itself.
- Factory architecture: no larger change without explaining the need and getting approval.
- PR descriptions written in interactive sessions are in Danish, with these sections:
  Formål · Hvad er ændret? · Hvorfor er det gjort sådan? · Hvad betyder det for
  projektet? · Skal jeg tage stilling til noget? (say "Nej" clearly if nothing) · Test
  (what the tests prove) · Risici (only real ones) · Tekniske detaljer (last). Issues,
  specs, code, commits and prompts stay in English.
- The headless agent running a task does not follow this section; it follows the next one.

## When you are the agent running a task
- Work only on the current `issue-N` branch. Commit; **do not push, open PRs, merge, or switch branches.**
- Follow the spec's constraints. Do not modify `factory/`, `.github/` or existing tests unless the spec explicitly says so.
- Do not install packages (no `npm install`) or use the network. Never download Chart.js or other files; if one is missing, ask.
- Ask instead of guessing. Before you stop, write `.factory/result.json`: `{"status": "done"|"question"|"stuck", "summary": "...", "question": "..."|null, "tests_passed": true|false}`.

## When you are helping Jacob build the factory interactively
- Keep things minimal: the runner is one FastAPI app, one worker thread, one JSON state file.
- Test the runner with `fake_agent.py`, not the real agent.
- Nothing merges without Jacob's review.

## Current phase
**Phases 1 and 2 (3 to 8 Dec) are done:** F1 to F3 (#1 to #3, the runner) and P1 to P10 (#21 to #30, the carcost product) all merged; P1 through Basic A, P2 to P10 through Basic B, with the question (#25) and stuck (#24) paths shown on purpose. Project board with label sync and drag to `Approved` in 02. **Phase 3 (9 to 13 Dec) Advanced:** supervision 9 Dec; F7 runner robustness (409 while a finished job is unacked, merge `origin/main` before each attempt), F4 runner verification + `Flagged`, F5 `metrics.py`, a spare Idea P11 for the demo; feature freeze Sun 13 Dec 18:00. **Product switch (9 Dec):** Carcost → MyBudget (PLAN.md section 13): factory adapted (#81) and refine prompt + workflow 01 (#82, live in n8n) are done; the first MyBudget issue #85 went through the whole flow (3 spec revisions, PR #87); `carcost/` removed. **Safe agent (9 Dec):** the agent runs in a container on a closed network (#100, #101); first real job #102 (PR #104) reached only `api.anthropic.com`. **Working method (9 Dec):** Jacob is the product owner; see "Working with Jacob". **Refinement v3 (10 Dec):** Ollama writes WHAT and WHY, the coding agent decides HOW (#113, live); six MyBudget tasks (#107, #109, #114 to #117) went through it, all built on the first attempt. **The factory is feature-complete (10 Dec):** only bug fixes and documentation from here. **Clean-up (16 Dec):** runner and docs simplified without new behaviour (#131 to #134); trial run #135 (PR #136) showed the question path and the first real `Flagged`; 28 tasks merged. **Phase 4 (14 to 18 Dec):** report 14 to 15 Dec, supervisor feedback 16 Dec, polish 17 Dec, **hand-in Fri 18 Dec 2026**. Update this line when the phase changes.
