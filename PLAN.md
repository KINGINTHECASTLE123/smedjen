# Smedjen: a small software factory (exam project plan)

Course: AI-Agenter og Automatisering, EK IT Architecture, 5th semester, E2026
Author: Jacob (individual project)
Plan written: Thursday 3 December 2026 (revised the same day with Jacob's answers)
Target: Basic A + Basic B, solid and demo-able. Advanced only after the gate on 11 December.

> **Smedjen** ("the forge") is the factory. **Carcost** is what it builds: a CLI that calculates
> what a car really costs, per km and per month. Everything lives in one public repo, `smedjen`.
>
> **Update 9 Dec:** the product changes from Carcost to **MyBudget** (JavaScript). The factory stays.
> Sections 0 to 12 are the original plan and are kept as written; see section 13.
>
> **As built (10 Dec):** this file shows how the design was reasoned, not the final state. The current
> descriptions are `docs/architecture.md` (diagram with the agent sandbox), `factory/n8n/README.md`
> (the five workflows), `factory/agent/README.md` (the sandbox), `factory/prompts/` (the prompts) and
> `docs/eval-log.md` (what happened). Section 4 (the spec template) is kept up to date.

---

## 0. Assumptions and open questions

Decisions confirmed by Jacob (3 Dec):

| Topic | Decision |
|-------|----------|
| Coding agent | **Claude Code with Opus 5.5**, both for building the factory interactively and as the agent the runner starts (`claude -p --model claude-opus-5-5`). |
| Hand-in date | **Friday 18 December 2026** (Jacob, 6 Dec; the plan first assumed Wed 16 Dec). The two extra days go to supervisor feedback on the report and polish, never to new features after the freeze. |
| Starting point | **Nothing is built.** The plan starts from an empty repo today. |
| Claude Code version and plan | **2.1.318**, logged in with a Claude **Pro** account (not Max). Agent runs are covered by the subscription but count against Pro usage limits, which are the tightest. |
| Day-1 checks (3 Dec) | **Done.** Headless `claude -p` works with `--output-format json`; all planned flags exist; n8n (Docker) reaches Ollama at `host.docker.internal:11434` and `qwen3:14b` is available. |

Non-blocking assumptions (decided, change only if you disagree):

- Own case (carcost: what a car really costs) instead of chess. Reasoning in section 1.
- AI step runs locally on **Ollama `qwen3:14b`** with JSON-schema output, called from n8n with a plain HTTP Request node.
- The GitHub identity is your own account (fine-grained tokens). Factory comments are recognised by a hidden marker, not by a bot account.
- The product is pure Python 3.12 + stdlib + pytest. No web UI. That keeps every acceptance criterion testable by a command, which the runner and CI can check.
- Oral exam is 11 to 14 January 2027 (10 min presentation, 10 to 15 min questions). The demo plan at the end of section 9 targets that.

---

## 1. Case choice

### Recommendation: own case, "Carcost" (what a car really costs)

Reason: Jacob knows the car-cost domain and can judge every result himself (is 2.40 kr/km plausible, is the depreciation right) without looking anything up. Reviewing specs and PRs is the human's main job in the factory, so a domain he can check by hand makes every review faster and more reliable.

| Criterion | Chess (example) | Carcost (own case) |
|-----------|-----------------|--------------------|
| Looks like classmates | High risk: most students without a case will pick it, and the 11 ideas are given verbatim | Low risk: nobody else will have it |
| Shows dependencies | Good (opponents need rules, rating needs stats) | Equally good: the total cost (P7) needs the driving log, real consumption, fixed costs and depreciation; comparison and forecast need the total |
| Testability by an agent | Rules are testable, but board UI and "AI opponent" quality are hard to check | Everything is arithmetic on data the user enters, with exact answers: km per month, km/l, kr per month, declining balance, break-even km |
| Size per task | Some tasks (checkmate, hard AI) are too big for a 30-minute agent run | Each task fits in one 10 to 25 minute agent run |
| Demo value | Fine | Strong: run `carcost compare` live with Jacob's Toyota Aygo (2015) and Tesla Model Y (2025) and show the break-even distance |
| Judging results | Jacob would have to check chess rules | Jacob can check every number by hand |
| Risk | Agent knows chess very well, so it "over-delivers" and hides factory behaviour | Agent knows cars in general but not Jacob's rules (what counts as a cost, how to normalise), so the spec template actually matters |

Domain in two sentences (for the report and for the AI step): The real cost of a car is **depreciation + energy (fuel or charging) + fixed costs** (insurance, green owner tax/grøn ejerafgift, service, parking), shown per month and per km driven. Everything is entered by the user (purchase price, odometer readings, fuel/charging entries, fixed costs; no network access), and depreciation is declining balance: the car loses X % of its remaining value every year.

### Product tasks (issues written as rough Ideas)

| ID | Rough idea (what you type as the issue) | Depends on |
|----|------------------------------------------|------------|
| P1 | Data model: cars (name, purchase price, fuel type petrol/diesel/el, expected consumption), save/load JSON | none |
| P2 | CLI: `carcost add-car`, `list`, `show` | P1 |
| P3 | Driving log: odometer readings by date → km per month | P1 |
| P4 | Fuel/charging entries → real consumption (km/l or kWh/100km) | P3 |
| P5 | Fixed costs: insurance, green owner tax (grøn ejerafgift), service, parking, normalised to per month | P1 |
| P6 | Depreciation: declining balance at X % per year | P1 |
| P7 | Total cost per km and per month (TCO) | P3 to P6 |
| P8 | Compare two cars + break-even km/year between them | P7 |
| P9 | Year forecast from driving so far | P7 |
| P10 (spare) | Export report as Markdown | P7 |

The dependency structure P1 → P3 → P4 → P7, P1 → P5/P6 → P7, then P7 → P8/P9/P10 is the "opponents need rules, rating needs stats" structure from the chess example: the total needs every cost source first, and comparison and forecast need the total.

### Factory tasks (building the factory with the factory)

| ID | Rough idea | Runs through | Depends on |
|----|-----------|--------------|------------|
| F1 | Runner job API with a fake agent (FastAPI, job state file, 409 when busy) | Basic A | none |
| F2 | Runner: start Claude Code headless, 30-minute timeout, parse result file | Basic A | F1 |
| F3 | Runner: git work clone, branch `issue-N`, push with token | Basic A | F2 |
| F4 | Runner verifies agent work: real diff present, runner runs pytest itself, flags changes in `tests/` or `.github/` | Basic B | F3 |
| F5 | `metrics.py`: build the evaluation table from GitHub issues + runner run log | Basic B | F3 |
| F6 | Dependency gate in workflow 02: skip an Approved issue whose dependencies are not Done (agent edits workflow JSON, you import by hand) | Basic B | none |

Target: F1 to F3 + P1 through Basic A, then P2 to P9 + F4 to F6 through Basic B. That is 15 tasks; the hard minimum is 5, a realistic outcome is 10 to 12. P10 is the spare for the live demo.

**Status 8 Dec:** F1 to F3 and P1 to P10 are done (13 tasks; P10 was used, so a new spare Idea is needed for the demo). F6 (the dependency gate in 02) was built interactively on 6 Dec instead of through the factory. Left: F4, F5 and F7 (runner robustness, from the eval findings), see section 9.

---

## 2. Architecture

### The four parts

| Part | Runs where | Responsibility | Never does |
|------|-----------|----------------|-----------|
| **GitHub** (repo `smedjen`) | github.com | Single source of truth: issues = tasks, labels = state, comments = conversation, branches `issue-N`, PRs, Actions CI (pytest) | Call n8n (it cannot reach your laptop) |
| **n8n** | Docker on the Mac | Orchestrator. Polls GitHub, runs the AI step, moves labels, posts comments, calls the runner, opens PRs | Run code, hold the push token, set `Approved` |
| **Runner** | Python (FastAPI) natively on the Mac, port 8787 | Receives one job, prepares the work clone on `issue-N`, starts the agent, enforces 30 minutes, pushes the branch, reports done/question/stuck | Decide anything about labels; that is n8n's job |
| **Coding agent** | Claude Code CLI, started by the runner (Basic B) or by you (Basic A) | Implements the spec, writes and runs tests, commits, writes `.factory/result.json` | Push, open PRs, merge, touch other branches |

### How they talk

- **n8n → GitHub**: REST API, polled on Schedule Triggers (every 2 minutes for refine/start/track, every 1 minute for collect). GitHub node where it has the operation, HTTP Request node with the GitHub credential for the rest (label replace, list PRs by head, create PR).
- **n8n → Ollama**: `POST http://host.docker.internal:11434/api/chat`.
- **n8n → Runner**: `POST/GET http://host.docker.internal:8787/...` with header `X-Factory-Token`. The runner replies immediately (202) and works in the background. n8n polls `GET /jobs?unacked=1` every minute and acknowledges each result after it has acted on it, so a result is never handled twice and never lost if n8n was down.
- **Runner → GitHub**: only `git push origin issue-N` from the work clone, using the runner's token.
- **Human → GitHub**: you write Ideas, comment, set `Approved`, merge PRs, close issues.

Why `host.docker.internal`: n8n runs in a container, where `localhost` is the container itself. Docker Desktop on macOS resolves `host.docker.internal` to the Mac. If n8n cannot reach Ollama or the runner, start them bound to `0.0.0.0` (`OLLAMA_HOST=0.0.0.0`, `uvicorn --host 0.0.0.0`); the runner still requires the shared token.

### Architecture diagram (reuse in the report)

_The plan from 3 Dec, before the product change and the agent sandbox. The diagram as built is in `docs/architecture.md`._

```mermaid
flowchart LR
  J((Jacob))

  subgraph GH["GitHub: repo smedjen"]
    I["Issues + state labels"]
    C["Comments"]
    BR["Branches issue-N"]
    PR["Pull requests"]
    CI["Actions: pytest"]
  end

  subgraph MAC["MacBook Pro M4 Pro"]
    subgraph DOCKER["Docker"]
      N["n8n<br/>4 workflows + set-state"]
    end
    O["Ollama<br/>qwen3:14b"]
    R["Runner<br/>FastAPI :8787"]
    W[("Work clone<br/>~/smedjen-work")]
    A["Claude Code<br/>claude -p (headless)"]
  end

  J -- "writes Ideas, sets Approved,<br/>answers, merges" --> GH
  N -- "poll REST every 1-2 min" --> I
  N -- "labels, comments, open PR" --> GH
  N -- "refine prompt (HTTP)" --> O
  N -- "POST /jobs, GET /jobs<br/>host.docker.internal" --> R
  R -- "subprocess, 30 min timeout" --> A
  A -- "edit, pytest, commit" --> W
  R -- "git push issue-N" --> BR
  BR --> PR
  PR --> CI
```

### State machine (labels)

Exactly one state label per open issue. Label names are the assignment's names, so the examiner recognises them. Extra non-state label: `Flagged` (Advanced F4).

```mermaid
stateDiagram-v2
  state "Ready for approval" as RFA
  state "Waiting for you" as WFY
  state "Your QA" as QA

  [*] --> Ideas: Jacob opens issue
  Ideas --> Refining: n8n (01)
  Refining --> RFA: n8n posts spec (01)
  RFA --> Refining: Jacob comments (01)
  RFA --> Approved: Jacob only
  Approved --> Building: n8n, nothing else Building, deps Done (02)
  Building --> WFY: agent QUESTION (03)
  WFY --> Approved: Jacob answers (01)
  Building --> Stuck: agent STUCK, crash or over 30 min (03)
  Stuck --> Approved: Jacob retries
  Stuck --> Done: Jacob closes issue (04)
  Building --> QA: agent DONE, n8n opens PR (03)
  QA --> Approved: Jacob comments and re-approves
  QA --> Done: PR merged or issue closed (04)
  Done --> [*]
```

| Label | Set by | Basic A | Basic B |
|-------|--------|---------|---------|
| Ideas | Jacob | rough task | same |
| Refining | n8n | AI step runs | same |
| Ready for approval | n8n | spec + questions posted | same |
| Approved | **Jacob only** | waits | waits; also set by n8n after you answer a question (that is you answering, not n8n approving new scope) |
| Building | n8n | n8n posts the start command, you run it | runner starts the agent |
| Waiting for you | n8n | not used (you answer in the session) | agent's question posted on the issue |
| Stuck | n8n | not used | agent failed, no status, or over 30 min |
| Your QA | n8n | when it sees a PR from `issue-N` | factory opened the PR |
| Done | n8n | PR merged or issue closed | same |

### Three conventions that make the polling robust

1. **Comment markers.** Every comment n8n posts starts with a hidden marker, e.g. `<!-- smedjen:spec rev=2 depends=3,4 -->`, `<!-- smedjen:question -->`, `<!-- smedjen:status -->`. A "human comment" is any comment without a `<!-- smedjen:` marker, written by `KINGINTHECASTLE123`, created after the newest marked comment. This is needed because n8n posts with your token, so author alone cannot tell you and n8n apart.
2. **Author allowlist.** n8n only processes issues and comments authored by `KINGINTHECASTLE123`. The repo is public, so a stranger's issue must never reach the AI step or the agent (prompt injection).
3. **Labels as the lock.** Each workflow handles at most one issue per run and changes its label first. A crash leaves the issue in `Refining` or `Building`, where the next poll or the watchdog picks it up, instead of silently dropping it.

---

## 3. Model choices

### AI step (refinement in n8n): local Ollama `qwen3:14b`

| Option | Capability for this job | Cost | Limits |
|--------|------------------------|------|--------|
| **qwen3:14b local (chosen)** | Good at structured rewriting and spotting missing information; follows a JSON schema reliably with Ollama structured output | 0 kr per call; runs on the M4 Pro (about 9 GB at Q4, fits in 24 GB next to Docker) | 20 to 60 s per refinement; weaker domain knowledge; 8k context is plenty for one issue + thread |
| qwen2.5:7b local | Faster, sloppier acceptance criteria | 0 | Fallback if 14b is too slow |
| Cloud model (e.g. Claude Haiku via API) | Better questions | Small per-call cost and an API key in n8n | Data leaves the machine; extra key to protect |

Why local is the right call: refining is low-stakes text work, and every output is reviewed by you before `Approved`. A different model family from the coding agent also means the spec is not written by the same model that later implements it, which reduces "the spec matches what the model wanted to build anyway". Call it with `think: false` (Qwen3 otherwise spends its time on a hidden reasoning block), `temperature: 0.2`, `num_ctx: 8192` and a JSON schema in `format`.

Report angle: measure refinement time per issue and count how often you had to send a spec back. That is your evidence for "is a 14B local model good enough".

### Coding agent: Claude Code with Opus 5.5 (`claude-opus-5-5`)

| Option | Capability | Cost | Limits |
|--------|-----------|------|--------|
| **Claude Code + Opus 5.5 (chosen)** | Anthropic's most capable model in Claude Code: best at following a spec exactly, asking instead of guessing, and multi-file Python + pytest. Headless mode has JSON output, tool allowlists and turn limits built in | Covered by the Claude **Pro** plan (not Max), so it counts against the tightest usage limits; `--output-format json` reports turns, duration and an API-equivalent cost per run, which you log as evaluation data. Opus is the most expensive model per token, so the API-equivalent cost will be noticeably higher than Sonnet's: say so in the report | Opus uses up subscription usage windows fastest. Keep tasks S/M, run tasks spread over the day, and use `--model sonnet` as the fallback when you hit the limit (log which model ran each task) |
| Claude Code + Sonnet | Slightly weaker, usually enough for S tasks | Cheaper; stretches usage limits | Fallback only; a run on Sonnet is also a small model comparison you can mention in the evaluation |
| Codex CLI (`codex exec`) | Comparable for this size of task | Needs a ChatGPT plan | Not used. Mention as an alternative: only `agent.py`'s command would change |
| Local agent via Ollama (qwen3:14b) | Too weak for reliable multi-step tool use and multi-file edits; would make the evaluation about model failure instead of factory design | 0 | Mention in the report as a considered and rejected option. Not tested; no time in a 2-week plan |

Check on day 1 with `claude --help` that the flags used in section 6 exist in your installed version; Claude Code changes often. (Done 3 Dec, version 2.1.318.)

**Measured baseline (3 Dec):** a trivial `claude -p "say hi"` run costs about **$0.13** API-equivalent with no CLAUDE.md and about **$0.17** inside the repo. That is about 25 to 30k tokens of system prompt, tool definitions and CLAUDE.md before the model writes anything. So every agent run has a fixed overhead, and CLAUDE.md adds about 5k tokens per run, which is a reason to keep it short. Details in `docs/eval-log.md`.

---

## 4. Specification template

**Schema v3 (10 Dec):** Ollama describes WHAT and WHY; the coding agent decides HOW. The AI step outputs JSON matching `factory/prompts/refine-schema.json`; Render spec in workflow 01 renders it as Markdown in the spec comment. The rendered comment is what you approve and what the agent receives. Earlier versions (v1 to v2) asked the model for test files, test names and exact function calls; see `docs/eval-log.md`, "Refinement v3".

```markdown
<!-- smedjen:spec rev={{rev}} depends={{depends_on}} size={{size}} kind=product -->
## Spec for #{{number}}: {{title}}

**Goal.** {{goal}}
**Why.** {{why}}

### Context
{{context}}

### Changes from your feedback        (only on a revision)
- {{point}} → {{change}}

### Requirements
1. {{requirement}}

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | budget 1000 kr for 2026-12, spending 1000 kr | the month is summed up | status is "Inden for budget" | Automatic test |
| AC2 | MyBudget is open | Jacob opens Dashboard | ... | Manual |

_Automatic criteria run with `node --test ...`. The coding agent chooses the files, functions, test files and test names._

### Constraints
- {{standard constraints from n8n Config}}
- {{task-specific constraint}}

### Dependencies
{{depends_on as "#3 (Done)"}} or "None"

### Out of scope
- {{item}}

### Questions for Jacob
1. {{question}}

### Size and advice
Size: {{S|M|L}}. Advice: {{advice}}
_The AI advises; only Jacob sets `Approved`._
```

| Field | Who writes it | Why it is there |
|-------|---------------|-----------------|
| Goal | Ollama | One to three sentences. Forces the task to be a single thing |
| Why | Ollama | Gives the agent a basis for small decisions it was not told about |
| Context | Ollama | What exists today and which part of the app is affected, from the issue only. No file or function names: the agent reads the code |
| Changes from your feedback | Ollama | Each point of Jacob's new feedback and what changed, so a revision can be checked quickly |
| Requirements | Ollama | Numbered, functional, as the user sees them. The agent's to-do list |
| Acceptance criteria | Ollama (n8n sets ids, order and "Checked by") | Given/When/Then with example values. `check` is `test` (an automatic test without a browser can check the result) or `manual` (only when a person really must look at or click in the page, never because the model is unsure how to test). At most 7 automatic + 3 manual as an upper limit; going above is a warning, not a rejection, and Jacob's feedback always wins. The agent designs and writes the tests |
| Constraints | n8n (standard) + Ollama (task-specific) | The guard rails. The standard ones come from Config, never from the model |
| Test command | n8n | From Config (`test_cmd_product`); the runner and CI run the same command |
| Dependencies | Ollama, filtered by n8n | Issue numbers that must be Done. Written into the marker so workflow 02 can enforce it |
| Out of scope | Ollama | The cheapest way to stop over-building |
| Questions for Jacob | Ollama | Asks instead of guessing, at refinement time when answers are cheap |
| Size and advice | Ollama | S/M/L; L means "split this". Advisory only: only Jacob sets `Approved` |

What n8n checks deterministically (Parse spec): the JSON structure, `check` is `test` or `manual`, the 7 + 3 limit (a warning on the spec, never a rejection), and that new feedback is answered in "Changes from your feedback" (one retry, then a warning). It does not check implementation details: those are the coding agent's.

---

## 5. AI step prompt (first draft)

_Historical: the prompt, schema and example below are the first draft from 3 Dec (Carcost, schema v1, where the model also named files and tests). They are kept to show where the design started. The prompt and schema in use are the files `factory/prompts/refine-system.md` and `refine-schema.json` (v3, 10 Dec: WHAT and WHY only); the reasons for the change are in `docs/eval-log.md`, "Refinement v3"._

Stored in `factory/prompts/refine-system.md` (schema in `refine-schema.json`). Workflow 01 reads both from the repo at runtime via the GitHub Contents API (Config `prompt_ref`, default `main`), so the file is the only copy and changing the prompt is a PR like any other change.

### System prompt

```text
You are the refinement step of a small software factory called Smedjen.
You turn a rough task written by Jacob into a precise specification that a coding
agent can implement in one run of at most 30 minutes, without asking anything else.

The product is "carcost": a Python 3.12 command-line tool that calculates what a
car really costs, per km and per month. Pure Python standard library plus pytest.
Source in carcost/src/carcost/, tests in carcost/tests/.
Domain: all data is entered by the user; there is no network access. A car has a
name, a purchase price, a fuel type (petrol, diesel or el) and an expected
consumption. Odometer readings by date give km per month; fuel/charging entries
give real consumption (km/l or kWh/100km). Fixed costs (insurance, green owner tax,
service, parking) are normalised to per month. Depreciation is declining balance at
X % per year. Total cost of ownership (TCO) = depreciation + energy + fixed costs,
per month and per km.

Rules:
1. Do not invent requirements Jacob did not ask for. If something important is
   unclear, keep the spec minimal and put the gap in "questions".
2. Every acceptance criterion must be checkable by a command or a pytest test.
   Write the exact test path in "check". If you cannot make it checkable,
   it becomes a question instead.
3. One task = one goal. If the task needs more than about 5 acceptance criteria
   or touches more than 4 files, set size "L" and say in "advice" how to split it.
4. Always add these constraints unless the task is explicitly about the factory:
   "Do not modify anything under factory/ or .github/" and
   "Do not change existing tests; add new ones".
5. Dependencies: only list issue numbers from the OPEN AND CLOSED ISSUES list
   below that this task really needs to exist first. Never invent numbers.
6. If Jacob's latest comments answer earlier questions, apply the answers and do
   not ask them again.
7. You advise. You never approve. Do not say the task is approved or ready to build.
8. Write in English. Be concrete: name functions, files, CLI arguments and data.
Return only JSON that matches the schema.
```

### User message (built by n8n)

```text
ISSUE #{{number}}: {{title}}
ROUGH TASK:
{{body}}

CONVERSATION SO FAR (oldest first, "AI" = earlier spec, "Jacob" = human):
{{comments}}

PREVIOUS SPEC REVISION: {{rev or "none"}}

OPEN AND CLOSED ISSUES (number, title, state label):
{{issue_list}}
```

### JSON schema (passed as Ollama `format`)

```json
{
  "type": "object",
  "required": ["title","goal","why","context","requirements","constraints",
               "acceptance_criteria","test_plan","depends_on","out_of_scope",
               "questions","size","advice"],
  "properties": {
    "title": {"type": "string"},
    "goal": {"type": "string"},
    "why": {"type": "string"},
    "context": {"type": "string"},
    "requirements": {"type": "array", "items": {"type": "string"}},
    "constraints": {"type": "array", "items": {"type": "string"}},
    "acceptance_criteria": {"type": "array", "items": {
      "type": "object", "required": ["id","given","when","then","check"],
      "properties": {"id": {"type":"string"}, "given": {"type":"string"},
        "when": {"type":"string"}, "then": {"type":"string"}, "check": {"type":"string"}}}},
    "test_plan": {"type": "string"},
    "depends_on": {"type": "array", "items": {"type": "integer"}},
    "out_of_scope": {"type": "array", "items": {"type": "string"}},
    "questions": {"type": "array", "items": {"type": "string"}},
    "size": {"type": "string", "enum": ["S","M","L"]},
    "advice": {"type": "string"}
  }
}
```

### Example input

Issue #25 (P7), label `Ideas`, title "total cost":

> what does the car really cost? per month and per km. depreciation + fuel + fixed costs, based on how much I actually drive. something like carcost tco

Issue list given to the model includes `#23 Driving log (Done)`, `#24 Fuel/charging entries (Done)`, `#25 Fixed costs (Done)` and `#26 Depreciation (Done)`.

### Expected output (shape and level of detail)

```json
{
  "title": "Total cost of ownership per month and per km",
  "goal": "Add `carcost tco FILE CAR` that prints the car's monthly cost split into depreciation, energy and fixed costs, plus the total per month and per km.",
  "why": "This is the number the tool exists for; comparing cars (P8) and the year forecast (P9) are built on it.",
  "context": "Cars and all entries live in the JSON file from P1 (carcost/src/carcost/model.py). km per month comes from the driving log (#23), energy paid from fuel/charging entries (#24), fixed costs per month from #25 and depreciation from #26. CLI commands live in carcost/src/carcost/cli.py.",
  "requirements": [
    "Add function tco(car) -> Tco in a new module carcost/src/carcost/tco.py.",
    "Tco has fields: km_per_month, depreciation, energy, fixed, total (all kr per month) and per_km (kr per km).",
    "depreciation = the declining-balance loss for the car's current year of ownership (from #26), divided by 12.",
    "energy = total paid in fuel/charging entries divided by the number of months covered by the driving log.",
    "per_km = total / km_per_month; if km_per_month is 0, per_km is None and the CLI prints '-'.",
    "Add CLI command `carcost tco FILE CAR` printing one line per component and the totals: kroner rounded to whole numbers, per_km to 2 decimals."
  ],
  "constraints": [
    "Python standard library only.",
    "Do not modify anything under factory/ or .github/.",
    "Do not change existing tests; add new ones."
  ],
  "acceptance_criteria": [
    {"id":"AC1","given":"a car bought for 200,000 kr with 15 % depreciation per year, 1,000 km per month, 1,200 kr fuel per month and 1,500 kr fixed costs per month, in its first year","when":"tco() is called","then":"depreciation 2,500, energy 1,200, fixed 1,500, total 5,200 kr per month and per_km 5.20","check":"pytest carcost/tests/test_tco.py::test_tco_example_car"},
    {"id":"AC2","given":"a car with no odometer readings","when":"tco() is called","then":"km_per_month is 0 and per_km is None","check":"pytest carcost/tests/test_tco.py::test_tco_without_driving"},
    {"id":"AC3","given":"a saved file with the car from AC1","when":"`carcost tco FILE CAR` runs","then":"exit code 0 and the output shows 5200 kr/month and 5.20 kr/km","check":"pytest carcost/tests/test_cli_tco.py::test_cli_tco"},
    {"id":"AC4","given":"a file without the named car","when":"`carcost tco FILE CAR` runs","then":"an error on stderr and a non-zero exit code","check":"pytest carcost/tests/test_cli_tco.py::test_cli_tco_unknown_car"}
  ],
  "test_plan": "Create carcost/tests/test_tco.py and test_cli_tco.py. Run: python -m pytest carcost/tests -q",
  "depends_on": [23, 24, 25, 26],
  "out_of_scope": ["Comparing two cars (P8)", "Year forecast (P9)", "Markdown export (P10)"],
  "questions": ["Is the car's current year of ownership counted from the purchase date stored on the car, or should the user give the car's age?"],
  "size": "M",
  "advice": "Well defined once the ownership-year question is answered. Check the AC1 numbers by hand before approving."
}
```

n8n renders this into the spec comment with `<!-- smedjen:spec rev=1 depends=23,24,25,26 size=M kind=product -->` and moves the issue to `Ready for approval`.

---

## 6. Runner design (Basic B)

Minimal: one FastAPI app, one background thread, one JSON state file. About 250 lines plus tests.

### Files

```
factory/runner/
  app.py          FastAPI endpoints, token check
  jobs.py         JobStore (state/jobs.json), single worker thread
  agent.py        build command, run subprocess with timeout, read result
  git_ops.py      prepare work clone on issue-N, detect commits, push
  prompt.py       render factory/prompts/agent-task.md with spec + answers
  config.py       reads .env (pydantic-settings or os.environ)
  fake_agent.py   test double: sleeps, writes a chosen result.json
  tests/
  .env.example
  requirements.txt  (fastapi, uvicorn, pydantic, pytest, httpx)
```

### Endpoints

| Method | Path | Body / query | Response |
|--------|------|-------------|----------|
| GET | `/health` | none | `{"ok": true, "busy": false, "agent": "claude"}` |
| POST | `/jobs` | `{"issue": 9, "title": "...", "spec_markdown": "...", "answers": ["..."], "attempt": 2}` | `202 {"issue": 9, "status": "running"}`; `409` if a job is running |
| GET | `/jobs` | `?unacked=1` | list of finished jobs n8n has not acknowledged |
| GET | `/jobs/{issue}` | none | full job record |
| POST | `/jobs/{issue}/ack` | none | marks the result handled by n8n |

All endpoints require header `X-Factory-Token` equal to `RUNNER_TOKEN` from `.env`.

Job record (also one line per finished run appended to `state/runs.jsonl`, which is your evaluation data):

```json
{
  "issue": 9, "attempt": 1, "branch": "issue-9",
  "status": "running | done | question | stuck",
  "summary": "...", "question": null, "stuck_reason": null,
  "tests": {"command": "python -m pytest -q", "passed": true, "output_tail": "..."},
  "commits": 3, "started_at": "...", "finished_at": "...", "duration_s": 612,
  "agent_turns": 23, "agent_cost_usd": 0.41, "acked": false
}
```

### Worker flow

```
POST /jobs → if busy: 409; else store job(status=running) and start thread → return 202

thread:
  1. git_ops.prepare(issue):
       work clone at WORK_DIR (separate from your dev checkout)
       git fetch origin
       if origin/issue-N exists: checkout -B issue-N origin/issue-N   (retry/answer keeps earlier work)
       else:                    checkout -B issue-N origin/main
       rm -rf .factory && mkdir .factory          (.factory/ is in .gitignore)
  2. prompt = prompt.render(spec_markdown, answers, issue)
  3. agent.run(prompt) with subprocess.Popen(start_new_session=True),
       env = os.environ minus GITHUB_TOKEN / GH_TOKEN / RUNNER_GIT_TOKEN,
       wait(timeout=AGENT_TIMEOUT_S = 1800)
       on timeout: os.killpg(SIGTERM), 10 s, SIGKILL → status=stuck, reason="timeout 30 min"
  4. read .factory/result.json → {status, summary, question}
       missing or invalid → stuck, reason="agent gave no status"
       non-zero exit and no result → stuck, reason="agent exit code X"
  5. if status == done and no new commits vs origin/main → stuck, reason="done without changes"
  6. if new commits: git push https://x-access-token:$RUNNER_GIT_TOKEN@github.com/<owner>/smedjen.git issue-N
       (token passed in the URL for that one command, never written to git config)
       push on question too, so partial work survives the restart
  7. save record, append to runs.jsonl, status stays unacked until n8n calls /ack
```

On startup, any job still `running` in `jobs.json` is marked `stuck` with reason "runner restarted".

### How the agent signals done / question / stuck

The agent prompt (`factory/prompts/agent-task.md`) ends with a hard rule: before stopping, write `.factory/result.json`:

```json
{"status": "done", "summary": "What changed, files, how tested", "question": null, "tests_passed": true}
{"status": "question", "summary": "What I did so far", "question": "One concrete question"}
{"status": "stuck", "summary": "What I tried and why it failed", "question": null}
```

A file is more robust than parsing the last line of free text. The runner never trusts `tests_passed` for anything but the PR text in Basic B; F4 makes the runner run pytest itself.

### Agent command (Claude Code)

```bash
claude -p "$PROMPT" \
  --model claude-opus-5-5 \
  --output-format json \
  --max-turns 60 \
  --permission-mode acceptEdits \
  --allowedTools "Read" "Edit" "Write" "Glob" "Grep" \
     "Bash(python -m pytest:*)" "Bash(python3 -m pytest:*)" "Bash(pytest:*)" \
     "Bash(git status:*)" "Bash(git diff:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git log:*)" \
  --disallowedTools "Bash(git push:*)" "Bash(gh:*)" "WebFetch" "WebSearch" \
  --strict-mcp-config
```

`--strict-mcp-config` without any `--mcp-config` means the agent starts with zero MCP servers, so it only has the allowlisted tools above.

Read `num_turns`, `duration_ms` and `total_cost_usd` from the JSON on stdout into the job record. Flag names verified with `claude --help` on 3 Dec (2.1.318). Note: `--max-turns` is hidden from `claude --help` in 2.1.318 but works (tested). Codex equivalent: `codex exec --full-auto --json "$PROMPT"` with the sandbox set to workspace-write.

### Where the GitHub tokens live

| Token | Scope (fine-grained, repo `smedjen` only) | Lives in |
|-------|-------------------------------------------|----------|
| n8n token | Issues: RW, Pull requests: RW, Contents: Read, Metadata: Read | n8n credential **"GitHub smedjen"**, with Allowed HTTP Request Domains restricted to `api.github.com` |
| Runner token | Contents: RW, Metadata: Read | `factory/runner/.env` as `RUNNER_GIT_TOKEN`, next to `RUNNER_TOKEN` (shared secret for `X-Factory-Token`); removed from the agent's environment |
| Agent | none | — |

Status 3 Dec: both tokens are created (90-day expiry, repo `smedjen` only). `factory/runner/.env` is git-ignored (verified with `git check-ignore`); `factory/runner/.env.example` is committed.

Honest Basic B limitation for the report: the agent still runs as your macOS user, so it could in principle read `~/.ssh` or use a `gh` login. The allowlist and stripped environment are policy, not isolation. The Advanced "own container on a closed network" fixes that; mention it as future work if you don't build it.

**Status 9 Dec: built (PRs #100, #101, first real job #102).** The agent now runs in its own container on a closed Docker network. Through a proxy it can reach only `api.anthropic.com`. It sees only a fresh copy of the branch, gets the Claude token (`CLAUDE_CODE_OAUTH_TOKEN`) by environment name, and never gets the GitHub token. The runner imports its commits from a git bundle and pushes from the Mac. Tests run in a second container with no network and no token. See `factory/agent/README.md`. Running on the Mac (`AGENT_SANDBOX=host`) is only possible when set explicitly.

---

## 7. n8n workflows

All exported to `factory/n8n/workflows/*.json`. After a PR changes one, you import it by hand (Workflows → Import from file, replace) and note it in the PR. Give every workflow a first node called **Config** (Set node) with `owner`, `repo`, `human_login`, `mode` (`manual` or `auto`), `runner_url`, `ollama_url`, `model`.

### 00 Set state (sub-workflow)

- Trigger: Execute Workflow Trigger, inputs `issue_number`, `state`.
- Nodes: HTTP GET issue → Code: `labels = labels.filter(l => !STATE_LABELS.includes(l)).concat([state])` → HTTP `PUT /repos/{o}/{r}/issues/{n}/labels` with the full list.
- Why: keeps exactly one state label and preserves `Flagged`. Every other workflow calls this instead of editing labels itself.

### 01 Refine (Ideas → Refining → Ready for approval; replies)

- Trigger: Schedule, every 2 min.
- Scope (10 Dec): only open issues with the label `MyBudget` (Config `scope_label`) are worked on, in every branch. The filter is in Classify issues, before any label change. Factory issues get no `MyBudget` label: Jacob builds them directly with Claude Code in VS Code, so 01 never picks them up.
- Branch A (pick up): GET open issues label `Ideas`, author = human → oldest one → Set state `Refining`.
- Branch B (refine): GET open issues label `Refining` → oldest one → GET its comments → GET all issues (number, title, state label) → Code: build user message, compute `rev` → HTTP POST Ollama `/api/chat` (`stream:false`, `think:false`, `format` = schema) → Code: `JSON.parse`, check required fields; on failure, retry once with the parse error appended; on second failure, comment `<!-- smedjen:status -->` "AI step failed, will retry" and stop (issue stays in `Refining`) → Code: render Markdown → POST comment → Set state `Ready for approval`.
- Branch C (feedback): GET issues `Ready for approval` → for each, comments → Code: newest human comment newer than newest spec marker? → Set state `Refining`.
- Branch D (answers): GET issues `Waiting for you` → newest human comment newer than newest `smedjen:question` → Set state `Approved`.

### 02 Start task (Approved → Building)

- Trigger: Schedule, every 2 min.
- Nodes: GET issues label `Building` → IF any: stop (one at a time) → GET issues label `Approved`, author = human, oldest first → Code: read `depends=` from the newest spec marker, look up each dependency's state; pick the first issue whose dependencies are closed (F6 adds a one-time "Blocked by #x" comment) → Set state `Building` → Switch on `mode`:
  - `manual` (Basic A): comment with `<!-- smedjen:status -->` and the exact command `./factory/scripts/manual_start.sh 9`.
  - `auto` (Basic B): Code: collect spec Markdown + **all** of Jacob's comments on the issue (decided 4 Dec: review notes the model dropped must still reach the agent) as `answers` → HTTP POST runner `/jobs`. On 409 or connection error: Set state `Approved` and comment "Runner offline or busy" (so nothing is lost).

### 03 Collect results (Basic B: Building → Your QA / Waiting for you / Stuck)

- Trigger: Schedule, every 1 min.
- Nodes: HTTP GET runner `/jobs?unacked=1` → Split Out → Switch on `status`:
  - `done`: HTTP POST `/repos/{o}/{r}/pulls` (head `issue-N`, base `main`, title `#N: <title>`, body = summary, test result, duration, turns, cost, `Closes #N`, marker) → Set state `Your QA`. If a PR for `issue-N` already exists (retry), comment on it instead of creating.
  - `question`: comment `<!-- smedjen:question -->` + question → Set state `Waiting for you`.
  - `stuck`: comment `<!-- smedjen:status -->` + reason + test output tail → Set state `Stuck`.
  - then HTTP POST `/jobs/{issue}/ack`.
- Watchdog branch: GET issues `Building` → GET runner `/jobs/{n}` → if runner says nothing is running for that issue, or the job is older than 35 min → Set state `Stuck`, reason "runner lost the job".

### 04 Track PRs (Your QA → Done)

- Trigger: Schedule, every 2 min.
- Branch A: GET issues `Your QA` (in Basic A also `Building`) → HTTP GET `/pulls?head={owner}:issue-N&state=all` →
  - open PR and issue in `Building` (Basic A) → Set state `Your QA`
  - merged → Set state `Done`
  - closed, not merged (issue in `Your QA`) → comment "PR closed without merge. Set Approved to retry, or close the issue." and Set state `Stuck` (decided 6 Dec; the label change keeps it to one comment)
- Branch B: GET closed issues updated in the last day with a state label other than `Done` → Set state `Done`.

### Label transitions summary

| Workflow | From | To |
|----------|------|----|
| 01 | Ideas | Refining |
| 01 | Refining | Ready for approval |
| 01 | Ready for approval (human comment) | Refining |
| 01 | Waiting for you (human comment) | Approved |
| 02 | Approved | Building |
| 03 | Building | Your QA / Waiting for you / Stuck |
| 04 | Building (Basic A, PR seen) | Your QA |
| 04 | Your QA / any (closed) | Done |
| Jacob | Ready for approval, Stuck, Your QA | Approved |

---

## 8. Repo structure

```
smedjen/                         public GitHub repo
├── README.md                    what it is, how to run, demo GIF/screens
├── CLAUDE.md                    context for coding agents
├── PLAN.md                      this file
├── .gitignore                   .factory/, factory/runner/.env, factory/runner/state/, __pycache__/
├── .github/
│   ├── ISSUE_TEMPLATE/idea.md   one-field template: "What do you want? (rough is fine)"
│   └── workflows/ci.yml         pytest for carcost/ and factory/runner/ on every PR
├── docs/
│   ├── architecture.md          the two Mermaid diagrams
│   ├── spec-template.md
│   ├── safety.md                section 11 of this plan
│   ├── eval-log.md              one row per task (filled by hand after every task)
│   └── report/                  report draft (Markdown → PDF)
├── factory/
│   ├── n8n/
│   │   ├── README.md            import order, credentials to create, Config values
│   │   └── workflows/
│   │       ├── 00-set-state.json
│   │       ├── 01-refine.json
│   │       ├── 02-start-task.json
│   │       ├── 03-collect-results.json
│   │       └── 04-track-prs.json
│   ├── prompts/
│   │   ├── refine-system.md
│   │   ├── refine-schema.json
│   │   └── agent-task.md
│   ├── runner/                  section 6
│   └── scripts/
│       ├── setup_labels.sh      gh api calls creating the 10 labels with colours
│       ├── manual_start.sh      Basic A: checkout issue-N, render prompt, start interactive claude
│       └── metrics.py           F5: evaluation table
└── carcost/                     the product the factory builds
    ├── pyproject.toml
    ├── src/carcost/
    │   ├── __init__.py
    │   └── cli.py               starts as a stub with `--version`
    └── tests/
        └── test_smoke.py
```

Label colours (makes the board readable in screenshots): human states orange (`Ideas`, `Approved`), AI states purple (`Refining`, `Building`), waiting-on-you states red (`Ready for approval`, `Waiting for you`, `Your QA`, `Stuck`), `Done` grey, `Flagged` black. This mirrors the assignment's colour key.

---

## 9. Day-by-day plan (3 to 18 December)

Rule for the whole period: **after every task, fill one row in `docs/eval-log.md` before starting the next.** Columns: issue, type (factory/product), mode (A/B), spec revisions, questions at refinement, questions at build, interventions (what you did by hand and why), result (merged first try / merged after send-back / stuck / dropped), model (Opus 5.5 or Sonnet fallback), agent minutes, turns, cost, notes. Evaluation data collected live is the difference between a 1.5-page evaluation with numbers and one with impressions.

| Day | Goal | Done when |
|-----|------|-----------|
| **Thu 3 Dec** | Foundations | Repo `smedjen` public; labels created by `setup_labels.sh`; folder skeleton; `carcost` stub + smoke test; CI green; CLAUDE.md committed; ✅ `claude -p "say hi" --model claude-opus-5-5 --output-format json` works headless; ✅ Ollama `qwen3:14b` answers from inside the n8n container (`curl host.docker.internal:11434` via an HTTP node); ✅ two fine-grained tokens created; issues F1 to F3 and P1 to P10 written as `Ideas` (rough, 1 to 3 lines each) |
| **Fri 4 Dec** | AI step | Workflows 00 and 01 built in the n8n UI (with Claude Code helping write Code-node JavaScript), exported to the repo. Prompt v1 run on F1, F2, F3, P1. Read every spec critically, adjust the prompt once (commit as prompt v2), note what changed and why (report material) |
| **Sat 5 Dec** | Basic A loop | Workflows 02 (manual mode) and 04 done. `manual_start.sh` done. **F1 runs through the full loop**: Ideas → spec → you approve → Building → you run the agent → PR → Your QA → merge → Done |
| **Sun 6 Dec** | Basic A proven | F2 and F3 through Basic A. Runner now exists (built by the factory). P1 through Basic A. Basic A complete with 4 tasks |
| **Mon 7 Dec** (actual) | Stuck and question paths | Runner, workflow 03 and 02 auto mode were already live on 6 Dec (#22, #23 through Basic B). #24 stuck on purpose (timeout), #25 asked a real question; project board with label sync (PRs #53, #54) |
| **Tue 8 Dec** (actual) | Volume | #26 to #30 through Basic B, all first try; approving by dragging the card works. **P1 to P10 done, 13 tasks in all.** Advanced gate met early: Basic B ran ≥ 4 tasks without manual label fixing, and question and stuck are both demonstrated |
| **Wed 9 Dec: supervision** | Status + questions | Bring: both diagrams, spec template, one review comment with its "Copy into the spec" section, live demo of one issue (or a recording), the eval log with the P1 to P10 table. Ask: (1) is Advanced (runner verification + `Flagged`) worth more than more product tasks? (2) is the eval-log structure what they want? (3) may a report draft be sent for feedback on 16 Dec? Then write issues F4, F5, F7 as `Ideas` |
| **Thu 10 Dec** | F7: runner robustness | One factory task from the eval findings: `POST /jobs` answers 409 while a finished job is unacked, and the runner merges `origin/main` into `issue-N` before each attempt. Optional: start the runner at login (`launchd`) |
| **Fri 11 Dec** | F4: Advanced | Runner verification: a real diff is present, the runner runs pytest itself, changes in existing tests or `.github/` get `Flagged` |
| **Sat 12 Dec** | F5: metrics | `metrics.py` builds the evaluation table from the issues and the runner's job log. Buffer for anything that broke. A new spare Idea (P11) for the live demo, refined but not built |
| **Sun 13 Dec** | Freeze | **Feature freeze at 18:00.** After this, only bug fixes. Export every workflow again and check the repo matches n8n |
| **Mon 14 Dec** | Report part 1 | Run `metrics.py`, produce the evaluation table. Architecture & model choice (1 p), spec template & AI step (1 p), implementation (1 p) |
| **Tue 15 Dec** | Report part 2 | Evaluation (1.5 p), safety & permissions, reflection & future work (0.5 p). Full draft ≤ 5 pages by evening |
| **Wed 16 Dec: supervision** | Feedback | Show or send the draft to the supervisor; collect feedback |
| **Thu 17 Dec** | Polish | Apply the feedback. Final PDF, README with screenshots of the board and a PR, a 3-minute demo video (oral exam fallback). Check the repo is public and has no secrets (`git log -p \| grep -i token`). **Hand-in-ready by evening** |
| **Fri 18 Dec: hand-in** | Hand in | Submit report PDF + repo link on WISEflow, tag the repo `hand-in`. No changes to the factory |

Oral exam prep (January, before 11 to 14 Jan): a 10-minute script. 2 min architecture diagram, 2 min spec template + prompt, 4 min live: write an Idea, show the spec, approve, watch it build, open the PR, merge; 2 min evaluation numbers and safety. Keep one small spare Idea (P11, written on 12 Dec; P10 was built on 8 Dec) ready for the live demo, and a backup recording. Demo data: Jacob's own Toyota Aygo (2015, petrol) and Tesla Model Y (2025, el), so every number on screen is one he can explain.

---

## 10. Risks and fallbacks

| # | Risk | Likelihood / cost | Prevention | Fallback |
|---|------|-------------------|-----------|----------|
| 1 | n8n workflow logic double-processes or skips issues (comment detection, label races) | High, eats a day | One issue per run, labels changed first, comment markers, `00-set-state` used everywhere, polling interval longer than a run | Move the label by hand and log it in `eval-log.md` as an intervention. That is honest evaluation data, not a failure of the project |
| 2 | Headless Claude Code hangs on a permission prompt or flags differ from the plan | Medium | Test `claude -p` with the full flag set on day 1 in the work clone; `--max-turns`; the 30-min kill | Switch the agent command to Codex (`codex exec --full-auto`) if you have it, or run that task in Basic A mode by hand |
| 3 | Subscription usage limit hit in the middle of the task runs (Opus uses it fastest, and you also build with Opus interactively) | High: the Pro plan has the tightest usage limits | Check the Usage tab (`/status` in claude) before starting factory runs; near the limit, use `--model sonnet` as fallback and log it. S/M tasks only; runner tests use the fake agent; don't run tasks back-to-back on 8 to 12 Dec in one usage window; do interactive building and factory runs at different times of day | Switch the runner to `--model sonnet` for the rest of that window and log it; the stuck path handles a rate-limited run (good evaluation data) |
| 4 | Local AI step is slow or returns broken JSON | Medium | `format` schema, `think:false`, temperature 0.2, validate + one retry | `qwen2.5:7b`; if quality is the problem rather than format, accept that you fix specs more often and report it |
| 5 | Networking and tokens: n8n can't reach the runner/Ollama, push rejected, token scopes wrong | Medium on day 1, low after | Test both URLs from inside n8n on day 1; fine-grained tokens scoped to the one repo with the exact permissions in section 6 | Bind services to `0.0.0.0` (keep the runner token check); run the push by hand once to see the real error |
| (6) | The report gets squeezed | Medium: 4 days plus supervisor feedback with an 18 Dec hand-in | Eval log filled after every task; report written 14 to 15 Dec; feature freeze 13 Dec 18:00 | Cut Advanced and extra tasks, never cut evaluation |

---

## 11. Safety and permissions

Principle: **the agent proposes, the human disposes.** Every path into `main` goes through a PR you review, and every step that changes scope is yours.

| Action | Agent | n8n / runner | Jacob |
|--------|-------|-------------|-------|
| Read/edit files in the work clone | ✅ | — | ✅ |
| Run pytest | ✅ | ✅ (runner, F4) | ✅ |
| `git add` / `commit` on `issue-N` | ✅ | — | ✅ |
| Push a branch | ❌ (denied tool) | ✅ runner only, only `issue-N` | ✅ |
| Open a PR | ❌ in Basic B (Basic A: yes, you're watching) | ✅ n8n | ✅ |
| Merge to `main` | ❌ | ❌ | ✅ only |
| Set `Approved` | ❌ | ❌ (except returning a task you just answered) | ✅ only |
| Change `.github/`, existing tests | ❌ by spec constraint; F4 flags it | flags with `Flagged` | ✅ decides |
| Change n8n workflows | ✅ only the JSON in a PR | ❌ never auto-imports | ✅ imports by hand after review |
| Install packages, network access (web fetch/search) | ❌ | — | ✅ |
| Hold a GitHub token | ❌ (stripped from env) | n8n: issues/PRs; runner: contents | ✅ |
| Process issues/comments from other GitHub users | ❌ | ❌ (author allowlist) | ✅ |
| Use MCP servers | ❌ starts with none (`--strict-mcp-config`), so only the allowlisted tools | — | ✅ |
| Send the GitHub credential to other hosts | — | ❌ n8n credential "GitHub smedjen" only allowed for `api.github.com` | — |

Limits to state openly in the report:
- In Basic B the agent runs as your macOS user. Tool allowlists stop accidents, not a determined or prompt-injected agent. Real isolation is the Advanced container on a closed network (only the model API reachable, only the runner holds the token). Built 9 Dec (see section 6); what remains is that the agent can still send what it reads in the work copy to the model API, which is the one host it needs.
- `acceptEdits` plus an allowlist means no interactive approval during a run. That is acceptable because the blast radius is a throwaway work clone and a branch you must still merge.
- The public repo is an injection surface; the author allowlist is the control.
- n8n-mcp holds a full-access n8n API key and is only available in Jacob's interactive sessions (local scope in `~/.claude.json`, not in the repo). Factory agent runs use `--strict-mcp-config`, so the agent gets neither n8n-mcp nor Jacob's other connected MCP servers (Gmail, Drive, Calendar).
- Demo safety: run the demo on a fresh issue with a small spec, with the runner timeout at 30 min and the fallback recording ready.

---

## 12. Report skeleton (5 pages)

1. Architecture and choice of agent and model (1 p): diagram, the four parts, polling + `host.docker.internal`, model tables from section 3 condensed, cost and limits with your measured numbers.
2. Specification template and AI step (1 p): template, field rationale (short), prompt design choices (rules 1 to 7 and why), one example input/output, prompt v1 → v2 change.
3. Implementation (1 p): workflows table, runner flow, comment markers, labels-as-lock, dependency gate.
4. Evaluation (1.5 p): table from `metrics.py` + eval log (tasks, first-try merges, spec revisions, questions, stuck, minutes, cost); 2 to 3 concrete stories (one question, one stuck, one send-back); where you stepped in and why.
5. Safety, reflection and future work (0.5 p): permissions table condensed, Basic B isolation limit, what you'd do next (container, Neo4j memory of rejected specs, AI review by qwen3).

---

## 13. Product change: Carcost → MyBudget (9 Dec)

**Decision (Jacob, 9 Dec).** The factory keeps everything it has: issues, labels, board, workflows 00 to 04, the Ollama refine step, the runner, Claude Code, the PR flow and human approval. Only the product changes. Carcost (Python CLI) is replaced by **MyBudget**, a small personal budget tool in JavaScript, the language Jacob wants to work in and learn. A backup of the repo was taken before the change; Carcost also stays in the git history.

### MyBudget

| Topic | Decision |
|-------|----------|
| Stack | HTML, CSS, vanilla JavaScript, LocalStorage, Chart.js. No backend, database, login or external APIs |
| Layout | Classic web app with a sidebar on the left: Dashboard, Indtægter, Udgifter, Kategorier. The dashboard shows the selected month |
| Folder | `mybudget/` in the repo root (`index.html`, `css/`, `js/`, `tests/`, `vendor/`) |
| Tests | Node's built-in runner: `node --test 'mybudget/tests/**/*.test.js'`. No Vitest, Jest or other test dependencies; no npm dependencies at all |
| Testable logic | Budget logic in ES modules that do not touch `document` or `localStorage` directly (storage passed in). Acceptance criteria are a `node:test` test, or a manual browser check where a test cannot reach (layout, chart) |
| Chart.js | Local copy in `mybudget/vendor/`, added by Jacob when the chart feature is built. The agent has no network access |

MVP, built one small issue at a time: (1) create and manage a monthly budget, (2) register income, (3) register expenses, (4) organise expenses in categories, (5) show the month's total income and expenses, (6) calculate the remaining budget, (7) chart of expenses per category with Chart.js, (8) save data locally with LocalStorage.

### Where the factory assumed Carcost

| Place | Assumption | Change |
|-------|------------|--------|
| `factory/runner/verify.py` | verify command ran pytest on `carcost/tests` | runs `node --test` on MyBudget, then the runner's pytest suite (PR 1) |
| `factory/runner/agent.py` | the agent may only run pytest | also `node --test` (PR 1) |
| `.github/workflows/ci.yml` | one product job for carcost | `mybudget` job with Node 24; carcost job until removal (PR 1) |
| `factory/prompts/refine-system.md` | PRODUCT TASK = carcost, every AC a pytest test | MyBudget section, AC = `node:test` test or manual browser check (PR 2) |
| Workflow 01 `Config` and `Render spec` | product constraints and test command for Python; test folder found from the word `pytest`, bare test files `test_*.py` | JS constraints and `node --test`; folder from the command's path; `*.test.js`; manual checks (PR 2, n8n diff reviewed by Jacob first) |
| `CLAUDE.md`, `README.md` | product = carcost | MyBudget (PR 1) |

The refine prompt is read from `main` at runtime while Config and Render spec live in n8n, so the two change together in PR 2. The factory side (runner, its pytest tests, scripts) stays Python.

### Order

1. **PR 1, factory adapted:** runner verify + allowed tools, CI job, `mybudget/` skeleton (no features), docs. `carcost/` stays.
2. **PR 2, refine step:** `refine-system.md`, `agent-task.md` (manual checks), workflow 01 Config + Render spec. Jacob reviews the n8n diff before it is applied in n8n; then exported to the repo.
3. **PR 3, remove Carcost:** delete `carcost/`, the carcost CI job and `carcost/tests` in `TEST_DIRS`.
4. **Check:** runner tests and CI green; `start_runner.sh --fake` end to end; one small issue through 01 (spec `kind=product`, node test command, no "mixed locations" question); then the first real MyBudget issue from `Ideas` to `Done`. Set `only_issues` in 01 and 02 to the MyBudget issues.

### Evaluation

The eval log keeps every Carcost and factory entry as it is. MyBudget gets its own section and its own table, so the numbers are not mixed. `factory/runner/state/` (`jobs.json`, `runs.jsonl`) and `.factory/` are kept unchanged; MyBudget issues get new numbers, and the MyBudget table is built with `metrics.py --only <MyBudget issue numbers>`, so old Carcost runs are not counted.
