// #135: the 'Tæt på budget' status at 90 % to 100 % of the month's budget.
import test from 'node:test';
import assert from 'node:assert/strict';
import { budgetStatus, monthSummary, STATUS_NEAR } from '../js/budget.js';

function statusFor(budget, spent) {
  const budgets = budget === null ? {} : { '2026-12': budget };
  const expenses = [{ amount: spent, description: 'Udgift', date: '2026-12-10', category: 'Mad' }];
  return monthSummary({ incomes: [], expenses, budgets }, '2026-12').status;
}

test('STATUS_NEAR is "Tæt på budget"', () => {
  assert.equal(STATUS_NEAR, 'Tæt på budget');
});

// AC1
test('2699 kr of a 3000 kr budget is "Inden for budget"', () => {
  assert.equal(statusFor(3000, 2699), 'Inden for budget');
});

// AC2
test('2700 kr of a 3000 kr budget is "Tæt på budget"', () => {
  assert.equal(statusFor(3000, 2700), 'Tæt på budget');
});

// AC3
test('3000 kr of a 3000 kr budget is "Tæt på budget"', () => {
  assert.equal(statusFor(3000, 3000), 'Tæt på budget');
});

// AC4
test('3001 kr of a 3000 kr budget is "Over budget"', () => {
  assert.equal(statusFor(3000, 3001), 'Over budget');
});

// AC5
test('a month without a budget is "Intet budget sat" for any spending', () => {
  for (const spent of [0, 2700, 3000, 3001, 99999]) {
    assert.equal(statusFor(null, spent), 'Intet budget sat');
  }
});

test('the 90 % limit is exact for amounts with øre', () => {
  assert.equal(budgetStatus(1000.5, 900.44), 'Inden for budget');
  assert.equal(budgetStatus(1000.5, 900.45), 'Tæt på budget');
  assert.equal(budgetStatus(1000.5, 1000.5), 'Tæt på budget');
  assert.equal(budgetStatus(1000.5, 1000.51), 'Over budget');
});
