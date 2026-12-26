"use strict";
// All keys leave the input fields on Check. The browser retains a one-use permit.
const HA = {
  tab: Array.from(crypto.getRandomValues(new Uint8Array(16)), (n) =>
    n.toString(16).padStart(2, "0"),
  ).join(""),
  api: null,
  lib: null,
  prefs: null,
  plan: null,
  job: null,
  permit: null,
  serial: 0,
  state: { phase: "Idle", detail: "No motion requested." },
  pending: "",
  preview: 0,
  epoch: 0,
  polling: false,
  next: 0,
  notice: "",
};
const haButton = (op) => $('[data-op="ha-' + op + '"]');
const haField = (name) => $('#haConsole [name="' + name + '"]');
const haLive = () =>
  ["Preparing", "Playing", "Stopping", "Unconfirmed", "Unknown"].includes(
    HA.state.phase,
  ) || HA.pending === "play";
const haOwn = () => !!(HA.permit || HA.job || HA.pending);
const haLib = () => HA.lib || HA.api.STARTER_LIBRARY;
import("/static/plan.js")
  .then((m) => {
    HA.api = m;
    if (s && page === "Handy") render();
  })
  .catch(() => {
    HA.failed = true;
    if (s && page === "Handy") render();
  });
function handyPage() {
  if (s.bridge?.origin)
    return panel(
      "Handy Adaptive",
      notes(
        "Hybrid mode is active. Use the Handy panel inside Marinara for calibration, playback and STOP. Devotion’s second device controller is disabled.",
      ),
    );
  if (!HA.api)
    return empty(
      HA.failed
        ? "Motion engine unavailable. Reload the page."
        : "Loading the Adaptive engine…",
    );
  const r = P(),
    lib = haLib();
  const duo = [["", "Solo"], ...names().filter(([id]) => id !== who)];
  const label = (k) =>
    k.replace(/_/g, " ").replace(/^\w/, (l) => l.toUpperCase());
  const devices = window.isSecureContext
    ? `<div class="haFields" id="haCredentials">
 ${input("Application ID", "appId", "", "password", 'maxlength="256" autocomplete="off" spellcheck="false"')}
 ${input("Connection key", "key", "", "password", 'maxlength="256" autocomplete="off" spellcheck="false"')}
 ${B("Check connection", "ha-check", "", "full")}</div>
 <div id="haVerified" hidden></div>
 <div id="haApproval" hidden>
 ${check("I reviewed this pass, checked the fit and limits, and can reach the physical controls.", "accept")}
 ${B(I("Handy") + " Start live pass", "ha-play", "", "gold full", "disabled")}</div>`
    : notes(
        "Live controls need HTTPS or localhost. You can still prepare and export a preview here.",
      );
  return (
    section(
      "Handy Adaptive",
      btn("Academy", "Teach rhythm", "lessonSkill", "Rhythm"),
    ) +
    pick() +
    `<div id="haConsole"><div class="columns">
 <div>${panel(
   "Motion preview",
   `<div class="haWave"><svg viewBox="0 0 600 100" preserveAspectRatio="none" aria-label="Planned position over time"><polyline id="haTrace" fill="none" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke" points=""/></svg><i id="haHead"></i><span id="haHint">Build a pass to see its rhythm</span></div>
 <div id="haSummary">${tiny("The same pass is used for preview, export and live control.")}</div>
 <div class="row wraprow mt">${B("Build pass", "ha-build", "", "gold")}${B("Preview", "ha-preview", "", "", "disabled")}${B("Export .funscript", "ha-export", "", "flat", "disabled")}</div>
 <hr>
 <fieldset class="haFields" id="haSettings">
 <div class="duo">${select(
   "Pattern",
   "pattern",
   Object.keys(lib.acts).map((k) => [k, label(k)]),
   Object.keys(lib.acts)[0],
 )}${select(
   "Duration",
   "seconds",
   [5, 15, 30, 60].map((n) => [n, n + " seconds"]),
   5,
 )}</div>
 <div class="duo">${select("Partner", "partner", duo, "")}${select(
   "Style",
   "duet",
   [
     ["alternate", "Take turns"],
     ["together", "Blend"],
   ],
   "alternate",
 )}</div>
 <div class="spread">${input("<span>Tempo · <output id='haTempo'>" + r.pace + "</output></span>", "pace", r.pace, "range", "min=10 max=90")}${B("Save tempo", "ha-pace", "", "flat")}</div>
 <div class="haLimits">${input("Low %", "low", 35, "number", "min=0 max=95")}${input("High %", "high", 65, "number", "min=5 max=100")}${input("Cap %/s", "cap", 45, "number", "min=10 max=160")}</div>
 ${check("Reverse the direction", "reverse")}
 ${tiny("Travel and speed are fractions of your existing device range. Leave the device’s physical limits in place.")}
 </fieldset>`,
   badge(HA.lib ? "Trained library" : "Starter library"),
 )}</div>
 <div>${panel("Live control", tiny("Handy REST v3 · Online mode · Firmware 4+") + notes("Check reads the slider without moving it. Start sends one pass to Handy’s service. Keep the physical controls within reach.") + devices + `<hr>${tiny("Checks expire after 60 seconds. Devotion keeps keys in server memory for this check and pass only. Changing pages or hiding the tab requests Stop.")}`)}
 ${panel(h(r.name) + "’s style", metric("Rhythm", r.skills.Rhythm) + notes(HA.api.description(r)) + `<div id="haPartner"></div>`, avatar(r, 36))}
 ${panel("Bring your training", `<fieldset class="haFields" id="haImports">${tiny("Only this tab uses these files. Sign out or reload to clear them.")}${input("Motion library · " + (HA.lib ? Object.keys(HA.lib.acts).length + " acts" : "motion_library.json"), "library", "", "file", 'accept=".json"')}${input("Preferences · " + (HA.prefs ? "Profile loaded" : "handy-profile.json"), "profile", "", "file", 'accept=".json"')}${HA.lib || HA.prefs ? B("Clear imports", "ha-clear", "", "flat") : ""}</fieldset>`)}
 </div></div></div>`
  );
}
function clearPreview(drop = false) {
  cancelAnimationFrame(HA.preview);
  HA.preview = 0;
  if (haButton("preview")) haButton("preview").textContent = "Preview";
  if ($("#haHead")) $("#haHead").style.left = "0%";
  if (drop) {
    HA.plan = null;
    if ($("#haTrace")) {
      $("#haTrace").setAttribute("points", "");
      $("#haHint").hidden = false;
      $("#haSummary").innerHTML = tiny("Build a pass after changing settings.");
      haField("accept") && (haField("accept").checked = false);
    }
  }
}
function mountHandy() {
  if (!document.querySelector("main")) return;
  if (s.paused && haOwn()) leaveHandy();
  $("main").insertAdjacentHTML(
    "afterbegin",
    `<div id="haMonitor" hidden>
 <div><strong id="haPhase"></strong><div id="haDetail" role="status"></div></div>
 <div class="row wraprow">${B("I verified it stopped", "ha-ack", "", "", "hidden")}${B(I("stop", 15) + " Stop Handy", "ha-stop", "", "stop")}</div></div>`,
  );
  if ($("#haConsole")) {
    clearPreview(true);
    haField("duet").disabled = true;
    HA.next = 0;
  }
  haStatus();
}
function haStatus() {
  const bar = $("#haMonitor");
  if (!bar) return;
  const st = HA.state,
    active = haLive(),
    here = page === "Handy";
  bar.hidden = !here && !active && !HA.job;
  if (bar.hidden) return;
  const name =
    HA.pending === "play"
      ? "Starting"
      : HA.pending === "check"
        ? "Checking"
        : st.phase;
  bar.classList.toggle("haAlert", active);
  $("#haPhase").textContent =
    "Handy · " +
    name +
    (st.duration && active
      ? " · " +
        (st.elapsed / 1000).toFixed(1) +
        " / " +
        (st.duration / 1000).toFixed(1) +
        " s"
      : "");
  const detail = HA.notice || st.detail;
  if ($("#haDetail").textContent !== detail)
    $("#haDetail").textContent = detail;
  haButton("ack").hidden = st.phase !== "Unconfirmed";
  if (!$("#haConsole")) return;
  const lock = active || !!HA.pending;
  $("#haSettings").disabled = lock;
  $("#haImports").disabled = lock || !!HA.permit;
  haButton("build").disabled = lock;
  haButton("preview").disabled = lock || !HA.plan;
  haButton("export").disabled = lock || !HA.plan;
  if (!$("#haCredentials")) return;
  $("#haCredentials").hidden = active || !!HA.permit;
  $("#haVerified").hidden = !st.firmware;
  if (st.firmware)
    $("#haVerified").textContent =
      `Firmware ${st.firmware}${st.update ? " · Update available" : ""} · Global range ${st.stroke.map((v) => Math.round(100 * v) + "%").join("–")} · Start ${st.position}%`;
  haButton("check").disabled = lock || !!s.paused || st.phase !== "Idle";
  const verified = !!HA.permit && st.phase === "Checked";
  $("#haApproval").hidden = !verified || !HA.plan;
  const plan = HA.plan,
    inside = plan && plan.low <= st.position && plan.high >= st.position;
  haButton("play").disabled =
    !verified || lock || !haField("accept").checked || !inside || s.paused;
  if (verified && !inside)
    $("#haDetail").textContent = plan
      ? "Slider outside the preview range. Reposition while stopped, then check again."
      : "Check complete. Build a pass to continue.";
  const label = verified ? " Release check" : " Stop Handy";
  if (haButton("stop").textContent !== label)
    haButton("stop").innerHTML = I("stop", 15) + label;
}
function haValues() {
  const value = (k) => haField(k).value;
  return {
    pattern: value("pattern"),
    seconds: +value("seconds"),
    pace: +value("pace"),
    low: +value("low"),
    high: +value("high"),
    cap: +value("cap"),
    reverse: haField("reverse").checked,
    duet: value("duet"),
    partner: value("partner"),
  };
}
function haBuild() {
  clearPreview(true);
  haStatus();
  const opts = haValues();
  HA.plan = HA.api.build(
    P(),
    person(opts.partner),
    haLib(),
    HA.prefs || {},
    opts,
  );
  HA.frozen = JSON.stringify(opts);
  const a = HA.plan.actions;
  $("#haTrace").setAttribute(
    "points",
    a.map((p) => (600 * p.at) / a.at(-1).at + "," + (100 - p.pos)).join(" "),
  );
  $("#haHint").hidden = true;
  $("#haSummary").innerHTML = tiny(
    `${opts.seconds}s · ${a.length} points · ${opts.low}–${opts.high}% · cap ${opts.cap}%/s`,
  );
  HA.notice = "";
  haStatus();
}
function haPreview() {
  if (HA.preview) return clearPreview();
  if (!HA.plan || haLive()) return;
  const start = performance.now(),
    end = HA.plan.actions.at(-1).at;
  haButton("preview").textContent = "End preview";
  function frame(now) {
    if (!$("#haHead") || !HA.plan || now - start >= end) return clearPreview();
    $("#haHead").style.left = (100 * (now - start)) / end + "%";
    HA.preview = requestAnimationFrame(frame);
  }
  HA.preview = requestAnimationFrame(frame);
}
document.addEventListener("input", (e) => {
  if (e.target.closest("#haSettings")) {
    clearPreview(true);
    $("#haTempo").textContent = haField("pace").value;
    const partner = person(haField("partner").value);
    haField("duet").disabled = !partner;
    $("#haPartner").innerHTML = partner
      ? notes(partner.name + " · " + HA.api.description(partner))
      : "";
  }
  if (e.target.closest("#haConsole")) haStatus();
});
document.addEventListener("change", async (e) => {
  const el = e.target;
  if (!el.closest("#haImports") || !el.files?.length) return;
  const file = el.files[0],
    epoch = HA.epoch;
  try {
    if (file.size > 32 * 1024 * 1024)
      throw Error("Choose an Adaptive export under 32 MB.");
    const input = JSON.parse(await file.text());
    if (epoch !== HA.epoch || !el.isConnected || haOwn() || haLive()) return;
    const result = HA.api[el.name](input);
    HA[el.name === "library" ? "lib" : "prefs"] = result;
    render();
    toast(
      el.name === "library" ? "Motion library loaded" : "Preferences loaded",
    );
  } catch (ex) {
    el.value = "";
    userError(ex instanceof SyntaxError ? Error("Invalid JSON file.") : ex);
  }
});

const haWarning =
  "Stop unconfirmed. Use the physical device controls now and verify it is stationary.";
async function haSend(op, args = {}, ms = 2600) {
  const ctrl = new AbortController(),
    timeout = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch("/handy", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Devotion": "1" },
      body: JSON.stringify({ op, tab: HA.tab, ...args }),
      signal: ctrl.signal,
      keepalive: op === "stop",
    });
    const result = await res.json();
    if (!res.ok) throw Error(result.error || "Device request failed.");
    return result;
  } finally {
    clearTimeout(timeout);
  }
}
function haReceive(st) {
  const { permit, job, ...info } = st;
  if (permit) HA.permit = permit;
  if (job) HA.job = job;
  HA.state = info;
  if (info.phase !== "Checked") HA.permit = null;
  if (!["Preparing", "Playing", "Stopping"].includes(info.phase)) HA.job = null;
  if (["Unconfirmed", "Stopping", "Playing", "Preparing"].includes(info.phase))
    HA.notice = "";
  if (HA.notice.startsWith("Connection to Devotion lost")) HA.notice = "";
  if (info.phase === "Idle" && HA.notice === haWarning) HA.notice = "";
  if ($("#haHead") && !HA.preview) {
    const elapsed = info.elapsed || 0;
    $("#haHead").style.left =
      info.phase === "Playing" && HA.job && info.duration
        ? (100 * elapsed) / info.duration + "%"
        : "0%";
  }
  haStatus();
}
async function haStop() {
  clearPreview();
  const serial = ++HA.serial,
    live = haLive() || !!HA.job;
  HA.permit = null;
  HA.job = null;
  HA.pending = "";
  HA.notice = "";
  if (haField("accept")) haField("accept").checked = false;
  HA.state = live
    ? {
        phase: "Stopping",
        detail:
          "Stop requested. If movement continues, use the physical controls.",
      }
    : { phase: "Idle", detail: "Releasing the controller…" };
  haStatus();
  try {
    const res = await haSend("stop");
    if (HA.serial === serial) haReceive(res);
  } catch {
    if (HA.serial !== serial) return;
    HA.state = { phase: "Unknown", detail: haWarning };
    haStatus();
    if (!$("#haMonitor")) toast(haWarning);
  }
}
function leaveHandy(reset = false) {
  HA.epoch++;
  if (haOwn()) void haStop();
  if (page === "Handy") {
    clearPreview(true);
    for (const key of ["key", "appId"])
      if (haField(key)) haField(key).value = "";
  }
  if (reset) {
    HA.lib = null;
    HA.prefs = null;
  }
}
async function haPoll() {
  if (
    !s ||
    HA.pending ||
    HA.polling ||
    performance.now() < HA.next ||
    (page !== "Handy" && !haLive() && !HA.job)
  )
    return;
  HA.polling = true;
  const serial = HA.serial;
  try {
    const res = await (HA.job
      ? haSend("beat", { job: HA.job }, 950)
      : haSend("status"));
    if (serial === HA.serial) haReceive(res);
  } catch {
    if (serial === HA.serial) {
      if (HA.state.phase === "Unknown" || HA.state.phase === "Unconfirmed") {
        HA.notice = haWarning;
        haStatus();
      } else if (HA.job || HA.permit || haLive()) void haStop();
      else {
        HA.notice = "Connection to Devotion lost. Check the server.";
        haStatus();
      }
    }
  } finally {
    HA.polling = false;
    HA.next = performance.now() + (haLive() ? 160 : HA.permit ? 550 : 1800);
  }
}
setInterval(haPoll, 150);
async function handyAction(op) {
  if (op === "ha-stop") return haStop();
  if (op === "ha-ack") {
    if (!confirm("Have you physically verified the Handy has stopped?")) return;
    ++HA.serial;
    haReceive(await haSend("ack", { confirmed: true }));
    return;
  }
  if (!$("#haConsole") || haLive() || HA.pending) return;
  if (op === "ha-build") return haBuild();
  if (op === "ha-preview") return haPreview();
  if (op === "ha-pace") {
    await act("pace", { id: who, pace: +haField("pace").value }, false);
    toast("Tempo saved");
    return;
  }
  if (op === "ha-export" && HA.plan)
    return download(P().name + "-adaptive.funscript", {
      version: "1.0",
      inverted: false,
      range: 100,
      actions: HA.plan.actions,
    });
  if (op === "ha-clear") {
    HA.lib = null;
    HA.prefs = null;
    render();
    return;
  }
  if (
    !["ha-play", "ha-check"].includes(op) ||
    s.paused ||
    document.hidden ||
    !isSecureContext
  )
    return;
  if (
    op === "ha-play" &&
    (!HA.plan || JSON.stringify(haValues()) !== HA.frozen)
  )
    throw Error("Build a fresh preview.");
  const play = op === "ha-play";
  let args;
  if (play) {
    if (!HA.permit || !haField("accept").checked) return;
    args = { ...HA.plan, confirmed: true, permit: HA.permit };
    HA.permit = null;
    haField("accept").checked = false;
  } else {
    args = {
      appId: haField("appId").value.trim(),
      key: haField("key").value.trim(),
    };
    if (!args.appId || !args.key)
      throw Error("Enter your Application ID and device key.");
    haField("appId").value = haField("key").value = "";
  }
  clearPreview();
  const serial = ++HA.serial;
  HA.pending = play ? "play" : "check";
  HA.notice = play ? "Waiting for the device…" : "Checking without movement…";
  haStatus();
  try {
    const result = await haSend(HA.pending, args, play ? 2200 : 16000);
    if (serial !== HA.serial) return;
    HA.pending = "";
    HA.notice = "";
    haReceive(result);
    HA.next = 0;
    if (play) {
      if (document.hidden || page !== "Handy") return haStop();
      if (HA.job) {
        HA.pending = "first";
        const first = await haSend("beat", { job: HA.job }, 950);
        if (serial === HA.serial) {
          HA.pending = "";
          haReceive(first);
          HA.next = 0;
        }
      }
    }
  } catch (e) {
    if (serial !== HA.serial) return;
    HA.pending = "";
    if (play || e.name === "AbortError") await haStop();
    else HA.state = { phase: "Idle", detail: "Check failed." };
    if (!haLive()) {
      HA.notice =
        e.name === "AbortError"
          ? "Request timed out. Check the device and try again."
          : e.message;
      haStatus();
    }
    toast(haLive() ? haWarning : HA.notice);
  }
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && (haOwn() || haLive())) void haStop();
  else if (e.key === "Escape" && HA.preview) clearPreview();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && haOwn()) void haStop();
  else if (document.hidden && HA.preview) clearPreview();
});
window.addEventListener("pagehide", () => leaveHandy(true));
