// House life, decision diary and the resident's own projects.
let decisionTab = "Overview",
  decisionFilter = "";
function lifeTabs() {
  const a = s.agency;
  return `<div class="spread wraprow agencyBar">${tabs(["Overview", "Decisions", "Invitations", "Projects"], decisionTab, "mind-tab")}${btn("spark", a.mode === "AI" ? "AI settings" : "Set up AI", "mind-settings")}</div>`;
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
 ${check("Let residents invite each other and decide their own replies", "invites", a.invites)}
 ${tiny("For paired decisions, each note takes a turn. The other resident can accept, counter once, decline or wait. Turn off for immediate paired decisions.")}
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
 ${notes("The selected model receives the deciding resident’s profile, limits, memories, journal excerpts, lessons, preferences and earlier choices. It also gets potential partners’ names, roles and bonds. Invitations include their shared notes and recent outcomes. Each attempt uses one request.")}
 ${check("Include the last four messages from her private conversation", "chat", a.chat)}
 ${check("Write meeting dialogue with one extra call using both public profiles and any earlier invitation notes", "dialogue", a.dialogue)}
 <p class="muted" id="callEstimate"></p>
 ${check("Allow these details to be sent to the displayed estate model", "confirm")}
 </div>
 ${tiny("Changing these settings cancels unplayed choices and open invitations. Stop cancels pending work. Provider requests already sent can still count toward your plan.")}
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
 ${pending ? tiny(time <= s.time ? "Waiting for a free hour" : ["Offer", "Accept", "Counter", "Decline"].includes(z.kind) ? "Writing a note in the library" : "Next turn in the " + z.room.toLowerCase()) : ""}
 ${z.notice ? notes(z.notice) : ""}
 ${done && z.outcome ? notes(z.outcome) : ""}
 ${
   done || pending
     ? `<blockquote>${h(z.diary)}</blockquote>${z.brief ? meta("Proposed exercise") + notes(z.brief) : ""}${meta("Next aim")}<p>${h(z.goal)}</p>
 <div class="row wraprow mt">${[...new Set(z.sources)].map(badge).join("")}</div>`
     : ""
 }
 ${pending ? `<div class="row wraprow mt">${btn("Clock", "Advance to turn", "mind-play", z.id, "gold")}${B("Call off", "mind-cancel", z.id)}</div>` : ""}
 ${
   done
     ? `<div class="row wraprow mt">${z.thread ? B("Invitations", "mind-tab", "Invitations") : ""}${visible ? B("Read event", "event", z.event) : ""}${B("Message", "chat", r.id)}${z.kind === "Project" ? B("See project", "mind-project", r.id) : ""}</div>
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
  const disabled =
    a.run.state === "Running" || a.job || s.paused || !free.length || maxed;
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
  if (op === "mind-run") return runDialog();
  if (op === "mind-end") return act("endRun");
  if (op === "mind-settings") return mindSettings();
  if (op === "mind-offer") {
    const id = v || $("[name=offerActor]").value;
    await act("agencyPlan", { id, socialTurn: true });
    return;
  }
  if (op === "mind-withdraw") return act("callOffInvitation", { id: v });
  if (op === "mind-attend") {
    const x = s.agency.threads.find((t) => t.id === v && t.status === "Booked");
    if (!x || s.agency.job)
      throw Error("Wait for a free clock and a confirmed meeting.");
    return act("advance", { hours: Math.max(1, x.when - s.time) });
  }
  if (op === "mind-ask") {
    const [id, thread] = v.split("|");
    const x = s.agency.threads.find((t) => t.id === thread);
    if (!drafts[id] && x) {
      const other = person(x.who.find((i) => i !== id)).name;
      drafts[id] =
        "Tell me about the invitation involving " +
        other +
        " on " +
        stamp(x.created) +
        ". How did it turn out?";
    }
    return go("Messages", id);
  }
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
  if (op === "mind-preview" || op === "mind-social-preview") {
    const socialTurn = op === "mind-social-preview";
    const id =
        v || $(socialTurn ? "[name=offerActor]" : "[name=thinkActor]").value,
      result = await send("/decision-preview", { id, socialTurn });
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

// Observer view of correspondence. The server strips private rows in Immersive.
const activeInvitation = (x) => ["Waiting", "Booked"].includes(x.status);
function invitationDigest() {
  const rows = s.agency.threads,
    active = rows.filter(activeInvitation);
  const fresh = rows.filter((x) => x.updated > s.life.since);
  if (!active.length && !fresh.length) return "";
  const x = active[0] || fresh[0];
  return B(
    `${I("Messages", 22)}<span>${meta("Invitations · " + active.length + " open · " + fresh.length + " updated")}<strong>${h(x.who.map((i) => person(i).name).join(" & "))}</strong>${tiny(invitationTime(x))}</span>${I("next")}`,
    "mind-tab",
    "Invitations",
    "decisionBanner invitationDigest",
  );
}

function invitationTime(x) {
  if (x.status === "Waiting")
    return "Waiting for " + person(x.to).name + " · expires " + stamp(x.until);
  if (x.status === "Booked")
    return (
      x.room +
      " · " +
      (x.when > s.time ? stamp(x.when) : "Waiting for a free hour")
    );
  return x.status + " · " + stamp(x.updated);
}
function invitationCard(x, canPlan) {
  const a = s.agency,
    active = activeInvitation(x);
  const labels = {
    Duet: "A duet",
    Challenge: "A match",
    Repair: "A peace walk",
    Study: "A rehearsal",
    Secret: "A confidence",
  };
  const topic = (y) => labels[y.activity] + (y.skill ? " · " + y.skill : "");
  const next = a.records.find(
    (z) => z.thread === x.id && z.status === "Planned",
  );
  const pair = x.who.map((i) => person(i).name).join(" & ");
  const buttons = [];
  if (
    !next &&
    x.status === "Waiting" &&
    canPlan &&
    a.socialReady.includes(x.to)
  )
    buttons.push(
      btn(
        "spark",
        "Let " + h(person(x.to).name) + " decide",
        "mind-offer",
        x.to,
        "gold",
      ),
      B("Inspect context", "mind-social-preview", x.to),
    );
  if (x.status === "Booked" && !a.job && !s.paused)
    buttons.push(
      btn(
        "Clock",
        x.when > s.time ? "Advance to meeting" : "Try next hour",
        "mind-attend",
        x.id,
        "gold",
      ),
    );
  if (x.event && s.events.some((e) => e.id === x.event))
    buttons.push(B("Read meeting", "event", x.event));
  if (active) buttons.push(B("Call off", "mind-withdraw", x.id, "flat"));
  else
    for (const i of x.who)
      buttons.push(
        B("Ask " + h(person(i).name), "mind-ask", i + "|" + x.id, "link"),
      );
  return `<article class="panel inviteCard ${active ? "openPlan" : ""}" data-thread-status="${h(x.status)}">
 <div class="spread wraprow"><div>${meta(pair)}<h3>${h(topic(x))}</h3></div>${badge(x.status)}</div>
 <div class="inviteLines">${x.notes
   .map(
     (n) => `<div class="inviteNote">${avatar(person(n.author), 37)}<div>
 ${tiny(person(n.author).name + " · " + n.method + " · " + stamp(n.at))}
 <p>${h(n.body)}</p>
 ${meta({ Offer: "Offered", Accept: "Accepted", Decline: "Declined", Counter: "Suggested" }[n.kind] + " · " + topic(n))}
 </div></div>`,
   )
   .join("")}</div>
 <div class="inviteResult">${tiny(invitationTime(x))}${x.result ? notes(x.result) : ""}</div>
 <div class="row wraprow mt">${buttons.join("")}</div></article>`;
}

function invitationPage() {
  if (s.view === "Immersive")
    return empty(
      "Ask a resident about her plans in private, or switch to Observer to read their exchanges.",
    );
  const a = s.agency,
    rows = a.threads,
    open = rows.filter(activeInvitation),
    earlier = rows.filter((x) => !activeInvitation(x));
  const upcoming = a.records.filter(
    (z) =>
      z.status === "Planned" &&
      (z.socialTurn ||
        ["Offer", "Accept", "Counter", "Decline"].includes(z.kind)),
  );
  const authors = a.socialReady.filter(
    (i) => !open.some((x) => x.who.includes(i)),
  );
  const maxed = a.used >= a.limit,
    canPlan = !a.job && a.run.state !== "Running" && !s.paused && !maxed;
  const status = !a.invites
    ? "Enable resident invitations in decision settings."
    : !s.life.social
      ? "Turn on social activity in the clock settings."
      : a.mode === "AI" && a.selected.length < 2
        ? "Select at least two residents in AI settings."
        : s.paused
          ? "Resume the estate to make plans."
          : a.job
            ? "A resident is deciding. Wait before advancing."
            : maxed
              ? "The daily allowance renews at midnight."
              : authors.length
                ? "Let a resident choose a partner and activity. She can also take a quiet hour."
                : open.length
                  ? "Follow the open invitations as the clock advances."
                  : "No pair is free right now. Try again in a few hours.";
  const control = panel(
    "A social turn",
    meta(a.mode + " · " + a.used + " of " + a.limit + " decisions today") +
      notes(status) +
      (a.job ? B("Cancel decision", "cancel", a.job) : "") +
      (canPlan && authors.length
        ? select(
            "Resident",
            "offerActor",
            authors.map((i) => [i, person(i).name]),
            who,
          ) +
          `<div class="row wraprow mt">${btn("spark", "Consider an invitation", "mind-offer", "", "gold")}${B("Inspect context", "mind-social-preview", "", "link")}</div>`
        : "") +
      `<div class="mt">${tiny(a.auto ? "Automatic turns are on. New replies get priority." : "Automatic turns are off. Choose a turn to continue.")}</div>${B("Decision settings", "mind-settings", "", "link")}`,
  );
  const timeline = upcoming
    .map(
      (z) =>
        `<div class="panel nextNote">${meta("Next turn · " + stamp(z.when))}<h3>${h(person(z.who[0]).name + " · " + z.title)}</h3><div class="row wraprow mt">${a.job ? "" : btn("Clock", "Advance to turn", "mind-play", z.id, "gold")}${B("Call off turn", "mind-cancel", z.id, "flat")}</div></div>`,
    )
    .join("");
  return `<div class="columns homeBottom choices invitationPage ${open.length || upcoming.length ? "activeThreads" : ""}"><div class="turnPanel">${control}${panel("How it works", notes("Each note uses one decision. A resident can agree, suggest a change, decline or wait up to 36 estate hours. Only an agreement puts the meeting on the calendar.") + tiny("Visits and assignments come first. A meeting can wait up to six hours. A kept rehearsal earns practice credit."))}</div>
 <div class="turnLog">${timeline}${open.map((x) => invitationCard(x, canPlan)).join("")}
 ${!open.length && !upcoming.length && !earlier.length ? panel("Between residents", notes("Their first exchange will appear here. Let the clock run with automatic decisions, or try a social turn.")) : ""}
 ${
   earlier.length
     ? section("Earlier invitations", badge(earlier.length)) +
       earlier
         .slice(0, 4)
         .map((x) => invitationCard(x, false))
         .join("")
     : ""
 }
 ${
   earlier.length > 4
     ? `<details><summary>Older exchanges</summary>${earlier
         .slice(4)
         .map((x) => invitationCard(x, false))
         .join("")}</details>`
     : ""
 }</div></div>`;
}

function runBanner() {
  const a = s.agency,
    r = a.run;
  if (a.mode !== "AI") return "";
  const running = r.state === "Running";
  const title = running
    ? "Playing through · " + stamp(r.until)
    : r.state
      ? "Last AI run · " + r.state
      : "Play through with AI";
  const body = r.state
    ? r.attempts +
      " of " +
      r.cap +
      " attempts · " +
      stamp(r.start) +
      " → " +
      stamp(r.ended ?? s.time) +
      (r.note ? " · " + r.note : "")
    : "Let residents take consecutive turns while the server runs.";
  const action = running
    ? B("End run", "mind-end", "", "stop")
    : s.speed
      ? B("Switch to manual clock", "life-clock")
      : s.paused
        ? ""
        : pending().length
          ? tiny("Waiting for the queue")
          : btn("Clock", "Play through", "mind-run");
  return `<section class="panel spread wraprow runBanner"><div>${meta(title)}${tiny(body)}</div>${action}</section>`;
}
function runDialog() {
  const a = s.agency;
  openBox(
    "Play through with AI",
    `<form id="mind-run">
 ${notes("Advance hour by hour and let residents choose, even if automatic turns are off. The server continues after you close this tab. End the run from House life.")}
 ${input("Estate hours", "hours", 12, "number", "min=1 max=24 required")}
 ${input("Maximum decision attempts for this run", "cap", Math.min(4, a.limit), "number", "min=1 max=6 required")}
 <p id="runEstimate" class="muted"></p>
 ${tiny("Your daily limit still applies. Each choice takes at least one estate hour. The remaining time plays out locally. This run skips background photos and ambient AI dialogue. Cancelling can’t refund a request already sent.")}
 ${check("Allow this run to use the selected estate model", "confirm")}
 ${submit("Start AI run")}</form>`,
  );
  const f = $("#mind-run");
  f.elements.confirm.required = true;
  const update = () => {
    $("#runEstimate").textContent =
      (s.lab.background || "Estate model") +
      " · up to " +
      Number(f.elements.cap.value) * (a.dialogue ? 2 : 1) +
      " decision-related calls. " +
      (a.dialogue
        ? "Includes optional meeting dialogue."
        : "Meeting dialogue is local.");
  };
  f.addEventListener("input", (e) => {
    if (e.target.name !== "confirm") f.elements.confirm.checked = false;
    update();
  });
  update();
}
