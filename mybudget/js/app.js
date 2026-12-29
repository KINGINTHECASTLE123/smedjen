// MyBudget entry point, loaded by index.html as an ES module.
// DOM code starts here; budget logic goes in its own modules under js/ (see README.md).
import { formatMonth, MONTHS } from './month_formatter.js';
import {
  loadMonth, saveMonth, entriesInMonth, defaultDate,
} from './month.js';
import {
  loadCategories, addCategory, renameCategory, deleteCategory, DEFAULT_CATEGORIES,
} from './categories.js';
import {
  loadIncomes, addIncome, updateIncome, deleteIncome, monthTotal, formatAmount, formatDate,
} from './income.js';
import {
  loadExpenses, addExpense, updateExpense, deleteExpense, monthTotal as expenseMonthTotal,
} from './expenses.js';
import {
  loadBudgets, setBudget, monthSummary, monthToDate, budgetUsedPercent, monthSavings, STATUS_WITHIN, STATUS_NEAR, STATUS_OVER,
} from './budget.js';
import { categoryChartData } from './category_chart.js';

// The month ("YYYY-MM") shown on Dashboard, Indtægter and Udgifter.
let selectedMonth = loadMonth(localStorage, new Date());

function showSection(id) {
  closeMonthPanel();
  // Categories are the same in every month, so the month picker is hidden there.
  document.getElementById('month-picker').hidden = id === 'kategorier';
  for (const section of document.querySelectorAll('main > section')) {
    section.hidden = section.id !== id;
  }
  for (const link of document.querySelectorAll('.sidebar a')) {
    link.classList.toggle('active', link.dataset.section === id);
  }
}

document.querySelector('.sidebar').addEventListener('click', (event) => {
  const link = event.target.closest('a[data-section]');
  if (!link) return;
  event.preventDefault();
  showSection(link.dataset.section);
});

// Month picker: our own small calendar, because Safari and Firefox show
// <input type="month"> as a plain text field.
let panelYear = 0;

function renderMonthPanel() {
  document.getElementById('month-year').textContent = panelYear;
  document.getElementById('month-grid').replaceChildren(...MONTHS.map((name, i) => {
    const month = `${panelYear}-${String(i + 1).padStart(2, '0')}`;
    const button = actionButton(name.slice(0, 3), () => {
      selectMonth(month);
      closeMonthPanel();
      document.getElementById('month-button').focus();
    });
    button.setAttribute('aria-label', `${name} ${panelYear}`);
    button.setAttribute('aria-pressed', String(month === selectedMonth));
    return button;
  }));
}

function openMonthPanel() {
  panelYear = Number(selectedMonth.slice(0, 4));
  renderMonthPanel();
  document.getElementById('month-panel').hidden = false;
  document.getElementById('month-button').setAttribute('aria-expanded', 'true');
}

function closeMonthPanel() {
  document.getElementById('month-panel').hidden = true;
  document.getElementById('month-button').setAttribute('aria-expanded', 'false');
}

function changePanelYear(step) {
  panelYear = Math.min(2100, Math.max(2000, panelYear + step));
  renderMonthPanel();
}

document.getElementById('month-button').addEventListener('click', () => {
  if (document.getElementById('month-panel').hidden) openMonthPanel();
  else closeMonthPanel();
});
document.getElementById('month-prev-year').addEventListener('click', () => changePanelYear(-1));
document.getElementById('month-next-year').addEventListener('click', () => changePanelYear(1));
document.addEventListener('pointerdown', (event) => {
  if (!event.target.closest('#month-picker')) closeMonthPanel();
});
document.getElementById('month-picker').addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  closeMonthPanel();
  document.getElementById('month-button').focus();
});

// Shows, remembers and redraws everything for `month`. Half-filled forms are reset,
// so an entry is not saved in the wrong month by accident.
function selectMonth(month) {
  if (month === selectedMonth) return;
  selectedMonth = month;
  saveMonth(localStorage, month);
  showSelectedMonth();
}

function showSelectedMonth() {
  document.getElementById('month-button').textContent = formatMonth(monthToDate(selectedMonth));
  document.getElementById('budget-amount').value = '';
  document.getElementById('budget-error').hidden = true;
  resetIncomeForm();
  resetExpenseForm();
  renderIncomes(loadIncomes(localStorage));
  renderExpenses(loadExpenses(localStorage));
}

// Dashboard: the numbers, the status and the chart for the selected month.
function renderDashboard() {
  const month = selectedMonth;
  const summary = monthSummary({
    incomes: loadIncomes(localStorage),
    expenses: loadExpenses(localStorage),
    budgets: loadBudgets(localStorage),
  }, month);
  const money = (value) => (value === null ? '–' : formatAmount(value));
  document.getElementById('dashboard-income').textContent = money(summary.income);
  document.getElementById('dashboard-spending').textContent = money(summary.spending);
  document.getElementById('dashboard-savings').textContent = formatAmount(monthSavings(summary.income, summary.spending));
  document.getElementById('dashboard-budget').textContent = money(summary.budget);
  document.getElementById('dashboard-remaining').textContent = money(summary.remaining);
  document.getElementById('dashboard-percent').textContent = budgetUsedPercent(summary.budget, summary.spending);
  const status = document.getElementById('dashboard-status');
  status.textContent = summary.status;
  status.classList.toggle('status-within', summary.status === STATUS_WITHIN);
  status.classList.toggle('status-near', summary.status === STATUS_NEAR);
  status.classList.toggle('status-over', summary.status === STATUS_OVER);
  renderCategoryChart(month);
}

// Pie chart of the month's expenses per category (Chart.js from vendor/, global `Chart`).
// One chart object is kept and its data replaced, so it redraws instead of stacking canvases.
const CHART_COLORS = ['#2a6fb0', '#e07b39', '#3a9d5d', '#c94c4c', '#8a63b8', '#c9a227', '#3fa7a3', '#7a7a7a'];
let categoryChart = null;

function renderCategoryChart(month) {
  const data = categoryChartData(loadExpenses(localStorage), month);
  const box = document.getElementById('category-chart-box');
  const empty = document.getElementById('category-chart-empty');
  box.hidden = data.message !== null;
  empty.hidden = data.message === null;
  empty.textContent = data.message ?? '';
  if (data.message !== null || typeof Chart === 'undefined') return;
  const colors = data.labels.map((_, i) => CHART_COLORS[i % CHART_COLORS.length]);
  if (categoryChart) {
    categoryChart.data.labels = data.labels;
    categoryChart.data.datasets[0].data = data.values;
    categoryChart.data.datasets[0].backgroundColor = colors;
    categoryChart.update();
    return;
  }
  categoryChart = new Chart(document.getElementById('category-chart'), {
    type: 'pie',
    data: {
      labels: data.labels,
      datasets: [{ data: data.values, backgroundColor: colors, borderColor: '#fff', borderWidth: 2 }],
    },
    options: {
      plugins: {
        legend: { position: 'right' },
        tooltip: { callbacks: { label: (item) => `${item.label}: ${formatAmount(item.parsed)}` } },
      },
    },
  });
}

document.getElementById('budget-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const amount = document.getElementById('budget-amount');
  const error = document.getElementById('budget-error');
  const result = setBudget(localStorage, selectedMonth, amount.value);
  if (result.ok) {
    amount.value = '';
    error.hidden = true;
    renderDashboard();
  } else {
    error.textContent = result.error;
    error.hidden = false;
  }
  amount.focus();
});

function showCategoryError(message) {
  const error = document.getElementById('category-error');
  error.textContent = message ?? '';
  error.hidden = !message;
}

// Defaults are plain text; the user's own categories get "Omdøb" and "Slet" buttons (#116).
function renderCategories(categories) {
  const list = document.getElementById('category-list');
  list.replaceChildren(...categories.map((name) => {
    const item = document.createElement('li');
    const label = document.createElement('span');
    label.textContent = name;
    item.append(label);
    if (!DEFAULT_CATEGORIES.includes(name)) {
      const actions = document.createElement('span');
      actions.className = 'actions';
      actions.append(
        actionButton('Omdøb', () => promptRenameCategory(name)),
        actionButton('Slet', () => confirmDeleteCategory(name)),
      );
      item.append(actions);
    }
    return item;
  }));
  renderCategoryOptions(categories);
}

// Rename asks for the new name in a browser prompt; a rename also changes the expenses
// that use the category, so the expense table and dashboard are redrawn too.
function promptRenameCategory(name) {
  const newName = window.prompt(`Nyt navn til kategorien "${name}":`, name);
  if (newName === null) return;
  const select = document.getElementById('expense-category');
  const wasSelected = select.value === name;
  const result = renameCategory(localStorage, name, newName);
  renderCategories(result.categories);
  showCategoryError(result.ok ? null : result.error);
  if (!result.ok) return;
  if (wasSelected) select.value = newName.trim();
  renderExpenses(result.expenses);
}

function confirmDeleteCategory(name) {
  if (!window.confirm(`Slet kategorien "${name}"?`)) return;
  const result = deleteCategory(localStorage, name);
  renderCategories(result.categories);
  showCategoryError(result.ok ? null : result.error);
}

// The category dropdown on Udgifter: an empty choice first, so a category must be picked.
function renderCategoryOptions(categories) {
  const select = document.getElementById('expense-category');
  const selected = select.value;
  const placeholder = document.createElement('option');
  placeholder.value = '';
  placeholder.textContent = 'Vælg kategori';
  select.replaceChildren(placeholder, ...categories.map((name) => {
    const option = document.createElement('option');
    option.value = name;
    option.textContent = name;
    return option;
  }));
  select.value = categories.includes(selected) ? selected : '';
}

document.getElementById('category-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const input = document.getElementById('category-name');
  const error = document.getElementById('category-error');
  const result = addCategory(localStorage, input.value);
  if (result.ok) {
    renderCategories(result.categories);
    input.value = '';
    error.hidden = true;
  } else {
    error.textContent = result.error;
    error.hidden = false;
  }
  input.focus();
});

// The position (in loadIncomes order) of the income being edited, or null when adding.
let editingIncome = null;

function incomeFields() {
  return {
    amount: document.getElementById('income-amount'),
    description: document.getElementById('income-description'),
    date: document.getElementById('income-date'),
    error: document.getElementById('income-error'),
  };
}

// Back to "add" mode: empty form, a date in the selected month, no error.
function resetIncomeForm() {
  const fields = incomeFields();
  editingIncome = null;
  fields.amount.value = '';
  fields.description.value = '';
  fields.date.value = defaultDate(selectedMonth, new Date());
  fields.error.hidden = true;
  document.getElementById('income-submit').textContent = 'Tilføj';
  document.getElementById('income-cancel').hidden = true;
}

// Fills the form with the income's current values; the next submit saves over it.
function startIncomeEdit(index, income) {
  const fields = incomeFields();
  editingIncome = index;
  fields.amount.value = String(income.amount).replace('.', ',');
  fields.description.value = income.description;
  fields.date.value = income.date;
  fields.error.hidden = true;
  document.getElementById('income-submit').textContent = 'Gem';
  document.getElementById('income-cancel').hidden = false;
  fields.amount.focus();
}

function confirmDeleteIncome(index, income) {
  const text = `Slet indtægten "${income.description}" på ${formatAmount(income.amount)} `
    + `den ${formatDate(income.date)}?`;
  if (!window.confirm(text)) return;
  const result = deleteIncome(localStorage, index);
  if (editingIncome !== null) resetIncomeForm();
  renderIncomes(result.incomes);
}

function actionButton(text, onClick) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = text;
  button.addEventListener('click', onClick);
  return button;
}

function renderIncomes(incomes) {
  const list = document.getElementById('income-list');
  list.replaceChildren(...entriesInMonth(incomes, selectedMonth).map(({ entry: income, index }) => {
    const row = document.createElement('tr');
    const amountCell = document.createElement('td');
    amountCell.className = 'amount';
    amountCell.textContent = formatAmount(income.amount);
    const dateCell = document.createElement('td');
    dateCell.textContent = formatDate(income.date);
    const descriptionCell = document.createElement('td');
    descriptionCell.textContent = income.description;
    const actionsCell = document.createElement('td');
    actionsCell.className = 'actions';
    actionsCell.append(
      actionButton('Rediger', () => startIncomeEdit(index, income)),
      actionButton('Slet', () => confirmDeleteIncome(index, income)),
    );
    row.append(dateCell, descriptionCell, amountCell, actionsCell);
    return row;
  }));
  document.getElementById('income-total').textContent = formatAmount(monthTotal(incomes, monthToDate(selectedMonth)));
  renderDashboard();
}

document.getElementById('income-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const { amount, description, date, error } = incomeFields();
  const input = { amount: amount.value, description: description.value, date: date.value };
  const result = editingIncome === null
    ? addIncome(localStorage, input)
    : updateIncome(localStorage, editingIncome, input);
  if (result.ok) {
    renderIncomes(result.incomes);
    resetIncomeForm();
    // Follow the entry if it was dated in another month, so it does not seem to vanish.
    selectMonth(input.date.slice(0, 7));
    amount.focus();
  } else {
    error.textContent = result.error;
    error.hidden = false;
  }
});

document.getElementById('income-cancel').addEventListener('click', () => {
  resetIncomeForm();
  document.getElementById('income-amount').focus();
});

// The position (in loadExpenses order) of the expense being edited, or null when adding.
let editingExpense = null;

function expenseFields() {
  return {
    amount: document.getElementById('expense-amount'),
    description: document.getElementById('expense-description'),
    date: document.getElementById('expense-date'),
    category: document.getElementById('expense-category'),
    error: document.getElementById('expense-error'),
  };
}

// Back to "add" mode: empty form, a date in the selected month, no category, no error.
function resetExpenseForm() {
  const fields = expenseFields();
  editingExpense = null;
  fields.amount.value = '';
  fields.description.value = '';
  fields.date.value = defaultDate(selectedMonth, new Date());
  fields.category.value = '';
  fields.error.hidden = true;
  document.getElementById('expense-submit').textContent = 'Tilføj';
  document.getElementById('expense-cancel').hidden = true;
}

// Fills the form with the expense's current values; the next submit saves over it.
function startExpenseEdit(index, expense) {
  const fields = expenseFields();
  editingExpense = index;
  fields.amount.value = String(expense.amount).replace('.', ',');
  fields.description.value = expense.description;
  fields.date.value = expense.date;
  fields.category.value = expense.category;
  fields.error.hidden = true;
  document.getElementById('expense-submit').textContent = 'Gem';
  document.getElementById('expense-cancel').hidden = false;
  fields.amount.focus();
}

function confirmDeleteExpense(index, expense) {
  const text = `Slet udgiften "${expense.description}" (${expense.category}) på `
    + `${formatAmount(expense.amount)} den ${formatDate(expense.date)}?`;
  if (!window.confirm(text)) return;
  const result = deleteExpense(localStorage, index);
  if (editingExpense !== null) resetExpenseForm();
  renderExpenses(result.expenses);
}

function renderExpenses(expenses) {
  const list = document.getElementById('expense-list');
  list.replaceChildren(...entriesInMonth(expenses, selectedMonth).map(({ entry: expense, index }) => {
    const row = document.createElement('tr');
    const cells = [formatDate(expense.date), expense.category, expense.description]
      .map((text) => {
        const cell = document.createElement('td');
        cell.textContent = text;
        return cell;
      });
    const amountCell = document.createElement('td');
    amountCell.className = 'amount';
    amountCell.textContent = formatAmount(expense.amount);
    const actionsCell = document.createElement('td');
    actionsCell.className = 'actions';
    actionsCell.append(
      actionButton('Rediger', () => startExpenseEdit(index, expense)),
      actionButton('Slet', () => confirmDeleteExpense(index, expense)),
    );
    row.append(...cells, amountCell, actionsCell);
    return row;
  }));
  document.getElementById('expense-total').textContent = formatAmount(expenseMonthTotal(expenses, monthToDate(selectedMonth)));
  renderDashboard();
}

document.getElementById('expense-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const {
    amount, description, date, category, error,
  } = expenseFields();
  const input = {
    amount: amount.value, description: description.value, date: date.value, category: category.value,
  };
  const categories = loadCategories(localStorage);
  const result = editingExpense === null
    ? addExpense(localStorage, input, categories)
    : updateExpense(localStorage, editingExpense, input, categories);
  if (result.ok) {
    renderExpenses(result.expenses);
    resetExpenseForm();
    // Follow the entry if it was dated in another month, so it does not seem to vanish.
    selectMonth(input.date.slice(0, 7));
    amount.focus();
  } else {
    error.textContent = result.error;
    error.hidden = false;
  }
});

document.getElementById('expense-cancel').addEventListener('click', () => {
  resetExpenseForm();
  document.getElementById('expense-amount').focus();
});

renderCategories(loadCategories(localStorage));
showSelectedMonth();
showSection('dashboard');
