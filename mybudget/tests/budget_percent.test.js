// #141: the share of the month's budget that is spent, shown on the Dashboard.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { budgetUsedPercent, monthSummary } from '../js/budget.js';

// Goes through monthSummary like the dashboard does, so the month's totals are used.
function percentFor(budget, spent) {
  const budgets = budget === null ? {} : { '2026-12': budget };
  const expenses = [{ amount: spent, description: 'Udgift', date: '2026-12-10', category: 'Mad' }];
  const summary = monthSummary({ incomes: [], expenses, budgets }, '2026-12');
  return budgetUsedPercent(summary.budget, summary.spending);
}

// AC1
test('1000 kr of a 4000 kr budget shows "25 %"', () => {
  assert.equal(percentFor(4000, 1000), '25 %');
});

// AC2
test('5000 kr of a 4000 kr budget shows "125 %"', () => {
  assert.equal(percentFor(4000, 5000), '125 %');
});

// AC3
test('1500 kr of a 4000 kr budget (37.5 %) shows "38 %"', () => {
  assert.equal(percentFor(4000, 1500), '38 %');
});

// AC4
test('no budget shows "–"', () => {
  assert.equal(percentFor(null, 1000), '–');
  assert.equal(budgetUsedPercent(null, 0), '–');
});

test('the dashboard has a field for the percentage', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.match(html, /<dd id="dashboard-percent"><\/dd>/);
});
