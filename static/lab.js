"use strict";
let audition,
  testing = false,
  reading = false,
  labView = "Audition",
  labEpoch = 0;
function clearLab() {
  audition = undefined;
  testing = false;
  reading = false;
  labEpoch++;
  labView = "Audition";
}
async function labCall(op, data = {}) {
  const epoch = labEpoch,
    res = await send("/lab", { op, id: audition?.id, ...data });
  if (!s || epoch !== labEpoch) throw Error("Session changed.");
  audition = res.run;
}
async function loadLab() {
  if (audition !== undefined || reading || testing) return;
  reading = true;
  try {
    await labCall("read");
    if (page === "Model Lab" && labView === "Audition") render();
  } catch (e) {
    userError(e);
  } finally {
    reading = false;
  }
}
function labPage() {
  const info = s.lab,
    choices = Object.entries(info.models),
    c = s.config;
  const choose = choices.map(([id, m]) => [
    id,
    m.label + (m.ready ? "" : " · setup needed"),
  ]);
  let content = "";
  if (labView === "Connections") {
    const credential = (id, title) =>
      input(
        title + (c[id + "_key"] ? " · saved, leave blank to keep" : ""),
        id + "_key",
        "",
        "password",
        'autocomplete="new-password"',
      ) + (c[id + "_key"] ? check("Remove saved key", "clear_" + id) : "");
    content = `<div class="duo"><form class="panel" id="lab-keys"><h3>Provider access</h3>${notes("Optional. Keys stay in the server’s SQLite database. Protect the database and backups. Use subscription-only keys and disable paid overages before testing.")}${credential("redpill", "RedPill Lite")}${credential("nano", "NanoGPT")}<hr/><h3>Local inference</h3>${input("OpenAI-compatible base URL", "local_url", c.local_url, "url", "required")}${input("Loaded model ID", "local_model", c.local_model)}${credential("local", "Local key if required")}${tiny("Docker users should enter a trusted address reachable from the container. Changing the address clears the old key.")}${submit("Save connections")}</form>
 <div><form class="panel" id="lab-routes"><h3>Use in the estate</h3>${notes("Changing routes affects future replies. No automatic provider switch. Select Settings to use your existing endpoint or scripted mode when it is empty.")}
 ${select("Private & group conversations", "main_route", [["custom", "Settings · " + (c.text_model || "Scripted")], ...choose], c.main_route)}
 ${select("Estate decisions and background dialogue", "estate_route", [["main", "Same as conversations"], ["off", "No model calls"], ...choose], c.estate_route)}
 ${tiny("Enable resident decisions in House life. Background dialogue has its own switch in Settings. Changing the estate model turns off AI decisions until you enable them again.")}
 ${submit("Apply routes")}${B("House settings", "nav", "Settings")}</form>
 ${panel("Available builds", choices.map(([, m]) => `<div class="line"><b>${h(m.label)}</b><div>${tiny(m.model || "Enter your loaded ID")}</div></div>`).join(""))}</div></div>`;
  } else if (labView === "Scenarios") {
    content = `<div class="grid">${Object.entries(info.cases)
      .map(([id, [title, task]]) =>
        panel(
          h(title),
          notes(task) +
            (id === "recall"
              ? tiny(
                  "One completion following 100 synthetic pairs. The flower appears in pair 1 and corrections in pair 49. This is a retrieval test.",
                )
              : ""),
        ),
      )
      .join("")}</div>`;
  } else if (audition) content = labResults();
  else if (audition === undefined) content = empty("Opening the comparison…");
  else {
    const suites = [
      ["quick", "Quick · 4 scenes"],
      ["agent", "Continuity · 3 checks"],
      ["dynamics", "D/s dynamics · 4 scenes"],
      ["full", "Core · 8 scenes"],
    ];
    const ready = choices.filter(([, m]) => m.ready);
    const initial = info.models["nano-deep"].ready
      ? ["nano-kimi", "nano-deep"]
      : ["red-kimi", "red-deep"];
    content = `<div class="duo"><div>${panel("First visit", `<div class="labCover">${meta("Practice · offline")}<h2>The second cue</h2><p>Elena has learned a different signal. Does she remember when you give her the old one?</p><div class="row wraprow">${B("Try a blind demo", "lab-demo", "", "gold")}${B("D/s demo", "lab-demo", "dynamics")}</div></div>${notes("Compare scripted examples across eight core scenes or four D/s scenes. The examples illustrate scoring and do not represent any AI model.")}`)}
 <div class="mt">${panel("Reading the results", notes("Rate each response from 1 to 5 for voice, initiative and continuity. Reveal identities when you finish. Mechanical checks count format and specific details. You judge the writing.") + tiny("Trials use fixed fictional prompts only. No saved chats, artwork, device commands or estate changes."))}</div></div>
 <form class="panel" id="lab-start"><h3>Live audition</h3>${select("Scenario set", "suite", suites, "quick")}${ready.length ? ready.map(([id, m]) => check(h(m.label), id, initial.includes(id) || ready.length === 1)).join("") : notes("Add a RedPill or NanoGPT key, or connect a local server such as Glimmer.")}
 ${B("Manage connections", "lab-tab", "Connections")}${ready.length ? tiny("Select up to six models. One request per model per scenario, up to 1,024 output tokens each. Some reasoning models can exhaust that limit before answering.") + submit("Review request count") : ""}</form></div>`;
  }
  return `<div class="lab">${section("Model Lab", '<a class="report" href="/static/comparison.html" target="_blank" rel="noopener">Research & budget ↗</a>')}${tabs(["Audition", "Connections", "Scenarios"], labView, "lab-tab")}<div class="row wraprow labTags">${badge("Chat · " + (info.active || "Scripted"))}${badge("Estate · " + (s.background ? info.background || "Scripted" : "Background off"))}</div>${content}</div>`;
}
function labResults() {
  const a = audition,
    rows = a.results,
    running = a.status === "running",
    list = [...new Set(a.order.map((x) => x.label))];
  const summaries = list
    .map((l) => {
      const rr = rows.filter((x) => x.label === l && !x.error),
        scores = rr.map((r) => r.rating).filter(Boolean),
        checks = rr.flatMap((r) => Object.values(r.checks)),
        times = rr
          .map((r) => r.seconds)
          .filter((t) => typeof t === "number")
          .sort((a, b) => a - b);
      const mid = Math.floor(times.length / 2),
        median = times.length
          ? (times.length % 2
              ? times[mid]
              : (times[mid] + times[mid - 1]) / 2
            ).toFixed(2) + " s"
          : "—";
      return `<article class="panel"><div class="spread"><h3>Writer ${l}</h3>${badge(scores.length ? (scores.reduce((x, y) => x + y, 0) / scores.length).toFixed(1) + " / 5" : "Unrated")}</div>${a.revealed ? notes(a.targets[l]) : ""}<div class="row wraprow">${tiny(`${scores.length} rated · ${checks.filter(Boolean).length}/${checks.length} checks${a.demo ? "" : " · " + median + " median"}`)}</div></article>`;
    })
    .join("");
  const order = [...new Set(a.order.map((j) => j.case))];
  return `<div class="spread wraprow">${meta((a.demo ? "Scripted demo" : "Live audition") + " · " + a.status + " · " + rows.length + " / " + a.order.length)}<div class="row wraprow">${running ? B("Stop audition", "lab-stop", "", "stop") + (!testing ? B("Continue", "lab-continue") : "") : (!a.revealed ? B("Reveal identities", "lab-reveal", "", "gold") : "") + B("Export JSON", "lab-export") + B("New audition", "lab-delete")}</div></div>
 ${progress((100 * rows.length) / a.order.length)}
 ${a.demo ? notes("Offline examples only. No model performance was measured.") : notes("Times include the entire request. Usage comes from the provider when available. A failed request stops the batch.")}
 <div class="grid">${summaries}</div>
 ${order
   .map((id) => {
     const pair = rows
       .map((x, i) => ({ ...x, i }))
       .filter((x) => x.case === id);
     if (!pair.length) return "";
     return `${section(h(s.lab.cases[id][0]))}${notes(s.lab.cases[id][1])}<div class="grid">${pair
       .map((x) =>
         panel(
           "Writer " + x.label,
           x.error
             ? `<div class="error">${h(x.error)}</div>`
             : `<div class="response">${h(x.reply)}</div>${x.cut ? badge("Reached token limit") : ""}<div class="row wraprow">${Object.entries(
                 x.checks,
               )
                 .map(
                   ([k, b]) =>
                     `<small class="${b ? "pass" : "fail"}">${b ? "✓" : "×"} ${h(k)}</small>`,
                 )
                 .join(
                   "",
                 )}</div>${a.demo ? "" : tiny(`${x.seconds} s · ${x.tokens.prompt_tokens ?? "?"} in · ${x.tokens.completion_tokens ?? "?"} out`)}<div class="row wraprow mt">${[1, 2, 3, 4, 5].map((v) => B(v, "lab-rate", x.i + "-" + v, x.rating === v ? "gold" : "flat", `aria-label="Rate ${v} out of 5"`)).join("")}</div>`,
         ),
       )
       .join("")}</div>`;
   })
   .join("")}`;
}
async function runTrials(begin) {
  if (testing) return;
  testing = true;
  const epoch = labEpoch;
  try {
    if (begin) await labCall("begin", begin);
    while (epoch === labEpoch && audition?.status === "running") {
      if (page === "Model Lab" && labView === "Audition") render();
      await labCall("next", { index: audition.results.length });
    }
  } finally {
    if (epoch === labEpoch) {
      testing = false;
      if (page === "Model Lab" && labView === "Audition") render();
    }
  }
}
async function labForm(k, d) {
  if (k === "lab-start") {
    const routes = Object.keys(s.lab.models).filter((id) => d[id]);
    if (!routes.length || routes.length > 6)
      throw Error("Select one to six models.");
    const count = routes.length * s.lab.suites[d.suite].length;
    if (
      confirm(
        `Send up to ${count} requests to ${routes.map((r) => s.lab.models[r].label).join(", ")}? Your provider may charge for these calls. No retries. Keep this tab open.`,
      )
    )
      await runTrials({ routes, suite: d.suite, confirmed: true });
  } else {
    await act("routes", d);
    toast(k === "lab-keys" ? "Saved. No test calls made." : "Routes applied.");
  }
}
async function labAction(op, v) {
  if (op === "lab-tab") {
    labView = v;
    render();
    return;
  }
  if (op === "lab-demo") return runTrials({ demo: true, suite: v || "full" });
  if (op === "lab-continue") return runTrials();
  if (op === "lab-export") {
    if (
      !audition.revealed &&
      !confirm(
        "This export will be anonymous. Reveal identities first if you want the model names included. Continue?",
      )
    )
      return;
    return download("Devotion-audition-" + audition.id + ".json", {
      ...audition,
      scenarios: s.lab.cases,
      version: s.release,
    });
  }
  if (
    op === "lab-delete" &&
    !confirm(
      "Delete the current results and start fresh? Export first to keep a copy.",
    )
  )
    return;
  if (op === "lab-rate") {
    const [index, value] = v.split("-").map(Number);
    await labCall("rate", { index, value });
  } else await labCall(op.slice(4));
  if (page === "Model Lab") render();
}
