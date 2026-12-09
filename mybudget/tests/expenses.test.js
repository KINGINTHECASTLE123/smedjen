import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadExpenses, addExpense, monthTotal, formatAmount, STORAGE_KEY,
} from '../js/expenses.js';
import { loadCategories, addCategory } from '../js/categories.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

const TODAY = new Date(2026, 11, 9); // 9 December 2026

function valid(overrides = {}) {
  return {
    amount: '450', description: 'Indkøb', date: '2026-12-05', category: 'Mad', ...overrides,
  };
}

test('expense is saved in localStorage and remains after reload', () => {
  const storage = memoryStorage();
  addCategory(storage, 'Fritid');
  const categories = loadCategories(storage);
  assert.equal(addExpense(storage, valid(), categories).ok, true);
  assert.equal(addExpense(storage, valid({ category: 'Fritid', description: 'Biograf' }), categories).ok, true);
  // A reload reads the list again from the same storage.
  const reloaded = loadExpenses(storage);
  assert.deepEqual(reloaded, [
    { amount: 450, description: 'Indkøb', date: '2026-12-05', category: 'Mad' },
    { amount: 450, description: 'Biograf', date: '2026-12-05', category: 'Fritid' },
  ]);
  assert.equal(JSON.parse(storage.getItem(STORAGE_KEY)).length, 2);
});

test('category is required for form submission', () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  for (const category of ['', '   ', undefined, null, 'Ukendt']) {
    const result = addExpense(storage, valid({ category }), categories);
    assert.equal(result.ok, false, `category ${JSON.stringify(category)} should be rejected`);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadExpenses(storage), []);
});

test('amount must be greater than zero', () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  for (const amount of ['0', '-100', '', 'abc', 0, -5, '0,00']) {
    const result = addExpense(storage, valid({ amount }), categories);
    assert.equal(result.ok, false, `amount ${JSON.stringify(amount)} should be rejected`);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadExpenses(storage), []);
});

test('description must not be empty', () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  for (const description of ['', '   ', undefined]) {
    const result = addExpense(storage, valid({ description }), categories);
    assert.equal(result.ok, false);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadExpenses(storage), []);
});

test("total spending for current month updates automatically", () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  let result = addExpense(storage, valid({ amount: '100,50' }), categories);
  assert.equal(monthTotal(result.expenses, TODAY), 100.5);
  result = addExpense(storage, valid({ amount: '0,2' }), categories);
  assert.equal(monthTotal(result.expenses, TODAY), 100.7);
});

test("expenses from other months are listed but not counted in current month's total", () => {
  const storage = memoryStorage();
  const categories = loadCategories(storage);
  addExpense(storage, valid({ amount: '200', date: '2026-12-01' }), categories);
  addExpense(storage, valid({ amount: '999', date: '2026-11-30' }), categories);
  addExpense(storage, valid({ amount: '50', date: '2027-01-02' }), categories);
  addExpense(storage, valid({ amount: '70', date: '2025-12-15' }), categories);
  const expenses = loadExpenses(storage);
  assert.equal(expenses.length, 4);
  assert.equal(monthTotal(expenses, TODAY), 200);
});

test('amount is formatted in Danish kroner with two decimals', () => {
  const storage = memoryStorage();
  const result = addExpense(storage, valid({ amount: '1.234,50' }), loadCategories(storage));
  assert.equal(result.ok, true);
  assert.equal(formatAmount(result.expenses[0].amount), '1.234,50 kr.');
  assert.equal(formatAmount(monthTotal(result.expenses, TODAY)), '1.234,50 kr.');
  assert.equal(formatAmount(7), '7,00 kr.');
});
