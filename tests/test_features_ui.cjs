// Admin tab, deposits, transfers by phone or card, and languages, run on the real client code.
// Run: node --test tests/test_features_ui.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { appHarness, settle } = require('./helpers/app_harness.cjs');

const ADMIN = {name: 'Aruzhan S.', email: 'aruzhan@example.test', role: 'admin'};
const CUSTOMER = {name: 'Dias T.', email: 'dias@example.test', role: 'customer'};

// A fake server: records every call and answers from `routes`, or keeps a call open until a test answers it.
function withApi(app, routes) {
  const calls = [], waiting = [];
  app.sandbox.fakeApi = (url, options = {}) => {
    const call = {url, method: options.method || 'GET', body: options.body ? JSON.parse(options.body) : null};
    calls.push(call);
    // The longest matching prefix wins, so '/api/admin/users/' is not answered by '/api/admin/users'.
    const route = Object.keys(routes).filter(prefix => url.startsWith(prefix)).sort((a, b) => b.length - a.length)[0];
    const answer = route ? routes[route] : undefined;
    if (answer === 'wait') return new Promise((resolve, reject) => waiting.push({call, resolve, reject}));
    if (answer instanceof Error) return Promise.reject(answer);
    return Promise.resolve(typeof answer === 'function' ? answer(call) : answer ?? {});
  };
  app.run('api = (url, options) => fakeApi(url, options); loadAccounts = async () => {}; loadLimits = async () => {}; loadRecipients = async () => {}');
  return {calls, waiting, urls: prefix => calls.filter(call => call.url.startsWith(prefix)).map(call => call.url)};
}

function signIn(app, user) {
  app.sandbox.signedInUser = user;
  app.run(`currentUser = signedInUser; syncUserIdentity(); $('bankView').classList.remove('hidden'); $('bankNavigation').classList.remove('hidden')`);
}

const text = (app, id) => app.get(id).textContent;
const t = (app, language, key) => app.run(`I18N.${language}.${key}`);
const query = url => Object.fromEntries(new URLSearchParams(url.split('?')[1]));

// ---------------------------------------------------------------- admin tab

const SUMMARY = {users: 14, transfers: 41, scheduled: 3, suspicious: 2, todayCount: 2, todayAmount: 14400};
const USERS = [{id: 1, name: '<img src=x onerror=alert(1)>', email: 'aruzhan@example.test', phone: '+77011001042', role: 'admin',
  createdAt: '2026-10-06T10:00:00+00:00', accounts: [{label: 'Everyday account', number: 'KZ•• 1042', cardMasked: '4400 •••• •••• 1042'}]},
  {id: 2, name: 'Dias T.', email: 'dias@example.test', phone: null, role: 'customer', createdAt: '2026-10-06T10:00:00+00:00', accounts: []}];
const transfer = (number, extra = {}) => ({requestId: `TR-${String(number).padStart(32, '0')}`, from: 'Timur A.', fromNumber: 'KZ•• 5526',
  to: 'Yerlan O.', toNumber: 'KZ•• 7748', amount: 250000, status: 'Completed', description: 'Мебель', createdAt: '2026-11-16T07:58:00+00:00',
  scheduledFor: null, failureReason: null, riskScore: 0, riskReasons: [], ...extra});
const page = (transfers, total = transfers.length, offset = 0) => ({total, offset, pageSize: 50, transfers});

function adminApp(routes = {}) {
  const app = appHarness();
  app.load('admin.js');
  const api = withApi(app, {'/api/admin/summary': SUMMARY, '/api/admin/users': USERS, '/api/admin/transfers': page([transfer(1)]), ...routes});
  return {app, api};
}

test('Admin tab shows the summary, users and transfers with user text escaped', async () => {
  const {app, api} = adminApp({'/api/admin/transfers': page([transfer(7, {description: '<b>rent</b>', riskScore: 75,
    riskReasons: ["Large amount (250,000.00 KZT) to a new recipient"]}), transfer(8, {status: 'Failed', failureReason: 'Insufficient funds'})])});
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  assert.deepEqual(api.urls('/api/admin/').map(url => url.split('?')[0]).sort(),
    ['/api/admin/summary', '/api/admin/transfers', '/api/admin/users']);
  const summary = text(app, 'admSummary');
  for (const value of ['14', '41', '2', app.run('money(14400)'), t(app, 'en', 'admScheduledMeta').replace('{count}', 3)]) {
    assert.ok(summary.includes(value) || app.get('admSummary').innerHTML.includes(value), `summary is missing ${value}`);
  }
  const users = app.get('admUsers').innerHTML, transfers = app.get('admTransfers').innerHTML;
  assert.ok(users.includes('&lt;img src=x onerror=alert(1)&gt;') && !users.includes('<img'), 'Names must be escaped');
  assert.ok(users.includes('4400 •••• •••• 1042') && users.includes(t(app, 'en', 'admNoPhone')) && users.includes(t(app, 'en', 'admRoleAdmin')));
  assert.ok(transfers.includes('&lt;b&gt;rent&lt;/b&gt;') && !transfers.includes('<b>rent'), 'Descriptions must be escaped');
  assert.ok(transfers.includes('Risk 75/100') && transfers.includes(app.run("riskReason('Large amount (250,000.00 KZT) to a new recipient')")));
  assert.ok(transfers.includes('class="pill Failed"') && transfers.includes(t(app, 'en', 'insufficientFunds')));
  assert.equal(text(app, 'admShown'), 'Shown: 1–2 of 2');
});

test('A customer never gets the admin tab and the browser never asks for admin data', async () => {
  const {app, api} = adminApp();
  signIn(app, CUSTOMER);
  app.run("setBankView('admin')");
  app.run("document.dispatchEvent(new Event('bankviewchange'))");
  await settle();
  assert.equal(app.run('currentBankView'), 'overview');
  assert.ok(app.get('adminTab').classList.contains('hidden') && app.get('adminPanel').classList.contains('hidden'));
  assert.deepEqual(api.urls('/api/admin/'), []);
});

test('Arrow keys move between visible tabs only, so customers skip the hidden admin tab', () => {
  for (const [user, after] of [[CUSTOMER, 'overview'], [ADMIN, 'admin']]) {
    const {app} = adminApp();
    app.bind('const bankTabs = BANK_VIEWS', '\n  });');
    signIn(app, user);
    app.run("setBankView('deposits')");
    const key = name => app.get(app.run('currentBankView') + 'Tab').dispatchEvent({type: 'keydown', key: name, preventDefault() {}});
    key('ArrowRight');
    assert.equal(app.run('currentBankView'), after, user.role);
    key('End');
    assert.equal(app.run('currentBankView'), user.role === 'admin' ? 'admin' : 'deposits');
    assert.equal(app.document.activeElement, app.get(app.run('currentBankView') + 'Tab'), 'Focus follows the selected tab');
  }
});

test('Status, suspicious and search filters send canonical values; search waits until typing stops', async () => {
  const {app, api} = adminApp();
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  app.run("setLanguage('ru')");
  app.get('admStatus').value = 'Failed';
  app.get('admStatus').dispatchEvent({type: 'change'});
  app.get('admFlagged').checked = true;
  app.get('admFlagged').dispatchEvent({type: 'change'});
  await settle();
  assert.deepEqual(query(api.urls('/api/admin/transfers').at(-1)), {status: 'Failed', q: '', offset: '0', flagged: '1'});
  const before = api.urls('/api/admin/transfers').length;
  for (const value of ['н', 'ноу', ' Ноутбук ']) {
    app.get('admSearch').value = value;
    app.get('admSearch').dispatchEvent({type: 'input'});
    app.tick(100);
  }
  assert.equal(api.urls('/api/admin/transfers').length, before, 'No request while the person is still typing');
  app.tick(300);
  await settle();
  assert.equal(api.urls('/api/admin/transfers').length, before + 1);
  assert.deepEqual(query(api.urls('/api/admin/transfers').at(-1)), {status: 'Failed', q: 'Ноутбук', offset: '0', flagged: '1'});
});

test('Pages move by the server page size and the buttons stop at both ends', async () => {
  const {app, api} = adminApp({'/api/admin/transfers': call => page([transfer(Number(query(call.url).offset) + 1)], 120, Number(query(call.url).offset))});
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  assert.equal(app.get('admPrevious').disabled, true);
  const offsets = () => api.urls('/api/admin/transfers').map(url => query(url).offset);
  for (const _ of [1, 2]) { app.get('admNext').onclick(); await settle(); }
  assert.deepEqual(offsets(), ['0', '50', '100']);
  assert.equal(text(app, 'admShown'), 'Shown: 101–120 of 120');
  assert.equal(app.get('admNext').disabled, true);
  app.get('admPrevious').onclick(); await settle();
  assert.equal(offsets().at(-1), '50');
  app.get('admStatus').value = 'Completed'; app.get('admStatus').dispatchEvent({type: 'change'}); await settle();
  assert.equal(offsets().at(-1), '0', 'A new filter starts from the first page');
});

test('An older filter answer that arrives late does not replace the newer result', async () => {
  const {app, api} = adminApp({'/api/admin/transfers': 'wait'});
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  app.get('admStatus').value = 'Failed';
  app.get('admStatus').dispatchEvent({type: 'change'});
  const [older, newer] = api.waiting;
  assert.equal(query(newer.call.url).status, 'Failed');
  newer.resolve(page([transfer(2, {status: 'Failed', description: 'newer'})]));
  await settle();
  older.resolve(page([transfer(1, {description: 'older'})]));
  await settle();
  assert.ok(app.get('admTransfers').innerHTML.includes('newer'));
  assert.ok(!app.get('admTransfers').innerHTML.includes('older'));
});

test('Signing out clears admin data and filters, and ignores answers that arrive afterwards', async () => {
  const {app, api} = adminApp({'/api/admin/users': 'wait'});
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  app.get('admSearch').value = 'Timur';
  app.get('admFlagged').checked = true;
  app.run('resetBankState()');
  api.waiting[0].resolve(USERS);
  await settle();
  assert.ok(!app.get('admUsers').innerHTML.includes('dias@example.test'), 'The previous administrator data must not appear');
  assert.ok(!app.get('admSummary').innerHTML.includes('41'));
  assert.equal(app.get('admSearch').value, '');
  assert.equal(app.get('admFlagged').checked, false);
  assert.ok(app.get('adminTab').classList.contains('hidden'));
});

test('Admin texts follow the language while status options keep API values', async () => {
  const {app} = adminApp();
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  for (const language of ['ru', 'kk', 'en']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(text(app, 'admTitle'), t(app, language, 'admTitle'));
    assert.equal(text(app, 'adminTab'), t(app, language, 'adminTab'));
    assert.equal(app.get('admSearch').placeholder, t(app, language, 'admSearch'));
    const options = app.get('admStatus').descendants.map(option => option.getAttribute('value'));
    assert.deepEqual(options, ['', 'Pending', 'Completed', 'Failed', 'Scheduled', 'Cancelled']);
    assert.ok(app.get('admStatus').innerHTML.includes(`>${t(app, language, 'statusFailed')}<`));
  }
});

test('A refused admin request shows a translated message instead of data', async () => {
  const {app} = adminApp({'/api/admin/summary': new Error('Administrator access is required')});
  signIn(app, ADMIN);
  app.run("setLanguage('ru'); setBankView('admin')");
  await settle();
  assert.equal(text(app, 'admNotice'), t(app, 'ru', 'admDenied'));
  assert.equal(app.get('admNotice').className, 'notice show error');
});

// ---------------------------------------------------------------- deposits tab

const PRODUCTS = [{termMonths: 3, rate: 13}, {termMonths: 6, rate: 14}, {termMonths: 12, rate: 15}];
const ACTIVE = {reference: 'DP-' + 'A'.repeat(32), principal: 50000, rate: 14, termMonths: 6, status: 'Active', matured: false,
  accrued: 1200.5, expectedInterest: 3490.41, openedAt: '2026-11-01T06:00:00+00:00', maturesAt: '2027-05-01T06:00:00+00:00',
  accountLabel: 'Everyday account', accountNumber: 'KZ•• 8821', payout: null, closedAt: null};

function depositApp(deposits = [], routes = {}) {
  const app = appHarness();
  app.load('deposits.js');
  const api = withApi(app, {
    '/api/deposits/': call => ({...ACTIVE, status: 'Closed', payout: 50000, closedAt: '2026-11-25T10:00:00+00:00', reference: call.url.split('/')[3]}),
    '/api/deposits': call => call.method === 'POST' ? {...ACTIVE, reference: call.body.requestId} :
      {minimum: 1000, products: PRODUCTS, totals: {activePrincipal: 50000, accrued: 1200.5}, deposits},
    ...routes,
  });
  signIn(app, CUSTOMER);
  app.run(`userEmail = 'dias@example.test'; $('userEmail').textContent = 'dias@example.test';
    accounts = [{id: 2, label: 'Everyday account', number: 'KZ•• 8821', name: 'Dias T.', balance: 5000}]; currentId = 2;
    setBankView('deposits')`);
  return {app, api};
}
const submit = app => app.get('depForm').dispatchEvent({type: 'submit', preventDefault() {}});
const posts = api => api.calls.filter(call => call.method === 'POST');

test('The deposit form checks the amount before asking for confirmation', async () => {
  const {app, api} = depositApp();
  await settle();
  app.run("setLanguage('ru')");
  for (const [amount, expected] of [['', t(app, 'ru', 'depEnterAmount')],
    ['500', t(app, 'ru', 'depErrMinimum').replace('{amount}', app.run('money(1000)'))],
    ['6000', t(app, 'ru', 'depTooMuch').replace('{amount}', app.run('money(5000)'))]]) {
    app.get('depAmountInput').value = amount;
    submit(app);
    assert.equal(text(app, 'depNotice'), expected, amount);
    assert.ok(app.get('depConfirm').classList.contains('hidden'));
  }
  assert.deepEqual(posts(api), []);
});

test('Confirming opens the reviewed deposit exactly once, even on a double click', async () => {
  const {app, api} = depositApp();
  await settle();
  const twelve = app.get('depTerms').querySelector('[data-term="12"]');
  app.get('depTerms').dispatchEvent({type: 'click', target: twelve});
  assert.equal(app.get('depTerms').querySelector('[data-term="12"]').getAttribute('aria-checked'), 'true');
  app.get('depAmountInput').value = '2000';
  submit(app);
  assert.deepEqual(posts(api), [], 'Nothing is sent before confirmation');
  assert.ok(text(app, 'depConfirmText').includes(app.run('money(2000)')) && text(app, 'depConfirmText').includes('12'));
  await Promise.all([app.get('depConfirmButton').onclick(), app.get('depConfirmButton').onclick()]);
  await settle();
  assert.equal(posts(api).length, 1);
  const {requestId, ...body} = posts(api)[0].body;
  assert.match(requestId, /^DP-[0-9A-F]{32}$/);
  assert.deepEqual(body, {fromAccountId: 2, amount: '2000', termMonths: 12});
  assert.equal(app.get('depAmountInput').value, '');
  assert.equal(app.get('depNotice').className, 'notice show success');
});

test('A retry after a network error reuses the reference; changed details get a new one', async () => {
  const {app, api} = depositApp([], {'/api/deposits': call => {
    if (call.method === 'POST') throw new Error('Failed to fetch');
    return {minimum: 1000, products: PRODUCTS, totals: {activePrincipal: 0, accrued: 0}, deposits: []};
  }});
  await settle();
  const send = async amount => { app.get('depAmountInput').value = amount; submit(app); await app.get('depConfirmButton').onclick(); await settle(); };
  await send('2000');
  assert.equal(text(app, 'depNotice'), t(app, 'en', 'networkError'));
  await send('2000');
  await send('2500');
  const references = posts(api).map(call => call.body.requestId);
  assert.equal(references[0], references[1], 'The same request must keep its reference so it cannot open twice');
  assert.notEqual(references[1], references[2]);
});

test('Closing early warns that interest is lost and needs a second click', async () => {
  const {app, api} = depositApp([ACTIVE]);
  await settle();
  const items = app.get('depItems');
  const click = selector => items.dispatchEvent({type: 'click', target: items.querySelector(selector)});
  click('[data-dep-close]');
  const warning = t(app, 'en', 'depCloseEarlyWarn').replace('{date}', app.run(`date('${ACTIVE.maturesAt}')`)).replace('{amount}', app.run('money(50000)'));
  assert.ok(items.innerHTML.includes(warning.replaceAll('&', '&amp;')), 'The early-closing warning must be shown');
  click('[data-dep-keep]');
  assert.equal(items.querySelector('[data-dep-confirm-close]'), null, 'Keeping the deposit hides the warning');
  assert.deepEqual(posts(api), []);
  click('[data-dep-close]');
  click('[data-dep-confirm-close]');
  await settle();
  assert.deepEqual(posts(api).map(call => call.url), [`/api/deposits/${ACTIVE.reference}/close`]);
  assert.equal(text(app, 'depNotice'), t(app, 'en', 'depClosedNotice').replace('{amount}', app.run('money(50000)')));
});

test('Deposit texts and terms follow the language without losing the entered amount', async () => {
  const {app} = depositApp([ACTIVE]);
  await settle();
  app.get('depAmountInput').value = '3000';
  for (const language of ['kk', 'ru']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(text(app, 'depTitle'), t(app, language, 'depTitle'));
    assert.equal(text(app, 'depositsTab'), t(app, language, 'depositsTab'));
    assert.ok(app.get('depTerms').innerHTML.includes(t(app, language, 'depMonths').replace('{months}', 6)));
    assert.ok(app.get('depItems').innerHTML.includes(t(app, language, 'depClose')));
  }
  assert.equal(app.get('depAmountInput').value, '3000');
});

test('Signing out clears the deposit tab and ignores a list that arrives afterwards', async () => {
  const {app, api} = depositApp([], {'/api/deposits': 'wait'});
  app.get('depAmountInput').value = '4000';
  app.run('resetBankState()');
  api.waiting[0].resolve({minimum: 1000, products: PRODUCTS, totals: {activePrincipal: 50000, accrued: 0}, deposits: [ACTIVE]});
  await settle();
  assert.equal(app.get('depAmountInput').value, '');
  assert.equal(text(app, 'depOnDeposits'), '—');
  assert.ok(!app.get('depItems').innerHTML.includes(ACTIVE.reference));
});

// ---------------------------------------------------------------- transfers by phone and card

function transferApp(routes) {
  const app = appHarness();
  const api = withApi(app, routes);
  signIn(app, CUSTOMER);
  app.run("accounts = [{id: 2, label: 'Everyday account', number: 'KZ•• 8821', name: 'Dias T.', balance: 5000}]; currentId = 2");
  return {app, api};
}
const lookups = api => api.urls('/api/recipient-lookup').map(url => query(url));

test('A phone transfer checks the recipient after typing stops and sends the typed phone only', async () => {
  const {app, api} = transferApp({'/api/recipient-lookup': {name: 'Amina K.', cardMasked: '4400 •••• •••• 3307', ownAccount: false}});
  app.run("setRecipientMethod('phone')");
  app.get('recipientPhone').value = '8 701 300 33 07';
  app.run('scheduleLookup()');
  assert.equal(text(app, 'recipientPreview'), t(app, 'en', 'recipientChecking'));
  assert.deepEqual(lookups(api), [], 'The lookup waits for a pause in typing');
  app.tick(350);
  await settle();
  assert.deepEqual(lookups(api), [{phone: '+77013003307'}]);
  assert.equal(text(app, 'recipientPreview'), 'Recipient: Amina K. · +77013003307');
  app.get('amount').value = '1500';
  const {body} = app.run('buildTransferRequest()');
  assert.equal(body.recipientPhone, '8 701 300 33 07');
  assert.equal(body.recipientCard, undefined);
  assert.equal(body.toAccountId, undefined);
});

test('Incomplete numbers are not looked up and an outdated answer is ignored', async () => {
  const {app, api} = transferApp({'/api/recipient-lookup': 'wait'});
  app.run("setRecipientMethod('card')");
  for (const value of ['4400 43', '4400 4300 8821 882']) {
    app.get('recipientCard').value = value; app.run('scheduleLookup()'); app.tick(350);
  }
  assert.deepEqual(lookups(api), []);
  app.get('recipientCard').value = '4400 4300 8821 8821'; app.run('scheduleLookup()'); app.tick(350);
  app.get('recipientCard').value = '4400 4300 3307 3307'; app.run('scheduleLookup()'); app.tick(350);
  assert.deepEqual(lookups(api), [{card: '4400430088218821'}, {card: '4400430033073307'}]);
  api.waiting[1].resolve({name: 'Amina K.', cardMasked: '4400 •••• •••• 3307', ownAccount: false});
  await settle();
  api.waiting[0].resolve({name: 'Dias T.', cardMasked: '4400 •••• •••• 8821', ownAccount: false});
  await settle();
  assert.equal(text(app, 'recipientPreview'), 'Recipient: Amina K. · 4400 •••• •••• 3307');
});

test('A recipient that is not found or is the customer is pointed out in the chosen language', async () => {
  const {app} = transferApp({'/api/recipient-lookup': call => {
    if (call.url.includes('8821')) return {name: 'Dias T.', cardMasked: '4400 •••• •••• 8821', ownAccount: true};
    throw new Error('No account was found for this card number');
  }});
  app.run("setLanguage('kk'); setRecipientMethod('card')");
  for (const [card, expected] of [['4400430088218821', t(app, 'kk', 'recipientOwnAccount').replace('{name}', 'Dias T.').replace('{number}', '4400 •••• •••• 8821')],
    ['4400430000000000', t(app, 'kk', 'cardRecipientNotFound')]]) {
    app.get('recipientCard').value = card; app.run('scheduleLookup()'); app.tick(350);
    await settle();
    assert.equal(text(app, 'recipientPreview'), expected);
  }
});

test('Switching the send-by method stops a pending lookup and clears the old preview', async () => {
  const {app, api} = transferApp({'/api/recipient-lookup': {name: 'Amina K.', cardMasked: '', ownAccount: false}});
  app.run("setRecipientMethod('phone')");
  app.get('recipientPhone').value = '+7 701 300 33 07'; app.run('scheduleLookup()');
  app.run("setRecipientMethod('saved')");
  app.tick(1000);
  await settle();
  assert.deepEqual(lookups(api), []);
  assert.ok(app.get('recipientPreview').classList.contains('hidden'));
});

// ---------------------------------------------------------------- language buttons

test('Language buttons translate every tab, remember the choice and mark the pressed button', async () => {
  const app = appHarness();
  app.load('analytics.js'); app.load('deposits.js'); app.load('admin.js');
  withApi(app, {});
  app.bind("document.querySelectorAll('[data-language]').forEach(button => { button.onclick");
  signIn(app, ADMIN);
  const buttons = app.document.querySelectorAll('[data-language]');
  for (const language of ['kk', 'ru', 'en']) {
    buttons.find(button => button.dataset.language === language).onclick();
    assert.equal(app.document.documentElement.lang, language);
    assert.equal(app.storage.get('northstar.language'), language);
    assert.deepEqual(buttons.map(button => button.getAttribute('aria-pressed')), buttons.map(button => String(button.dataset.language === language)));
    for (const [id, key] of [['overviewTab', 'overviewTab'], ['statisticsTab', 'statisticsTab'], ['depositsTab', 'depositsTab'],
      ['adminTab', 'adminTab'], ['depTitle', 'depTitle'], ['admTitle', 'admTitle'], ['auditToggle', 'auditLog']]) {
      assert.equal(text(app, id), t(app, language, key), `${language}: ${id}`);
    }
  }
});

// ---------------------------------------------------------------- admin user management

const MANAGED = [
  {...USERS[0], name: 'Aruzhan S.', blocked: false, blockedAt: null, canDelete: false},
  {...USERS[1], phone: '+77012008821', blocked: false, blockedAt: null, canDelete: false},
  {id: 15, name: 'Erlan <b>S.</b>', email: 'erlan@example.test', phone: null, role: 'customer', createdAt: '2026-12-08T10:00:00+00:00',
   blocked: true, blockedAt: '2026-12-08T11:00:00+00:00', canDelete: true, accounts: []},
];
async function managedApp(routes = {}) {
  const {app, api} = adminApp({'/api/admin/users': call => call.method === 'POST'
    ? {...call.body, id: 16, email: call.body.email || 'dias@example.test', blocked: false, canDelete: true, accounts: []} : MANAGED, ...routes});
  signIn(app, ADMIN);
  app.run("setBankView('admin')");
  await settle();
  return {app, api};
}
const userButton = (app, attribute, id) => app.get('admUsers').querySelector(`[${attribute}="${id}"]`);
const clickUser = (app, attribute, id) => app.get('admUsers').dispatchEvent({type: 'click', target: userButton(app, attribute, id)});
const adminPosts = api => api.calls.filter(call => call.method === 'POST');

test('Each user row offers the allowed actions only: no blocking or deleting yourself, delete only without history', async () => {
  const {app} = await managedApp();
  const users = app.get('admUsers').innerHTML;
  assert.ok(userButton(app, 'data-adm-edit', 1) && !userButton(app, 'data-adm-block', 1) && !userButton(app, 'data-adm-delete', 1),
    'The administrator can edit their own name but not block or delete themselves');
  assert.ok(userButton(app, 'data-adm-block', 2) && !userButton(app, 'data-adm-delete', 2), 'A user with history can only be blocked');
  assert.ok(userButton(app, 'data-adm-unblock', 15) && userButton(app, 'data-adm-delete', 15));
  assert.ok(users.includes(t(app, 'en', 'admOnlyBlock')) && users.includes(`>${t(app, 'en', 'admBlockedPill')}<`));
  assert.ok(users.includes('Erlan &lt;b&gt;S.&lt;/b&gt;') && !users.includes('<b>S.'), 'Names are escaped');
  assert.ok(app.get('admSummary').innerHTML.includes(t(app, 'en', 'admBlockedMeta').replace('{count}', 0)));
});

test('Creating a customer sends the form once and reloads the list', async () => {
  const {app, api} = await managedApp();
  app.get('admNewUser').onclick();
  assert.equal(app.get('admUserForm').classList.contains('hidden'), false);
  assert.equal(app.get('admUPasswordField').classList.contains('hidden'), false);
  app.get('admUName').value = ' Erlan S. '; app.get('admUEmail').value = 'erlan@example.test';
  app.get('admUPhone').value = '+7 701 555 44 33'; app.get('admUPassword').value = 'TemporaryPass1';
  app.get('admURole').value = 'admin'; app.get('admURole').dispatchEvent({type: 'change'});
  const before = api.urls('/api/admin/users').length;
  app.get('admUserForm').dispatchEvent({type: 'submit', preventDefault() {}});
  app.get('admUserForm').dispatchEvent({type: 'submit', preventDefault() {}});
  await settle();
  assert.equal(adminPosts(api).length, 1, 'A double submit creates one user');
  assert.deepEqual(adminPosts(api)[0], {url: '/api/admin/users', method: 'POST', body: {name: 'Erlan S.', phone: '+7 701 555 44 33',
    role: 'admin', email: 'erlan@example.test', password: 'TemporaryPass1'}});
  assert.ok(api.urls('/api/admin/users').length > before + 1, 'The list is read again after the change');
  assert.equal(text(app, 'admUserNotice'), t(app, 'en', 'admCreated').replace('{name}', 'Erlan S.'));
  assert.ok(app.get('admUserForm').classList.contains('hidden'));
});

test('Editing sends name, phone and role only, and the administrator cannot change their own role', async () => {
  const {app, api} = await managedApp();
  clickUser(app, 'data-adm-edit', 2);
  assert.equal(app.get('admUName').value, 'Dias T.');
  assert.equal(app.get('admUEmail').disabled, true);
  assert.ok(app.get('admUPasswordField').classList.contains('hidden'));
  app.get('admUName').value = 'Dias Tulegenov';
  app.get('admUserForm').dispatchEvent({type: 'submit', preventDefault() {}});
  await settle();
  assert.deepEqual(adminPosts(api)[0], {url: '/api/admin/users/2', method: 'POST',
    body: {name: 'Dias Tulegenov', phone: '+77012008821', role: 'customer'}});
  clickUser(app, 'data-adm-edit', 1);
  assert.equal(app.get('admURole').disabled, true);
  assert.ok(text(app, 'admFormHint').includes(t(app, 'en', 'admOwnRole')));
  app.get('admFormCancel').onclick();
  assert.ok(app.get('admUserForm').classList.contains('hidden'));
  assert.equal(adminPosts(api).length, 1, 'Cancel sends nothing');
});

test('Blocking and deleting need a second click, and "keep" sends nothing', async () => {
  const {app, api} = await managedApp();
  clickUser(app, 'data-adm-block', 2);
  assert.ok(app.get('admUsers').innerHTML.includes(t(app, 'en', 'admConfirmBlock').replace('{name}', 'Dias T.')));
  assert.deepEqual(adminPosts(api), []);
  clickUser(app, 'data-adm-keep', 2);
  assert.equal(userButton(app, 'data-adm-confirm', 2), null);
  clickUser(app, 'data-adm-delete', 15);
  clickUser(app, 'data-adm-confirm', 15);
  await settle();
  assert.deepEqual(adminPosts(api).map(call => call.url), ['/api/admin/users/15/delete']);
  assert.equal(text(app, 'admUserNotice'), t(app, 'en', 'admDeletedNotice').replace('{name}', 'Erlan <b>S.</b>'));
});

test('Server refusals are shown in the chosen language and nothing else changes', async () => {
  const {app} = await managedApp({'/api/admin/users/': new Error('This user has money, transfers or deposits. Block the user instead')});
  app.run("setLanguage('kk')");
  clickUser(app, 'data-adm-delete', 15);
  clickUser(app, 'data-adm-confirm', 15);
  await settle();
  assert.equal(text(app, 'admUserNotice'), t(app, 'kk', 'admErrHistory'));
  assert.equal(app.get('admUserNotice').className, 'notice show error');
  assert.equal(userButton(app, 'data-adm-confirm', 15), null, 'The confirmation closes after a refusal');
});

test('Signing out closes the user form and forgets what was typed', async () => {
  const {app} = await managedApp();
  app.get('admNewUser').onclick();
  app.get('admUPassword').value = 'TemporaryPass1';
  app.run('resetBankState()');
  assert.equal(app.get('admUPassword').value, '');
  assert.ok(app.get('admUserForm').classList.contains('hidden'));
});

test('User management texts and the sign-in refusal are translated', async () => {
  const {app} = await managedApp();
  for (const language of ['ru', 'kk', 'en']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(text(app, 'admNewUser'), t(app, language, 'admNewUser'));
    assert.ok(app.get('admUsers').innerHTML.includes(`>${t(app, language, 'admBlock')}<`));
    assert.equal(app.run("systemText('This account is blocked. Contact the bank')"), t(app, language, 'accountBlocked'));
    assert.equal(app.run("auditDetails('Updated Dias T.: name, role.')"),
      t(app, language, 'auditUserUpdatedDetails').replace('{name}', 'Dias T.').replace('{fields}', `${t(app, language, 'fieldName')}, ${t(app, language, 'fieldRole')}`));
    assert.equal(app.run("auditDetails('Blocked Dias T.; signed out and 2 scheduled transfers cancelled.')"),
      t(app, language, 'auditUserBlockedDetails').replace('{name}', 'Dias T.').replace('{count}', 2));
  }
});
