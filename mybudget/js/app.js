// MyBudget entry point, loaded by index.html as an ES module.
// DOM code starts here; budget logic goes in its own modules under js/ (see README.md).
import { formatMonth } from './month_formatter.js';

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

document.getElementById('current-month').textContent = formatMonth(new Date());
showSection('dashboard');
