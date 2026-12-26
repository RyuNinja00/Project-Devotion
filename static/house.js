"use strict";
let scenePicks = {};
function ritualBanner() {
  const { current, previous } = s.manor;
  return B(
    I("Rituals", 20) +
      `<span>${h(current.phase)} · ${h(current.title)}</span><span>${previous ? "View decision" : "Open invitation"}</span>` +
      I("next", 16),
    "nav",
    "Rituals",
    "ritualBanner",
  );
}
function rituals() {
  const {
    current: r,
    student,
    partner,
    previous,
    standing,
    schedule,
    key,
  } = s.manor;
  const roster = people().map((p) => [p.id, p.name + " · " + p.role]);
  const form = `<form id="house-ritual"><input type="hidden" name="key" value="${h(key)}">
 <div class="duo">${select("Petitioner", "student", roster, student)}${select("Second resident", "partner", roster, partner)}</div>
 <div id="petition">${petitionLines(student, partner)}</div>
 <div class="row wraprow">${r.phase !== "Quiet hours" ? '<button class="gold" value="Gather">Gather in the ' + h(r.room) + "</button>" : ""} <button value="Defer">Defer</button></div>
 ${tiny("Gather opens a shared conversation. Everyone present can hear. No AI request is sent until you speak.")}
 <details class="riteTeach"><summary>Give a private lesson instead</summary>
 ${select("Discipline", "skill", Object.keys(s.disciplines), r.skill)}${area("Your instruction", "brief", r.brief, 600)}
 ${check("Ask the second resident to mentor if more skilled", "mentor")}
 <button class="gold" value="Teach">Assign two hours of practice</button></details></form>`;
  const result = previous
    ? `<div class="line">${badge(previous.choice)} ${h(person(previous.ids[0]).name)} · ${stamp(previous.at)}</div>${notes("A new invitation arrives with the next period of the day.")}<div class="row wraprow">${previous.choice === "Gather" && s.location === r.room ? B("Return to conversation", "group") : ""}${previous.task ? B("View assignments", "nav", "Academy") : ""}${B("Advance time", "advance")}</div>`
    : "";
  return `<div class="manor">${section("House rituals", btn("Clock", "Advance", "advance"))}
 <div class="columns"><section class="panel"><div class="riteHead">${meta(stamp(s.time) + " · " + r.phase + " · " + r.room)}<h2>${h(r.title)}</h2><p>${h(r.setting)}</p></div>${previous ? result : form}</section>
 <div>${panel("Order of the day", schedule.map((x) => `<div class="riteTime ${x.phase === r.phase ? "now" : ""}"><span>${x.hours}</span><div>${h(x.title)}<br>${tiny(x.phase)}</div></div>`).join(""))}
 ${panel(
   "House standing",
   people()
     .map((p) =>
       B(
         avatar(p, 32) +
           `<span>${h(p.name)} · ${standing[p.id].count} approved</span>` +
           badge(standing[p.id].rank),
         "profile",
         p.id,
         "full flat",
       ),
     )
     .join("") +
     notes(
       "One approval earns Initiate, three earn Trusted and six earn Steward. Experienced residents get first consideration as partners. Standing grants no new permissions.",
     ),
 )}
 ${
   s.rituals.length
     ? panel(
         "Previous decisions",
         s.rituals
           .slice(0, 6)
           .map(
             (x) =>
               `<div class="line">${tiny(stamp(x.at))}<br>${h(x.title)} · ${h(person(x.ids[0]).name)} · ${h(x.choice)}</div>`,
           )
           .join(""),
       )
     : ""
 }</div></div></div>`;
}
function petitionLines(a, b) {
  const m = s.manor,
    text = m.current;
  if (a === b) return notes("Select two different residents.");
  const pair = s.links[[a, b].sort().join(":")];
  return (
    badge(
      pair.tension >= 40
        ? "Rivals"
        : pair.trust >= 65
          ? "Close allies"
          : "Still learning each other",
    ) +
    bubble(a, a === m.student ? text.request : text.originalRequest) +
    bubble(
      b,
      a === m.student && b === m.partner
        ? text.response
        : text.originalResponse,
    )
  );
}
document.addEventListener("change", (e) => {
  const f = e.target.form;
  if (f?.id === "house-ritual") {
    const d = dataOf(f);
    $("#petition").innerHTML = petitionLines(d.student, d.partner);
    if (e.target.name === "skill" && Object.hasOwn(s.curriculum, d.skill))
      f.elements.brief.value = exercise(d.student, d.skill);
  }
});
function curriculumPanel() {
  return panel(
    "Personal training",
    notes(
      "Add a three-stage discipline. Each resident progresses independently.",
    ) +
      `<div class="row wraprow">${B("Browse disciplines", "house-catalog", "", "gold")}${B("Create skill", "house-create")}</div>` +
      Object.keys(s.curriculum)
        .map(
          (k) =>
            `<div class="spread line">${B(h(k), "house-start", k, "link")}${B("Edit", "house-edit", k, "link")}</div>`,
        )
        .join(""),
  );
}
function exercise(i, k) {
  const xp = person(i).skills[k];
  return s.curriculum[k].steps[xp < 25 ? 0 : xp < 65 ? 1 : 2];
}
function editCourse(name, edit) {
  const info = (edit ? s.curriculum[name] : s.tracks[name]) || {
    description: "",
    steps: ["", "", ""],
  };
  openBox(
    edit ? "Edit discipline" : "New discipline",
    `<form id="house-course">
 ${input("Name", "name", name, "text", 'maxlength="42" required ' + (edit ? "readonly" : ""))}
 <input type="hidden" name="edit" value="${edit ? 1 : 0}">
 ${area("Purpose", "description", info.description, 300, "required")}
 ${area("First steps · 0–24", "first", info.steps[0], 400, "required")}
 ${area("Practice · 25–64", "middle", info.steps[1], 400, "required")}
 ${area("Advanced · 65–100", "advanced", info.steps[2], 400, "required")}
 ${tiny("The skill is available to all residents. Its name and level can inform private conversations. Group prompts omit custom skill records.")}
 ${submit(edit ? "Save discipline" : "Add to Academy")}${edit ? B("Remove unused skill", "house-remove", name, "flat danger") : ""}</form>`,
  );
}
function chosenSpeakers() {
  const ids = s.sceneOptions.roomOrder,
    picks = scenePicks[tid()];
  return picks?.length && picks.every((x) => ids.includes(x))
    ? picks
    : ids.slice(0, 4);
}
function sceneRequest(message) {
  return thread === "house"
    ? { thread: "house", room: s.location, speakers: chosenSpeakers(), message }
    : { thread: who, message };
}
function sceneTools(group, available) {
  if (!available) return "";
  const style = s.scenes[tid()] || s.sceneOptions.defaults;
  return `<div class="row wraprow sceneBar">${B("Scene · " + h(style.tone), "house-style", "", "link")}${group ? B("Speakers · " + chosenSpeakers().length, "house-cast", "", "link") : ""}${B("Inspect prompt", "house-preview", "", "link")}</div>`;
}
function replyStatus() {
  const j = s.jobs.find((j) => j.thread === tid() && j.kind === "reply");
  if (!j) return "";
  if (["Queued", "Working"].includes(j.status))
    return `<div class="row wraprow">${tiny("Composing a reply…")}${B("Cancel", "cancel", j.id, "link")}</div>`;
  if (j.status === "Failed")
    return `<div class="error">${h(j.error)} ${B("View queue", "jobs", "", "link")}</div>`;
  return "";
}
function sceneStyle() {
  const o = s.sceneOptions,
    x = s.scenes[tid()] || o.defaults;
  openBox(
    "Scene direction",
    `${notes(thread === "house" ? "Shared by everyone in " + s.location + ". This room has its own direction." : "Private conversation with " + P().name + ". These settings stay with this resident.")}<form id="house-style">
 ${input("", "thread", tid(), "hidden")}
 <div class="duo">${select("Voice", "tone", o.tones, x.tone)}${select("Reply length", "length", o.lengths, x.length)}</div>
 ${area("Premise, dynamic and preferred language", "direction", x.direction, 1200, 'placeholder="Describe the agreed roles, the ritual and the tone you want."')}
 ${select(
   "Context window",
   "window",
   Object.entries(o.windows).map(([k, [size, n]]) => [
     k,
     k + " · " + n + " msgs / " + size / 1000 + "k chars",
   ]),
   x.window,
 )}
 ${select(
   "Maximum output tokens",
   "tokens",
   o.caps.map((v) => [v, v || "Provider route default"]),
   x.tokens,
 )}
 ${tiny("Larger windows and longer replies can use more quota. Directions apply to AI text only. Boundaries and stop cues always apply.")}
 <div class="row wraprow">${submit("Save scene")}${B("Reset", "house-reset", tid())}</div></form>`,
  );
}
async function inspectScene() {
  const key = tid(),
    value = $("#message").value;
  if (!value.trim())
    throw Error("Write a draft to inspect first. It won’t be sent.");
  const r = await send("/prompt-preview", sceneRequest(value));
  if (!s || page !== "Messages" || key !== tid()) return;
  if (r.stop)
    return openBox(
      "Stop cue",
      notes(
        "Sending this exact message pauses the estate. No model is called.",
      ),
    );
  openBox(
    "Prompt inspector",
    `${badge("Preview only")}${notes(r.model ? r.model + " · " + r.cap + " maximum output tokens" : "Scripted mode · This is the prompt a connected model would receive.")}
 ${notes("Current audience · " + r.audience.map((i) => person(i).name).join(", "))}
 ${r.shared ? notes("Each speaker sees only witnessed room history. Later speakers also receive earlier replies from this turn, labelled by name.") : ""}
 ${r.speakers
   .map(
     (
       x,
       i,
     ) => `<details class="inspect" ${i ? "" : "open"}><summary>${h(person(x.id).name)} · ${x.chars.toLocaleString()} characters</summary>
 ${notes(
   x.history +
     " of " +
     x.available +
     " recent messages included. " +
     (Object.keys(x.omitted).length
       ? "Left out for space · " +
         Object.entries(x.omitted)
           .map(([k, n]) => k + " × " + n)
           .join(", ")
       : "All selected record fields fit."),
 )}
 ${x.messages.map((y) => meta(y.role) + `<pre>${h(y.content)}</pre>`).join("")}</details>`,
   )
   .join("")}
 ${tiny("The send action rebuilds the prompt from current estate data. No provider was contacted for this preview.")}`,
  );
}
async function houseAction(op, v) {
  if (op === "house-revoke") {
    if (
      confirm("Retire this privilege? Approved lessons and skills will stay.")
    )
      await act("revoke", { id: who, item: v });
    return;
  }
  if (op === "house-catalog")
    return openBox(
      "Training disciplines",
      Object.entries(s.tracks)
        .map(
          ([k, x]) =>
            `<div class="line"><h3>${h(k)}</h3>${notes(x.description)}${s.curriculum[k] ? B("Plan lesson", "house-start", k) : B("Preview exercises", "house-create", k, "gold")}</div>`,
        )
        .join(""),
    );
  if (op === "house-create" || op === "house-edit")
    return editCourse(v, op === "house-edit");
  if (op === "house-remove") {
    if (confirm("Remove this unused skill from the estate?")) {
      await act("course", { name: v, remove: true });
      modal.close();
    }
    return;
  }
  if (op === "house-start" || op === "house-exercise") {
    if (op === "house-start") lesson(v);
    const form = $("#lesson"),
      d = dataOf(form);
    form.elements.brief.value = exercise(d.id, d.skill);
    return;
  }
  if (op === "house-style") return sceneStyle();
  if (op === "house-preview") return inspectScene();
  if (op === "house-reset") {
    await act("scene", { thread: v, reset: true });
    modal.close();
    return;
  }
  if (op === "house-cast") {
    return openBox(
      "Choose speakers",
      notes(
        "Pick up to four. Everyone in the room hears this turn, including silent residents.",
      ) +
        `<form id="house-cast">${groupIds()
          .map((p) =>
            check(h(p.name), "sp-" + p.id, chosenSpeakers().includes(p.id)),
          )
          .join(
            "",
          )}${submit("Use selected speakers")}${B("Rotate automatically", "house-auto")}</form>`,
    );
  }
  if (op === "house-auto") {
    delete scenePicks[tid()];
    modal.close();
    render();
    return;
  }
  if (op === "house-note") {
    const d = dataOf($("#bridge-note"));
    if (d.text.length > 600)
      throw Error("Shorten the note to 600 characters for a lesson.");
    who = d.id;
    lesson();
    $("#lesson textarea").value = d.text;
    return;
  }
}
async function houseSubmit(k, d, value) {
  if (k === "house-course") {
    await act("course", { ...d, edit: d.edit === "1" });
    modal.close();
    toast("Discipline saved.");
    return;
  }
  if (k === "house-ritual") {
    const row = await act("ritual", { ...d, choice: value }, false);
    if (row.choice === "Teach") {
      go("Academy", row.ids[0]);
      return;
    }
    if (row.choice === "Gather") {
      go("Messages");
      thread = "house";
      scenePicks[tid()] = row.ids;
    }
    render();
    return;
  }
  if (k === "house-style") {
    d.tokens = Number(d.tokens);
    await act("scene", d);
    modal.close();
    toast("Scene saved.");
    return;
  }
  if (k === "house-cast") {
    const ids = groupIds()
      .filter((p) => d["sp-" + p.id])
      .map((p) => p.id);
    if (ids.length < 1 || ids.length > 4)
      throw Error("Choose one to four speakers.");
    scenePicks[tid()] = ids;
    modal.close();
    render();
  }
}
