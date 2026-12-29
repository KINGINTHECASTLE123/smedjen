// The selected month, shared by Dashboard, Indtægter and Udgifter.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. A month is "YYYY-MM", the same key the budgets are saved under.

import { isValidMonth } from './budget.js';
import { toISODate } from './income.js';

export const STORAGE_KEY = 'mybudget.selectedMonth';

// The month the user last chose, or the month of `today` if none is saved.
export function loadMonth(storage, today) {
  const saved = storage.getItem(STORAGE_KEY);
  return isValidMonth(saved) ? saved : toISODate(today).slice(0, 7);
}

// Remembers the month, so a refresh opens it again. An invalid month is not saved.
export function saveMonth(storage, month) {
  if (isValidMonth(month)) storage.setItem(STORAGE_KEY, month);
}

// The entries dated in `month` as [{ entry, index }]. `index` is the position in the full
// list, because edit and delete use that position.
export function entriesInMonth(entries, month) {
  return entries
    .map((entry, index) => ({ entry, index }))
    .filter(({ entry }) => entry.date.slice(0, 7) === month);
}

// The date a new entry starts with: today in the current month, else the 1st of `month`.
export function defaultDate(month, today) {
  const date = toISODate(today);
  return date.slice(0, 7) === month ? date : `${month}-01`;
}
