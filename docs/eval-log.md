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
