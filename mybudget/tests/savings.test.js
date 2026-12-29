// #146: the month's savings (income minus spending) shown on the Dashboard.
import test from 'node:test';
import assert from 'node:assert/strict';
import { monthSavings, monthSummary } from '../js/budget.js';
import { formatAmount } from '../js/income.js';

// Goes through monthSummary and formatAmount like the dashboard does, with one entry
// in another month that must not count.
function savingsFor(incomeAmounts, expenseAmounts) {
  const incomes = incomeAmounts.map((amount) => ({ amount, description: 'Løn', date: '2026-12-01' }));
  const expenses = expenseAmounts.map((amount) => ({ amount, description: 'Udgift', date: '2026-12-10', category: 'Mad' }));
  incomes.push({ amount: 999, description: 'Andet', date: '2026-11-30' });
  expenses.push({ amount: 777, description: 'Andet', date: '2027-01-01', category: 'Mad' });
  const summary = monthSummary({ incomes, expenses, budgets: {} }, '2026-12');
  return formatAmount(monthSavings(summary.income, summary.spending));
}

// AC1
test('20.000 kr income and 15.000 kr spending shows "5.000,00 kr."', () => {
  assert.equal(savingsFor([20000], [15000]), '5.000,00 kr.');
});

// AC2
test('10.000 kr income and 12.000 kr spending shows "-2.000,00 kr."', () => {
  assert.equal(savingsFor([10000], [12000]), '-2.000,00 kr.');
});

// AC3
test('no income and no spending shows "0,00 kr."', () => {
  assert.equal(savingsFor([], []), '0,00 kr.');
});

test('savings are computed in øre without floating point noise', () => {
  assert.equal(monthSavings(0.3, 0.1), 0.2);
});
