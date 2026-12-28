function profiles() {
  const r = P();
  let mid = "";
  if (profileTab === "Overview")
    mid =
      panel(
        "Personality",
        notes(r.traits) +
          (r.voice ? meta("Voice") + notes(r.voice) : "") +
          meta("Personal ambition") +
          notes(r.goal) +
          meta("Interests") +
          notes(r.interests) +
          meta("Boundaries") +
          notes(r.limits || "Discuss before a scene.") +
          badge(
            r.romance ? "Open to resident romance" : "Platonic with residents",
          ),
      ) +
      panel(
        "When you’re away",
        (r.signature ? notes("“" + r.signature + "”") : "") +
          badge(r.focus || "Adaptive practice") +
          Object.entries(driveLabels)
            .map(([k, n]) => metric(n, r[k]))
            .join("") +
          studyList(r) +
          btn("spark", "Decision diary", "mind-resident", r.id, "mt"),
      ) +
      panel(
        "Earned privileges",
        r.privileges
          .map((g) => line(g.skill + " · " + g.text, "house-revoke", g.id))
          .join("") || empty("Grant a privilege when you approve a lesson."),
      ) +
      panel(
        "Standing instructions",
        r.rules
          .map(
            (m) =>
              line(m.text, "rule", m.id) +
              (m.correction
                ? tiny("Previous correction · " + m.correction)
                : "") +
              (m.note ? notes("On approval · " + m.note) : ""),
          )
          .join("") || empty("Approved lessons appear here."),
      );
  if (profileTab === "Skills")
    mid = skills(r) + btn("plus", "Set a lesson", "lesson", who, "gold");
  if (profileTab === "Journal")
    mid = panel(
      "Private journal",
      s.view === "Immersive"
        ? notes("Journals are hidden in immersive mode.")
        : r.journal
            .map((x) => `<p>${tiny(stamp(x.at))}<br>${h(x.body)}</p>`)
            .join("") || empty("Entries appear as time advances."),
    );
  if (profileTab === "Memory")
    mid =
      panel(
        "Style feedback",
        r.feedback
          .map((x) =>
            line(
              x.direction + " · " + x.aspect + (x.text ? " — " + x.text : ""),
              "removeFeedback",
              x.id,
            ),
          )
          .join("") ||
          notes(
            "Use Feedback on a private reply to guide the character’s voice and manner.",
          ),
      ) +
      panel("Personal memories", memory(r.id, r.memories)) +
      panel("House preferences", memory("", s.preferences));
  if (profileTab === "Wardrobe") mid = wardrobe(r);
  return (
    section(
      "Residents",
      `<div class="row wraprow">${s.lab.active ? btn("spark", "Draft from an idea", "maker-author") : ""}${B("Drafts · " + s.drafts.length, "maker-shelf")}${btn("plus", "Add resident", "new", "", "gold")}</div>`,
    ) +
    authorStatus() +
    pick() +
    `<div class="columns bio"><section class="panel bioCard"><img src="${pic(r)}" class="headshot" alt="${h(r.name)}">${meta(r.role)}<h2>${h(r.name)}, ${r.age}</h2><div class="row wraprow">${badge(r.mood)}${badge(r.room)}</div>${metric("Trust", r.trust)}${btn("Messages", "Message", "chat", r.id, "full gold")}<div class="row wraprow mt">${B("Edit profile", "edit", r.id)}${B("Studio", "studio", r.id)}${B("Export card", "export", r.id)}${B("Copy to draft", "maker-copy", r.id)}${B("Reset", "maker-reset", r.id, "flat")}</div></section><div>${tabs(["Overview", "Skills", "Memory", "Journal", "Wardrobe"], profileTab, "profileTab")}${mid}</div></div>`
  );
}
function line(text, op, v) {
  return `<div class="spread line"><p>${h(text)}</p>${B(I("close", 16), op, v, "icon", 'aria-label="Remove"')}</div>`;
}
function memory(i, items) {
  return (
    `<form class="memory"><input type="hidden" name="id" value="${i}">${area(i ? "Private detail or preference" : "What should everyone know about your preferences?", "text", "", 800, "required")}${submit("Remember")}</form>` +
    items.map((x) => line(x.text, "forget", i + "|" + x.id)).join("")
  );
}
function skills(r) {
  return panel(
    "Skill development",
    Object.entries(r.skills)
      .map(
        ([k, v]) =>
          `<div class="metric"><div class="spread">${B(h(k), "lessonSkill", k, "link")}<small>${rank(v)} · ${v}</small></div>${progress(v)}</div>`,
      )
      .join(""),
  );
}
function taskRow(t) {
  const r = person(t.resident);
  return B(
    `<span class="row">${avatar(r, 36)}<span>${h(r.name)} · ${h(t.skill)}${progress((t.done / t.duration) * 100)}</span></span>${badge(t.state)}`,
    "review",
    t.id,
    "task",
  );
}
function academy() {
  const idea = s.suggestions[who];
  const current = s.tasks.filter((t) => t.state !== "Approved");
  return (
    section(
      "Training academy",
      btn("plus", "New lesson", "lesson", "", "gold"),
    ) +
    `<div class="columns"><div>${panel("Active assignments", current.map(taskRow).join("") || empty("No active assignments. Teach a skill to begin."), btn("Clock", "Advance", "advance"))}${panel("Suggested by " + h(P().name), notes(idea.reason) + badge(idea.skill) + notes(idea.brief) + btn("plus", "Use suggestion", "suggest", who, "full"))}${panel(
      "Completed",
      s.tasks
        .filter((t) => t.state === "Approved")
        .slice(0, 20)
        .map(taskRow)
        .join("") || empty("Approved lessons will be recorded here."),
    )}${panel("How training works", notes("Each resident has one active assignment. Practice runs from 7 AM through 10 PM. Review the demonstration to raise the skill and record the instruction. A more skilled mentor gives a bonus when she attends practice."))}</div><div>${pick()}${curriculumPanel()}${skills(P())}</div></div>`
  );
}
function lesson(skill = "Protocol") {
  openBox(
    "Assign a lesson",
    `<form id="lesson">${select("Student", "id", names(), who)}${select("Discipline", "skill", Object.keys(s.disciplines), skill)}<div id="guide"></div>${area("Your instructions", "brief", "", 600, 'placeholder="When I enter, wait for my nod before you greet me." required')}${select(
      "Practice time",
      "duration",
      [1, 2, 3, 4, 6, 8, 12].map((x) => [x, x + " estate hours"]),
      2,
    )}${submit("Assign lesson")}</form>`,
  );
  changeGuide();
}
function changeGuide() {
  let form = $("#lesson"),
    r = person(form.elements.id.value),
    k = form.elements.skill.value;
  const eligible = people()
    .filter((o) => o.skills[k] > r.skills[k])
    .map((o) => [o.id, o.name + " · " + o.skills[k]]);
  $("#guide").innerHTML =
    notes(s.disciplines[k] + " Current level " + r.skills[k] + ".") +
    (s.curriculum[k]
      ? B("Use exercise for this level", "house-exercise", "", "link")
      : "") +
    select(
      "Mentor",
      "mentor",
      [["", "Independent practice"], ...eligible],
      r.mentor,
    );
}
function review(id) {
  const t = s.tasks.find((t) => t.id === id);
  if (!t) return;
  who = t.resident;
  openBox(
    h(P().name) + " · " + h(t.skill),
    badge(t.state) +
      `<p>${h(t.brief)}</p>` +
      tiny(
        t.done +
          " of " +
          t.duration +
          " practice hours · " +
          (t.mentor ? "Mentor " + person(t.mentor).name : "Independent"),
      ) +
      progress((t.done / t.duration) * 100) +
      (t.state !== "Approved" && P().study[t.skill]?.bonus
        ? notes(
            "Rehearsal bonus on approval · +" +
              P().study[t.skill].bonus +
              " up to mastery",
          )
        : t.bonus
          ? notes("Rehearsal bonus · +" + t.bonus)
          : "") +
      (t.demo ? bubble(who, t.demo) : "") +
      (t.feedback ? notes(t.feedback) : "") +
      (t.state === "Ready"
        ? `<form id="review"><input type="hidden" name="task" value="${t.id}">${area("Feedback to keep with the lesson", "feedback")}${input("Privilege on approval · optional", "privilege", "", "text", 'maxlength="200" placeholder="Choose the collar for our next private ritual."')}${tiny("Only approval grants this. Retire it in Residents → Overview.")}<div class="row wraprow"><button type="submit" value="approve" class="gold">Approve lesson</button><button type="submit" value="revise">Practice again</button></div></form>`
        : t.state !== "Approved"
          ? btn("Clock", "Advance time", "advance")
          : "") +
      `<div class="row wraprow mt">${btn("Messages", "Discuss", "chat", who)}${t.state !== "Approved" ? B("Withdraw", "withdraw", t.id, "flat") : ""}</div>`,
  );
}
function bubble(i, body, id = "", cut = false) {
  const r = person(i);
  return `<div class="bubble ${r ? "" : "mine"}">${r ? avatar(r, 36) : ""}<div><small>${r ? h(r.name) : "You"}</small><p>${h(body)}</p>${cut ? badge("Provider reached the reply limit") : ""}${id ? B("Remember", "pin", id, "link") + (r ? B(P().feedback.some((x) => x.id === id) ? "Edit feedback" : "Feedback", "feedback", id, "link") : "") : ""}</div></div>`;
}
function tid() {
  return thread === "house" ? "room/" + s.location : who;
}
function messages() {
  const group = thread === "house",
    available = !group || groupIds().length;
  const log = s.chats[tid()] || [],
    model = s.lab.active;
  return (
    section(
      "Conversations",
      '<div class="row wraprow">' +
        btn("Handy", "Handy", "nav", "Handy") +
        btn("Studio", "Studio", "studio", who) +
        "</div>",
    ) +
    `<div class="messages"><section class="roster">${btn("Rooms", "In this room", "group", "", group ? "active" : "flat")}${people()
      .map((r) =>
        B(
          avatar(r, 36) + h(r.name),
          "chat",
          r.id,
          !group && who === r.id ? "active" : "flat",
        ),
      )
      .join("")}</section>
 <div class="chatbox panel"><div class="spread"><div><h3>${h(group ? s.location : P().name)}</h3>${tiny(
   group
     ? chosenSpeakers()
         .map(person)
         .map((r) => r.name)
         .join(", ")
     : P().mood + " · " + P().room,
 )}</div>${model ? badge("AI · " + s.lab.active) : B("Scripted mode · Connect AI", "nav", "Settings", "link")}</div>
 ${!group && openLetters().some((x) => x.who[0] === who) ? B("View pending invitation " + I("right", 16), "nav", "House life", "link") : ""}
 ${sceneTools(group, available)}
 <div id="stream">${log.map((x) => bubble(x.author, x.body, group ? "" : x.id, x.cut)).join("") || empty(available ? "Say something to begin." : "Visit a shared room with residents first.")}${replyStatus()}</div>
 <form id="send"><textarea maxlength="3500" required name="message" id="message" rows="2" placeholder="Write a message…" data-thread="${h(tid())}">${h(drafts[tid()] || "")}</textarea><button class="gold" ${available ? "" : "disabled"}>Send ${I("right")}</button></form>
 ${model ? tiny("Enter to send · Shift + Enter for a new line · Red stops the session.") : tiny("Offline replies use scripted topics. Try “What happened today?” or “Show me your lesson.”")}</div></div>`
  );
}
function wardrobe(r) {
  return panel(
    "Wardrobe",
    r.outfits
      .map(
        (o, i) =>
          `<div class="line">${o.ref ? image(getCard(o.ref), "thumb") : ""}<h4>${h(o.name)}</h4>${notes(o.text)}<div class="row">${i === r.wear ? badge("Wearing") : B("Wear", "wear", o.id)}${B("Edit", "editOutfit", o.id, "flat")}</div></div>`,
      )
      .join(""),
    btn("plus", "Outfit", "editOutfit"),
  );
}
function outfit(id) {
  const o = P().outfits.find((x) => x.id === id) || {};
  openBox(
    "Wardrobe",
    `<form id="outfit"><input type="hidden" name="item" value="${id}">${input("Name", "name", o.name, "text", "required maxlength=64")}${area("Styling and accessories", "text", o.text, 400, "required")}${area("Corrections to remember", "notes", o.notes, 240)}${select(
      "Outfit photo",
      "ref",
      [
        ["", "No garment reference"],
        ...P()
          .photos.filter((p) => !(p.meta.ids?.length > 1))
          .map((p) => [p.id, p.label + " · " + p.id.slice(0, 4)]),
      ],
      o.ref,
    )}${submit("Save & wear")}</form>`,
  );
}
function negativePrompt(text) {
  return text ? meta("ComfyUI negative prompt") + notes(text) : "";
}
function studio() {
  const r = P(),
    photos = r.photos.filter(
      (p) =>
        filter === "All" ||
        (filter === "Favorites" ? p.star : r.refs.includes(p.id)),
    );
  return (
    section("Photo studio", btn("plus", "Import photo", "upload")) +
    pick() +
    (!r.refs.length ? panel("Set up the first identity portrait",
      notes("Import your own solo portrait or use Camera to request one from the configured image engine. Check the result in Gallery and choose Set primary (♥). Nothing is generated automatically by arriving here."),
      B("Import portrait", "upload", "", "gold")) : "") +
    tabs(["Camera", "Gallery", "Wardrobe", "Queue"], studioTab, "studioTab") +
    (studioTab === "Wardrobe"
      ? wardrobe(r)
      : studioTab === "Queue"
        ? jobs()
        : studioTab === "Gallery"
          ? tabs(["All", "Favorites", "References"], filter, "filter") +
            `<div class="gallery">${photos.map(tile).join("") || empty("No matching photographs.")}</div>`
          : `<div class="columns"><div>${panel(
              "Compose a photograph",
              `<form id="camera">
 ${select("Composition", "pose", s.poses, s.poses[0])}${select("Location", "room", Object.keys(s.rooms), r.room)}
 ${select("Second resident", "partner", [["", "Solo"], ...names().filter(([i]) => i !== who)], "")}
 ${tiny("Saved outfit · " + r.outfits[r.wear].name)}
 ${check("Include saved wardrobe for this shot", "wardrobe", true)}
 ${check("Try a new face from the written profile only", "fresh")}
 ${tiny("Your image provider applies its content rules. Only visual descriptions and selected references are sent.")}
 <div class="row wraprow">${B("Preview prompt", "preview")}${s.config.image_mode === "Off" ? B("Set up images", "nav", "Settings", "gold") : submit("Generate photograph")}</div></form>`,
              badge(s.config.image_mode),
            )}
 ${panel("Identity references", `<div class="references">${r.refs.map((id) => tile(getCard(id))).join("")}${r.refs.length < 3 ? btn("plus", "Add", "upload") : ""}</div>` + notes(r.look) + tiny("The heart is the primary identity. Choose another gallery portrait to add an angle or rate the likeness."), B("Edit", "edit", who, "link"))}</div>
 <div>${panel("Recent photographs", `<div class="gallery small">${r.photos.slice(0, 4).map(tile).join("") || empty("Import a portrait or generate a first appearance.")}</div>`, B("View all", "studioTab", "Gallery", "link"))}${jobs(3)}</div></div>`)
  );
}
function tile(p) {
  let r = P();
  return B(
    image(p) +
      `<span>${r.refs[0] === p.id ? "♥ Primary" : r.refs.includes(p.id) ? "♥ Angle" : p.star ? "★ Saved" : h(p.label)}</span>`,
    "photo",
    p.id,
    "tile",
  );
}
function photo(id) {
  const p = getCard(id);
  if (!p) return;
  const r = P(),
    solo = !(p.meta.ids?.length > 1);
  anchor = id;
  openBox(
    h(p.label),
    image(p, "large") +
      `<div class="row wraprow mt">${solo ? B(r.refs[0] === p.id ? "♥ Primary" : "Set primary", "primary", id) + (!r.refs.includes(id) || r.refs[0] !== id ? B(r.refs.includes(id) ? "Remove angle" : "Add angle", "angle", id) : "") + B("Outfit reference", "wardrobe", id) : ""}${B(p.star ? "★ Saved" : "☆ Favorite", "star", id)}<a download href="${p.src}">Download</a></div>` +
      (solo
        ? `<form id="rate">${select(
            "Likeness",
            "rating",
            [
              [0, "Unrated"],
              [1, "Good match"],
              [-1, "Needs correction"],
            ],
            p.rating,
          )}${input("Visual detail to preserve or avoid", "feedback", p.feedback, "text", "maxlength=240")}${submit("Save feedback")}</form>`
        : "") +
      (p.prompt
        ? `<details><summary>Generation details</summary>${notes(p.prompt)}${negativePrompt(p.meta.negative)}${tiny(p.meta.engine + " · " + p.meta.model + " · " + p.meta.refs.length + " references")}</details>`
        : "") +
      (!r.refs.includes(id)
        ? B("Remove from gallery", "delete", id, "flat danger")
        : ""),
  );
}
function jobs(count = 35) {
  return panel(
    "Generation queue",
    s.jobs
      .slice(0, count)
      .map(
        (j) =>
          `<div class="line"><div class="spread">${h(j.label)}${badge(j.status)}</div>${j.error ? notes(j.error) + (j.kind === "decision" ? B("Decisions", "mind-tab", "Decisions") : B("Retry", "retry", j.id)) : ""}${["Queued", "Working"].includes(j.status) ? B("Cancel", "cancel", j.id, "link") : ""}</div>`,
      )
      .join("") || empty("The queue is empty."),
  );
}

function settings() {
  const c = s.config;
  return (
    section("Settings", B("Sign out", "logout")) +
    `<div class="columns"><div>
 ${panel(
   "House rules",
   `<form id="settings">
 ${input("Estate name", "name", s.name, "text", "required maxlength=50")}${input("How residents address you", "title", s.title, "text", "required maxlength=40")}
 ${area("Household hard limits for roleplay", "limits", s.limits, 1000)}${tiny("The model receives these limits as instructions. Use Stop at any time to pause the house and discard queued output.")}
 ${select("View", "view", ["Immersive", "Observer", "Administrator"], s.view)}
 ${tiny("Immersive hides private journals and unseen encounters. Observer shows the estate log. Administrator adds a state inspector.")}
 ${select(
   "Clock",
   "speed",
   [
     [0, "Manual"],
     [1, "Real time"],
     [6, "6× · one hour in ten minutes"],
     [24, "24× · one day per hour"],
     [60, "60× · one hour per minute"],
   ],
   s.speed,
 )}
 ${notes("Resident decisions · " + s.agency.mode + (s.agency.auto ? " · automatic" : " · on demand") + ". Configure separately in House life.")}
 ${check("Let AI write public encounter dialogue when idle", "background", s.background)}
 ${check("Queue an automatic pair portrait for eligible public encounters, at most once per estate day", "photoAuto", s.photoAuto)}
 ${tiny("Background options send data to your configured providers and may incur charges. Automatic capture requires two references.")}
 ${submit("Save house rules")}</form>`,
 )}
 ${panel("House preferences", memory("", s.preferences))}
 ${s.view === "Administrator" ? panel("State inspector", `<details><summary>Inspect this save</summary><pre>${h(JSON.stringify(s, null, 2))}</pre></details>`) : ""}
 ${jobs(4)}</div>
 <div><form id="config" class="panel"><h3>Model connections</h3>${B("Model Lab · select active routes", "nav", "Model Lab")}${notes("This chat endpoint is used when the main route is Settings. Active route · " + (s.lab.active || "Scripted"))}${notes("Use a trusted server. Keys stay on the host in the estate database. Changing a server address clears its old key.")}
 ${meta("Dialogue · OpenAI-compatible")}
 ${input("Base URL including /v1", "text_url", c.text_url, "url", 'placeholder="http://your-pc:1234/v1"')}
 ${input("Loaded model ID", "text_model", c.text_model, "text", 'placeholder="Glimmer model identifier"')}
 ${input(c.text_key ? "API key · saved" : "API key if required", "text_key", "", "password", 'autocomplete="new-password"')}
 ${c.text_key ? check("Remove stored chat key", "clear_text") : ""}
 ${tiny("Leave the model ID blank for scripted mode. Private chat sends profile, context, pinned memories and recent messages.")}
 <hr>${meta("Photo studio")}
 ${select("Image engine", "image_mode", ["Off", "ComfyUI", "OpenAI-compatible"], c.image_mode)}
 ${input("ComfyUI root or compatible /v1 URL", "image_url", c.image_url, "url", 'placeholder="http://your-pc:8188"')}
 ${input("Klein diffusion filename or editing model ID", "image_model", c.image_model, "text", 'placeholder="Installed diffusion model filename"')}
 ${input(c.image_key ? "Image API key · saved" : "Image API key if required", "image_key", "", "password", 'autocomplete="new-password"')}
 ${c.image_key ? check("Remove stored image key", "clear_image") : ""}
 ${select("Maximum photos accepted by editor", "refs", [1, 2, 3, 4], c.refs)}
 <details><summary>ComfyUI · FLUX.2 Klein</summary>${input("Text encoder", "encoder", c.encoder)}${input("VAE", "vae", c.vae)}${input("Sampling steps", "steps", c.steps, "number", "min=1 max=50 required")}</details>
 ${submit("Save connections")}
 ${tiny("Save before testing. Chat sends a small request. The image test checks capabilities only.")}
 <div class="row wraprow">${B("Test chat", "probe", "text")}${B("Test images", "probe", "image")}</div></form></div></div>`
  );
}
function vault() {
  return (
    section("Save points") +
    `<div class="columns"><div>${panel("Create a checkpoint", `<form id="checkpoint">${input("Name", "name", stamp(s.time), "text", "required maxlength=60")}${submit("Save checkpoint")}</form>` + notes("Time, relationships, characters, gallery, lessons and chats are included. Provider settings are shared across saves. Restoring creates a safety copy and disables automatic time and background requests. Keep one of the 24 slots free."))}</div><div>${panel("Your checkpoints", s.saves.map((x) => `<div class="line"><h4>${h(x.name)}</h4>${tiny(stamp(x.at))}<div class="row mt">${B("Restore", "restore", x.id)}${B("Delete", "removeSave", x.id, "flat danger")}</div></div>`).join("") || empty("No checkpoints yet."), badge(s.saves.length + "/24"))}</div></div>`
  );
}
