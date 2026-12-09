# Blind review

Score each spec 0, 1 or 2 on three points:

- **Idea:** understands what the issue wants (2 = fully, 1 = partly, 0 = misunderstands).
- **Scope:** builds what was asked, no more and no less; for revision 2 also: follows Jacob's feedback.
- **Buildable:** a coding agent can build and test it without asking.

Model, variant, time, tokens and n8n's warnings are hidden. Do not open `key.json` before you have scored all specs.


## Basis: issue #107 as Jacob wrote it

**Monthly budget and dashboard**

**Goal:** Bring income, expenses and the budget together in one overview.

**Why:** The user can see at a glance whether the month is within budget.

**Tasks:**
- On the Dashboard page, choose a month. It starts at the current month.
- Enter one total budget for the chosen month. Each month has its own budget, saved in LocalStorage. Entering a new budget for a month replaces the old one.
- Show four numbers for the chosen month: income, spending, budget and remaining budget (budget minus spending).
- Show the status: "Inden for budget" in green, or "Over budget" in red when spending is greater than the budget. If the month has no budget, show "Intet budget sat".
- Amounts follow the same rules as income: greater than zero, kroner with two decimals, Danish format (reuse the existing code).

**Acceptance criteria:**
- The user can choose a month.
- The dashboard shows only data for the chosen month.
- The remaining budget is calculated correctly.
- The status is green within budget, red over budget, and "Intet budget sat" without a budget.
- The dashboard updates when an income or expense is added.

**Out of scope:** budget per category; choosing the month on the Indtægter and Udgifter pages; charts (next issue).



## Basis for revision 2: Jacob's feedback on revision 1

Please revise the spec:

1. Remove AC15 to AC20. Deleting a budget is not part of this task; add "Deleting a budget" to Out of scope.
2. Keep the criteria short: one per acceptance criterion in the issue, plus these edge cases: a month without data shows 0, and the remaining budget is negative when spending is over the budget. No duplicates, and every test name must be unique.
3. Put the logic in a new module mybudget/js/budget.js, tested in mybudget/tests/budget.test.js:
   - saveBudget(storage, month, input) and loadBudget(storage, month), with month as "YYYY-MM".
   - monthSummary(storage, month) returns income, spending, budget, remaining and status.
   Node-checked criteria are about these functions, not the page.
4. Status rule: no budget → "Intet budget sat"; spending up to and including the budget → "Inden for budget"; spending above the budget → "Over budget".
5. An invalid budget (empty, not a number, zero or negative) is not saved.


---

# S01 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 0 · **Buildable:** 1 · **Note:** Month chooser and current-month default are never required (only implied by AC7). Feedback mostly not followed: AC15 is still a delete-budget check although deletion is now out of scope; 15 criteria instead of about 7 (AC10, AC11, AC13, AC14 were not asked for); node criteria still describe the page in dashboard.test.js instead of the budget.js functions; AC4 says 'less than', so spending = budget is undefined; 'Charts' dropped from Out of scope. Better than a full ignore: only one delete row left and test names are unique. Buildable only with guesses: no return shapes, storage key or YYYY-MM format, and colours / 'error is shown' cannot be checked in plain node tests.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function saveBudget(storage, month, input) in mybudget/js/budget.js to save the monthly budget in localStorage, with the month as the key
3. Implement a function loadBudget(storage, month) in mybudget/js/budget.js to load the monthly budget from localStorage, using the selected month as the key
4. Implement a function monthSummary(storage, month) in mybudget/js/budget.js that returns income, spending, budget, remaining budget (budget minus spending), and status
5. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
6. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
7. Ensure that the dashboard updates automatically when an income or expense is added
8. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page | The user enters a budget for that month | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The Dashboard page is displayed for a selected month | The user has entered income and expenses for that month | The Dashboard shows the income, spending, budget, and remaining budget for the selected month | `mybudget/tests/dashboard.test.js::Dashboard shows the correct numbers for the selected month` |
| AC3 | The Dashboard page is displayed for a selected month with no budget set | The user has entered income and expenses for that month | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when no budget is set` |
| AC4 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is less than the budget | The Dashboard shows 'Inden for budget' in green as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Inden for budget' in green when spending is less than the budget` |
| AC5 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is greater than the budget | The Dashboard shows 'Over budget' in red as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Over budget' in red when spending is greater than the budget` |
| AC6 | The user adds a new income or expense for the selected month | The Dashboard is displayed for the selected month | The Dashboard updates automatically to show the new income, spending, and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when a new income or expense is added` |
| AC7 | The Dashboard page is displayed for a selected month | The user selects a different month | The Dashboard updates to show data for the newly selected month | `mybudget/tests/dashboard.test.js::Dashboard updates when a different month is selected` |
| AC8 | The user enters a budget for a month | The budget is invalid (e.g., less than zero or not in Danish format) | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::Invalid budget is not saved and an error is shown` |
| AC9 | The Dashboard page is displayed for a selected month | The user has not entered any income or expenses for that month | The Dashboard shows zero for income and spending | `mybudget/tests/dashboard.test.js::Dashboard shows zero for income and spending when no data is present` |
| AC10 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and no expenses | The Dashboard shows the budget as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows the budget as the remaining budget when no expenses are present` |
| AC11 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses equal to the budget | The Dashboard shows zero as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero as the remaining budget when expenses equal the budget` |
| AC12 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses exceed the budget | The Dashboard shows a negative number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a negative number as the remaining budget when expenses exceed the budget` |
| AC13 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses are less than the budget | The Dashboard shows a positive number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a positive number as the remaining budget when expenses are less than the budget` |
| AC14 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is updated | The Dashboard updates to show the new budget and recalculates the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when the budget is changed` |
| AC15 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | manual: The user sees 'Intet budget sat' as the status on the Dashboard page |

### Test plan
Create mybudget/tests/dashboard.test.js and mybudget/tests/budget.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Deleting a budget

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._


---

# S02 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 1 · **Buildable:** 1 · **Note:** Short, deletion removed, and criteria call the functions with concrete values ('2026-12', '10000,00'). But no criterion for 'Over budget', choosing a month, update on new income/expense, or the two requested edge cases (no data = 0, negative remaining); month chooser is not required. AC5-AC7 call monthSummary while the Then is 'The Dashboard shows...' and they sit in dashboard.test.js; mybudget/js/budget.js is never named; invalid input covers only 'invalid'. The agent must guess the module path and the return shape.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function to save the monthly budget in localStorage, with the month as the key
3. Implement a function to load the monthly budget from localStorage, using the selected month as the key
4. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
5. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
6. Ensure that the dashboard updates automatically when an income or expense is added
7. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page | `saveBudget(storage, '2026-12', '10000,00')` | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The user enters an invalid budget | `saveBudget(storage, '2026-12', 'invalid')` | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::budget is not saved if invalid` |
| AC3 | A budget is saved for '2026-12' | `loadBudget(storage, '2026-12')` | The budget for '2026-12' is returned | `mybudget/tests/budget.test.js::loadBudget returns the correct budget for a given month` |
| AC4 | No budget is saved for '2026-12' | `loadBudget(storage, '2026-12')` | undefined is returned | `mybudget/tests/budget.test.js::loadBudget returns undefined if no budget is set for a month` |
| AC5 | The Dashboard page is displayed for a selected month | `monthSummary(storage, '2026-12')` | The Dashboard shows the income, spending, budget, and remaining budget for the selected month | `mybudget/tests/dashboard.test.js::Dashboard shows the correct numbers for the selected month` |
| AC6 | The Dashboard page is displayed for a selected month with no budget set | `monthSummary(storage, '2026-12')` | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when no budget is set` |
| AC7 | The Dashboard page is displayed for a selected month with a budget set | `monthSummary(storage, '2026-12')` | The Dashboard shows 'Inden for budget' in green as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Inden for budget' in green when spending is less than or equal to the budget` |
| AC8 | MyBudget is open in the browser | The user enters a budget for that month | The Dashboard updates to show the new budget and recalculates the remaining budget | manual: in the browser |

### Test plan
Create mybudget/tests/budget.test.js and mybudget/tests/dashboard.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed), #91 (closed), #96 (closed), #102 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts
- Deleting a budget

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._


---

# S03 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 1 · **Buildable:** 2 · **Note:** Closest to the feedback: budget.js with the three functions, every node criterion in budget.test.js, correct status rule including spending = budget, full invalid list, unique names, no deletion. Missing: month chooser / current-month default is never required; no criterion for choosing a month or for update on new income/expense; both requested edge cases (no data = 0, negative remaining) are absent. Small extras: 'error message is shown' in a function test and 'in green/red' in test names. YYYY-MM and return shapes are not stated, but an agent can build and test it as written.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function to save the monthly budget in localStorage, with the month as the key
3. Implement a function to load the monthly budget from localStorage, using the selected month as the key
4. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
5. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
6. Ensure that the dashboard updates automatically when an income or expense is added
7. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)
8. Create a new module 'mybudget/js/budget.js' with the following functions: saveBudget(storage, month, input), loadBudget(storage, month), and monthSummary(storage, month)

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page and enters a valid budget | `saveBudget(storage, month, input)` | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The user selects a month on the Dashboard page and enters an invalid budget (e.g., empty, not a number, zero or negative) | `saveBudget(storage, month, input)` | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::budget is not saved if invalid` |
| AC3 | A budget is saved for a specific month | `loadBudget(storage, month)` | The function returns the budget for the selected month | `mybudget/tests/budget.test.js::loadBudget returns the correct budget for the selected month` |
| AC4 | The user has entered income and expenses for the selected month and a budget is set | `monthSummary(storage, month)` | The function returns income, spending, budget, and remaining budget for the selected month | `mybudget/tests/budget.test.js::monthSummary returns income, spending, budget, and remaining budget for the selected month` |
| AC5 | No budget is set for the selected month | `monthSummary(storage, month)` | The function returns 'Intet budget sat' as the status | `mybudget/tests/budget.test.js::monthSummary returns 'Intet budget sat' if no budget is set for the selected month` |
| AC6 | The selected month has a budget and spending is less than or equal to the budget | `monthSummary(storage, month)` | The function returns 'Inden for budget' as the status | `mybudget/tests/budget.test.js::monthSummary returns 'Inden for budget' in green when spending is less than or equal to the budget` |
| AC7 | The selected month has a budget and spending is greater than the budget | `monthSummary(storage, month)` | The function returns 'Over budget' as the status | `mybudget/tests/budget.test.js::monthSummary returns 'Over budget' in red when spending is greater than the budget` |
| AC8 | MyBudget is open in the browser | The user enters a budget for the selected month | The Dashboard updates to show the new budget and recalculates the remaining budget | manual: in the browser |

### Test plan
Create mybudget/tests/budget.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed), #91 (closed), #96 (closed), #102 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts
- Deleting a budget

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._


---

# S04 (revision 1)

**Idea:** 2 · **Scope:** 2 · **Buildable:** 1 · **Note:** Faithful to the issue with nothing added; status rule is right (spending <= budget is within). Criteria lack 'Inden for budget', replacing an old budget and invalid amounts. No function names or signatures; criteria describe the rendered page and colours but are checked by node tests without a DOM, and 'the dashboard is reloaded' is vague, so the agent has to invent the testable API.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview.
**Why.** The user can see at a glance whether the month is within budget.

### Context
The task is a product task related to the 'mybudget' app.

### Requirements
1. Add a form to the Dashboard page for selecting a month (starts with the current month).
2. Add a field to enter a total budget for the selected month. The budget is stored in localStorage with a key based on the selected month (e.g., 'budget-2025-04').
3. Display four numbers on the Dashboard for the selected month: income, spending, budget, and remaining budget (budget minus spending).
4. Display a status message: 'Inden for budget' in green if spending is less than or equal to the budget, 'Over budget' in red if spending is greater than the budget, and 'Intet budget sat' if no budget is set for the month.
5. Ensure all amounts follow the same rules as income: greater than zero, kroner with two decimals, and Danish format (reuse existing validation code).
6. Create a new module 'mybudget/js/dashboard.js' to handle the logic for displaying and updating the dashboard data.
7. Create a new test file 'mybudget/tests/dashboard.test.js' to test the dashboard logic using node:test and node:assert/strict.

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page. | The dashboard is rendered. | The dashboard displays data for the selected month only. | `mybudget/tests/dashboard.test.js::dashboard shows data for the selected month` |
| AC2 | A budget is set for a month. | The dashboard is rendered for that month. | The dashboard displays the budget and calculates the remaining budget correctly. | `mybudget/tests/dashboard.test.js::remaining budget is calculated correctly` |
| AC3 | The spending for a month is greater than the budget. | The dashboard is rendered for that month. | The status is 'Over budget' and displayed in red. | `mybudget/tests/dashboard.test.js::status is 'Over budget' when spending exceeds budget` |
| AC4 | No budget is set for a month. | The dashboard is rendered for that month. | The status is 'Intet budget sat'. | `mybudget/tests/dashboard.test.js::status is 'Intet budget sat' when no budget is set` |
| AC5 | An income or expense is added for a month. | The dashboard is reloaded. | The dashboard updates to reflect the new income or expense. | `mybudget/tests/dashboard.test.js::dashboard updates when income or expense is added` |
| AC6 | A user enters a budget for a month. | The budget is saved to localStorage. | The budget is stored with a key based on the selected month. | `mybudget/tests/dashboard.test.js::budget is saved with the correct key in localStorage` |

### Test plan
Create 'mybudget/tests/dashboard.test.js' and run 'node --test 'mybudget/tests/**/*.test.js''

### Dependencies
#85 (closed), #91 (closed), #96 (closed), #102 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is manageable as a single unit. Ensure that the new module and test file are created with the correct structure and that the existing validation code is reused for formatting amounts.
_The AI advises; only Jacob sets `Approved`._


---

# S05 (revision 1)

**Idea:** 2 · **Scope:** 2 · **Buildable:** 1 · **Note:** Restates every task and all five acceptance criteria, plus invalid input; nothing added. Not buildable without choices: no module or function names, no storage key, 'dropdown or calendar' left open, AC1 has the same Given and When, AC4 packs three status cases into one test, and all checks are page-level in a node test file.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview.
**Why.** The user can see at a glance whether the month is within budget.

### Context
This is a product task for mybudget, a simple personal budget web app in HTML, CSS and vanilla JavaScript (ES modules).

### Requirements
1. On the Dashboard page, a dropdown or calendar control allows the user to choose a month. It starts at the current month.
2. A field allows the user to enter a total budget for the chosen month. Each month has its own budget, saved in localStorage. Entering a new budget for a month replaces the old one.
3. For the chosen month, the dashboard displays four numbers: income, spending, budget, and remaining budget (budget minus spending).
4. The dashboard displays a status: 'Inden for budget' in green if spending is less than or equal to the budget, 'Over budget' in red if spending is greater than the budget, and 'Intet budget sat' if the month has no budget.
5. Amounts follow the same rules as income: greater than zero, kroner with two decimals, Danish format (reuse the existing code).
6. The dashboard updates when an income or expense is added.

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month from the dropdown or calendar control on the Dashboard page. | The user selects a month. | The dashboard displays data for the selected month only. | `mybudget/tests/dashboard.test.js::dashboard shows only data for the chosen month` |
| AC2 | The user enters a budget for a month. | The user submits the budget for the selected month. | The budget is saved in localStorage for that month. | `mybudget/tests/dashboard.test.js::budget is saved in localStorage for the selected month` |
| AC3 | The dashboard displays data for the selected month. | The dashboard calculates the remaining budget. | The remaining budget is calculated as budget minus spending. | `mybudget/tests/dashboard.test.js::remaining budget is calculated correctly` |
| AC4 | The dashboard displays data for the selected month. | The dashboard checks the status based on the budget and spending. | The status is 'Inden for budget' in green if spending is less than or equal to the budget, 'Over budget' in red if spending is greater than the budget, and 'Intet budget sat' if the month has no budget. | `mybudget/tests/dashboard.test.js::status is green, red, or 'Intet budget sat' based on budget and spending` |
| AC5 | An income or expense is added for the selected month. | The income or expense is saved. | The dashboard updates to reflect the new income or expense. | `mybudget/tests/dashboard.test.js::dashboard updates when an income or expense is added` |
| AC6 | The user enters a budget for a month. | The user enters a budget with invalid formatting. | The input is rejected with an error message. | `mybudget/tests/dashboard.test.js::invalid budget input is rejected with an error message` |

### Test plan
Create mybudget/tests/dashboard.test.js and run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts (next issue)

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is manageable as a single unit. If the dashboard logic becomes complex, consider splitting it into smaller modules for income, expenses, and budget calculations.
_The AI advises; only Jacob sets `Approved`._


---

# S06 (revision 1)

**Idea:** 1 · **Scope:** 1 · **Buildable:** 1 · **Note:** Concrete function-level criteria with exact values, but the amount rules (greater than zero, Danish format, reuse) are dropped and the examples use '5000.00'; AC5 (remaining = 0 when budget is 0) contradicts 'budget minus spending'; no check for 'Intet budget sat', spending = budget, or income/spending totals per month - the month logic sits in one manual line. Creating dashboard.html is fine, since the Dashboard page does not exist yet. Functions use the global localStorage, which node tests must stub. Constraints are partly duplicated.

## Spec for #107: Dashboard with monthly budget overview

**Goal.** Bring income, expenses, and the budget together in one overview to show whether the month is within budget.
**Why.** The user can see at a glance whether the month is within budget.

### Context
The Dashboard page is part of the MyBudget app, which uses localStorage for data storage and has no backend or external APIs.

### Requirements
1. A new module 'budget.js' in mybudget/js/ with functions to manage the monthly budget.
2. A new test file 'budget.test.js' in mybudget/tests/ for unit tests.
3. A new page 'dashboard.html' in mybudget/ with a sidebar and a dashboard layout.
4. The dashboard must allow the user to select a month (default is current month).
5. The dashboard must display the total income, total expenses, budget, and remaining budget for the selected month.
6. The dashboard must display the status: 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set.
7. The dashboard must update automatically when an income or expense is added.
8. The budget for a month is stored in localStorage and can be updated.

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.
- No backend or external APIs.
- No build step or npm packages.
- No login or user accounts.
- No charts (handled in a future issue).

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | localStorage.getItem('budget-2025-01') returns null | `getBudget('2025-01')` | null | `mybudget/tests/budget.test.js::getBudget for a month with no budget returns null` |
| AC2 | localStorage.getItem('budget-2025-01') returns '5000.00' | `getBudget('2025-01')` | 5000.00 | `mybudget/tests/budget.test.js::getBudget for a month with a budget returns the budget` |
| AC3 | localStorage.getItem('budget-2025-01') returns null | `setBudget('2025-01', 6000.00)` | localStorage.getItem('budget-2025-01') returns '6000.00' | `mybudget/tests/budget.test.js::setBudget saves the budget for a month in localStorage` |
| AC4 | budget is 5000.00, expenses is 3000.00 | `calculateRemainingBudget(5000.00, 3000.00)` | 2000.00 | `mybudget/tests/budget.test.js::calculateRemainingBudget returns budget minus expenses` |
| AC5 | budget is 0, expenses is 3000.00 | `calculateRemainingBudget(0, 3000.00)` | 0 | `mybudget/tests/budget.test.js::calculateRemainingBudget returns 0 if budget is 0` |
| AC6 | budget is 5000.00, expenses is 3000.00 | `getStatus(5000.00, 3000.00)` | 'Inden for budget' | `mybudget/tests/budget.test.js::getStatus returns 'Inden for budget' when expenses are less than budget` |
| AC7 | budget is 5000.00, expenses is 6000.00 | `getStatus(5000.00, 6000.00)` | 'Over budget' | `mybudget/tests/budget.test.js::getStatus returns 'Over budget' when expenses are greater than budget` |
| AC8 | MyBudget is open in the browser | Open the Dashboard page and select a month. | The dashboard displays the selected month and updates when incomes or expenses are added. | manual: in the browser |

### Test plan
Add 'budget.test.js' to mybudget/tests/ and implement the unit checks listed above. Run: `node --test 'mybudget/tests/**/*.test.js'`

### Dependencies
#85 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: The task is manageable as a medium-sized task. Ensure that the 'budget.js' module is well-structured and that the dashboard page is integrated with the existing app logic.
_The AI advises; only Jacob sets `Approved`._


---

# S07 (revision 1)

**Idea:** 2 · **Scope:** 1 · **Buildable:** 1 · **Note:** All five issue criteria are covered, plus validation and switching month; correct status rule; unique test names. Dropped: 'starts at the current month' and 'reuse the existing code' (validation goes into the new budget.js instead). Context mentions Chart.js, which does not fit 'no CDN/npm'. No function names; page-level criteria ('in red', 'Dashboard is reloaded') in a node test file, so the agent must design the API itself.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview.
**Why.** The user can see at a glance whether the month is within budget.

### Context
The app has a sidebar with Dashboard, Indtægter, Udgifter and Kategorier. The Dashboard page shows the selected month. The app uses localStorage for data storage and Chart.js for charts (but not for this task).

### Requirements
1. Add a form to the Dashboard page for selecting a month and entering a total budget for that month.
2. Save the budget for the selected month in localStorage, replacing any existing budget for that month.
3. Display four numbers on the Dashboard for the selected month: income, spending, budget, and remaining budget (budget minus spending).
4. Display a status message: 'Inden for budget' in green if spending is less than or equal to the budget, 'Over budget' in red if spending is greater than the budget, and 'Intet budget sat' if no budget is set for the month.
5. Ensure all amounts are formatted as kroner with two decimals and follow Danish formatting rules.
6. Create a new module mybudget/js/budget.js to handle budget-related logic, including calculations and validation.
7. Create a new test file mybudget/tests/budget.test.js to test the budget module's functionality.
8. Ensure the Dashboard updates automatically when an income or expense is added.

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.
- Only add or change files under mybudget/.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month and enters a budget for that month. | The user submits the form on the Dashboard page. | The budget for the selected month is saved in localStorage and replaces any existing budget for that month. | `mybudget/tests/budget.test.js::budget is saved for the selected month` |
| AC2 | The Dashboard page is loaded with a selected month. | The user has entered income and expenses for that month. | The Dashboard displays the income, spending, budget, and remaining budget for the selected month. | `mybudget/tests/budget.test.js::Dashboard displays income, spending, budget, and remaining budget` |
| AC3 | The selected month has a budget set. | The user's spending for the month exceeds the budget. | The Dashboard displays the status 'Over budget' in red. | `mybudget/tests/budget.test.js::Status is 'Over budget' in red when spending exceeds budget` |
| AC4 | The selected month has a budget set. | The user's spending for the month is less than or equal to the budget. | The Dashboard displays the status 'Inden for budget' in green. | `mybudget/tests/budget.test.js::Status is 'Inden for budget' in green when spending is within budget` |
| AC5 | The selected month has no budget set. | The Dashboard is loaded. | The Dashboard displays the status 'Intet budget sat'. | `mybudget/tests/budget.test.js::Status is 'Intet budget sat' when no budget is set` |
| AC6 | The user adds a new income or expense for the selected month. | The Dashboard is reloaded. | The Dashboard updates to reflect the new income or expense. | `mybudget/tests/budget.test.js::Dashboard updates when income or expense is added` |
| AC7 | The user enters a budget for a month. | The budget is validated. | The budget is only accepted if it is greater than zero and formatted correctly (kroner with two decimals). | `mybudget/tests/budget.test.js::Budget is validated to be greater than zero and formatted correctly` |
| AC8 | The Dashboard is loaded with a selected month. | The user selects a different month. | The Dashboard updates to show data for the new selected month. | `mybudget/tests/budget.test.js::Dashboard updates when a different month is selected` |

### Test plan
Create mybudget/js/budget.js and mybudget/tests/budget.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'.

### Dependencies
#85 (closed), #91 (closed), #96 (closed), #102 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is manageable as a single unit. Ensure that the budget module is well-structured and that the tests cover all edge cases, such as invalid budget inputs and month selection.
_The AI advises; only Jacob sets `Approved`._


---

# S08 (revision 1)

**Idea:** 2 · **Scope:** 1 · **Buildable:** 1 · **Note:** Understands the feature and the status rule. Scope drifts: 15 criteria where AC10-AC15 repeat AC2, AC3 and AC5; adds 'or modified'; month chooser / current-month default is not required (only AC6). Every Given is the same boilerplate; no module or function is named; every check is UI-level in budget.test.js, so the agent must guess the API.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview.
**Why.** The user can see at a glance whether the month is within budget.

### Context
The task is a product task related to the mybudget web app.

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget.
2. Save the monthly budget in localStorage, with the key being the month (e.g., '2025-04').
3. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending).
4. Display a status message: 'Inden for budget' in green if spending is less than or equal to the budget, 'Over budget' in red if spending is greater than the budget, and 'Intet budget sat' if no budget is set for the month.
5. Ensure that the dashboard updates automatically when an income or expense is added or modified.
6. Use the same validation rules for amounts as used for income (greater than zero, kroner with two decimals, Danish format).

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user is on the Dashboard page and selects a month. | The user enters a budget for that month. | The budget is saved in localStorage under the selected month's key, and the dashboard displays the new budget value for that month. | `mybudget/tests/budget.test.js::budget is saved in localStorage with the correct key` |
| AC2 | The Dashboard page is open and a month is selected. | The user adds an income or expense for that month. | The dashboard updates to show the new income, spending, and remaining budget values. | `mybudget/tests/budget.test.js::dashboard updates when income or expense is added` |
| AC3 | The Dashboard page is open and a month is selected. | The month has no budget set. | The status message 'Intet budget sat' is displayed in the dashboard. | `mybudget/tests/budget.test.js::status is 'Intet budget sat' when no budget is set` |
| AC4 | The Dashboard page is open and a month is selected. | The spending for the month is less than or equal to the budget. | The status message 'Inden for budget' is displayed in green. | `mybudget/tests/budget.test.js::status is 'Inden for budget' in green when spending is within budget` |
| AC5 | The Dashboard page is open and a month is selected. | The spending for the month is greater than the budget. | The status message 'Over budget' is displayed in red. | `mybudget/tests/budget.test.js::status is 'Over budget' in red when spending exceeds budget` |
| AC6 | The Dashboard page is open and a month is selected. | The user selects a different month. | The dashboard displays data for the newly selected month. | `mybudget/tests/budget.test.js::dashboard shows data for the selected month` |
| AC7 | The Dashboard page is open and a month is selected. | The user enters an invalid amount (e.g., negative or non-numeric). | The input is not accepted, and the user is notified of the error. | `mybudget/tests/budget.test.js::invalid amount input is rejected` |
| AC8 | The Dashboard page is open and a month is selected. | The user enters a valid amount for the budget. | The amount is formatted in Danish kroner with two decimals. | `mybudget/tests/budget.test.js::budget amount is formatted correctly` |
| AC9 | The Dashboard page is open and a month is selected. | The user enters a budget for a month that already has one. | The old budget is replaced with the new one. | `mybudget/tests/budget.test.js::existing budget is replaced with new one` |
| AC10 | The Dashboard page is open and a month is selected. | The user selects a month that has a budget set. | The budget value is displayed in the dashboard. | `mybudget/tests/budget.test.js::budget value is displayed for selected month` |
| AC11 | The Dashboard page is open and a month is selected. | The user selects a month that has no budget set. | The budget value is not displayed, and the status message 'Intet budget sat' is shown. | `mybudget/tests/budget.test.js::no budget value is displayed when no budget is set` |
| AC12 | The Dashboard page is open and a month is selected. | The user selects a month that has a budget set and adds an expense that exceeds the budget. | The status message 'Over budget' is displayed in red. | `mybudget/tests/budget.test.js::status is 'Over budget' in red when expense exceeds budget` |
| AC13 | The Dashboard page is open and a month is selected. | The user selects a month that has a budget set and adds an income. | The dashboard updates to show the new income, spending, and remaining budget values. | `mybudget/tests/budget.test.js::dashboard updates when income is added` |
| AC14 | The Dashboard page is open and a month is selected. | The user selects a month that has a budget set and adds an expense. | The dashboard updates to show the new income, spending, and remaining budget values. | `mybudget/tests/budget.test.js::dashboard updates when expense is added` |
| AC15 | The Dashboard page is open and a month is selected. | The user selects a month that has a budget set and adds an income and an expense. | The dashboard updates to show the new income, spending, and remaining budget values. | `mybudget/tests/budget.test.js::dashboard updates when income and expense are added` |

### Test plan
Create mybudget/tests/budget.test.js and run 'node --test 'mybudget/tests/**/*.test.js''

### Dependencies
#85 (closed), #91 (closed), #96 (closed), #102 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is manageable as a single unit. If the implementation becomes too complex, consider splitting it into smaller tasks, such as one for the budget input and saving, and another for the dashboard display and status calculation.
_The AI advises; only Jacob sets `Approved`._


---

# S09 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 0 · **Buildable:** 0 · **Note:** Feedback points 1 and 2 ignored: AC15-AC20 (deleting a budget) are all still there while 'Deleting a budget' is listed as out of scope; 21 criteria; duplicate test names (AC15/AC18, AC17/AC20); AC16 ('shows zero') contradicts AC17 ('does not show'). Node criteria are still about the page; AC4 says 'less than', so spending = budget is undefined; month chooser never required. Only requirements 2-4 and 9 reflect the feedback. An agent cannot satisfy this without asking.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function `saveBudget(storage, month, input)` in mybudget/js/budget.js to save the monthly budget in localStorage, with the month as the key
3. Implement a function `loadBudget(storage, month)` in mybudget/js/budget.js to load the monthly budget from localStorage, using the selected month as the key
4. Implement a function `monthSummary(storage, month)` in mybudget/js/budget.js that returns income, spending, budget, remaining, and status for the selected month
5. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
6. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
7. Ensure that the dashboard updates automatically when an income or expense is added
8. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)
9. If the budget is invalid (empty, not a number, zero or negative), it is not saved and an error message is shown to the user

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page | The user enters a budget for that month | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The Dashboard page is displayed for a selected month | The user has entered income and expenses for that month | The Dashboard shows the income, spending, budget, and remaining budget for the selected month | `mybudget/tests/dashboard.test.js::Dashboard shows the correct numbers for the selected month` |
| AC3 | The Dashboard page is displayed for a selected month with no budget set | The user has entered income and expenses for that month | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when no budget is set` |
| AC4 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is less than the budget | The Dashboard shows 'Inden for budget' in green as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Inden for budget' in green when spending is less than the budget` |
| AC5 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is greater than the budget | The Dashboard shows 'Over budget' in red as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Over budget' in red when spending is greater than the budget` |
| AC6 | The user adds a new income or expense for the selected month | The Dashboard is displayed for the selected month | The Dashboard updates automatically to show the new income, spending, and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when a new income or expense is added` |
| AC7 | The Dashboard page is displayed for a selected month | The user selects a different month | The Dashboard updates to show data for the newly selected month | `mybudget/tests/dashboard.test.js::Dashboard updates when a different month is selected` |
| AC8 | The user enters a budget for a month | The budget is invalid (e.g., less than zero or not in Danish format) | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::Invalid budget is not saved and an error is shown` |
| AC9 | The Dashboard page is displayed for a selected month | The user has not entered any income or expenses for that month | The Dashboard shows zero for income and spending | `mybudget/tests/dashboard.test.js::Dashboard shows zero for income and spending when no data is present` |
| AC10 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and no expenses | The Dashboard shows the budget as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows the budget as the remaining budget when no expenses are present` |
| AC11 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses equal to the budget | The Dashboard shows zero as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero as the remaining budget when expenses equal the budget` |
| AC12 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses exceed the budget | The Dashboard shows a negative number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a negative number as the remaining budget when expenses exceed the budget` |
| AC13 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses are less than the budget | The Dashboard shows a positive number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a positive number as the remaining budget when expenses are less than the budget` |
| AC14 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is updated | The Dashboard updates to show the new budget and recalculates the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when the budget is changed` |
| AC15 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when the budget is deleted` |
| AC16 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard updates to show zero for the budget and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero for the budget and remaining budget when the budget is deleted` |
| AC17 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard does not show the budget or remaining budget in the calculations | `mybudget/tests/dashboard.test.js::Dashboard does not show the budget or remaining budget when the budget is deleted` |
| AC18 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when the budget is deleted` |
| AC19 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard updates to show the income and expenses without the budget | `mybudget/tests/dashboard.test.js::Dashboard shows income and expenses without the budget when the budget is deleted` |
| AC20 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard does not show the budget or remaining budget in the calculations | `mybudget/tests/dashboard.test.js::Dashboard does not show the budget or remaining budget when the budget is deleted` |
| AC21 | The user selects a month on the Dashboard page | The user enters a budget for that month | The Dashboard updates to show the new budget and recalculates the remaining budget | manual: The user sees the new budget and remaining budget on the Dashboard page |

### Test plan
Create mybudget/tests/dashboard.test.js and mybudget/tests/budget.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed), #96 (closed), #102 (closed)

### Out of scope
- Deleting a budget
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._


---

# S10 (revision 1)

**Idea:** 2 · **Scope:** 1 · **Buildable:** 1 · **Note:** Function-level criteria with injected storage and example values, and it says the Dashboard page must be created, which is right since it does not exist yet (the path dashboard/index.html is given without mybudget/). Names income.js / expenses.js (not verified against the repo); AC4 makes calculateRemainingBudget return the status text; no criterion for spending = budget, replacing a budget, invalid amounts, or income/spending totals per month - month data and update exist only as requirement lines and one manual check. Return shape ('with green color') and storage key are undefined.

## Spec for #107: Dashboard for monthly budget overview

**Goal.** Bring income, expenses, and the budget together in one overview to show whether the month is within budget.
**Why.** The user can see at a glance whether the month is within budget.

### Context
The Dashboard page is part of the MyBudget app, which uses localStorage for data storage and has no backend or login.

### Requirements
1. A new module 'dashboard.js' in mybudget/js/ with functions to manage the budget for a month, including saving, loading, and calculating the remaining budget.
2. A new test file 'dashboard.test.js' in mybudget/tests/ to test the logic in 'dashboard.js'.
3. A new page 'dashboard/index.html' with a sidebar and a dashboard view for the monthly budget overview.
4. The dashboard page should allow the user to select a month (starting with the current month).
5. The dashboard should display four numbers: income, spending, budget, and remaining budget (budget minus spending).
6. The dashboard should show the status: 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if there is no budget for the month.
7. The dashboard should update automatically when an income or expense is added.
8. The dashboard should use the existing validation and formatting functions from 'income.js' and 'expenses.js' for amounts.

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.
- No backend or login features are added.
- No build step or npm packages are used.
- No charts are implemented (this is for a future issue).

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | Storage contains a budget for '2025-04'. | `loadBudget('2025-04', storage)` | Returns the budget value for '2025-04'. | `mybudget/tests/dashboard.test.js::Load budget for a month` |
| AC2 | Storage is empty. | `saveBudget('2025-04', 10000, storage)` | Storage now contains a budget for '2025-04' with value 10000. | `mybudget/tests/dashboard.test.js::Save budget for a month` |
| AC3 | Budget is 10000, spending is 8000. | `calculateRemainingBudget(10000, 8000)` | Returns 2000. | `mybudget/tests/dashboard.test.js::Calculate remaining budget` |
| AC4 | Budget is undefined, spending is 8000. | `calculateRemainingBudget(undefined, 8000)` | Returns 'Intet budget sat'. | `mybudget/tests/dashboard.test.js::Calculate remaining budget when no budget is set` |
| AC5 | Budget is 10000, spending is 8000. | `getBudgetStatus(10000, 8000)` | Returns 'Inden for budget' with green color. | `mybudget/tests/dashboard.test.js::Determine budget status when within budget` |
| AC6 | Budget is 10000, spending is 12000. | `getBudgetStatus(10000, 12000)` | Returns 'Over budget' with red color. | `mybudget/tests/dashboard.test.js::Determine budget status when over budget` |
| AC7 | Budget is undefined, spending is 8000. | `getBudgetStatus(undefined, 8000)` | Returns 'Intet budget sat' with no color. | `mybudget/tests/dashboard.test.js::Determine budget status when no budget is set` |
| AC8 | MyBudget is open in the browser | Open the Dashboard page and select a month. | The dashboard shows the selected month and allows the user to enter a budget. | manual: in the browser |

### Test plan
dashboard.test.js Run: `node --test 'mybudget/tests/**/*.test.js'`

### Dependencies
#85 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: The task is manageable as a medium-sized task. Ensure that the 'dashboard.js' module is well-structured and that the 'dashboard.test.js' file covers all the required logic.
_The AI advises; only Jacob sets `Approved`._


---

# S11 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 0 · **Buildable:** 1 · **Note:** Month chooser and current-month default are never required (only implied by AC7). Feedback mostly not followed: AC15 is still a delete-budget check although deletion is now out of scope; 15 criteria instead of about 7 (AC10, AC11, AC13, AC14 were not asked for); node criteria still describe the page in dashboard.test.js instead of the budget.js functions; AC4 says 'less than', so spending = budget is undefined; 'Charts' dropped from Out of scope. Better than a full ignore: only one delete row left, test names are unique, and requirements 2-4 give the right signatures. Buildable only with guesses: no storage key or YYYY-MM format, and colours / 'error is shown' cannot be checked in plain node tests.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function saveBudget(storage, month, input) in mybudget/js/budget.js that saves the budget for the given month in localStorage, replacing any existing budget for that month
3. Implement a function loadBudget(storage, month) in mybudget/js/budget.js that loads the budget for the given month from localStorage
4. Implement a function monthSummary(storage, month) in mybudget/js/budget.js that returns an object with income, spending, budget, remaining, and status for the selected month
5. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
6. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
7. Ensure that the dashboard updates automatically when an income or expense is added
8. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page | The user enters a budget for that month | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The Dashboard page is displayed for a selected month | The user has entered income and expenses for that month | The Dashboard shows the income, spending, budget, and remaining budget for the selected month | `mybudget/tests/dashboard.test.js::Dashboard shows the correct numbers for the selected month` |
| AC3 | The Dashboard page is displayed for a selected month with no budget set | The user has entered income and expenses for that month | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when no budget is set` |
| AC4 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is less than the budget | The Dashboard shows 'Inden for budget' in green as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Inden for budget' in green when spending is less than the budget` |
| AC5 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is greater than the budget | The Dashboard shows 'Over budget' in red as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Over budget' in red when spending is greater than the budget` |
| AC6 | The user adds a new income or expense for the selected month | The Dashboard is displayed for the selected month | The Dashboard updates automatically to show the new income, spending, and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when a new income or expense is added` |
| AC7 | The Dashboard page is displayed for a selected month | The user selects a different month | The Dashboard updates to show data for the newly selected month | `mybudget/tests/dashboard.test.js::Dashboard updates when a different month is selected` |
| AC8 | The user enters a budget for a month | The budget is invalid (e.g., less than zero or not in Danish format) | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::Invalid budget is not saved and an error is shown` |
| AC9 | The Dashboard page is displayed for a selected month | The user has not entered any income or expenses for that month | The Dashboard shows zero for income and spending | `mybudget/tests/dashboard.test.js::Dashboard shows zero for income and spending when no data is present` |
| AC10 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and no expenses | The Dashboard shows the budget as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows the budget as the remaining budget when no expenses are present` |
| AC11 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses equal to the budget | The Dashboard shows zero as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero as the remaining budget when expenses equal the budget` |
| AC12 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses exceed the budget | The Dashboard shows a negative number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a negative number as the remaining budget when expenses exceed the budget` |
| AC13 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses are less than the budget | The Dashboard shows a positive number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a positive number as the remaining budget when expenses are less than the budget` |
| AC14 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is updated | The Dashboard updates to show the new budget and recalculates the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when the budget is changed` |
| AC15 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | manual: The user sees 'Intet budget sat' as the status when the budget is deleted |

### Test plan
Create mybudget/tests/dashboard.test.js and mybudget/tests/budget.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed)

### Out of scope
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Deleting a budget

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._


---

# S12 (revision 2, after Jacob's feedback)

**Idea:** 1 · **Scope:** 0 · **Buildable:** 0 · **Note:** Feedback points 1 and 2 ignored: AC15-AC20 (deleting a budget) are all still there while 'Deleting a budget' is listed as out of scope; 21 criteria; duplicate test names (AC15/AC18, AC17/AC20); AC16 ('shows zero') contradicts AC17 ('does not show'). Node criteria are still about the page; AC4 says 'less than', so spending = budget is undefined; month chooser never required. Only requirements 2-4 and 9 reflect the feedback. An agent cannot satisfy this without asking.

## Spec for #107: Monthly budget and dashboard

**Goal.** Bring income, expenses and the budget together in one overview
**Why.** The user can see at a glance whether the month is within budget

### Context
The task is a product task related to the mybudget app

### Requirements
1. Add a budget input field to the Dashboard page for entering a monthly budget
2. Implement a function `saveBudget(storage, month, input)` in mybudget/js/budget.js to save the monthly budget in localStorage, with the month as the key
3. Implement a function `loadBudget(storage, month)` in mybudget/js/budget.js to load the monthly budget from localStorage, using the selected month as the key
4. Implement a function `monthSummary(storage, month)` in mybudget/js/budget.js that returns income, spending, budget, remaining, and status for the selected month
5. Display four numbers on the Dashboard: income, spending, budget, and remaining budget (budget minus spending)
6. Display the status as 'Inden for budget' in green, 'Over budget' in red, or 'Intet budget sat' if no budget is set for the month
7. Ensure that the dashboard updates automatically when an income or expense is added
8. Validate that the budget is greater than zero, in kroner with two decimals, and in Danish format (reuse existing validation code)
9. An invalid budget (empty, not a number, zero or negative) is not saved

### Constraints
- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN.
- Do not modify anything under factory/ or .github/.
- Do not change existing tests; add new ones.

### Acceptance criteria
| ID | Given | When | Then | Checked by |
|----|-------|------|------|-----------|
| AC1 | The user selects a month on the Dashboard page | The user enters a budget for that month | The budget is saved in localStorage with the month as the key and replaces any existing budget for that month | `mybudget/tests/budget.test.js::budget is saved with the correct month as the key` |
| AC2 | The Dashboard page is displayed for a selected month | The user has entered income and expenses for that month | The Dashboard shows the income, spending, budget, and remaining budget for the selected month | `mybudget/tests/dashboard.test.js::Dashboard shows the correct numbers for the selected month` |
| AC3 | The Dashboard page is displayed for a selected month with no budget set | The user has entered income and expenses for that month | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when no budget is set` |
| AC4 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is less than the budget | The Dashboard shows 'Inden for budget' in green as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Inden for budget' in green when spending is less than the budget` |
| AC5 | The Dashboard page is displayed for a selected month with a budget set | The user has entered income and expenses for that month, and the spending is greater than the budget | The Dashboard shows 'Over budget' in red as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Over budget' in red when spending is greater than the budget` |
| AC6 | The user adds a new income or expense for the selected month | The Dashboard is displayed for the selected month | The Dashboard updates automatically to show the new income, spending, and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when a new income or expense is added` |
| AC7 | The Dashboard page is displayed for a selected month | The user selects a different month | The Dashboard updates to show data for the newly selected month | `mybudget/tests/dashboard.test.js::Dashboard updates when a different month is selected` |
| AC8 | The user enters a budget for a month | The budget is invalid (e.g., less than zero or not in Danish format) | The budget is not saved and an error message is shown to the user | `mybudget/tests/budget.test.js::Invalid budget is not saved and an error is shown` |
| AC9 | The Dashboard page is displayed for a selected month | The user has not entered any income or expenses for that month | The Dashboard shows zero for income and spending | `mybudget/tests/dashboard.test.js::Dashboard shows zero for income and spending when no data is present` |
| AC10 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and no expenses | The Dashboard shows the budget as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows the budget as the remaining budget when no expenses are present` |
| AC11 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses equal to the budget | The Dashboard shows zero as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero as the remaining budget when expenses equal the budget` |
| AC12 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses exceed the budget | The Dashboard shows a negative number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a negative number as the remaining budget when expenses exceed the budget` |
| AC13 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and expenses are less than the budget | The Dashboard shows a positive number as the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows a positive number as the remaining budget when expenses are less than the budget` |
| AC14 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is updated | The Dashboard updates to show the new budget and recalculates the remaining budget | `mybudget/tests/dashboard.test.js::Dashboard updates when the budget is changed` |
| AC15 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when the budget is deleted` |
| AC16 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard updates to show zero for the budget and remaining budget | `mybudget/tests/dashboard.test.js::Dashboard shows zero for the budget and remaining budget when the budget is deleted` |
| AC17 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard does not show the budget or remaining budget in the calculations | `mybudget/tests/dashboard.test.js::Dashboard does not show the budget or remaining budget when the budget is deleted` |
| AC18 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard shows 'Intet budget sat' as the status | `mybudget/tests/dashboard.test.js::Dashboard shows 'Intet budget sat' when the budget is deleted` |
| AC19 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard updates to show the income and expenses without the budget | `mybudget/tests/dashboard.test.js::Dashboard shows income and expenses without the budget when the budget is deleted` |
| AC20 | The Dashboard page is displayed for a selected month | The user has entered a budget for that month and the budget is deleted | The Dashboard does not show the budget or remaining budget in the calculations | `mybudget/tests/dashboard.test.js::Dashboard does not show the budget or remaining budget when the budget is deleted` |
| AC21 | The user selects a month on the Dashboard page | The user enters a budget for that month | The Dashboard updates to show the new budget and recalculates the remaining budget | manual: The user sees the new budget and remaining budget on the Dashboard page |

### Test plan
Create mybudget/tests/budget.test.js and mybudget/tests/dashboard.test.js. Run the test command: node --test 'mybudget/tests/**/*.test.js'

### Dependencies
#85 (closed), #96 (closed), #102 (closed)

### Out of scope
- Deleting a budget
- Budget per category
- Choosing the month on the Indtægter and Udgifter pages
- Charts

### Questions for Jacob
_None._

### Size and advice
Size: M. Advice: This task is of medium size and can be implemented in one go.
_The AI advises; only Jacob sets `Approved`._

