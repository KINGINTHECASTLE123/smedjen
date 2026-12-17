# Blind review of issue #107: result

Claude scored 12 specs without being shown which variant each came from (`review1.md`). Jacob went through the scores afterwards; he did not score the specs independently. Each spec: Idea + Scope + Buildable, 0 to 2 each (max 6).

| Variant | Revision 1 (2 runs) | Revision 2, after feedback (2 runs) | Total (max 24) |
|---|---|---|---|
| A (before PR #110) | 5, 4 | 1, 1 | 11 |
| B (after PR #110) | 5, 4 | 2, 2 | 13 |
| C (prompt v5 + schema v2) | 3, 4 | 3, 4 | 14 |

- **Revision 2 (following feedback):** C is clearly best. Only C removed deleting and used the right status rule (spending = budget is within budget). A and B kept the delete criteria and still had 15 to 21 criteria.
- **Revision 1 (first spec):** A and B are slightly better. C writes function-level criteria but drops parts of the issue (amount rules, month chooser).
- **Buildable** is the weak point for all variants: 11 of 12 specs scored 1 or 0. Common gaps: month chooser / current-month default never required, no storage key or `YYYY-MM` format, no return shapes.
- The blind scores agree with the automatic checks in `../summary.md` (C passes checks 92 %, B 83 %, A 58 %).
