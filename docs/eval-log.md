# Evaluation log

Fill in one row after every task, before starting the next one (PLAN.md section 9).

- **type**: factory / product
- **mode**: A (manual start) / B (runner)
- **interventions**: what you did by hand and why
- **result**: merged first try / merged after send-back / stuck / dropped
- **model**: Opus 5.5 / Sonnet fallback
- **cost**: API-equivalent `total_cost_usd` from `--output-format json`; in Basic A the session's `totalCostUSD` from the Claude Code transcript
- **agent minutes / turns**: first to last transcript entry / model calls in the agent session

| Issue | Type | Mode | Spec revisions | Questions at refinement | Questions at build | Interventions | Result | Model | Agent minutes | Turns | Cost (USD) | Notes |
|-------|------|------|----------------|-------------------------|--------------------|---------------|--------|-------|---------------|-------|------------|-------|
| #21 P1 Car data model | product | A | 2 | rev 1: 3 (2 real, 1 caused by bare test paths); rev 2: 0 | 0 | review comment on rev 1 (written by Claude, answers the model's questions + design); Approved label set 2 days after "approved" was said | merged first try (PR #35) | Opus 5.5 | 0.9 | 6 | 0.45 | first task through the whole Basic A loop; details below |
| #1 Runner job API with a fake agent | factory | A | 3 | 0 (rev 1 to 3) | 0 | review comments on rev 1 and rev 2 (written by Claude); `httpx` installed by hand and a CI `runner` job added before the run (the agent may not install packages or touch `.github/`) | merged first try (PR #38) | Opus 5.5 | 1.8 | 9 | 0.73 | 21 tests; details below |
| #2 Runner: start Claude Code headless | factory | A | 3 | 0 (rev 1 to 3) | 0 | review comments on rev 1 and rev 2, plus a follow-up from the review of #1 (store spec and answers); after merge: `python3 -m pytest` added to the allowlist by hand (PR #40) | merged first try (PR #39) | Opus 5.5 | 2.8 | 13 | 0.99 | 33 tests; the allowlist gap came from PLAN.md, not the agent |
| #3 Runner: git work clone and push | factory | A | 3 | 0 (rev 1 to 3) | 0 | review comments on rev 1 and rev 2; after merge: guard against a non-empty `WORK_DIR` without `.git` added by hand (PR #42) | merged first try (PR #41) | Opus 5.5 | 2.5 | 13 | 0.92 | 45 tests; the agent's own design had the unsafe edge case |
| #46 Runner smoke test | factory (test) | B, fake agent | 1 (hand-written by Claude) | – | 0 | attempt 1 stuck: runner token had no write access (push 403), Jacob fixed the token; attempt 2 run by hand step by step | test passed on attempt 2; PR #47 closed, issue closed as not planned | fake agent | 0.1 | – | 0 | proved 02 auto, runner, push, 03 PR path and the stuck path; details below |
| #22 P2 CLI: add-car, list, show | product | B | 3 | 0 (rev 1 to 3) | 0 | two review comments (rev 1: file, formats, errors, units, tests; rev 2: two wrong criteria) | merged first try (PR #48) | Opus 5.5 | 0.9 | 8 | 0.45 | first real task through Basic B |
| #23 P3 Driving log: km per month | product | B | 3 | 0 (rev 1 to 3) | 0 | rev 1 missed the task (followed a side note on the issue); full design comment, then an exact criteria table; one clarification posted after Approved | merged first try (PR #49) | Opus 5.5 | 1.4 | 12 | 0.60 | Approved → Done in 6 minutes |
| #24 P4 Fuel and charging entries: real consumption | product | B | 2 | rev 1: 2 (both real: storage, missing data); rev 2: 0 | 0 | review comment on rev 1 with design + exact criteria table, clarification on rev 2 (requirements 1 to 4 were rev 1 leftovers); attempt 1 timed out **on purpose** (`AGENT_TIMEOUT_S=60`); Approved set again on a `Building` issue → attempt 3; merge conflict with #25 resolved by Claude (PR #55) | merged after conflict fix (PR #55) | Opus 5.5 | 1.0 + 3.0 + 0.4 | 9 + 13 + 8 | 0.42 + 0.63 + 0.32 = 1.37 | stuck path proven; attempt 2 did the work, attempt 3 found it committed; details below |
| #25 P5 Fixed costs per month | product | B | 2 | 0 (rev 1 and 2) | 1 (billing period, a real gap) | review comment on rev 1 (design); answer to the agent's question (written by Claude) | merged first try (PR #52) | Opus 5.5 | 0.5 + 1.6 | 6 + 17 | 0.33 + 0.64 = 0.97 | question path proven; rev 2 was cut off mid-sentence twice; details below |
| #26 P6 Depreciation | product | B | 2 | rev 1: 2 (both real: where the rate lives, rates over 100 %); rev 2: 0 | 0 | review comment on rev 1 (design, formula, CLI, exact criteria table; one design choice by Jacob); approved by **dragging the card** on the board | merged first try (PR #58) | Opus 5.5 | 1.3 | 16 | 0.60 | first real drag to `Approved`; rev 2 thinner than the review, the agent built from the review; details below |
| #27 P7 Total cost per km and per month | product | B | 2 | 0 (rev 1 and 2) | 0 | review comment on rev 1 (design, missing-data rules, CLI, exact criteria; two design choices by Jacob); approved by dragging the card | merged first try (PR #60) | Opus 5.5 | 1.2 | 16 | 0.63 | first PR with the structured summary; details below |
| #28 P8 Compare two cars and break-even | product | B | 3 | 0 (rev 1 to 3) | 0 | design review on rev 1 (model, formula, output, test data, 7 criteria); short correction on rev 2 with a copy-ready criteria table; runner restarted by hand after the Mac rebooted | merged first try (PR #62) | Opus 5.5 | 1.4 | 16 | 0.63 | rev 2 repeated one criterion five times; "runner offline" path seen for real; details below |
| #29 P9 Year forecast | product | B | 2 | 0 (rev 1 and 2) | 0 | review comment on rev 1 with a "Copy into the spec" section (requirements + criteria in the spec's format) and a "Details" section; two design choices by Jacob | merged first try (PR #64) | Opus 5.5 | 1.3 | 16 | 0.65 | rev 2 copied the review section word for word; details below |
| #30 P10 Export report as Markdown | product | B | 2 | 0 (rev 1 and 2) | 0 | review comment on rev 1 (copy section + details with the exact Markdown); three small choices made by Claude without asking | merged first try (PR #66) | Opus 5.5 | 1.5 | 17 | 0.69 | both report files byte for byte equal to the review; P1 to P10 done; details below |
| #68 F7 Runner: never lose a result, start from fresh main | factory | B | 2 | 0 (rev 1 and 2) | 1 (a real fault in the review's AC6) | review comment on rev 1 (copy section + details); answer to the agent's question (written by Claude); runner restarted by hand after merge | merged after a question (PR #74) | Opus 5.5 | 1.7 + 0.8 | 20 + 11 | 0.69 + 0.38 = 1.07 | first factory task in Basic B; the factory fixed two of its own eval findings; details below |
| #69 F4 Runner verifies the agent's work (Flagged) | factory | B | 2 | rev 1: 2 (both real: branch name, test command); rev 2: 0 | 0 | review comment on rev 1 (copy section + details); Jacob split the task (workflow 03 became #72); 03 run by hand about 15 minutes after the agent finished | merged first try (PR #76) | Opus 5.5 | 2.4 | 29 | 0.88 | the runner now runs its own tests after a `done`; details below |
| #70 F5 metrics.py: the evaluation table | factory | B | 2 | rev 1: 2 (both real: fixture folder, file formats); rev 2: 0 | 0 | review comment on rev 1 (copy section + details; a data gap and a path outside the constraint fixed); runner restarted before `main` was pulled, so #69's check did not run on this task | merged first try (PR #77) | Opus 5.5 | 1.8 | 20 | 0.66 | first table from real data; adds the run log `state/runs.jsonl`; details below |
| #72 03 shows the runner's check and sets Flagged | factory (workflow) | B | 2 | 0 (rev 1 and 2) | 0 | review comment on rev 1 (explicit exception to the factory constraint, Prepare tested with `node`); 04 first run before the merge; 03 imported into n8n by Claude after merge | merged first try (PR #79) | Opus 5.5 | 2.2 | 19 | 0.89 | first workflow change by the factory; first task the runner verified itself; details below |

## Baseline measurements (3 Dec)

A trivial headless run, `claude -p "say hi" --output-format json` (Claude Code 2.1.318, Opus 5.5, Pro plan). It shows the fixed overhead of every agent run before the model does any work.

| Run | CLAUDE.md loaded | Cost (USD, API-equivalent) | Input tokens before the model writes anything |
|-----|------------------|----------------------------|-----------------------------------------------|
| Outside the repo | no | ≈ 0.13 | ≈ 25k (system prompt + tool definitions) |
| Inside the repo | yes | ≈ 0.17 | ≈ 30k (+ ≈ 5k for CLAUDE.md) |

Takeaway: every run pays about 25 to 30k tokens of overhead, and CLAUDE.md alone adds about 5k per run, so keep it short.

## AI step: prompt v1 → v2 (3 Dec)

Model `qwen3:14b` via Ollama, `think: false`, `temperature: 0.2`, JSON schema in `format`. Every v1 run returned valid JSON on attempt 1 (29 to 44 s per spec, including a local test run).

**v1, live in n8n on #1 to #3 (factory tasks).** Problems found when reading the specs:

| Problem | #1 | #2 | #3 |
|---------|----|----|----|
| "Do not modify anything under factory/" on a factory task (agent would be blocked) | yes | yes | yes |
| Invented details that contradict PLAN.md (201 instead of 202, `main.py`, `state.json`, token from repo-root `.env`) | yes | – | yes |
| Uncheckable criteria ("30 minutes pass", "no errors are logged") | – | yes | yes |
| Test plan without a test command | yes | – | – |
| Questions asked despite real gaps | 0 | 0 | 0 |

Intervention: review comments on #1 to #3 (written by Claude on Jacob's behalf), which sends them back to `Refining` (branch C).

**v2 changes** (`factory/prompts/refine-system.md`): separate PRODUCT and FACTORY sections, each with its own repo context, word-for-word constraints and test command; rules to ask instead of inventing status codes, files and formats; checks must be `path::test` with AC1..ACn and no time spans or log messages; test plan must end with the command.

**v2, local harness on the same input** (no comments):

| Task | Constraints right | Layout from context | AC ids + test command | Questions |
|------|-------------------|---------------------|-----------------------|-----------|
| #1 (factory) | yes | yes (202, `state/`) | yes | 0 (defensible: the context answers most gaps) |
| a product task | 2 of 3 (missing "Do not change existing tests") | – | yes | 2 (file format, data types) |

Still open after v2: the model sometimes drops one required constraint and copies constraints into requirements. A deterministic fix would be for n8n to append the standard constraints itself instead of trusting the model.

**v1 rev 2 after review comments (live, #1 to #3).** The model applied about two thirds of the feedback, often copying sentences word for word, and dropped exactly the safety details:

| Issue | Applied | Dropped |
|-------|---------|---------|
| #1 | `app.py`, `state/jobs.json`, 202, all endpoints, constraint, test command | `X-Factory-Token` / 401, `jobs.py` / `config.py`, fake agent behaviour |
| #2 | constraints, `AGENT_TIMEOUT_S` in AC2, fake agent in test plan | stripping tokens from the agent's env, killpg / SIGKILL, missing result → stuck, `--strict-mcp-config`, test command |
| #3 | `WORK_DIR`, push only with new commits, token only in push URL, bare repo tests | push on `question`, recreate `.factory/`, test command |

The v1 spec for a product task had the same pattern: missing "Python standard library only", no questions despite an unspecified file format, no module name, no test command.

Conclusion: safety rules cannot depend on the model. Constraints, AC ids and the test command are now set deterministically in n8n (Render spec, PR "01 Refine: guard rails set by n8n"). Security details such as token handling must be checked by Jacob at approval and later by tests/runner verification, not trusted to the spec.

**v2 + guard rails on four product tasks (live, rev 1).** Constraints, AC ids and test command correct on all four (set by n8n). Dependencies correct. Two concrete questions per spec (v1: zero). Still wrong: invented CLI arguments, scope creep into later issues, and one domain arithmetic error. Jacob answered the product questions; Claude posted the answers as review comments.

**v2 rev 2 after review comments (live, five product tasks).** Share of review points applied:

| Task | Applied | Result |
|------|---------|--------|
| 1 | ≈ 90 % (CLI arguments, error handling, scope) | approvable |
| 2 | ≈ 80 % (scope, output columns, edge case) | approvable |
| 3 | ≈ 80 %, but dropped a dependency (regression) | one more comment |
| 4 | ≈ 50 % (fixed the arithmetic, more cases) but lost the core definition, module and CLI command | not approvable |
| 5 | ≈ 15 % (only the error types); ignored module, data structures and fields | not approvable |

Compared with v1 rev 2 (≈ 65 % on #1 to #3), v2 applies behavioural feedback better, but both versions drop design instructions (modules, data structures, invariants) and keep their own earlier structure. All 16 model calls on 3 Dec returned valid JSON on attempt 1 (28 to 47 s), so the retry path is still untested live.

The product tasks in this section came from a first product case that was replaced on 3 Dec; the measurements are about the factory and still hold.

Design consequence for workflow 02: the spec cannot be the only channel to the agent. 02 should pass the spec **and all of Jacob's comments on the issue** verbatim, so review notes reach the agent even when the model drops them.

## First carcost spec: #21 P1 (3 Dec)

**Live, rev 1 (prompt v2, guard rails).** Dependencies, size, standard constraints and test command were right. Three faults:

| Fault | Cause | Fix |
|-------|-------|-----|
| Invented `--save` / `--load` CLI options; the CLI belongs to #22 | scope creep into another issue (seen before) | prompt rule 1: build only what this task asks, nothing that belongs to another issue |
| Tests added to the existing `test_smoke.py` | prompt only named `test_smoke.py` as today's test file | prompt: new tests go in a new file per module, never in `test_smoke.py` |
| Checks written as `test_smoke.py::…` without a folder, so Render could not tell the kind and added a needless "product or factory?" question | prompt said `path::test_name` without an example | prompt rule 3 with full-path examples; Render completes a bare test file with the test folder (product by default) and notes it in the footer; the question is now only asked for mixed locations or non-test checks |

Also: requirements were empty and the real requirements sat under constraints (new rule: requirements say what to build, constraints only what must not be done). Jacob's review comment (written by Claude) answered the model's own two questions (file format, error handling) and asked for a module design.

**Local harness after the fix** (same issue, nothing posted):

| Input | CLI invented | Check paths | Requirements | Notes |
|-------|--------------|-------------|--------------|-------|
| fresh, no earlier spec | no | full, new `test_model.py` | 4, filled | still no question about error handling |
| earlier rev 1 spec, no review (×2) | yes | full, new `test_model.py` | as rev 1 | the model copies its own earlier spec; only review comments change it |
| earlier spec + review comment | no | full | all 7 review points applied | two errors: "file does not exist → `OSError`" on save (review said missing *directory*), and AC1 and AC5 use the same test |

Conclusion: deterministic path completion removes a class of noise, and the prompt fixes work on a fresh spec. They do not undo a bad earlier spec; review comments still do that, and Jacob must still read rev 2 for meaning, not just structure.

**Live rev 2 on #21 (prompt v2.1, after the review comment).** About 80 % of the review applied: no CLI, the module design (`model.py`, `Car`, `load_cars` / `save_cars`), file format, keeping other top-level keys, every error case as its own criterion (AC3 to AC8), `OSError` only for a missing directory, full test paths in a new `test_model.py`, and requirements separated from constraints. Dropped: the units (whole kroner, km/l, kWh/100km) and the Aygo / Model Y test data. The harness error ("file does not exist → `OSError`") did not occur live. Jacob approved rev 2 as it is, because workflow 02 / `manual_start.sh` now give the agent the spec **plus all of Jacob's comments**, so the units still reach it (decided 4 Dec).

## First task through Basic A: #21 P1 (6 Dec)

Timeline from the issue's label events (UTC):

| Step | Time | By |
|------|------|----|
| Ideas → Refining → Ready for approval (rev 1) | 3 Dec 17:35 → 17:40 | 01 |
| review comment → Refining → Ready for approval (rev 2) | 17:41 → 17:49 | Claude's comment, 01 |
| Approved | 6 Dec 18:08 | Jacob |
| Building + start comment | 18:22 | 02 |
| agent session (`manual_start.sh 21`) | 18:24 → 18:25 (53 s) | Claude Code |
| PR #35 opened, Your QA | 18:31 | script after Jacob's "y", then 04 |
| review comment, merge, issue closed | 18:43 | Jacob |
| Done | 18:44 | 04 |

From Approved to Done took 36 minutes; the agent worked for under one minute of it. The rest was waiting for a human: starting 02 by hand, answering the script's push prompt (it waited about 6 minutes because the question was easy to miss; it now has a banner), and reviewing. Basic B removes the first two.

Result: all 7 requirements and AC1 to AC8 met, test names exactly as in the spec, 23 tests pass locally and in CI. The units and the Aygo / Model Y test data, which the model dropped from rev 2, reached the agent through Jacob's review comment and are in the code. This confirms the 4 Dec decision to give the agent the spec **plus all of Jacob's comments**. One design point (a file without a `"cars"` key raises `ValueError`) was moved to #23 as a comment instead of a send-back.

Factory findings:

| Finding | Effect | Action |
|---------|--------|--------|
| `python` is not on the agent's PATH, only `python3` | the first test run failed; the agent switched to `python3` by itself | agent prompt: use `python3` if `python` is missing |
| the interactive session ran in Jacob's default permission mode (`auto`), so he was not asked to approve tool use | fine in Basic A (he watches), but the script's text promised approvals | script text says what really happens; Basic B uses the runner's explicit tool allowlist |
| `--strict-mcp-config` kept n8n-mcp and the claude.ai connectors out, but a plugin tool (`easel`) and the IDE tools were still available | not used by the agent | note for Basic B and the safety section |
| the script's "Push and open a PR?" question is easy to miss after the session closes | PR opened about 6 minutes late | a banner before the question now; Basic B opens the PR from n8n |

## Rev 3 of the runner tasks #1 to #3 (6 Dec, prompt v2.1)

The v1 rev 2 specs had dropped the safety details. Claude wrote one review comment per issue that listed exactly what rev 3 must contain, then 01 ran four times (C moved all three to Refining, then one spec per run, 74 to 83 s each).

| Issue | Acceptance criteria | Requirements | Still missing in the spec (but in the comment, so the agent gets it) |
|-------|---------------------|--------------|------------------------------------------------------------------------|
| #1 | all 7 asked-for criteria added (10 in total; 401, restart → stuck, unacked + ack, 404) | copied unchanged from rev 2 | token rule, file split, request body with `answers`, fake agent env vars |
| #2 | all asked-for criteria added (rendered prompt, no secrets in env, missing result → stuck, real command, JSON parsing) | copied unchanged from rev 2 | `start_new_session`, killpg SIGTERM → 10 s → SIGKILL |
| #3 | all asked-for criteria added (existing branch kept, no push without commits, token scrubbed, empty `.factory/`) | rewritten from the comment | push on `question` is in the requirements but has no criterion |

Pattern: an explicit, numbered review comment gets almost everything into the acceptance criteria, which is what the agent tests against. The model rewrites the requirements only sometimes (1 of 3) and keeps its old text otherwise. Since 4 Dec the agent gets all of Jacob's comments, so the missing details still reach it. kind=factory and the factory constraints were right on all three (set by n8n).

Preparation found while reviewing: `httpx` (needed by FastAPI's TestClient) was not installed and the agent may not install packages, so it was installed by hand. CI had no runner job and the agent may not touch `.github/`, so a `runner` job was added that skips until `factory/runner/requirements.txt` exists. 02's `only_issues` was still `21`.

## The runner tasks #1 to #3 through Basic A (6 Dec)

Timeline from the label events (UTC). All three were approved at 19:10 to 19:11; 02 started them one at a time because of `depends=`.

| Issue | Building | Agent session | PR opened, Your QA | Merged | Done | Approved → Done |
|-------|----------|---------------|--------------------|--------|------|-----------------|
| #1 | 19:12 | 19:13 → 19:15 (1.8 min) | 19:17, 19:18 | 19:28 | 19:29 | 19 min |
| #2 | 19:30 (after #1 closed) | 19:31 → 19:34 (2.8 min) | 19:34, 19:36 | 19:37 | 19:37 | 26 min (7 min from Building) |
| #3 | 19:40 (after #2 closed) | 19:42 → 19:44 (2.5 min) | 19:44, 19:48 | 19:49 | 19:52 | 41 min (12 min from Building) |

Three factory tasks in 40 minutes, 7.1 agent minutes and 2.65 USD in total, each merged on the first try with no questions at build. 02 picked the right task every time: #2 and #3 stayed in `Approved` until their dependency was closed. Review went from 11 minutes (#1) to 3 to 5 minutes, because each review compared the code with a spec and comment Jacob already knew.

**What reached the code.** Every detail from the numbered review comments is in the code, including the ones the model dropped from the specs (token check with `hmac.compare_digest`, `start_new_session` + killpg SIGTERM → SIGKILL, all four secrets stripped, the token never in git config). This confirms again that the agent must get the spec **plus all of Jacob's comments**. A follow-up written on #2 after the review of #1 (store spec and answers) was also picked up.

**What review found that the spec did not cover.**

| Finding | Source | Fix |
|---------|--------|-----|
| The headless allowlist had `python -m pytest` but the Mac only has `python3`, so a real run could not have run its tests | PLAN.md section 6; the agent copied it exactly as the spec asked | PR #40 by hand: `python3 -m pytest` added to the allowlist and PLAN.md |
| `WORK_DIR` pointing at an existing folder (for example `~`) would get `git init`, `checkout --force` and `clean -fdx`, deleting untracked files | the agent's own design; no criterion asked about it | PR #42 by hand: refuse a non-empty folder without `.git`, two new tests |
| The token is visible in `ps` while a fetch or push runs | the agent's design | accepted on a single-user Mac; `GIT_ASKPASS` if needed later |

Pattern: the agent builds exactly what the spec and comments say, with good tests for every criterion, and adds reasonable extras (redacting the URL-encoded token, keeping `question` without commits as a question). It does not look for dangers nobody asked about, and it does not question a wrong instruction in PLAN.md. Both of these were found only by reading the code. That argues for keeping human review and, for Advanced, a runner verification step with fixed safety checks.

**Cost.** Turns and cost grow with the size of the task (6 → 9 → 13 turns, 0.45 → 0.73 → 0.99 USD). Most tokens are cache reads (0.27M for #21, 0.47M to 0.85M for #1 to #3): every turn re-reads the growing context, so a task with twice the turns costs about twice as much.

**Rule check.** The agent sessions never read `factory/runner/.env` (only `.env.example`), never pushed, and changed only `factory/runner/`. In #2 it changed `tests/conftest.py` to add a fixture that keeps every test away from the real Claude. That bends the "do not modify existing tests" rule, but the PR said so and the change makes the tests safer, so it was accepted.

## Basic B: runner, workflow 03 and 02 auto mode (6 Dec)

Built interactively the same evening: `start_runner.sh` and the fake agent's commit mode (PR #44), workflow 03 and 02's auto branch (PR #45). 02 posts the job **before** it sets `Building`, so a busy or offline runner changes nothing and posts nothing (a deviation from PLAN.md, which reverted to `Approved` with a comment).

**Smoke test on #46 with the fake agent.**

| Attempt | Path | Result |
|---------|------|--------|
| 1 | 02 → runner → fake agent commit → push | push 403: the runner token had read access only. 03 posted the stuck comment, acked, `Stuck`. The token never appeared in the message. |
| 2 | after Jacob fixed the token | push → 03 opened PR #47 (by Jacob's account, so 04 counts it) → `Your QA` |

Found and fixed from the test: the watchdog in 03 set `Your QA` a second time, because GitHub's issue list still showed #46 as `Building` right after 03 changed it (now it skips issues handled in the same run). A failed push also dropped the agent's summary, turns and cost from the job (now kept).

**First real tasks through Basic B.** Timeline (UTC):

| Issue | Approved | Building (02) | Agent | Your QA (03) | Merged | Done (04) | Approved → Done |
|-------|----------|---------------|-------|--------------|--------|-----------|-----------------|
| #22 | 21:57 | 22:15 | 22:15:01 → 22:15:56 | 22:20 | 22:23 | 22:25 | 28 min |
| #23 | 22:31 | 22:32 | 22:32:44 → 22:34:06 | 22:34 | 22:37 | 22:37 | 6 min |

#22's 28 minutes were mostly the first start of the real runner and waiting to run 03 by hand. #23 shows the loop without those waits: 6 minutes from Approved to Done, of which the agent worked 1.4. In Basic A, the same step took 19 to 41 minutes (#1 to #3, #21), because every task needed `manual_start.sh`, a session to close and a push prompt.

**Specs.** The model did not ask a single question in six revisions, and both tasks needed explicit review:

| Finding | Example | What helped |
|---------|---------|-------------|
| rev 1 leaves out what the agent needs to build without guessing | #22: no data file, no output format, no errors, no units | a numbered review comment with concrete decisions (the data file was Jacob's choice) |
| the model keeps its old criteria and appends the new ones | #22 rev 2 kept "MyCar" AC1 to AC3 and added AC4 to AC13; two of the new ones contradicted the code (`list` on a missing directory cannot fail) | a second short comment for exactly those two |
| a note on the issue that was meant for the agent steers the refinement | #23 rev 1 was only about a side note from the review of #21 and left out the driving log | a full design comment; the side note was dropped (Jacob's choice) |
| an exact criteria table in a comment is copied almost word for word | #23 rev 3: AC2 to AC14 exactly as in the table; only AC1's Given/Then kept the rev 1 text | a clarification posted **after** Approved: it reaches the agent but does not send the issue back to `Refining` |

All examples in the specs were checked by computing them (906 / 594 and 120 / 280 / 90 km).

**Agent results.** Both PRs were merged on the first try, with tests named exactly as in the specs (13 and 14 criteria plus two extra tests). Details the model dropped from the specs reached the code through Jacob's comments again (output formats, error style, the day rule). In its summary, the agent named the choices it made where the spec was silent (a price of 0 allowed; its own wording of the message for negative consumption).

**Safety and permissions, seen in the transcripts** (`~/.claude/projects/-Users-jacobbisgaard-smedjen-work/`):

| Observation | Meaning |
|-------------|---------|
| `(python … \|\| python3 …) \| tail` and a `python3 - <<EOF` script were denied ("requires approval") | the allowlist blocks shell operators and arbitrary Python; the agent switched to `python3 -m pytest` and the Edit tool |
| `ls && cat …` and `sed -n` were allowed without being on the allowlist | Claude Code permits read-only commands on its own; reading is not limited to the work clone by the allowlist |
| no push, no `gh`, no network calls in either run | the disallowed list and the stripped tokens were never tested by the agent, but would have stopped them |
| an empty `memory/` folder appeared for the work clone | headless runs get Claude Code's per-project memory; nothing was written |

Reading outside the work clone is the honest Basic B limitation already in PLAN.md: the agent runs as Jacob's macOS user, so the allowlist is policy, not isolation.

## Basic B: the stuck and question paths (7 Dec)

#24 and #25 were chosen to run the two failure paths on purpose (`only_issues=24,25` in 01 and 02). Agent minutes are the runner's `agent_duration_ms` where it has one (else the transcript); turns and cost come from the transcripts in `~/.claude/projects/-Users-jacobbisgaard-smedjen-work/` (turns = tool calls + 1, which matches the runner's `agent_turns` for the runs that have both).

**Timeline (UTC):**

| Issue | Attempt | Approved | Building (02) | Agent | Result (03) | Next |
|-------|---------|----------|---------------|-------|-------------|------|
| #24 | 1 | 14:42 | 14:48:07 | 14:48:08 → killed at 60 s | 14:49:33 stuck, "timeout", turns and cost unknown to the runner | Jacob sets `Approved` again |
| #25 | 1 | 14:46:52 | 14:50:35 | 14:50:35 → 14:51:02 (27 s) | 14:51:11 question → `Waiting for you` | answer 14:52:36, 01 branch D → `Approved` 14:55:20 |
| #25 | 2 | 14:55:20 | 14:58:46 | 14:58:46 → 15:00:16 (1.6 min by the runner) | 15:01:14 PR #52 → `Your QA` | merged 15:18:59, `Done` 15:19:29 |
| #24 | 2 | 15:01:54 | 15:02:23 | 15:02:23 → 15:05:22 (3.0 min), commit `8b79f00` | none: 03 ran while the agent was still working | (result lost, see below) |
| #24 | 3 | 15:22:34 | 15:22:53 | 15:22:53 → 15:23:16 (23 s), found the work committed | 15:43:20 PR #55 → `Your QA` | conflict fixed, merged 15:48:46, `Done` 15:49:27 |

**Stuck path (#24, attempt 1).** With `AGENT_TIMEOUT_S=60` the runner killed the agent after 60 s and reported `stuck` with `stuck_reason: timeout`. 03 posted the stuck comment and set `Stuck`; nothing was pushed. Turns and cost were `null`, because a killed process never prints Claude's result line; the transcript shows 0.42 USD for 8 tool calls. A retry is just `Approved` again: 02 counted the start comments and sent `attempt=2`.

**Question path (#25, attempt 1).** After 6 turns the agent stopped and asked how the bill's period should be handled (yearly, quarterly or monthly bills; options a, b, c). The gap was real: the review comment for rev 1 said "`kr` is the amount on the bill" and that the result is per month, but not what period the bill covers. Neither the model (0 questions in two revisions) nor the review saw it. The agent committed nothing. The answer (option c: a `per` field, default `year`, with the exact signature, CLI flag, output and two extra tests) was posted as a plain comment; 01's branch D moved the issue back to `Approved`, and 02 gave attempt 2 the issue text, all comments and the agent's own earlier question as `answers`. Attempt 2 implemented the answer exactly, including both extra tests.

**What the two paths cost.** #25 needed 0.97 USD for two attempts and #24 1.37 USD for three (one deliberately killed, one unnecessary), against 0.45 and 0.60 for #22 and #23 in one attempt. The question cost 0.33 USD and 4 minutes of waiting; guessing the period wrong would have cost a rejected PR.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| A later job overwrites an unacked result | The runner keeps one job per issue. 03 ran while #24 attempt 2 was still running, so its `done` was never acked; when attempt 3 was accepted, attempt 2's record (summary, turns, cost) was replaced. The commit survived on `issue-24`, so attempt 3 reported `done` in 23 s and 03 opened PR #55. | fixed by #68 (PR #74, 9 Dec): `POST /jobs` answers 409 while a finished job is unacked |
| `Approved` set on a `Building` issue starts a second attempt | Jacob set `Approved` on #24 while it was `Building` (after trying to drag the card on the new board). 02 has no check for that, because 00 only replaces the label. | mitigated: approving by dragging only works from `Ready for approval` or `Stuck` (PR #54) |
| A branch based on an old `main` conflicts | #24 attempt 2 branched from `main` at 15:02; #25 was merged at 15:19. Both added imports, parsers, handlers and `COMMANDS` entries at the same places in `cli.py`, so PR #55 could not be merged and CI did not run. Claude merged `main` into `issue-24`, kept both sides (81 tests) and pushed; no force push. | fixed by #68 (PR #74, 9 Dec): the runner merges `origin/main` into `issue-N` before each attempt |
| A spec cut off mid-sentence | #25 rev 2 ends requirement 4 and AC5's "Then" right after "plus" and an opening backtick; the rest of both sentences is missing. The model output, the schema and the Render step were not checked; the cause is not known. The agent built the right thing because the review comment had the full design. | open: check the raw model output in 01's execution next time it happens |
| The model still asks almost nothing | 2 questions in 4 revisions (both on #24 rev 1, both real). The build agent asked the one question that mattered on #25. | as in Basic A and B so far |

**Project board (built the same day).** A GitHub project with one column per state (`Status` field) mirrors the labels through the Action `project-sync.yml` (PR #53), which reads the issue's current labels, so quick label changes cannot race. Closing #25 and #24 moved both cards to `Done` within seconds. 02 now also reads the board first (PR #54): a card dragged to `Approved` whose label is still `Ready for approval` or `Stuck` gets `Approved` through 00. Tested on the real board with no drags and on simulated data; a real drag is still to be tested.

## Basic B: first drag on the board, #26 (8 Dec)

`only_issues=26,27` in 01 and 02 (PR #57). #26 is the first task approved by dragging its card on the project board instead of setting the label.

**Timeline (UTC):**

| Step | Time | By |
|------|------|----|
| rev 1 → `Ready for approval` | 7 Dec 16:16 | 01 |
| review comment on rev 1 | 7 Dec 16:23 | Claude, design choices by Jacob |
| → `Refining`, rev 2 → `Ready for approval` | 8 Dec 10:10 → 10:11 | 01 (branch C, then B) |
| card dragged to `Approved` | before 10:14:35 | Jacob, on the board |
| `Approved` label | 10:14:37 | 02 `Board drags` → 00 |
| `Building` + start comment | 10:14:43 | 02, same run, after the 3 s wait |
| agent | 10:14:43 → ≈ 10:16 (1.3 min, 16 turns, 0.60 USD) | Claude Code via the runner |
| 03, first run | 10:15:02 | nothing finished yet, nothing changed |
| 03, second run: PR #58 → `Your QA` | 10:16:02 → 10:16:04 | 03 → 00 |
| merged, `Done` | 10:17:48, 10:19:47 | Jacob, 04 |

Approved to `Done` took 5 minutes.

**Drag to `Approved` works.** One run of 02 read the board, saw the card in `Approved` with the label still `Ready for approval`, set `Approved` through 00, waited 3 s and started the task in the same run. Afterwards the Action put the card in `Building`, `Your QA` and `Done` as the labels changed.

**Running 03 early is harmless when nothing else starts.** The early run found no finished job and changed nothing; the next run picked up the result. On #24 the result was lost only because a new attempt replaced the unacked job (see the 7 Dec findings).

**Spec rev 2 was thinner than the review, and that did not matter.** rev 2 kept the test file, the test names and the corrected 3,750 kr, but Context and Requirements were copied from rev 1 (no module, storage, formula or CLI), AC5 and AC6 kept one case each of four, and AC8 and AC11 lost detail. The agent got the review comment as part of `answers` (every comment by Jacob without a marker) and built everything in it: all four cases in AC5 and AC6, rates 0 and 100 allowed, other keys kept, file unchanged on errors. 96 tests, CI green, no change asked for in review.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| The model shortens detailed criteria in a revision | AC rows with several cases keep only the first; Requirements are not rewritten from the review (also seen on #25 rev 2) | accepted: the review comment reaches the agent through `answers`, so it is the real spec; a rev 3 would likely shorten it again |
| The PR description is one block of text | 03 puts the agent's `summary` into the PR body as is, and the agent wrote one long paragraph (#58). Jacob found it hard to see what was done. | fixed in the agent prompt: the summary is now short Markdown (one line, then bullets for changes and tests) |

## Basic B: #27 and the structured PR description (8 Dec)

**Timeline (UTC):**

| Step | Time | By |
|------|------|----|
| review comment on rev 1 | 10:23 | Claude, two design choices by Jacob |
| → `Refining`, rev 2 → `Ready for approval` | 10:30 → 10:34 | 01 (branch C, then B) |
| card dragged, `Approved` | 10:46:01 | Jacob on the board, 02 → 00 |
| `Building` + start comment | 10:46:07 | 02, same run |
| agent | 10:46:07 → ≈ 10:47:20 (1.2 min, 16 turns, 0.63 USD) | Claude Code via the runner |
| PR #60 → `Your QA` | 10:47:30 | 03 |
| merged, `Done` | 10:48:57, 10:49:07 | Jacob, 04 |

`Approved` to `Done`: 3 minutes. The second real drag on the board worked like the first.

**The review was the spec again.** rev 2 kept all six criteria with the exact numbers, but four of them say "base data", "the six lines exactly as specified" or "the appropriate message", which only the review comment defines. Requirement 2 still said "energy costs (based on real consumption)", which is not the formula in the review, and the out-of-scope line "User interface for inputting data" could be read as "no CLI". The agent followed the review: the energy formula from fuel `kr`, the `total` command, the three error messages word for word, and reuse of `monthly_depreciation` and `monthly_fixed_costs`. 106 tests; a CLI smoke test with the review's base data gave 3,250.00 kr/month and 2.17 kr/km, and the data file was unchanged after `total`.

**Structured PR description.** PR #60 was the first PR after the prompt change in PR #59: one sentence, a **Changes** list with one bullet per file and a **Tests** list. No change in turns or cost compared with #26 (16 turns each).

**Carcost core done.** #22 to #27 built the chain add-car → driving log → real consumption → fixed costs → depreciation → total cost. All six went through Basic B; five merged on the first attempt, and #24 was stuck on purpose. Total agent cost for the six: 0.45 + 0.60 + 1.37 + 0.97 + 0.60 + 0.63 = 4.62 USD.

**Next:** `only_issues=28,29,30` in 01 and 02. All three depend only on #27.

## Basic B: #28, a repeating spec and the runner offline (8 Dec)

**Timeline (UTC):**

| Step | Time | By |
|------|------|----|
| rev 1 → `Ready for approval` | 10:55 | 01 |
| design review on rev 1 | 11:01 | Claude (three small choices made without asking Jacob) |
| rev 2 → `Ready for approval` | 11:04 | 01 |
| short correction on rev 2 | 11:05 | Claude |
| rev 3 → `Ready for approval` | 11:16 | 01 (needed an extra run: the second click came while the first run was still going) |
| card dragged, `Approved` | 16:09:14 | Jacob on the board, 02 → 00 |
| `Post job` → `ECONNREFUSED`, nothing else changed | 16:09 | 02 (the Mac had rebooted for an OS update; the runner was not running) |
| runner started by hand, `Building` + start comment | 16:11:51 | Jacob, 02 |
| agent (1.4 min, 16 turns, 0.63 USD) | 16:11:52 → ≈ 16:13:15 | Claude Code via the runner |
| PR #62 → `Your QA` | 16:13:18 | 03 |
| merged, `Done` | 16:14:35 | Jacob, 04 |

**rev 2 repeated itself.** After the longest review so far (a model, a formula, an output table, a test data table and 7 criteria), rev 2 kept AC1 and AC2 from rev 1 without numbers and gave AC3 to AC7 the same "identical TCOs at all km levels" text, each with a different test name from the review. Four of the five criteria contradicted their tests. Unlike #26 and #27, where rev 2 was only thinner than the review, this spec would have told the agent the opposite of the review.

**A short copy-ready correction worked.** The second comment was only a criteria table in the spec's own format (Given, When, Then, Checked by), one line per criterion, and a five-bullet list for the requirements. rev 3 copied the table word for word and, for the first time, rewrote Requirements from the review (module, formula, CLI, the three break-even lines, the errors). Lesson for reviews: give qwen3:14b short input in the exact shape the spec should have; put the long design in a separate comment that the agent reads through `answers`.

**Runner offline, seen for real.** The Mac rebooted for a macOS update, and the runner does not start by itself. 02 picked #28 and `Post job` failed with `connect ECONNREFUSED …:8787`; the "Runner offline or busy" branch changed nothing (no label, no comment, no job), so #28 stayed `Approved` and the next run of 02 started it once the runner was up. The failure was silent on GitHub, though: Jacob only saw that nothing happened.

**The build.** The agent built what rev 3 and the two reviews asked for and added a small helper `cheaper(a, b)` for the break-even line. It compares floats with `math.isclose`, because 0.7 − 0.3 is not exactly 0.4. 117 tests passed. A CLI smoke test with the review's test data gave the exact table, 24000 km/year in both orders, 22875 for 24 months, and the two "none" lines; the data file was unchanged.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| Long review → repeating revision | rev 2 copied one criterion five times | mitigated: short correction comments with a copy-ready table |
| The runner does not survive a reboot | started by hand with `start_runner.sh` | fixed 9 Dec: LaunchAgent via `install_runner_service.sh`, starts at login and restarts on exit |
| "Runner offline" is invisible on GitHub | the issue stayed `Approved` with no sign of why | open: optional status comment when the runner is unreachable for more than N runs |

## Basic B: #29, a review the model can copy (8 Dec)

**Timeline (UTC):**

| Step | Time | By |
|------|------|----|
| rev 1 → `Ready for approval` | 10:56 | 01 |
| review comment on rev 1 | 16:19 | Claude, two design choices by Jacob |
| → `Refining`, rev 2 → `Ready for approval` | 16:20 → 16:23 | 01 (branch C, then B) |
| card dragged, `Approved` | 16:26:00 | Jacob on the board, 02 → 00 |
| `Building` + start comment | 16:26:06 | 02, same run |
| agent (1.3 min, 16 turns, 0.65 USD) | 16:26:08 → ≈ 16:27:30 | Claude Code via the runner |
| PR #64 → `Your QA` | 16:28:59 | 03 |
| merged, `Done` | 19:33:36, 19:33:52 | Jacob, 04 (the first "merged" had not gone through; caught because #29 was still open) |

**A review in two parts.** After #28, the review was split into a short **Copy into the spec** section (five requirements and seven criteria in the spec's own Given / When / Then / Checked by format) and a **Details (for the agent)** section (definitions, rounding, the exact CLI output, two data sets). rev 2 copied the first section word for word, including all the numbers, and for the first time needed no further round. The details reached the agent through `answers`; the requirements and criteria point to them ("see Details").

**The build.** The agent implemented the definitions one by one: a helper that counts a pair of readings' days inside the year, `total_cost` first so its errors pass through unchanged, and rounding only of the returned values. 126 tests passed. A CLI smoke test gave the review's numbers for both data sets: 182 of 365 days, 17525 km (8500 so far), 38667.26 kr and 2.21 kr/km for half a year; 183 of **366** days and 18525 km for the leap year 2024; 39000.00 kr and 2.17 kr/km for the full year; the "no driving log in 2026" error. The data file was unchanged.

**The same pattern on #30.** The #30 review used the same two parts (exact Markdown for both reports in Details). rev 2 again copied the copy section word for word.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| A copy-ready review section gives a correct revision in one round | #29 and #30 rev 2 copied requirements and criteria exactly; #26 to #28 needed the agent to rely on the review, and #28 needed a third revision | adopted: every review now has "Copy into the spec" and "Details (for the agent)" |
| Four tasks in a row, first attempt, 16 turns each | #26 to #29 each took 1.2 to 1.4 min, 16 turns and 0.60 to 0.65 USD | the build step is stable when the spec is exact |

## Basic B: #30 and P1 to P10 done (8 Dec)

**#30 timeline (UTC):** review comment 16:31 → rev 2 19:36 (copied the review's copy section word for word) → card dragged, `Approved` 20:07:03 → `Building` 20:07:09 → agent 1.5 min, 17 turns, 0.69 USD → PR #66 20:12:50 → merged 20:17:33 → `Done` 20:17:53.

**The build.** `report.py` with the two pure functions sharing one table helper; `break_even_line` moved into `compare.py` and used by both `compare` and the report, as the spec asked. Unasked but small: the agent also pulled the loading and `total_cost` calls of `compare` and `export` into one helper in `cli.py`. The existing `compare` tests passed unchanged (138 tests). Smoke test: both report files were byte for byte equal to the Markdown in the review (`cmp`); `compare` output unchanged; an old report overwritten; the five errors (data file as output, missing directory, same car twice, unknown car, `--months 0`) each gave exit 1 with no report written and the data file unchanged.

### P1 to P10 in numbers

All ten product tasks are merged. P1 went through Basic A, P2 to P10 through Basic B.

| Issue | Spec revisions | Review rounds by Claude | Build attempts | Result | Agent minutes | Turns | Cost (USD) |
|-------|----------------|-------------------------|----------------|--------|---------------|-------|------------|
| #21 P1 | 2 | 1 | 1 | first try | 0.9 | 6 | 0.45 |
| #22 P2 | 3 | 2 | 1 | first try | 0.9 | 8 | 0.45 |
| #23 P3 | 3 | 2 (+1 clarification) | 1 | first try | 1.4 | 12 | 0.60 |
| #24 P4 | 2 | 1 (+1 clarification) | 3 (1 stuck on purpose) | after conflict fix | 4.4 | 30 | 1.37 |
| #25 P5 | 2 | 1 (+1 answer) | 2 (1 question) | first try | 2.1 | 23 | 0.97 |
| #26 P6 | 2 | 1 | 1 | first try | 1.3 | 16 | 0.60 |
| #27 P7 | 2 | 1 | 1 | first try | 1.2 | 16 | 0.63 |
| #28 P8 | 3 | 2 | 1 | first try | 1.4 | 16 | 0.63 |
| #29 P9 | 2 | 1 | 1 | first try | 1.3 | 16 | 0.65 |
| #30 P10 | 2 | 1 | 1 | first try | 1.5 | 17 | 0.69 |
| **Total** | **23** (2.3 per task) | **13** | **13** | 9 of 10 first try | **16.4** | **160** | **7.04** |

With the factory tasks #1 to #3 (2.64 USD) the agent cost so far is 9.68 USD (API-equivalent; covered by the Pro subscription).

**What the numbers say:**

- **The AI step never wrote an approvable rev 1.** 10 of 10 product specs needed at least one review comment; 3 needed two. The usual faults in rev 1 were wrong or missing numbers, no module or CLI, and criteria that cannot be checked by a command. The model asked 2 questions in 23 revisions (both real, both on #24).
- **The build step was reliable once the spec was exact.** 9 of 10 merged on the first attempt; the one exception (#24) was stuck on purpose and then hit a merge conflict caused by the factory, not the agent. No PR was sent back in review. Build questions: 1 (#25), and it was a real gap.
- **The work moved from writing code to writing specs.** The human (with Claude as reviewer) spent the effort on the review comments; the agent spent 1 to 2 minutes per task.
- **What made reviews work:** a "Copy into the spec" section in the spec's own format plus a "Details (for the agent)" section (#29, #30). Long prose reviews made qwen3:14b shorten (#26, #27) or repeat itself (#28).

## Advanced: #68, the factory fixes its own findings (8 to 9 Dec)

#68 (F7) turned two open findings from 7 Dec into a factory task: a later job overwrote an unacked result (#24), and a branch based on an old `main` conflicted (#24 and #25).

**Timeline (UTC, 8 Dec):**

| Step | Time | By |
|------|------|----|
| Idea → rev 1 | 22:54 → 22:55 | 01 |
| review comment on rev 1 | 22:56 | Claude |
| rev 2 → `Ready for approval` | 23:03 | 01 (copied the copy section) |
| `Approved`, `Building`, attempt 1 | 23:04:31 → 23:04:37 | Jacob on the board, 02 |
| agent attempt 1 (1.7 min, 20 turns, 0.69 USD) → question | 23:04:38 → 23:06:17, `Waiting for you` 23:06:31 | Claude Code, 03 |
| answer | 23:07:22 | Claude |
| `Approved`, `Building`, attempt 2 | 23:10:04 → 23:12:16 | 01 branch D, 02 |
| agent attempt 2 (0.8 min, 11 turns, 0.38 USD) | 23:12:17 → 23:13:03 | Claude Code |
| PR #74 → `Your QA` | 23:13:33 | 03 |
| merged | 23:14:28 | Jacob; runner restarted by hand so the change is live |

**The question caught a fault in the reviewed spec.** The review asked for `new_commits` to count with `--no-merges` (so a merge commit alone is not new work) and gave AC6: a branch with an earlier agent commit plus a merge with a newer `main`, agent says `done` without committing → `stuck`. Attempt 1 implemented everything else, ran the tests (55 passed, AC6 failed), and stopped with a question instead of bending the code: with `--no-merges origin/main..HEAD` the earlier agent commit still counts, so AC6 cannot pass; it offered two options. The answer took the second option and rewrote AC6. The reason is that a real (non-fast-forward) merge commit only exists when the branch already has agent commits, and those are real work. The first option (count only this attempt's commits) would have turned #24's third attempt, which correctly found the second attempt's commit and said `done`, into `stuck`. Neither the model (rev 1 and 2) nor the review saw the contradiction; the build agent did, because it ran the test.

**Attempt 2** changed only the AC6 test and kept the code from attempt 1 (the branch carried it over, as designed). 56 runner tests, no existing test changed, CI green.

**Now live (runner restarted 9 Dec):**
- `POST /jobs` answers 409 `issue <N> has a finished job that is not acked yet` for the same issue; other issues are not blocked. 02 already treats 409 as "try again next run".
- `prepare` merges `origin/main` into an existing `issue-N`; a conflict gives `stuck` with `git: merge with origin/main has conflicts in <files>` and the agent does not start.

**Measurement note.** Attempt 1's job record was replaced by attempt 2, which is allowed because 03 had acked it. Its numbers come from the transcript: turns = unique `tool_use` ids + 1. Counting `tool_use` blocks without removing duplicates gives about twice as many, because a transcript stores some assistant messages more than once. The deduplicated count matches the runner's `agent_turns` for attempt 2 (11) and #30 (17).

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| The build agent found a contradiction in a reviewed spec | AC6 could not pass with the required implementation; the agent asked instead of guessing or changing the rule | the "ask instead of guessing" prompt rule works for factory tasks too; a reviewer error cost one question round (2.5 min) |
| Two eval findings from 7 Dec closed by the factory itself | unacked overwrite (409) and stale branch base (merge `origin/main`) | done (PR #74) |


## Advanced: #69 and #70, the runner checks the agent and the factory measures itself (8 to 9 Dec)

#69 (F4) makes the runner run the tests itself after a `done` and flag risky changes. #70 (F5) adds `metrics.py`, which builds this log's table from GitHub and the runner's state. Both were reviewed once and built on the first try. Each has `depends` on the task before it, so they ran in order.

**Timeline (UTC, 8 Dec):**

| Step | #69 | #70 |
|------|-----|-----|
| `Refining` → rev 1 | 22:54 → 22:57 | 22:57 → 23:15 |
| review comment on rev 1 (Claude) | 23:00 | 23:19 |
| rev 2 → `Ready for approval` | 23:10 | 23:39 |
| `Approved` → `Building` | 23:20:01 → 23:20:07 | 23:44:41 → 23:44:47 |
| agent | 23:20:06 → 23:22:37 (2.4 min, 29 turns, 0.88 USD) | 23:44:46 → 23:46:39 (1.8 min, 20 turns, 0.66 USD) |
| PR → `Your QA` (03) | 23:37 (PR #76) | 23:47 (PR #77) |
| merged → `Done` (04) | 23:43 | 23:53 |
| `Approved` → `Done` | 23.5 min (15 of them waiting for 03) | 9 min |

**#69, now live (runner restarted 9 Dec, 00:53 CET):**
- After a `done` with new commits, `verify.py` runs `VERIFY_CMD`, by default `<python> -m pytest carcost/tests factory/runner/tests -q`, in the work clone. A real run takes about 19 s ('204 passed' at review).
- The job gets `tests_passed` (the runner's result), `agent_tests_passed` (the agent's claim), `test_summary` and `flags`.
- `flags` lists `tests failed in the runner`, `changed existing test: <path>` and `changed .github: <path>`. A flag does not block the task; the branch is pushed as before. Workflow 03 does not show the flags yet: that is #72.

**#70 on real data:** `metrics.py` printed a row for each of the 23 issues with a spec, plus a Total row. Spec revisions, questions, attempts, stuck and result match this log. The runner columns are too low for older tasks, because `jobs.json` keeps only the last attempt per issue. #68 shows 0.8 min and 0.38 USD instead of 1.7 + 0.8 min and 1.07 USD. #1 to #3 and #21 (Basic A) have no runner data. For those tasks this log stays the source. From #70 on, `state/runs.jsonl` keeps every attempt.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| The runner runs its code from Jacob's checkout | Jacob restarted the runner at 00:44:18 CET, 1 min after #76 was merged. This checkout pulled `main` at 00:50, so #70 was built without `verify.py` (`flags` and `test_summary` are `null`). Claude checked #70 by hand: tests and CI green, no existing test or `.github` changed. | rule: after a factory merge, first `git pull`, then restart the runner. Runner restarted 00:53 CET with #69 and #70 |
| The factory constraint does not fit every factory task | the constraint "Only add or change files under factory/runner/" would have put #70's script in the wrong place (`factory/scripts/`) and made #72 (workflow 03) impossible | the reviews moved the script to `factory/runner/` and gave #72 an explicit exception; the prompt's constraint text is still open |
| qwen3:14b shortens the copy section | #69 rev 2 folded the field table and the flag rules into one line each. #70 rev 2 dropped the requirement that names `metrics.py` and removed the backticks. In contrast, #29 copied it word for word. | no harm here: the agent gets the full review as `answers`, and both builds matched the review. Keep the details section complete |
| Splitting runner and workflow work | #69 was split into #69 (runner) and #72 (workflow 03). The runner part was built in 2.4 min with no question | #72 rev 2 is ready for review |

## Advanced: #72, the factory changes its own workflow (9 Dec)

#72 is the second half of the split #69. Workflow 03 now shows the runner's check in the PR text and sets `Flagged`. It is the factory's first change to an n8n workflow. The agent only changed the JSON in the repo; the change went live when 03 was imported into n8n after the merge.

**Timeline (UTC, 8 to 9 Dec):**

| Step | Time | By |
|------|------|----|
| `Refining` → rev 1 | 23:01 → 23:38 | 01 |
| review comment on rev 1 | 23:41 | Claude |
| rev 2 → `Ready for approval` | 23:49 | 01 |
| `Approved` → `Building` | 23:57:32 → 23:57:40 | Jacob, 02 |
| agent + runner check | 23:57:39 → 00:00:12 (agent 2.2 min, 19 turns, 0.89 USD; runner tests 17 s) | Claude Code, runner |
| PR #79 → `Your QA` | 00:00:19 | 03 |
| merged → `Done` | 00:03:40 → 00:04:01 | Jacob, 04 |
| 03 imported into n8n, exported again, no difference to `main` | 00:04 | Claude |

`Approved` → `Done` took 6.5 minutes.

**Rev 1 forbade the task's own file.** The standard factory constraint "Only add or change files under factory/runner/" made rev 1 list `03-collect-results.json` as out of scope and test workflow 03 through the runner's API. The review gave an explicit exception, a JS harness that runs Prepare's code with `node`, and a baseline copy of 03 (`03-before.json`) so a test can prove that no other node changed. Rev 2 kept the n8n-set constraint line next to the exception; the agent followed the exception without asking.

**First run verified by the runner (#69 live):**

| Field | Value |
|-------|-------|
| `tests_passed` (runner) | `true`, `214 passed in 17.22s` |
| `agent_tests_passed` | `true` |
| `flags` | `[]` |

The run is also the first line in `state/runs.jsonl` (#70). PR #79's own text still had the old facts line, because the old 03 wrote it; from now on 03 shows `tests (runner)` and `tests (agent)`.

**Checks before the import:** the five new tests passed, CI was green, `03-before.json` was byte for byte equal to `main`'s 03, the live 03 had no difference to `main`, and n8n-mcp validated the two new nodes. The `Flagged` path itself (the IF node and the label POST) has not run against GitHub yet: no test reaches n8n, and #72's job had no flags.

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| A workflow task can be tested without n8n | Prepare's JavaScript ran under `node`, the wiring was checked on the JSON, and a baseline file proved the rest unchanged | pattern for later workflow tasks |
| The factory constraint still says "only `factory/runner/`" | it was overridden by a requirement for #70 and #72 | open: make the constraint depend on the task |
| 04 run before the merge | the first 04 run had nothing to close (as with #29) | no harm; 04 run again after the merge |
| `Flagged` not yet seen live | needs a job with flags | check at the next task that changes a test or fails in the runner |

## MyBudget: #91 and the refine prompt for product tasks (9 Dec)

#91 "Create categories" was the first MyBudget task with all workflows active and the runner as a LaunchAgent. `Ideas` → `Ready for approval` took 3 minutes (spec in 46 s), `Approved` → `Your QA` about 3 minutes (PR #93, 7 tests passed). Jacob acted only at the approval and the review.

**The spec was right but vague.** It copied Jacob's issue well, but named no module or functions and wrote every criterion as a click in the page, checked by a Node test that cannot open the page. The agent chose the right design anyway (`categories.js`, storage as a parameter) because it reads CLAUDE.md. The cause was the prompt, not the issue: it still said "only an empty skeleton exists", rule 1 ("do not invent file names") contradicted rule 10 ("name functions, files"), and it gave no example of a module-level criterion.

**Test method.** The exact request 01 sent for #91 (taken from the n8n execution) was replayed against Ollama with each prompt version: same model, options and schema. Two runs for the old prompt, three for each new version, because the output varies between runs.

| Prompt version | Module and test file named | One `manual:` criterion for the page | Node criteria written as function calls | Business requirements kept |
|---|---|---|---|---|
| old | 0 of 2 | 0 of 2 | 0 of 2 | 2 of 2 |
| v2: rules fixed, short example | 2 of 2 | 0 of 2 | 1 of 2 | 2 of 2 |
| v3: full JSON example incl. a manual criterion | 3 of 3 | 3 of 3, but *every* criterion manual | 0 of 3 | 3 of 3 |
| **v4 (merged): rule "at most one manual, last"** | **3 of 3** | **3 of 3** | 0 of 3 | 2 of 3 |

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| A small model copies the last example | v3's full manual example turned all criteria manual | avoided in v4: the balance is a rule, the example is one line |
| Criteria are still worded as clicks | the "Checked by" points at a Node test, but given/when/then describe the page | open: the agent maps them to the module; Jacob checks at approval |
| One v4 run listed only files as requirements | the defaults and validation were only in the criteria | open: watch at the next specs |
| The prompt does not know what the app already has | one run asked to add Kategorier to the sidebar, which exists since #85 | open: 01 could pass the file list of `mybudget/` |

## Advanced: the safe agent, first real job #102 (9 Dec)

#102 "Register expenses" was the first task run with the agent in a container (PRs #100 and #101). Jacob acted only at the approval and the QA.

| Step | Result |
|------|--------|
| Spec | Revision 1 in 64 s, approved without a comment |
| Agent (container `smedjen-agent-issue-102`, closed network) | done in 1.6 min, 23 turns, 0.55 USD |
| Hosts the agent reached (proxy log) | `api.anthropic.com` only, 3 connections, none refused |
| Commits back | git bundle, checked to build on the branch, pushed by the runner from the Mac |
| Runner tests (container, `--network none`, no token) | node 20 passed; pytest 127 passed, 3 skipped (the Docker tests, which cannot run inside the container) |
| Flagged | no: no existing tests or `.github/` changed |
| PR #104 | Jacob's manual check passed; merged |

**Findings:**

| Finding | What happened | Status |
|---------|---------------|--------|
| New issues were invisible after 100 issues and PRs | `Get issues` in 01, 02 and 04 read only the first page; GitHub counts PRs as issues, so #102 stayed on `Ideas` | fixed in #103: pagination, at most 10 pages |
| The agent could not run `node --check` | not in the tool allowlist, so it asked for approval and skipped it; the runner's tests and Jacob's browser check covered `app.js` | open: small; add only if it hides a real error |
| The real token needed no host beyond the dummy measurement | the allowlist stayed `api.anthropic.com` | measured, see `factory/agent/README.md` |


## Refinement v3: Ollama says WHAT and WHY, Opus decides HOW (10 Dec)

**Decision (Jacob, 10 Dec).** The refinement step stays one Ollama call (`qwen3:14b`) in workflow 01, but its job is smaller: it rewrites the rough task, asks about missing details, writes behaviour criteria and takes feedback. It no longer chooses files or functions or designs unit tests. Claude Code with Opus reads the code and chooses the files, functions, test files and test names. No new agent, workflow, AI call or model.

**Why.** The A/B/C eval above (`docs/refine-eval/summary.md`, `blind-107/result.md`) and the earlier tasks pointed the same way:

| Observation | Source |
|---|---|
| "Buildable" was the weak point for every variant: 11 of 12 specs scored 0 or 1, whichever prompt or schema asked for more design | blind review of #107 |
| Schema v2 forced function calls into every automatic criterion. That helped C's checks (92 %) but did not fit a pure layout task such as #85, and C dropped parts of the issue in revision 1 | `summary.md`, 10 Dec rules |
| On the Carcost tasks P1 to P10 the design came from review comments, not from the model; Opus then built nearly every task on the first try | table at the top |
| #91: the spec named no module, but the agent chose the right design anyway, because it reads CLAUDE.md and the code | MyBudget #91 |
| The coding agent was told that every "Checked by" is the exact test to write, so a wrong test design from the 14B model was binding on Opus | `agent-task.md` before v3 |

Asking a local 14B model to design the implementation cost review time and did not make specs more buildable. Design is the coding agent's strength, so it moved there.

**What changed (branch `refine-v3`).**
- `refine-system.md` is about half as long. It says WHAT and WHY, not HOW, and lists no files or functions. It defines `test` (an automatic test can check the result without a browser) and `manual` (Jacob looks at the page).
- Schema v3: `acceptance_criteria` with `given`, `when`, `then` and a `check` of `test` or `manual`. `unit_checks`, `manual_check` and `test_plan` are gone, and there is no `maxItems`, so Jacob's feedback can ask for more.
- Workflow 01:
  - Build request reads v3 specs back, and old v2 comments too. It refuses to call Ollama if the prompt and schema at `prompt_ref` are not v3.
  - Parse spec keeps the structure check and one retry. Only one rule can cause a retry: new feedback must be answered. The criteria limit (see below) is a warning only.
  - Render spec shows "Automatic test" or "Manual" and adds the test command.
  - The function-call regex, the test file and unique-name rules, the test plan and the product/factory guess from test paths are gone.
- `agent-task.md`: "Write tests that prove each automatic criterion; you choose test files and names, following CLAUDE.md."

Variant D (numbered source points and coverage, branch `refine-coverage-eval`) was never in n8n, was not evaluated against A to C, and is not part of v3.

**Focused check (no new eval).** The frozen cases were replayed with the eval harness, once each, plus #109 as a fresh revision 1 from live GitHub data. Nothing was posted.

| Case | Valid | Retry | Criteria (test + manual) | Implementation details from the model | Note |
|---|---|---|---|---|---|
| 85-r1 (layout) | yes | yes | 1 + 5 | none | the page behaviour is now `manual`, not forced into unit tests; above the 1-manual limit, so n8n warns |
| 107-r1 | yes | yes | 4 + 3 | none | automatic criteria are about results (remaining budget, status); above the 1-manual limit, warning |
| 107-r2 (Jacob's feedback) | yes | no | 13 + 1 | from Jacob's own feedback only | deleting removed; equal spending = within budget; invalid budgets kept; still 14 criteria where the feedback asked for 5 + 2, warning shown |
| 109-r1 (fresh) | yes | yes | 3 + 4 | none | follows the issue (local Chart.js, empty month text, updates); above the 1-manual limit, warning |

A first try of the v3 prompt, before rule 3 defined `test` and `manual`, marked #85's clicks as automatic tests and #107's results as manual. The definition fixed most of that.

**Limits seen.** The 14B model does not keep to counts. It writes more criteria than asked, and more than one manual criterion on page-heavy tasks, even after a retry. It also tends to claim it applied a feedback point in full. n8n shows these as warnings on the spec, and Jacob checks them at approval. That human gate, not the model, is what keeps the spec right.

**Decision after the check (Jacob, 10 Dec): at most 3 manual criteria.** The replays above used a limit of 1 manual criterion, and all four cases went over it. #85 (layout) and #109 (chart) have several visible changes where a browser check is really needed. New rules:

| Rule | Limit |
|---|---|
| Automatic criteria | at most 7 |
| Manual criteria | at most 3 |
| Above the limit | a warning on the spec, not a rejection (no retry) |
| Jacob's explicit feedback | always wins |

The prompt now says that `manual` is only for what a person really must check in the browser, never because the model is unsure how to test something: a calculation, a rule, a format or saved data is always `test`. Not replayed again; the first live issues will show it.

## MyBudget: #107 again, the first live run of refinement v3 (10 Dec)

After PR #113 (refinement v3 and the `MyBudget` scope label) workflow 01 was synced in n8n and activated. The old thread on #107 (spec rev 1 to 4 and Jacob's feedback under v2) was deleted, and #107 was set back to `Ideas`. The old thread is kept in the repo as the eval case (`factory/eval/refine-cases.json`, `factory/runner/tests/fixtures/refine-107-comments.json`).

| Step | Result |
|---|---|
| `Ideas` → `Refining` → spec rev 1 | attempt 1, 52 s, 1133 + 909 tokens; 4 automatic + 3 manual criteria, no n8n warning |
| Jacob's feedback (4 points) | example values, all three statuses, an invalid budget is not saved, status calculation apart from the colours |
| `Ready for approval` → `Refining` → spec rev 2 | attempt 1, 69 s, 2135 + 1408 tokens; 6 automatic + 4 manual; n8n warning "4 manual criteria … Fine if your feedback asked for it" (the 4th is the colour check Jacob asked for) |
| Approved | Jacob approved rev 2 as it was; his comment with the example values goes to the coding agent with the spec |

**Revision 1.** No file, function or test names. The status rule was right (spending equal to the budget is within budget), and the spec added nothing beyond the issue. Weak points: no example values, although the prompt asks for them; no criterion for an invalid budget (only in requirement 5); one criterion with all three statuses and the colours, which a test cannot check.

**Revision 2, Jacob's points:**

| Point | Applied? |
|---|---|
| 1. Example values (3000/2500, 3000/3000, 3000/3500) | **No.** "Changes from your feedback" says they were added, but no criterion has them |
| 2. All three statuses covered | yes (AC3) |
| 3. Empty, zero or negative budget is not saved | yes (AC5, automatic) |
| 4. Status calculation apart from the colours | yes: AC3 without colours (automatic), AC10 colours (manual) |
| Side effect | AC6 repeats AC3 |

**Findings:**

| Finding | What happened | Status |
|---|---|---|
| v3 works live end to end | scope filter, branch C, rev 2 with "Changes from your feedback", dependency #85 kept across the revision, warning instead of a rejection | confirmed |
| The model claims a feedback point it did not apply | point 1 was reported as done but is missing from the criteria; the same pattern as 107-r2 in the replay | known limit of the 14B model; Jacob checks at approval. The agent also gets his comments (`agent-task.md` step 2), so the example values reach Opus |
| A duplicate criterion after a revision | AC6 = AC3 | small; at most one extra test |

**Build (PR #118).** `Approved` → `Building` → `Your QA` in about 2 minutes. The agent finished in 1.6 min, 20 turns, 0.59 USD. The runner's own test run passed (node 28 passed, 0 failed), and the PR was not `Flagged`. Jacob acted only at the spec feedback, the approval and the QA.

| What the agent chose itself (HOW) | Detail |
|---|---|
| Module and functions | new `mybudget/js/budget.js`: `setBudget`/`getBudget`/`loadBudgets` (key `mybudget.budgets`, `{ "YYYY-MM": amount }`), `remainingBudget`, `budgetStatus`, `monthSummary` |
| Reuse | `parseAmount` (rejects an empty, zero or negative budget), `monthTotal`, `formatAmount` |
| Page | month field, budget form, the four numbers and the status in `index.html`/`app.js`; green/red in `style.css` |
| Tests | new `mybudget/tests/budget.test.js` with 8 tests for AC1 to AC6 |

**The example values reached the code.** The spec's criteria did not have them (the false "applied" claim above), but the tests use exactly Jacob's values from his comment: 3000/2500 → 500, 3000/3000 → 0 and "Inden for budget", 3000/3500 → -500 and "Over budget". This is the v3 split working as intended. The 14B model does not need to get every detail right, because Opus designs from the spec, Jacob's comments and the code.

Manual checks AC7 to AC10 (only the chosen month, the four numbers, changing month, green/red): passed in Jacob's browser QA. CI green; PR #118 merged, #107 closed.

## MyBudget: #109 with refinement v3 (10 Dec)

The old thread on #109 (spec rev 1 and 2 and one feedback comment under v2) was deleted, and #109 was set back to `Ideas`, as for #107.

| Step | Result |
|---|---|
| `Ideas` → `Refining` → spec rev 1 | attempt 1, 35 s, 1132 + 603 tokens; 4 automatic + 0 manual criteria, no n8n warning; dependency #107 (closed) |
| Jacob's feedback (2 points) | automatic criteria about the data behind the chart, with example values (Bolig 2500, Mad 300 + 200 = 500; November not in December; income never included; a month without expenses); the chart itself as manual criteria (shown under the four numbers, updates) |
| `Ready for approval` → `Refining` → spec rev 2 | attempt 1, 56 s, 1801 + 968 tokens; 5 automatic + 3 manual, no warning |
| Approved | Jacob approved rev 2 as it was |

**Revision 1.** Requirements and out of scope followed the issue almost word for word, and the spec named no files or functions. But all four criteria were marked "test", although three of them are about what the page shows ("a pie chart is displayed", "the chart updates"). It had no manual criterion, although the chart is the visual feature, and no example values. This is the opposite mistake of #107 rev 1 under the first v3 prompt (too many manual). The model still mixes "testable" and "visible".

**Revision 2, Jacob's points:**

| Point | Applied? |
|---|---|
| Example values Bolig 2500 / Mad 500 | yes, AC1 with exactly his numbers |
| November not included in December | yes (AC2) |
| Income never included | only as a constraint and out of scope, not as a criterion |
| Month without expenses → "Ingen udgifter i denne måned" | yes (AC3) |
| Chart under the four numbers (manual) | yes (AC6) |
| Chart updates (manual) | yes (AC7, AC8), but the old AC4 and AC5 stayed as automatic copies of the same two |

**Findings:**

| Finding | What happened | Status |
|---|---|---|
| Feedback with exact values is applied better | unlike #107 rev 2, the example values are in the criteria this time | one case each; the wording of the feedback (a ready list of criteria) seems to matter more than the prompt |
| The model adds instead of replacing | AC4 and AC5 were kept next to the new manual AC7 and AC8 | small; the agent can test AC4 and AC5 on the data level |
| test/manual is still the weak spot | rev 1 marked visible chart behaviour as automatic | Jacob catches it at approval; a reason to keep the human gate |

**Build (PR #120).** `Approved` → `Building` → `Your QA` in about 2 minutes. The agent finished in 1.4 min, 17 turns, 0.49 USD. The runner's own test run passed (node 35 passed, 0 failed), and the PR was not `Flagged`.

| What the agent chose itself (HOW) | Detail |
|---|---|
| Module and functions | new `mybudget/js/category_chart.js` with no DOM or storage access: `categoryTotals(expenses, month)` (sums in øre, largest first, only categories with expenses) and `categoryChartData` (labels and values, or the empty-month text) |
| Page | `renderCategoryChart` in `app.js`, called from the dashboard render, so it redraws on a month change and after a new expense; one Chart.js pie whose data is replaced; `index.html` loads `vendor/chart.umd.min.js` before the app |
| Tests | new `mybudget/tests/category_chart.test.js` with 7 tests: AC1 to AC5, income never included, and that `index.html` loads the local Chart.js |

**The missing criterion reached the code.** "Income is never included" was not a criterion in rev 2, but the agent wrote a test for it from Jacob's comment. AC1 uses exactly his values (Bolig 2500, Mad 300 + 200 = 500), and AC2 checks that November is not in December. The same pattern as #107: the spec does not have to be complete when Jacob's comments are clear, because the agent reads both.

**QA.** Jacob checked the chart in the browser (under the four numbers, updates on month change and new expense) and merged PR #120.

## MyBudget: #114 with refinement v3, three revisions (10 Dec)

#114 "Edit and delete income entries" needed three revisions and one manual edit of the spec before Jacob approved it.

| Step | Result |
|---|---|
| Spec rev 1 | first draft |
| Jacob's feedback 1 → rev 2 | 11 automatic + 3 manual criteria; n8n note "11 automatic criteria (the standard limit is 7). Fine if your feedback asked for it" |
| Jacob's feedback 2 ("Remove AC5 … AC11") → rev 3 | only 4 of the 7 named criteria were removed |
| Manual edit | with Jacob's approval Claude removed the remaining criteria in the spec comment, renumbered the manual criteria and added an "Edited by Jacob" note |
| Build (PR #121) | `updateIncome(storage, index, input)` and `deleteIncome(storage, index)` by position (incomes have no id), Rediger/Slet buttons with a confirm dialog, new `income_edit.test.js`; 41 tests passed, 1.4 min, 0.52 USD, not `Flagged` |

**Findings:**

| Finding | What happened | Status |
|---|---|---|
| The over-limit note can mislead | "Fine if your feedback asked for it" was shown although Jacob's feedback asked for *fewer* criteria | small; the note only says that feedback exists, not what it asked for |
| The model cannot remove criteria by number | the LATEST SPEC JSON sent to the model has no AC ids, so "remove AC5 to AC11" has to be guessed from the order | open; a possible small fix is to include an `id` field in `specJson` |
| The human gate still works | Jacob stopped the spec twice and fixed the last part by hand | the approval gate catches what a 14B model misses |

**QA.** Jacob checked Rediger and Slet on Indtægter in the browser (form filled, confirm dialog) and merged PR #121.

## Factory bug: workflow 00 returned one item per label (10 Dec)

After the `MyBudget` scope label (#113), every MyBudget issue has two labels: a state and `MyBudget`. Workflow 00 ends with `PUT /labels`, and GitHub answers with the list of all labels. n8n turns that list into one item per label, so the caller's next node ran twice.

| Effect | Where |
|---|---|
| Two "status start" comments per build | 02 "Post start comment" on #107, #109 and #114 |
| Wrong attempt count | `metrics.py` counts "status start" comments, so each build counted as 2 attempts, and a retry would have been numbered 3 |
| `Flagged` added twice | 03 (harmless) |
| No duplicate jobs or PRs | the job is started before 00 is called |

**Fix:** a last node `Result` in 00 that runs once (`executeOnce`) and returns one item with `issue_number` and `state`. No caller reads 00's output, so the change is safe for all callers. The extra comments on #107, #109 and #114 were deleted so the metrics are right. New test: `factory/runner/tests/test_workflow_00.py`.

**Live (10 Dec).** Workflow 00 was updated in n8n after the merge of PR #122. The next build (#115) got one "status start" comment.

## MyBudget: #115 with refinement v3, feedback as a ready list (10 Dec)

#115 "Edit and delete expense entries" went through with one feedback round. Jacob acted at the feedback, the approval and the QA.

| Step | Result |
|---|---|
| `Ideas` → `Refining` → spec rev 1 | 38 s, 1280 + 835 tokens; 7 automatic + 0 manual criteria, no warning |
| Jacob's feedback | a ready list: 6 automatic criteria with example values (Mad 300 → 450 kr, December total +150, December → November, Mad → Bolig) and 3 manual (buttons and filled form, cancel in the dialog, dashboard and chart on screen) |
| `Ready for approval` → `Refining` → spec rev 2 | 60 s, 2186 + 1010 tokens; 6 automatic + 3 manual, no warning |
| Approved → `Your QA` | about 2 minutes (01:51:20 to 01:53:31) |

**Revision 1.** Requirements and out of scope followed the issue. All 7 criteria were marked "test", although the edit button, the filled form and the confirm dialog are only visible in the browser (the same mistake as #109 rev 1). Requirement 2 (the form is filled with the current values) had no criterion, and there were no example values.

**Revision 2.** All 9 points from Jacob's list were applied, with his exact values, and no old criterion was kept. This is the cleanest revision so far under v3. #109 and #115 together point the same way: when the feedback is a ready list of criteria, the 14B model copies it faithfully; when it is a description of what to change (#107, #114), it adds instead of replacing.

**Build (PR #123).** The agent finished in 1.4 min, 21 turns, 0.57 USD. The runner's own test run passed (node 49 passed, 0 failed), and the PR was not `Flagged`.

| What the agent chose itself (HOW) | Detail |
|---|---|
| Module | `updateExpense` and `deleteExpense` in `mybudget/js/expenses.js`, by position in the saved list, the same approach as income in #114 (expenses have no id); nothing is saved on invalid input |
| Page | "Rediger" and "Slet" per expense row in `app.js`; Rediger fills the form and the button becomes "Gem" with an "Annuller"; Slet asks with `confirm`; list, month total, dashboard and chart re-render afterwards |
| Tests | new `mybudget/tests/expense_edit.test.js` with 8 tests: AC1 to AC6, chart data after a delete, and an unknown index |

**QA.** Jacob checked AC7 to AC9 in the browser and merged PR #123. In Safari the page first did not react to the sidebar and showed no saved data. The cause was Safari's cache: it served the old `expenses.js` with the new `app.js`, so the module import failed and no script ran. After emptying the cache (Option+Cmd+E) everything worked, and the data was still there. Not a code fault, but worth knowing for the demo: empty the cache before a browser QA.

## MyBudget: #116 with refinement v3 (10 Dec)

#116 "Rename and delete custom categories safely" went through with one feedback round, in the same form as #115.

| Step | Result |
|---|---|
| Spec rev 1 | 50 s, 1306 + 1118 tokens; 7 automatic + 0 manual criteria |
| Jacob's feedback | a ready list: 6 automatic criteria with example values ("Fitness" → "Træning", "mad" and an empty name rejected, "fitness" → "Fitness" allowed, delete used/unused, defaults locked) and 3 manual (buttons only on custom categories, error messages on screen, dropdown after reload) |
| Spec rev 2 | 76 s, 2505 + 1350 tokens; 6 automatic + 3 manual, no warning |
| Approved → `Your QA` | about 2 minutes (02:11:20 to 02:13:31) |

**Revision 1.** All 7 criteria were "test" again, although the buttons, the messages and the dropdown are only visible in the browser. AC1, AC3 and AC7 overlapped, and the empty-name rule in requirement 2 had no criterion.

**Revision 2.** All 9 points were applied. The model added small details that fit the requirements (AC1 "persists after reloading", AC3 "expenses follow the case change", AC6 "a clear message"). The case-only rename ("fitness" → "Fitness") came from Claude's review of rev 1, not from the issue: an edge case that a model writing WHAT does not think of by itself.

**Build (PR #125).** 1.7 min, 21 turns, 0.62 USD; node 56 passed, 0 failed; not `Flagged`.

| What the agent chose itself (HOW) | Detail |
|---|---|
| Module | `renameCategory` and `deleteCategory` in `categories.js`; rename also updates the expenses with the old name; both refuse the defaults and save nothing on error |
| Page | "Omdøb" with the browser's `prompt` and "Slet" with `confirm` on each custom category; errors in the existing error line; list, dropdown, expense table and dashboard redrawn |
| Tests | new `category_edit.test.js` with 7 tests (AC1 to AC6) |

The agent wrote that it could not run `node --check` on `app.js` (it needed approval in the container). Claude ran the syntax check and checked that every function `app.js` imports exists in `categories.js` before the QA. That is the kind of fault that stopped the page in Safari during #115. **QA:** Jacob checked AC7 to AC9 in the browser and merged PR #125.

## MyBudget: #117, a styling task (10 Dec)

#117 "Polish MyBudget styling and responsive layout" is different from the other tasks: it is about how the app looks, which `node --test` can hardly check.

| Step | Result |
|---|---|
| Spec rev 1 | 41 s, 1354 + 881 tokens; 7 automatic + 0 manual criteria; Context replaced by the model's own text |
| Jacob's feedback | automatic criteria only for what the code can show (every id used by `app.js` still in `index.html`, `:focus-visible`, a narrow media query, nothing loaded from the internet); the look itself as 3 manual criteria |
| Spec rev 2 | 59 s, 2278 + 986 tokens; 4 automatic + 3 manual, no warning |
| Approved → `Your QA` | about 2 minutes (02:23:20 to 02:25:31); 02 waited for #116 to close |

**Revision 1** marked "consistent visual style" and "easy to scan" as automatic tests. The model does not tell "can be checked" from "can be checked by a program". **Revision 2** applied all 7 points word for word.

**The limit of automatic tests.** The four automatic criteria protect the function (a style change cannot remove an id that a button needs without a test failing) and a few code rules. Whether the result looks good, works at 375 px and shows focus could only be judged by Jacob in the browser. This is where the human QA gate is not a formality but the actual check.

**Build (PR #126).** 1.9 min, 18 turns, 0.56 USD; node 61 passed, 0 failed; not `Flagged`. The agent rewrote `style.css` around a few colour and spacing variables (dashboard figures as cards, a focus ring, `@media (max-width: 600px)` with the navigation on top) and changed `index.html` only by wrapping the dashboard figures and the tables. Claude checked that the sections are still direct children of `main`, which the navigation in `app.js` relies on. **QA:** Jacob checked AC5 to AC7 in Safari, including Responsive Design Mode, and merged PR #126.

## Refinement v3 in numbers: six MyBudget tasks (10 Dec)

| Issue | Spec revisions | Feedback form | Rev 1: automatic + manual | Approved → `Your QA` | Agent minutes | Turns | Cost (USD) | Node tests after | Flagged |
|---|---|---|---|---|---|---|---|---|---|
| #107 | 2 | description | 4 + 3 | 2 min 11 s | 1.6 | 20 | 0.59 | 28 | no |
| #109 | 2 | ready list | 4 + 0 | 2 min 11 s | 1.4 | 17 | 0.49 | 35 | no |
| #114 | 3 + manual edit | description | n/a | 2 min 11 s | 1.4 | 20 | 0.52 | 41 | no |
| #115 | 2 | ready list | 7 + 0 | 2 min 11 s | 1.4 | 21 | 0.57 | 49 | no |
| #116 | 2 | ready list | 7 + 0 | 2 min 11 s | 1.7 | 21 | 0.62 | 56 | no |
| #117 | 2 | ready list | 7 + 0 | 2 min 11 s | 1.9 | 18 | 0.56 | 61 | no |
| **Total** | **13 + 1 edit** | | | | **9.4** | **117** | **3.35** | +41 | **0** |

The identical 2 min 11 s is the polling rhythm (02 starts the job, 03 picks up the result on the next 2-minute tick), not the agent's time.

Notes on the numbers (checked against `state/runs.jsonl`, 10 Dec): "Agent minutes" in this table is the runner job from start to finish, so it includes the runner's own test run; the agent alone (`agent_duration_ms`) took 7.7 minutes for the six tasks. MyBudget had 20 node tests before #107 (the runner's count on #102), so the six tasks added 41 tests (20 → 61); an earlier version of this table said +33, which counted from #107's own result.

**What the six tasks show:**

| Finding | Evidence | Meaning for the report |
|---|---|---|
| The 14B model never wrote an approvable rev 1 | 6 of 6 needed feedback; 4 of the 6 rev 1 specs had 0 manual criteria, also for visible UI | the human approval gate is needed, not decoration |
| A ready list of criteria in the feedback works; a description does not | ready list (#109, #115, #116, #117): one round each, every point applied; description (#107, #114): points claimed but missing, or old criteria kept | the cheapest fix is in how Jacob writes feedback, not a bigger model |
| Opus builds from both spec and comments | #107 and #109: criteria missing in the spec still got tests from Jacob's comments | WHAT/WHY in the spec plus Jacob's comments is enough; the spec does not have to be perfect |
| Every build passed on the first attempt | 6 of 6, 0 `Flagged`, 0 questions, 0 stuck; 9.4 agent minutes and 3.35 USD in total | the build step is the most reliable part of the factory |
| The human still catches what tests cannot | #115 Safari cache, #117 look and layout, #116 a missing syntax check | QA in the browser is a real check, especially for styling |

## MyBudget: #135, a spec that contradicts existing tests (16 Dec)

#135 "Warn when spending is close to the budget" was a trial run after the clean-up of the repo (PRs #131 to #134). Claude proposed the idea and drafted the issue, and Jacob approved it. It was chosen on purpose: the new rule contradicts two existing tests, while n8n's standard constraint says "Do not change existing tests". The issue did not mention the conflict.

| Step | Result |
|---|---|
| Spec rev 1 | 36 s, 1121 + 574 tokens; 5 automatic + 0 manual criteria, with the exact values from the issue |
| Jacob's feedback | one manual criterion for the colour, the other five unchanged (written in Danish, in his own words) |
| Spec rev 2 | 44 s, 1662 + 715 tokens; AC1 to AC5 unchanged, AC6 added as manual, no warning |
| Attempt 1 | 0.5 min, 8 turns, 0.25 USD → `question`, no code changed |
| Attempt 2 | 0.9 min, 24 turns, 0.40 USD → `done`, PR #136, `Your QA` + `Flagged` |
| Jacob's answer → PR | about 4.5 minutes (17:25:02 to 17:29:33), mostly polling |

**The question.** The agent read the code and the tests first and saw that AC3 (3000 of 3000 kr is "Tæt på budget") contradicted lines 53 and 100 in `budget.test.js`. It asked to change exactly those two assertions. The refinement step had not seen the conflict, and it could not: it never reads the code.

**The answer had a slip.** Jacob wrote line 58 instead of 53. The agent compared the answer with its own earlier question, changed line 53 and said so in the PR. This works because workflow 02 sends the agent's earlier question together with the answer.

**First real `Flagged`.** The runner's own tests passed (node: 68 passed, 0 failed), but an existing test file had changed, so the issue got the label and the PR the warning. The runner does not know that Jacob had given permission: `Flagged` means "look here", not "wrong". The diff showed only the two agreed lines changed in the old test file.

**A small error in the summary.** The PR text says 6 new tests; `budget_near.test.js` has 7. The test result in the PR comes from the runner, not from the agent's text.

**QA.** AC6 (the colour) was left for Jacob's browser check. He merged PR #136, and 04 set `Done` within about a minute.

**Operations.** The n8n container had been stopped for 5 days without any message, because nothing watches it. Before a demo: check Docker, n8n and the runner.

**New totals (`metrics.py`):** 28 tasks, 62 spec revisions, 3 questions from the agent, 24 tasks built in one agent run. Refinement v3: 7 tasks, 15 revisions, 8 runner jobs, 4.00 USD.
