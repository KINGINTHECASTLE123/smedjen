# Architecture (as built, 10 Dec 2026)

Smedjen has four parts: **GitHub** holds the tasks and the code, **n8n** orchestrates, the **runner** starts and checks the coding agent, and the **coding agent** (Claude Code) builds. A local model in **Ollama** writes the specification. Jacob approves the spec and merges the pull request.

![Smedjen architecture](architecture.svg)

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

```mermaid
flowchart LR
  J((Jacob))

  subgraph GH["GitHub: repo smedjen"]
    I["Issues + state labels<br/>comments: spec, question, status"]
    BR["Branches issue-N"]
    PR["Pull requests"]
    CI["Actions CI:<br/>node --test, pytest"]
  end

  subgraph MAC["MacBook (local)"]
    N["n8n in Docker<br/>workflows 00 to 04"]
    O["Ollama<br/>qwen3:14b"]
    R["Runner<br/>FastAPI :8787<br/>trusted clone + GitHub token"]
    subgraph BOX["Agent sandbox (Docker)"]
      A["Agent container<br/>Claude Code (Opus)<br/>copy of issue-N only"]
      P["Proxy<br/>allow-list: api.anthropic.com"]
      T["Test container<br/>no network, no secrets"]
    end
  end

  M["Model API<br/>api.anthropic.com"]

  J -- "writes ideas, gives feedback,<br/>sets Approved, merges" --> GH
  N -- "poll REST every 1 to 2 min" --> I
  N -- "labels, comments, open PR" --> GH
  N -- "refine prompt, spec JSON" --> O
  N -- "POST /jobs, GET /jobs, ack<br/>host.docker.internal" --> R
  R -- "docker run per job" --> A
  A -- "commits as a git bundle" --> R
  A --> P --> M
  R -- "runs the tests itself" --> T
  R -- "git push issue-N" --> BR
  BR --> PR --> CI
```

- **n8n → GitHub**: REST, on schedule triggers. All issue pages are read (GitHub counts PRs as issues).
- **n8n → Ollama**: `POST /api/chat` with the prompt and JSON schema read from the repo (`factory/prompts/`).
- **n8n → Runner**: `POST /jobs` (202 at once, 409 when busy), `GET /jobs?unacked=1`, `POST /jobs/N/ack`, with the header `X-Factory-Token`. A result is acked only after n8n has written it to GitHub, so it is never lost and never handled twice.
- **Runner → agent**: a fresh copy of the branch goes in, the agent's commits come back as a git bundle (plain data). The runner pushes from its own trusted clone with hooks off, so nothing the agent wrote runs on the Mac.
- **Human → GitHub**: Jacob writes ideas, comments, approves and merges. n8n acts with his token, so factory comments are recognised by a hidden marker (`<!-- smedjen:spec|question|status ... -->`), not by the author.

## States

Exactly one state label per open issue. Only workflow 00 changes labels.

```mermaid
stateDiagram-v2
  state "Ready for approval" as RFA
  state "Waiting for you" as WFY
  state "Your QA" as QA

  [*] --> Ideas: Jacob opens an issue (label MyBudget)
  Ideas --> Refining: n8n (01)
  Refining --> RFA: n8n posts the spec (01)
  RFA --> Refining: Jacob comments (01)
  RFA --> Approved: Jacob only (label or board drag)
  Approved --> Building: n8n, runner free, dependencies closed (02)
  Building --> WFY: the agent asks (03)
  WFY --> Approved: Jacob answers (01)
  Building --> Stuck: agent failed, tests failed in the runner, or over 30 min (03)
  Stuck --> Approved: Jacob retries
  Building --> QA: done and verified, n8n opens the PR (03)
  QA --> Approved: Jacob comments and sends it back
  QA --> Done: Jacob merges the PR (04)
  Done --> [*]
```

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
