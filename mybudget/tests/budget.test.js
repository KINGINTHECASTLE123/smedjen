import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadBudgets, getBudget, setBudget, remainingBudget, budgetStatus, monthSummary,
  STORAGE_KEY, STATUS_WITHIN, STATUS_OVER, STATUS_NONE,
} from '../js/budget.js';
import { addIncome, loadIncomes } from '../js/income.js';
import { addExpense, loadExpenses } from '../js/expenses.js';
import { loadCategories } from '../js/categories.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

function summaryFor(storage, month) {
  return monthSummary({
    incomes: loadIncomes(storage),
    expenses: loadExpenses(storage),
    budgets: loadBudgets(storage),
  }, month);
}

// AC1
test('budget is saved per month in localStorage and a new one replaces the old', () => {
  const storage = memoryStorage();
  assert.deepEqual(setBudget(storage, '2026-12', '3000'), { ok: true, budget: 3000 });
  assert.equal(setBudget(storage, '2026-11', '2.500,50').ok, true);
  assert.equal(getBudget(storage, '2026-12'), 3000);
  assert.equal(getBudget(storage, '2026-11'), 2500.5);
  assert.equal(setBudget(storage, '2026-12', '4000').ok, true);
  assert.equal(getBudget(storage, '2026-12'), 4000);
  assert.equal(getBudget(storage, '2026-11'), 2500.5);
  assert.deepEqual(JSON.parse(storage.getItem(STORAGE_KEY)), { '2026-12': 4000, '2026-11': 2500.5 });
  assert.equal(getBudget(storage, '2027-01'), null);
});

// AC2
test('remaining budget is budget minus spending', () => {
  assert.equal(remainingBudget(3000, 2500), 500);
  assert.equal(remainingBudget(3000, 3000), 0);
  assert.equal(remainingBudget(3000, 3500), -500);
  assert.equal(remainingBudget(0.3, 0.1), 0.2);
});

// AC3 and AC6
test('status is within, over or no budget', () => {
  assert.equal(budgetStatus(3000, 2500), STATUS_WITHIN);
  assert.equal(budgetStatus(3000, 3000), 'Tæt på budget');
  assert.equal(budgetStatus(3000, 3500), STATUS_OVER);
  assert.equal(budgetStatus(null, 3500), STATUS_NONE);
  assert.equal(STATUS_WITHIN, 'Inden for budget');
  assert.equal(STATUS_OVER, 'Over budget');
  assert.equal(STATUS_NONE, 'Intet budget sat');
});

test('month summary uses only the chosen month', () => {
  const summary = monthSummary({
    incomes: [
      { amount: 20000, description: 'Løn', date: '2026-12-01' },
      { amount: 999, description: 'Andet', date: '2026-11-30' },
    ],
    expenses: [
      { amount: 2000, description: 'Husleje', date: '2026-12-02', category: 'Bolig' },
      { amount: 500, description: 'Mad', date: '2026-12-31', category: 'Mad' },
      { amount: 700, description: 'Tog', date: '2027-01-01', category: 'Transport' },
    ],
    budgets: { '2026-12': 3000, '2027-01': 1000 },
  }, '2026-12');
  assert.deepEqual(summary, {
    income: 20000, spending: 2500, budget: 3000, remaining: 500, status: STATUS_WITHIN,
  });
});

test('month summary without a budget has status "Intet budget sat"', () => {
  const summary = monthSummary({ incomes: [], expenses: [], budgets: {} }, '2026-12');
  assert.deepEqual(summary, {
    income: 0, spending: 0, budget: null, remaining: null, status: STATUS_NONE,
  });
});

// AC4
test('dashboard numbers update when an income or expense is added', () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  setBudget(storage, '2026-12', '3000');
  addExpense(storage, { amount: '2500', description: 'Husleje', date: '2026-12-01', category: 'Bolig' }, categories);
  let summary = summaryFor(storage, '2026-12');
  assert.equal(summary.spending, 2500);
  assert.equal(summary.remaining, 500);
  assert.equal(summary.status, STATUS_WITHIN);

  addExpense(storage, { amount: '500', description: 'Mad', date: '2026-12-05', category: 'Mad' }, categories);
  summary = summaryFor(storage, '2026-12');
  assert.equal(summary.remaining, 0);
  assert.equal(summary.status, 'Tæt på budget');

  addExpense(storage, { amount: '500', description: 'Tog', date: '2026-12-06', category: 'Transport' }, categories);
  summary = summaryFor(storage, '2026-12');
  assert.equal(summary.spending, 3500);
  assert.equal(summary.remaining, -500);
  assert.equal(summary.status, STATUS_OVER);

  addIncome(storage, { amount: '20000', description: 'Løn', date: '2026-12-01' });
  assert.equal(summaryFor(storage, '2026-12').income, 20000);
});

// AC5
test('empty, zero or negative budget is not saved', () => {
  const storage = memoryStorage();
  for (const value of ['', '   ', '0', '0,00', '-100', -100, 0, 'abc']) {
    const result = setBudget(storage, '2026-12', value);
    assert.equal(result.ok, false, `value ${JSON.stringify(value)}`);
    assert.equal(result.error, 'Budgettet skal være større end 0.');
  }
  assert.equal(storage.getItem(STORAGE_KEY), null);

  setBudget(storage, '2026-12', '3000');
  assert.equal(setBudget(storage, '2026-12', '0').ok, false);
  assert.equal(getBudget(storage, '2026-12'), 3000);
});

test('an invalid month is rejected', () => {
  const storage = memoryStorage();
  assert.equal(setBudget(storage, '2026-13', '3000').ok, false);
  assert.equal(setBudget(storage, '', '3000').ok, false);
  assert.equal(storage.getItem(STORAGE_KEY), null);
});
