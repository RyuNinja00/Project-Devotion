// The estate clock runs on the server. This page only reads its ledger.
const openLetters = () =>
  s.life.letters.filter((x) => x.status === "Open" && x.visible <= s.time);
const lifeLabel = (key) =>
  key === "House life" && openLetters().length
    ? key + `<span class="sealcounter">${openLetters().length}</span>`
    : key;
const clockName = () =>
  s.paused ? "Stopped" : s.speed ? s.speed + "× clock" : "Manual clock";
function lifeBanner() {
  const letters = openLetters(),
    r = letters.length ? person(letters[0].who[0]) : null;
  const title = r
    ? letters.length === 1
      ? r.name + " wants your attention"
      : letters.length + " requests await you"
    : "House life";
  const detail = r
    ? letters[0].body
    : s.speed
      ? "Residents are following their own routines, even when you close this tab."
      : "Advance time or set a pace to let the house run while you’re away.";
  return `<div class="lifeBanner">${B((r ? avatar(r, 44) : I("House life", 26)) + `<span><strong>${h(title)}</strong><small>${h(detail)}</small></span>` + I("next"), "nav", "House life", "lifeLink")}${btn("Clock", clockName(), "life-clock", "", "flat")}</div>`;
}
function clockPanel() {
  const x = s.life;
  openBox(
    "The estate clock",
    `<form id="life-settings">
 ${select(
   "Passage of time",
   "speed",
   [
     [0, "Manual · advance time yourself"],
     [1, "Real time"],
     [6, "6× · one estate hour in ten minutes"],
     [24, "24× · one estate day per hour"],
     [60, "60× · one estate hour per minute"],
   ],
   s.speed,
 )}
 ${tiny("Runs on the server with the browser closed. After a shutdown the estate catches up by up to 48 estate hours.")}
 ${select(
   "Requests for your attention",
   "cadence",
   [
     ["Off", "Off"],
     ["Quiet", "Quiet · up to one per estate day"],
     ["Normal", "Normal · up to two per day"],
     ["Eager", "Eager · up to four per day"],
   ],
   x.cadence,
 )}
 ${check("Residents can seek each other out and make plans", "social", x.social)}
 ${check("Allow independent practice and rehearsal credits", "practice", x.practice)}
 ${tiny("Turning off social visits cancels pending resident plans. Assigned lessons and your own arrangements continue.")}
 ${s.background || s.photoAuto || (s.agency.mode === "AI" && s.agency.auto) ? notes("Background generation is enabled. Advancing time may incur provider charges.") : notes("The simulation runs locally. It never starts the Handy.")}
 ${submit("Apply routine")}</form>`,
  );
}
function requestCard(x) {
  const [i, j] = x.who,
    r = person(i),
    study = ["Demonstration", "Proposal"].includes(x.kind);
  const occupied = x.who.some((id) =>
    s.tasks.some((t) => t.resident === id && t.state !== "Approved"),
  );
  return `<article class="panel envelope"><div class="spread wraprow"><div class="row">${avatar(r, 50)}<div>${meta(stamp(x.at))}<h3>${h(r.name)}</h3></div></div>${badge(j ? "With " + person(j).name : x.kind)}</div>
 <blockquote>${h(x.body)}</blockquote>${study && !x.body.includes(x.brief) ? meta("Proposed exercise · " + x.skill) + notes(x.brief) : ""}${tiny((study ? "One-hour assignment" : x.room) + " · until " + stamp(x.until))}
 <div class="row wraprow mt">${
   occupied
     ? B(
         "View lessons",
         "life-tasks",
         x.who.find((id) =>
           s.tasks.some((t) => t.resident === id && t.state !== "Approved"),
         ),
         "gold",
       )
     : B(
         study ? "Assign lesson" : j ? "Join them" : "Meet her",
         "life-accept",
         x.id,
         "gold",
       )
 }${study && !occupied ? B("Edit first", "life-edit", x.id) : ""}${B("Encourage", "life-encourage", x.id)}${B("Later · 6h", "life-later", x.id)}${B("Decline", "life-decline", x.id, "flat")}${B("Message", "chat", i, "link")}</div></article>`;
}
function studyList(r) {
  const entries = Object.entries(r.study).sort((a, b) => b[1].at - a[1].at);
  return entries
    .map(
      ([k, v]) =>
        `<div class="spread line wraprow"><div>${B(h(k), "life-lesson", r.id + "|" + k, "link")}<br>${tiny(v.sessions + (v.sessions === 1 ? " rehearsal · " : " rehearsals · ") + stamp(v.at))}</div>${badge("+" + v.bonus + " ready")}</div>`,
    )
    .join("");
}
function houseLife() {
  if (decisionTab !== "Overview") {
    return (
      section(
        "House life",
        `<div class="row wraprow">${btn("Clock", clockName(), "life-clock")}${btn("next", "Advance", "advance", "", "gold")}</div>`,
      ) +
      lifeTabs() +
      runBanner() +
      (decisionTab === "Decisions"
        ? decisionFeed()
        : decisionTab === "Invitations"
          ? invitationPage()
          : projectPage())
    );
  }
  const x = s.life,
    letters = openLetters(),
    older = x.letters.filter((z) => !letters.includes(z)),
    events = s.events.filter((e) =>
      ["Outcome", "Encounter", "Practice", "Plan", "Bond", "Decision"].includes(
        e.kind,
      ),
    ),
    plans = x.plans.slice().sort((a, b) => a.at - b.at);
  const stats = Object.entries(x.tally)
    .map(
      ([k, v]) =>
        `<div><b>${v}</b>${tiny({ studies: "Rehearsals", meetings: "Encounters", plans: "Plans kept", letters: "Requests" }[k])}</div>`,
    )
    .join("");
  return (
    section(
      "House life",
      `<div class="row wraprow">${btn("Clock", clockName(), "life-clock")}${btn("next", "Advance", "advance", "", "gold")}</div>`,
    ) +
    lifeTabs() +
    runBanner() +
    `<section class="lifeSummary panel"><div class="spread wraprow"><div>${meta("Since " + stamp(x.since))}<h3>${s.time === x.since ? "A fresh page" : s.time - x.since + (s.time - x.since === 1 ? " estate hour later" : " estate hours later")}</h3></div>${B("Mark caught up", "life-read", "", "flat")}</div><div class="lifeStats">${stats}</div></section>${decisionBanner()}${invitationDigest()}
 <div class="columns homeBottom"><div>${section("For your attention", badge(x.cadence))}
 ${letters.map(requestCard).join("") || panel("The writing desk", notes(x.cadence === "Off" ? "Requests are off. Open the clock to change this." : "No invitations are waiting. Residents write during waking hours. Messages stay in their private conversations.") + btn("Clock", "Set the routine", "life-clock"))}
 ${older.length ? `<details class="letterArchive"><summary>Earlier and deferred requests · ${older.length}</summary>${older.map((z) => `<div class="line">${B(h(person(z.who[0]).name), "chat", z.who[0], "link")} ${tiny(z.status === "Open" ? "Returns " + stamp(z.visible) : z.status + " · " + stamp(z.at))}${notes(z.body)}</div>`).join("")}</details>` : ""}
 ${section("Around the house", B("Chronicle", "nav", "Chronicle", "link"))}
 <div class="panel slim">${events.slice(0, 9).map(timeline).join("") || empty("New moments will appear as time passes.")}</div></div>
 <div>${section("Plans together", B("Bonds", "nav", "Bonds", "link"))}
 ${panel("Their calendar", s.view === "Immersive" ? notes("Their private plans stay between them in Immersive view.") : plans.map((p) => `<div class="line">${meta((p.at <= s.time ? "Waiting · " : "") + stamp(p.at))}<div class="row mt">${p.who.map((i) => avatar(person(i), 34)).join("")}<strong>${h(p.who.map((i) => person(i).name).join(" & "))}</strong></div>${notes(p.title + " · " + p.room)}${B("Read their exchange " + I("next", 14), "life-plan", p.who.join("|"), "link")}</div>`).join("") || notes(x.social ? "Nobody has plans yet. Check back after a few encounters." : "Autonomous social visits are off."))}
 ${panel(
   "Independent practice",
   notes(
     "Each rehearsal earns one point toward the next approved lesson in that skill, up to three. Choose a skill to teach it.",
   ) +
     (people()
       .filter((r) => Object.keys(r.study).length)
       .map(
         (r) =>
           `<div class="studyPerson">${B(avatar(r, 34) + h(r.name), "profile", r.id, "flat")}${studyList(r)}</div>`,
       )
       .join("") || empty("No rehearsals yet.")),
   B("Academy", "nav", "Academy", "link"),
 )}
 </div></div>`
  );
}
async function lifeAction(op, v) {
  if (op === "life-clock") return clockPanel();
  if (op === "life-plan") {
    const item = s.life.plans.find((p) => p.who.join("|") === v);
    if (!item) throw Error("The calendar changed.");
    const event = s.events.find(
      (e) =>
        e.kind === "Plan" && e.at === item.created && e.who.join("|") === v,
    );
    if (event) return detail(event.id);
    return openBox(
      h(item.title),
      notes(stamp(item.at) + " · " + item.room) +
        item.who
          .map((i) => btn("Messages", h(person(i).name), "chat", i))
          .join(""),
    );
  }
  if (op === "life-read") {
    await act("readLife");
    return toast("Summary cleared. Your invitations are still here.");
  }
  if (op === "life-tasks") return go("Academy", v);
  if (op === "life-lesson") {
    const [id, k] = v.split("|");
    go("Academy", id);
    return lesson(k);
  }
  const x = s.life.letters.find((z) => z.id === v);
  if (!x) throw Error("Invitation no longer available.");
  if (op === "life-edit") {
    go("Academy", x.who[0]);
    lesson(x.skill);
    const f = $("#lesson");
    f.elements.brief.value = x.brief;
    f.elements.duration.value = "1";
    f.elements.brief.focus();
    return;
  }
  const choice = op[5].toUpperCase() + op.slice(6);
  const kind = await act("respond", { id: v, choice }, false);
  if (choice === "Accept") {
    if (["Demonstration", "Proposal"].includes(kind)) go("Academy", x.who[0]);
    else {
      go("Messages", x.who[0]);
      if (kind === "Together") {
        thread = "house";
        render();
        toast(
          "You joined them. Check who else is in the room before speaking.",
        );
      }
    }
  } else {
    render();
    toast(
      choice === "Later"
        ? "Returns in six estate hours."
        : "Response recorded.",
    );
  }
}
