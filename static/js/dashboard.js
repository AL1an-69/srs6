const form = document.querySelector('#dashboard-filters');
const results = document.querySelector('#dashboard-results');
const status = document.querySelector('#dashboard-status');
let pending;

async function updateDashboard() {
  pending?.abort();
  const controller = new AbortController();
  pending = controller;
  const query = new URLSearchParams(new FormData(form));
  for (const [key, value] of [...query]) {
    if (!value) query.delete(key);
  }
  const endpoint = new URL(form.action);
  endpoint.search = query.toString();
  const fragment = new URL(endpoint);
  fragment.searchParams.set('fragment', '1');
  results.setAttribute('aria-busy', 'true');
  try {
    const response = await fetch(fragment, { signal: controller.signal, credentials: 'same-origin' });
    if (response.redirected) {
      location.assign(response.url);
      return;
    }
    if (!response.ok) throw new Error();
    const html = await response.text();
    if (controller.signal.aborted) return;
    results.innerHTML = html;
    history.replaceState(null, '', endpoint);
    document.querySelectorAll('.dashboard-tabs a').forEach(link => {
      const target = new URL(link.href);
      target.search = '';
      if (query.has('faculty')) target.searchParams.set('faculty', query.get('faculty'));
      link.href = target;
    });
    status.className = 'visually-hidden';
    status.textContent = 'Показатели и графики обновлены.';
  } catch (error) {
    if (error.name === 'AbortError') return;
    status.className = 'alert alert-danger';
    status.textContent = 'Не удалось обновить дашборд. Повторите попытку.';
  } finally {
    if (pending === controller) results.removeAttribute('aria-busy');
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  updateDashboard();
});
document.querySelector('#dashboard-reset').addEventListener('click', event => {
  event.preventDefault();
  form.querySelectorAll('select').forEach(select => { select.value = ''; });
  updateDashboard();
});
