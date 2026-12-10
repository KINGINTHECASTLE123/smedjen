import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadExpenses, addExpense, updateExpense, deleteExpense, monthTotal, STORAGE_KEY,
} from '../js/expenses.js';
import { loadCategories } from '../js/categories.js';
import { categoryChartData, categoryTotals } from '../js/category_chart.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

const DECEMBER = new Date(2026, 11, 1);
const NOVEMBER = new Date(2026, 10, 1);
const MAD = { amount: 300, description: 'Mad', date: '2026-12-05', category: 'Mad' };
const HUSLEJE = { amount: 5000, description: 'Husleje', date: '2026-12-01', category: 'Bolig' };

function input(expense, overrides = {}) {
  return { ...expense, amount: String(expense.amount), ...overrides };
}

// Storage with 'Mad' 300 kr on 2026-12-05 (index 0) and 'Husleje' 5000 kr (index 1).
function storageWithExpenses() {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  assert.equal(addExpense(storage, input(MAD), categories).ok, true);
  assert.equal(addExpense(storage, input(HUSLEJE), categories).ok, true);
  return storage;
}

// AC1
test('editing the amount updates the existing expense without a duplicate', () => {
  const storage = storageWithExpenses();
  const result = updateExpense(storage, 0, input(MAD, { amount: '450' }), loadCategories(storage));
  assert.equal(result.ok, true);
  const reloaded = loadExpenses(storage);
  assert.equal(reloaded.length, 2);
  assert.deepEqual(reloaded, [{ ...MAD, amount: 450 }, HUSLEJE]);
  assert.equal(JSON.parse(storage.getItem(STORAGE_KEY)).length, 2);
});

// AC2
test('invalid edit shows an error and leaves the expense unchanged', () => {
  const storage = storageWithExpenses();
  const categories = loadCategories(storage);
  const invalid = [
    input(MAD, { amount: '0' }),
    input(MAD, { description: '   ' }),
    input(MAD, { date: '2026-02-30' }),
    input(MAD, { date: '' }),
    input(MAD, { category: 'Ukendt' }),
    input(MAD, { category: '' }),
  ];
  for (const edit of invalid) {
    const result = updateExpense(storage, 0, edit, categories);
    assert.equal(result.ok, false, `edit ${JSON.stringify(edit)} should be rejected`);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadExpenses(storage), [MAD, HUSLEJE]);
});

// AC3
test('deleting an expense removes it from storage and keeps the others', () => {
  const storage = storageWithExpenses();
  const result = deleteExpense(storage, 0);
  assert.equal(result.ok, true);
  assert.deepEqual(loadExpenses(storage), [HUSLEJE]);
  assert.deepEqual(JSON.parse(storage.getItem(STORAGE_KEY)), [HUSLEJE]);
});

// AC4
test('editing the amount from 300 to 450 raises the December total by 150', () => {
  const storage = storageWithExpenses();
  const before = monthTotal(loadExpenses(storage), DECEMBER);
  updateExpense(storage, 0, input(MAD, { amount: '450' }), loadCategories(storage));
  const after = monthTotal(loadExpenses(storage), DECEMBER);
  assert.equal(after - before, 150);
});

// AC5
test('changing the date to November moves the expense out of December', () => {
  const storage = storageWithExpenses();
  const result = updateExpense(storage, 0, input(MAD, { date: '2026-11-20' }), loadCategories(storage));
  assert.equal(result.ok, true);
  const expenses = loadExpenses(storage);
  assert.equal(monthTotal(expenses, DECEMBER), 5000);
  assert.equal(monthTotal(expenses, NOVEMBER), 300);
  assert.deepEqual(categoryTotals(expenses, '2026-12'), [{ category: 'Bolig', total: 5000 }]);
  assert.deepEqual(categoryTotals(expenses, '2026-11'), [{ category: 'Mad', total: 300 }]);
});

// AC6
test("changing the category from 'Mad' to 'Bolig' moves the amount in the chart data", () => {
  const storage = storageWithExpenses();
  assert.deepEqual(categoryChartData(loadExpenses(storage), '2026-12'), {
    labels: ['Bolig', 'Mad'], values: [5000, 300], message: null,
  });
  const result = updateExpense(storage, 0, input(MAD, { category: 'Bolig' }), loadCategories(storage));
  assert.equal(result.ok, true);
  assert.deepEqual(categoryChartData(loadExpenses(storage), '2026-12'), {
    labels: ['Bolig'], values: [5300], message: null,
  });
});

test('deleting an expense updates the category chart data', () => {
  const storage = storageWithExpenses();
  deleteExpense(storage, 1);
  assert.deepEqual(categoryChartData(loadExpenses(storage), '2026-12'), {
    labels: ['Mad'], values: [300], message: null,
  });
});

test('unknown index is rejected for edit and delete', () => {
  const storage = storageWithExpenses();
  const categories = loadCategories(storage);
  for (const index of [-1, 2, 0.5, undefined]) {
    assert.equal(updateExpense(storage, index, input(MAD), categories).ok, false);
    assert.equal(deleteExpense(storage, index).ok, false);
  }
  assert.deepEqual(loadExpenses(storage), [MAD, HUSLEJE]);
});
