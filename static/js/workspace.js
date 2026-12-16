const app = document.querySelector('#registry-workspace');
const filters = document.querySelector('#course-filters');
const notice = document.querySelector('#workspace-notice');
const csrf = app.querySelector('[name=csrfmiddlewaretoken]').value;
const canManage = app.dataset.manage === 'true';
const endpoints = { courses: app.dataset.courses, departments: app.dataset.departments };
const scopes = {
  courses: { body: '#course-rows', template: '#course-row-template', title: 'Курсы', name: 'курс' },
  departments: { body: '#department-rows', template: '#department-row-template', title: 'Факультеты', name: 'факультет' },
};
let page = 1;
let appliedFilters = new URLSearchParams(new FormData(filters));
let courseRequest;

const messages = {
  400: 'Проверьте значения полей и попробуйте снова.',
  401: 'Сеанс завершён. Войдите в систему ещё раз.',
  403: 'Операция запрещена. Для изменения данных нужна роль «Методист» и действующий сеанс.',
  404: 'Запись не найдена. Возможно, её уже удалили. Обновите список.',
  409: 'Операция конфликтует с текущими данными.',
};

async function api(url, method = 'GET', data, signal) {
  const write = method !== 'GET';
  const options = { method, signal, headers: { Accept: 'application/json' } };
  if (write) options.headers['X-CSRFToken'] = csrf;
  if (data !== undefined) {
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(data);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Нет связи с приложением. Проверьте подключение и повторите попытку.');
  }

  if (response.status === 204) return null;
  const payload = (response.headers.get('Content-Type') || '').includes('application/json')
    ? await response.json().catch(() => null) : null;
  if (response.ok && payload !== null) return payload;

  const fallback = response.status >= 500
    ? 'Сервер временно не может выполнить запрос. Повторите попытку позже.'
    : messages[response.status] || 'Не удалось получить данные. Повторите попытку.';
  const detail = response.status === 409 && typeof payload?.detail === 'string' ? payload.detail : fallback;
  const error = new Error(detail);
  error.fields = response.status === 400 && payload && !Array.isArray(payload) ? payload : null;
  throw error;
}

function notify(text, error = false) {
  notice.hidden = !text;
  notice.className = `alert alert-${error ? 'danger' : 'success'}`;
  notice.textContent = text;
}

function optionList(select, departments, emptyText, selected) {
  select.replaceChildren(new Option(emptyText, ''));
  departments.forEach(dept => select.add(new Option(dept.name, dept.id)));
  select.value = String(selected ?? '');
  if (select.selectedIndex < 0) select.value = '';
}

function renderRows(scope, records) {
  const info = scopes[scope];
  const body = document.querySelector(info.body);
  const template = document.querySelector(info.template);
  body.replaceChildren();
  if (!records.length) {
    const row = body.insertRow();
    const cell = row.insertCell();
    cell.colSpan = canManage ? 3 : 2;
    cell.className = 'text-secondary py-3';
    cell.textContent = 'По выбранным условиям записей нет.';
    return;
  }
  for (const record of records) {
    const row = template.content.cloneNode(true);
    row.querySelector('tr').dataset.recordId = record.id;
    row.querySelectorAll('[data-field]').forEach(cell => {
      const field = cell.dataset.field === 'department_mobile' ? 'department_name' : cell.dataset.field;
      cell.textContent = record[field] ?? '';
    });
    if (canManage) {
      const actions = document.querySelector('#workspace-actions-template').content.cloneNode(true);
      actions.querySelectorAll('button').forEach(button => {
        button.dataset.scope = scope;
        button.dataset.id = record.id;
        button.dataset.label = record.title ?? record.name;
      });
      row.querySelector('[data-actions]').append(actions);
    }
    body.append(row);
  }
}

async function loadDepartments() {
  const records = await api(endpoints.departments);
  const select = filters.elements.department;
  optionList(select, records, 'Все факультеты', select.value);
  renderRows('departments', records);
}

async function loadCourses() {
  courseRequest?.abort();
  const controller = new AbortController();
  courseRequest = controller;
  const query = new URLSearchParams(appliedFilters);
  for (const [key, value] of [...query]) {
    if (!value) query.delete(key);
  }
  query.set('page', page);
  try {
    const records = await api(`${endpoints.courses}?${query}`, 'GET', undefined, controller.signal);
    if (controller.signal.aborted) return;
    renderRows('courses', records.results);
    document.querySelector('#course-total').textContent = `Найдено: ${records.count} · Страница ${page}`;
    document.querySelector('#courses-prev').disabled = !records.previous;
    document.querySelector('#courses-next').disabled = !records.next;
  } catch (error) {
    if (error.name !== 'AbortError') throw error;
  }
}

async function reloadAll() {
  await loadDepartments();
  if (!filters.elements.department.value && appliedFilters.get('department')) {
    appliedFilters.delete('department');
  }
  await loadCourses();
}

function run(task) {
  return task().catch(error => notify(error.message, true));
}

app.querySelectorAll('[data-section]').forEach(button => {
  button.addEventListener('click', () => {
    const scope = button.dataset.section;
    app.querySelectorAll('[data-section]').forEach(tab => {
      const active = tab === button;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-pressed', String(active));
    });
    for (const key of Object.keys(scopes)) {
      document.querySelector(`#workspace-${key}`).hidden = key !== scope;
    }
  });
});

filters.addEventListener('submit', event => {
  event.preventDefault();
  appliedFilters = new URLSearchParams(new FormData(filters));
  page = 1;
  notify('');
  run(loadCourses);
});
filters.addEventListener('reset', () => {
  // The reset event fires before the controls have returned to their defaults.
  setTimeout(() => {
    appliedFilters = new URLSearchParams(new FormData(filters));
    page = 1;
    notify('');
    run(loadCourses);
  }, 0);
});
for (const [id, delta] of [['#courses-prev', -1], ['#courses-next', 1]]) {
  document.querySelector(id).addEventListener('click', () => {
    page += delta;
    run(loadCourses);
  });
}

if (canManage) {
  const editor = document.querySelector('#record-editor');
  const editorForm = document.querySelector('#record-form');
  const fieldset = document.querySelector('#editor-fields');
  const courseFields = document.querySelector('#editor-course-fields');
  const editorError = document.querySelector('#editor-error');
  const editorSubmit = document.querySelector('#editor-submit');
  const confirmation = document.querySelector('#delete-confirmation');
  const deleteForm = document.querySelector('#delete-form');
  const deleteSubmit = document.querySelector('#delete-submit');
  const deleteError = document.querySelector('#delete-error');
  let editorRequest;
  let editState;
  let deleteState;

  function modalError(target, error) {
    target.textContent = error.message;
    target.hidden = false;
  }

  function clearEditorErrors() {
    editorError.hidden = true;
    for (const control of [editorForm.elements.name, editorForm.elements.department]) {
      control.classList.remove('is-invalid');
      control.removeAttribute('aria-invalid');
    }
  }

  function showEditorError(error, course) {
    modalError(editorError, error);
    const fields = error.fields || {};
    const names = { [course ? 'title' : 'name']: 'name', department: 'department' };
    for (const [key, controlName] of Object.entries(names)) {
      if (!fields[key]) continue;
      const control = editorForm.elements[controlName];
      control.classList.add('is-invalid');
      control.setAttribute('aria-invalid', 'true');
      document.querySelector(`#editor-${controlName}-error`).textContent =
        Array.isArray(fields[key]) ? fields[key].join(' ') : fields[key];
    }
    editorForm.querySelector('.is-invalid')?.focus();
  }

  function closeModal(modal) {
    modal.querySelector('[data-bs-dismiss="modal"]').click();
  }

  function announceMutation(message) {
    notify(message);
    page = 1;
    reloadAll().catch(error => notify(`${message} ${error.message}`, true));
  }

  editor.addEventListener('show.bs.modal', async event => {
    const trigger = event.relatedTarget;
    if (!trigger) return;
    const scope = trigger.dataset.create || trigger.dataset.scope;
    const id = trigger.dataset.id;
    const course = scope === 'courses';
    editState = { scope, id, course };
    editorRequest?.abort();
    const controller = new AbortController();
    editorRequest = controller;
    editorForm.reset();
    clearEditorErrors();
    courseFields.hidden = !course;
    editorForm.elements.department.disabled = !course;
    editorForm.elements.description.disabled = !course;
    document.querySelector('#editor-title').textContent =
      id ? `Редактирование: ${trigger.dataset.label}` : `Добавить ${scopes[scope].name}`;
    document.querySelector('#editor-name-label').textContent = course ? 'Название курса' : 'Название факультета';
    fieldset.disabled = true;
    editorSubmit.disabled = true;
    try {
      const [departments, record] = await Promise.all([
        course ? api(endpoints.departments, 'GET', undefined, controller.signal) : [],
        id ? api(`${endpoints[scope]}${id}/`, 'GET', undefined, controller.signal) : null,
      ]);
      if (controller.signal.aborted) return;
      editorForm.elements.name.value = record ? record.title ?? record.name : '';
      if (course) {
        optionList(editorForm.elements.department, departments, 'Выберите факультет', record?.department);
        editorForm.elements.description.value = record?.description || '';
      }
      fieldset.disabled = false;
      editorSubmit.disabled = false;
    } catch (error) {
      if (error.name !== 'AbortError') {
        modalError(editorError, error);
        if (error.message === messages[404]) run(reloadAll);
      }
    }
  });

  editor.addEventListener('hide.bs.modal', () => editorRequest?.abort());
  editorForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (editorSubmit.disabled) return;
    clearEditorErrors();
    const { scope, id, course } = editState;
    const data = course
      ? { title: editorForm.elements.name.value, description: editorForm.elements.description.value }
      : { name: editorForm.elements.name.value };
    if (course && editorForm.elements.department.value) {
      data.department = Number(editorForm.elements.department.value);
    } else if (course && id) {
      // An omitted field on PATCH keeps its old value, so send null for a cleared selection.
      data.department = null;
    }
    editorSubmit.disabled = true;
    try {
      const record = await api(id ? `${endpoints[scope]}${id}/` : endpoints[scope], id ? 'PATCH' : 'POST', data);
      closeModal(editor);
      announceMutation(`Запись «${record.title ?? record.name}» сохранена.`);
    } catch (error) {
      showEditorError(error, course);
    } finally {
      editorSubmit.disabled = false;
    }
  });

  confirmation.addEventListener('show.bs.modal', event => {
    const { scope, id, label } = event.relatedTarget.dataset;
    deleteState = { scope, id, label };
    deleteError.hidden = true;
    document.querySelector('#delete-question').textContent = `Вы действительно хотите удалить «${label}»?`;
  });
  deleteForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (deleteSubmit.disabled) return;
    const { scope, id, label } = deleteState;
    deleteSubmit.disabled = true;
    deleteError.hidden = true;
    try {
      await api(`${endpoints[scope]}${id}/`, 'DELETE');
      closeModal(confirmation);
      announceMutation(`Запись «${label}» удалена.`);
    } catch (error) {
      modalError(deleteError, error);
    } finally {
      deleteSubmit.disabled = false;
    }
  });
}

run(reloadAll);
