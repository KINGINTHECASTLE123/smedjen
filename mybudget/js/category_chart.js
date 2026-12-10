// Data behind the Dashboard's pie chart: one month's expenses summed per category.
// No DOM or localStorage access, so Node can test it. Only expenses are passed in,
// so income can never end up in the chart.

export const NO_EXPENSES_TEXT = 'Ingen udgifter i denne måned';

// Totals per category for the expenses dated in `month` ("YYYY-MM").
// Returns [{ category, total }] with only categories that have expenses that month,
// largest total first (ties keep the order the category first appeared).
// Sums are computed in øre to avoid floating point noise.
export function categoryTotals(expenses, month) {
  const ore = new Map();
  for (const expense of expenses) {
    if (expense.date.slice(0, 7) !== month) continue;
    ore.set(expense.category, (ore.get(expense.category) ?? 0) + Math.round(expense.amount * 100));
  }
  return [...ore]
    .map(([category, sum]) => ({ category, total: sum / 100 }))
    .sort((a, b) => b.total - a.total);
}

// What the Dashboard shows for `month`: the chart's labels and values, or the
// empty-month text when there are no expenses (then `message` is set and `labels` is empty).
export function categoryChartData(expenses, month) {
  const totals = categoryTotals(expenses, month);
  return {
    labels: totals.map((item) => item.category),
    values: totals.map((item) => item.total),
    message: totals.length === 0 ? NO_EXPENSES_TEXT : null,
  };
}
