// House life, decision diary and the resident's own projects.
let decisionTab = "Overview",
  decisionFilter = "";
function lifeTabs() {
  const a = s.agency;
  return `<div class="spread wraprow agencyBar">${tabs(["Overview", "Decisions", "Projects"], decisionTab, "mind-tab")}${btn("spark", a.mode === "AI" ? "AI settings" : "Set up AI", "mind-settings")}</div>`;
}
function decisionBanner() {
  const a = s.agency;
  const next = a.records.find((x) => x.status === "Planned");
  const last = a.records.find((x) => x.status === "Done");
  const item = next || last;
  const title = a.job
    ? "A resident is deciding…"
    : item
      ? person(item.who[0]).name + " · " + item.title
      : "Resident decisions";
  const subtitle = item
    ? next
      ? "Planned for " + stamp(next.when)
      : "Last choice · " + stamp(item.done)
    : "See how personalities, memories and lessons shape the next hour.";
  return B(
    `${item ? avatar(person(item.who[0]), 44) : I("spark", 26)}<span><small>${h(a.mode + " · " + a.used + " of " + a.limit + " decisions today")}</small><strong>${h(title)}</strong>${tiny(subtitle)}</span>${I("next")}`,
    "mind-tab",
    "Decisions",
    "decisionBanner",
  );
}
function mindSettings() {
  const a = s.agency;
  openBox(
    "Resident decisions",
    `<form id="mind-settings">
 ${select(
   "Who chooses the next action?",
   "mode",
   [
     ["Local", "Local · weighted choices"],
     ["AI", "AI · estate model"],
   ],
   a.mode,
 )}
 ${input("Attempts per mode per estate day", "limit", a.limit, "number", "min=1 max=16 required")}
 ${check("Choose automatically as the clock advances", "auto", a.auto)}
 <div id="mindLocal">${notes("Local decisions use skill levels, drives, relationship history, feedback and matching words in goals and memories. No model is called by this feature.")}</div>
 <div id="mindAI">
 ${s.lab.background ? badge(s.lab.background) : notes("No estate model is connected.")} ${B("Model Lab → Connections", "mind-route", "", "link")}
 ${meta("Residents who can make AI decisions")}<div class="mindCast">${people()
   .map((r) =>
     check(
       avatar(r, 26) + h(r.name),
       "resident-" + r.id,
       a.mode === "AI" || a.selected.length ? a.selected.includes(r.id) : true,
     ),
   )
   .join("")}</div>
 ${notes("The selected model receives the deciding resident’s profile, limits, memories, journal excerpts, lessons, preferences and earlier choices. It also gets potential partners’ names, roles and bonds. Each attempt uses one request.")}
 ${check("Include the last four messages from her private conversation", "chat", a.chat)}
 ${check("Write two-person exchanges with one additional call using both public profiles", "dialogue", a.dialogue)}
 <p class="muted" id="callEstimate"></p>
 ${check("Allow these details to be sent to the displayed estate model", "confirm")}
 </div>
 ${tiny("Changing these settings cancels unplayed choices. Stop cancels pending work. Provider requests already sent can still count toward your plan.")}
 ${submit("Save decision settings")}</form>`,
  );
  const f = $("#mind-settings");
  const update = () => {
    const ai = f.elements.mode.value === "AI";
    $("#mindLocal").hidden = ai;
    $("#mindAI").hidden = !ai;
    f.elements.confirm.required = ai;
    const count =
      Number(f.elements.limit.value) * (f.elements.dialogue.checked ? 2 : 1);
    $("#callEstimate").textContent =
      "Up to " +
      count +
      " decision-related model calls per estate day. Chat, photos and other background dialogue are separate.";
  };
  f.addEventListener("input", (e) => {
    if (e.target.name !== "confirm") f.elements.confirm.checked = false;
    update();
  });
  update();
}
function diaryCard(z) {
  const r = person(z.who[0]),
    done = z.status === "Done",
    pending = z.status === "Planned";
  const time = done ? z.done : z.when;
  const visible = z.event && s.events.some((e) => e.id === z.event);
  return `<article class="panel diaryCard ${pending ? "upcoming" : ""}" data-status="${h(z.status)}">
 <div class="spread wraprow"><div class="row">${z.who.map((i) => avatar(person(i), 39)).join("")}<div>${meta(r.name + " · " + stamp(time))}<h3>${h(z.title)}${z.kind === "Study" && z.skill ? " · " + h(z.skill) : ""}</h3></div></div>
 ${badge(z.method + " · " + z.status)}</div>
 ${pending ? tiny(time <= s.time ? "Waiting for a free hour" : "Next hour in the " + z.room.toLowerCase()) : ""}
 ${z.notice ? notes(z.notice) : ""}
 ${
   done || pending
     ? `<blockquote>${h(z.diary)}</blockquote>${z.brief ? meta("Proposed exercise") + notes(z.brief) : ""}${meta("Next aim")}<p>${h(z.goal)}</p>
 <div class="row wraprow mt">${[...new Set(z.sources)].map(badge).join("")}</div>`
     : ""
 }
 ${pending ? `<div class="row wraprow mt">${btn("Clock", "Advance to turn", "mind-play", z.id, "gold")}${B("Call off", "mind-cancel", z.id)}</div>` : ""}
 ${
   done
     ? `<div class="row wraprow mt">${visible ? B("Read event", "event", z.event) : ""}${B("Message", "chat", r.id)}${z.kind === "Project" ? B("See project", "mind-project", r.id) : ""}</div>
 <div class="spread wraprow voteLine">${tiny("Guide future choices · " + z.kind)}<div class="row">${["More", "Less"].map((k) => B(k, "mind-vote", z.id + "|" + (z.vote === k ? "Clear" : k), z.vote === k ? "active" : "flat", `aria-pressed="${z.vote === k}"`)).join("")}</div></div>`
     : ""
 }
 </article>`;
}
function decisionFeed() {
  const a = s.agency,
    free = a.ready,
    history = a.records.filter(
      (z) => !decisionFilter || z.who.includes(decisionFilter),
    ),
    upcoming = history.filter((z) => z.status === "Planned");
  const earlier = history.filter((z) => z.status !== "Planned"),
    maxed = a.used >= a.limit;
  const disabled = a.job || s.paused || !free.length || maxed;
  const status = a.job
    ? "The model is deciding. Keep this estate hour open until it finishes."
    : s.paused
      ? "Resume the estate to plan a turn."
      : maxed
        ? "Today’s decision allowance is used up. It renews at midnight."
        : !free.length
          ? "No eligible residents are free. Advance the clock to a later hour."
          : "A choice takes effect at " + stamp(a.due) + ".";
  return `<div class="columns homeBottom choices"><div class="turnPanel">${panel(
    "Plan a turn",
    `${meta(a.mode === "AI" ? s.lab.background : "Local decisions")}${notes(status)}${progress((100 * a.used) / a.limit)}${tiny(a.used + " of " + a.limit + " attempts · " + (a.auto ? "Automatic" : "On demand"))}
 ${
   free.length
     ? select(
         "Resident",
         "thinkActor",
         free.map((i) => [i, person(i).name]),
         free.includes(decisionFilter)
           ? decisionFilter
           : free.includes(who)
             ? who
             : free[0],
       )
     : ""
 }
 <div class="row wraprow mt">${disabled ? "" : btn("spark", a.mode === "AI" ? "Ask the model" : "Make a choice", "mind-plan", "", "gold")}
 ${free.length && s.view !== "Immersive" ? B("Inspect context", "mind-preview") : ""}
 ${a.job ? B("Cancel decision", "cancel", a.job) : ""}</div>
 ${a.mode === "Local" ? notes("Select Set up AI for original choices and personal projects.") : notes("A model failure uses local rules for that turn. You’ll see a Fallback label.")}${B("Decision settings", "mind-settings", "", "link")}`,
  )}
 ${panel("What carries forward", notes("The next decision can draw on a resident’s prior aims, relevant memories and approved lessons. More and Less guide her future action types. Select a rating again to clear it.") + tiny("Labels show the cues cited for a choice. They don’t guarantee what influenced a model."))}
 </div><div class="turnLog">${select("Decision diary", "mindFilter", [["", "All residents"], ...names()], decisionFilter)}
 ${s.view === "Immersive" ? empty("Private choices are hidden in Immersive view.") : upcoming.map(diaryCard).join("") + earlier.slice(0, 8).map(diaryCard).join("") + (!history.length ? empty("Choose a resident to plan the first turn.") : earlier.length > 8 ? `<details><summary>Older decisions</summary>${earlier.slice(8).map(diaryCard).join("")}</details>` : "")}
 </div></div>`;
}
function projectPage() {
  const rows = Object.entries(s.agency.projects).sort(
    (a, b) => b[1].updated - a[1].updated,
  );
  return (
    section("Personal projects") +
    notes(
      "A resident can invent a project, work on it again and present it over three decisions. Her private story stays with her when you leave the estate.",
    ) +
    (s.view === "Immersive"
      ? empty("Ask a resident about her project in private.")
      : rows.length
        ? `<div class="grid">${rows
            .map(
              ([
                i,
                p,
              ]) => `<section class="panel personalWork" id="project-${i}"><div class="spread wraprow"><div class="row">${avatar(person(i))}${meta(person(i).name + " · " + p.room)}</div>${badge(p.result ? "Finished" : p.steps.length + " / 3")}</div>
 <h3>${h(p.title)}</h3>${progress((p.steps.length / 3) * 100)}
 ${p.steps.map((z, n) => `<div class="line">${meta(["Beginning", "Development", "Presentation"][n] + " · " + stamp(z.at))}<p>${h(z.body)}</p></div>`).join("")}
 ${p.result ? `<blockquote>${h(p.result)}</blockquote>` : ""}
 <div class="row wraprow mt">${btn("Messages", "Discuss", "mind-discuss", i, "gold")}${B("Her decisions", "mind-resident", i)}</div></section>`,
            )
            .join("")}</div>`
        : panel(
            "Room for a first idea",
            notes(
              "With AI decisions enabled, a resident can choose a project inspired by what she wants or remembers. Her latest project will appear here.",
            ) + B("Decision settings", "mind-settings"),
          ))
  );
}
async function mindAction(op, v) {
  if (op === "mind-settings") return mindSettings();
  if (op === "mind-route") {
    labView = "Connections";
    return go("Model Lab");
  }
  if (op === "mind-tab" || op === "mind-resident" || op === "mind-project") {
    if (op === "mind-resident") {
      decisionFilter = v;
      decisionTab = "Decisions";
      go("House life", v);
    } else if (op === "mind-project") {
      decisionTab = "Projects";
      render();
      $("#project-" + v)?.scrollIntoView({ block: "center" });
    } else {
      decisionFilter = "";
      decisionTab = v;
      render();
    }
    return;
  }
  if (op === "mind-discuss") {
    if (!drafts[v])
      drafts[v] = "Tell me about your project. What did you want me to notice?";
    return go("Messages", v);
  }
  if (op === "mind-preview") {
    const id = $("[name=thinkActor]").value,
      result = await send("/decision-preview", { id });
    if (!s || page !== "House life") return;
    const packet = JSON.parse(result.messages[1].content);
    return openBox(
      h(person(id).name) + " · Decision context",
      tiny(result.chars + " characters · preview only · no call sent") +
        notes(
          "This is the current private decision prompt. Availability and context can change before the next turn.",
        ) +
        Object.entries(packet.cues)
          .map(
            ([key, [tag, body]]) =>
              `<div class="line">${meta(key + " · " + tag)}<p>${h(body)}</p></div>`,
          )
          .join("") +
        `<details><summary>Available choices · ${Object.keys(packet.options).length}</summary>${notes(Object.values(packet.options).join(" · "))}</details><details><summary>Exact messages</summary><pre>${h(JSON.stringify(result.messages, null, 2))}</pre></details>`,
    );
  }
  if (op === "mind-plan") {
    const id = $("[name=thinkActor]").value;
    decisionFilter = "";
    await act("agencyPlan", { id });
    return toast(
      s.agency.job
        ? "Decision requested. You can leave this tab open or close it."
        : "Turn planned.",
    );
  }
  if (op === "mind-play") {
    if (s.agency.job)
      throw Error("Let the current decision finish before advancing.");
    const entry = s.agency.records.find((z) => z.id === v);
    if (!entry || entry.status !== "Planned")
      throw Error("That turn is no longer available.");
    return act("advance", { hours: Math.max(1, entry.when - s.time) });
  }
  if (op === "mind-vote") {
    const [id, vote] = v.split("|");
    return act("agencyVote", { id, vote });
  }
  if (op === "mind-cancel") return act("agencyCancel", { id: v });
}
document.addEventListener("change", (e) => {
  if (e.target.name === "mindFilter") {
    decisionFilter = e.target.value;
    render();
  }
  if (e.target.name === "thinkActor") {
    who = e.target.value;
    e.target.blur();
  }
});
