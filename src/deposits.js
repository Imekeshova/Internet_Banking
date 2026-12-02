/* Term deposits tab: open a deposit from an account, watch interest grow, close it. */
// deposits-catalog:start
Object.assign(I18N.en, {
  depTitle: 'Term deposits', depSubtitle: 'Put money aside and earn interest. Demo rates · No real money is moved.',
  depOnDeposits: 'On deposits', depAccrued: 'Interest earned so far', depActiveCount: 'Active deposits: {count}',
  depOpenTitle: 'Open a deposit', depFromAccount: 'From account', depAmount: 'Amount', depTerm: 'Term',
  depMonths: '{months} months', depRate: '{rate} per year',
  depEstimate: 'After {months} months you get {total}: {amount} + {interest} interest.',
  depEstimateEmpty: 'Enter an amount to see your income.',
  depMinimumHint: 'Minimum {amount}. If you close a deposit early, you get the amount back without interest.',
  depOpenButton: 'Open deposit', depOpening: 'Opening…',
  depConfirmText: '{amount} will move from {account} to a {months}-month deposit at {rate} per year.',
  depConfirmButton: 'Confirm and open', depBack: 'Back to edit',
  depOpened: 'Deposit {reference} is open.', depListTitle: 'Your deposits', depEmpty: 'You have no deposits yet.',
  depLoading: 'Loading deposits…', depError: 'Could not load deposits. Try again.', depRefresh: 'Refresh deposits',
  depStatusActive: 'Active', depStatusClosed: 'Closed', depStatusMatured: 'Matured',
  depOpenedOn: 'Opened: {date}', depMaturesOn: 'Matures: {date}', depClosedOn: 'Closed: {date}',
  depAccruedValue: 'Interest so far: {amount}', depExpected: 'At maturity: +{amount}', depPayout: 'Returned: {amount}',
  depClose: 'Close deposit', depCloseEarlyWarn: 'The deposit matures on {date}. Closing now returns {amount} without interest.',
  depCloseMatured: 'Return {amount} to {account}?', depCloseConfirm: 'Yes, close', depKeep: 'Keep the deposit',
  depClosedNotice: 'Deposit closed. {amount} was returned to your account.',
  depEnterAmount: 'Enter the deposit amount.', depTooMuch: 'The amount is more than the account balance ({amount}).',
  depErrMinimum: 'Minimum deposit is {amount}.', depErrTerm: 'Choose a deposit term of 3, 6 or 12 months.',
  depErrReference: 'The deposit reference is invalid. Please start again.',
  depErrReferenceUsed: 'This deposit reference is already used for different details.',
  depErrNotFound: 'Deposit not found.', depErrClosed: 'This deposit is already closed.'
});
Object.assign(I18N.ru, {
  depTitle: 'Срочные депозиты', depSubtitle: 'Отложите деньги и получайте проценты. Демо-ставки · Реальные деньги не переводятся.',
  depOnDeposits: 'На депозитах', depAccrued: 'Начислено процентов', depActiveCount: 'Активных депозитов: {count}',
  depOpenTitle: 'Открыть депозит', depFromAccount: 'Со счёта', depAmount: 'Сумма', depTerm: 'Срок',
  depMonths: '{months} мес.', depRate: '{rate} годовых',
  depEstimate: 'Через {months} мес. вы получите {total}: {amount} + {interest} процентов.',
  depEstimateEmpty: 'Введите сумму, чтобы увидеть доход.',
  depMinimumHint: 'Минимум {amount}. При досрочном закрытии сумма возвращается без процентов.',
  depOpenButton: 'Открыть депозит', depOpening: 'Открываем…',
  depConfirmText: '{amount} будет переведено со счёта {account} на депозит на {months} мес. под {rate} годовых.',
  depConfirmButton: 'Подтвердить и открыть', depBack: 'Вернуться к редактированию',
  depOpened: 'Депозит {reference} открыт.', depListTitle: 'Ваши депозиты', depEmpty: 'У вас пока нет депозитов.',
  depLoading: 'Загружаем депозиты…', depError: 'Не удалось загрузить депозиты. Попробуйте ещё раз.', depRefresh: 'Обновить депозиты',
  depStatusActive: 'Активен', depStatusClosed: 'Закрыт', depStatusMatured: 'Срок истёк',
  depOpenedOn: 'Открыт: {date}', depMaturesOn: 'Окончание: {date}', depClosedOn: 'Закрыт: {date}',
  depAccruedValue: 'Начислено: {amount}', depExpected: 'К окончанию срока: +{amount}', depPayout: 'Возвращено: {amount}',
  depClose: 'Закрыть депозит', depCloseEarlyWarn: 'Срок депозита заканчивается {date}. Если закрыть сейчас, вернётся {amount} без процентов.',
  depCloseMatured: 'Вернуть {amount} на счёт {account}?', depCloseConfirm: 'Да, закрыть', depKeep: 'Оставить депозит',
  depClosedNotice: 'Депозит закрыт. На счёт возвращено {amount}.',
  depEnterAmount: 'Введите сумму депозита.', depTooMuch: 'Сумма больше баланса счёта ({amount}).',
  depErrMinimum: 'Минимальная сумма депозита — {amount}.', depErrTerm: 'Выберите срок депозита: 3, 6 или 12 месяцев.',
  depErrReference: 'Номер депозита недействителен. Начните заново.',
  depErrReferenceUsed: 'Этот номер депозита уже использован для других данных.',
  depErrNotFound: 'Депозит не найден.', depErrClosed: 'Этот депозит уже закрыт.'
});
Object.assign(I18N.kk, {
  depTitle: 'Мерзімді депозиттер', depSubtitle: 'Ақшаны жинап, пайыз алыңыз. Демо мөлшерлемелер · Нақты ақша аударылмайды.',
  depOnDeposits: 'Депозиттерде', depAccrued: 'Есептелген пайыз', depActiveCount: 'Белсенді депозиттер: {count}',
  depOpenTitle: 'Депозит ашу', depFromAccount: 'Шоттан', depAmount: 'Сома', depTerm: 'Мерзім',
  depMonths: '{months} ай', depRate: 'жылдық {rate}',
  depEstimate: '{months} айдан кейін {total} аласыз: {amount} + {interest} пайыз.',
  depEstimateEmpty: 'Табысты көру үшін соманы енгізіңіз.',
  depMinimumHint: 'Ең аз сома — {amount}. Мерзімінен бұрын жабылса, сома пайызсыз қайтарылады.',
  depOpenButton: 'Депозит ашу', depOpening: 'Ашылуда…',
  depConfirmText: '{amount} {account} шотынан {months} айлық, жылдық {rate} депозитке аударылады.',
  depConfirmButton: 'Растау және ашу', depBack: 'Өңдеуге оралу',
  depOpened: '{reference} депозиті ашылды.', depListTitle: 'Сіздің депозиттеріңіз', depEmpty: 'Әзірге депозиттеріңіз жоқ.',
  depLoading: 'Депозиттер жүктелуде…', depError: 'Депозиттерді жүктеу мүмкін болмады. Қайталап көріңіз.', depRefresh: 'Депозиттерді жаңарту',
  depStatusActive: 'Белсенді', depStatusClosed: 'Жабылған', depStatusMatured: 'Мерзімі аяқталды',
  depOpenedOn: 'Ашылды: {date}', depMaturesOn: 'Аяқталуы: {date}', depClosedOn: 'Жабылды: {date}',
  depAccruedValue: 'Есептелді: {amount}', depExpected: 'Мерзім соңында: +{amount}', depPayout: 'Қайтарылды: {amount}',
  depClose: 'Депозитті жабу', depCloseEarlyWarn: 'Депозит мерзімі {date} аяқталады. Қазір жапсаңыз, {amount} пайызсыз қайтарылады.',
  depCloseMatured: '{amount} сомасын {account} шотына қайтару керек пе?', depCloseConfirm: 'Иә, жабу', depKeep: 'Депозитті қалдыру',
  depClosedNotice: 'Депозит жабылды. Шотқа {amount} қайтарылды.',
  depEnterAmount: 'Депозит сомасын енгізіңіз.', depTooMuch: 'Сома шот балансынан көп ({amount}).',
  depErrMinimum: 'Депозиттің ең аз сомасы — {amount}.', depErrTerm: 'Депозит мерзімін таңдаңыз: 3, 6 немесе 12 ай.',
  depErrReference: 'Депозит нөмірі жарамсыз. Қайта бастаңыз.',
  depErrReferenceUsed: 'Бұл депозит нөмірі басқа деректер үшін қолданылған.',
  depErrNotFound: 'Депозит табылмады.', depErrClosed: 'Бұл депозит әлдеқашан жабылған.'
});
// deposits-catalog:end

(() => {
  const bank = document.getElementById('bankView');
  const view = document.getElementById('depositsPanel');
  // Same rates as DEPOSIT_RATES_BPS in server.py; the server's list replaces them once loaded.
  const FALLBACK_PRODUCTS = [{termMonths: 3, rate: 13}, {termMonths: 6, rate: 14}, {termMonths: 12, rate: 15}];
  const SERVER_ERRORS = {
    'Choose a deposit term of 3, 6 or 12 months': 'depErrTerm', 'Deposit reference is invalid. Please start again': 'depErrReference',
    'This deposit reference is already used for different details': 'depErrReferenceUsed', 'Deposit not found': 'depErrNotFound',
    'This deposit is already closed': 'depErrClosed'
  };
  const STATUS_KEYS = {Active: 'depStatusActive', Matured: 'depStatusMatured', Closed: 'depStatusClosed'};
  let data = null, failed = false, pending = false, generation = 0, owner = '';
  let term = 6, requestId = null, confirming = null, closing = null, busy = false, message = null;
  let renderedOptions = null, renderedTerms = null, renderedItems = null;

  view.innerHTML = `<div class="dep-heading"><div><h2 id="depTitle"></h2><p id="depSubtitle"></p></div>
      <button type="button" class="stat-refresh" id="depRefresh">↻</button></div>
    <div class="dep-summary">
      <article class="card dep-total dep-total-accent"><div class="stat-label" id="depOnDepositsLabel"></div><div class="dep-total-amount" id="depOnDeposits">—</div><div class="dep-total-meta" id="depActiveCount"></div></article>
      <article class="card dep-total"><div class="stat-label" id="depAccruedLabel"></div><div class="dep-total-amount" id="depAccrued">—</div></article>
    </div>
    <div class="notice" id="depNotice" role="status" aria-live="polite"></div>
    <div class="dep-grid">
      <section class="card dep-open" aria-labelledby="depOpenTitle"><h3 id="depOpenTitle"></h3>
        <form id="depForm" novalidate>
          <div class="field"><label for="depAccount" id="depAccountLabel"></label><select id="depAccount"></select></div>
          <div class="field"><label for="depAmountInput" id="depAmountLabel"></label><div class="amountbox"><input id="depAmountInput" type="number" min="1000" step="0.01" placeholder="0.00" inputmode="decimal"><span class="currency">KZT</span></div></div>
          <div class="field"><span class="field-label" id="depTermLabel"></span><div class="dep-terms" role="radiogroup" aria-labelledby="depTermLabel" id="depTerms"></div></div>
          <p class="dep-estimate" id="depEstimate" aria-live="polite"></p>
          <div class="dep-confirm hidden" id="depConfirm"><p id="depConfirmText"></p><div class="detail-actions confirm-actions"><button type="button" class="rowaction" id="depBack"></button><button type="button" class="primary" id="depConfirmButton"></button></div></div>
          <button type="submit" class="primary" id="depOpenButton"></button>
          <p class="sub dep-hint" id="depHint"></p>
        </form>
      </section>
      <section class="card dep-list" aria-labelledby="depListTitle"><h3 id="depListTitle"></h3><div id="depItems"></div></section>
    </div>`;
  const $d = id => document.getElementById(id);
  const signedIn = () => !bank.classList.contains('hidden');
  const visible = () => signedIn() && !view.classList.contains('hidden');
  const identity = () => document.getElementById('userEmail').textContent;
  const products = () => data?.products?.length ? data.products : FALLBACK_PRODUCTS;
  const minimum = () => data?.minimum ?? 1000;
  const percent = rate => new Intl.NumberFormat(NUMBER_LOCALES[language], {style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 2}).format(rate / 100);
  const newReference = () => { const bytes = new Uint8Array(16); crypto.getRandomValues(bytes); return 'DP-' + Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('').toUpperCase(); };
  const errorText = error => {
    const text = String(error?.message ?? error ?? '');
    if (text === 'Minimum deposit is 1,000 KZT') return t('depErrMinimum', {amount: money(minimum())});
    return SERVER_ERRORS[text] ? t(SERVER_ERRORS[text]) : systemText(text);
  };
  const selectedAccount = () => accounts.find(account => account.id === Number($d('depAccount').value));
  // Same simple-interest rule as deposit_interest_cents in server.py (estimate only; the server decides).
  function estimate(amount, product) {
    const opened = new Date(), matures = new Date(opened); matures.setMonth(matures.getMonth() + product.termMonths);
    const seconds = Math.max(Math.floor((matures - opened) / 1000), 0);
    return Math.floor(Math.round(amount * 100) * Math.round(product.rate * 100) * seconds / (10000 * 365 * 86400)) / 100;
  }

  function setMessage(text, kind) { message = text ? {text, kind} : null; renderMessage(); }
  function renderMessage() {
    const el = $d('depNotice');
    if (!message) { el.className = 'notice'; el.textContent = ''; return; }
    el.className = 'notice show ' + message.kind; el.textContent = typeof message.text === 'function' ? message.text() : message.text;
  }

  function renderForm() {
    const chosen = $d('depAccount').value || String(currentId ?? '');
    // Rebuild controls only when their content changed, so the periodic refresh never closes an open list or moves focus.
    const options = accounts.map(account => `<option value="${account.id}">${esc(accountLabel(account.label))} · ${esc(account.number)} · ${esc(money(account.balance))}</option>`).join('');
    if (options !== renderedOptions) { $d('depAccount').innerHTML = options; renderedOptions = options; }
    if (accounts.some(account => String(account.id) === chosen)) $d('depAccount').value = chosen;
    if (!products().some(product => product.termMonths === term)) term = products()[0].termMonths;
    const terms = products().map(product => `<button type="button" role="radio" data-term="${product.termMonths}" aria-checked="${product.termMonths === term}" tabindex="${product.termMonths === term ? 0 : -1}"><strong>${esc(t('depMonths', {months: product.termMonths}))}</strong><span>${esc(t('depRate', {rate: percent(product.rate)}))}</span></button>`).join('');
    if (terms !== renderedTerms) { $d('depTerms').innerHTML = terms; renderedTerms = terms; }
    const amount = Number($d('depAmountInput').value), product = products().find(item => item.termMonths === term);
    if (amount > 0 && product) { const interest = estimate(amount, product); $d('depEstimate').textContent = t('depEstimate', {months: product.termMonths, total: money(amount + interest), amount: money(amount), interest: money(interest)}); }
    else $d('depEstimate').textContent = t('depEstimateEmpty');
    $d('depAmountInput').min = String(minimum());
    $d('depHint').textContent = t('depMinimumHint', {amount: money(minimum())});
    $d('depOpenButton').textContent = t(busy ? 'depOpening' : 'depOpenButton'); $d('depOpenButton').disabled = busy;
    $d('depOpenButton').classList.toggle('hidden', Boolean(confirming));
    $d('depConfirm').classList.toggle('hidden', !confirming);
    if (confirming) {
      const account = accounts.find(item => item.id === confirming.fromAccountId);
      $d('depConfirmText').textContent = t('depConfirmText', {amount: money(Number(confirming.amount)), account: account ? `${accountLabel(account.label)} · ${account.number}` : '—', months: confirming.termMonths, rate: percent(products().find(item => item.termMonths === confirming.termMonths)?.rate ?? 0)});
    }
    $d('depConfirmButton').disabled = busy;
  }

  function depositItem(deposit) {
    const matured = deposit.status === 'Active' && deposit.matured;
    const status = deposit.status === 'Closed' ? 'Closed' : matured ? 'Matured' : 'Active';
    const facts = [t('depOpenedOn', {date: date(deposit.openedAt)}), deposit.status === 'Closed' ? t('depClosedOn', {date: date(deposit.closedAt)}) : t('depMaturesOn', {date: date(deposit.maturesAt)})];
    const income = deposit.status === 'Closed' ? t('depPayout', {amount: money(deposit.payout)}) : `${t('depAccruedValue', {amount: money(deposit.accrued)})} · ${t('depExpected', {amount: money(deposit.expectedInterest)})}`;
    let action = '';
    if (deposit.status === 'Active') {
      if (closing === deposit.reference) {
        const account = `${accountLabel(deposit.accountLabel)} · ${deposit.accountNumber}`;
        const warning = matured ? t('depCloseMatured', {amount: money(deposit.principal + deposit.expectedInterest), account}) : t('depCloseEarlyWarn', {date: date(deposit.maturesAt), amount: money(deposit.principal)});
        action = `<div class="dep-close-confirm${matured ? '' : ' warn'}" role="alert"><p>${esc(warning)}</p><div class="detail-actions"><button type="button" class="rowaction" data-dep-keep="${esc(deposit.reference)}">${esc(t('depKeep'))}</button><button type="button" class="cancelaction" data-dep-confirm-close="${esc(deposit.reference)}" ${busy ? 'disabled' : ''}>${esc(t('depCloseConfirm'))}</button></div></div>`;
      } else action = `<button type="button" class="cancelaction" data-dep-close="${esc(deposit.reference)}">${esc(t('depClose'))}</button>`;
    }
    return `<article class="dep-item"><div class="dep-item-top"><div><div class="dep-item-amount">${esc(money(deposit.principal))}</div>
      <div class="sub">${esc(t('depMonths', {months: deposit.termMonths}))} · ${esc(t('depRate', {rate: percent(deposit.rate)}))} · ${esc(deposit.reference)}</div></div>
      <span class="pill dep-${status.toLowerCase()}">${esc(t(STATUS_KEYS[status]))}</span></div>
      <div class="dep-income">${esc(income)}</div><div class="sub">${facts.map(esc).join(' · ')}</div>${action}</article>`;
  }

  function renderList() {
    const items = $d('depItems'), focusedKey = items.contains(document.activeElement) ? [...document.activeElement.attributes].find(attr => attr.name.startsWith('data-dep'))?.name : null;
    if (!data) { items.className = 'empty'; items.textContent = t(failed ? 'depError' : 'depLoading'); renderedItems = null; }
    else if (!data.deposits.length) { items.className = 'empty'; items.textContent = t('depEmpty'); renderedItems = null; }
    else {
      const markup = data.deposits.map(depositItem).join('');
      if (markup !== renderedItems) { items.className = 'dep-items'; items.innerHTML = markup; renderedItems = markup; }
    }
    const active = data?.deposits.filter(deposit => deposit.status === 'Active') ?? [];
    $d('depOnDeposits').textContent = data ? money(data.totals.activePrincipal) : '—';
    $d('depAccrued').textContent = data ? money(data.totals.accrued) : '—';
    $d('depActiveCount').textContent = data ? t('depActiveCount', {count: active.length}) : '';
    if (focusedKey) items.querySelector(`[${focusedKey}]`)?.focus({preventScroll: true});
  }

  function render() {
    for (const id of ['depTitle', 'depSubtitle', 'depOpenTitle', 'depListTitle', 'depBack', 'depConfirmButton']) $d(id).textContent = t(id);
    $d('depOnDepositsLabel').textContent = t('depOnDeposits'); $d('depAccruedLabel').textContent = t('depAccrued');
    $d('depAccountLabel').textContent = t('depFromAccount'); $d('depAmountLabel').textContent = t('depAmount'); $d('depTermLabel').textContent = t('depTerm');
    $d('depRefresh').setAttribute('aria-label', t('depRefresh')); $d('depRefresh').title = t('depRefresh'); $d('depRefresh').disabled = pending;
    renderForm(); renderList(); renderMessage();
  }

  function reset() {
    generation += 1; data = null; failed = false; pending = false; owner = ''; term = 6;
    requestId = null; confirming = null; closing = null; busy = false; message = null;
    renderedOptions = renderedTerms = renderedItems = null; $d('depAmountInput').value = ''; render();
  }

  async function load() {
    if (!visible()) return;
    if (owner !== identity()) { reset(); owner = identity(); }
    if (pending) return;
    const requestGeneration = generation; pending = true;
    try {
      const result = await api('/api/deposits');
      if (requestGeneration !== generation) return;
      data = result; failed = false;
    } catch (error) {
      if (requestGeneration !== generation || error.name === 'AbortError') return;
      failed = true;
    } finally { if (requestGeneration === generation) { pending = false; render(); } }
  }

  function prepare(event) {
    event.preventDefault();
    if (busy) return;
    const account = selectedAccount(), amountText = $d('depAmountInput').value.trim(), amount = Number(amountText);
    if (!account || !amountText || !(amount > 0)) { setMessage(() => t('depEnterAmount'), 'error'); $d('depAmountInput').focus(); return; }
    if (amount < minimum()) { setMessage(() => t('depErrMinimum', {amount: money(minimum())}), 'error'); return; }
    if (amount > account.balance) { setMessage(() => t('depTooMuch', {amount: money(account.balance)}), 'error'); return; }
    // Keep the reference while the same request is retried after a network error; a changed request gets a new one.
    const details = {fromAccountId: account.id, amount: amountText, termMonths: term};
    if (!requestId || JSON.stringify(details) !== JSON.stringify(requestId.details)) requestId = {value: newReference(), details};
    confirming = {...details, requestId: requestId.value}; setMessage(null);
    renderForm(); $d('depConfirmButton').focus();
  }

  async function confirmOpen() {
    if (!confirming || busy) return;
    const body = {requestId: confirming.requestId, fromAccountId: confirming.fromAccountId, amount: confirming.amount, termMonths: confirming.termMonths};
    const requestGeneration = generation; busy = true; renderForm();
    try {
      const deposit = await api('/api/deposits', {method: 'POST', body: JSON.stringify(body)});
      if (requestGeneration !== generation) return;
      requestId = null; confirming = null; $d('depAmountInput').value = '';
      setMessage(() => t('depOpened', {reference: deposit.reference}), 'success');
      await Promise.all([loadAccounts(), load()]);
    } catch (error) {
      if (requestGeneration !== generation || error.name === 'AbortError') return;
      confirming = null; setMessage(() => errorText(error), 'error');
    } finally { if (requestGeneration === generation) { busy = false; render(); } }
  }

  async function closeDeposit(reference) {
    if (busy) return;
    const requestGeneration = generation; busy = true; renderList();
    try {
      const deposit = await api(`/api/deposits/${encodeURIComponent(reference)}/close`, {method: 'POST', body: '{}'});
      if (requestGeneration !== generation) return;
      closing = null; setMessage(() => t('depClosedNotice', {amount: money(deposit.payout)}), 'success');
      await Promise.all([loadAccounts(), load()]);
    } catch (error) {
      if (requestGeneration !== generation || error.name === 'AbortError') return;
      closing = null; setMessage(() => errorText(error), 'error');
    } finally { if (requestGeneration === generation) { busy = false; render(); } }
  }

  $d('depForm').addEventListener('submit', prepare);
  $d('depConfirmButton').onclick = confirmOpen;
  $d('depBack').onclick = () => { confirming = null; renderForm(); $d('depAmountInput').focus(); };
  $d('depRefresh').onclick = load;
  for (const id of ['depAmountInput', 'depAccount']) $d(id).addEventListener('input', () => { confirming = null; renderForm(); });
  $d('depAccount').addEventListener('change', () => { confirming = null; renderForm(); });
  $d('depTerms').addEventListener('click', event => {
    const button = event.target.closest('[data-term]'); if (!button) return;
    term = Number(button.dataset.term); confirming = null; renderForm(); $d('depTerms').querySelector(`[data-term="${term}"]`)?.focus();
  });
  $d('depTerms').addEventListener('keydown', event => {
    const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key]; if (!step) return;
    event.preventDefault();
    const list = products(), index = list.findIndex(product => product.termMonths === term);
    term = list[(index + step + list.length) % list.length].termMonths; confirming = null; renderForm();
    $d('depTerms').querySelector(`[data-term="${term}"]`)?.focus();
  });
  $d('depItems').addEventListener('click', event => {
    const target = event.target.closest('button'); if (!target) return;
    if (target.dataset.depClose) { closing = target.dataset.depClose; renderList(); $d('depItems').querySelector('[data-dep-keep]')?.focus(); }
    else if (target.dataset.depKeep) { closing = null; renderList(); }
    else if (target.dataset.depConfirmClose) closeDeposit(target.dataset.depConfirmClose);
  });

  function viewChanged() { if (!visible()) return; if (owner !== identity()) { reset(); owner = identity(); } render(); load(); }
  document.addEventListener('languagechange', render);
  document.addEventListener('bankrefresh', () => { if (visible()) { renderForm(); load(); } });
  document.addEventListener('bankready', load);
  document.addEventListener('bankviewchange', viewChanged);
  document.addEventListener('banksessionchange', reset);
  new MutationObserver(() => { if (!signedIn()) reset(); else if (visible()) viewChanged(); }).observe(bank, {attributes: true, attributeFilter: ['class']});
  render();
})();
