// Runs the real client scripts against a small DOM adapter. No server, browser or database is needed.
// Shared by the UI tests; it lives in helpers/ so `node --test tests/*.cjs` does not run it as a test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { webcrypto } = require('node:crypto');

const SRC = path.join(__dirname, '..', '..', 'src');
const read = name => fs.readFileSync(path.join(SRC, name), 'utf8');
const html = read('index.html');
const datePicker = read('date-picker.js');

function appHarness(now = Date.parse('2026-11-25T10:20:59Z')) {
  const elements = [];
  let byId;
  function element(tag, attributes = '', parent = null) {
    const attrs = Object.fromEntries([...attributes.matchAll(/([\w-]+)="([^"]*)"/g)].map(match => [match[1], match[2]]));
    for (const match of attributes.matchAll(/(?:^|\s)([\w-]+)(?=\s|$)/g)) attrs[match[1]] ??= '';
    const classes = new Set((attrs.class || '').split(/\s+/).filter(Boolean));
    let value = attrs.value || '', markup = '', content = '';
    const listeners = new Map();
    const node = {
      id: attrs.id || '', tagName: tag.toUpperCase(), type: attrs.type || '', parent, descendants: [],
      min: attrs.min || '', max: attrs.max || '', minLength: Number(attrs.minlength || 0),
      disabled: 'disabled' in attrs, required: false, checked: false, children: [], dataset: {}, htmlWrites: 0,
      validity: {valid: true, customError: false},
      get willValidate() { return !this.disabled; },
      classList: {
        contains: name => classes.has(name),
        add: name => classes.add(name), remove: name => classes.delete(name),
        toggle(name, on) { if (on ?? !classes.has(name)) classes.add(name); else classes.delete(name); },
      },
      get className() { return [...classes].join(' '); },
      set className(next) { classes.clear(); String(next).split(/\s+/).filter(Boolean).forEach(name => classes.add(name)); },
      get attributes() { return Object.entries(attrs).map(([name, content]) => ({name, value: content})); },
      setAttribute(name, content) { attrs[name] = String(content); },
      getAttribute(name) { return attrs[name]; },
      hasAttribute(name) { return Object.hasOwn(attrs, name); },
      setCustomValidity(message) { this.validationMessage = message; this.validity.customError = Boolean(message); },
      addEventListener(type, listener) {
        if (!listeners.has(type)) listeners.set(type, []);
        listeners.get(type).push(listener);
      },
      dispatchEvent(event) {
        for (const listener of listeners.get(event.type) || []) listener.call(this, { ...event, target: event.target || this });
        return true;
      },
      append(...children) { this.children.push(...children); },
      focus() { document.activeElement = this; this.dispatchEvent({type: 'focus'}); },
      matches(selector) {
        const match = selector.match(/^(\w+)?(?:\[([\w-]+)(?:="([^"]*)")?\])?$/);
        if (!match || (!match[1] && !match[2])) return false;
        return (!match[1] || match[1].toUpperCase() === this.tagName)
          && (!match[2] || (Object.hasOwn(attrs, match[2]) && (match[3] === undefined || attrs[match[2]] === match[3])));
      },
      closest(selector) { for (let item = this; item; item = item.parent) if (item.matches(selector)) return item; return null; },
      querySelector(selector) { return this.querySelectorAll(selector)[0] || null; },
      querySelectorAll(selector) { return this.descendants.filter(item => item.matches(selector)); },
      contains(other) { return other === this || this.descendants.includes(other); },
      get textContent() { return content + this.children.map(child => typeof child === 'string' ? child : child.textContent).join(''); },
      set textContent(next) {
        if (this.contains(document.activeElement) && document.activeElement !== this) document.activeElement = null;
        content = String(next); markup = ''; this.children = []; this.descendants = [];
      },
      get value() { return value; }, set value(next) { value = String(next); },
      get innerHTML() { return markup; }, set innerHTML(next) {
        if (this.contains(document.activeElement) && document.activeElement !== this) document.activeElement = null;
        markup = next; content = ''; this.children = []; this.htmlWrites++;
        // Parsed tags become queryable descendants. Nesting is flattened: each one's parent is this element.
        this.descendants = [...next.matchAll(/<(\w+)\b([^>]*)>/g)].map(match => element(match[1], match[2], this));
        for (const item of this.descendants) if (item.id) byId.set(item.id, item);
        if (tag === 'select' && !this.descendants.some(item => item.tagName === 'OPTION' && item.getAttribute('value') === value)) {
          value = next.match(/<option value="([^"]*)"/)?.[1] || '';
        }
      },
    };
    for (const [name, content] of Object.entries(attrs)) {
      if (name.startsWith('data-')) node.dataset[name.slice(5).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())] = content;
    }
    elements.push(node);
    return node;
  }
  for (const match of html.matchAll(/<(\w+)\b([^>]*)>/g)) element(match[1], match[2]);
  byId = new Map(elements.filter(node => node.id).map(node => [node.id, node]));
  const storage = new Map(), events = [], documentListeners = new Map();
  const document = {
    documentElement: {}, title: '', activeElement: null,
    getElementById: id => byId.get(id), createElement: tag => element(tag),
    addEventListener(type, listener) {
      if (!documentListeners.has(type)) documentListeners.set(type, []);
      documentListeners.get(type).push(listener);
    },
    dispatchEvent(event) {
      events.push(event.type);
      for (const listener of documentListeners.get(event.type) || []) listener(event);
      return true;
    },
    querySelectorAll(selector) {
      if (selector === 'input,select,textarea') return elements.filter(node => ['INPUT','SELECT','TEXTAREA'].includes(node.tagName));
      if (selector === '#authForm input') return ['authName','authPhone','authEmail','authPassword','authPasswordConfirm'].map(id => byId.get(id));
      if (selector === '#passwordResetForm input') return ['newPassword','newPasswordConfirm'].map(id => byId.get(id));
      if (selector === '#passwordResetRequestForm input') return ['resetEmail'].map(id => byId.get(id));
      const attribute = selector.match(/^\[([^\]]+)\]$/)?.[1];
      return attribute ? elements.filter(node => node.getAttribute(attribute) !== undefined) : [];
    },
  };
  // Timers run only when a test advances the clock, so debounced code is checked without waiting.
  let clock = 0, timerId = 0;
  const timers = new Map();
  const sandbox = vm.createContext({
    document, localStorage: {getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value)},
    Date: class extends Date { static now() { return now; } },
    Event: class { constructor(type) { this.type = type; } },
    setTimeout: (callback, delay = 0) => { timers.set(++timerId, {at: clock + delay, callback}); return timerId; },
    clearTimeout: id => timers.delete(id),
    setInterval: () => 0, clearInterval: () => {},  // polling is driven by the tests themselves
    URLSearchParams, crypto: webcrypto,
    MutationObserver: class { observe() {} },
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
  const run = code => vm.runInContext(code, sandbox);
  return {
    get: id => byId.get(id), run, document, storage, events, sandbox,
    // Run part of the real event bindings: from the line containing `first` to the line containing `last`.
    bind(first, last = first) {
      const start = script.lastIndexOf('\n', script.indexOf(first)) + 1, stop = script.indexOf(last, script.indexOf(first));
      assert.ok(start > 0 && stop >= 0, `Binding not found: ${first}`);
      run(script.slice(start, script.indexOf('\n', stop + last.length - 1)));
    },
    load: name => vm.runInContext(read(name), sandbox, {filename: name}),
    tick(ms) {
      clock += ms;
      for (const [id, timer] of [...timers].sort((a, b) => a[1].at - b[1].at)) {
        if (timer.at <= clock && timers.delete(id)) timer.callback();
      }
    },
    pendingTimers: () => timers.size,
  };
}

// Let awaited API answers and the code after them finish.
async function settle(rounds = 8) { for (let i = 0; i < rounds; i++) await new Promise(resolve => setImmediate(resolve)); }

module.exports = {appHarness, settle, read, html};
