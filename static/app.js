'use strict';
let factorChallenge = null, factorEnabled = false;
const $ = (id) => document.getElementById(id);
const form = $('entry-form');
let currentSession = null;
let editingId = null;
const readOnlyDemo = document.body.classList.contains('readonly-demo');
// Stable stored category values preserve existing database records.
const categoryNames = {'Жалақы':'Salary', 'Қосымша табыс':'Side income', 'Басқа кіріс':'Other income',
  'Азық-түлік':'Groceries', 'Көлік':'Transport', 'Коммуналдық':'Utilities', 'Демалыс':'Leisure', 'Басқа шығыс':'Other expenses'};
const categoryMeta = {'Жалақы':['bag','c-salary'], 'Қосымша табыс':['laptop','c-extra'], 'Басқа кіріс':['coins','c-other'],
  'Азық-түлік':['cart','c-food'], 'Көлік':['car','c-transport'], 'Коммуналдық':['home','c-bills'], 'Демалыс':['fun','c-fun'], 'Басқа шығыс':['dots','c-other']};
const categoryName = (value) => categoryNames[value] || value;
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  svg.setAttribute('class', 'i'); svg.setAttribute('aria-hidden', 'true');
  use.setAttribute('href', '#i-' + name); svg.append(use); return svg;
}
function catBadge(value) {
  const [name, cls] = categoryMeta[value] || ['dots', 'c-other'];
  const badge = document.createElement('span'); badge.className = 'cat ' + cls; badge.append(icon(name)); return badge;
}
let categories = null;
let appliedFilters = '';
let refreshVersion = 0;
const money = (minor) => new Intl.NumberFormat(window.BudgetUI.locale(), {maximumFractionDigits: 2, minimumFractionDigits: minor % 100 ? 2 : 0}).format(minor / 100) + ' ₸';
const today = new Date();
$('date').value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
async function request(path, options) {
  const response = await fetch(path, options);
  if (response.status === 401) { window.location.replace('/login'); throw new Error('Please sign in again.'); }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}
function updateOtherDescription() {
  const isOtherExpense = form.elements.kind.value === 'expense' && $('category').value === 'Басқа шығыс';
  const field = $('other-description-field');
  const input = $('category-description');
  field.hidden = !isOtherExpense;
  input.required = isOtherExpense;
  input.disabled = !isOtherExpense;
}
function setCategories() {
  if (!categories) return;
  $('category').replaceChildren(...categories[form.elements.kind.value].map((name) => new Option(categoryName(name), name)));
  updateOtherDescription();
}
form.addEventListener('change', (event) => {
  if (event.target.name === 'kind') setCategories();
  if (event.target.name === 'category') updateOtherDescription();
});
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

// Функция для удаления транзакции
async function deleteTransaction(id) {
  try {
    await request('/api/transactions/delete', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ id: id })
    });
    if (editingId === id) resetEntry();
    await refresh();
  } catch (error) {
    alert(window.BudgetUI.t(error.message || 'Could not delete transaction.'));
  }
}


function spendingStatus(limit, spent) {
  const remaining = limit - spent;
  const t = window.BudgetUI.t;
  let key = 'Remaining: {amount}';
  let level = 'normal';
  if (spent >= limit) {
    level = 'exhausted';
    key = spent > limit ? 'Over limit by {amount}' : 'Spending limit reached.';
  } else if (spent * 5 >= limit * 4) {
    level = 'warning';
    key = 'Close to the limit. Remaining: {amount}';
  }
  return {level, text: t(key).replace('{amount}', money(Math.abs(remaining)))};
}

let limitsVersion = 0;
async function loadLimits() {
  const version = ++limitsVersion;
  const month = monthValue(new Date());
  const container = $('limits-list');
  const t = window.BudgetUI.t;
  try {
    const limits = await request('/api/limits?' + new URLSearchParams({month}));
    if (version !== limitsVersion) return;
    $('limits-period').textContent = t(currentSession?.role === 'child'
      ? 'Your spending in {month}' : 'Family spending in {month}').replace('{month}', monthLabel(month));
    container.replaceChildren();
    if (currentSession?.role === 'parent') updateLimitOptions(limits);
    if (limits.length === 0) {
      container.append(element('p', 'No category spending limits set yet.', 'muted'));
    }
    for (const {category, limit_minor: limit, spent_minor: spent} of limits) {
      const row = element('article', '', 'limit-row');
      const details = element('div', '', 'limit-details');
      const status = spendingStatus(limit, spent);
      row.dataset.status = status.level;
      details.append(element('strong', categoryName(category)),
        element('p', t('{spent} spent of {limit}').replace('{spent}', money(spent)).replace('{limit}', money(limit)), 'muted'),
        element('p', status.text, 'limit-status'));
      const progress = document.createElement('progress');
      progress.max = limit || 1;
      progress.value = limit ? Math.min(spent, limit) : 1;
      progress.setAttribute('aria-label', t(categoryName(category)));
      details.append(progress);
      row.append(details);
      if (!readOnlyDemo && currentSession?.role === 'parent') {
        const actions = element('div', '', 'limit-actions');
        const remove = element('button', 'Remove limit', 'secondary');
        remove.type = 'button';
        remove.addEventListener('click', () => openLimitDelete(category));
        actions.append(remove);
        row.append(actions);
      }
      container.append(row);
    }
  } catch (error) {
    if (version === limitsVersion) {
      container.replaceChildren(element('p', error.message || 'Could not load spending limits.', 'error'));
    }
  }
}

function renderAchievements(activity) {
  const milestones = [
    ['First entry', 'Record your first transaction.', activity.transactions, 1],
    ['Budget tracker', 'Record five transactions.', activity.transactions, 5],
    ['Steady routine', 'Record transactions on three different dates.', activity.days, 3],
  ];
  let unlocked = 0;
  const items = milestones.map(([title, description, count, goal]) => {
    const achieved = count >= goal;
    if (achieved) unlocked++;
    const item = element('li', '', achieved ? 'achievement unlocked' : 'achievement');
    const heading = element('div', '', 'achievement-title');
    heading.append(element('strong', title), element('span', achieved ? 'Unlocked' : `${count} / ${goal}`));
    item.append(heading, element('small', description, 'muted'));
    return item;
  });
  $('achievement-count').textContent = `${unlocked} / ${milestones.length}`;
  $('achievement-progress').value = unlocked;
  $('achievement-list').replaceChildren(...items);
}

// ---- Trash: deleted transactions can be restored or removed forever ----
const postJson = (path, body) => request(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
function trashButton(label, className, handler) {
  const button = element('button', label, className); button.type = 'button';
  button.addEventListener('click', handler); return button;
}
async function trashAction(path, id) {
  try { await postJson(path, {id}); await refresh(); }
  catch (error) { alert(window.BudgetUI.t(error.message || 'Request failed.')); }
}
async function loadTrash() {
  const rows = await request('/api/trash');
  $('trash-count').textContent = window.BudgetUI.t('{n} records').replace('{n}', rows.length);
  $('trash-empty').hidden = rows.length !== 0;
  $('trash-empty-btn').hidden = readOnlyDemo || rows.length === 0;
  $('trash-list').replaceChildren(...rows.map((row) => {
    const li = document.createElement('li'); li.className = 'tx trash-item';
    const text = document.createElement('div');
    const details = [row.category_description, row.note].filter(Boolean).join(' · ') || 'No note';
    text.append(element('span', categoryName(row.category), 'row-title'), Object.assign(element('small', details), {translate: false}),
      Object.assign(element('small', row.owner), {translate: false}));
    const side = document.createElement('div'); side.className = 'side';
    side.append(element('span', `${row.kind === 'income' ? '+' : '−'}${money(row.amount_minor)}`, `amount ${row.kind}`),
      element('span', row.date.split('-').reverse().join('.'), 'date-cell'));
    li.append(catBadge(row.category), text, side);
    if (canEdit(row)) {
      const actions = element('div', '', 'transaction-actions');
      const restore = trashButton('Restore', 'edit-button restore-button', () => trashAction('/api/trash/restore', row.id));
      const purge = trashButton('Delete forever', 'edit-button purge-button', () => {
        if (confirm(window.BudgetUI.t('Delete this transaction forever? This cannot be undone.'))) trashAction('/api/trash/purge', row.id);
      });
      actions.append(restore, purge); li.append(actions);
    }
    return li;
  }));
}
$('trash-empty-btn').addEventListener('click', async () => {
  if (!confirm(window.BudgetUI.t('Delete everything in the trash forever? This cannot be undone.'))) return;
  try { await postJson('/api/trash/empty', {}); await refresh(); }
  catch (error) { alert(window.BudgetUI.t(error.message || 'Request failed.')); }
});

// ---- Savings goals with visual progress ----
function goalRing(percent) {
  const NS = 'http://www.w3.org/2000/svg', R = 30, C = 2 * Math.PI * R;
  const mk = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
  const svg = mk('svg', {viewBox: '0 0 80 80', class: 'goal-ring', role: 'img', 'aria-label': percent + '%'});
  svg.append(mk('circle', {cx: 40, cy: 40, r: R, class: 'goal-ring-bg'}));
  svg.append(mk('circle', {cx: 40, cy: 40, r: R, class: 'goal-ring-fg', 'stroke-dasharray': `${C * Math.min(percent, 100) / 100} ${C}`, transform: 'rotate(-90 40 40)'}));
  const label = mk('text', {x: 40, y: 45, 'text-anchor': 'middle', class: 'goal-ring-text'}); label.textContent = percent + '%';
  svg.append(label); return svg;
}
function goalCard(goal) {
  const percent = Math.min(100, Math.floor(goal.saved_minor * 100 / goal.target_minor));
  const done = goal.saved_minor >= goal.target_minor;
  const card = element('article', '', 'goal-card' + (done ? ' done' : ''));
  const badge = element('span', '', 'goal-icon'); badge.append(icon(goal.icon));
  const title = element('div', '', 'goal-title');
  title.append(Object.assign(element('strong', goal.name), {translate: false}),
    Object.assign(element('small', goal.owner), {translate: false}));
  const head = element('div', '', 'goal-head'); head.append(badge, title, goalRing(percent));
  const track = element('div', '', 'goal-track'); track.setAttribute('role', 'progressbar');
  track.setAttribute('aria-valuemin', '0'); track.setAttribute('aria-valuemax', '100'); track.setAttribute('aria-valuenow', String(percent));
  const fill = document.createElement('i'); fill.style.width = percent + '%'; track.append(fill);
  const left = Math.max(goal.target_minor - goal.saved_minor, 0);
  const info = element('div', '', 'goal-info');
  info.append(element('span', `${money(goal.saved_minor)} / ${money(goal.target_minor)}`),
    element('span', done ? 'Goal reached!' : window.BudgetUI.t('{amount} left').replace('{amount}', money(left)), done ? 'goal-done' : 'muted'));
  card.append(head, track, info);
  if (goal.deadline && !done) {
    const days = Math.ceil((new Date(goal.deadline + 'T23:59:59') - new Date()) / 86400000);
    const months = Math.max(Math.ceil(days / 30), 1);
    const hint = days < 0 ? window.BudgetUI.t('Deadline passed') :
      window.BudgetUI.t('Deadline {date} · save about {amount} per month').replace('{date}', goal.deadline.split('-').reverse().join('.')).replace('{amount}', money(Math.ceil(left / months)));
    card.append(Object.assign(element('small', hint, 'muted'), {translate: false}));
  }
  if (canEdit(goal)) {
    const form = element('form', '', 'goal-contribute');
    const input = document.createElement('input');
    input.type = 'text'; input.inputMode = 'decimal'; input.maxLength = 13; input.required = true;
    input.placeholder = 'Amount, ₸'; input.setAttribute('aria-label', 'Amount, ₸');
    const add = element('button', 'Add savings', 'edit-button'); add.type = 'submit';
    const remove = element('button', '', 'delete-btn'); remove.type = 'button';
    remove.title = 'Delete goal'; remove.setAttribute('aria-label', 'Delete goal'); remove.append(icon('trash'));
    remove.addEventListener('click', async () => {
      if (!confirm(window.BudgetUI.t('Delete this goal?'))) return;
      try { await postJson('/api/goals/delete', {id: goal.id}); await loadGoals(); }
      catch (error) { alert(window.BudgetUI.t(error.message || 'Request failed.')); }
    });
    form.addEventListener('submit', async (event) => {
      event.preventDefault(); add.disabled = true;
      try { await postJson('/api/goals/contribute', {id: goal.id, amount: input.value}); await loadGoals(); window.FamilyPlay?.load(); }
      catch (error) { alert(window.BudgetUI.t(error.message || 'Request failed.')); add.disabled = false; }
    });
    form.append(input, add, remove); card.append(form);
  }
  return card;
}
async function loadGoals() {
  const goals = await request('/api/goals');
  $('goals-count').textContent = goals.length ? `${goals.filter((g) => g.saved_minor >= g.target_minor).length} / ${goals.length}` : '';
  $('goals-empty').hidden = goals.length !== 0;
  $('goals-list').replaceChildren(...goals.map(goalCard));
}
$('goal-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = $('goal-message');
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  if (!payload.deadline) delete payload.deadline;
  try {
    await postJson('/api/goals', payload);
    event.currentTarget.reset();
    message.textContent = 'Goal added'; message.className = 'success';
    await loadGoals();
  } catch (error) { message.textContent = window.BudgetUI.t(error.message || 'Request failed.'); message.className = 'error'; }
});
$('goal-form').hidden = readOnlyDemo;

const historyDialog = $('history-dialog');
$('history-close').addEventListener('click', () => historyDialog.close());
historyDialog.addEventListener('click', event => {
  if (event.target === historyDialog) historyDialog.close();
});
async function showHistory(row) {
  $('history-title').textContent = window.BudgetUI.t('Transaction history') + ' #' + row.id;
  $('history-list').replaceChildren();
  $('history-error').textContent = '';
  historyDialog.showModal();
  try {
    const versions = await request('/api/transactions/history?' + new URLSearchParams({id: row.id}));
    for (const entry of versions) {
      const item = element('li', '', 'history-item');
      const heading = element('strong', window.BudgetUI.t(entry.action === 'created' ? 'New' : 'Edited') + ' · v' + entry.version);
      const author = element('span', entry.actor, 'history-actor'); author.translate = false;
      const when = element('time', new Date(entry.changed_at).toLocaleString(window.BudgetUI.locale()));
      const details = element('p', `${entry.date} · ${categoryName(entry.category)} · ${money(entry.amount_minor)} · ${entry.note || '—'}`);
      item.append(heading, author, when, details);
      $('history-list').append(item);
    }
  } catch (error) { $('history-error').textContent = error.message; }
}
function celebrateSave() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const burst = element('div', '', 'confetti-burst');
  burst.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < 28; i++) {
    const piece = element('i', '', 'confetti-piece');
    piece.style.setProperty('--angle', `${i * 360 / 28}deg`);
    piece.style.setProperty('--distance', `${55 + (i % 4) * 15}px`);
    piece.style.setProperty('--color', ['#4d8deb', '#34bd99', '#f6ba58', '#e979a6'][i % 4]);
    burst.append(piece);
  }
  $('save').append(burst);
  burst.addEventListener('animationend', event => {
    if (event.target === burst) burst.remove();
  });
}

async function refresh() {
  const version = ++refreshVersion;
  const data = await request('/api/budget' + (appliedFilters ? '?' + appliedFilters : ''));
  if (version !== refreshVersion) return;
  renderDetailedReport(data);
  renderAchievements(data.activity);
  window.FamilyPlay?.load();
  $('income').textContent = money(data.summary.income_minor);
  $('expense').textContent = money(data.summary.expense_minor);
  $('balance').textContent = money(data.summary.balance_minor);
  $('count').textContent = window.BudgetUI.t('{n} records').replace('{n}', data.summary.count);
  $('records').replaceChildren(...data.transactions.map((row) => {
    const li = document.createElement('li'); li.className = 'tx';
    const text = document.createElement('div');
    const details = [row.category_description, row.note].filter(Boolean).join(' · ') || 'No note';
    text.append(element('span', categoryName(row.category), 'row-title'), Object.assign(element('small', details), {translate: false}));
    const side = document.createElement('div'); side.className = 'side';
    side.append(element('span', `${row.kind === 'income' ? '+' : '−'}${money(row.amount_minor)}`, `amount ${row.kind}`),
      element('span', row.date.split('-').reverse().join('.'), 'date-cell'));
    const del = document.createElement('button');
    del.type = 'button'; del.className = 'delete-btn'; del.title = 'Move to trash'; del.setAttribute('aria-label', 'Move to trash');
    del.append(icon('trash')); del.addEventListener('click', () => deleteTransaction(row.id));
    const author = element('small', '', 'transaction-author');
    author.append(element('span', 'Added by'), document.createTextNode(' '),
      Object.assign(element('strong', row.owner), {translate: false}));
    text.append(author);
    if (row.updated_by) {
      const editor = element('small', '', 'transaction-author');
      editor.append(element('span', 'Edited by'), document.createTextNode(' '),
        Object.assign(element('strong', row.updated_by), {translate: false}));
      text.append(editor);
    }
    const state = element('span', row.version > 1 ? 'Edited' : 'New', 'version-badge');
    text.append(state);
    li.append(catBadge(row.category), text, side);
    const actions = element('div', '', 'transaction-actions');
    const history = element('button', 'History', 'history-button'); history.type = 'button';
    history.addEventListener('click', () => showHistory(row)); actions.append(history);
    if (canEdit(row)) {
      const edit = element('button', 'Edit', 'edit-button'); edit.type = 'button';
      edit.addEventListener('click', () => startEdit(row)); actions.append(edit, del);
    }
    li.append(actions);
    return li;
  }));
  $('empty').hidden = data.transactions.length !== 0;
  const chart = $('category-chart');
  chart.replaceChildren();
  const entries = Object.entries(data.expenses_by_category);
  if (!entries.length) chart.append(element('p', 'Add an expense to see your spending breakdown.', 'muted'));
  for (const [name, amount] of entries) {
    const percent = Math.round(amount / data.summary.expense_minor * 100);
    const item = element('div', '', 'chart-item');
    const body = document.createElement('div');
    const line = element('div', '', 'chart-label');
    line.append(element('span', categoryName(name)), element('span', `${money(amount)} · ${percent}%`));
    const track = document.createElement('div'); track.className = 'track ' + (categoryMeta[name] || [0, 'c-other'])[1];
    track.setAttribute('role', 'img'); track.setAttribute('aria-label', `${categoryName(name)}: ${percent}%`);
    const fill = document.createElement('i'); fill.style.width = percent + '%'; track.append(fill);
    body.append(line, track); item.append(catBadge(name), body); chart.append(item);
  }
  renderDonut(entries, data.summary.expense_minor);
  
  // limit
  await loadLimits();
  // trash and goals
  await Promise.all([loadTrash(), loadGoals()]).catch((error) => console.error('Could not load trash/goals', error));

  $('filter-status').textContent = appliedFilters ? window.BudgetUI.t('{n} matching records · Filters applied').replace('{n}', data.summary.count) : 'All transactions';
  $('load-error').hidden = true;
  if (comparison) await fetchComparison(comparison.month_a, comparison.month_b);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if ($('save').disabled) return;
  $('save').disabled = true;
  const message = $('form-message');
  const warning = $('entry-limit-warning');
  warning.textContent = '';
  message.textContent = 'Saving…'; message.className = '';
  const payload = Object.fromEntries(new FormData(form).entries());
  if (editingId !== null) payload.id = editingId;
  $('cancel-edit').disabled = true;
  let saved;
  try {
    saved = await request(editingId === null ? '/api/transactions' : '/api/transactions/update', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
  } catch (error) {
    message.textContent = error instanceof TypeError ? 'Connection lost. Refresh and check for the record before trying again.' : error.message;
    message.className = 'error'; $('save').disabled = false; $('cancel-edit').disabled = false; return;
  }
  resetEntry();
  $('amount').value = ''; $('note').value = ''; $('category-description').value = '';
  updateOtherDescription();
  message.textContent = saved.duplicate ? 'Transaction already saved' : 'Transaction saved';
  message.className = 'success';
  if (!saved.duplicate) celebrateSave();
  const showSpendingWarning = async () => {
    if (payload.kind !== 'expense') return;
    const month = payload.date.slice(0, 7);
    const limits = await request('/api/limits?' + new URLSearchParams({month}));
    const cap = limits.find(row => row.category === payload.category);
    if (!cap) return;
    const status = spendingStatus(cap.limit_minor, cap.spent_minor);
    if (status.level === 'normal') return;
    warning.dataset.status = status.level;
    warning.textContent = [
      window.BudgetUI.t(categoryName(cap.category)), monthLabel(month), status.text
    ].join(' · ');
  };
  await Promise.all([
    refresh().catch(() => {
      $('load-error').textContent = 'Transaction saved, but the list could not refresh. Reload the page.';
      $('load-error').hidden = false;
    }),
    showSpendingWarning().catch(() => {
      warning.dataset.status = 'warning';
      warning.textContent = 'Could not load spending limits.';
    })
  ]);
  $('save').disabled = false; $('amount').focus();
});

function updateLimitOptions(limits) {
  const configured = new Set(limits.map(row => row.category));
  const select = $('limit-category');
  let firstAvailable = '';
  for (const option of select.options) {
    option.disabled = configured.has(option.value);
    if (!option.disabled && !firstAvailable) firstAvailable = option.value;
  }
  if (!select.value || configured.has(select.value)) select.value = firstAvailable;
  $('limits-form').hidden = !firstAvailable;
  $('limits-all-set').hidden = Boolean(firstAvailable);
}

$('limits-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = $('limit-save');
  if (button.disabled) return;
  const message = $('limits-message');
  message.textContent = '';
  button.disabled = true;
  try {
    await request('/api/limits', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget)))
    });
    $('limit-amount').value = '';
    message.textContent = 'Category limit successfully saved!';
    await loadLimits();
  } catch (error) {
    message.textContent = error.message || 'Could not save limit.';
  } finally {
    button.disabled = false;
  }
});

const limitDialog = $('limit-delete-dialog');
const limitDeleteForm = $('limit-delete-form');
const limitDeleteConfirm = $('limit-delete-confirm');
let categoryToDelete = '';
function openLimitDelete(category) {
  categoryToDelete = category;
  limitDeleteForm.reset();
  $('limit-delete-category').textContent = categoryName(category);
  $('limit-delete-error').textContent = '';
  limitDialog.showModal();
}
$('limit-delete-cancel').addEventListener('click', () => limitDialog.close());
limitDialog.addEventListener('cancel', event => {
  if (limitDeleteConfirm.disabled) event.preventDefault();
});
limitDialog.addEventListener('close', () => {
  limitDeleteForm.reset();
  categoryToDelete = '';
});
limitDeleteForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (limitDeleteConfirm.disabled) return;
  const password = $('limit-delete-password');
  const cancel = $('limit-delete-cancel');
  const errorMessage = $('limit-delete-error');
  limitDeleteConfirm.disabled = cancel.disabled = true;
  errorMessage.textContent = '';
  try {
    await request('/api/limits/delete', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({category: categoryToDelete, password: password.value})
    });
    limitDialog.close();
    $('limits-message').textContent = 'Spending limit removed.';
    await loadLimits();
  } catch (error) {
    errorMessage.textContent = error.message || 'Could not remove spending limit.';
    password.select();
  } finally {
    limitDeleteConfirm.disabled = cancel.disabled = false;
  }
});

async function initialize() {
  try {
    const session = await request('/api/session');
    currentSession = session;
    $('account-role').textContent = session.role === 'parent' ? 'Parent' : readOnlyDemo ? 'Demo' : 'Child';
    $('report-scope').textContent = session.role === 'parent' || readOnlyDemo ? 'All family transactions' : 'Only your transactions';
    $('members-panel').hidden = session.role !== 'parent';
    $('admin-link').hidden = session.role !== 'parent' || !['localhost', '127.0.0.1'].includes(location.hostname);
    if (session.role === 'parent') await loadMembers();
    $('account-name').textContent = session.username;
    $('avatar').textContent = (session.username || '?').trim().charAt(0).toUpperCase();
    if (!readOnlyDemo) {
      $('password-settings').hidden = false;
      await telegramStatus();
    }
    categories = await request('/api/categories'); setCategories();
    
    // limit
    if (categories && categories.expense) {
      $('limit-category').replaceChildren(...categories.expense.map(name => new Option(categoryName(name), name)));
    }

    $('filter-category').append(...Object.values(categories).flat().map(name => new Option(categoryName(name), name)));
    await refresh();
    $('save').disabled = readOnlyDemo;
  } catch (_) {
    $('load-error').textContent = 'Cannot connect to the server. Start it and reload this page.';
    $('load-error').hidden = false;
  }
}
$('logout').addEventListener('click', async () => {
  $('logout').disabled = true;
  try {
    await request('/api/logout', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
    window.location.replace('/login');
  } catch (error) {
    $('load-error').textContent = 'Could not sign out. Check your connection and try again.';
    $('load-error').hidden = false; $('logout').disabled = false;
  }
});
$('password-change-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const settings = event.currentTarget;
  const payload = Object.fromEntries(new FormData(settings));
  const message = $('password-change-message');
  if (payload.password !== payload.password_repeat) {
    message.textContent = 'Passwords do not match. Please repeat the password.';
    message.className = 'error';
    return;
  }
  const button = $('change-password-button');
  button.disabled = true;
  message.textContent = '';
  try {
    await request('/api/password/change', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
    settings.reset();
    window.location.replace('/login#password-changed');
  } catch (error) {
    message.textContent = error.message;
    message.className = 'error';
    button.disabled = false;
  }
});

// Recheck the session when a browser restores a page from its back/forward cache.
window.addEventListener('pageshow', (event) => { if (event.persisted) window.location.reload(); });
initialize();

let telegramStatusVersion = 0;
async function telegramStatus() {
  const version = ++telegramStatusVersion;
  const state = await request('/api/telegram');
  if (version === telegramStatusVersion) renderTelegramStatus(state);
}
function renderTelegramStatus(state) {
  $('telegram-status').textContent = !state.enabled ? 'The bot has not been set up by the site owner yet.' : state.linked ? 'Telegram is linked. You will receive sign-in alerts and can recover your password.' : 'Link Telegram in advance to receive recovery codes.';
  $('telegram-form').hidden = !state.enabled || state.two_factor;
  $('telegram-unlink').hidden = !state.linked;
  $('telegram-unlink').disabled = state.two_factor;
  $('telegram-unlink-hint').hidden = !state.two_factor;
  if (state.two_factor) clearTelegramLink();
  $('two-factor-panel').hidden = !state.linked;
  $('two-factor-status').textContent = state.two_factor ? '2FA включена: при входе нужен код из Telegram.' : '2FA выключена. Можно включить по желанию.';
  if (!factorChallenge) {
    factorEnabled = !state.two_factor;
    $('two-factor-toggle').textContent = factorEnabled ? 'Включить 2FA' : 'Отключить 2FA';
  }
}
$('telegram-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  $('link-telegram').disabled = true;
  $('telegram-unlink-message').textContent = '';
  try {
    const data = await request('/api/telegram/link', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({password: $('link-password').value})});
    $('link-password').value = '';
    $('telegram-link').href = data.url;
    $('telegram-link').hidden = false;
    $('telegram-status').textContent = 'Open the link and press Start within 5 minutes. Do not share the link.';
  } catch (error) { $('telegram-status').textContent = error.message; }
  finally { $('link-telegram').disabled = false; }
});
function clearTelegramLink() {
  const link = $('telegram-link');
  link.hidden = true;
  link.removeAttribute('href');
}

const unlinkDialog = $('telegram-unlink-dialog');
const unlinkForm = $('telegram-unlink-form');
const unlinkConfirm = $('telegram-unlink-confirm');
const unlinkCancel = $('telegram-unlink-cancel');
const unlinkError = $('telegram-unlink-error');
$('telegram-unlink').addEventListener('click', () => {
  unlinkForm.reset();
  unlinkError.textContent = '';
  unlinkDialog.showModal();
});
unlinkCancel.addEventListener('click', () => unlinkDialog.close());
unlinkDialog.addEventListener('cancel', event => {
  if (unlinkConfirm.disabled) event.preventDefault();
});
unlinkDialog.addEventListener('close', () => unlinkForm.reset());
unlinkForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (unlinkConfirm.disabled) return;
  const password = $('telegram-unlink-password');
  unlinkConfirm.disabled = unlinkCancel.disabled = true;
  unlinkError.textContent = '';
  try {
    const state = await postJson('/api/telegram/unlink', {password: password.value});
    ++telegramStatusVersion;
    clearTelegramLink();
    $('link-password').value = '';
    resetFactorForm();
    $('two-factor-message').textContent = '';
    unlinkDialog.close();
    renderTelegramStatus(state);
    $('telegram-unlink-message').textContent = 'Telegram unlinked.';
  } catch (error) {
    unlinkError.textContent = error.message || 'Could not unlink Telegram.';
    password.select();
  } finally {
    unlinkConfirm.disabled = unlinkCancel.disabled = false;
  }
});
window.addEventListener('focus', () => {
  if (!readOnlyDemo) telegramStatus().catch(() => {});
});

function renderDonut(entries, total) {
  const box = $('donut'); box.replaceChildren();
  if (!entries.length) return;
  const NS = 'http://www.w3.org/2000/svg', R = 52, C = 2 * Math.PI * R;
  const mk = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
  const svg = mk('svg', {viewBox: '0 0 140 140', class: 'donut-svg', role: 'img', 'aria-label': 'Spending breakdown by category'});
  svg.append(mk('circle', {cx: 70, cy: 70, r: R, class: 'donut-bg'}));
  let offset = 0;
  for (const [name, amount] of entries) {
    const len = amount / total * C;
    svg.append(mk('circle', {cx: 70, cy: 70, r: R, class: 'donut-seg ' + (categoryMeta[name] || [0, 'c-other'])[1],
      'stroke-dasharray': `${Math.max(len - 2, 0.1)} ${C}`, 'stroke-dashoffset': -offset, transform: 'rotate(-90 70 70)'}));
    offset += len;
  }
  const label = mk('text', {x: 70, y: 66, 'text-anchor': 'middle', class: 'donut-label'}); label.textContent = 'Spent';
  const sum = mk('text', {x: 70, y: 84, 'text-anchor': 'middle', class: 'donut-total'}); sum.textContent = money(total);
  svg.append(label, sum); box.append(svg);
}

$('report-filters').addEventListener('submit', async event => {
  event.preventDefault();
  const params = new URLSearchParams();
  for (const [key, value] of new FormData(event.currentTarget)) if (value) params.set(key, value);
  const previous = appliedFilters; appliedFilters = params.toString();
  try { await refresh(); }
  catch (error) { $('filter-status').textContent = error.message; }
});
$('report-filters').addEventListener('reset', async () => {
  appliedFilters = '';
  try { await refresh(); }
  catch (error) { $('filter-status').textContent = error.message; }
});
$('two-factor-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = $('two-factor-toggle');
  if (button.disabled) return;
  button.disabled = true;
  try {
    if (!factorChallenge) {
      const data = await request('/api/2fa/request', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({enabled:factorEnabled, password:$('two-factor-password').value})});
      factorChallenge = data.challenge;
      $('two-factor-password').value = '';
      $('two-factor-password').required = false;
      $('two-factor-code-row').hidden = false;
      $('two-factor-code').required = true;
      $('two-factor-cancel').hidden = false;
      button.textContent = 'Подтвердить код';
      $('two-factor-message').textContent = 'Код отправлен в Telegram. Действует 5 минут. Для нового кода нажмите «Отмена» и повторите через минуту.';
      $('two-factor-code').focus();
    } else {
      await request('/api/2fa/confirm', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({enabled:factorEnabled, challenge:factorChallenge, code:$('two-factor-code').value})});
      resetFactorForm();
      $('two-factor-message').textContent = 'Настройка сохранена.';
      await telegramStatus();
    }
  } catch (error) { $('two-factor-message').textContent = error.message; }
  finally { button.disabled = false; }
});
function resetFactorForm() {
  factorChallenge = null;
  $('two-factor-form').reset();
  $('two-factor-password').required = true;
  $('two-factor-code').required = false;
  $('two-factor-code-row').hidden = true;
  $('two-factor-cancel').hidden = true;
}
$('two-factor-cancel').addEventListener('click', () => {
  resetFactorForm(); $('two-factor-message').textContent = '';
  telegramStatus().catch(error => { $('two-factor-message').textContent = error.message; });
});

let comparison = null;
let compareVersion = 0;
function monthValue(day) {
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}`;
}
function monthLabel(value) {
  return new Intl.DateTimeFormat(window.BudgetUI.locale(), {month: 'long', year: 'numeric'})
    .format(new Date(value + '-01T12:00:00'));
}
$('compare-a').value = monthValue(new Date(today.getFullYear(), today.getMonth() - 1, 1));
$('compare-b').value = monthValue(today);
function renderComparison() {
  if (!comparison) return;
  const data = comparison;

  $('compare-label-a').textContent = monthLabel(data.month_a);
  $('compare-label-b').textContent = monthLabel(data.month_b);
  $('compare-total-a').textContent = money(data.expense_a_minor);
  $('compare-total-b').textContent = money(data.expense_b_minor);
  $('compare-difference').textContent = (data.difference_minor > 0 ? '+' : '') + money(data.difference_minor);
  $('compare-percent').textContent = data.change_percent === null ? window.BudgetUI.t('N/A · first month has no expenses') :
    (data.change_percent > 0 ? '+' : '') + new Intl.NumberFormat(window.BudgetUI.locale(), {maximumFractionDigits:2}).format(data.change_percent) + '%';
  $('compare-message').textContent = window.BudgetUI.t(data.difference_minor > 0 ? 'Expenses increased' : data.difference_minor < 0 ? 'Expenses decreased' : 'Expenses are unchanged');
  renderTable('compare-category-rows', data.categories, row => [categoryName(row.category), money(row.expense_a_minor), money(row.expense_b_minor), money(row.difference_minor)]);
  $('compare-category-wrap').hidden = false;
  $('compare-results').hidden = false;
}
function clearComparison(message = '') {
  comparison = null;
  $('compare-results').hidden = true;
  $('compare-category-wrap').hidden = true;
  $('compare-message').textContent = message;
}
async function fetchComparison(a, b) {
  const version = ++compareVersion;
  if (a && a === b) {
    clearComparison('Choose two different months.');
    $('compare-button').disabled = true;
    return;
  }
  $('compare-button').disabled = true;
  try {
    const data = await request('/api/compare?' + new URLSearchParams({month_a:a, month_b:b}));
    if (version !== compareVersion) return;
    comparison = data; renderComparison();
  } catch (error) {
    if (version !== compareVersion) return;
    clearComparison(error.message);
  } finally { if (version === compareVersion) $('compare-button').disabled = false; }
}
$('compare-form').addEventListener('change', () => {
  ++compareVersion;
  const a = $('compare-a').value;
  const sameMonth = Boolean(a && a === $('compare-b').value);
  $('compare-button').disabled = sameMonth;
  clearComparison(sameMonth ? 'Choose two different months.' : '');
});
$('compare-form').addEventListener('submit', event => {
  event.preventDefault(); fetchComparison($('compare-a').value, $('compare-b').value);
});
window.addEventListener('budget-language', () => {
  renderComparison();
  if (currentSession?.role === 'parent') loadMembers().catch(() => {});
  // Refresh formatted money and dynamic report labels; do not reset user inputs.
  if (categories) refresh().catch(() => {});
});

function canEdit(row) {
  return !readOnlyDemo && currentSession && (currentSession.role === 'parent' || row.owner === currentSession.username);
}
function renderTable(id, rows, cells) {
  $(id).replaceChildren(...rows.map(row => {
    const tr = document.createElement('tr');
    for (const value of cells(row)) {
      const td = document.createElement('td');
      if (value instanceof Node) td.append(value); else td.textContent = String(value);
      tr.append(td);
    }
    return tr;
  }));
}
function literal(value) {
  const span = element('span', value || '—'); span.translate = false; return span;
}
function renderDetailedReport(data) {
  const details = data.details;
  $('report-average').textContent = money(details.average_expense_minor);
  $('report-largest').textContent = money(details.largest_expense_minor);
  $('report-expense-count').textContent = details.expense_count;
  $('report-empty').hidden = data.transactions.length !== 0;
  renderTable('report-categories', details.categories, row => [row.kind === 'income' ? 'Income' : 'Expense', categoryName(row.category), row.count, money(row.total_minor)]);
  renderTable('report-months', details.months, row => [row.month, money(row.income_minor), money(row.expense_minor), money(row.balance_minor), row.count]);
  renderTable('report-members', details.members, row => [literal(row.owner), money(row.income_minor), money(row.expense_minor), money(row.balance_minor), row.count]);
  renderTable('report-transactions', data.transactions, row => {
    const actions = element('div', '', 'transaction-actions');
    actions.append(element('span', row.version > 1 ? 'Edited' : 'New', 'version-badge'));
    const history = element('button', 'History', 'history-button'); history.type = 'button';
    history.addEventListener('click', () => showHistory(row)); actions.append(history);
    if (canEdit(row)) {
      const edit = element('button', 'Edit', 'edit-button'); edit.type = 'button';
      edit.addEventListener('click', () => startEdit(row)); actions.append(edit);
    }
    return [row.date, literal(row.owner), row.kind === 'income' ? 'Income' : 'Expense', categoryName(row.category), money(row.amount_minor), literal(row.category_description), literal(row.note), actions];
  });
}
function startEdit(row) {
  if (!canEdit(row) || $('save').disabled) return;
  editingId = row.id;
  form.elements.kind.value = row.kind; setCategories();
  $('category').value = row.category; updateOtherDescription();
  $('amount').value = (row.amount_minor / 100).toFixed(2);
  $('date').value = row.date; $('note').value = row.note;
  $('category-description').value = row.category_description || '';
  $('entry-limit-warning').textContent = '';
  $('entry-heading').textContent = 'Edit transaction';
  $('save').textContent = 'Save changes'; $('cancel-edit').hidden = false;
  $('form-message').textContent = '';
  form.scrollIntoView({behavior: 'smooth', block: 'center'}); $('amount').focus();
}
function resetEntry() {
  editingId = null; form.reset(); setCategories();
  $('date').value = monthValue(today) + '-' + String(today.getDate()).padStart(2, '0');
  $('entry-heading').textContent = 'New transaction'; $('save').textContent = 'Save transaction';
  $('cancel-edit').hidden = true; $('cancel-edit').disabled = false;
}
$('cancel-edit').addEventListener('click', () => { resetEntry(); $('form-message').textContent = ''; });
async function loadMembers() {
  const members = await request('/api/members');
  $('members-list').replaceChildren(...members.map(member => {
    const row = element('div', '', 'member-row');
    const name = literal(member.username);
    const select = document.createElement('select');
    select.setAttribute('aria-label', window.BudgetUI.t('Role') + ': ' + member.username);
    select.add(new Option('Parent', 'parent'));
    select.add(new Option('Child', 'child'));
    select.value = member.role;
    select.disabled = member.protected || member.username === currentSession.username;
    select.addEventListener('change', async () => {
      select.disabled = true;
      try {
        await request('/api/members/role', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({username:member.username, role:select.value})});
        $('members-message').textContent = 'Role saved'; await loadMembers();
      } catch (error) {
        select.value = member.role; select.disabled = false; $('members-message').textContent = error.message;
      }
    });
    row.append(name, select); return row;
  }));
}

if (!readOnlyDemo) {
  const byId = id => document.getElementById(id);
  const file = byId('kaspi-file');
  const preview = byId('kaspi-preview');
  const confirm = byId('kaspi-confirm');
  const status = byId('kaspi-status');
  const tbody = byId('kaspi-rows');
  let pdf = null;
  const post = (action, payload) => request('/api/kaspi/' + action, {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
  });
  function clearPreview() {
    pdf = null;
    tbody.replaceChildren();
    confirm.hidden = true;
    byId('kaspi-table').hidden = true;
  }
  function busy(value) {
    file.disabled = preview.disabled = confirm.disabled = value;
  }
  function showRow(row, index) {
    const tr = tbody.insertRow();
    const check = document.createElement('input');
    check.type = 'checkbox'; check.checked = true;
    check.setAttribute('aria-label', 'Выбрать операцию ' + (index + 1));
    tr.insertCell().append(check);
    for (const value of [row.date, (row.kind === 'income' ? '+' : '−') + row.amount + ' ₸', row.note]) {
      tr.insertCell().textContent = value;
    }
    const select = document.createElement('select');
    select.setAttribute('aria-label', 'Категория операции ' + (index + 1));
    for (const category of categories[row.kind]) select.add(new Option(categoryName(category), category));
    select.value = row.kind === 'income' ? 'Басқа кіріс' : 'Басқа шығыс';
    tr.insertCell().append(select);
  }
  byId('kaspi-panel').hidden = false;
  file.addEventListener('change', () => { clearPreview(); status.textContent = ''; });
  preview.addEventListener('click', async () => {
    clearPreview();
    if (!file.files[0] || file.files[0].size > 2000000) {
      status.textContent = 'Выбери PDF до 2 МБ.'; return;
    }
    busy(true);
    status.textContent = 'Читаю выписку…';
    try {
      const selectedFile = file.files[0];
      const encoded = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(',')[1]);
        reader.onerror = reject;
        reader.readAsDataURL(selectedFile);
      });
      if (!categories) throw new Error('Категории ещё загружаются. Попробуй снова.');
      const data = await post('preview', {pdf: encoded});
      data.rows.forEach(showRow);
      pdf = encoded;
      byId('kaspi-table').hidden = confirm.hidden = false;
      status.textContent = 'Распознано: ' + data.rows.length + '. Нераспознанных строк с датой: ' + data.skipped + '. Сверь операции с выпиской.';
    } catch (error) { clearPreview(); status.textContent = error.message || 'Не удалось прочитать файл.'; }
    finally { busy(false); }
  });
  confirm.addEventListener('click', async () => {
    if (!pdf) return;
    const selection = Object.fromEntries(Array.from(tbody.rows).flatMap((tr, index) =>
      tr.querySelector('input').checked ? [[index, tr.querySelector('select').value]] : []));
    if (!Object.keys(selection).length) { status.textContent = 'Выбери хотя бы одну операцию.'; return; }
    busy(true);
    try {
      const data = await post('import', {pdf, selection});
      status.textContent = 'Сохранено: ' + data.added + '. Уже импортировано: ' + data.duplicates + '.';
      clearPreview();
      file.value = '';
      try { await refresh(); } catch (_) { status.textContent += ' Обнови страницу, чтобы увидеть операции.'; }
    } catch (error) { status.textContent = error.message; }
    finally { busy(false); }
  });
}
