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

| Issue | Constraints right | 202 / layout from context | AC ids + test command | Questions |
|-------|-------------------|---------------------------|-----------------------|-----------|
| #1 factory | yes | yes | yes | 0 (now defensible: context answers most gaps) |
| #4 product | 2 of 3 (missing "Do not change existing tests") | – | yes | 2 (JSON structure, data types) |

Still open after v2: the model sometimes drops one required constraint and copies constraints into requirements. A deterministic fix would be for n8n to append the standard constraints itself instead of trusting the model.

**v1 rev 2 after review comments (live, #1 to #3).** The model applied about two thirds of the feedback, often copying sentences word for word, and dropped exactly the safety details:

| Issue | Applied | Dropped |
|-------|---------|---------|
| #1 | `app.py`, `state/jobs.json`, 202, all endpoints, constraint, test command | `X-Factory-Token` / 401, `jobs.py` / `config.py`, fake agent behaviour |
| #2 | constraints, `AGENT_TIMEOUT_S` in AC2, fake agent in test plan | stripping tokens from the agent's env, killpg / SIGKILL, missing result → stuck, `--strict-mcp-config`, test command |
| #3 | `WORK_DIR`, push only with new commits, token only in push URL, bare repo tests | push on `question`, recreate `.factory/`, test command |

v1 spec for #4 (product): missing "Python standard library only", no questions despite an unspecified JSON format, no module name, no test command.

Conclusion: safety rules cannot depend on the model. Constraints, AC ids and the test command are now set deterministically in n8n (Render spec, PR "01 Refine: guard rails set by n8n"). Security details such as token handling must be checked by Jacob at approval and later by tests/runner verification, not trusted to the spec.

**v2 + guard rails on product tasks (live, #5 to #8, rev 1).** Constraints, AC ids and test command correct on all four (set by n8n). Dependencies correct. Two concrete questions per spec (v1: zero). Still wrong: invented CLI arguments (`--players`, tournament id), scope creep into later issues (standings in `show`, Mexicano in #7/#8), and a domain arithmetic error (#6: 7 players → "1 bye", correct is 3). Jacob answered the product questions (FILE argument, all-with-all schedule, overwrite to edit, text tables); Claude posted them as review comments on #4 to #8.

**v2 rev 2 after review comments (live, #4 to #8).** Share of review points applied:

| Issue | Applied | Result |
|-------|---------|--------|
| #5 | ≈ 90 % (FILE, `--points`, errors, no standings in `show`) | approvable |
| #8 | ≈ 80 % (no Mexicano, columns, unplayed players) | approvable |
| #7 | ≈ 80 %, but dropped #6 from dependencies (regression) | one more comment |
| #6 | ≈ 50 % (fixed the bye count, more cases) but lost the core definition (partners once each, balanced sit-outs), module and CLI command | not approvable |
| #4 | ≈ 15 % (only the error types); ignored module, dataclasses and fields | not approvable |

Compared with v1 rev 2 (≈ 65 % on #1 to #3), v2 applies behavioural feedback better, but both versions drop design instructions (modules, data structures, invariants) and keep their own earlier structure. All 16 model calls today returned valid JSON on attempt 1 (28 to 47 s), so the retry path is still untested live.

Design consequence for workflow 02: the spec cannot be the only channel to the agent. 02 should pass the spec **and all of Jacob's comments on the issue** verbatim, so review notes reach the agent even when the model drops them.
