function dataOf(f) {
  const rec = Object.fromEntries(new FormData(f));
  f.querySelectorAll("[type=checkbox]").forEach(
    (el) => (rec[el.name] = el.checked),
  );
  f.querySelectorAll("[type=number],[type=range]").forEach(
    (el) => (rec[el.name] = Number(el.value)),
  );
  return rec;
}
function download(name, data) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function asData(file) {
  return new Promise((ok, no) => {
    let rd = new FileReader();
    rd.onload = () => ok(String(rd.result).split(",")[1]);
    rd.onerror = () => no(Error("Could not read image."));
    rd.readAsDataURL(file);
  });
}
async function readPortrait(file) {
  if (!file?.size || file.size > 8388608)
    throw Error("Choose an image up to 8 MB.");
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type))
    throw Error("Choose a PNG, JPEG or WebP image.");
  const img = new Image();
  const src = URL.createObjectURL(file);
  try {
    img.src = src;
    await img.decode();
  } finally {
    URL.revokeObjectURL(src);
  }
  return asData(file);
}
async function submitResident(f, submitted, setup) {
  const data = makerData(f), epoch = sessionEpoch;
  const current = () => sessionEpoch === epoch && modal.open && $("#person") === f;
  f.inert = true;
  let sent = false;
  try {
    if (!data.id && submitted.arrivalFile?.name) {
      if (!submitted.arrivalConfirmed)
        throw Error("Confirm permission to use the selected arrival portrait.");
      const file = submitted.arrivalFile;
      data.arrivalPortrait = { confirmed: true, label: file.name.slice(0, 100),
        data: await readPortrait(file) };
      if (!current()) return;
    }
    if (!current()) return;
    sent = true;
    const id = await act("profile", data, false);
    if (!current()) {
      if (sessionEpoch === epoch && s) toast("Profile saved. Open Residents to review it.");
      return;
    }
    go(!data.id && setup ? "Studio" : "Residents", id);
  } catch (error) {
    if (current()) throw error;
    if (sent && sessionEpoch === epoch && s)
      toast("Profile save not confirmed. Check Residents before trying again.");
  } finally {
    f.inert = false;
  }
}
async function submitPortrait(f, d) {
  const resident = f.dataset.resident, epoch = sessionEpoch;
  const current = () => sessionEpoch === epoch && modal.open &&
    $("#upload") === f && who === resident;
  if (!resident || !current()) return;
  if (d.confirmed !== true)
    throw Error("Confirm permission to use the selected portrait.");
  f.inert = true;
  let sent = false;
  try {
    const data = await readPortrait(d.file);
    // The user may close the upload or change resident while decoding.
    // Never infer the destination from the current page after an await.
    if (!current()) return;
    sent = true;
    const id = await act("upload", {
      id: resident, confirmed: true, label: d.file.name.slice(0, 100), data,
    }, false);
    if (!current()) {
      if (sessionEpoch === epoch && s)
        toast("Portrait imported. Open the original resident’s Gallery to review it.");
      return;
    }
    render();
    photo(id);
  } catch (error) {
    if (current()) throw error;
    if (sent && sessionEpoch === epoch && s)
      toast("Portrait import not confirmed. Check the original resident’s Gallery before retrying.");
  } finally {
    f.inert = false;
  }
}
function userError(e) {
  if (e instanceof StaleResponse) return;
  if (modal.open) {
    modal.querySelector(".error")?.remove();
    modal.insertAdjacentHTML(
      "afterbegin",
      `<div class="error">${h(e.message)}</div>`,
    );
    modal.scrollTop = 0;
  } else toast(e.message);
}
document.addEventListener("input", (e) => {
  if (e.target.form) e.target.form.classList.add("dirty");
  if (e.target.id === "message") rememberDraft(e.target, true);
});
document.addEventListener("change", async (e) => {
  const el = e.target;
  if (
    el.form?.getAttribute("id") === "lesson" &&
    ["skill", "id"].includes(el.name)
  )
    changeGuide();
  if (el.name === "arrivalFile") {
    const form = el.form, file = el.files[0], preview = form.querySelector("#arrival-preview");
    if (!preview) return;
    preview.hidden = true;
    preview.removeAttribute("src");
    form.elements.arrivalConfirmed.checked = false;
    if (!file) return;
    try {
      const content = await readPortrait(file);
      if ($("#person") === form && el.files[0] === file) {
        preview.src = "data:" + file.type + ";base64," + content;
        preview.hidden = false;
      }
    } catch (error) {
      if ($("#person") === form && el.files[0] === file) userError(error);
    }
    return;
  }
  if (el.name === "card" && el.files[0]) {
    try {
      if (el.files[0].size > 2000000)
        throw Error("Please use a JSON card under 2 MB.");
      const card = JSON.parse(await el.files[0].text()),
        d = card.data || card;
      const fields = {
        name: d.name,
        traits: d.personality || d.description,
        look: d.appearance || "",
        greeting: d.first_mes,
        ...d.extensions?.devotion,
      };
      fillMaker(el.form, fields);
      el.form.querySelector('[name="age"]').focus();
    } catch (ex) {
      userError(Error("Invalid character JSON. Check file size and format."));
    }
  }
});
document.addEventListener("keydown", (e) => {
  if (
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing &&
    e.target.id === "message"
  ) {
    e.preventDefault();
    e.target.form.requestSubmit();
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target,
    k = f.getAttribute("id"),
    d = dataOf(f);
  if (f.dataset.wait) return;
  f.dataset.wait = "1";
  try {
    if (k === "maker-idea") {
      await act("authorDraft", d);
      modal.close();
      return toast("The writer will leave the character in Drafts.");
    }
    if (k === "mind-run") {
      await act("beginRun", d, false);
      modal.close();
      decisionTab = "Decisions";
      decisionFilter = "";
      render();
      return;
    }
    if (k === "mind-settings") {
      d.selected = people()
        .filter((r) => d["resident-" + r.id])
        .map((r) => r.id);
      await act("agencySettings", d, false);
      modal.close();
      decisionTab = "Decisions";
      decisionFilter = "";
      render();
      return toast("Decision settings saved.");
    }
    if (k === "life-settings") {
      await act("lifeSettings", { ...d, speed: Number(d.speed) });
      modal.close();
      return toast("House routine saved.");
    }
    if (k === "maker-reset") {
      await act("resetResident", d, false);
      if (["progress", "full"].includes(d.mode)) delete drafts[d.id];
      go("Residents", d.id);
      return toast("Saved a checkpoint in Vault.");
    }
    if (k?.startsWith("house-"))
      return await houseSubmit(k, d, e.submitter?.value);
    if (k?.startsWith("lab-")) return await labForm(k, d, f);
    if (k?.startsWith("bridge-")) return await bridgeForm(k, d);
    if (k === "login") {
      await send("/login", d);
      return await refresh(true);
    }
    if (k === "send") {
      const box = f.querySelector("#message"),
        key = box.dataset.thread,
        store = drafts,
        submitted = rememberDraft(box);
      await act("chat", sceneRequest(d.message), false);
      if (!s || drafts !== store) return;
      const visible = $("#message");
      rememberDraft(visible);
      // Clear only the version that was actually acknowledged. Form.reset()
      // restores a textarea's old default, not necessarily an empty value.
      if (draftRevision(key) === submitted && drafts[key] === d.message) {
        drafts[key] = "";
        if (visible?.dataset.thread === key) visible.value = "";
      }
      // Do not replace another page's form or a newly opened modal.
      if (page === "Messages" && !modal.open) {
        const focus = captureMessageFocus();
        render();
        restoreMessageFocus(focus);
      }
      return;
    }
    if (k === "person")
      return await submitResident(f, d, d.openPortraitSetup === true);
    if (k === "meet") {
      const id = await act("encounter", d);
      if (s.events.some((x) => x.id === id)) detail(id);
      else {
        modal.close();
        toast("The residents wanted a private conversation.");
      }
      return;
    }
    if (k === "lesson") {
      d.duration = Number(d.duration);
      await act("lesson", d, false);
      go("Academy", d.id);
      return;
    }
    if (k === "review") {
      d.result = e.submitter.value;
      await act("review", d, false);
      go("Academy", who);
      return;
    }
    if (k === "upload") return await submitPortrait(f, d);
    if (k === "camera") {
      await act("render", { ...d, id: who });
      studioTab = "Queue";
      render();
      toast("Photo queued");
      return;
    }
    if (k === "config") {
      d.refs = Number(d.refs);
      if (Boolean(d.image_mode !== "Off") && (!d.image_model || !d.image_url))
        throw Error("Provide the image server and model.");
    }
    if (k === "feedback") d.id = who;
    if (k === "settings") d.speed = Number(d.speed);
    if (k === "invite") d.room = s.location;
    if (k === "outfit" || k === "pace") d.id = who;
    if (k === "rate") {
      d.id = who;
      d.photo = anchor;
      d.rating = Number(d.rating);
      d.op = "rate";
    }
    const action = { invite: "move", rate: "photo" }[k] || k || f.classList[0];
    await act(action, d);
    modal.close();
    toast("Saved");
  } catch (ex) {
    userError(ex);
  } finally {
    delete f.dataset.wait;
  }
});
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-op]");
  if (!b) return;
  const op = b.dataset.op,
    v = b.dataset.v;
  try {
    if (op.startsWith("mind-")) return await mindAction(op, v);
    if (op.startsWith("life-")) return await lifeAction(op, v);
    if (op.startsWith("maker-")) return await makerAction(op, v);
    if (op.startsWith("house-")) return await houseAction(op, v);
    if (op.startsWith("lab-")) return await labAction(op, v);
    if (op.startsWith("bridge-")) return await bridgeAction(op, v);
    if (op.startsWith("ha-")) return await handyAction(op);
    if (
      page === "Handy" &&
      ["pick", "logout", "menu", "advance", "lessonSkill"].includes(op)
    )
      leaveHandy(op === "logout");
    if (op === "close") return modal.close();
    if (op === "menu")
      return openBox(
        "Project Devotion",
        `<div class="mobileMenu">${navigation.map((n) => btn(n, lifeLabel(n), "nav", n, "flat")).join("")}${btn("logout", "Sign out", "logout", "", "flat")}</div>`,
      );
    if (op === "logout") {
      await send("/logout", {});
      drafts = {};
      page = "Estate";
      thread = "";
      who = "vivian";
      modal.replaceChildren();
      login();
      return;
    }
    if (op === "nav") {
      if (v === "House life") {
        decisionTab = "Overview";
        decisionFilter = "";
      }
      return go(v);
    }
    if (op === "pick") {
      who = v;
      render();
      return;
    }
    if (op === "profile") return go("Residents", v);
    if (op === "studio") return go("Studio", v);
    if (op === "chat") return go("Messages", v);
    if (op === "group") {
      go("Messages");
      thread = "house";
      render();
      return;
    }
    if (op === "profileTab") {
      profileTab = v;
      return render();
    }
    if (op === "studioTab") {
      studioTab = v;
      return render();
    }
    if (op === "filter") {
      filter = v;
      return render();
    }
    if (op === "logType") {
      logType = v;
      return render();
    }
    if (op === "event") return detail(v);
    if (op === "edit" || op === "new") {
      showForm = v;
      return edit(person(v) || {});
    }
    if (op === "visit") {
      await act("visit", { room: v });
      return;
    }
    if (op === "meet" || op === "pair") {
      meet();
      if (v) $("#meet [name=b]").value = v;
      return;
    }
    if (op === "choice") {
      const [event, choice] = v.split("|");
      await act("choice", { event, choice });
      modal.close();
      toast("Direction recorded");
      return;
    }
    if (op === "advance") {
      openBox(
        "Advance the clock",
        notes(
          s.agency.job
            ? "A resident is still deciding. Advancing now discards the unfinished decision. A request already sent may count toward your provider plan."
            : s.agency.mode === "AI" && s.agency.auto
              ? "Automatic AI decisions are on. Advancing may send a resident’s private context to the estate model. Check House life for the daily limit."
              : "Residents will move, practice and meet. Background options in Settings can send generation requests.",
        ) +
          `<div class="duo">${[1, 2, 4, 8, 12, 24].map((n) => B("+" + n + " h · " + T(s.time + n), "step", n)).join("")}</div>`,
      );
      return;
    }
    if (op === "step") {
      await act("advance", { hours: Number(v) });
      modal.close();
      return;
    }
    if (op === "stop" || op === "resume") {
      leaveHandy();
      await act(op);
      modal.close();
      return;
    }
    if (op === "jobs") {
      go("Studio");
      studioTab = "Queue";
      return render();
    }
    if (op === "suggest") {
      const idea = s.suggestions[v];
      lesson(idea.skill);
      $("#lesson textarea").value = idea.brief;
      return;
    }
    if (op === "lesson") return lesson();
    if (op === "lessonSkill") return lesson(v);
    if (op === "review") return review(v);
    if (op === "withdraw") {
      if (confirm("Withdraw this assignment?")) {
        await act("review", { task: v, result: "withdraw" });
        modal.close();
      }
      return;
    }
    if (op === "feedback") {
      const f = P().feedback.find((x) => x.id === v) || {};
      openBox(
        "Guide " + h(P().name),
        '<form id="feedback"><input type="hidden" name="message" value="' +
          v +
          '">' +
          select(
            "Focus",
            "aspect",
            [
              "Voice",
              "Initiative",
              "Protocol",
              "Pacing",
              "Banter",
              "Praise",
              "Other",
            ],
            f.aspect,
          ) +
          select("Preference", "direction", ["More", "Less"], f.direction) +
          area("What should change?", "text", f.text, 320) +
          tiny(
            "This guides private replies. You can remove it in Residents → Memory.",
          ) +
          submit("Save feedback") +
          "</form>",
      );
      return;
    }
    if (op === "removeFeedback") {
      await act("feedback", { id: who, message: v, clear: true });
      return;
    }
    if (op === "pin") {
      const msg = s.chats[who].find((x) => x.id === v);
      openBox(
        "Remember this",
        `<form class="memory"><input type="hidden" name="id" value="${who}">${area("Edit the detail to keep in this resident’s memory", "text", msg.body.slice(0, 800), 800, "required")}${submit("Pin memory")}</form>`,
      );
      return;
    }
    if (op === "forget") {
      const [id, remove] = v.split("|");
      if (confirm("Forget this note?")) await act("memory", { id, remove });
      return;
    }
    if (op === "rule") {
      if (confirm("Remove this instruction from active rules?"))
        await act("forgetRule", { id: who, item: v });
      return;
    }
    if (op === "upload") {
      openBox(
        "Import for " + h(P().name),
        `<form id="upload" data-resident="${h(who)}">${input("Solo PNG, JPEG or WebP · up to 8 MB", "file", "", "file", 'accept="image/png,image/jpeg,image/webp" required')}${check("This image depicts a fictional adult aged 21 or older, and I have permission to use it.", "confirmed")}${submit("Import portrait")}</form>`,
      );
      return;
    }
    if (op === "editOutfit") return outfit(v);
    if (op === "wear") {
      await act("wear", { id: who, item: v });
      return;
    }
    if (op === "photo") return photo(v);
    if (["primary", "angle", "star", "wardrobe", "delete"].includes(op)) {
      if (
        op === "delete" &&
        !confirm("Remove this photo from the current gallery?")
      )
        return;
      await act("photo", { op, id: who, photo: v });
      if (op === "delete") modal.close();
      else photo(v);
      return;
    }
    if (op === "preview") {
      const p = await act(
        "preview",
        { id: who, ...dataOf($("#camera")) },
        false,
      );
      openBox(
        "Photograph preview",
        notes(p.prompt) +
          negativePrompt(p.negative) +
          meta(p.refs.length + " reference images") +
          `<div class="references">${p.refs.map((src) => image({ src })).join("")}</div>`,
      );
      return;
    }
    if (op === "stage") {
      const entry = s.events.find((t) => t.id === v);
      go("Studio", entry.who[0]);
      if (entry.room) $("#camera [name=room]").value = entry.room;
      if (entry.who[1]) $("#camera [name=partner]").value = entry.who[1];
      $("#camera [name=pose]").value = "Relaxed candid photograph";
      $("#camera").classList.add("dirty");
      return;
    }
    if (op === "probe") {
      if ($("#config")?.classList.contains("dirty"))
        throw Error("Save connections before testing.");
      await act("probe", { kind: v });
      toast("Test queued. See Generation queue.");
      return;
    }
    if (op === "cancel" || op === "retry") {
      await act(op, { job: v });
      return;
    }
    if (op === "restore" || op === "removeSave") {
      if (
        confirm(
          op === "restore"
            ? "Create a safety copy and restore this save?"
            : "Permanently delete this checkpoint?",
        )
      ) {
        drafts = {};
        scenePicks = {};
        await act(op, { save: v }, false);
        if (op === "restore") {
          decisionFilter = "";
          decisionTab = "Overview";
        }
        go(op === "restore" ? "Estate" : "Vault");
      }
      return;
    }
    if (op === "export") {
      const r = P();
      download(r.name + "-card.json", {
        spec: "chara_card_v2",
        spec_version: "2.0",
        data: {
          name: r.name,
          description: r.look,
          personality: r.traits,
          first_mes: r.greeting,
          scenario: r.goal,
          mes_example: "",
          alternate_greetings: [],
          tags: [],
          creator: "Project Devotion",
          character_version: "3",
          creator_notes: "",
          system_prompt: "",
          post_history_instructions: "",
          extensions: {
            devotion: {
              age: r.age,
              voice: r.voice,
              signature: r.signature,
              focus: Object.hasOwn(s.curriculum, r.focus) ? "" : r.focus,
              schedule: r.schedule,
              ...Object.fromEntries(
                Object.keys(driveLabels).map((k) => [k, r[k]]),
              ),
              role: r.role,
              look: r.look,
              goal: r.goal,
              limits: r.limits,
              interests: r.interests,
              outfit: r.outfits[r.wear].text,
              ...Object.fromEntries(
                Object.entries(r.skills).filter(
                  ([k]) => !Object.hasOwn(s.curriculum, k),
                ),
              ),
            },
          },
        },
      });
    }
  } catch (ex) {
    userError(ex);
  }
});
async function boot() {
  if (bridgeInvite) page = "Marinara";
  try {
    if (location.hash) {
      const password = location.hash.slice(1);
      history.replaceState({}, "", location.pathname);
      await send("/login", { password });
    }
    await refresh(true);
  } catch (e) {
    if (!(e instanceof StaleResponse)) {
      login();
      if (!e.message.includes("Sign in")) userError(e);
    }
  }
  setInterval(() => {
    if (s && !document.hidden && !busy)
      refresh().catch((e) => {
        if (s && !(e instanceof StaleResponse)) toast(e.message);
      });
  }, 2600);
}
boot();
