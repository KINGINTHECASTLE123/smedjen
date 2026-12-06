# factory/n8n

Exported n8n workflows (`workflows/00-04*.json`). The repo must always match what runs in n8n. Workflows live in the n8n folder **Personal / smedjen**.

- **Interactive sessions:** workflows may be created/updated in n8n directly (n8n-mcp), then exported with `factory/scripts/export_workflow.sh <id> <file>.json`.
- **Factory tasks:** change only the JSON in a PR; Jacob imports it by hand (Workflows → Import from file, replace).

## Workflows

| File | n8n id | Trigger | Status |
|------|--------|---------|--------|
| `00-set-state.json` | `WcGWbQ4rOyMFPPo3` | Execute Workflow Trigger (`issue_number`, `state`) | built |
| `01-refine.json` | `EWkY5jvRGrrViU4N` | Schedule, every 2 min | built, **inactive** (test by hand with "Execute workflow") |
| `02-start-task.json` | `Sm02StartTask001` | Schedule, every 2 min | built (`mode=manual` only), **inactive** |
| `04-track-prs.json` | `Sm04TrackPRs0001` | Schedule, every 2 min | built, **inactive** |

01, 02 and 04 call 00 by id. Importing into another n8n instance means re-selecting "00 Set state" in every `Set state: …` node.

## Credentials

- **GitHub smedjen** (type GitHub API), restricted to `api.github.com`. Every GitHub HTTP node uses Authentication → Predefined Credential Type → GitHub API → "GitHub smedjen".
- Ollama needs no credential (`http://host.docker.internal:11434`).

## Config (01 Refine)

| Field | Value | Notes |
|-------|-------|-------|
| `owner`, `repo` | `KINGINTHECASTLE123`, `smedjen` | |
| `human_login` | `KINGINTHECASTLE123` | only issues/comments by this user are processed |
| `ollama_url`, `model` | `http://host.docker.internal:11434`, `qwen3:14b` | |
| `prompt_ref` | `main` | branch/tag the prompt and schema are read from (`factory/prompts/refine-*.{md,json}`) |
| `only_issues` | `1,2,3,21` | limits which issues are worked on; empty = all |
| `constraints_product`, `constraints_factory` | arrays | guard rails Render spec always puts in the spec, replacing the model's own versions |
| `test_cmd_product`, `test_cmd_factory` | `python -m pytest carcost/tests -q`, `... factory/runner/tests -q` | appended to the test plan if missing |

## Config (02 Start task)

| Field | Value | Notes |
|-------|-------|-------|
| `owner`, `repo`, `human_login`, `state_labels` | as in 01 | |
| `mode` | `manual` | `manual` (Basic A): set `Building` and comment the command `./factory/scripts/manual_start.sh N`. `auto` (Basic B) is not built yet and stops with an error before changing anything |
| `only_issues` | `1,2,3` | limits which `Approved` issues may start; the `Building` lock always looks at all issues |

02 starts at most one task: nothing starts while any open issue is `Building`. It takes the oldest `Approved` issue whose newest spec marker has only closed issues in `depends=`; an issue without a spec, or with an unknown dependency number, is skipped.

## 04 Track PRs

One GET of all issues and one of all PRs. Only PRs by `human_login` from a branch `issue-N` in this repo count (never forks); the newest PR per branch wins.

| Issue | Newest PR from `issue-N` | New state |
|-------|--------------------------|-----------|
| open, `Building` | open | `Your QA` |
| open, `Building` or `Your QA` | merged | `Done` |
| open, `Your QA` | closed without merge | `Stuck` + one comment (decided 6 Dec instead of "comment, keep label": the label change keeps it to one comment) |
| closed as completed, not `Done` | – | `Done` |
| closed as not planned | – | left alone |

## Basic A: `factory/scripts/manual_start.sh N`

Run from the repo root after 02 has moved the issue to `Building`. It checks the issue (opened by `human_login`, open, `Building`), renders `.factory/prompt.md` from `factory/prompts/agent-task.md` with the newest spec and **all** of Jacob's comments without a marker, switches to `issue-N` (from `origin/main`, or the existing branch), and starts an interactive `claude --model claude-opus-5-5 --strict-mcp-config` session. Afterwards it shows `.factory/result.json` and the new commits and asks before it pushes `issue-N` and opens the PR (`#N: <title>`, `Closes #N`). `--dry-run` only renders the prompt.

Task kind is decided by Render spec from where the acceptance-criteria tests live (`factory/` → factory, `carcost/` → product; the test folders come from `test_cmd_product` / `test_cmd_factory`). A bare test file (`test_x.py::t` or `tests/test_x.py::t`) gets the folder the other checks use, otherwise the product folder, and the footer says "test paths completed by n8n". Mixed locations or a check that is not a test → product rules plus a question. The kind is written into the spec marker (`kind=`).
