# Evaluation log

Fill in one row after every task, before starting the next one (PLAN.md section 9).

- **type**: factory / product
- **mode**: A (manual start) / B (runner)
- **interventions**: what you did by hand and why
- **result**: merged first try / merged after send-back / stuck / dropped
- **model**: Opus 5.5 / Sonnet fallback
- **cost**: API-equivalent `total_cost_usd` from `--output-format json`

| Issue | Type | Mode | Spec revisions | Questions at refinement | Questions at build | Interventions | Result | Model | Agent minutes | Turns | Cost (USD) | Notes |
|-------|------|------|----------------|-------------------------|--------------------|---------------|--------|-------|---------------|-------|------------|-------|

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
