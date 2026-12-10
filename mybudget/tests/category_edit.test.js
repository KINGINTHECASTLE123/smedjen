import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadCategories, addCategory, renameCategory, deleteCategory, DEFAULT_CATEGORIES,
} from '../js/categories.js';
import { loadExpenses, addExpense } from '../js/expenses.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

// Storage with the custom category `custom` and expenses in the given categories.
function setup(custom, expenseCategories) {
  const storage = memoryStorage();
  assert.equal(addCategory(storage, custom).ok, true);
  const categories = loadCategories(storage);
  expenseCategories.forEach((category, i) => {
    const result = addExpense(storage, {
      amount: String(100 + i), description: `Udgift ${i}`, date: '2026-12-01', category,
    }, categories);
    assert.equal(result.ok, true);
  });
  return storage;
}

// AC1
test('renaming Fitness to Træning updates the category and its expenses, and persists', () => {
  const storage = setup('Fitness', ['Fitness', 'Mad', 'Fitness']);
  const before = loadExpenses(storage);
  const result = renameCategory(storage, 'Fitness', 'Træning');
  assert.equal(result.ok, true);
  assert.deepEqual(result.categories, [...DEFAULT_CATEGORIES, 'Træning']);
  // A reload reads everything again from the same storage.
  assert.deepEqual(loadCategories(storage), [...DEFAULT_CATEGORIES, 'Træning']);
  const after = loadExpenses(storage);
  assert.deepEqual(after.map((e) => e.category), ['Træning', 'Mad', 'Træning']);
  assert.deepEqual(after[1], before[1]);
  assert.deepEqual(after[0], { ...before[0], category: 'Træning' });
});

// AC2
test('renaming Fitness to a duplicate or an empty name is rejected and changes nothing', () => {
  const storage = setup('Fitness', ['Fitness', 'Mad']);
  const categoriesBefore = loadCategories(storage);
  const expensesBefore = loadExpenses(storage);
  for (const name of ['mad', '', '   ']) {
    const result = renameCategory(storage, 'Fitness', name);
    assert.equal(result.ok, false);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadCategories(storage), categoriesBefore);
  assert.deepEqual(loadExpenses(storage), expensesBefore);
});

test('renaming to another custom category name is rejected', () => {
  const storage = setup('Fitness', []);
  addCategory(storage, 'Fritid');
  assert.equal(renameCategory(storage, 'Fitness', 'FRITID').ok, false);
  assert.deepEqual(loadCategories(storage), [...DEFAULT_CATEGORIES, 'Fitness', 'Fritid']);
});

// AC3
test('renaming fitness to Fitness (case only) is allowed and updates expenses', () => {
  const storage = setup('fitness', ['fitness', 'Bolig']);
  const result = renameCategory(storage, 'fitness', 'Fitness');
  assert.equal(result.ok, true);
  assert.deepEqual(loadCategories(storage), [...DEFAULT_CATEGORIES, 'Fitness']);
  assert.deepEqual(loadExpenses(storage).map((e) => e.category), ['Fitness', 'Bolig']);
});

// AC4
test('deleting an unused custom category removes it and persists', () => {
  const storage = setup('Fitness', ['Mad']);
  const result = deleteCategory(storage, 'Fitness');
  assert.equal(result.ok, true);
  assert.deepEqual(result.categories, DEFAULT_CATEGORIES);
  assert.deepEqual(loadCategories(storage), DEFAULT_CATEGORIES);
});

// AC5
test('deleting a category used by an expense is rejected with an "in use" error', () => {
  const storage = setup('Fitness', ['Fitness']);
  const expensesBefore = loadExpenses(storage);
  const result = deleteCategory(storage, 'Fitness');
  assert.equal(result.ok, false);
  assert.match(result.error, /i brug/);
  assert.deepEqual(loadCategories(storage), [...DEFAULT_CATEGORIES, 'Fitness']);
  assert.deepEqual(loadExpenses(storage), expensesBefore);
});

// AC6
test('default categories cannot be renamed or deleted', () => {
  const storage = setup('Fitness', ['Mad']);
  const expensesBefore = loadExpenses(storage);
  for (const name of DEFAULT_CATEGORIES) {
    const renamed = renameCategory(storage, name, `${name} 2`);
    assert.equal(renamed.ok, false);
    assert.match(renamed.error, /kan ikke omdøbes eller slettes/);
    const deleted = deleteCategory(storage, name);
    assert.equal(deleted.ok, false);
    assert.match(deleted.error, /kan ikke omdøbes eller slettes/);
  }
  assert.deepEqual(loadCategories(storage), [...DEFAULT_CATEGORIES, 'Fitness']);
  assert.deepEqual(loadExpenses(storage), expensesBefore);
});
