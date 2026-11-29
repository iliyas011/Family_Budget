'use strict';

(() => {
  if (readOnlyDemo) return;
  const createForm = $('family-create-form');
  const limitForm = $('family-limit-form');
  const month = $('family-month');
  const message = $('family-message');
  let revision = 0;

  function showMessage(text) {
    message.textContent = text;
  }

  function updateFields() {
    const kind = createForm.elements.kind.value;
    for (const [field, visible] of Object.entries({
      category: kind !== 'quest', keyword: kind !== 'quest',
      percent: kind === 'reduce', target: kind === 'quest',
    })) {
      $('family-' + field + '-field').hidden = !visible;
      createForm.elements[field].disabled = !visible;
      createForm.elements[field].required = visible && field !== 'keyword';
    }
  }

  function contributionForm(challenge) {
    const form = element('form', '', 'family-inline');
    const label = element('label', 'Ваш взнос, ₸');
    const input = document.createElement('input');
    input.required = true;
    input.inputMode = 'decimal';
    input.maxLength = 13;
    const button = element('button', 'Внести вклад');
    button.type = 'submit';
    label.append(input);
    form.append(label, button);
    form.addEventListener('submit', event => {
      event.preventDefault();
      submit(form, '/api/family-play/contribute', {id: challenge.id, amount: input.value}, 'Вклад записан.');
    });
    return form;
  }

  function renderChallenge(challenge) {
    const card = element('article', '', 'family-card');
    const status = challenge.met && (challenge.kind === 'quest' || challenge.phase === 'ended') ? 'Выполнен'
      : challenge.phase === 'upcoming' ? 'Скоро начнётся'
      : challenge.phase === 'active' ? 'Идёт'
      : challenge.met === null ? 'Нет данных за прошлый период' : 'Цель не достигнута';
    const title = element('h3', challenge.name);
    title.translate = false;
    card.append(title, element('p', `${status} · ${challenge.start_date} — ${challenge.last_date}`, 'muted'));
    if (challenge.kind === 'quest') {
      const progress = document.createElement('progress');
      progress.max = challenge.target;
      progress.value = challenge.progress_minor;
      progress.setAttribute('aria-label', 'Прогресс общих накоплений');
      card.append(element('p', `${money(challenge.progress_minor)} из ${money(challenge.target)}`), progress);
      const participants = element('ul', '', 'family-participants');
      for (const member of challenge.members) {
        const item = element('li', member.contributed ? '✓ ' : '○ ');
        item.append(literal(member.name));
        participants.append(item);
      }
      card.append(participants);
      if (challenge.members.some(member => !member.contributed)) {
        card.append(element('p', 'Прогресс появится после взноса каждого участника.', 'hint'));
      }
      if (challenge.can_contribute) card.append(contributionForm(challenge));
    } else {
      const category = categoryName(challenge.category);
      const keyword = challenge.keyword ? ` · «${challenge.keyword}»` : '';
      const rule = challenge.kind === 'avoid' ? 'Без трат' : `Снижение на ${challenge.target}%`;
      card.append(element('p', `${rule} · ${category}${keyword}`),
        element('p', `Расходы за челлендж: ${money(challenge.spent_minor)}`));
      if (challenge.kind === 'reduce') {
        const baseline = challenge.baseline_minor ? money(challenge.baseline_minor) : 'нет расходов';
        card.append(element('p', 'Прошлый период: ' + baseline, 'hint'));
      }
    }
    return card;
  }

  async function load() {
    const version = ++revision;
    try {
      const suffix = month.value ? '?' + new URLSearchParams({month: month.value}) : '';
      const data = await request('/api/family-play' + suffix);
      if (version !== revision) return;
      $('family-play').hidden = false;
      month.value = data.month;
      month.max = data.current_month;
      $('family-xp').textContent = `${data.rank} · Уровень ${data.level} · ${data.xp} XP`;
      $('family-level-progress').value = data.xp % 200;
      limitForm.hidden = data.personal_limit_minor !== null;
      $('family-current-limit').hidden = !limitForm.hidden;
      if (limitForm.hidden) $('family-current-limit').textContent = 'Ваш лимит: ' + money(data.personal_limit_minor);
      const format = new Intl.NumberFormat(window.BudgetUI.locale(), {style: 'percent', maximumFractionDigits: 2});
      renderTable('family-ranking', data.leaderboard, row => [literal(row.name), format.format(row.percent / 100)]);
      $('family-no-ranking').hidden = data.leaderboard.length !== 0;
      $('family-create').hidden = currentSession?.role !== 'parent';
      createForm.elements.start_date.min = data.today;
      if (!createForm.elements.start_date.value) createForm.elements.start_date.value = data.today;
      const select = createForm.elements.category;
      const selected = select.value;
      select.replaceChildren(...(categories?.expense || []).map(name => new Option(categoryName(name), name)));
      if (selected) select.value = selected;
      const cards = data.challenges.map(renderChallenge);
      $('family-challenges').replaceChildren(...(cards.length ? cards : [element('p', 'Челленджей пока нет.', 'muted')]));
    } catch (error) {
      if (version !== revision) return;
      $('family-play').hidden = false;
      showMessage(error.message);
    }
  }

  async function submit(form, path, payload, confirmation) {
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await postJson(path, payload);
      form.reset();
      updateFields();
      showMessage(confirmation);
      await load();
    } catch (error) {
      showMessage(error.message);
    } finally {
      button.disabled = false;
    }
  }

  limitForm.addEventListener('submit', event => {
    event.preventDefault();
    submit(limitForm, '/api/family-play/limit', {limit: limitForm.elements.limit.value}, 'Личный лимит установлен.');
  });
  month.addEventListener('change', () => { showMessage(''); load(); });
  createForm.elements.kind.addEventListener('change', updateFields);
  createForm.elements.period.addEventListener('change', () => {
    const day = createForm.elements.start_date;
    const today = day.min;
    if (createForm.elements.period.value === 'month' && today) {
      const [year, number] = today.split('-').map(Number);
      day.value = today.endsWith('-01') ? today : new Date(Date.UTC(year, number, 1)).toISOString().slice(0, 10);
    }
  });
  createForm.addEventListener('submit', event => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(createForm));
    if ('percent' in payload) payload.percent = Number(payload.percent);
    submit(createForm, '/api/family-play/challenges', payload, 'Челлендж создан.');
  });
  updateFields();
  window.FamilyPlay = {load};
})();
