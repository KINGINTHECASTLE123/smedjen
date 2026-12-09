// MyBudget entry point, loaded by index.html as an ES module.
// DOM code starts here; budget logic goes in its own modules under js/ (see README.md).
import { formatMonth } from './month_formatter.js';
import { loadCategories, addCategory } from './categories.js';
import {
  loadIncomes, addIncome, monthTotal, formatAmount, formatDate, toISODate,
} from './income.js';

function showSection(id) {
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

function renderCategories(categories) {
  const list = document.getElementById('category-list');
  list.replaceChildren(...categories.map((name) => {
    const item = document.createElement('li');
    item.textContent = name;
    return item;
  }));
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

function renderIncomes(incomes) {
  const list = document.getElementById('income-list');
  list.replaceChildren(...incomes.map((income) => {
    const row = document.createElement('tr');
    const amountCell = document.createElement('td');
    amountCell.className = 'amount';
    amountCell.textContent = formatAmount(income.amount);
    const dateCell = document.createElement('td');
    dateCell.textContent = formatDate(income.date);
    const descriptionCell = document.createElement('td');
    descriptionCell.textContent = income.description;
    row.append(dateCell, descriptionCell, amountCell);
    return row;
  }));
  document.getElementById('income-total').textContent = formatAmount(monthTotal(incomes, new Date()));
}

document.getElementById('income-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const amount = document.getElementById('income-amount');
  const description = document.getElementById('income-description');
  const date = document.getElementById('income-date');
  const error = document.getElementById('income-error');
  const result = addIncome(localStorage, {
    amount: amount.value, description: description.value, date: date.value,
  });
  if (result.ok) {
    renderIncomes(result.incomes);
    amount.value = '';
    description.value = '';
    date.value = toISODate(new Date());
    error.hidden = true;
    amount.focus();
  } else {
    error.textContent = result.error;
    error.hidden = false;
  }
});

document.getElementById('current-month').textContent = formatMonth(new Date());
document.getElementById('income-date').value = toISODate(new Date());
renderCategories(loadCategories(localStorage));
renderIncomes(loadIncomes(localStorage));
showSection('dashboard');
