// Deterministic DOM-contract fixture for the actual composer, render and submit
// handlers. The separate composer_browser.py exercises full Chromium/HTTP.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const source = name => readFileSync(new URL("../static/" + name, import.meta.url), "utf8");

function fixture() {
  let composer, form, finish, roster = [], sent = [], failures = [];
  const events = {}, body = { id: "body" }, stream = { scrollHeight: 0 };
  const document = {
    activeElement: body,
    addEventListener: (name, handler) => events[name] = handler,
    querySelectorAll: selector => selector === '.roster button[data-op="chat"][data-v]' ? roster : [],
    querySelector: selector => ({
      "#app": app, "#modal": { open: false }, "#message": composer, "#stream": stream,
    })[selector],
  };
  const app = {
    set innerHTML(html) {
      document.activeElement = body;
      const match = html.match(/<textarea[^>]*id="message"[^>]*data-thread="([^"]+)"[^>]*>(.*?)<\/textarea>/s);
      composer = form = undefined;
      roster = [];
      if (!match) return;
      roster = ["elena","jade"].map(id => ({
        id: "roster-" + id, dataset: {v:id,op:"chat"},
        matches: selector => selector === '.roster button[data-op="chat"][data-v]',
        focus(){document.activeElement=this;},
      }));
      composer = {
        id: "message", dataset: { thread: match[1] },
        value: match[2], defaultValue: match[2],
        selectionStart: 0, selectionEnd: 0,
        focus() { document.activeElement = this; },
        setSelectionRange(a, b) { this.selectionStart = a; this.selectionEnd = b; },
      };
      const m = composer;
      form = {
        dataset: {}, classList: { add() {} },
        getAttribute: () => "send", querySelectorAll: () => [],
        querySelector: s => s === "#message" || s === "[name=message]" ? m : null,
        reset() { m.value = m.defaultValue; },
        message: m,
      };
      m.form = form;
    },
  };
  const blank = () => "";
  const sandbox = {
    document, console, FormData: class { constructor(f) { return [["message", f.message.value]]; } },
    lifeLabel: x => x, openLetters: () => [], sceneTools: blank, replyStatus: blank,
    houseLife: blank, rituals: blank, bridgePage: blank, labPage: blank, handyPage: blank,
    mountHandy: blank, sceneRequest: message => ({ message, thread: vm.runInContext("who", ctx) }),
    fetch: async (url, options) => {
      if(options.body)sent.push(JSON.parse(options.body));
      const failed = await new Promise(resolve => finish = resolve);
      if (failed) throw Error("lost response");
      const state = vm.runInContext("({...s, revision: s.revision + 1})", ctx);
      return { status: 200, ok: true, json: async () => ({ state }) };
    },
    setTimeout: () => 0, clearTimeout: blank,
  };
  const ctx = vm.createContext(sandbox);
  vm.runInContext(source("main.js"), ctx);
  vm.runInContext(source("pages.js"), ctx);
  vm.runInContext(source("events.js").replace(/\nboot\(\);\s*$/, ""), ctx);
  vm.runInContext(`home=()=>""; rooms=()=>""; profiles=()=>""; academy=()=>""; bonds=()=>""; studio=()=>""; chronicle=()=>""; settings=()=>""; vault=()=>""; s={revision:1,time:18,jobs:[],people:{elena:{id:"elena",name:"Elena",photos:[],refs:[]},jade:{id:"jade",name:"Jade",photos:[],refs:[]}},chats:{},lab:{},release:"fixture"}; who="elena";page="Messages";render();`, ctx);
  ctx.userError = ex => failures.push(ex.message);
  return {
    value: () => composer.value, focus: () => document.activeElement?.id,
    caret: () => composer.selectionStart, sent, failures,
    type(text, caret = text.length) {
      composer.value = text; composer.focus(); composer.setSelectionRange(caret, caret);
      events.input({ target: composer });
    },
    blur() { document.activeElement = body; },
    rosterFocus(id){roster.find(x=>x.dataset.v===id).focus();},
    nav(page, who = "elena") { vm.runInContext(`page=${JSON.stringify(page)}; who=${JSON.stringify(who)};render()`, ctx); },
    resetStore() { vm.runInContext("drafts = {}; page = 'Messages'; who = 'jade'; app.innerHTML = ''; render()", ctx); },
    submit() { return events.submit({ preventDefault() {}, target: form }); },
    poll() { return vm.runInContext("refresh()",ctx); },
    resolve(failed = false) { finish(failed); },
  };
}

test("restored draft is not reinserted after its send", async () => {
  const f = fixture();
  f.type("Restored fixture"); f.nav("Estate"); f.nav("Messages");
  assert.equal(f.value(), "Restored fixture");
  const pending = f.submit(); f.resolve(); await pending;
  assert.equal(f.sent.length, 1); assert.equal(f.value(), "");
});
test("late success preserves newer text and caret", async () => {
  const f = fixture(); f.type("First fixture");
  const pending = f.submit(); f.type("Next line", 4); f.resolve(); await pending;
  assert.equal(f.value(), "Next line"); assert.equal(f.focus(), "message");
  assert.equal(f.caret(), 4); assert.equal(f.sent.length, 1);
});
test("late success preserves both drafts and does not steal focus", async () => {
  const f = fixture(); f.type("Submitted fixture");
  const pending = f.submit(); f.type("Unsent origin");
  f.nav("Messages", "jade"); f.type("Unsent destination"); f.blur();
  f.resolve(); await pending;
  assert.equal(f.value(), "Unsent destination"); assert.equal(f.focus(), "body");
  f.nav("Messages", "elena"); assert.equal(f.value(), "Unsent origin");
  assert.equal(f.sent.length, 1);
});
test("a lost response preserves the draft and does not retry", async () => {
  const f = fixture(); f.type("Possibly delivered");
  const pending = f.submit(); f.resolve(true); await pending;
  assert.equal(f.value(), "Possibly delivered"); assert.equal(f.sent.length, 1);
  assert.deepEqual(f.failures, ["lost response"]);
});

test("editing back to identical submitted text is still a new draft", async () => {
  const f = fixture(); f.type("Same line");
  const pending = f.submit(); f.type("Edited"); f.type("Same line");
  f.resolve(); await pending;
  assert.equal(f.value(), "Same line"); assert.equal(f.sent.length, 1);
});
test("a late completion cannot mutate a replaced draft store", async () => {
  const f = fixture(); f.type("Old session draft");
  const pending = f.submit(); f.resetStore(); f.type("New session draft", 2);
  f.resolve(); await pending;
  assert.equal(f.value(), "New session draft"); assert.equal(f.caret(), 2);
  assert.equal(f.sent.length, 1);
});

test("late chat success restores the same focused roster control after repaint", async () => {
  const f=fixture();f.type("Submitted");const pending=f.submit();
  f.nav("Messages","jade");f.type("Unsent destination");f.rosterFocus("jade");
  assert.equal(f.focus(),"roster-jade");f.resolve();await pending;
  assert.equal(f.value(),"Unsent destination");
  assert.equal(f.focus(),"roster-jade");
});

test("normal state polling restores a focused roster control", async()=>{
  const f=fixture();f.rosterFocus("jade");const pending=f.poll();
  f.resolve();await pending;assert.equal(f.focus(),"roster-jade");
});
