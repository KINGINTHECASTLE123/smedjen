// Expenses: validation, saving and the total for the current month.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. An expense is { amount, description, date, category } with amount
// in kroner (two decimals) and date as "YYYY-MM-DD". Amount, description and date are
// checked and formatted the same way as income (#96), so that code is reused here.

import { validateIncome, monthTotal as incomeMonthTotal, formatAmount } from './income.js';

export const STORAGE_KEY = 'mybudget.expenses';

// Re-exported so callers can format expense amounts without knowing it lives in income.js.
export { formatAmount };

// Checks an expense from the form against the existing categories.
// Returns { ok: true, expense } or { ok: false, error }.
export function validateExpense({ amount, description, date, category }, categories) {
  const base = validateIncome({ amount, description, date });
  if (!base.ok) return base;
  const name = String(category ?? '').trim();
  if (name === '') {
    return { ok: false, error: 'Vælg en kategori.' };
  }
  if (!categories.includes(name)) {
    return { ok: false, error: `Kategorien "${name}" findes ikke.` };
  }
  return { ok: true, expense: { ...base.income, category: name } };
}

// Returns the saved expenses in the order they were added.
export function loadExpenses(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY));
    if (!Array.isArray(saved)) return [];
    return saved.filter((item) => item && Number.isFinite(item.amount)
      && typeof item.description === 'string' && typeof item.category === 'string'
      && typeof item.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(item.date));
  } catch {
    return [];
  }
}

// Adds an expense. `categories` is the list from loadCategories (defaults and the user's own).
// Returns { ok: true, expenses } or { ok: false, error, expenses }.
export function addExpense(storage, input, categories) {
  const expenses = loadExpenses(storage);
  const result = validateExpense(input, categories);
  if (!result.ok) return { ok: false, error: result.error, expenses };
  const updated = [...expenses, result.expense];
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, expenses: updated };
}

// Expenses have no id, so edit and delete use the position in the list from loadExpenses
// (the same approach as income, #114).
function isValidIndex(expenses, index) {
  return Number.isInteger(index) && index >= 0 && index < expenses.length;
}

const NOT_FOUND = 'Udgiften findes ikke længere.';

// Replaces the expense at `index` with the edited values, using the same rules as addExpense.
// Returns { ok: true, expenses } or { ok: false, error, expenses }. Nothing is saved on error.
export function updateExpense(storage, index, input, categories) {
  const expenses = loadExpenses(storage);
  if (!isValidIndex(expenses, index)) return { ok: false, error: NOT_FOUND, expenses };
  const result = validateExpense(input, categories);
  if (!result.ok) return { ok: false, error: result.error, expenses };
  const updated = expenses.map((expense, i) => (i === index ? result.expense : expense));
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, expenses: updated };
}

// Removes the expense at `index`. The confirmation is asked by the page before this is called.
// Returns { ok: true, expenses } or { ok: false, error, expenses }.
export function deleteExpense(storage, index) {
  const expenses = loadExpenses(storage);
  if (!isValidIndex(expenses, index)) return { ok: false, error: NOT_FOUND, expenses };
  const updated = expenses.filter((_, i) => i !== index);
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, expenses: updated };
}

// Sum of the expenses dated in the same month and year as `today` (same rule as income).
export function monthTotal(expenses, today) {
  return incomeMonthTotal(expenses, today);
}
