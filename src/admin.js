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
Object.assign(I18N.en, {
  admActions: 'Actions', admNewUser: '+ New customer', admFormCreate: 'New customer', admFormEdit: 'Edit {name}',
  admFieldName: 'Full name', admFieldEmail: 'Email', admFieldPhone: 'Phone (optional)', admFieldRole: 'Role',
  admFieldPassword: 'Temporary password', admPasswordHint: 'At least 12 characters. Give it to the customer privately; they can change it later.',
  admEmailFixed: 'The email cannot be changed here.', admOwnRole: 'You cannot remove your own administrator role.',
  admRoleCustomer: 'Customer', admCreate: 'Create', admSave: 'Save changes', admCancel: 'Cancel', admSaving: 'Saving…',
  admEdit: 'Edit', admBlock: 'Block', admUnblock: 'Unblock', admDelete: 'Delete', admBlockedPill: 'Blocked', admYou: 'You',
  admOnlyBlock: 'Has money or history: can only be blocked',
  admConfirmBlock: 'Block {name}? They are signed out at once and their scheduled transfers are cancelled. Their money and history stay.',
  admConfirmUnblock: 'Unblock {name}? They will be able to sign in again.',
  admConfirmDelete: 'Delete {name} for good? This cannot be undone.', admConfirmYes: 'Yes, continue', admKeep: 'Keep as it is',
  admCreated: '{name} was created with an empty account and a new card.', admUpdated: 'Changes to {name} were saved.',
  admBlockedNotice: '{name} was blocked.', admUnblockedNotice: '{name} was unblocked.', admDeletedNotice: '{name} was deleted.',
  admBlockedMeta: 'Blocked: {count}',
  admErrSelf: 'You cannot block, delete or remove the role of your own account.',
  admErrHistory: 'This user has money, transfers or deposits, so they can only be blocked.',
  admErrNotFound: 'This user no longer exists.', admErrAlreadyBlocked: 'This user is already blocked.',
  admErrNotBlocked: 'This user is not blocked.', admErrRole: 'Choose a valid role.'
});
Object.assign(I18N.ru, {
  admActions: 'Действия', admNewUser: '+ Новый клиент', admFormCreate: 'Новый клиент', admFormEdit: 'Изменить: {name}',
  admFieldName: 'Имя и фамилия', admFieldEmail: 'Почта', admFieldPhone: 'Телефон (необязательно)', admFieldRole: 'Роль',
  admFieldPassword: 'Временный пароль', admPasswordHint: 'Не меньше 12 символов. Передайте его клиенту лично; потом он сможет его сменить.',
  admEmailFixed: 'Почту здесь изменить нельзя.', admOwnRole: 'Нельзя снять роль администратора с самого себя.',
  admRoleCustomer: 'Клиент', admCreate: 'Создать', admSave: 'Сохранить', admCancel: 'Отмена', admSaving: 'Сохраняем…',
  admEdit: 'Изменить', admBlock: 'Заблокировать', admUnblock: 'Разблокировать', admDelete: 'Удалить', admBlockedPill: 'Заблокирован', admYou: 'Вы',
  admOnlyBlock: 'Есть деньги или история: можно только заблокировать',
  admConfirmBlock: 'Заблокировать {name}? Сессии сразу завершатся, а запланированные переводы будут отменены. Деньги и история сохранятся.',
  admConfirmUnblock: 'Разблокировать {name}? Пользователь снова сможет войти.',
  admConfirmDelete: 'Удалить {name} навсегда? Это нельзя отменить.', admConfirmYes: 'Да, продолжить', admKeep: 'Оставить как есть',
  admCreated: 'Пользователь {name} создан с пустым счётом и новой картой.', admUpdated: 'Изменения для {name} сохранены.',
  admBlockedNotice: 'Пользователь {name} заблокирован.', admUnblockedNotice: 'Пользователь {name} разблокирован.', admDeletedNotice: 'Пользователь {name} удалён.',
  admBlockedMeta: 'Заблокировано: {count}',
  admErrSelf: 'Нельзя заблокировать, удалить или снять роль со своего аккаунта.',
  admErrHistory: 'У пользователя есть деньги, переводы или депозиты, поэтому его можно только заблокировать.',
  admErrNotFound: 'Этого пользователя больше нет.', admErrAlreadyBlocked: 'Пользователь уже заблокирован.',
  admErrNotBlocked: 'Пользователь не заблокирован.', admErrRole: 'Выберите правильную роль.'
});
Object.assign(I18N.kk, {
  admActions: 'Әрекеттер', admNewUser: '+ Жаңа клиент', admFormCreate: 'Жаңа клиент', admFormEdit: 'Өзгерту: {name}',
  admFieldName: 'Аты-жөні', admFieldEmail: 'Пошта', admFieldPhone: 'Телефон (міндетті емес)', admFieldRole: 'Рөлі',
  admFieldPassword: 'Уақытша құпиясөз', admPasswordHint: 'Кемінде 12 таңба. Оны клиентке жеке беріңіз; кейін ол өзі өзгерте алады.',
  admEmailFixed: 'Поштаны мұнда өзгертуге болмайды.', admOwnRole: 'Өзіңізден әкімші рөлін алып тастауға болмайды.',
  admRoleCustomer: 'Клиент', admCreate: 'Құру', admSave: 'Сақтау', admCancel: 'Болдырмау', admSaving: 'Сақталуда…',
  admEdit: 'Өзгерту', admBlock: 'Бұғаттау', admUnblock: 'Бұғаттан шығару', admDelete: 'Жою', admBlockedPill: 'Бұғатталған', admYou: 'Сіз',
  admOnlyBlock: 'Ақшасы немесе тарихы бар: тек бұғаттауға болады',
  admConfirmBlock: '{name} бұғатталсын ба? Сессиялар бірден аяқталады, жоспарланған аударымдар болдырылмайды. Ақша мен тарих сақталады.',
  admConfirmUnblock: '{name} бұғаттан шығарылсын ба? Пайдаланушы қайта кіре алады.',
  admConfirmDelete: '{name} біржола жойылсын ба? Мұны қайтару мүмкін емес.', admConfirmYes: 'Иә, жалғастыру', admKeep: 'Өзгеріссіз қалдыру',
  admCreated: '{name} бос шотпен және жаңа картамен құрылды.', admUpdated: '{name} үшін өзгерістер сақталды.',
  admBlockedNotice: '{name} бұғатталды.', admUnblockedNotice: '{name} бұғаттан шығарылды.', admDeletedNotice: '{name} жойылды.',
  admBlockedMeta: 'Бұғатталған: {count}',
  admErrSelf: 'Өз тіркелгіңізді бұғаттауға, жоюға немесе рөлін алуға болмайды.',
  admErrHistory: 'Пайдаланушының ақшасы, аударымдары немесе депозиттері бар, сондықтан оны тек бұғаттауға болады.',
  admErrNotFound: 'Бұл пайдаланушы енді жоқ.', admErrAlreadyBlocked: 'Пайдаланушы бұғатталған.',
  admErrNotBlocked: 'Пайдаланушы бұғатталмаған.', admErrRole: 'Дұрыс рөлді таңдаңыз.'
});
Object.assign(I18N.en, {
  admFindTitle: 'Search users, transfers and deposits', admFindLabel: 'Search everything',
  admFindPlaceholder: 'Name, email, phone, card, account or reference',
  admFindHint: 'Type at least 2 characters. Phone and card numbers can be typed with or without spaces.',
  admFindUsers: 'Users', admFindTransfers: 'Transfers', admFindDeposits: 'Deposits',
  admFindMore: 'Showing the first {shown} of {total}.',
  admFindNone: 'Nothing found for “{query}”.', admFindGroupNone: 'No matches.', admFindLoading: 'Searching…',
  admFindError: 'Could not search. Try again.', admDepositTerm: '{months} months at {rate}',
  admDepActive: 'Active', admDepMatured: 'Matured', admDepClosed: 'Closed'
});
Object.assign(I18N.ru, {
  admFindTitle: 'Поиск по пользователям, переводам и депозитам', admFindLabel: 'Искать везде',
  admFindPlaceholder: 'Имя, почта, телефон, карта, счёт или номер',
  admFindHint: 'Введите не меньше 2 символов. Телефон и карту можно вводить с пробелами или без.',
  admFindUsers: 'Пользователи', admFindTransfers: 'Переводы', admFindDeposits: 'Депозиты',
  admFindMore: 'Показаны первые {shown} из {total}.',
  admFindNone: 'По запросу «{query}» ничего не найдено.', admFindGroupNone: 'Совпадений нет.', admFindLoading: 'Ищем…',
  admFindError: 'Не удалось выполнить поиск. Попробуйте ещё раз.', admDepositTerm: '{months} мес. под {rate}',
  admDepActive: 'Активен', admDepMatured: 'Срок истёк', admDepClosed: 'Закрыт'
});
Object.assign(I18N.kk, {
  admFindTitle: 'Пайдаланушылар, аударымдар және депозиттер бойынша іздеу', admFindLabel: 'Барлығынан іздеу',
  admFindPlaceholder: 'Аты, пошта, телефон, карта, шот немесе нөмір',
  admFindHint: 'Кемінде 2 таңба енгізіңіз. Телефон мен картаны бос орынмен де, онсыз да жазуға болады.',
  admFindUsers: 'Пайдаланушылар', admFindTransfers: 'Аударымдар', admFindDeposits: 'Депозиттер',
  admFindMore: 'Барлығы {total}, алғашқы {shown} көрсетілген.',
  admFindNone: '«{query}» бойынша ештеңе табылмады.', admFindGroupNone: 'Сәйкестік жоқ.', admFindLoading: 'Іздеу…',
  admFindError: 'Іздеу мүмкін болмады. Қайталап көріңіз.', admDepositTerm: '{months} ай, {rate}',
  admDepActive: 'Белсенді', admDepMatured: 'Мерзімі аяқталды', admDepClosed: 'Жабылған'
});
// admin-catalog:end

(() => {
  const view = document.getElementById('adminPanel');
  const $a = id => document.getElementById(id);
  const STATUSES = ['Pending', 'Completed', 'Failed', 'Scheduled', 'Cancelled'];
  let summary = null, users = null, page = null, error = null, offset = 0;
  let generation = 0, pageRequest = 0, searchTimer = null;
  // User management: the open form ({mode:'create'} or {mode:'edit', id}), the action awaiting a second click, its message.
  let form = null, confirming = null, busy = false, userMessage = null;
  // One search box over users, transfers and deposits: the last answer, its query, and request bookkeeping.
  let found = null, findError = false, findRequest = 0, findTimer = null;
  const USER_ERRORS = {
    'You cannot block, delete or remove the role of your own account': 'admErrSelf',
    'This user has money, transfers or deposits. Block the user instead': 'admErrHistory',
    'User not found': 'admErrNotFound', 'This user is already blocked': 'admErrAlreadyBlocked',
    'This user is not blocked': 'admErrNotBlocked', 'Choose a valid role': 'admErrRole',
  };
  const DONE = {block: 'admBlockedNotice', unblock: 'admUnblockedNotice', delete: 'admDeletedNotice'};
  const CONFIRM = {block: 'admConfirmBlock', unblock: 'admConfirmUnblock', delete: 'admConfirmDelete'};

  view.innerHTML = `<div class="adm-heading"><div><h2 id="admTitle"></h2><p id="admSubtitle"></p></div>
      <button type="button" class="stat-refresh" id="admRefresh">↻</button></div>
    <div class="notice" id="admNotice" role="status" aria-live="polite"></div>
    <section class="card adm-section adm-find" aria-labelledby="admFindTitle"><h3 id="admFindTitle"></h3>
      <input id="admFind" type="search" maxlength="100" autocomplete="off"><p class="sub" id="admFindHint"></p>
      <div id="admFindResults" aria-live="polite"></div></section>
    <div class="adm-summary" id="admSummary"></div>
    <section class="card adm-section" aria-labelledby="admTransfersTitle"><div class="sectionhead"><h3 id="admTransfersTitle"></h3><span id="admShown" aria-live="polite"></span></div>
      <div class="adm-filters"><input id="admSearch" type="search" maxlength="100"><select id="admStatus"></select>
        <label class="adm-check"><input id="admFlagged" type="checkbox"><span id="admFlaggedLabel"></span></label></div>
      <div class="adm-scroll" id="admTransfers"></div>
      <div class="adm-pages"><button type="button" class="rowaction" id="admPrevious"></button><button type="button" class="rowaction" id="admNext"></button></div>
    </section>
    <section class="card adm-section" aria-labelledby="admUsersTitle"><div class="sectionhead"><h3 id="admUsersTitle"></h3><button type="button" class="rowaction" id="admNewUser"></button></div>
      <form class="adm-user-form hidden" id="admUserForm" novalidate><h4 id="admFormTitle"></h4>
        <div class="adm-form-grid">
          <div class="field"><label for="admUName" id="admUNameLabel"></label><input id="admUName" autocomplete="off" maxlength="80"></div>
          <div class="field"><label for="admUEmail" id="admUEmailLabel"></label><input id="admUEmail" type="email" autocomplete="off" maxlength="254"></div>
          <div class="field"><label for="admUPhone" id="admUPhoneLabel"></label><input id="admUPhone" type="tel" autocomplete="off" maxlength="32" placeholder="+7 701 234 56 78"></div>
          <div class="field"><label for="admURole" id="admURoleLabel"></label><select id="admURole"><option value="customer"></option><option value="admin"></option></select></div>
          <div class="field" id="admUPasswordField"><label for="admUPassword" id="admUPasswordLabel"></label><input id="admUPassword" type="password" autocomplete="new-password" maxlength="128"></div>
        </div>
        <p class="sub" id="admFormHint"></p>
        <div class="detail-actions confirm-actions"><button type="button" class="rowaction" id="admFormCancel"></button><button type="submit" class="primary" id="admFormSave"></button></div>
      </form>
      <div class="notice" id="admUserNotice" role="status" aria-live="polite"></div>
      <div class="adm-scroll" id="admUsers"></div></section>`;

  const allowed = () => currentUser?.role === 'admin';
  const visible = () => allowed() && !view.classList.contains('hidden');
  const row = cells => `<tr>${cells.map(cell => `<td>${cell}</td>`).join('')}</tr>`;
  const table = (heads, rows) => `<table class="table"><thead><tr>${heads.map(key => `<th scope="col">${esc(t(key))}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table>`;
  const sub = text => text ? `<div class="sub">${esc(text)}</div>` : '';
  const empty = key => `<div class="empty">${esc(t(key))}</div>`;

  function renderSummary() {
    const cards = [
      ['admUsersCount', summary?.users, summary && t('admBlockedMeta', {count: summary.blocked ?? 0})],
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

  const self = user => user.email === currentUser?.email;
  function actions(user) {
    const id = esc(user.id), name = esc(user.name);
    if (confirming?.id === user.id) {
      return `<div class="adm-confirm${confirming.action === 'unblock' ? '' : ' warn'}" role="alert"><p>${esc(t(CONFIRM[confirming.action], {name: user.name}))}</p>`
        + `<div class="detail-actions"><button type="button" class="rowaction" data-adm-keep="${id}">${esc(t('admKeep'))}</button>`
        + `<button type="button" class="cancelaction" data-adm-confirm="${id}" ${busy ? 'disabled' : ''}>${esc(t('admConfirmYes'))}</button></div></div>`;
    }
    const buttons = [`<button type="button" class="rowaction" data-adm-edit="${id}" aria-label="${esc(t('admEdit'))} ${name}">${esc(t('admEdit'))}</button>`];
    if (!self(user)) {
      const toggle = user.blocked ? 'unblock' : 'block';
      buttons.push(`<button type="button" class="${user.blocked ? 'rowaction' : 'cancelaction'}" data-adm-${toggle}="${id}">${esc(t(user.blocked ? 'admUnblock' : 'admBlock'))}</button>`);
      if (user.canDelete) buttons.push(`<button type="button" class="cancelaction" data-adm-delete="${id}">${esc(t('admDelete'))}</button>`);
    }
    return `<div class="adm-actions">${buttons.join('')}</div>${!self(user) && !user.canDelete ? sub(t('admOnlyBlock')) : ''}`;
  }
  function renderUsers() {
    if (!users) { $a('admUsers').innerHTML = empty(error ? 'admError' : 'admLoading'); return; }
    $a('admUsers').innerHTML = table(['admName', 'admContacts', 'admCards', 'admRegistered', 'admActions'], users.map(user => row([
      `<span class="person">${esc(user.name)}</span>${user.blocked ? ` <span class="pill Blocked">${esc(t('admBlockedPill'))}</span>` : ''}`
        + sub([user.role === 'admin' ? t('admRoleAdmin') : '', self(user) ? t('admYou') : ''].filter(Boolean).join(' · ')),
      `${esc(user.email)}${sub(user.phone || t('admNoPhone'))}`,
      user.accounts.map(account => `<div class="adm-account">${esc(account.cardMasked)}${sub(`${accountLabel(account.label)} · ${account.number}`)}</div>`).join(''),
      esc(date(user.createdAt)),
      actions(user),
    ])));
  }

  function renderForm() {
    const editing = form?.mode === 'edit' ? users?.find(user => user.id === form.id) : null;
    $a('admUserForm').classList.toggle('hidden', !form);
    $a('admNewUser').textContent = t('admNewUser');
    $a('admNewUser').disabled = Boolean(form);
    for (const [id, key] of Object.entries({admUNameLabel: 'admFieldName', admUEmailLabel: 'admFieldEmail', admUPhoneLabel: 'admFieldPhone',
      admURoleLabel: 'admFieldRole', admUPasswordLabel: 'admFieldPassword', admFormCancel: 'admCancel'})) $a(id).textContent = t(key);
    $a('admURole').innerHTML = `<option value="customer">${esc(t('admRoleCustomer'))}</option><option value="admin">${esc(t('admRoleAdmin'))}</option>`;
    if (form?.role) $a('admURole').value = form.role;
    if (!form) return;
    $a('admFormTitle').textContent = editing ? t('admFormEdit', {name: editing.name}) : t('admFormCreate');
    $a('admUEmail').disabled = Boolean(editing);
    $a('admUPasswordField').classList.toggle('hidden', Boolean(editing));
    $a('admUPassword').disabled = Boolean(editing);
    $a('admURole').disabled = Boolean(editing && self(editing));
    $a('admFormHint').textContent = editing ? [t('admEmailFixed'), self(editing) ? t('admOwnRole') : ''].filter(Boolean).join(' ') : t('admPasswordHint');
    $a('admFormSave').textContent = t(busy ? 'admSaving' : editing ? 'admSave' : 'admCreate');
    $a('admFormSave').disabled = busy;
  }
  function findGroup(titleKey, group, item) {
    const head = `<h4 class="adm-find-title">${esc(t(titleKey))} <span class="adm-find-count">${esc(group.total)}</span></h4>`;
    if (!group.total) return `<div class="adm-find-group">${head}<p class="sub">${esc(t('admFindGroupNone'))}</p></div>`;
    const more = group.total > group.items.length ? `<p class="sub">${esc(t('admFindMore', {shown: group.items.length, total: group.total}))}</p>` : '';
    return `<div class="adm-find-group">${head}<ul class="adm-find-list">${group.items.map(entry => `<li>${item(entry)}</li>`).join('')}</ul>${more}</div>`;
  }
  const DEPOSIT_KEYS = {Active: 'admDepActive', Matured: 'admDepMatured', Closed: 'admDepClosed'};
  function renderFind() {
    $a('admFindTitle').textContent = t('admFindTitle');
    $a('admFind').placeholder = t('admFindPlaceholder'); $a('admFind').setAttribute('aria-label', t('admFindLabel'));
    $a('admFindHint').textContent = t('admFindHint');
    const query = $a('admFind').value.trim(), box = $a('admFindResults');
    if (query.length < 2) { box.innerHTML = ''; return; }
    if (findError) { box.innerHTML = empty('admFindError'); return; }
    if (!found || found.query !== query) { box.innerHTML = empty('admFindLoading'); return; }
    if (!found.users.total && !found.transfers.total && !found.deposits.total) {
      box.innerHTML = `<div class="empty">${esc(t('admFindNone', {query}))}</div>`; return;
    }
    box.innerHTML = `<div class="adm-find-groups">${[
      findGroup('admFindUsers', found.users, user => `<span class="person">${esc(user.name)}</span>`
        + (user.blocked ? ` <span class="pill Blocked">${esc(t('admBlockedPill'))}</span>` : '')
        + sub([user.email, user.phone, user.role === 'admin' ? t('admRoleAdmin') : ''].filter(Boolean).join(' · '))
        + sub(user.accounts.map(account => account.cardMasked).join(', '))),
      findGroup('admFindTransfers', found.transfers, item => `<span class="person">${esc(item.from)} → ${esc(item.to)}</span> `
        + `<span class="money">${esc(money(item.amount))}</span> <span class="pill ${STATUSES.includes(item.status) ? item.status : ''}">${esc(statusText(item.status))}</span>`
        + sub(`${date(item.createdAt)} · ${item.description ? item.description + ' · ' : ''}${item.requestId}`)),
      findGroup('admFindDeposits', found.deposits, deposit => {
        const status = deposit.status === 'Active' && deposit.matured ? 'Matured' : deposit.status;
        return `<span class="person">${esc(deposit.owner)}</span> <span class="money">${esc(money(deposit.principal))}</span> `
          + `<span class="pill ${status === 'Closed' ? 'Cancelled' : status === 'Matured' ? 'Scheduled' : 'Completed'}">${esc(t(DEPOSIT_KEYS[status]))}</span>`
          + sub(`${t('admDepositTerm', {months: deposit.termMonths, rate: `${deposit.rate}%`})} · ${deposit.accountNumber} · ${deposit.reference}`);
      }),
    ].join('')}</div>`;
  }
  async function find() {
    const query = $a('admFind').value.trim(), requestGeneration = generation, request = ++findRequest;
    findError = false;
    if (query.length < 2 || !visible()) { found = null; renderFind(); return; }
    renderFind();
    try {
      const result = await api('/api/admin/search?' + new URLSearchParams({q: query}));
      // Typing quickly sends several searches; only the answer to the newest one is shown.
      if (requestGeneration !== generation || request !== findRequest) return;
      found = result;
    } catch (problem) {
      if (requestGeneration !== generation || request !== findRequest || problem.name === 'AbortError') return;
      findError = true;
    }
    renderFind();
  }

  function renderUserMessage() {
    const el = $a('admUserNotice');
    el.className = userMessage ? 'notice show ' + userMessage.kind : 'notice';
    el.textContent = userMessage ? userMessage.text() : '';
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
    renderFind(); renderSummary(); renderTransfers(); renderUsers(); renderForm(); renderUserMessage();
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
    form = confirming = userMessage = found = null; busy = findError = false; clearTimeout(findTimer); findRequest++;
    for (const id of ['admSearch', 'admFind', 'admUName', 'admUEmail', 'admUPhone', 'admUPassword']) $a(id).value = '';
    $a('admStatus').value = ''; $a('admFlagged').checked = false; render();
  }

  const userError = problem => () => USER_ERRORS[problem.message] ? t(USER_ERRORS[problem.message]) : systemText(problem.message);
  // Every change is sent once; the list and the summary are then read again from the server.
  async function change(url, body, done) {
    if (busy) return;
    const requestGeneration = generation; busy = true; render();
    try {
      const result = await api(url, {method: 'POST', body: JSON.stringify(body)});
      if (requestGeneration !== generation) return;
      userMessage = {kind: 'success', text: () => done(result)}; form = confirming = null;
      const [nextSummary, nextUsers] = await Promise.all([api('/api/admin/summary'), api('/api/admin/users')]);
      if (requestGeneration === generation) { summary = nextSummary; users = nextUsers; }
      if ($a('admFind').value.trim().length >= 2) find();  // a changed or deleted user must not stay in old results
    } catch (problem) {
      if (requestGeneration !== generation || problem.name === 'AbortError') return;
      userMessage = {kind: 'error', text: userError(problem)}; confirming = null;
    } finally { if (requestGeneration === generation) { busy = false; render(); } }
  }
  function openForm(user) {
    form = user ? {mode: 'edit', id: user.id, role: user.role} : {mode: 'create', role: 'customer'};
    confirming = null; userMessage = null;
    $a('admUName').value = user?.name ?? ''; $a('admUEmail').value = user?.email ?? '';
    $a('admUPhone').value = user?.phone ?? ''; $a('admUPassword').value = '';
    render(); $a('admUName').focus();
  }
  function saveForm(event) {
    event.preventDefault();
    if (!form || busy) return;
    const body = {name: $a('admUName').value.trim(), phone: $a('admUPhone').value.trim(), role: $a('admURole').value};
    if (form.mode === 'create') {
      Object.assign(body, {email: $a('admUEmail').value.trim(), password: $a('admUPassword').value});
      change('/api/admin/users', body, user => t('admCreated', {name: user.name}));
    } else change(`/api/admin/users/${form.id}`, body, user => t('admUpdated', {name: user.name}));
  }

  $a('admRefresh').onclick = () => { loadAll(); if ($a('admFind').value.trim().length >= 2) find(); };
  $a('admFind').addEventListener('input', () => { clearTimeout(findTimer); findTimer = setTimeout(find, 300); });
  $a('admNewUser').onclick = () => openForm(null);
  $a('admFormCancel').onclick = () => { form = null; render(); };
  $a('admUserForm').addEventListener('submit', saveForm);
  $a('admURole').addEventListener('change', () => { if (form) form.role = $a('admURole').value; });
  $a('admUsers').addEventListener('click', event => {
    const button = event.target.closest('button'); if (!button || busy) return;
    const data = button.dataset, user = users?.find(item => String(item.id) === (data.admEdit || data.admBlock || data.admUnblock || data.admDelete || data.admConfirm || data.admKeep));
    if (!user) return;
    if (data.admEdit) openForm(user);
    else if (data.admKeep) { confirming = null; render(); }
    else if (data.admConfirm && confirming?.id === user.id) {
      const action = confirming.action;
      change(`/api/admin/users/${user.id}/${action}`, {}, () => t(DONE[action], {name: user.name}));
    } else {
      confirming = {id: user.id, action: data.admBlock ? 'block' : data.admUnblock ? 'unblock' : 'delete'}; userMessage = null;
      render(); $a('admUsers').querySelector('[data-adm-keep]')?.focus();
    }
  });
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
