import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadIncomes, addIncome, updateIncome, deleteIncome, monthTotal, STORAGE_KEY,
} from '../js/income.js';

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
const LON = { amount: 20000, description: 'Løn', date: '2026-12-01' };

function storageWithLon() {
  const storage = memoryStorage();
  assert.equal(addIncome(storage, { amount: '20000', description: 'Løn', date: '2026-12-01' }).ok, true);
  return storage;
}

// AC1
test('test_edit_amount_updates_existing_income', () => {
  const storage = storageWithLon();
  const result = updateIncome(storage, 0, { amount: '21000', description: 'Løn', date: '2026-12-01' });
  assert.equal(result.ok, true);
  const reloaded = loadIncomes(storage);
  assert.deepEqual(reloaded, [{ amount: 21000, description: 'Løn', date: '2026-12-01' }]);
  assert.equal(monthTotal(reloaded, DECEMBER), 21000);
  assert.equal(JSON.parse(storage.getItem(STORAGE_KEY)).length, 1);
});

// AC2
test('test_edit_date_moves_income_to_other_month', () => {
  const storage = storageWithLon();
  const result = updateIncome(storage, 0, { amount: '20000', description: 'Løn', date: '2026-11-30' });
  assert.equal(result.ok, true);
  const reloaded = loadIncomes(storage);
  assert.deepEqual(reloaded, [{ amount: 20000, description: 'Løn', date: '2026-11-30' }]);
  assert.equal(monthTotal(reloaded, DECEMBER), 0);
  assert.equal(monthTotal(reloaded, NOVEMBER), 20000);
});

// AC3
test('test_invalid_edit_leaves_income_unchanged', () => {
  const storage = storageWithLon();
  const invalid = [
    { amount: '0', description: 'Løn', date: '2026-12-01' },
    { amount: '20000', description: '   ', date: '2026-12-01' },
    { amount: '20000', description: 'Løn', date: '2026-02-30' },
    { amount: '20000', description: 'Løn', date: '' },
  ];
  for (const input of invalid) {
    const result = updateIncome(storage, 0, input);
    assert.equal(result.ok, false, `edit ${JSON.stringify(input)} should be rejected`);
    assert.ok(result.error.length > 0);
  }
  const reloaded = loadIncomes(storage);
  assert.deepEqual(reloaded, [LON]);
  assert.equal(monthTotal(reloaded, DECEMBER), 20000);
});

// AC4
test('test_delete_removes_income', () => {
  const storage = storageWithLon();
  const result = deleteIncome(storage, 0);
  assert.equal(result.ok, true);
  const reloaded = loadIncomes(storage);
  assert.deepEqual(reloaded, []);
  assert.equal(monthTotal(reloaded, DECEMBER), 0);
});

test('test_edit_and_delete_only_touch_the_chosen_income', () => {
  const storage = storageWithLon();
  addIncome(storage, { amount: '500', description: 'Gave', date: '2026-12-05' });
  updateIncome(storage, 1, { amount: '600', description: 'Gave', date: '2026-12-05' });
  assert.deepEqual(loadIncomes(storage), [LON, { amount: 600, description: 'Gave', date: '2026-12-05' }]);
  deleteIncome(storage, 0);
  assert.deepEqual(loadIncomes(storage), [{ amount: 600, description: 'Gave', date: '2026-12-05' }]);
});

test('test_unknown_index_is_rejected', () => {
  const storage = storageWithLon();
  for (const index of [-1, 1, 0.5, undefined]) {
    assert.equal(updateIncome(storage, index, { amount: '1', description: 'x', date: '2026-12-01' }).ok, false);
    assert.equal(deleteIncome(storage, index).ok, false);
  }
  assert.deepEqual(loadIncomes(storage), [LON]);
});
