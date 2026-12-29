# Architecture (as built, 10 Dec 2026)

Smedjen has four parts: **GitHub** holds the tasks and the code, **n8n** orchestrates, the **runner** starts and checks the coding agent, and the **coding agent** (Claude Code) builds. A local model in **Ollama** writes the specification. Jacob approves the spec and merges the pull request.

![Arkitekturdiagram: GitHub, n8n, Ollama, runneren og agent-sandkassen](arkitektur-da.png)

_The diagrams are in Danish, the same as in the report._

The animated flow of one task is in the top-level [`README.md`](../README.md). The plan the design started from is in [`PLAN.md`](../PLAN.md) section 2.

## The parts

| Part | Runs where | Does | Never does |
|------|-----------|------|-----------|
| **GitHub** (repo `smedjen`) | github.com | Issues are tasks, labels are states, comments hold specs, questions and status, branches `issue-N`, pull requests, Actions CI (`node --test`, pytest) | Call n8n (it cannot reach a laptop, so n8n polls) |
| **n8n** | Docker on the Mac | Polls GitHub every 1 to 2 minutes, runs the AI step, moves labels (only through workflow 00), posts comments, gives approved tasks to the runner, opens the PR | Run code, push, decide to approve |
| **Ollama** `qwen3:14b` | natively on the Mac, port 11434 | Rewrites the rough task into a spec: WHAT and WHY, acceptance criteria, questions | Choose files, functions or tests |
| **Runner** | Python (FastAPI) on the Mac, port 8787, loopback only | One job at a time, 30 minute limit, keeps the trusted clone and the GitHub token, starts the agent container, checks the result itself, pushes `issue-N` | Change labels or open PRs (that is n8n) |
| **Coding agent** | Claude Code (Opus) in its own container | Reads the code, decides HOW, implements, writes tests, commits, writes `.factory/result.json` (`done`, `question` or `stuck`) | Push, open PRs, merge, reach GitHub or the internet |

## How they talk

- **n8n → GitHub**: REST, on schedule triggers. All issue pages are read (GitHub counts PRs as issues).
- **n8n → Ollama**: `POST /api/chat` with the prompt and JSON schema read from the repo (`factory/prompts/`).
- **n8n → Runner**: `POST /jobs` (202 at once, 409 when busy), `GET /jobs?unacked=1`, `POST /jobs/N/ack`, with the header `X-Factory-Token`. A result is acked only after n8n has written it to GitHub, so it is never lost and never handled twice.
- **Runner → agent**: a fresh copy of the branch goes in, the agent's commits come back as a git bundle (plain data). The runner pushes from its own trusted clone with hooks off, so nothing the agent wrote runs on the Mac.
- **Human → GitHub**: Jacob writes ideas, comments, approves and merges. n8n acts with his token, so factory comments are recognised by a hidden marker (`<!-- smedjen:spec|question|status ... -->`), not by the author.

## States

Exactly one state label per open issue. Only workflow 00 changes labels.

![Tilstandsdiagram: fra Ideas til Done, med Waiting for you og Stuck](tilstande-da.png)

| Workflow | Moves a task |
|----------|--------------|
| 01 | `Ideas` → `Refining` → `Ready for approval`; back to `Refining` when Jacob comments on the spec; `Waiting for you` → `Approved` when Jacob has answered |
| 02 | `Approved` → `Building`, when the runner is free and the dependencies are closed |
| 03 | `Building` → `Your QA` (done and verified, n8n opens the PR), `Waiting for you` (the agent asks) or `Stuck` (the agent or the tests failed, or over 30 minutes) |
| 04 | `Your QA` → `Done`, when Jacob has merged the PR; `Stuck` if the PR is closed without merge |

Not in the diagram: Jacob can also send a task from `Your QA` back to `Approved` with a comment on the issue.

An issue closed as *not planned* keeps its label, so a dropped task is not counted as done.

## The two human gates

| Gate | What Jacob does | What keeps it a gate |
|------|-----------------|----------------------|
| Approve | reads the spec; comments for a new revision, or sets `Approved` (label, or dragging the card on the project board) | no workflow decides to approve: 02 only copies Jacob's board drag to the label, and 01 only returns a task to `Approved` after Jacob answered the agent's question |
| Review | checks the PR and the manual criteria in the browser, then merges | the n8n token cannot write code (Contents: read), the agent has no GitHub token, and the runner, which holds the only token that can write code, only ever pushes an `issue-N` branch |

A GitHub ruleset on `main` (since 16 Dec) adds to this: every change needs a PR, and force pushes and deletion are blocked, also for Jacob. It requires no approval, because Jacob cannot approve PRs opened from his own account, so the review itself is still his responsibility.

## Where to read more

| Topic | File |
|-------|------|
| The five workflows, node by node | [`factory/n8n/README.md`](../factory/n8n/README.md) |
| The sandbox and what was measured | [`factory/agent/README.md`](../factory/agent/README.md), `factory/scripts/check_sandbox.sh` |
| The spec template | [`spec-template.md`](spec-template.md) |
| The prompts | [`factory/prompts/`](../factory/prompts/) |
| What happened on every task | [`docs/eval-log.md`](eval-log.md) |
