// Neutral request ordering fixtures running the actual main.js implementation.
// The fetch gates model completion order; no network or device is involved.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const src = readFileSync(new URL("../static/main.js", import.meta.url), "utf8");
const events = readFileSync(new URL("../static/events.js", import.meta.url), "utf8");
function fixture() {
  const requests = [], played = [], blank = () => {};
  const element = { innerHTML: "", open: false };
  const ctx = vm.createContext({
    document: { activeElement: null, addEventListener: blank,
      querySelector: x => x === "#message" ? null : element },
    leaveHandy: blank, clearLab: blank, disconnectBridge: blank, scenePicks: {},
    openLetters: () => [], console, played,
    fetch: (url, options) => new Promise((resolve, reject) => requests.push({
      url, options, resolve, reject,
    })),
  });
  vm.runInContext(src, ctx);
  vm.runInContext(events.replace(/\nboot\(\);\s*$/, ""), ctx);
  vm.runInContext('render = () => played.push(s?.revision); s={revision:1,name:"Initial",jobs:[]};', ctx);
  const evaluate = expr => vm.runInContext(expr, ctx);
  const state = (revision, name = "Current") => ({ revision, name, jobs: [] });
  const response = (id, status, body) => requests[id].resolve({
    status, ok: status >= 200 && status < 300, json: async () => body,
  });
  return {
    evaluate, state, response, requests, played,
    start: expr => Promise.resolve(evaluate(expr)).then(
      value => ({ value }), error => ({ error: error.message }),
    ),
    async signIn(revision = 2) {
      evaluate("login()");
      const auth = this.start('send("/login", {password:"fixture"})');
      response(requests.length - 1, 200, {});
      await auth;
      const poll = this.start("refresh(true)");
      response(requests.length - 1, 200, { state: state(revision, "New session") });
      await poll;
    },
    revision: () => evaluate("s?.revision"),
    name: () => evaluate("s?.name"),
    busy: () => evaluate("busy"),
  };
}

test("an old 401 cannot sign out a newer session", async () => {
  const f = fixture(), old = f.start("refresh(true)");
  await f.signIn(5);
  f.response(0, 401, {});
  await old;
  assert.equal(f.name(), "New session");
});
test("an old successful poll cannot repopulate the signed-out screen", async () => {
  const f = fixture(), old = f.start("refresh(true)");
  f.evaluate("login()");
  f.response(0, 200, { state: f.state(3, "Old session") });
  await old;
  assert.equal(f.revision(), undefined);
});
test("an old mutation cannot overwrite new session state or run continuation", async () => {
  const f = fixture(), old = f.start('act("checkpoint", {name:"Fixture"})');
  await f.signIn(5);
  f.response(0, 200, { state: f.state(9, "Old session"), result: "old" });
  const result = await old;
  assert.equal(f.name(), "New session");
  assert.ok(result.error);
});
test("reverse arrival of forced polls cannot lower the current revision", async () => {
  const f = fixture(), a = f.start("refresh(true)"), b = f.start("refresh(true)");
  f.response(1, 200, { state: f.state(4) }); await b;
  f.response(0, 200, { state: f.state(2) }); await a;
  assert.equal(f.revision(), 4);
});
test("an older mutation completion cannot release a newer session's busy guard", async () => {
  const f = fixture(), old = f.start('act("checkpoint", {name:"Old"})');
  await f.signIn(5);
  const fresh = f.start('act("checkpoint", {name:"Fresh"})');
  assert.equal(f.requests.length, 4);
  f.response(0, 200, { state: f.state(3), result: "old" }); await old;
  assert.equal(f.busy(), true);
  f.response(3, 200, { state: f.state(6), result: "fresh" }); await fresh;
  assert.equal(f.busy(), false);
});
test("a current-session 401 still returns to sign-in", async () => {
  const f = fixture(), current = f.start('send("/state")');
  f.response(0, 401, {});
  const result = await current;
  assert.equal(f.revision(), undefined);
  assert.match(result.error, /Sign in/);
});
test("same-session network error is not retried or hidden", async () => {
  const f = fixture(), current = f.start('act("checkpoint", {name:"Fixture"})');
  f.requests[0].reject(Error("network lost"));
  const result = await current;
  assert.equal(result.error, "network lost");
  assert.equal(f.requests.length, 1);
  assert.equal(f.busy(), false);
});

test("a permitted overlapping stop does not release another outstanding save", async () => {
  const f = fixture(), save = f.start('act("checkpoint", {name:"Fixture"})'),
    stop = f.start('act("stop")');
  assert.equal(f.requests.length, 2);
  f.response(1, 200, { state: f.state(4) }); await stop;
  assert.equal(f.busy(), true);
  const blocked = await f.start('act("checkpoint", {name:"Second"})');
  assert.match(blocked.error, /Still saving/);
  assert.equal(f.requests.length, 2);
  f.response(0, 200, { state: f.state(3) }); await save;
  assert.equal(f.busy(), false);
  assert.equal(f.revision(), 4);
});
test("a response body decoded after sign-out is discarded", async () => {
  const f = fixture(), old = f.start("refresh(true)");
  let finish, entered;
  const reading = new Promise(resolve => entered = resolve);
  f.requests[0].resolve({
    status: 200, ok: true, json: () => { entered(); return new Promise(r => finish = r); },
  });
  await reading;
  f.evaluate("login()");
  finish({ state: f.state(3, "Old session") }); await old;
  assert.equal(f.revision(), undefined);
});


test("late transport failure from an earlier session is ignored by the UI", async () => {
  const f = fixture();
  f.evaluate("toast = value => played.push(value)");
  const old = f.start('send("/state").catch(userError)');
  await f.signIn(5);
  const before = [...f.played];
  f.requests[0].reject(Error("old transport error"));
  await old;
  assert.deepEqual(f.played, before);
  assert.equal(f.requests.length, 3);
  assert.equal(f.name(), "New session");
});
