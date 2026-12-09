import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadIncomes, addIncome, monthTotal, formatAmount, STORAGE_KEY,
} from '../js/income.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

const TODAY = new Date(2026, 11, 9); // 9 December 2026

test('test_income_persists_after_reload', () => {
  const storage = memoryStorage();
  const result = addIncome(storage, { amount: '25000', description: 'Løn', date: '2026-12-01' });
  assert.equal(result.ok, true);
  // A reload reads the list again from the same storage.
  const reloaded = loadIncomes(storage);
  assert.deepEqual(reloaded, [{ amount: 25000, description: 'Løn', date: '2026-12-01' }]);
  assert.equal(monthTotal(reloaded, TODAY), 25000);
  assert.equal(JSON.parse(storage.getItem(STORAGE_KEY)).length, 1);
});

test('test_invalid_amount_rejected', () => {
  const storage = memoryStorage();
  for (const amount of ['0', '-100', '', 'abc', 0, -5, '0,00']) {
    const result = addIncome(storage, { amount, description: 'Løn', date: '2026-12-01' });
    assert.equal(result.ok, false, `amount ${JSON.stringify(amount)} should be rejected`);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadIncomes(storage), []);
});

test('test_empty_description_rejected', () => {
  const storage = memoryStorage();
  for (const description of ['', '   ', undefined]) {
    const result = addIncome(storage, { amount: '100', description, date: '2026-12-01' });
    assert.equal(result.ok, false);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadIncomes(storage), []);
});

test('test_total_income_updates', () => {
  const storage = memoryStorage();
  let result = addIncome(storage, { amount: '25000', description: 'Løn', date: '2026-12-01' });
  assert.equal(monthTotal(result.incomes, TODAY), 25000);
  result = addIncome(storage, { amount: '1500,50', description: 'Salg', date: '2026-12-09' });
  assert.equal(monthTotal(result.incomes, TODAY), 26500.5);
  result = addIncome(storage, { amount: '0.1', description: 'A', date: '2026-12-09' });
  result = addIncome(storage, { amount: '0.2', description: 'B', date: '2026-12-09' });
  assert.equal(monthTotal(result.incomes, TODAY), 26500.8);
});

test('test_income_from_other_month_not_counted', () => {
  const storage = memoryStorage();
  addIncome(storage, { amount: '25000', description: 'Løn', date: '2026-12-01' });
  addIncome(storage, { amount: '24000', description: 'Løn november', date: '2026-11-30' });
  const result = addIncome(storage, { amount: '1000', description: 'Gave', date: '2025-12-24' });
  assert.equal(result.ok, true);
  // All three are listed ...
  assert.equal(result.incomes.length, 3);
  assert.equal(loadIncomes(storage).length, 3);
  // ... but only December 2026 counts.
  assert.equal(monthTotal(result.incomes, TODAY), 25000);
});

test('test_amount_displayed_in_danish_format', () => {
  assert.equal(formatAmount(25000), '25.000,00 kr.');
  assert.equal(formatAmount(1500.5), '1.500,50 kr.');
  assert.equal(formatAmount(0.1 + 0.2), '0,30 kr.');
  assert.equal(formatAmount(999), '999,00 kr.');
  assert.equal(formatAmount(1234567.89), '1.234.567,89 kr.');
  const storage = memoryStorage();
  for (const amount of ['25000', '25.000', '25.000,00', '25000,00']) {
    const result = addIncome(storage, { amount, description: 'Løn', date: '2026-12-01' });
    assert.equal(formatAmount(result.incomes.at(-1).amount), '25.000,00 kr.', amount);
  }
});
