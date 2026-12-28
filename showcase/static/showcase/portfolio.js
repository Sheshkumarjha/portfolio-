const menu = document.querySelector('.menu');
const nav = document.querySelector('nav');
function showMenu(open) {
  nav.classList.toggle('shown', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.addEventListener('click', () => showMenu(!nav.classList.contains('shown')));
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) showMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('shown')) {
    showMenu(false);
    menu.focus();
  }
});
document.querySelectorAll('[data-open]').forEach(button => {
  button.addEventListener('click', () => {
    const panel = document.getElementById(button.dataset.open);
    panel.showModal();
    panel.scrollTop = 0;
  });
});
document.querySelectorAll('dialog').forEach(panel => {
  panel.querySelector('.close').addEventListener('click', () => panel.close());
  panel.addEventListener('click', event => {
    if (event.target === panel) panel.close();
  });
});
document.querySelector('#print')?.addEventListener('click', () => window.print());

const themeButton = document.querySelector('#theme');
function applyTheme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  themeButton.setAttribute('aria-pressed', String(dark));
  themeButton.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
}
applyTheme(document.documentElement.dataset.theme === 'dark');
themeButton.addEventListener('click', () => {
  applyTheme(document.documentElement.dataset.theme !== 'dark');
  try { localStorage.setItem('sj-theme', document.documentElement.dataset.theme); } catch {}
});

const search = document.querySelector('#project-search');
const term = document.querySelector('#q');
const responseArea = document.querySelector('#response');
const statusLine = document.querySelector('#response-status');
const offlineData = document.querySelector('#offline-projects');
const records = offlineData ? JSON.parse(offlineData.textContent) : null;
let lastRequest = 0;

async function runExample() {
  const id = ++lastRequest;
  const query = term.value.trim();
  const path = search.getAttribute('action') + (query ? '?q=' + encodeURIComponent(query) : '');
  document.querySelector('#path').textContent = path;
  const raw = document.querySelector('#raw');
  if (raw) raw.href = path;
  statusLine.textContent = 'Loading…';
  responseArea.textContent = '';
  try {
    let data;
    if (records) {
      const results = records.filter(row => [row.title, row.summary, ...row.technologies]
        .some(text => text.toLowerCase().includes(query.toLowerCase())));
      data = {count: results.length, results};
    } else {
      const resp = await fetch(path, {headers:{Accept:'application/json'}});
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      data = await resp.json();
    }
    if (id !== lastRequest) return;
    const label = data.count === 1 ? ' project' : ' projects';
    statusLine.textContent = (records ? 'Sample' : '200 OK') + ' · ' + data.count + label;
    responseArea.textContent = JSON.stringify(data, null, 2);
    responseArea.scrollTop = 0;
  } catch {
    if (id !== lastRequest) return;
    statusLine.textContent = 'Request failed';
    responseArea.textContent = 'The project search is unavailable. Please try again.';
  }
}
search.addEventListener('submit', event => { event.preventDefault(); runExample(); });
document.querySelector('#show-all').addEventListener('click', () => { term.value = ''; runExample(); });
runExample();

const previewForm = document.querySelector('#message[data-preview]');
previewForm?.addEventListener('submit', event => {
  event.preventDefault();
  const fields = new FormData(previewForm);
  const body = fields.get('message') + '\n\n' + fields.get('name') + '\n' + fields.get('email');
  window.location.href = previewForm.getAttribute('action') + '?subject=Portfolio%20enquiry&body=' + encodeURIComponent(body);
});
