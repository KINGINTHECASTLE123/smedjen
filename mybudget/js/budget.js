// Monthly budget and the dashboard numbers for one month.
// No DOM or localStorage access: storage (anything with getItem/setItem) is passed in,
// so Node can test it. Budgets are saved as one object { "YYYY-MM": amount } with the
// amount in kroner (two decimals). The amount rules are the same as for income (#96).

import { parseAmount, monthTotal } from './income.js';

export const STORAGE_KEY = 'mybudget.budgets';

export const STATUS_WITHIN = 'Inden for budget';
export const STATUS_NEAR = 'Tæt på budget';
export const STATUS_OVER = 'Over budget';
export const STATUS_NONE = 'Intet budget sat';

const MONTH_PATTERN = /^\d{4}-(0[1-9]|1[0-2])$/;

export function isValidMonth(month) {
  return MONTH_PATTERN.test(String(month ?? ''));
}

// "YYYY-MM" -> a Date in that month, so the existing monthTotal can be reused.
export function monthToDate(month) {
  const [y, m] = month.split('-').map(Number);
  return new Date(y, m - 1, 1);
}

// Returns all saved budgets as { "YYYY-MM": amount }.
export function loadBudgets(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY));
    if (!saved || typeof saved !== 'object' || Array.isArray(saved)) return {};
    return Object.fromEntries(Object.entries(saved)
      .filter(([month, amount]) => isValidMonth(month) && Number.isFinite(amount) && amount > 0));
  } catch {
    return {};
  }
}

// The budget for one month ("YYYY-MM"), or null if none is set.
export function getBudget(storage, month) {
  return loadBudgets(storage)[month] ?? null;
}

// Saves the budget for a month, replacing any earlier one.
// Returns { ok: true, budget } or { ok: false, error }. Nothing is saved on error.
export function setBudget(storage, month, amount) {
  if (!isValidMonth(month)) {
    return { ok: false, error: 'Vælg en gyldig måned.' };
  }
  const parsed = parseAmount(amount);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return { ok: false, error: 'Budgettet skal være større end 0.' };
  }
  const budgets = { ...loadBudgets(storage), [month]: parsed };
  storage.setItem(STORAGE_KEY, JSON.stringify(budgets));
  return { ok: true, budget: parsed };
}

// Budget minus spending, computed in øre to avoid floating point noise.
export function remainingBudget(budget, spending) {
  return (Math.round(budget * 100) - Math.round(spending * 100)) / 100;
}

// The month's savings for the dashboard (#144): income minus spending, in øre to avoid
// floating point noise. Negative when more is spent than earned.
export function monthSavings(income, spending) {
  return (Math.round(income * 100) - Math.round(spending * 100)) / 100;
}

// Spending at or above this share of the budget counts as 'Tæt på budget' (#135).
const NEAR_PERCENT = 90;

// 'Intet budget sat' when budget is null, 'Over budget' when spending > budget,
// 'Tæt på budget' when spending is 90 % to 100 % of the budget, else 'Inden for budget'.
// Compared in whole øre so 2700 of 3000 is exactly 90 %.
export function budgetStatus(budget, spending) {
  if (budget === null || budget === undefined) return STATUS_NONE;
  const budgetOre = Math.round(budget * 100);
  const spendingOre = Math.round(spending * 100);
  if (spendingOre > budgetOre) return STATUS_OVER;
  if (spendingOre * 100 >= budgetOre * NEAR_PERCENT) return STATUS_NEAR;
  return STATUS_WITHIN;
}

// The share of the budget that is spent, as text for the dashboard (#141):
// rounded to a whole percent, e.g. '25 %' or '125 %', and '–' when no budget is set.
// Computed in whole øre so 1500 of 4000 is exactly 37.5 and rounds up to 38.
export function budgetUsedPercent(budget, spending) {
  if (budget === null || budget === undefined) return '–';
  const budgetOre = Math.round(budget * 100);
  const spendingOre = Math.round(spending * 100);
  return `${Math.round((spendingOre * 100) / budgetOre)} %`;
}

// The four dashboard numbers and the status for one month ("YYYY-MM").
// `remaining` is null when no budget is set.
export function monthSummary({ incomes, expenses, budgets }, month) {
  const date = monthToDate(month);
  const income = monthTotal(incomes, date);
  const spending = monthTotal(expenses, date);
  const budget = budgets[month] ?? null;
  return {
    income,
    spending,
    budget,
    remaining: budget === null ? null : remainingBudget(budget, spending),
    status: budgetStatus(budget, spending),
  };
}
