# factory/n8n

Exported n8n workflows (`workflows/00-04*.json`). The repo must always match what runs in n8n. Workflows live in the n8n folder **Personal / smedjen**.

- **Interactive sessions:** workflows may be created/updated in n8n directly (n8n-mcp), then exported with `factory/scripts/export_workflow.sh <id> <file>.json`.
- **Factory tasks:** change only the JSON in a PR; Jacob imports it by hand (Workflows → Import from file, replace).

## Workflows

| File | n8n id | Trigger | Status |
|------|--------|---------|--------|
| `00-set-state.json` | `WcGWbQ4rOyMFPPo3` | Execute Workflow Trigger (`issue_number`, `state`) | built |
| `01-refine.json` | `EWkY5jvRGrrViU4N` | Schedule, every 2 min | built, **inactive** (test by hand with "Execute workflow") |

01 calls 00 by id. Importing into another n8n instance means re-selecting "00 Set state" in the four `Set state: …` nodes.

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

Task kind is decided by Render spec from where the acceptance-criteria tests live (`factory/` → factory, `carcost/` → product; the test folders come from `test_cmd_product` / `test_cmd_factory`). A bare test file (`test_x.py::t` or `tests/test_x.py::t`) gets the folder the other checks use, otherwise the product folder, and the footer says "test paths completed by n8n". Mixed locations or a check that is not a test → product rules plus a question. The kind is written into the spec marker (`kind=`).
