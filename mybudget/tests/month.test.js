import test from 'node:test';
import assert from 'node:assert/strict';
import {
  STORAGE_KEY, loadMonth, saveMonth, entriesInMonth, defaultDate,
} from '../js/month.js';

function memoryStorage(initial = {}) {
  const data = { ...initial };
  return {
    getItem: (key) => data[key] ?? null,
    setItem: (key, value) => { data[key] = String(value); },
  };
}

const today = new Date(2026, 11, 29);

test('loadMonth starts in the current month when nothing is saved', () => {
  assert.equal(loadMonth(memoryStorage(), today), '2026-12');
});

test('loadMonth returns the last chosen month after a refresh', () => {
  const storage = memoryStorage();
  saveMonth(storage, '2027-01');
  assert.equal(loadMonth(storage, today), '2027-01');
});

test('an invalid month is neither saved nor loaded', () => {
  const storage = memoryStorage();
  saveMonth(storage, '2027-13');
  assert.equal(storage.getItem(STORAGE_KEY), null);
  assert.equal(loadMonth(memoryStorage({ [STORAGE_KEY]: 'januar' }), today), '2026-12');
});

test('entriesInMonth keeps only that month and year, with positions from the full list', () => {
  const entries = [
    { date: '2026-12-31' }, { date: '2027-01-01' }, { date: '2026-01-15' }, { date: '2027-01-31' },
  ];
  assert.deepEqual(entriesInMonth(entries, '2027-01').map((row) => row.index), [1, 3]);
});

test('defaultDate is today in the current month and the 1st in other months', () => {
  assert.equal(defaultDate('2026-12', today), '2026-12-29');
  assert.equal(defaultDate('2027-01', today), '2027-01-01');
});
