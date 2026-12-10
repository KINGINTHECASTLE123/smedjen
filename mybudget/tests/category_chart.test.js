import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { categoryTotals, categoryChartData, NO_EXPENSES_TEXT } from '../js/category_chart.js';
import { addExpense, loadExpenses } from '../js/expenses.js';
import { addIncome } from '../js/income.js';
import { loadCategories } from '../js/categories.js';

// A small in-memory stand-in for localStorage.
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
  };
}

function add(storage, amount, category, date) {
  const result = addExpense(storage, {
    amount, description: 'Test', date, category,
  }, loadCategories(storage));
  assert.equal(result.ok, true);
}

// The December 2026 example from the spec: Bolig 2500, Mad 300 and Mad 200.
function decemberStorage() {
  const storage = memoryStorage();
  add(storage, '2500', 'Bolig', '2026-12-01');
  add(storage, '300', 'Mad', '2026-12-05');
  add(storage, '200', 'Mad', '2026-12-20');
  return storage;
}

// AC1
test('December totals are Bolig 2500 and Mad 500, with no other categories', () => {
  const expenses = loadExpenses(decemberStorage());
  assert.deepEqual(categoryTotals(expenses, '2026-12'), [
    { category: 'Bolig', total: 2500 },
    { category: 'Mad', total: 500 },
  ]);
  assert.deepEqual(categoryChartData(expenses, '2026-12'), {
    labels: ['Bolig', 'Mad'], values: [2500, 500], message: null,
  });
});

// AC2
test('an expense in November 2026 is not included in December', () => {
  const storage = decemberStorage();
  add(storage, '999', 'Transport', '2026-11-30');
  add(storage, '100', 'Mad', '2026-11-15');
  const expenses = loadExpenses(storage);
  assert.deepEqual(categoryChartData(expenses, '2026-12'), {
    labels: ['Bolig', 'Mad'], values: [2500, 500], message: null,
  });
  assert.deepEqual(categoryTotals(expenses, '2026-11'), [
    { category: 'Transport', total: 999 },
    { category: 'Mad', total: 100 },
  ]);
});

// Constraint from Jacob's comment: income is never included.
test('income is never included in the chart data', () => {
  const storage = decemberStorage();
  assert.equal(addIncome(storage, { amount: '25000', description: 'Løn', date: '2026-12-01' }).ok, true);
  assert.deepEqual(categoryChartData(loadExpenses(storage), '2026-12').values, [2500, 500]);
});

// AC3
test('a month without expenses gives no categories and the empty-month text', () => {
  const expenses = loadExpenses(decemberStorage());
  assert.deepEqual(categoryTotals(expenses, '2027-01'), []);
  assert.deepEqual(categoryChartData(expenses, '2027-01'), {
    labels: [], values: [], message: 'Ingen udgifter i denne måned',
  });
  assert.equal(NO_EXPENSES_TEXT, 'Ingen udgifter i denne måned');
  assert.equal(categoryChartData([], '2026-12').message, NO_EXPENSES_TEXT);
});

// AC4
test('a new expense in the month is included in the chart data after it is saved', () => {
  const storage = decemberStorage();
  add(storage, '149,50', 'Streaming', '2026-12-09');
  add(storage, '0,10', 'Mad', '2026-12-10');
  assert.deepEqual(categoryChartData(loadExpenses(storage), '2026-12'), {
    labels: ['Bolig', 'Mad', 'Streaming'], values: [2500, 500.1, 149.5], message: null,
  });
});

// AC5
test('choosing another month gives that month\'s data', () => {
  const storage = decemberStorage();
  add(storage, '400', 'Transport', '2026-11-03');
  const expenses = loadExpenses(storage);
  assert.deepEqual(categoryChartData(expenses, '2026-12').labels, ['Bolig', 'Mad']);
  assert.deepEqual(categoryChartData(expenses, '2026-11'), {
    labels: ['Transport'], values: [400], message: null,
  });
  assert.equal(categoryChartData(expenses, '2026-10').message, NO_EXPENSES_TEXT);
});

// Requirement 1: Chart.js comes from the local copy in vendor/, loaded before the app.
test('index.html loads the local Chart.js before the app and has the chart elements', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  const vendor = html.indexOf('<script src="vendor/chart.umd.min.js"></script>');
  assert.ok(vendor > -1);
  assert.ok(vendor < html.indexOf('src="js/app.js"'));
  assert.doesNotMatch(html, /https?:\/\//);
  assert.match(html, /<canvas id="category-chart"/);
  assert.match(html, /id="category-chart-empty"/);
});
