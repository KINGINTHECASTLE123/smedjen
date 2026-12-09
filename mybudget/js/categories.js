// Expense categories: the default ones plus the ones the user adds.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. Only the added categories are saved; the defaults are always shown.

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
