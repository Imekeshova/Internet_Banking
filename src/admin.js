/* Administrator tab: bank summary, users and all transfers. The server checks the role on every request. */
// admin-catalog:start
Object.assign(I18N.en, {
  admTitle: 'Admin panel', admSubtitle: 'All customers and transfers of the demo bank. View only.', admRefresh: 'Refresh the admin panel',
  admUsersCount: 'Users', admTransfersCount: 'Transfers', admTodayAmount: 'Completed today', admSuspiciousCount: 'Suspicious transfers',
  admScheduledMeta: 'Scheduled: {count}', admTodayMeta: 'Transfers today: {count}',
  admUsersTitle: 'Users', admTransfersTitle: 'All transfers', admName: 'Name', admContacts: 'Contacts', admCards: 'Accounts and cards',
  admRegistered: 'Registered', admRoleAdmin: 'Administrator', admNoPhone: 'No phone',
  admSearch: 'Name, account, description or reference', admSearchLabel: 'Search all transfers', admStatusLabel: 'Filter by status',
  admFlaggedOnly: 'Suspicious only', admDate: 'Date', admFrom: 'From', admTo: 'To', admAmount: 'Amount', admStatus: 'Status',
  admDescription: 'Description', admRisk: 'Risk {score}/100', admDue: 'Due: {date}',
  admShown: 'Shown: {from}–{to} of {total}', admPrevious: 'Previous', admNext: 'Next',
  admLoading: 'Loading…', admNoTransfers: 'No transfers match the filter.', admError: 'Could not load the admin panel. Try again.',
  admDenied: 'Administrator access is required.'
});
Object.assign(I18N.ru, {
  admTitle: 'Админ-панель', admSubtitle: 'Все клиенты и переводы демо-банка. Только просмотр.', admRefresh: 'Обновить админ-панель',
  admUsersCount: 'Пользователи', admTransfersCount: 'Переводы', admTodayAmount: 'Выполнено сегодня', admSuspiciousCount: 'Подозрительные переводы',
  admScheduledMeta: 'Запланировано: {count}', admTodayMeta: 'Переводов сегодня: {count}',
  admUsersTitle: 'Пользователи', admTransfersTitle: 'Все переводы', admName: 'Имя', admContacts: 'Контакты', admCards: 'Счета и карты',
  admRegistered: 'Регистрация', admRoleAdmin: 'Администратор', admNoPhone: 'Нет телефона',
  admSearch: 'Имя, счёт, описание или номер перевода', admSearchLabel: 'Поиск по всем переводам', admStatusLabel: 'Фильтр по статусу',
  admFlaggedOnly: 'Только подозрительные', admDate: 'Дата', admFrom: 'Отправитель', admTo: 'Получатель', admAmount: 'Сумма', admStatus: 'Статус',
  admDescription: 'Описание', admRisk: 'Риск {score}/100', admDue: 'Дата исполнения: {date}',
  admShown: 'Показано: {from}–{to} из {total}', admPrevious: 'Назад', admNext: 'Вперёд',
  admLoading: 'Загрузка…', admNoTransfers: 'Нет переводов по этому фильтру.', admError: 'Не удалось загрузить админ-панель. Попробуйте ещё раз.',
  admDenied: 'Нужны права администратора.'
});
Object.assign(I18N.kk, {
  admTitle: 'Әкімші панелі', admSubtitle: 'Демо-банктің барлық клиенттері мен аударымдары. Тек қарау.', admRefresh: 'Әкімші панелін жаңарту',
  admUsersCount: 'Пайдаланушылар', admTransfersCount: 'Аударымдар', admTodayAmount: 'Бүгін орындалды', admSuspiciousCount: 'Күдікті аударымдар',
  admScheduledMeta: 'Жоспарланған: {count}', admTodayMeta: 'Бүгінгі аударымдар: {count}',
  admUsersTitle: 'Пайдаланушылар', admTransfersTitle: 'Барлық аударымдар', admName: 'Аты', admContacts: 'Байланыс', admCards: 'Шоттар мен карталар',
  admRegistered: 'Тіркелген күні', admRoleAdmin: 'Әкімші', admNoPhone: 'Телефон жоқ',
  admSearch: 'Аты, шот, сипаттама немесе аударым нөмірі', admSearchLabel: 'Барлық аударымдардан іздеу', admStatusLabel: 'Күйі бойынша сүзу',
  admFlaggedOnly: 'Тек күдіктілері', admDate: 'Күні', admFrom: 'Жіберуші', admTo: 'Алушы', admAmount: 'Сома', admStatus: 'Күйі',
  admDescription: 'Сипаттама', admRisk: 'Тәуекел {score}/100', admDue: 'Орындалу күні: {date}',
  admShown: 'Көрсетілген: {from}–{to}, барлығы {total}', admPrevious: 'Артқа', admNext: 'Алға',
  admLoading: 'Жүктелуде…', admNoTransfers: 'Бұл сүзгі бойынша аударым жоқ.', admError: 'Әкімші панелін жүктеу мүмкін болмады. Қайталап көріңіз.',
  admDenied: 'Әкімші құқығы қажет.'
});
// admin-catalog:end

(() => {
  const view = document.getElementById('adminPanel');
  const $a = id => document.getElementById(id);
  const STATUSES = ['Pending', 'Completed', 'Failed', 'Scheduled', 'Cancelled'];
  let summary = null, users = null, page = null, error = null, offset = 0;
  let generation = 0, pageRequest = 0, searchTimer = null;

  view.innerHTML = `<div class="adm-heading"><div><h2 id="admTitle"></h2><p id="admSubtitle"></p></div>
      <button type="button" class="stat-refresh" id="admRefresh">↻</button></div>
    <div class="notice" id="admNotice" role="status" aria-live="polite"></div>
    <div class="adm-summary" id="admSummary"></div>
    <section class="card adm-section" aria-labelledby="admTransfersTitle"><div class="sectionhead"><h3 id="admTransfersTitle"></h3><span id="admShown" aria-live="polite"></span></div>
      <div class="adm-filters"><input id="admSearch" type="search" maxlength="100"><select id="admStatus"></select>
        <label class="adm-check"><input id="admFlagged" type="checkbox"><span id="admFlaggedLabel"></span></label></div>
      <div class="adm-scroll" id="admTransfers"></div>
      <div class="adm-pages"><button type="button" class="rowaction" id="admPrevious"></button><button type="button" class="rowaction" id="admNext"></button></div>
    </section>
    <section class="card adm-section" aria-labelledby="admUsersTitle"><div class="sectionhead"><h3 id="admUsersTitle"></h3></div><div class="adm-scroll" id="admUsers"></div></section>`;

  const allowed = () => currentUser?.role === 'admin';
  const visible = () => allowed() && !view.classList.contains('hidden');
  const row = cells => `<tr>${cells.map(cell => `<td>${cell}</td>`).join('')}</tr>`;
  const table = (heads, rows) => `<table class="table"><thead><tr>${heads.map(key => `<th scope="col">${esc(t(key))}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table>`;
  const sub = text => text ? `<div class="sub">${esc(text)}</div>` : '';
  const empty = key => `<div class="empty">${esc(t(key))}</div>`;

  function renderSummary() {
    const cards = [
      ['admUsersCount', summary?.users, ''],
      ['admTransfersCount', summary?.transfers, summary && t('admScheduledMeta', {count: summary.scheduled})],
      ['admTodayAmount', summary && money(summary.todayAmount), summary && t('admTodayMeta', {count: summary.todayCount})],
      ['admSuspiciousCount', summary?.suspicious, ''],
    ];
    $a('admSummary').innerHTML = cards.map(([key, value, meta]) => `<article class="card adm-total"><div class="stat-label">${esc(t(key))}</div><div class="adm-value">${esc(value ?? '—')}</div>${sub(meta)}</article>`).join('');
  }

  function renderTransfers() {
    const total = page?.total ?? 0, last = Math.min(offset + (page?.pageSize ?? 0), total);
    $a('admShown').textContent = page && total ? t('admShown', {from: offset + 1, to: last, total}) : '';
    $a('admPrevious').disabled = !page || offset === 0;
    $a('admNext').disabled = !page || last >= total;
    if (!page) { $a('admTransfers').innerHTML = empty(error ? 'admError' : 'admLoading'); return; }
    if (!total) { $a('admTransfers').innerHTML = empty('admNoTransfers'); return; }
    $a('admTransfers').innerHTML = table(['admDate', 'admFrom', 'admTo', 'admDescription', 'admAmount', 'admStatus'], page.transfers.map(item => row([
      `${esc(date(item.createdAt))}${sub(item.scheduledFor && t('admDue', {date: date(item.scheduledFor)}))}`,
      `<span class="person">${esc(item.from)}</span>${sub(item.fromNumber)}`,
      `<span class="person">${esc(item.to)}</span>${sub(item.toNumber)}`,
      `${esc(item.description)}<div class="sub adm-reference">${esc(item.requestId)}</div>`,
      `<span class="money">${esc(money(item.amount))}</span>`,
      `<span class="pill ${STATUSES.includes(item.status) ? item.status : ''}">${esc(statusText(item.status))}</span>${sub(item.failureReason && systemText(item.failureReason))}`
        + (item.riskScore ? `<div class="adm-risk"><strong>${esc(t('admRisk', {score: item.riskScore}))}</strong>${item.riskReasons.map(reason => `<div>${esc(riskReason(reason))}</div>`).join('')}</div>` : ''),
    ])));
  }

  function renderUsers() {
    if (!users) { $a('admUsers').innerHTML = empty(error ? 'admError' : 'admLoading'); return; }
    $a('admUsers').innerHTML = table(['admName', 'admContacts', 'admCards', 'admRegistered'], users.map(user => row([
      `<span class="person">${esc(user.name)}</span>${sub(user.role === 'admin' && t('admRoleAdmin'))}`,
      `${esc(user.email)}${sub(user.phone || t('admNoPhone'))}`,
      user.accounts.map(account => `<div class="adm-account">${esc(account.cardMasked)}${sub(`${accountLabel(account.label)} · ${account.number}`)}</div>`).join(''),
      esc(date(user.createdAt)),
    ])));
  }

  function render() {
    for (const [id, key] of Object.entries({admTitle: 'admTitle', admSubtitle: 'admSubtitle', admTransfersTitle: 'admTransfersTitle',
      admUsersTitle: 'admUsersTitle', admFlaggedLabel: 'admFlaggedOnly', admPrevious: 'admPrevious', admNext: 'admNext'})) $a(id).textContent = t(key);
    $a('admRefresh').setAttribute('aria-label', t('admRefresh')); $a('admRefresh').title = t('admRefresh');
    $a('admSearch').placeholder = t('admSearch'); $a('admSearch').setAttribute('aria-label', t('admSearchLabel'));
    const status = $a('admStatus').value;
    $a('admStatus').innerHTML = `<option value="">${esc(t('allStatuses'))}</option>` + STATUSES.map(value => `<option value="${value}">${esc(statusText(value))}</option>`).join('');
    $a('admStatus').value = status; $a('admStatus').setAttribute('aria-label', t('admStatusLabel'));
    $a('admNotice').className = error ? 'notice show error' : 'notice';
    $a('admNotice').textContent = error ? t(error === 'Administrator access is required' ? 'admDenied' : 'admError') : '';
    renderSummary(); renderTransfers(); renderUsers();
  }

  async function loadPage() {
    const requestGeneration = generation, request = ++pageRequest;
    const query = new URLSearchParams({status: $a('admStatus').value, q: $a('admSearch').value.trim(), offset: String(offset), flagged: $a('admFlagged').checked ? '1' : ''});
    const result = await api('/api/admin/transfers?' + query);
    // A slower answer for an older filter must not replace a newer one.
    if (requestGeneration !== generation || request !== pageRequest) return;
    page = result;
    if (offset && offset >= page.total) { offset = 0; await loadPage(); }
  }
  async function attempt(task) {
    if (!visible()) return;
    const requestGeneration = generation;
    try { await task(); if (requestGeneration === generation) error = null; }
    catch (problem) { if (requestGeneration !== generation || problem.name === 'AbortError') return; error = problem.message; }
    if (requestGeneration === generation) render();
  }
  const loadAll = () => attempt(async () => {
    const requestGeneration = generation;
    const [nextSummary, nextUsers] = await Promise.all([api('/api/admin/summary'), api('/api/admin/users'), loadPage()]);
    if (requestGeneration === generation) { summary = nextSummary; users = nextUsers; }
  });
  function filterChanged() { clearTimeout(searchTimer); offset = 0; attempt(loadPage); }
  function turn(step) { offset = Math.max(0, offset + step * (page?.pageSize ?? 0)); attempt(loadPage); }
  function reset() {
    generation++; clearTimeout(searchTimer); summary = users = page = error = null; offset = 0;
    $a('admSearch').value = ''; $a('admStatus').value = ''; $a('admFlagged').checked = false; render();
  }

  $a('admRefresh').onclick = loadAll;
  $a('admSearch').addEventListener('input', () => { clearTimeout(searchTimer); searchTimer = setTimeout(filterChanged, 300); });
  $a('admStatus').addEventListener('change', filterChanged);
  $a('admFlagged').addEventListener('change', filterChanged);
  $a('admPrevious').onclick = () => turn(-1);
  $a('admNext').onclick = () => turn(1);
  document.addEventListener('languagechange', render);
  document.addEventListener('bankviewchange', () => { if (visible()) loadAll(); });
  document.addEventListener('banksessionchange', reset);
  render();
})();
