# Specification template

**Schema v3 (10 Dec):** Ollama describes WHAT and WHY; the coding agent decides HOW. The AI step outputs JSON matching `factory/prompts/refine-schema.json`; Render spec in workflow 01 renders it as Markdown in the spec comment. The rendered comment is what you approve and what the agent receives. Earlier versions (v1 to v2) asked the model for test files, test names and exact function calls; see `docs/eval-log.md`, "Refinement v3".

![Specifikation: fra løs idé til godkendt specifikation, og hvordan evalueringen ændrede designet](specifikation-da.png)

_The diagram is in Danish, the same as in the report._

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
