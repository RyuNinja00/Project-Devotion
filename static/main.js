"use strict";
const $ = (s) => document.querySelector(s),
  app = $("#app"),
  modal = $("#modal");
const h = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (x) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        x
      ],
  );
const icons = {
  "House life": "M2 12h5l3-8 4 16 3-8h5",
  Estate: "M2 21h20M4 21V10l8-7 8 7v11M9 21v-7h6v7M12 8v2",
  Rooms: "M3 4h18v16H3zM12 4v16M3 12h9M12 11h9",
  Residents:
    "M15 21v-2a6 6 0 0 0-12 0v2M9 11a4 4 0 1 0 0-8 4 4 0 1 0 0 8M17 4q6 4 0 7M17 14q5 1 5 7",
  Messages:
    "M21 11C21 16 17 19 12 19H9L3 21L4 16C1 11 3 3 12 3C17 3 21 6 21 11Z M8 11h.1M12 11h.1M16 11h.1",
  Rituals:
    "M3 19h18M12 19v-6M6 3h12l-1 6a5 5 0 0 1-10 0ZM6 5H2q0 6 6 6M18 5h4q0 6-6 6",
  Academy: "M2 6l10-4 10 4-10 5zM6 9v7q6 5 12 0V9M22 6v9",
  Bonds: "M12 21 3 12C-2 4 8 0 12 7C16 0 26 4 21 12Z",
  Studio: "M2 8h5l2-3h6l2 3h5v13H2zM16 14a4 4 0 1 0-8 0 4 4 0 1 0 8 0",
  Chronicle: "M3 6q4-3 9 0 5-3 9 0v14q-4-3-9 0-5-3-9 0zM12 6v14",
  Settings:
    "M4 6h8m4 0h4M4 12h3m4 0h9M4 18h10m4 0h2M16 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M11 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0M18 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0",
  Marinara:
    "M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2",
  "Model Lab": "M9 3h6M10 3v6l-7 11h18L14 9V3M7 14h10",
  Vault: "M3 3h15l3 3v15H3zM7 3v6h9V3M7 21v-7h10v7",
  Moon: "M21 14A9.5 9.5 0 0 1 10 3a9.5 9.5 0 1 0 11 11",
  right: "M5 12h14m-6-6 6 6-6 6",
  next: "M9 6l6 6-6 6",
  plus: "M5 12h14M12 5v14",
  close: "M5 5l14 14M5 19 19 5",
  pin: "M19 10q0 5-7 12-7-7-7-12a7 7 0 1 1 14 0M14 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  Clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2",
  more: "M4 6h16M4 12h16M4 18h16",
  stop: "M5 5h14v14H5z",
  back: "M20 12H4m6 6-6-6 6-6",
  tick: "M3 12l6 6L21 6",
  spark: "M12 2q1 9 10 10-9 1-10 10Q11 13 2 12q9-1 10-10Z",
  Handy: "M2 13h4l3-9 5 16 3-11 2 4h3",
  logout: "M10 4H4v16h6M9 12h12m-5-5 5 5-5 5",
};
const I = (name, n = 18) =>
  `<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name] || icons.spark}"/></svg>`;
const B = (label, op, v = "", kind = "", extra = "") =>
  `<button type="button" class="${kind}" data-op="${op}" data-v="${h(v)}" ${extra}>${label}</button>`;
const btn = (name, label, op, v = "", cl = "") => B(I(name) + label, op, v, cl);
const closeButton = () =>
  B(I("close"), "close", "", "icon", 'aria-label="Close"');
const submit = (t) => `<button class="gold" type="submit">${t}</button>`;
const input = (l, n, v = "", type = "text", attrs = "") =>
  `<label>${l}<input type="${type}" name="${n}" value="${h(v)}" ${attrs}></label>`;
const area = (l, n, v = "", len = 600, req = "") =>
  `<label>${l}<textarea rows="3" name="${n}" maxlength="${len}" ${req}>${h(v)}</textarea></label>`;
const check = (l, n, v = false) =>
  `<label class="check"><input type="checkbox" name="${n}" ${v ? "checked" : ""}>${l}</label>`;
const opts = (items, val) =>
  items
    .map((x) => {
      let [v, l] = Array.isArray(x) ? x : [x, x];
      return `<option value="${h(v)}" ${String(v) === String(val) ? "selected" : ""}>${h(l)}</option>`;
    })
    .join("");
const select = (l, n, items, v) =>
  `<label>${l}<select name="${n}">${opts(items, v)}</select></label>`;
const empty = (t) => `<div class="empty">${h(t)}</div>`;
const panel = (title, content, action = "") =>
  `<section class="panel"><div class="spread"><h3>${title}</h3>${action}</div>${content}</section>`;
const meta = (t) => `<div class="eyebrow">${h(t)}</div>`;
const notes = (t) => `<p class="muted">${h(t)}</p>`;
const tiny = (t) => `<small>${h(t)}</small>`;
const badge = (t) => `<span class="badge">${h(t)}</span>`;
const progress = (n) => `<div class="bar"><i style="width:${n}%"></i></div>`;
const D = (t) => "Day " + (Math.floor(t / 24) + 1),
  T = (t) => String(t % 12 || 12) + ":00 " + (t % 24 >= 12 ? "PM" : "AM"),
  stamp = (t) => D(t) + " · " + T(t);
const rank = (n) =>
  ["Untrained", "Novice", "Apprentice", "Skilled", "Expert", "Mastered"][
    [10, 25, 45, 65, 85].filter((v) => v <= n).length
  ];
const person = (i) => s.people[i],
  people = () => Object.values(s.people),
  P = () => person(who);
const names = () => people().map((r) => [r.id, r.name]);
const pic = (r) =>
  r.photos.find((p) => p.id === r.refs[0])?.src || "/static/crest.svg";
const avatar = (r, n = 40) =>
  `<img class="avatar" alt="${h(r.name)}" width="${n}" height="${n}" src="${pic(r)}">`;
const image = (p, cl = "") =>
  `<img class="${cl}" src="${p.src}" alt="${h(p.label)}" loading="lazy">`;
const section = (label, action = "") =>
  `<div class="spread heading"><h2>${label}</h2>${action}</div>`;
const tabs = (arr, current, op) =>
  `<div class="tabs">${arr.map((x) => B(h(x), op, x, current === x ? "active" : "flat")).join("")}</div>`;
const pick = () =>
  `<div class="pick">${people()
    .map((r) =>
      B(
        avatar(r, 30) + h(r.name),
        "pick",
        r.id,
        who === r.id ? "active" : "flat",
      ),
    )
    .join("")}</div>`;
const roomName = () => s.location;
const groupIds = () =>
  people().filter(
    (p) => p.room === s.location && s.location !== "Private suites",
  );
const pending = () =>
  s.jobs.filter((j) => ["Working", "Queued"].includes(j.status));
const getCard = (id) => P().photos.find((x) => x.id === id);
let s,
  who = "vivian",
  page = "Estate",
  profileTab = "Overview",
  filter = "All",
  thread = "",
  studioTab = "Camera",
  busy = false,
  activeActions = 0,
  sessionEpoch = 0,
  notifyTimer,
  lastRev = -1,
  logType = "All",
  anchor = "",
  showForm = "",
  drafts = {};
// Per-store revision tokens distinguish even an edit back to the same text.
// Replacing drafts on sign-out or restore also invalidates older completions.
const draftRevisions = new WeakMap();
function draftRevision(key) {
  return draftRevisions.get(drafts)?.get(key);
}
function rememberDraft(box, edited = false) {
  if (!box) return;
  const key = box.dataset.thread;
  if (edited || drafts[key] !== box.value || !draftRevision(key)) {
    let versions = draftRevisions.get(drafts);
    if (!versions) draftRevisions.set(drafts, (versions = new Map()));
    versions.set(key, Symbol());
  }
  drafts[key] = box.value;
  return draftRevision(key);
}
const navigation = [
  "Estate",
  "House life",
  "Rooms",
  "Residents",
  "Messages",
  "Rituals",
  "Academy",
  "Bonds",
  "Studio",
  "Chronicle",
  "Handy",
  "Marinara",
  "Model Lab",
  "Vault",
  "Settings",
];
function toast(t) {
  $("#toast").textContent = t;
  $("#toast").classList.add("show");
  clearTimeout(notifyTimer);
  notifyTimer = setTimeout(() => $("#toast").classList.remove("show"), 5000);
}
function openBox(title, content) {
  modal.innerHTML =
    `<div class="spread cap"><h2>${title}</h2>${closeButton()}</div>` + content;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function brand() {
  return `<div class="brand"><img alt="" src="/static/crest.svg"><div><small>PROJECT</small><strong>Devotion</strong></div></div>`;
}
class StaleResponse extends Error {}
function currentSession(epoch) {
  if (epoch !== sessionEpoch) throw new StaleResponse("Session changed.");
}
function nextSession() {
  sessionEpoch++;
  lastRev = -1;
  activeActions = 0;
  busy = false;
}
function login() {
  nextSession();
  leaveHandy(true);
  clearLab();
  scenePicks = {};
  drafts = {};
  disconnectBridge();
  if (modal.open) modal.close();
  s = null;
  app.innerHTML = `<main class="landing"><form id="login" class="login">${brand()}<h1>Welcome home</h1>${notes("A private estate for fictional adults. Sign in to continue.")}${input("Estate password", "password", "", "password", 'required autocomplete="current-password"')}${submit("Enter the estate " + I("right"))}${tiny("Local launch · See the password in the server window.")}</form></main>`;
}
async function send(url, data) {
  const epoch = sessionEpoch;
  let reply;
  try {
    reply = await fetch(
      url,
      data
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Devotion": "1" },
            body: JSON.stringify(data),
          }
        : {
            cache: "no-store",
            headers: { "X-Revision": String(s?.revision ?? -1) },
          },
    );
  } catch (e) {
    currentSession(epoch);
    throw e;
  }
  currentSession(epoch);
  if (reply.status === 401) {
    login();
    throw Error("Sign in to continue.");
  }
  let out;
  try {
    out = await reply.json();
  } catch (e) {
    currentSession(epoch);
    throw e;
  }
  currentSession(epoch);
  if (!reply.ok) throw Error(out.error || "Request failed");
  if (url === "/login") nextSession();
  return out;
}
async function act(action, d = {}, paint = true) {
  if (busy && action !== "stop")
    throw Error("Still saving. Please try again in a moment.");
  const epoch = sessionEpoch;
  activeActions++;
  busy = true;
  try {
    let res = await send("/action", { ...d, action });
    currentSession(epoch);
    if (s && res.state.revision >= s.revision) s = res.state;
    if (paint) render();
    return res.result;
  } finally {
    // A completion from an earlier sign-in cannot release a new save's guard.
    if (epoch === sessionEpoch) {
      activeActions--;
      busy = activeActions > 0;
    }
  }
}
// Capture semantic focus only for the current Messages view. Never select a
// different resident or move focus to the composer when it did not own it.
const rosterControl = '.roster button[data-op="chat"][data-v]';
function captureMessageFocus() {
  if (page !== "Messages" || modal.open) return null;
  const active = document.activeElement;
  if (active?.id === "message")
    return { kind: "composer", thread: active.dataset.thread,
      caret: [active.selectionStart, active.selectionEnd] };
  if (active?.matches?.(rosterControl))
    return { kind: "roster", resident: active.dataset.v };
  return null;
}
function restoreMessageFocus(focus) {
  if (!focus || page !== "Messages" || modal.open) return;
  if (focus.kind === "composer") {
    const box = $("#message");
    if (!box || box.dataset.thread !== focus.thread) return;
    box.focus({ preventScroll: true });
    box.setSelectionRange(...focus.caret);
  } else if (focus.kind === "roster") {
    const target = [...document.querySelectorAll(rosterControl)]
      .find(button => button.dataset.v === focus.resident);
    target?.focus({ preventScroll: true });
  }
}
async function refresh(force = false) {
  const epoch = sessionEpoch,
    old = s?.revision,
    oldPage = page;
  const result = await send("/state");
  currentSession(epoch);
  // A mutation may have installed state without repainting (for example,
  // because its form was closed while the POST completed). An unchanged poll
  // confirms that cached state; it does not certify that the DOM reflects it.
  const next = result.unchanged ? s : result.state;
  if (!next || (s && next.revision < s.revision)) return;
  if (result.unchanged && next.revision === lastRev) return;
  if (!force && page === "Handy" && !next.paused && !s?.paused) return;
  if (!force && (!s || s.revision !== old || oldPage !== page || busy)) return;
  if (
    !force &&
    (next.revision === lastRev ||
      modal.open ||
      (page !== "Messages" &&
        (document.querySelector("main form.dirty") ||
          ["INPUT", "TEXTAREA", "SELECT"].includes(
            document.activeElement?.tagName,
          ))))
  )
    return;
  const focus = captureMessageFocus();
  const thinking = s?.agency?.job;
  const wasPlaying = s?.agency?.run?.state === "Running";
  const previous = s ? new Set(openLetters().map((x) => x.id)) : null;
  const waitingForDraft =
    s?.jobs
      .filter(
        (j) => j.kind === "author" && ["Working", "Queued"].includes(j.status),
      )
      .map((j) => j.id) || [];
  s = next;
  render();
  if (!force && !s.paused && page !== "Handy") {
    const arrived = openLetters().filter(
      (x) => previous && !previous.has(x.id),
    );
    if (arrived.length)
      toast(
        arrived.length === 1
          ? person(arrived[0].who[0]).name +
              " left you an invitation in House life."
          : arrived.length + " new invitations in House life.",
      );
    else if (wasPlaying && s.agency.run.state !== "Running")
      toast(
        "AI run " +
          s.agency.run.state.toLowerCase() +
          " · " +
          s.agency.run.attempts +
          " attempts. See House life.",
      );
    else if (
      thinking &&
      !s.agency.job &&
      !wasPlaying &&
      !(page === "House life" && decisionTab === "Invitations")
    )
      toast(
        s.jobs.find((j) => j.id === thinking)?.status === "Cancelled"
          ? "Decision cancelled. Check the queue or request a fresh choice."
          : "The decision has resolved. Check House life → Decisions.",
      );
    else if (
      s.jobs.some(
        (j) => waitingForDraft.includes(j.id) && j.status === "Complete",
      )
    )
      toast("A new character is ready in Residents → Drafts.");
  }
  restoreMessageFocus(focus);
}
function go(to, id) {
  if (page === "Handy") leaveHandy();
  if (modal.open) modal.close();
  if (id && person(id)) who = id;
  if (!navigation.includes(to)) to = "Estate";
  if (to === "Model Lab" && !testing) audition = undefined;
  page = to;
  filter = "All";
  logType = "All";
  thread = "";
  profileTab = "Overview";
  studioTab = "Camera";
  render();
  window.scrollTo(0, 0);
}
function render() {
  if (!s) return;
  if (!person(who)) who = people()[0].id;
  rememberDraft($("#message"));
  const menu = navigation
    .map(
      (key, j) =>
        (j === 0
          ? meta("Household")
          : key === "Rituals"
            ? meta("Development")
            : key === "Marinara"
              ? meta("System")
              : "") +
        btn(
          key,
          lifeLabel(key),
          "nav",
          key,
          "nav " + (page === key ? "active" : ""),
        ),
    )
    .join("");
  const current = {
    Estate: home,
    "House life": houseLife,
    Rooms: rooms,
    Residents: profiles,
    Rituals: rituals,
    Academy: academy,
    Messages: messages,
    Bonds: bonds,
    Studio: studio,
    Chronicle: chronicle,
    Settings: settings,
    Vault: vault,
    Marinara: bridgePage,
    "Model Lab": labPage,
    Handy: handyPage,
  }[page];
  const time = `<div class="time">${I(s.time % 24 >= 18 || s.time % 24 < 7 ? "Moon" : "Clock")} ${D(s.time)} <b>·</b> ${T(s.time)}</div>`;
  app.innerHTML = `<aside>${brand()}<nav>${menu}</nav><footer>${btn("logout", "Sign out", "logout", "", "flat")}<small>v${s.release}</small></footer></aside><main><header><div class="row">${B(I("more", 23), "menu", "", "icon mobile", 'aria-label="Navigation"')}<span class="crumb">${page}</span></div><div class="row">${pending().length ? B("Working · " + pending().length, "jobs", "", "flat") : ""}${time}${B(s.paused ? "Resume" : I("stop", 15) + " Stop", s.paused ? "resume" : "stop", "", s.paused ? "gold" : "stop")}</div></header><div class="wrap">${s.paused ? '<div class="notice">Session stopped. Simulation and new replies are paused.</div>' : ""}${current()}</div><div class="dock">${["Estate", "Messages", "Academy", "Studio", "more"].map((k) => B(I(k, 20) + (k === "more" ? "More" : k), k === "more" ? "menu" : "nav", k, k === page ? "selected" : "")).join("")}</div></main>`;
  if (page === "Messages") {
    $("#stream").scrollTop = $("#stream").scrollHeight;
  }
  mountHandy();
  if (page === "Model Lab") loadLab();
  document.title = page + " · Project Devotion";
  lastRev = s.revision;
}
function timeline(e) {
  const face = e.who.length ? avatar(person(e.who[0]), 34) : I("spark");
  return B(
    `<span class="eventIcon">${face}</span><span><small>${stamp(e.at)}${e.room ? " · " + h(e.room) : ""}</small><strong>${h(e.title)}</strong><span class="muted">${h(e.body)}</span></span>${I("next", 15)}`,
    "event",
    e.id,
    "timeline",
  );
}
function card(r) {
  return `<article class="person">${B(`<img src="${pic(r)}" alt="${h(r.name)}"><span class="overlay"><small>${h(r.role)}</small><strong>${h(r.name)}</strong></span>`, "profile", r.id, "portrait")}<div class="personBody"><div class="spread"><span class="place">${I("pin", 14)} ${h(r.room)}</span>${B(I("Messages", 17), "chat", r.id, "icon", 'aria-label="Message ' + h(r.name) + '"')}</div>${tiny(r.activity)}</div></article>`;
}
function home() {
  const todo = s.tasks.filter((t) => t.state === "Ready");
  return `<div class="hero"><div>${meta("Your private estate")}<h1>${h(s.name)}</h1><p>${people().length} residents <span>·</span> ${s.speed ? s.speed + "× estate time" : "Manual clock"}</p><div class="row">${btn("Rooms", "Explore rooms", "nav", "Rooms", "gold")}${btn("Clock", "Advance time", "advance", "", "glass")}</div></div></div>
 ${todo.length ? B(I("Academy") + todo.length + " lesson" + (todo.length > 1 ? "s" : "") + " ready for review " + I("right"), "review", todo[0].id, "notice") : ""}
 ${lifeBanner()}
 ${ritualBanner()}
 ${section("In residence", B("View residents " + I("right", 16), "nav", "Residents", "link"))}
 <div class="cast">${people().map(card).join("")}</div>
 <div class="columns homeBottom"><div>${section("Around the estate", B("Chronicle " + I("right", 16), "nav", "Chronicle", "link"))}<div class="panel slim">${s.events.slice(0, 4).map(timeline).join("") || empty("Nothing here yet. Advance the clock.")}</div></div>
 <div>${section("Training desk", B("Academy " + I("right", 16), "nav", "Academy", "link"))}${desk()}</div></div>`;
}
function desk() {
  const open = s.tasks.filter((t) => t.state !== "Approved");
  return panel(
    "Assignments",
    (open
      .slice(0, 3)
      .map((t) =>
        B(
          avatar(person(t.resident), 32) +
            h(person(t.resident).name) +
            " · " +
            h(t.skill) +
            badge(t.state),
          "review",
          t.id,
          "full",
        ),
      )
      .join("") ||
      notes(
        "Set a lesson, choose a mentor and return when practice is complete.",
      )) +
      btn("plus", "New lesson", "lesson", "", "full") +
      `<hr>${meta("Next steps")}${notes("Visit the library for a conversation, or gather two residents and watch how their dynamic changes.")}${btn("Bonds", "Arrange an encounter", "meet", "", "flat")}`,
  );
}
function rooms() {
  let here = groupIds();
  return (
    section("Rooms", btn("Clock", "Advance time", "advance")) +
    `<div class="columns"><section><div class="floor">${Object.entries(s.rooms)
      .map(([name, text]) =>
        B(
          `<strong>${h(name)}</strong><span class="avatars">${people()
            .filter((r) => r.room === name)
            .map((r) => avatar(r, 31))
            .join(
              "",
            )}</span>${s.location === name ? badge("You are here") : ""}`,
          "visit",
          name,
          "room " + (s.location === name ? "active" : ""),
        ),
      )
      .join(
        "",
      )}</div></section><section>${panel(h(s.location), notes(s.rooms[s.location]) + here.map((r) => B(avatar(r) + h(r.name) + tiny(r.activity), "profile", r.id, "full flat")).join("") + (s.location === "Private suites" ? notes("Use a direct message to reach a resident in private.") : `<form id="invite">${select("Invite a resident", "id", names(), who)}${submit("Invite here")}</form>` + btn("Messages", "Join conversation", "group", "", "full") + btn("Bonds", "Arrange an encounter", "meet", "", "full")))}${section("In this room")}${
      s.events
        .filter((e) => e.room === s.location)
        .slice(0, 5)
        .map(timeline)
        .join("") || empty("No recent events here.")
    }</section></div>`
  );
}
function detail(id) {
  const e = s.events.find((e) => e.id === id);
  if (!e) return toast("This event is no longer in the log.");
  openBox(
    h(e.title),
    (e.illustration
      ? image({ src: e.illustration, label: e.title }, "large")
      : "") +
      tiny(stamp(e.at) + " · " + (e.room || e.kind)) +
      `<p>${h(e.body)}</p>` +
      e.lines.map(([i, l]) => bubble(i, l)).join("") +
      (e.choice === "Open"
        ? `<hr>${meta("Your direction")}${notes("Their decision will play out over the next 12 estate hours.")}<div class="row wraprow">${["Collaborate", "Compete", "Privacy"].map((c) => B(c, "choice", id + "|" + c)).join("")}</div>`
        : e.choice
          ? badge(e.choice)
          : "") +
      `<div class="row wraprow mt">${e.who.map((i) => btn("Messages", h(person(i).name), "chat", i)).join("")}${e.who.length ? btn("Studio", "Stage photo", "stage", e.id) : ""}</div>`,
  );
}
function meet() {
  openBox(
    "Arrange an encounter",
    `<form id="meet">${select("First resident", "a", names(), who)}${select("Second resident", "b", names(), names().find(([i]) => i !== who)[0])}${select("Meet in", "room", Object.keys(s.rooms).slice(0, -1), s.location)}${submit("Gather and observe")}</form>`,
  );
}
function chronicle() {
  const events = s.events.filter(
    (e) => logType === "All" || e.kind === logType,
  );
  return (
    section("House chronicle", btn("Clock", "Advance time", "advance")) +
    tabs(
      [
        "All",
        "Ritual",
        "Encounter",
        "Note",
        "Lesson",
        "Practice",
        "Plan",
        "Bond",
        "Decision",
        "Outcome",
        "Studio",
      ],
      logType,
      "logType",
    ) +
    `<div class="panel slim">${events.map(timeline).join("") || empty("No events of this kind yet.")}</div>`
  );
}
function bonds() {
  return (
    section("Relationships", btn("Bonds", "Arrange an encounter", "meet")) +
    notes(
      "Choose a resident to see her connections. Trust, warmth and tension change through encounters. Romance requires both residents to opt in.",
    ) +
    pick() +
    `<div class="grid">${Object.values(s.links)
      .filter((l) => [l.a, l.b].includes(who))
      .map((l) => {
        const q = person(l.a === who ? l.b : l.a);
        return panel(
          `<div class="row">${avatar(q)}${h(q.name)}</div>`,
          tiny(
            l.meetings +
              " encounters · " +
              (l.last < 0 ? "Just introduced" : stamp(l.last)),
          ) +
            ["trust", "warmth", "tension", "spark"]
              .map((k) => metric(k, l[k]))
              .join("") +
            (l.score
              ? badge(
                  "Wagers · " +
                    P().name +
                    " " +
                    l.score[who] +
                    " / " +
                    q.name +
                    " " +
                    l.score[q.id],
                )
              : "") +
            (l.recent?.length
              ? notes(
                  l.recent.map((e) => D(e.at) + " · " + e.title).join(" / "),
                )
              : "") +
            B("Meet together", "pair", q.id, "full"),
          badge(l.stage),
        );
      })
      .join("")}</div>`
  );
}
function metric(k, n) {
  return `<div class="metric"><div class="spread"><span>${h(k)}</span><small>${n}</small></div>${progress(n)}</div>`;
}
