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
