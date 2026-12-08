// The admin search box over users, transfers and deposits, run on the real client code.
// Run: node --test tests/test_admin_search_ui.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { appHarness, settle } = require('./helpers/app_harness.cjs');

const ADMIN = {name: 'Aruzhan S.', email: 'aruzhan@example.test', role: 'admin'};
const RESULT = query => ({
  query, limit: 10,
  users: {total: 12, items: [{id: 2, name: '<i>Dias T.</i>', email: 'dias@example.test', phone: '+77012008821', role: 'customer',
    blocked: true, canDelete: false, accounts: [{label: 'Everyday account', number: 'KZ•• 8821', cardMasked: '4400 •••• •••• 8821'}]}]},
  transfers: {total: 1, items: [{requestId: 'TR-DE300000000000000000000000000033', from: 'Aruzhan S.', to: 'Ruslan I.', amount: 120000,
    status: 'Completed', description: 'Ноутбук', createdAt: '2026-11-26T07:58:00+00:00'}]},
  deposits: {total: 1, items: [{reference: 'DP-' + 'A'.repeat(32), owner: 'Dias T.', ownerEmail: 'dias@example.test', principal: 2000,
    rate: 14, termMonths: 6, status: 'Active', matured: false, accountNumber: 'KZ•• 8821'}]},
});
const EMPTY = query => ({query, limit: 10, users: {total: 0, items: []}, transfers: {total: 0, items: []}, deposits: {total: 0, items: []}});

// A fake server that records calls; search answers can be held back to test their order.
function searchApp(answer = RESULT) {
  const app = appHarness();
  app.load('admin.js');
  const calls = [], waiting = [];
  app.sandbox.fakeApi = url => {
    calls.push(url);
    if (!url.startsWith('/api/admin/search')) return Promise.resolve(url.includes('transfers') ? {total: 0, offset: 0, pageSize: 50, transfers: []} : url.includes('users') ? [] : {});
    const query = new URLSearchParams(url.split('?')[1]).get('q');
    if (answer === 'wait') return new Promise((resolve, reject) => waiting.push({query, resolve, reject}));
    if (answer instanceof Error) return Promise.reject(answer);
    return Promise.resolve(answer(query));
  };
  app.sandbox.signedInUser = ADMIN;
  app.run(`api = url => fakeApi(url); currentUser = signedInUser; syncUserIdentity();
    $('bankView').classList.remove('hidden'); setBankView('admin')`);
  const searches = () => calls.filter(url => url.startsWith('/api/admin/search')).map(url => new URLSearchParams(url.split('?')[1]).get('q'));
  const type = value => { app.get('admFind').value = value; app.get('admFind').dispatchEvent({type: 'input'}); };
  return {app, searches, type, waiting};
}
const results = app => app.get('admFindResults').innerHTML;
const t = (app, language, key) => app.run(`I18N.${language}.${key}`);

test('Typing searches once after a pause and shows users, transfers and deposits together', async () => {
  const {app, searches, type} = searchApp();
  for (const value of ['d', 'di', 'dia', ' dias ']) { type(value); app.tick(100); }
  assert.deepEqual(searches(), [], 'Nothing is sent while the person is typing');
  app.tick(300);
  await settle();
  assert.deepEqual(searches(), ['dias']);
  const html = results(app);
  for (const key of ['admFindUsers', 'admFindTransfers', 'admFindDeposits']) assert.ok(html.includes(t(app, 'en', key)), key);
  assert.ok(html.includes('&lt;i&gt;Dias T.&lt;/i&gt;') && !html.includes('<i>Dias'), 'Names are escaped');
  assert.ok(html.includes(`>${t(app, 'en', 'admBlockedPill')}<`) && html.includes('4400 •••• •••• 8821'));
  assert.ok(html.includes('Ruslan I.') && html.includes('Ноутбук') && html.includes(app.run('money(120000)')));
  assert.ok(html.includes('DP-' + 'A'.repeat(32)) && html.includes(t(app, 'en', 'admDepActive')));
  assert.ok(html.includes(t(app, 'en', 'admFindMore').replace('{shown}', 1).replace('{total}', 12)), 'Says when only the first results are shown');
});

test('One character is not searched and clears earlier results', async () => {
  const {app, searches, type} = searchApp();
  type('dias'); app.tick(300); await settle();
  type('d'); app.tick(300); await settle();
  assert.deepEqual(searches(), ['dias']);
  assert.equal(results(app), '');
});

test('An older answer that arrives late does not replace the newer search', async () => {
  const {app, type, waiting} = searchApp('wait');
  type('aruzhan'); app.tick(300);
  type('dias'); app.tick(300);
  const [older, newer] = waiting;
  newer.resolve(RESULT('dias')); await settle();
  older.resolve({...EMPTY('aruzhan'), users: {total: 1, items: [{id: 1, name: 'Aruzhan S.', email: 'aruzhan@example.test', role: 'admin', accounts: []}]}});
  await settle();
  assert.ok(results(app).includes('Dias T.'));
  assert.ok(!results(app).includes('aruzhan@example.test'));
});

test('No matches and failures are shown in the chosen language', async () => {
  const empty = searchApp(EMPTY);
  empty.app.run("setLanguage('ru')");
  empty.type('zz'); empty.app.tick(300); await settle();
  assert.equal(empty.app.get('admFindResults').innerHTML, `<div class="empty">${t(empty.app, 'ru', 'admFindNone').replace('{query}', 'zz')}</div>`);
  const failing = searchApp(new Error('Failed to fetch'));
  failing.app.run("setLanguage('kk')");
  failing.type('dias'); failing.app.tick(300); await settle();
  assert.ok(results(failing.app).includes(t(failing.app, 'kk', 'admFindError')));
});

test('Changing the language translates the results without searching again', async () => {
  const {app, searches, type} = searchApp();
  type('dias'); app.tick(300); await settle();
  for (const language of ['ru', 'kk']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(app.get('admFindTitle').textContent, t(app, language, 'admFindTitle'));
    assert.equal(app.get('admFind').placeholder, t(app, language, 'admFindPlaceholder'));
    assert.ok(results(app).includes(t(app, language, 'admFindDeposits')) && results(app).includes(t(app, language, 'admDepActive')));
  }
  assert.deepEqual(searches(), ['dias']);
});

test('Signing out clears the search and ignores an answer that arrives afterwards', async () => {
  const {app, type, waiting} = searchApp('wait');
  type('dias'); app.tick(300);
  app.run('resetBankState()');
  waiting[0].resolve(RESULT('dias'));
  await settle();
  assert.equal(app.get('admFind').value, '');
  assert.equal(results(app), '');
});
