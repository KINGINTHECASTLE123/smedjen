// Expense categories: the default ones plus the ones the user adds.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. Only the added categories are saved; the defaults are always shown.

import { loadExpenses, STORAGE_KEY as EXPENSES_KEY } from './expenses.js';

export const DEFAULT_CATEGORIES = ['Bolig', 'Mad', 'Transport', 'Streaming'];
export const STORAGE_KEY = 'mybudget.categories';

function loadAdded(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY));
    return Array.isArray(saved) ? saved.filter((name) => typeof name === 'string') : [];
  } catch {
    return [];
  }
}

// Returns all categories: defaults first, then the added ones in the order they were added.
export function loadCategories(storage) {
  return [...DEFAULT_CATEGORIES, ...loadAdded(storage)];
}

// Adds a category. Returns { ok: true, categories } or { ok: false, error, categories }.
export function addCategory(storage, name) {
  const trimmed = String(name ?? '').trim();
  const categories = loadCategories(storage);
  if (trimmed === '') {
    return { ok: false, error: 'Skriv et navn på kategorien.', categories };
  }
  const lower = trimmed.toLowerCase();
  if (categories.some((existing) => existing.toLowerCase() === lower)) {
    return { ok: false, error: `Kategorien "${trimmed}" findes allerede.`, categories };
  }
  const added = [...loadAdded(storage), trimmed];
  storage.setItem(STORAGE_KEY, JSON.stringify(added));
  return { ok: true, categories: [...DEFAULT_CATEGORIES, ...added] };
}

// --- Rename and delete (#116) ---
// Only the user's own categories can be changed; the defaults are fixed. A rename also
// updates the saved expenses that use the old name, and a delete is refused while any
// expense uses the category, so no expense is ever left with a category that does not exist.

const DEFAULT_LOCKED = 'Standardkategorierne (Bolig, Mad, Transport, Streaming) kan ikke omdøbes eller slettes.';
const NOT_FOUND = 'Kategorien findes ikke længere.';

function isDefault(name) {
  return DEFAULT_CATEGORIES.includes(name);
}

// Renames the custom category `oldName` to `newName` and updates the expenses that use it.
// Changing only upper/lower case is allowed. Returns { ok: true, categories, expenses }
// or { ok: false, error, categories, expenses }; nothing is saved on error.
export function renameCategory(storage, oldName, newName) {
  const added = loadAdded(storage);
  const expenses = loadExpenses(storage);
  const fail = (error) => ({ ok: false, error, categories: [...DEFAULT_CATEGORIES, ...added], expenses });
  if (isDefault(oldName)) return fail(DEFAULT_LOCKED);
  const index = added.indexOf(oldName);
  if (index === -1) return fail(NOT_FOUND);
  const trimmed = String(newName ?? '').trim();
  if (trimmed === '') return fail('Skriv et navn på kategorien.');
  const lower = trimmed.toLowerCase();
  const others = [...DEFAULT_CATEGORIES, ...added.filter((_, i) => i !== index)];
  if (others.some((existing) => existing.toLowerCase() === lower)) {
    return fail(`Kategorien "${trimmed}" findes allerede.`);
  }
  const updatedAdded = added.map((name, i) => (i === index ? trimmed : name));
  const updatedExpenses = expenses.map((expense) => (
    expense.category === oldName ? { ...expense, category: trimmed } : expense));
  storage.setItem(STORAGE_KEY, JSON.stringify(updatedAdded));
  storage.setItem(EXPENSES_KEY, JSON.stringify(updatedExpenses));
  return { ok: true, categories: [...DEFAULT_CATEGORIES, ...updatedAdded], expenses: updatedExpenses };
}

// Deletes the custom category `name` if no saved expense uses it.
// Returns { ok: true, categories } or { ok: false, error, categories }; nothing is saved on error.
export function deleteCategory(storage, name) {
  const added = loadAdded(storage);
  const categories = [...DEFAULT_CATEGORIES, ...added];
  if (isDefault(name)) return { ok: false, error: DEFAULT_LOCKED, categories };
  if (!added.includes(name)) return { ok: false, error: NOT_FOUND, categories };
  const used = loadExpenses(storage).filter((expense) => expense.category === name).length;
  if (used > 0) {
    const count = used === 1 ? '1 udgift' : `${used} udgifter`;
    return {
      ok: false,
      error: `Kategorien "${name}" er i brug af ${count} og kan ikke slettes. `
        + 'Ret eller slet udgifterne først.',
      categories,
    };
  }
  const updated = added.filter((existing) => existing !== name);
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, categories: [...DEFAULT_CATEGORIES, ...updated] };
}
