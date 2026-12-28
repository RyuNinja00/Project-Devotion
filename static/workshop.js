// Original starting points for the local, editable character drafter.
const characterTypes = {
  "Devoted apprentice": {
    role: "Apprentice",
    traits:
      "Conscientious and quietly hungry for recognition. Keeps a list of firsts and rehearses alone before asking for an audience.",
    goal: "Earn a personal greeting ritual that I can perform without a reminder.",
    voice:
      "Soft, observant, occasionally breathless. Ask one precise question.",
    interests: "Private instruction, earned praise, collar protocol",
    focus: "Protocol",
    signature: "There’s one part I finally got right.",
    greeting: "I know the words by heart. May I try the entrance for you?",
    values: [38, 94, 64, 12],
  },
  "Playful challenger": {
    role: "Challenger",
    traits:
      "Bold, wickedly funny and scrupulous about the rules of a wager. Turns the smallest correction into a personal challenge.",
    goal: "Design a contest where my reward is your undivided attention.",
    voice: "Short challenges, fond sarcasm, a disarming moment of honesty.",
    interests: "Playful resistance, negotiations, rewards and forfeits",
    focus: "Composure",
    signature: "I’m ready to put my reputation on the line.",
    greeting:
      "If I make it through the first lesson without a correction, may I choose the second?",
    values: [78, 77, 90, 95],
  },
  "Exacting mentor": {
    role: "House tutor",
    traits:
      "A natural teacher with exacting standards. Finds receiving direction more intimate than giving it. Protects a novice’s dignity without softening a correction.",
    goal: "Teach a pair to anticipate each other and then trust them to lead.",
    voice:
      "Economical, dry and exact. Confident in company, candid in private.",
    interests: "High protocol, peer instruction, private correction",
    focus: "Mentoring",
    signature: "I’d value your eye on a small detail.",
    greeting:
      "I brought two notebooks. This one is for the things you’ll teach me.",
    values: [60, 86, 42, 31],
  },
  "Attentive host": {
    role: "Keeper of the table",
    traits:
      "A sociable perfectionist who remembers a guest’s smallest preference. Can charm two rivals into sharing a seat. Worries about being taken for granted.",
    goal: "Plan a supper that feels like a personal act of service.",
    voice: "Warm and conspiratorial. Let the details of a room tell the story.",
    interests: "Service, anticipation, public recognition",
    focus: "Service",
    signature: "I’ve saved you the first choice.",
    greeting:
      "Which detail would tell you that someone had prepared this room especially for you?",
    values: [96, 50, 82, 16],
  },
  "Reserved romantic": {
    role: "Archivist",
    traits:
      "An attentive listener who would sooner write a letter than interrupt. Patient enough to wait, proud enough to ask for the exact kind of praise she wants.",
    goal: "Find the courage to ask for a private ritual of my own.",
    voice:
      "A careful opening, a memorable last line. Speak plainly about trust.",
    interests: "Quiet rituals, affection, private devotion",
    focus: "Attunement",
    signature: "I find it easier to put this in writing.",
    greeting:
      "I left a letter under the silver tray. I’d like to be here when you open it.",
    values: [25, 59, 26, 9],
  },
  "Daring performer": {
    role: "Mistress of ceremonies",
    traits:
      "Thrives on anticipation. Can hold a room in silence, then blush at a single word of praise. Rehearses a new entrance for every occasion.",
    goal: "Earn the privilege of opening an evening under your direction.",
    voice:
      "A little theatrical, then unexpectedly vulnerable. Use concrete imagery.",
    interests: "Presentation, permission, praise and performance",
    focus: "Presentation",
    signature: "I’ve been saving the best part for you.",
    greeting:
      "Give me a cue and a doorway. Let’s see how long I can hold your gaze.",
    values: [88, 68, 97, 70],
  },
};
const driveLabels = {
  sociability: "Seeking company",
  ambition: "Independent practice",
  initiative: "Asking for attention",
  rivalry: "Competitive streak",
};
const makerPick = (arr) => arr[Math.floor(Math.random() * arr.length)];
function sketch(key) {
  const type = characterTypes[key] || makerPick(Object.values(characterTypes));
  const { values, ...info } = type;
  const name = makerPick(
    [
      "Mara",
      "Louise",
      "Iris",
      "Naomi",
      "Nadia",
      "Carmen",
      "Daphne",
      "Anika",
      "Pilar",
      "Ruth",
      "Mina",
      "Sofia",
      "Estelle",
      "Zora",
      "Noor",
      "Cleo",
      "Odette",
      "Ada",
      "Delia",
      "June",
      "Tess",
      "Sylvie",
      "Simone",
      "Margot",
    ].filter(
      (n) => !people().some((r) => r.name.toLowerCase() === n.toLowerCase()),
    ),
  );
  const look = makerPick([
    "Tall, broad shoulders, deep brown skin, close-cropped natural curls, oval face, silver nose stud.",
    "Petite and wiry, tawny skin, a blunt dark fringe, brown eyes, angular cheekbones.",
    "Full-figured, light olive skin, hazel eyes, a cascade of black curls and a dimple in her chin.",
    "Long-limbed and lean, cool fair complexion, ash-blonde pixie cut, grey eyes and a crooked smile.",
    "Muscular build, warm copper skin, long dark braid, high cheekbones and an expressive brow.",
    "Short and round, porcelain complexion, auburn curls, a scattering of freckles across her nose.",
    "Broad hips and strong arms, umber complexion, long silver locs, dark eyes and a gap-toothed smile.",
  ]);
  const background = makerPick([
    "A watchmaker by trade, she notices the timing of a pause before she hears the words.",
    "She restores old houses and sketches each new room in a pocket book.",
    "Once a stage manager, she still carries spare safety pins and a pencil.",
    "Years as a pastry chef taught her to wake early and work by feel.",
    "She plays chess by correspondence and keeps every letter.",
    "She makes her living recording strangers’ stories for a radio show.",
  ]);
  const skills = Object.fromEntries(
    Object.keys(s.disciplines).map((k) => [
      k,
      !Object.hasOwn(s.curriculum, k)
        ? Math.floor(Math.random() * 42) + (k === type.focus ? 35 : 0)
        : 0,
    ]),
  );
  return {
    ...info,
    name,
    age: 24 + Math.floor(Math.random() * 35),
    look,
    outfit: makerPick([
      "Charcoal silk shirt, high-waisted trousers and a narrow watch",
      "Sapphire wrap dress, brass cuff and black boots",
      "Ivory blouse, fitted burgundy waistcoat and wide-leg trousers",
      "Bronze satin slip dress with a long black cardigan",
    ]),
    schedule: makerPick(["Flexible", "Early riser", "Night owl"]),
    traits: type.traits + " " + background,
    skills,
    ...Object.fromEntries(
      Object.keys(driveLabels).map((k, i) => [
        k,
        Math.max(
          1,
          Math.min(100, values[i] + Math.floor(Math.random() * 15) - 7),
        ),
      ]),
    ),
  };
}
function drives(r) {
  return `<div class="duo drives">${Object.entries(driveLabels)
    .map(
      ([k, label], i) =>
        `<label><span class="spread">${label}<output>${r[k] ?? [55, 60, 55, 30][i]}</output></span><input aria-label="${label}" type="range" name="${k}" value="${r[k] ?? [55, 60, 55, 30][i]}" min="0" max="100"></label>`,
    )
    .join("")}</div>`;
}
function edit(r = {}, draftId = "") {
  showForm = r.id || "";
  const create = !r.id;
  const seed = create
    ? `<div class="seedBox">${meta("Character workshop · local drafter")}<div class="row wraprow">${select("Starting point", "archetype", [["", "Surprise me"], ...Object.keys(characterTypes)])}${btn("spark", "Draft character", "maker-roll", "", "gold")}</div><div class="row wraprow">${B("Reroll personality", "maker-personality", "", "flat")}${B("Reroll appearance", "maker-appearance", "", "flat")}</div>${tiny("Replaces the selected fields in this form. Limits and romance stay as set. Nothing changes in the house until you move her in.")}</div>
 <details><summary>Import a character card</summary>${input("Character card JSON", "card", "", "file", 'accept=".json"')}</details>`
    : "";
  const ai = create && !draftId && s.lab.active
    ? `<div class="row wraprow">${btn("spark", "Draft from an idea", "maker-author")}${tiny("Optional AI starting point; you review and edit the result before move-in.")}</div>`
    : "";
  const portrait = create
    ? `<details open><summary>Starting identity portrait · optional</summary>
      ${input("Choose a solo PNG, JPEG or WebP · up to 8 MB", "arrivalFile", "", "file", 'accept="image/png,image/jpeg,image/webp"')}
      <img id="arrival-preview" alt="Selected arrival portrait" hidden style="max-width:160px;max-height:200px;object-fit:contain">
      ${check("This image depicts a fictional adult aged 21 or older, and I have permission to use it.", "arrivalConfirmed")}
      ${check("Open portrait setup after moving in", "openPortraitSetup")}
      ${tiny("A chosen image becomes the first ♥ primary at move-in. It is not uploaded until you move in and is not stored in text drafts. Alternatively open portrait setup after creating the resident to import or generate a portrait yourself.")}</details>`
    : "";
  openBox(
    create ? "Create a resident" : "Edit " + h(r.name),
    `<form id="person" data-draft="${h(draftId)}" data-resident="${h(r.id || "")}">${ai}${seed}
 <div class="duo">${input("Name", "name", r.name, "text", "required maxlength=36")}${input("Adult age", "age", r.age ?? "", "number", "required min=21 max=99")}</div>
 <div class="duo">${input("House role", "role", r.role || "Resident", "text", "required maxlength=64")}${select("Routine", "schedule", ["Early riser", "Flexible", "Night owl"], r.schedule || "Flexible")}</div>
 ${area("Personality and background", "traits", r.traits, 3000, "required")}
 <div class="duo">${area("How she speaks", "voice", r.voice, 500)}${area("Personal ambition", "goal", r.goal, 500)}</div>
 ${area("Opening message", "greeting", r.greeting || "It’s good to be here. Where do we begin?", 800, "required")}
 ${input("Opening line when asking for attention", "signature", r.signature, "text", "maxlength=200")}
 ${meta("When left to her own devices")}
 ${drives(r)}
 ${tiny("Set a drive to zero to switch off that behavior. A partner can still propose a wager. Your own invitations and assignments take priority.")}
 ${select("Practice focus", "focus", [["", "Follow approved lessons and weaker skills"], ...Object.keys(s.disciplines)], r.focus || "")}
 <div class="duo">${area("Interests and dynamics", "interests", r.interests, 700)}${area("Hard limits", "limits", r.limits, 700)}</div>
 ${check("Open to romance with other consenting residents", "romance", r.romance)}
 ${area("Physical description for photos", "look", r.look, 800, "required")}
 ${
   create
     ? input(
         "Arrival outfit",
         "outfit",
         r.outfit ?? "A tailored charcoal suit",
         "text",
         "required maxlength=400",
       ) +
       `<details><summary>Starting skills · 0–100</summary><div class="duo">${Object.keys(
         s.disciplines,
       )
         .map((k, i) =>
           input(
             h(k),
             "sk-" + i,
             r.skills?.[k] ?? 0,
             "number",
             "required min=0 max=100",
           ),
         )
         .join("")}</div></details>`
     : ""
 }
 ${portrait}
 <label class="check"><input type="checkbox" required>Fictional adult, age 21 or older</label>
 <div class="row wraprow">${submit(create ? "Move in" : "Save profile")}${create ? B(draftId ? "Update draft" : "Save draft", "maker-save") : ""}</div></form>`,
  );
}
document.addEventListener("input", (e) => {
  if (e.target.closest("#person") && e.target.type === "range")
    e.target.parentElement.querySelector("output").value = e.target.value;
});
function fillMaker(f, d) {
  for (const k of [
    "name",
    "age",
    "role",
    "traits",
    "voice",
    "goal",
    "greeting",
    "signature",
    "focus",
    "look",
    "outfit",
    "schedule",
    "limits",
    "interests",
    ...Object.keys(driveLabels),
  ]) {
    if (!Object.hasOwn(d, k) || d[k] == null || typeof d[k] === "object")
      continue;
    const el = f.elements.namedItem(k);
    if (
      !el ||
      (el.tagName === "SELECT" &&
        ![...el.options].some((o) => o.value === d[k]))
    )
      continue;
    el.value = d[k];
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }
  Object.keys(s.disciplines).forEach((k, i) => {
    const val = d.skills?.[k] ?? (Object.hasOwn(d, k) ? d[k] : null);
    if (Number.isInteger(val)) f.elements["sk-" + i].value = val;
  });
  f.querySelector("input[required][type=checkbox]").checked = false;
}
function makerData(f) {
  const data = dataOf(f);
  delete data.card;
  delete data.archetype;
  delete data.arrivalFile;
  delete data.arrivalConfirmed;
  delete data.openPortraitSetup;
  delete data[""];
  if (f.dataset.resident) data.id = f.dataset.resident;
  else {
    data.skills = {};
    Object.keys(s.disciplines).forEach((k, i) => {
      data.skills[k] = data["sk-" + i];
      delete data["sk-" + i];
    });
  }
  return data;
}
function authorStatus() {
  const job = s.jobs.find(
    (j) => j.kind === "author" && j.status !== "Cancelled",
  );
  if (!job || job.status === "Complete") return "";
  return B(
    I("spark") +
      h(
        job.status === "Failed"
          ? "Draft failed · " + job.error + " · View queue"
          : "Writing character draft · " + job.status,
      ),
    "jobs",
    "",
    "notice",
  );
}
function shelf() {
  openBox(
    "Character drafts",
    notes(
      "Saved privately with this estate. A draft has no history, conversations or photographs. Moving in keeps the draft for reuse.",
    ) +
      (s.lab.active
        ? btn("spark", "Draft from an idea", "maker-author", "", "gold")
        : notes(
            "For AI drafts from a description, select a conversation model in Model Lab or Settings.",
          )) +
      s.drafts
        .map(
          (x) =>
            `<div class="spread wraprow line"><div><h3>${h(x.data.name)}</h3>${tiny(x.data.role + " · " + stamp(x.at))}</div><div class="row wraprow">${B("Continue", "maker-open", x.id)}${B("Delete", "maker-delete", x.id, "flat")}</div></div>`,
        )
        .join("") +
      `<div class="mt">${btn("plus", "New draft", "new", "", "gold")}</div>`,
  );
}
function resetPanel(i) {
  const r = person(i),
    o = s.origins[i];
  openBox(
    "Reset " + h(r.name),
    `<form id="maker-reset"><input type="hidden" name="id" value="${i}">
 ${meta("Starting point · " + o.origin)}${notes(o.personality.role + " · " + o.personality.goal)}
 <details><summary>Inspect starting personality and skills</summary>${notes(o.personality.traits)}${notes(
   Object.keys(s.disciplines)
     .map((k) => k + " " + (o.skills[k] || 0))
     .join(" · "),
 )}</details>
 ${select("What should change?", "mode", [
   ["personality", "Restore personality only"],
   ["progress", "Reset progress, keep current personality"],
   ["full", "Restore personality and reset progress"],
   ["mark", "Set current personality and skills as starting point"],
 ])}
 <div id="resetScope"></div>
 ${tiny("Always keeps identity, age, appearance, photos, wardrobe, limits and romance settings. A whole-estate checkpoint is saved first in Vault. Device playback stops.")}
 ${check("I understand the selected change", "confirm")}
 ${submit("Confirm change")}</form>`,
  );
  const sel = $("#maker-reset select");
  const update = () => {
    $("#resetScope").textContent = {
      personality:
        "Restores role, routine, traits, voice, greeting, goals, interests, drives and focus. Clears style feedback. Lessons, memories, bonds and messages stay.",
      progress:
        "Resets skills, practice, privileges, lessons, private messages, scene settings, feedback, journal, memories, invitations and bonds. Shared history remains archived. Other residents remember the past.",
      full: "Restores the starting personality and resets all personal progress, private messages, lessons, practice, privileges, feedback, journal, invitations and bonds. Shared history and others’ memories remain.",
      mark: "Replaces her starting personality and skills with their current values. Future resets will use this point. Her current progress is unchanged.",
    }[sel.value];
    $("#maker-reset [name=confirm]").checked = false;
  };
  sel.addEventListener("change", update);
  update();
}
async function makerAction(op, v) {
  if (op === "maker-author") {
    if (!s.lab.active) throw Error("Select a conversation model first.");
    const form = $("#person");
    if (form?.classList.contains("dirty") &&
        !confirm("Start a separate AI draft? Unsaved edits in this form will be lost."))
      return;
    return openBox(
      "Draft from an idea",
      `<form id="maker-idea">${area("Describe a fictional adult resident", "idea", "", 1400, 'required placeholder="A meticulous stage manager in her forties who craves private praise but refuses to lose a wager…"')}${tiny("Sends this idea and drafting instructions to " + s.lab.active + ". No profiles, chats or images are sent. This may use provider credits. Review the result in Drafts before moving her in.")}${submit("Generate one draft")}</form>`,
    );
  }
  if (op === "maker-shelf") return shelf();
  if (op === "maker-open")
    return edit(s.drafts.find((z) => z.id === v).data, v);
  if (op === "maker-delete") {
    if (
      confirm(
        "Delete this draft? Residents already in the house are unchanged.",
      )
    ) {
      await act("draft", { id: v, delete: true });
      shelf();
    }
    return;
  }
  if (op === "maker-copy") {
    const r = person(v);
    return edit({
      ...r,
      id: "",
      name: "",
      romance: false,
      outfit: r.outfits[r.wear].text,
    });
  }
  if (op === "maker-reset") return resetPanel(v);
  const f = $("#person");
  if (op === "maker-save") {
    if (f.elements.arrivalFile?.files.length &&
        !confirm("Save only the written draft? The selected portrait will not be stored."))
      return;
    const data = makerData(f);
    if (!data.name.trim()) throw Error("Give this draft a name first.");
    if (f.elements.age.value && !f.elements.age.reportValidity()) return;
    await act("draft", { data, id: f.dataset.draft });
    return shelf();
  }
  const d = sketch(f.elements.archetype.value);
  if (op === "maker-personality") {
    for (const k of ["look", "name", "age", "outfit", "skills"]) delete d[k];
  }
  fillMaker(
    f,
    op === "maker-appearance" ? { look: d.look, outfit: d.outfit } : d,
  );
}
