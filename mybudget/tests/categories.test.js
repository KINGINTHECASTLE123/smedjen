import test from 'node:test';
import assert from 'node:assert/strict';
import { loadCategories, addCategory, STORAGE_KEY } from '../js/categories.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

test('default categories are shown', () => {
  assert.deepEqual(loadCategories(memoryStorage()), ['Bolig', 'Mad', 'Transport', 'Streaming']);
});

test('added category is saved and shown after reload', () => {
  const storage = memoryStorage();
  const result = addCategory(storage, 'Fritid');
  assert.equal(result.ok, true);
  assert.deepEqual(result.categories, ['Bolig', 'Mad', 'Transport', 'Streaming', 'Fritid']);
  // A reload reads the list again from the same storage.
  assert.deepEqual(loadCategories(storage), ['Bolig', 'Mad', 'Transport', 'Streaming', 'Fritid']);
  assert.deepEqual(JSON.parse(storage.getItem(STORAGE_KEY)), ['Fritid']);
});

test('empty category is rejected', () => {
  const storage = memoryStorage();
  for (const name of ['', '   ']) {
    const result = addCategory(storage, name);
    assert.equal(result.ok, false);
    assert.ok(result.error.length > 0);
  }
  assert.deepEqual(loadCategories(storage), ['Bolig', 'Mad', 'Transport', 'Streaming']);
});

test('duplicate category is rejected (case-insensitive)', () => {
  const storage = memoryStorage();
  const result = addCategory(storage, 'mad');
  assert.equal(result.ok, false);
  assert.ok(result.error.length > 0);

  addCategory(storage, 'Fritid');
  assert.equal(addCategory(storage, ' FRITID ').ok, false);
  assert.deepEqual(loadCategories(storage), ['Bolig', 'Mad', 'Transport', 'Streaming', 'Fritid']);
});
