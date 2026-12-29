// #144: the month's savings (income minus spending), shown on the Dashboard.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { monthSavings, monthSummary } from '../js/budget.js';
import { formatAmount } from '../js/income.js';

// Goes through monthSummary and formatAmount like the dashboard does.
function savingsFor(income, spent) {
  const incomes = income === null ? [] : [{ amount: income, description: 'Løn', date: '2026-12-01' }];
  const expenses = spent === null ? [] : [{ amount: spent, description: 'Udgift', date: '2026-12-10', category: 'Mad' }];
  const summary = monthSummary({ incomes, expenses, budgets: {} }, '2026-12');
  return formatAmount(monthSavings(summary.income, summary.spending));
}

// AC1
test('income 20000 kr and spending 15000 kr shows "5.000,00 kr."', () => {
  assert.equal(savingsFor(20000, 15000), '5.000,00 kr.');
});

// AC2
test('income 10000 kr and spending 12000 kr shows "-2.000,00 kr."', () => {
  assert.equal(savingsFor(10000, 12000), '-2.000,00 kr.');
});

// AC3
test('no income and no spending shows "0,00 kr."', () => {
  assert.equal(savingsFor(null, null), '0,00 kr.');
});

test('only entries in the selected month count', () => {
  const incomes = [
    { amount: 20000, description: 'Løn', date: '2026-12-01' },
    { amount: 9999, description: 'Løn', date: '2026-11-01' },
  ];
  const expenses = [{ amount: 500, description: 'Mad', date: '2027-01-02', category: 'Mad' }];
  const summary = monthSummary({ incomes, expenses, budgets: {} }, '2026-12');
  assert.equal(monthSavings(summary.income, summary.spending), 20000);
});

test('savings avoid floating point noise', () => {
  assert.equal(monthSavings(0.3, 0.1), 0.2);
});

test('the dashboard has an "Opsparing" field', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.match(html, /<dt>Opsparing<\/dt><dd id="dashboard-savings"><\/dd>/);
});
