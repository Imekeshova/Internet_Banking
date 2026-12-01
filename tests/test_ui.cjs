// Dependency-free localization checks. Run: node --test tests/test_ui.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'src', 'index.html'), 'utf8');
const analytics = fs.readFileSync(path.join(__dirname, '..', 'src', 'analytics.js'), 'utf8');
const datePicker = fs.readFileSync(path.join(__dirname, '..', 'src', 'date-picker.js'), 'utf8');
const catalogBlock = html.match(/\/\/ i18n-catalog:start([\s\S]*?)\/\/ i18n-catalog:end/);
assert.ok(catalogBlock, 'The translation catalog must have an isolated test boundary');
const context = vm.createContext({});
vm.runInContext(`${catalogBlock[1]}\nglobalThis.catalog = I18N;`, context);
const analyticsCatalog = analytics.match(/\/\/ analytics-catalog:start([\s\S]*?)\/\/ analytics-catalog:end/);
assert.ok(analyticsCatalog, 'Analytics translations must also have a test boundary');
vm.runInContext(analyticsCatalog[1], context);
const deposits = fs.readFileSync(path.join(__dirname, '..', 'src', 'deposits.js'), 'utf8');
const depositsCatalog = deposits.match(/\/\/ deposits-catalog:start([\s\S]*?)\/\/ deposits-catalog:end/);
assert.ok(depositsCatalog, 'Deposit translations must also have a test boundary');
vm.runInContext(depositsCatalog[1], context);
const admin = fs.readFileSync(path.join(__dirname, '..', 'src', 'admin.js'), 'utf8');
const adminCatalog = admin.match(/\/\/ admin-catalog:start([\s\S]*?)\/\/ admin-catalog:end/);
assert.ok(adminCatalog, 'Admin translations must also have a test boundary');
vm.runInContext(adminCatalog[1], context);
const catalog = context.catalog;
const keys = Object.keys(catalog.en).sort();
const parameters = text => [...new Set([...text.matchAll(/\{(\w+)\}/g)].map(m => m[1]))].sort();

test('English, Russian and Kazakh have the same nonempty translation keys', () => {
  assert.deepEqual(Object.keys(catalog).sort(), ['en', 'kk', 'ru']);
  for (const [language, messages] of Object.entries(catalog)) {
    assert.deepEqual(Object.keys(messages).sort(), keys, `${language}: missing or extra translations`);
    for (const [key, value] of Object.entries(messages)) {
      assert.equal(typeof value, 'string', `${language}.${key} must be text`);
      assert.ok(value.trim(), `${language}.${key} cannot be empty`);
    }
  }
});

test('Translated messages preserve interpolation parameters', () => {
  for (const key of keys) {
    for (const language of ['ru', 'kk']) {
      assert.deepEqual(parameters(catalog[language][key]), parameters(catalog.en[key]),
        `${language}.${key}: values such as amounts, names or dates would disappear`);
    }
  }
});

test('Russian and Kazakh text survives UTF-8 file writing', () => {
  for (const language of ['ru', 'kk']) {
    for (const [key, value] of Object.entries(catalog[language])) {
      assert.match(value, /[\u0400-\u04ff]/u, `${language}.${key}: translated letters are missing`);
      assert.doesNotMatch(value, /\?{2,}/, `${language}.${key}: text was replaced by question marks`);
    }
  }
  assert.match(catalog.kk.language, /[\u0406\u0456\u049a\u049b\u04d8\u04d9\u04b0\u04b1\u04e8\u04e9]/u);
});

test('Every literal translation key used by markup or JavaScript exists', () => {
  const sources = html + analytics + datePicker + deposits + admin;
  const referenced = [
    ...[...sources.matchAll(/data-i18n(?:-[\w-]+)?="([\w.-]+)"/g)].map(m => m[1]),
    ...[...sources.matchAll(/\bt\(\s*['"]([\w.-]+)['"]/g)].map(m => m[1]),
  ];
  assert.ok(referenced.length > 20, 'Expected the application to reference its catalog');
  for (const key of new Set(referenced)) {
    assert.ok(Object.hasOwn(catalog.en, key), `Unknown translation key: ${key}`);
  }
});

test('Status filtering preserves canonical API values in every language', () => {
  const select = html.match(/<select\b[^>]*id="historyStatus"[^>]*>([\s\S]*?)<\/select>/);
  assert.ok(select, 'History status selector must exist');
  const values = [...select[1].matchAll(/<option\b[^>]*value="([^"]*)"/g)].map(m => m[1]);
  assert.deepEqual(values, ['', 'Pending', 'Completed', 'Failed', 'Scheduled', 'Cancelled']);
});

test('Language switching uses direct accessible buttons and persists selection', () => {
  const languages = [...html.matchAll(/data-language="(en|ru|kk)"/g)].map(m => m[1]);
  assert.deepEqual(languages, ['en', 'ru', 'kk']);
  assert.match(html, /role="group"[^>]*id="languageControl"/);
  assert.match(html, /button\.onclick\s*=\s*\(\)\s*=>\s*setLanguage\(button\.dataset\.language\)/);
  assert.match(html, /button\.setAttribute\('aria-pressed',\s*String\(button\.dataset\.language === language\)\)/);
  assert.doesNotMatch(html, /id="languageSelect"/);
});

test('Inline application scripts parse before reaching the browser', () => {
  for (const match of html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)) {
    new vm.Script(match[1]);
  }
  new vm.Script(analytics);
  new vm.Script(datePicker);
  new vm.Script(admin);
});

// Execute the application's functions against a small DOM adapter. No server,
// installed browser, or real customer database is needed for these regressions.
function appHarness(now = Date.parse('2026-11-25T10:20:59Z')) {
  const elements = [];
  function element(tag, attributes = '') {
    const attrs = Object.fromEntries([...attributes.matchAll(/([\w-]+)="([^"]*)"/g)].map(match => [match[1], match[2]]));
    const classes = new Set((attrs.class || '').split(/\s+/).filter(Boolean));
    let value = attrs.value || '', markup = '', content = '';
    const listeners = new Map();
    const node = {
      id: attrs.id || '', tagName: tag.toUpperCase(), type: attrs.type || '',
      min: attrs.min || '', max: attrs.max || '', minLength: Number(attrs.minlength || 0),
      disabled: false, required: false, children: [], dataset: {}, htmlWrites: 0,
      validity: {valid: true, customError: false},
      get willValidate() { return !this.disabled; },
      classList: {
        contains: name => classes.has(name),
        add: name => classes.add(name), remove: name => classes.delete(name),
        toggle(name, on) { if (on ?? !classes.has(name)) classes.add(name); else classes.delete(name); },
      },
      setAttribute(name, content) { attrs[name] = String(content); },
      getAttribute(name) { return attrs[name]; },
      setCustomValidity(message) { this.validationMessage = message; this.validity.customError = Boolean(message); },
      addEventListener(type, listener) {
        if (!listeners.has(type)) listeners.set(type, []);
        listeners.get(type).push(listener);
      },
      dispatchEvent(event) {
        for (const listener of listeners.get(event.type) || []) listener.call(this, { ...event, target: this });
        return true;
      },
      append(...children) { this.children.push(...children); },
      focus() { document.activeElement = this; this.dispatchEvent({type: 'focus'}); },
      get textContent() { return content + this.children.map(child => typeof child === 'string' ? child : child.textContent).join(''); },
      set textContent(next) {
        if (this.children.includes(document.activeElement)) document.activeElement = null;
        content = String(next); markup = ''; this.children = [];
      },
      get value() { return value; }, set value(next) { value = String(next); },
      get innerHTML() { return markup; }, set innerHTML(next) {
        if (this.children.includes(document.activeElement)) document.activeElement = null;
        markup = next; content = ''; this.children = []; this.htmlWrites++;
        if (tag === 'select') value = next.match(/<option value="([^"]*)"/)?.[1] || '';
      },
    };
    for (const [name, content] of Object.entries(attrs)) {
      if (name.startsWith('data-')) node.dataset[name.slice(5).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())] = content;
    }
    elements.push(node);
    return node;
  }
  for (const match of html.matchAll(/<(\w+)\b([^>]*)>/g)) element(match[1], match[2]);
  const byId = new Map(elements.filter(node => node.id).map(node => [node.id, node]));
  const storage = new Map(), events = [];
  const document = {
    documentElement: {}, title: '', activeElement: null,
    getElementById: id => byId.get(id), createElement: tag => element(tag),
    dispatchEvent: event => events.push(event.type),
    querySelectorAll(selector) {
      if (selector === 'input,select,textarea') return elements.filter(node => ['INPUT','SELECT','TEXTAREA'].includes(node.tagName));
      if (selector === '#authForm input') return ['authName','authPhone','authEmail','authPassword','authPasswordConfirm'].map(id => byId.get(id));
      if (selector === '#passwordResetForm input') return ['newPassword','newPasswordConfirm'].map(id => byId.get(id));
      if (selector === '#passwordResetRequestForm input') return ['resetEmail'].map(id => byId.get(id));
      const attribute = selector.match(/^\[([^\]]+)\]$/)?.[1];
      return attribute ? elements.filter(node => node.getAttribute(attribute) !== undefined) : [];
    },
  };
  const sandbox = vm.createContext({
    document, localStorage: {getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value)},
    Date: class extends Date { static now() { return now; } },
    Event: class { constructor(type) { this.type = type; } },
  });
  vm.runInContext(datePicker, sandbox);
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const setupEnd = script.indexOf("document.querySelectorAll('[data-language]').forEach(button => { button.onclick");
  assert.ok(setupEnd > 0, 'App setup boundary must exist');
  vm.runInContext(script.slice(0, setupEnd), sandbox);
  // The app now declares this helper between event bindings. Function hoisting
  // exposes it to the whole browser script; retain that behavior in this harness.
  if (vm.runInContext('typeof dateFieldValue', sandbox) === 'undefined') {
    const helper = script.slice(setupEnd).match(/  function dateFieldValue\(input\) \{[\s\S]*?\n  \}/);
    assert.ok(helper, 'The real date field helper must exist');
    vm.runInContext(helper[0], sandbox);
  }
  return {get: id => byId.get(id), run: code => vm.runInContext(code, sandbox), document, storage, events};
}

test('Switching language preserves entered transfer data and canonical filter values', () => {
  const app = appHarness();
  app.run("accounts = [{id:1,label:'Everyday account',number:'KZ1',name:'Malika',balance:1000}]; currentId = 1; recipients = [{id:2,name:'Amina',number:'KZ2'},{id:3,name:'Dias',number:'KZ3'}]; renderRecipients();");
  const entered = {amount:'1250.50', description:'На подарок <3', recipient:'3', transferMode:'scheduled', scheduledFor:'2026-11-27T14:30', historyStatus:'Completed'};
  for (const [id, value] of Object.entries(entered)) app.get(id).value = value;
  for (const language of ['ru','kk','en']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(app.document.documentElement.lang, language);
    assert.equal(app.storage.get('northstar.language'), language);
    assert.equal(app.document.title, catalog[language].pageTitle);
    for (const [id, value] of Object.entries(entered)) {
      const actual = id === 'scheduledFor' ? app.run("dateFieldValue($('scheduledFor'))") : app.get(id).value;
      assert.equal(actual, value, `${language}: ${id} changed`);
    }
    const selected = app.document.querySelectorAll('[data-language]').filter(button => button.getAttribute('aria-pressed') === 'true');
    assert.deepEqual(selected.map(button => button.dataset.language), [language]);
  }
  app.run("setLanguage('unsupported')");
  assert.equal(app.document.documentElement.lang, 'en');
});

test('Overview and Statistics tabs expose one selected tab and its matching panel', () => {
  const app = appHarness();
  for (const selected of ['overview', 'statistics', 'overview']) {
    app.run(`setBankView('${selected}')`);
    assert.equal(app.run('currentBankView'), selected);
    for (const view of ['overview', 'statistics']) {
      assert.equal(app.get(`${view}Panel`).classList.contains('hidden'), view !== selected);
      assert.equal(app.get(`${view}Tab`).getAttribute('aria-selected'), String(view === selected));
      assert.equal(app.get(`${view}Tab`).tabIndex, view === selected ? 0 : -1);
    }
  }
  assert.ok(app.events.includes('bankviewchange'), 'Analytics must be notified when its tab becomes visible');
  app.run("setBankView('unknown')");
  assert.equal(app.run('currentBankView'), 'overview');
  assert.equal(app.get('overviewPanel').classList.contains('hidden'), false);
  assert.equal(app.get('statisticsPanel').classList.contains('hidden'), true);
});

test('Switching dashboard tabs preserves form controls, entered data and history filters', () => {
  const app = appHarness();
  const entered = {
    amount:'1250.50', description:'На подарок', recipient:'3', recipientPhone:'+7 701 234 56 78',
    transferMode:'scheduled', scheduledFor:'27/11/2026 14:30',
    historySearch:'Amina', historyStatus:'Completed', historyFrom:'25/11/2026',
    historyTo:'27/11/2026', historyMin:'100', historyMax:'5000',
  };
  const originalControls = new Map();
  for (const [id, value] of Object.entries(entered)) {
    app.get(id).value = value;
    originalControls.set(id, app.get(id));
  }
  const historyWrites = app.get('historyBody').htmlWrites;
  for (const view of ['statistics', 'overview', 'statistics', 'overview']) {
    app.run(`setBankView('${view}')`);
    for (const [id, value] of Object.entries(entered)) {
      assert.equal(app.get(id), originalControls.get(id), `${id}: control was replaced`);
      assert.equal(app.get(id).value, value, `${id}: entered data changed`);
    }
  }
  assert.equal(app.get('historyBody').htmlWrites, historyWrites, 'Tab switching must not rebuild history');
});

test('Language switching translates navigation while keeping the active Statistics tab', () => {
  const app = appHarness();
  app.run("setBankView('statistics')");
  for (const language of ['ru','kk','en']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(app.run('currentBankView'), 'statistics');
    assert.equal(app.get('statisticsPanel').classList.contains('hidden'), false);
    assert.equal(app.get('overviewPanel').classList.contains('hidden'), true);
    assert.equal(app.get('statisticsTab').getAttribute('aria-selected'), 'true');
    assert.equal(app.get('overviewTab').textContent, catalog[language].overviewTab);
    assert.equal(app.get('statisticsTab').textContent, catalog[language].statisticsTab);
    assert.equal(app.get('bankNavigation').getAttribute('aria-label'), catalog[language].bankNavigation);
  }
});

test('Signing in opens Overview and signing out hides and resets bank navigation', async () => {
  const app = appHarness();
  app.run("setBankView('statistics'); showAuth('login')");
  assert.equal(app.run('currentBankView'), 'overview');
  assert.equal(app.get('bankNavigation').classList.contains('hidden'), true);
  app.run("loadAccounts = async () => {}; loadRecipients = async () => {}; loadLimits = async () => {};");
  await app.run("openBank({email:'malika@example.test',name:'Malika',role:'customer'})");
  assert.equal(app.run('currentBankView'), 'overview');
  assert.equal(app.get('bankNavigation').classList.contains('hidden'), false);
  assert.equal(app.get('overviewPanel').classList.contains('hidden'), false);
  app.run("setBankView('statistics'); resetBankState(); showAuth('login')");
  assert.equal(app.run('currentBankView'), 'overview');
  assert.equal(app.get('bankNavigation').classList.contains('hidden'), true);
  assert.equal(app.get('bankView').classList.contains('hidden'), true);
});

test('Immediate transfers disable the hidden scheduled date constraint', () => {
  const app = appHarness();
  app.get('scheduledFor').value = '2020-01-01T00:00';
  app.get('transferMode').value = 'scheduled';
  app.run('renderTransferMode()');
  assert.equal(app.get('scheduledFor').disabled, false);
  assert.equal(app.get('scheduledFor').required, true);
  app.get('transferMode').value = 'now';
  app.run('renderTransferMode()');
  assert.equal(app.get('scheduledFor').disabled, true);
  assert.equal(app.get('scheduledFor').required, false);
  assert.equal(app.get('scheduledField').classList.contains('hidden'), true);
});

test('Earliest selectable scheduled minute meets the backend 30-second lead time', () => {
  for (const seconds of [0, 29, 30, 31, 59]) {
    const now = Date.parse(`2026-11-25T10:20:${String(seconds).padStart(2,'0')}Z`);
    const app = appHarness(now);
    app.run('setScheduledMinimum()');
    const earliest = Date.parse(app.get('scheduledFor').min + ':00+05:00');
    assert.ok(earliest - now >= 30000, `At second ${seconds} the form permits less than 30 seconds`);
    assert.ok(earliest - now < 90000, 'The next valid minute should remain selectable');
  }
});

test('Scheduled audit timestamps use the chosen language without changing UTC+5', () => {
  const app = appHarness();
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    const rendered = app.run("auditDetails('Scheduled 1,250.50 KZT for 2026-11-27 14:30 UTC+5. Reminder: No reminder note.')");
    const expectedDate = app.run("date('2026-11-27T14:30:00+05:00')");
    assert.ok(rendered.includes(expectedDate), `${language}: localized date is missing from ${rendered}`);
    assert.ok(rendered.includes(catalog[language].noReminder));
  }
});

test('Kazakh month names remain readable without browser locale data and roll over at UTC+5', () => {
  const app = appHarness();
  app.run("language = 'kk'");
  assert.equal(app.run("monthName('2026-11-25T16:50:00Z')"), '2026 ж. қараша');
  assert.equal(app.run("date('2026-11-25T16:50:00Z')"), '25 қараша 2026 ж., 21:50 (UTC+5)');
  assert.equal(app.run("monthName('2026-12-31T18:59:59Z')"), '2026 ж. желтоқсан');
  assert.equal(app.run("monthName('2026-12-31T19:00:00Z')"), '2027 ж. қаңтар');
  assert.equal(app.run("date('2026-12-31T19:00:00Z')"), '1 қаңтар 2027 ж., 00:00 (UTC+5)');
  assert.equal(app.run("localDay('2026-12-31T19:00:00Z')"), '2027-01-01');
  assert.equal(app.run("monthName('invalid')"), '—');
});

test('Notices follow terminal transfer status and retranslate their values', () => {
  const app = appHarness();
  app.run("lastTransfer = {requestId:'TR-CHECK',status:'Pending',amount:1000,to:'Amina'}; notice($('notice'), () => transferNotice(lastTransfer), () => transferNoticeKind(lastTransfer));");
  assert.equal(app.get('notice').className, 'notice show info');
  for (const [status, kind] of [['Completed','success'], ['Failed','error']]) {
    app.run(`lastTransfer.status = '${status}'; language = 'ru'; renderNotice($('notice'))`);
    assert.equal(app.get('notice').className, `notice show ${kind}`);
    assert.ok(app.get('notice').textContent.includes(catalog.ru['status' + status]));
    assert.ok(app.get('notice').textContent.includes('TR-CHECK'));
  }
});

test('Unchanged polling retains notice buttons and focus while refreshing their callbacks', () => {
  const app = appHarness();
  app.run("globalThis.clicked = ''; notice($('notice'), 'Ready', 'info', [{key:'viewDetails',run:() => globalThis.clicked = 'old'}])");
  const original = app.get('notice').children.find(child => child.tagName === 'BUTTON');
  original.focus();
  app.run("notice($('notice'), 'Ready', 'info', [{key:'viewDetails',run:() => globalThis.clicked = 'current'}]); renderNotice($('notice'))");
  const current = app.get('notice').children.find(child => child.tagName === 'BUTTON');
  assert.equal(current, original, 'Polling must not replace a button under the cursor');
  assert.equal(app.document.activeElement, original);
  current.onclick();
  assert.equal(app.run('globalThis.clicked'), 'current');
});

test('Notice changes preserve focus on the same action and hidden notices can be reopened', () => {
  const app = appHarness();
  app.run("notice($('notice'), msg('requestFailed'), 'error', [{key:'viewDetails',run:() => {}}])");
  const original = app.get('notice').children.find(child => child.tagName === 'BUTTON');
  original.focus();
  app.run("language = 'ru'; renderNotice($('notice'))");
  const translated = app.get('notice').children.find(child => child.tagName === 'BUTTON');
  assert.equal(translated.textContent, catalog.ru.viewDetails);
  assert.equal(app.document.activeElement, translated, 'Translation must retain keyboard focus');
  app.run("hideNotice($('notice')); notice($('notice'), msg('requestFailed'), 'error', [{key:'viewDetails',run:() => {}}])");
  assert.equal(app.get('notice').children.filter(child => child.tagName === 'BUTTON').length, 1);
  assert.equal(app.get('notice').className, 'notice show error');
});

test('Identical history polling keeps the existing table; changes and cleared filters still render', () => {
  const app = appHarness();
  app.run("historyLoaded = true; historyEntries = [{requestId:'TR-POLL',counterparty:'Amina',direction:'outgoing',status:'Scheduled',amount:1000,createdAt:'2026-11-25T10:00:00Z'}]; renderHistory()");
  const history = app.get('historyBody');
  const firstWrites = history.htmlWrites;
  app.run('renderHistory()');
  assert.equal(history.htmlWrites, firstWrites, 'Polling must not detach history action buttons');
  app.run("setLanguage('en')");
  assert.ok(history.innerHTML.includes('TR-POLL'), 'Selecting the current language must retain the rendered table');
  app.run("historyEntries[0].status = 'Completed'; renderHistory()");
  assert.equal(history.htmlWrites, firstWrites + 1);
  assert.ok(history.innerHTML.includes('Completed'));
  app.get('historySearch').value = 'no match';
  app.run('renderHistory()');
  assert.equal(history.textContent, catalog.en.noMatches);
  app.get('historySearch').value = '';
  app.run('renderHistory()');
  assert.ok(history.innerHTML.includes('TR-POLL'), 'Clearing filters must restore the table');
});

test('Backend limit and scheduled-transfer errors translate without losing values', () => {
  const app = appHarness();
  const cases = [
    ['Minimum transfer is 100.00 KZT', "t('minimumTransfer', {amount:money(100)})"],
    ['Maximum per transfer is 500,000.00 KZT', "t('maximumTransfer', {amount:money(500000)})"],
    ['Daily transfer limit is 1,000,000.00 KZT. Remaining today: 249,999.50 KZT', "t('dailyExceeded', {limit:money(1000000), remaining:money(249999.50)})"],
    ['This transfer is already completed and cannot be cancelled', "t('cannotCancel', {status:statusText('Completed')})"],
    ['Insufficient funds at scheduled time', "t('insufficientScheduled')"],
    ['This transfer reference is already in use', "t('referenceUsed')"],
  ];
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    for (const [message, expected] of cases) {
      assert.equal(app.run(`systemText(${JSON.stringify(message)})`), app.run(expected), `${language}: ${message}`);
    }
  }
});

test('Existing input validation changes language without changing the entered amount', () => {
  const app = appHarness();
  const amount = app.get('amount');
  amount.value = '10'; amount.min = '100.00';
  amount.validity = {valid:false, customError:false, rangeUnderflow:true};
  app.run("language = 'en'; localizeValidity($('amount'))");
  assert.equal(amount.validationMessage, catalog.en.valueMinimum.replace('{min}','100'));
  app.run("setLanguage('kk')");
  assert.equal(amount.validationMessage, catalog.kk.valueMinimum.replace('{min}','100'));
  assert.equal(amount.value, '10');
});

test('Amount validation is translated on edits and focus before any form submission', () => {
  const app = appHarness();
  app.run('setupValidation()');
  const amount = app.get('amount');
  amount.min = '100.00'; amount.max = '500.00';
  // Native constraint flags are supplied by the browser. Exercise the real
  // listeners with those flags rather than reimplementing browser validation.
  const cases = [
    {value:'10', flag:'rangeUnderflow', event:'input', key:'valueMinimum', parameter:'min', bound:'100'},
    {value:'600', flag:'rangeOverflow', event:'change', key:'valueMaximum', parameter:'max', bound:'500'},
    {value:'100.001', flag:'stepMismatch', event:'focus', key:'validStep'},
  ];
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    for (const item of cases) {
      amount.value = item.value;
      amount.validity = {valid:false, customError:false, [item.flag]:true};
      amount.dispatchEvent({type:item.event});
      const expected = item.parameter
        ? catalog[language][item.key].replace(`{${item.parameter}}`, item.bound)
        : catalog[language][item.key];
      assert.equal(amount.validationMessage, expected, `${language}: ${item.event} must localize immediately`);
      assert.equal(amount.value, item.value);
    }
    amount.value = '125.50';
    amount.validity = {valid:true, customError:true};
    amount.dispatchEvent({type:'input'});
    assert.equal(amount.validationMessage, '', `${language}: fixing the amount must remove the error`);
    assert.equal(amount.validity.customError, false);
  }
});

test('Required and email errors follow the chosen language on focus and typing', () => {
  const app = appHarness();
  app.run('setupValidation()');
  const email = app.get('authEmail');
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    email.value = '';
    email.validity = {valid:false, customError:false, valueMissing:true};
    email.focus();
    assert.equal(email.validationMessage, catalog[language].requiredField);
    email.value = 'invalid-address';
    email.validity = {valid:false, customError:false, typeMismatch:true};
    email.dispatchEvent({type:'input'});
    assert.equal(email.validationMessage, catalog[language].validEmail);
    email.value = 'malika@example.test';
    email.validity = {valid:true, customError:true};
    email.dispatchEvent({type:'change'});
    assert.equal(email.validationMessage, '');
  }
});

test('Changing language translates untouched native errors before their first invalid event', () => {
  const app = appHarness();
  const amount = app.get('amount');
  amount.value = '10'; amount.min = '100.00';
  amount.validity = {valid:false, customError:false, rangeUnderflow:true};
  // No submit, invalid event, or prior custom validation occurred.
  app.run("setLanguage('kk')");
  assert.equal(amount.validationMessage, catalog.kk.valueMinimum.replace('{min}', '100'));
  assert.equal(amount.value, '10');
  app.run("setLanguage('ru')");
  assert.equal(amount.validationMessage, catalog.ru.valueMinimum.replace('{min}', '100'));
});

test('Disabled scheduled fields do not keep validation errors or block immediate transfers', () => {
  const app = appHarness();
  app.run('setupValidation()');
  const scheduled = app.get('scheduledFor');
  app.get('transferMode').value = 'scheduled';
  app.run('renderTransferMode()');
  scheduled.value = '';
  scheduled.validity = {valid:false, customError:false, valueMissing:true};
  scheduled.dispatchEvent({type:'change'});
  assert.equal(scheduled.validationMessage, catalog.en.requiredField);
  app.get('transferMode').value = 'now';
  app.run('renderTransferMode()');
  app.run("setLanguage('kk')");
  scheduled.dispatchEvent({type:'focus'});
  assert.equal(scheduled.willValidate, false);
  assert.equal(scheduled.validationMessage, '');
  assert.equal(scheduled.validity.customError, false);
});

test('Validation boundaries show localized numbers and readable scheduled dates', () => {
  const app = appHarness();
  app.run('setupValidation()');
  const amount = app.get('amount'), scheduled = app.get('scheduledFor');
  for (const [language, decimal] of [['en','100.5'], ['ru','100,5'], ['kk','100,5']]) {
    app.run(`language = '${language}'`);
    amount.value = '10'; amount.min = '100.50';
    amount.validity = {valid:false, customError:false, rangeUnderflow:true};
    amount.dispatchEvent({type:'input'});
    assert.equal(amount.validationMessage, catalog[language].valueMinimum.replace('{min}', decimal));
    app.get('transferMode').value = 'scheduled';
    app.run('renderTransferMode()');
    scheduled.min = '2026-11-27T14:30';
    scheduled.dataset.dateLocale = language;
    scheduled.value = language === 'en' ? '26/11/2026 14:30' : '26.11.2026 14:30';
    scheduled.validity = {valid:true, customError:false};
    scheduled.dispatchEvent({type:'change'});
    const readable = app.run("date('2026-11-27T14:30+05:00')");
    assert.equal(scheduled.validationMessage, catalog[language].dateMinimum.replace('{min}', readable));
    assert.ok(!scheduled.validationMessage.includes('T14:30'), 'The user must not see the raw datetime value');
  }
});

test('Malformed numbers and dates show a helpful translated error before required or step errors', () => {
  const app = appHarness();
  app.run('setupValidation()');
  const amount = app.get('amount'), scheduled = app.get('scheduledFor');
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    amount.value = '';
    amount.validity = {valid:false, customError:false, badInput:true, valueMissing:true};
    amount.dispatchEvent({type:'input'});
    assert.equal(amount.validationMessage, catalog[language].validAmount);
    app.get('transferMode').value = 'scheduled';
    app.run('renderTransferMode()');
    scheduled.dataset.dateLocale = language;
    scheduled.value = language === 'en' ? '31/02/2026 14:30' : '31.02.2026 14:30';
    scheduled.validity = {valid:true, customError:false};
    scheduled.dispatchEvent({type:'input'});
    assert.equal(scheduled.validationMessage, catalog[language].validSchedule);
    scheduled.value = language === 'en' ? '27/11/2026 14:30:25' : '27.11.2026 14:30:25';
    scheduled.validity = {valid:true, customError:false};
    scheduled.dispatchEvent({type:'change'});
    assert.equal(scheduled.validationMessage, catalog[language].validSchedule);
  }
});

test('Localized scheduled text produces the same canonical UTC+5 request value in every language', () => {
  const app = appHarness();
  const scheduled = app.get('scheduledFor');
  assert.equal(scheduled.type, 'text', 'Browser-owned date chrome must not supply the visible placeholder');
  assert.equal(scheduled.dataset.dateKind, 'datetime-local');
  app.get('transferMode').value = 'scheduled';
  app.run('renderTransferMode()');
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    scheduled.dataset.dateLocale = language;
    scheduled.value = language === 'en' ? '27/11/2026 14:30' : '27.11.2026 14:30';
    assert.equal(app.run("dateFieldValue($('scheduledFor'))"), '2026-11-27T14:30');
    app.run("localizeValidity($('scheduledFor'))");
    assert.equal(scheduled.validationMessage, '', `${language}: valid localized schedule rejected`);
    app.run(`setLanguage('${language === 'en' ? 'kk' : 'en'}')`);
    assert.equal(app.run("dateFieldValue($('scheduledFor'))"), '2026-11-27T14:30', 'Language changes must not reinterpret the chosen date');
  }
});

test('Localized history filters compare canonical banking days and include both UTC+5 boundaries', () => {
  const app = appHarness();
  app.run(`historyLoaded = true; historyEntries = [
    {requestId:'TR-BEFORE',createdAt:'2026-11-24T18:59:59Z'},
    {requestId:'TR-START',createdAt:'2026-11-24T19:00:00Z'},
    {requestId:'TR-END',createdAt:'2026-11-25T18:59:59Z'},
    {requestId:'TR-AFTER',createdAt:'2026-11-25T19:00:00Z'}
  ].map(entry => ({...entry,counterparty:'Amina',direction:'outgoing',status:'Completed',amount:1000}));`);
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    for (const id of ['historyFrom','historyTo']) {
      const input = app.get(id);
      assert.equal(input.type, 'text');
      input.dataset.dateLocale = language;
      input.value = language === 'en' ? '25/11/2026' : '25.11.2026';
      app.run(`localizeValidity($('${id}'))`);
      assert.equal(input.validationMessage, '');
    }
    app.run('renderHistory()');
    const rendered = app.get('historyBody').innerHTML;
    assert.ok(rendered.includes('TR-START') && rendered.includes('TR-END'), `${language}: current banking day missing`);
    assert.ok(!rendered.includes('TR-BEFORE') && !rendered.includes('TR-AFTER'), `${language}: neighboring day leaked in`);
    app.get('historyFrom').value = ''; app.get('historyTo').value = '';
    app.run('renderHistory()');
    assert.ok(app.get('historyBody').innerHTML.includes('TR-BEFORE'));
    assert.ok(app.get('historyBody').innerHTML.includes('TR-AFTER'));
  }
});

test('Text date controls reject impossible or incomplete dates and enforce canonical schedule limits', () => {
  const app = appHarness();
  const scheduled = app.get('scheduledFor');
  app.run('setupValidation()');
  app.get('transferMode').value = 'scheduled';
  app.run('renderTransferMode()');
  scheduled.min = '2026-11-27T14:30'; scheduled.max = '2027-11-25T15:20';
  for (const language of ['en','ru','kk']) {
    app.run(`language = '${language}'`);
    scheduled.dataset.dateLocale = language;
    for (const raw of ['31/04/2027 14:30', '29/02/2027 14:30', '27/11/2026', '27/11/2026 24:00', '27/11/2026 14:']) {
      scheduled.value = language === 'en' ? raw : raw.replaceAll('/', '.');
      scheduled.dispatchEvent({type:'input'});
      assert.equal(scheduled.validationMessage, catalog[language].validSchedule, `${language}: ${raw} was accepted`);
      assert.ok(!app.run("dateFieldValue($('scheduledFor'))"), 'Invalid display text must not become an API timestamp');
    }
    scheduled.value = language === 'en' ? '25/11/2027 15:21' : '25.11.2027 15:21';
    scheduled.dispatchEvent({type:'change'});
    const bound = app.run("date('2027-11-25T15:20+05:00')");
    assert.equal(scheduled.validationMessage, catalog[language].dateMaximum.replace('{max}', bound));
    scheduled.value = language === 'en' ? '27/11/2026 14:30' : '27.11.2026 14:30';
    scheduled.dispatchEvent({type:'change'});
    assert.equal(scheduled.validationMessage, '', 'Correcting the date must clear the previous error');
    const from = app.get('historyFrom');
    from.dataset.dateLocale = language;
    from.value = language === 'en' ? '29/02/2027' : '29.02.2027';
    from.dispatchEvent({type:'input'});
    assert.equal(from.validationMessage, catalog[language].validDate);
    from.value = language === 'en' ? '29/02/2028' : '29.02.2028';
    from.dispatchEvent({type:'input'});
    assert.equal(from.validationMessage, '', 'Leap-year history dates must be accepted');
    assert.equal(app.run("dateFieldValue($('historyFrom'))"), '2028-02-29');
  }
});

test('Refreshed backend limits immediately revalidate the entered amount', async () => {
  const app = appHarness();
  const amount = app.get('amount');
  amount.value = '500'; amount.min = '100.00'; amount.max = '5000.00';
  Object.defineProperty(amount, 'validity', {get() {
    const rangeUnderflow = Number(this.value) < Number(this.min);
    const rangeOverflow = Number(this.value) > Number(this.max);
    const customError = Boolean(this.validationMessage);
    return {valid:!rangeUnderflow && !rangeOverflow && !customError, rangeUnderflow, rangeOverflow, customError};
  }});
  app.run("language = 'kk'; setupValidation()");
  assert.equal(amount.validationMessage, '');
  app.run("api = async () => ({minimum:1000,maximum:5000,daily:10000,usedToday:0,remainingToday:10000})");
  await app.run('loadLimits()');
  const minimum = new Intl.NumberFormat('kk-KZ').format(1000);
  assert.equal(amount.validationMessage, catalog.kk.valueMinimum.replace('{min}', minimum));
  app.run("api = async () => ({minimum:100,maximum:5000,daily:10000,usedToday:0,remainingToday:10000})");
  await app.run('loadLimits()');
  assert.equal(amount.validationMessage, '');
  assert.equal(amount.value, '500');
});

test('Loading recipient choices clears the initial required error once an option is selected', () => {
  const app = appHarness();
  const recipient = app.get('recipient');
  recipient.value = '';
  Object.defineProperty(recipient, 'validity', {get() {
    const valueMissing = !this.value, customError = Boolean(this.validationMessage);
    return {valid:!valueMissing && !customError, valueMissing, customError};
  }});
  app.run("language = 'kk'; setupValidation()");
  assert.equal(recipient.validationMessage, catalog.kk.requiredField);
  app.run("recipients = [{id:2,name:'Amina',number:'KZ2'}]; renderRecipients()");
  assert.equal(recipient.value, '2');
  assert.equal(recipient.validationMessage, '');
});

test('History and receipts escape user text and retain status and reference', () => {
  const app = appHarness();
  app.run("historyLoaded = true; historyEntries = [{requestId:'TR-SAFE',counterparty:'<img src=x onerror=alert(1)>',to:'<Amina>',recipientNumber:'KZ2',direction:'outgoing',status:'Completed',amount:1250,description:'<script>alert(1)</script>',createdAt:'2026-11-25T10:00:00Z',checkedAt:'2026-11-25T10:00:01Z'}]; renderHistory();");
  const rendered = app.get('historyBody').innerHTML;
  assert.ok(rendered.includes('&lt;img'));
  assert.ok(rendered.includes('&lt;script&gt;'));
  assert.ok(rendered.includes('−'));
  const receipt = app.run('receiptHtml(historyEntries[0])');
  assert.ok(receipt.includes('&lt;Amina&gt;'));
  assert.ok(receipt.includes('TR-SAFE'));
  assert.ok(receipt.includes('Completed'));
  assert.doesNotMatch(receipt, /<script>/);
});

// Transfer confirmation (Kaldybay K.): the form prepares a request, the dialog
// shows that exact snapshot, and only an explicit confirmation calls the API.
function confirmationHarness() {
  const app = appHarness();
  const dialog = app.get('confirmDialog');
  dialog.open = false;
  dialog.showModal = () => { dialog.open = true; };
  dialog.close = () => { if (!dialog.open) return; dialog.open = false; dialog.dispatchEvent({type:'close'}); };
  dialog.addEventListener('close', () => app.run('cancelConfirmation()'));
  app.get('amount').focus = () => {};
  app.run(`globalThis.calls = []; globalThis.ids = 0; makeRequestId = () => 'TR-' + String(++ids).padStart(32, '0'); api = async (url, options = {}) => { calls.push({url, body: options.body ? JSON.parse(options.body) : null}); return url === '/api/transfers' || url === '/api/scheduled' ? {...JSON.parse(options.body), status:'Pending', to:'Amina'} : []; };
    loadAccounts = async () => {}; loadLimits = async () => {};
    accounts = [{id:1,label:'Everyday account',number:'KZ•• 1001',name:'Malika',balance:5000}]; currentId = 1;
    recipients = [{id:2,name:'<Amina>',number:'KZ•• 1042'},{id:3,name:'Dias',number:'KZ•• 2001'}]; renderRecipients(); setRecipientMethod('saved');`);
  return {app, dialog, calls: () => app.run('calls')};
}

test('Submitting the transfer form opens a confirmation and sends nothing yet', () => {
  const {app, dialog, calls} = confirmationHarness();
  app.get('recipient').value = '3'; app.get('amount').value = '1250.50'; app.get('description').value = 'Rent';
  app.run('openConfirmation(buildTransferRequest())');
  assert.equal(dialog.open, true);
  assert.equal(calls().length, 0, 'No API request may be made before confirmation');
  const body = app.get('confirmBody').innerHTML;
  for (const expected of ['Everyday account · KZ•• 1001', 'Dias · KZ•• 2001', app.run('money(1250.50)'), catalog.en.sendNow, 'Rent', app.run('activeRequestId')]) {
    assert.ok(body.includes(expected), `Confirmation is missing ${expected}`);
  }
  assert.equal(app.get('confirmTransfer').textContent, catalog.en.confirmAndSend);
});

test('Confirming sends the reviewed snapshot exactly once, even on a double click', async () => {
  const {app, dialog, calls} = confirmationHarness();
  app.get('recipient').value = '2'; app.get('amount').value = '300'; app.get('description').value = 'Gift';
  app.run('openConfirmation(buildTransferRequest())');
  const reviewed = app.run('JSON.stringify(pendingConfirmation.body)');
  app.get('amount').value = '999999';
  await Promise.all([app.run('sendConfirmedTransfer()'), app.run('sendConfirmedTransfer()')]);
  const sent = calls().filter(call => call.url === '/api/transfers');
  assert.equal(sent.length, 1, 'A double confirmation must not create two transfers');
  assert.equal(JSON.stringify(sent[0].body), reviewed, 'The server must receive what the customer reviewed');
  assert.equal(sent[0].body.amount, '300');
  assert.equal(dialog.open, false);
  assert.equal(app.get('notice').className, 'notice show info');
  assert.equal(app.get('submitButton').disabled, false);
});

test('Going back or pressing Escape cancels without sending and keeps the entered data', () => {
  const {app, dialog, calls} = confirmationHarness();
  app.get('recipient').value = '2'; app.get('amount').value = '450'; app.get('description').value = 'Lunch';
  app.run('openConfirmation(buildTransferRequest())');
  const reference = app.run('activeRequestId');
  dialog.close();
  assert.equal(dialog.open, false);
  assert.equal(calls().length, 0);
  assert.equal(app.run('pendingConfirmation'), null);
  assert.equal(app.get('notice').textContent, catalog.en.confirmCancelled);
  assert.equal(app.get('amount').value, '450');
  assert.equal(app.get('description').value, 'Lunch');
  app.run('sendConfirmedTransfer()');
  assert.equal(calls().length, 0, 'A cancelled confirmation cannot be sent later');
  app.run('openConfirmation(buildTransferRequest())');
  assert.equal(app.run('pendingConfirmation.body.requestId'), reference, 'Nothing was sent, so the same reference stays safe to reuse');
});

test('Scheduled confirmations show the UTC+5 time and reminder, retranslate and escape user text', () => {
  const {app} = confirmationHarness();
  app.get('transferMode').value = 'scheduled'; app.run('renderTransferMode()');
  app.get('recipient').value = '2'; app.get('amount').value = '1000';
  app.get('scheduledFor').value = '27/11/2026 14:30'; app.get('scheduledFor').dataset.dateLocale = 'en';
  app.get('description').value = '<b>utilities</b>';
  app.run('openConfirmation(buildTransferRequest())');
  assert.equal(app.run('pendingConfirmation.endpoint'), '/api/scheduled');
  assert.equal(app.run('pendingConfirmation.body.scheduledFor'), '2026-11-27T14:30');
  for (const language of ['ru', 'kk', 'en']) {
    app.run(`setLanguage('${language}')`);
    const body = app.get('confirmBody').innerHTML;
    assert.ok(body.includes(app.run("date('2026-11-27T14:30+05:00')")), `${language}: scheduled time missing`);
    assert.ok(body.includes(catalog[language].reminderNote));
    assert.ok(body.includes('&lt;Amina&gt;') && body.includes('&lt;b&gt;utilities'), 'User text must be escaped');
    assert.ok(!body.includes('<b>'));
    assert.equal(app.get('confirmTitle').textContent, catalog[language].confirmScheduleTitle);
    assert.equal(app.get('confirmTransfer').textContent, catalog[language].confirmAndSchedule);
  }
});

test('A missing recipient is reported without opening the confirmation; sign-out discards it', () => {
  const {app, dialog, calls} = confirmationHarness();
  app.get('recipient').value = ''; app.get('recipientPhone').value = '';
  const result = app.run('buildTransferRequest()');
  assert.equal(result.error.key, 'chooseRecipientError');
  assert.equal(dialog.open, false);
  app.run("setRecipientMethod('phone')");
  app.get('recipientPhone').value = '+7 701 234 56 78'; app.get('amount').value = '200';
  app.run('openConfirmation(buildTransferRequest())');
  assert.ok(app.get('confirmBody').innerHTML.includes('+7 701 234 56 78'));
  assert.equal(app.run('pendingConfirmation.body.toAccountId'), undefined);
  app.run('resetBankState()');
  assert.equal(dialog.open, false);
  assert.equal(app.run('pendingConfirmation'), null);
  assert.equal(calls().length, 0);
});

test('After a successful transfer, editing and sending again uses a new reference instead of a 409', async () => {
  const {app, calls} = confirmationHarness();
  app.get('recipient').value = '3'; app.get('amount').value = '1000';
  app.run('openConfirmation(buildTransferRequest())');
  await app.run('sendConfirmedTransfer()');
  const first = calls().find(call => call.url === '/api/transfers').body.requestId;
  app.get('amount').value = '2000';
  app.run('openConfirmation(buildTransferRequest())');
  const second = app.run('pendingConfirmation.body.requestId');
  assert.notEqual(second, first, 'The confirmation must not show the already-used reference');
  assert.ok(app.get('confirmBody').innerHTML.includes(second));
  await app.run('sendConfirmedTransfer()');
  const sent = calls().filter(call => call.url === '/api/transfers').map(call => call.body);
  assert.equal(JSON.stringify(sent.map(body => [body.requestId, body.amount])), JSON.stringify([[first, '1000'], [second, '2000']]));
  assert.equal(app.run('lastTransfer.requestId'), second, 'Retry must target the latest transfer');
});

test('After a network error, sending again keeps the same reference so it cannot debit twice', async () => {
  const {app, calls} = confirmationHarness();
  app.run("api = async (url, options = {}) => { calls.push({url, body: JSON.parse(options.body)}); throw new Error('Failed to fetch'); }");
  app.get('recipient').value = '3'; app.get('amount').value = '1000';
  app.run('openConfirmation(buildTransferRequest())');
  await app.run('sendConfirmedTransfer()');
  assert.equal(app.get('notice').className, 'notice show error');
  app.run('openConfirmation(buildTransferRequest())');
  assert.equal(app.run('pendingConfirmation.body.requestId'), calls()[0].body.requestId);
});

test('The transfer form handler only opens the confirmation and never calls the API itself', () => {
  const handler = html.match(/\$\('transferForm'\)\.onsubmit = async event => \{([\s\S]*?)\n  \};/);
  assert.ok(handler, 'Transfer submit handler must exist');
  assert.match(handler[1], /openConfirmation\(request\)/);
  assert.doesNotMatch(handler[1], /\bapi\(/);
  assert.match(html, /\$\('confirmTransfer'\)\.onclick = sendConfirmedTransfer/);
});

test('Suspicious-transfer audit events are translated in every language without losing values', () => {
  const app = appHarness();
  const details = "Risk score 100/100: Amount is 9.5x the customer's average of 10,000.00 KZT; Large amount (150,000.00 KZT) to a new recipient; More than 5 transfers in 10 minutes.";
  for (const language of ['en', 'ru', 'kk']) {
    app.run(`language = '${language}'`);
    const rendered = app.run(`auditDetails(${JSON.stringify(details)})`);
    assert.ok(rendered.includes('100/100'), `${language}: score missing`);
    assert.ok(rendered.includes(app.run('money(10000)')) && rendered.includes(app.run('money(150000)')), `${language}: amounts missing`);
    assert.ok(rendered.includes(app.run("new Intl.NumberFormat(LOCALES[language]).format(9.5)")), `${language}: ratio missing`);
    assert.ok(rendered.includes('5') && rendered.includes('10'), `${language}: burst limits missing`);
    if (language !== 'en') assert.doesNotMatch(rendered, /Risk score|average|new recipient|transfers in/, `${language}: English text left`);
    assert.equal(app.run("AUDIT_ACTIONS['Transfer flagged as suspicious']"), 'auditFlagged');
  }
  app.run("language = 'ru'");
  assert.equal(app.run("riskReason('Some future rule')"), 'Some future rule', 'Unknown reasons must stay readable');
});

test('Only the selected send-by method is used, so a hidden saved recipient never receives money', () => {
  const {app, calls} = confirmationHarness();
  app.get('recipient').value = '3'; app.get('amount').value = '500';
  app.run("setRecipientMethod('phone')");
  assert.equal(app.get('phoneMethodField').classList.contains('hidden'), false);
  assert.equal(app.get('savedMethodField').classList.contains('hidden'), true);
  assert.equal(app.run('buildTransferRequest()').error.key, 'choosePhoneError', 'An empty phone field must not fall back to the hidden list');
  app.run("setRecipientMethod('card')");
  assert.equal(app.run('buildTransferRequest()').error.key, 'chooseCardError');
  assert.equal(app.get('recipientCard').disabled, false);
  assert.equal(app.get('recipientPhone').disabled, true);
  const selected = app.document.querySelectorAll('[data-recipient-method]').filter(button => button.getAttribute('aria-checked') === 'true');
  assert.deepEqual(selected.map(button => button.dataset.recipientMethod), ['card']);
  assert.equal(calls().length, 0);
});

test('Card transfers send only digits and show the checked recipient name for review', () => {
  const {app} = confirmationHarness();
  app.run("setRecipientMethod('card')");
  app.get('recipientCard').value = '4400 4300 8821 8821'; app.get('amount').value = '700';
  app.run("recipientPreview = {key:'card:4400430088218821', state:'found', name:'<Dias T.>', number:'4400 •••• •••• 8821', own:false}");
  app.run('openConfirmation(buildTransferRequest())');
  const body = app.run('JSON.stringify(pendingConfirmation.body)');
  assert.equal(JSON.parse(body).recipientCard, '4400430088218821');
  assert.equal(JSON.parse(body).toAccountId, undefined);
  assert.equal(JSON.parse(body).recipientName, undefined, 'The reviewed name is not sent; the server resolves the card again');
  const confirmation = app.get('confirmBody').innerHTML;
  assert.ok(confirmation.includes('&lt;Dias T.&gt; · 4400 4300 8821 8821'), 'Name and formatted card must be shown, escaped');
  assert.equal(app.run("formatCard('4400430088218821999')"), '4400 4300 8821 8821');
});

test('Recipient preview and card number display are translated and reset on sign-out', () => {
  const app = appHarness();
  app.run("setRecipientMethod('card'); recipientPreview = {key:'card:1', state:'found', name:'Dias T.', number:'4400 •••• •••• 8821', own:false}");
  for (const language of ['ru', 'kk', 'en']) {
    app.run(`setLanguage('${language}')`);
    assert.equal(app.get('recipientPreview').textContent, catalog[language].recipientFound.replace('{name}', 'Dias T.').replace('{number}', '4400 •••• •••• 8821'));
  }
  app.run("recipientPreview = {key:'card:1', state:'error', message:'No account was found for this card number'}; setLanguage('ru')");
  assert.equal(app.get('recipientPreview').textContent, catalog.ru.cardRecipientNotFound);
  app.run("accounts = [{id:1,label:'Everyday account',number:'KZ1',name:'Malika',balance:10,card:'4400 4300 1042 1042',cardMasked:'4400 •••• •••• 1042'}]; currentId = 1; renderAccount()");
  assert.equal(app.get('cardNumber').textContent, '4400 •••• •••• 1042', 'The full card is hidden by default');
  app.run('showFullCard = true; renderAccount()');
  assert.equal(app.get('cardNumber').textContent, '4400 4300 1042 1042');
  assert.equal(app.get('toggleCard').getAttribute('aria-pressed'), 'true');
  app.get('recipientCard').value = '4400 4300 8821 8821';
  app.run('resetBankState()');
  assert.equal(app.run('recipientMethod'), 'phone');
  assert.equal(app.run('showFullCard'), false);
  assert.equal(app.get('recipientCard').value, '');
  assert.equal(app.get('recipientPreview').classList.contains('hidden'), true);
});

test('Admin tab is available to administrators only and closes with the session', () => {
  const app = appHarness();
  for (const role of ['customer', 'admin']) {
    app.run(`currentUser = {name:'A', email:'a@example.test', role:'${role}'}; syncUserIdentity(); setBankView('admin')`);
    assert.equal(app.get('adminTab').classList.contains('hidden'), role !== 'admin', role);
    assert.equal(app.get('adminPanel').classList.contains('hidden'), role !== 'admin', role);
    assert.equal(app.run('currentBankView'), role === 'admin' ? 'admin' : 'overview');
  }
  app.run('resetBankState()');
  assert.ok(app.get('adminTab').classList.contains('hidden'));
  assert.ok(app.get('adminPanel').classList.contains('hidden'));
});

test('Sign-in limit messages are translated in every language without losing values', () => {
  const app = appHarness();
  for (const language of ['en', 'ru', 'kk']) {
    app.run(`language = '${language}'`);
    const expected = (key, values) => Object.entries(values).reduce((text, [name, value]) => text.replace(`{${name}}`, value), catalog[language][key]);
    assert.equal(app.run("systemText('Too many failed sign-in attempts. Try again in 14 min')"), expected('loginBlocked', {minutes: 14}));
    assert.equal(app.run("auditDetails('Sign-in was blocked for 15 minutes after 5 failed attempts.')"), expected('auditLoginBlockedDetails', {minutes: 15, count: 5}));
  }
  assert.equal(app.run("AUDIT_ACTIONS['Sign-in blocked']"), 'auditLoginBlocked');
});
