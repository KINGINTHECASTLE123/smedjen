// Income: validation, saving, Danish formatting and the total for the current month.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. An income is { amount, description, date } with amount in kroner
// (two decimals) and date as "YYYY-MM-DD".

export const STORAGE_KEY = 'mybudget.incomes';

const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;

// Today's date as "YYYY-MM-DD" in local time (the default value of the date field).
export function toISODate(date) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

// Reads an amount from a number or a string like "25000", "25000,50", "25.000,50" or
// "25000.5". Dots in "25.000" or "1.234.567" are Danish thousands separators.
// Returns kroner rounded to two decimals, or NaN if it is not a number.
export function parseAmount(value) {
  if (typeof value === 'number') return Math.round(value * 100) / 100;
  let text = String(value ?? '').trim();
  if (text.includes(',') || /^\d{1,3}(\.\d{3})+$/.test(text)) {
    text = text.replace(/\./g, '').replace(',', '.');
  }
  if (!/^\d+(\.\d+)?$/.test(text)) return NaN;
  return Math.round(Number(text) * 100) / 100;
}

function isValidDate(text) {
  const match = DATE_PATTERN.exec(String(text ?? ''));
  if (!match) return false;
  const [, y, m, d] = match.map(Number);
  const date = new Date(y, m - 1, d);
  return date.getFullYear() === y && date.getMonth() === m - 1 && date.getDate() === d;
}

// Checks an income from the form. Returns { ok: true, income } or { ok: false, error }.
export function validateIncome({ amount, description, date }) {
  const parsed = parseAmount(amount);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return { ok: false, error: 'Beløbet skal være større end 0.' };
  }
  const text = String(description ?? '').trim();
  if (text === '') {
    return { ok: false, error: 'Skriv en beskrivelse.' };
  }
  if (!isValidDate(date)) {
    return { ok: false, error: 'Vælg en gyldig dato.' };
  }
  return { ok: true, income: { amount: parsed, description: text, date } };
}

// Returns the saved incomes in the order they were added.
export function loadIncomes(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY));
    if (!Array.isArray(saved)) return [];
    return saved.filter((item) => item && Number.isFinite(item.amount)
      && typeof item.description === 'string' && isValidDate(item.date));
  } catch {
    return [];
  }
}

// Adds an income. Returns { ok: true, incomes } or { ok: false, error, incomes }.
export function addIncome(storage, input) {
  const incomes = loadIncomes(storage);
  const result = validateIncome(input);
  if (!result.ok) return { ok: false, error: result.error, incomes };
  const updated = [...incomes, result.income];
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, incomes: updated };
}

// Incomes have no id, so edit and delete use the position in the list from loadIncomes.
function isValidIndex(incomes, index) {
  return Number.isInteger(index) && index >= 0 && index < incomes.length;
}

const NOT_FOUND = 'Indtægten findes ikke længere.';

// Replaces the income at `index` with the edited values, using the same rules as addIncome.
// Returns { ok: true, incomes } or { ok: false, error, incomes }. Nothing is saved on error.
export function updateIncome(storage, index, input) {
  const incomes = loadIncomes(storage);
  if (!isValidIndex(incomes, index)) return { ok: false, error: NOT_FOUND, incomes };
  const result = validateIncome(input);
  if (!result.ok) return { ok: false, error: result.error, incomes };
  const updated = incomes.map((income, i) => (i === index ? result.income : income));
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, incomes: updated };
}

// Removes the income at `index`. The confirmation is asked by the page before this is called.
// Returns { ok: true, incomes } or { ok: false, error, incomes }.
export function deleteIncome(storage, index) {
  const incomes = loadIncomes(storage);
  if (!isValidIndex(incomes, index)) return { ok: false, error: NOT_FOUND, incomes };
  const updated = incomes.filter((_, i) => i !== index);
  storage.setItem(STORAGE_KEY, JSON.stringify(updated));
  return { ok: true, incomes: updated };
}

// Sum of the incomes dated in the same month and year as `today`.
// Summed in øre so that 0.1 + 0.2 does not become 0.30000000000000004.
export function monthTotal(incomes, today) {
  const month = toISODate(today).slice(0, 7);
  const ore = incomes
    .filter((income) => income.date.slice(0, 7) === month)
    .reduce((sum, income) => sum + Math.round(income.amount * 100), 0);
  return ore / 100;
}

// Formats kroner in Danish format, e.g. 25000 -> "25.000,00 kr.".
export function formatAmount(amount) {
  const ore = Math.round(Math.abs(amount) * 100);
  const kroner = String(Math.floor(ore / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const decimals = String(ore % 100).padStart(2, '0');
  return `${amount < 0 ? '-' : ''}${kroner},${decimals} kr.`;
}

// Formats "YYYY-MM-DD" as a Danish date, e.g. "09.12.2026".
export function formatDate(isoDate) {
  const [y, m, d] = isoDate.split('-');
  return `${d}.${m}.${y}`;
}
