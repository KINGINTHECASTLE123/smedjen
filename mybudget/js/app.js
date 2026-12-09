// MyBudget entry point, loaded by index.html as an ES module.
// DOM code starts here; budget logic goes in its own modules under js/ (see README.md).
import { formatMonth } from './month_formatter.js';
import { loadCategories, addCategory } from './categories.js';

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

document.getElementById('current-month').textContent = formatMonth(new Date());
renderCategories(loadCategories(localStorage));
showSection('dashboard');
