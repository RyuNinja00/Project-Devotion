// Full-page personal extension. Only the separate Estate transport crosses origins.
const hostApi = () =>
  Object.hasOwn(globalThis, "__MARINARA_HOST__")
    ? globalThis.__MARINARA_HOST__
    : undefined;
const chatState = () => hostApi()?.stores?.chat?.getState?.();
const root = document.createElement("div");
root.id = "devotion-link-v1";
root.innerHTML = `<button data-b="show">◇ Devotion</button>
<div class="dp-box" hidden>
<header>Project Devotion <button data-b="hide" aria-label="Collapse">×</button></header>
<small data-b="status" role="status">Open a roleplay chat, then connect to your estate.</small>
<label>Trusted Devotion address<input data-b="url" type="url" autocomplete="off" /></label>
<button data-b="launch">Open estate in a new tab</button>
<section data-b="incoming" hidden>
<label>Review scene for this chat<textarea readonly rows="7" data-b="scene"></textarea></label>
<small>Applying saves the scene to this chat’s lorebook. Future prompts may include it until cleared.</small>
<button data-b="apply">Apply to this chat</button></section>
<button data-b="clear">Clear this chat’s Devotion scene</button>
<section data-b="return" hidden>
<label>Private note to review in Devotion<textarea rows="3" maxlength="800" data-b="note"></textarea></label>
<button data-b="latest">Load latest visible reply</button>
<button data-b="send">Send note for review</button>
<button data-b="unlink">Disconnect tab</button></section></div>`;
const el = (k) => root.querySelector('[data-b="' + k + '"]'),
  box = root.querySelector(".dp-box");
const active = () => {
  const composer = document.querySelector("[data-chat-composer][data-chat-id]")
    ?.dataset.chatId;
  const current = chatState()?.activeChatId;
  if (composer && current !== undefined && current !== composer) return "";
  return composer || current || "";
};
const msg = (text) => {
  el("status").textContent = text;
};
const expand = (yes) => {
  root.hidden = false;
  box.hidden = !yes;
  el("show").hidden = yes;
};
let peer = null,
  origin = "",
  chat = "",
  ticket = "",
  paired = false,
  closed = false;
let prefs = {};
try {
  prefs = (await marinara.storage.get()) || {};
} catch {}
el("url").value = prefs.origin || "http://127.0.0.1:8797";
function send(type, extra = {}) {
  if (!peer || peer.closed) throw Error("Open the estate again.");
  peer.postMessage(
    { protocol: "devotion-v1", type, chat, ticket, ...extra },
    origin,
  );
}
function disconnect(notify = true) {
  if (notify && paired && peer && !peer.closed) send("disconnect");
  peer = null;
  origin = chat = ticket = "";
  paired = false;
  el("return").hidden = el("incoming").hidden = true;
  el("note").value = el("scene").value = "";
  msg("Disconnected. Existing saved scenes remain in their chats.");
}
function assertChat(id) {
  if (closed || !id || active() !== id)
    throw Error("Active chat changed. Reopen the correct chat and try again.");
}
function receive(e) {
  const m = e.data;
  if (
    !peer ||
    e.source !== peer ||
    e.origin !== origin ||
    m?.ticket !== ticket ||
    m?.protocol !== "devotion-v1"
  )
    return;
  if (chat !== active()) {
    disconnect();
    return;
  }
  if (m.type === "disconnect") {
    disconnect(false);
    return;
  }
  if (m.type === "connect") {
    paired = true;
    el("return").hidden = false;
    msg("Connected to " + origin + " · chat " + chat);
    send("connected");
  } else if (
    paired &&
    m.type === "scene" &&
    m.chat === chat &&
    typeof m.text === "string" &&
    m.text.length <= 6000 &&
    m.text.startsWith("Project Devotion · ") &&
    !/[<>{}]/.test(m.text)
  ) {
    el("scene").value = m.text;
    el("incoming").hidden = false;
    expand(true);
    msg("Review before applying · chat " + chat);
  }
}
const enc = encodeURIComponent;
async function api(id, path, method = "GET", data) {
  if (id !== null) assertChat(id);
  else if (
    closed ||
    active() ||
    method !== "POST" ||
    !["/chats", "/characters"].includes(path)
  )
    throw Error("Return to Home first.");
  const headers = { Accept: "application/json" };
  // Same credential path as the user's Marinara client. Never sent to Devotion.
  let secret;
  try {
    secret = localStorage.getItem("marinara_admin_secret")?.trim();
  } catch {}
  if (secret) headers["X-Admin-Secret"] = secret;
  if (data) {
    headers["x-marinara-csrf"] = "1";
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch("/api" + path, {
    method,
    headers,
    body: data ? JSON.stringify(data) : undefined,
    cache: "no-store",
    redirect: "error",
    mode: "same-origin",
  });
  if (!res.ok)
    throw Error(
      "Marinara returned HTTP " + res.status + ". Check access and try again.",
    );
  return res.status === 204 ? null : res.json();
}
function visible(row) {
  try {
    const extra =
      typeof row.extra === "string" ? JSON.parse(row.extra) : row.extra;
    if (extra != null && (typeof extra !== "object" || Array.isArray(extra)))
      return false;
    const attachments = extra?.attachments;
    if (attachments != null && (!Array.isArray(attachments) ||
        attachments.some(a => !a || typeof a !== "object" || Array.isArray(a))))
      return false;
    // Match the upstream shared media marker boundary. Newer workers may
    // retain the job ID only on individual image/video attachments.
    return !(
      row.hidden ||
      row.isHidden ||
      row.isSystem ||
      row.hiddenFromAI ||
      row.hiddenFromAICharacterIds?.length ||
      extra?.hidden ||
      extra?.hiddenFromAI ||
      extra?.hiddenFromAICharacterIds?.length ||
      extra?.chromaLikeness ||
      extra?.chromaServerJob ||
      extra?.likenessLocked ||
      attachments?.some(a => a.chromaServerJob || a.chromaLikeness || a.likenessLocked)
    );
  } catch {
    return false;
  }
}
function reviewableReply(list, id) {
  return list
    .filter(r => r && r.role === "assistant" && visible(r) &&
      (!r.chatId || r.chatId === id) && typeof r.content === "string")
    .sort((a, b) =>
      String(a.createdAt || "").localeCompare(String(b.createdAt || "")),
    )
    .map(r => clean(r.content
      .replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, "")
      .replace(/<[^>]*>/g, "")))
    .filter(Boolean)
    .at(-1)?.slice(0, 800) || "";
}
function rows(x) {
  const a = Array.isArray(x) ? x : x?.items || x?.data;
  if (!Array.isArray(a))
    throw Error("Unexpected Marinara response. No changes made.");
  return a;
}
async function storeScene(id, content) {
  assertChat(id);
  const name = "Project Devotion · " + id,
    entryName = "Estate snapshot · Devotion v3";
  const matches = rows(await api(id, "/lorebooks")).filter(
    (b) => b.name === name && b.chatId === id,
  );
  if (matches.length > 1)
    throw Error("Multiple Devotion books. Review your lorebooks.");
  let book = matches[0];
  if (!book && !content) return;
  if (!book)
    book = await api(id, "/lorebooks", "POST", {
      name,
      chatId: id,
      isGlobal: false,
      scope: { mode: "specific", chatIds: [id] },
      enabled: true,
      tokenBudget: 3000,
    });
  if (!book?.id || book.chatId !== id || book.isGlobal)
    throw Error("Could not verify a chat-specific lorebook.");
  let scope = book.scope;
  if (typeof scope === "string") scope = JSON.parse(scope);
  if (
    content &&
    (!scope ||
      scope.mode !== "specific" ||
      scope.chatIds?.length !== 1 ||
      scope.chatIds[0] !== id)
  )
    throw Error("Check the scope of this chat’s Devotion book before sharing.");
  if (content && book.enabled === false)
    throw Error("Enable the Devotion lorebook for this chat first.");
  const path = "/lorebooks/" + enc(book.id) + "/entries";
  const entries = rows(await api(id, path)).filter((e) => e.name === entryName);
  if (entries.length > 1)
    throw Error("Duplicate scene entries. Review your lorebook.");
  if (
    entries.length &&
    entries[0].content === content &&
    entries[0].enabled === !!content
  )
    return;
  if (entries.length)
    await api(id, path + "/" + enc(entries[0].id), "PATCH", {
      enabled: !!content,
      content,
    });
  else if (content)
    await api(id, path, "POST", {
      name: entryName,
      constant: true,
      enabled: true,
      content,
      position: 2,
      depth: 1,
      role: "system",
      order: 10,
      preventRecursion: true,
      excludeFromVectorization: true,
    });
}
let working = false;
root.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const op = b.dataset.b,
    id = active();
  if (op === "show" || op === "hide") {
    expand(op === "show");
    return;
  }
  if (working) return;
  working = true;
  b.disabled = true;
  try {
    if (op === "unlink") return disconnect();
    assertChat(id);
    if (op === "launch") {
      const url = new URL(el("url").value);
      if (
        !["http:", "https:"].includes(url.protocol) ||
        url.username ||
        url.password ||
        url.pathname !== "/" ||
        url.search ||
        url.hash
      )
        throw Error("Use only the estate origin, including its port.");
      disconnect();
      ticket = Array.from(crypto.getRandomValues(new Uint8Array(16)), (n) =>
        n.toString(16).padStart(2, "0"),
      ).join("");
      origin = url.origin;
      chat = id;
      url.searchParams.set("marinara", location.origin);
      url.searchParams.set("session", ticket);
      peer = window.open(url.href, "_blank");
      if (!peer)
        throw Error("Allow pop-ups for this site, then reopen Devotion.");
      msg("In the estate tab, sign in and connect chat " + chat + ".");
      try {
        await marinara.storage.patch({ origin });
      } catch {}
    } else if (op === "clear") {
      await storeScene(id, "");
      msg(
        "Scene cleared for chat " +
          id +
          ". Previous prompts and chat history are unchanged.",
      );
    } else {
      if (!paired || id !== chat) throw Error("Connect the active chat first.");
      if (op === "apply") {
        const scene = el("scene").value;
        if (!scene || el("incoming").hidden)
          throw Error("Review a scene first.");
        await storeScene(id, scene);
        if (el("scene").value === scene) el("incoming").hidden = true;
        msg(
          "Saved for chat " +
            id +
            ". Refresh the chat if its lorebook list is stale.",
        );
      } else if (op === "latest") {
        const list = rows(
          await api(id, "/chats/" + enc(id) + "/messages?limit=8"),
        );
        assertChat(id);
        if (!paired || id !== chat) throw Error("Chat disconnected.");
        const text = reviewableReply(list, id);
        if (!text) throw Error("No visible reply found. Type a note instead.");
        el("note").value = text;
        msg(
          "Review the excerpt before sending. Only this text will be shared.",
        );
      } else if (op === "send") {
        const text = el("note").value.trim();
        if (!text) throw Error("Write or load a note first.");
        send("note", { text });
        msg("Review and save this note in Devotion.");
        peer.focus();
      }
    }
  } catch (error) {
    msg(error.message || "Could not complete this action.");
  } finally {
    working = false;
    b.disabled = false;
  }
});
document.body.append(root);
window.addEventListener("message", receive);
marinara.setInterval(() => {
  if (peer && (peer.closed || active() !== chat)) disconnect();
}, 750);
marinara.onCleanup(() => {
  closed = true;
  disconnect();
  window.removeEventListener("message", receive);
  root.remove();
  cleanup6();
});

// Prototype 6. HomeBrowserHub is re-mounted whenever Marinara changes chat.
// Keep a single view. It can live in Home or in a left-side drawer during RP.
const panel = document.createElement("section");
panel.id = "devotion-estate";
panel.tabIndex = -1;
const entry = document.createElement("button");
entry.id = "devotion-estate-tab";
entry.type = "button";
entry.setAttribute("role", "tab");
entry.setAttribute("aria-controls", panel.id);
entry.setAttribute("aria-selected", "false");
entry.innerHTML = '<span aria-hidden="true">♜</span> Estate';
const launch = document.createElement("button");
launch.type = "button";
launch.id = "devotion-estate-launch";
launch.textContent = "♜ Estate";
document.body.append(launch);
const sessionKey = "devotion.p6.access";
let conn = null,
  world = null,
  selected = "",
  links = [],
  busy6 = false,
  where = active(),
  mount = null,
  toast6 = "",
  lastSync = "",
  nextRead = 0,
  failures = 0;
let note = "",
  backgroundIndex = 0,
  backgrounds = [],
  partial = null,
  autoError = "";
let noteRevision = 0, panelEpoch = 0;
function setNote(text) {
  note = text;
  noteRevision++;
}
const escapeText = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const pick = (id) => world?.people.find((p) => p.id === id);
const binding = (id) =>
  links.find((l) => l.estate === world?.estate && l.chat === id);
const pairedWith = (r) =>
  links.find((l) => l.estate === world.estate && l.resident === r.id);
const stamp = (t) =>
  "Day " +
  (Math.floor(t / 24) + 1) +
  " · " +
  (t % 12 || 12) +
  (t % 24 >= 12 ? " pm" : " am");
const field6 = (k) => panel.querySelector('[data-field="' + k + '"]');
function notify6(t) {
  toast6 = t;
  const status = panel.querySelector('[role="status"]');
  if (status) status.textContent = t;
}
function resetTools() {
  setNote("");
  launch.title = "";
  backgroundIndex = 0;
  backgrounds = [];
  lastSync = "";
  autoError = "";
  toast6 = "";
}
function readConn(address, key) {
  const u = new URL(address);
  if (
    !["http:", "https:"].includes(u.protocol) ||
    u.username ||
    u.password ||
    u.pathname !== "/" ||
    u.search ||
    u.hash
  )
    throw Error("Use the estate address only, including its port.");
  if (location.protocol === "https:" && u.protocol !== "https:")
    throw Error("Use an HTTPS address for the estate, too.");
  if (!/^[\w-]{43}$/.test(key))
    throw Error("Copy the complete 43-character Estate key.");
  return { address: u.origin, key };
}
function showCount() {
  const n = world?.invitations?.length || 0;
  const label = "Estate" + (n ? " · " + n : "");
  entry.lastChild.nodeValue = " " + label;
  launch.textContent = "♜ " + label;
}
function forget() {
  conn = world = null;
  showCount();
  partial = null;
  selected = "";
  resetTools();
  try {
    sessionStorage.removeItem(sessionKey);
  } catch {}
}
async function request6(op = "read", extra = {}, target = conn) {
  if (!target) throw Error("Connect to the estate first.");
  const ctrl = new AbortController();
  const timeout = window.setTimeout(() => ctrl.abort(), 12000);
  try {
    const res = await fetch(target.address + "/bridge", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + target.key,
        "Content-Type": "application/json",
      },
      mode: "cors",
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      referrerPolicy: "no-referrer",
      signal: ctrl.signal,
      body: JSON.stringify({
        op,
        ...extra,
        estate: world?.estate,
        revision: world?.revision,
      }),
    });
    if (!res.ok) {
      if (res.status === 401 && target === conn) {
        forget();
        paint();
      }
      const result = await res.json().catch(() => ({}));
      throw Error(result.error || "Estate returned HTTP " + res.status);
    }
    const data = await res.json();
    if (data.protocol !== 6 || !Array.isArray(data.people) || !data.estate)
      throw Error("Expected a Prototype 6 estate.");
    if (closed) throw Error("Devotion closed.");
    if (world && data.estate !== world.estate) {
      forget();
      paint();
      throw Error("Estate identity changed. Pair again.");
    }
    world = data;
    failures = 0;
    nextRead = Date.now() + 15000;
    showCount();
    if (!pick(selected))
      selected =
        pick(binding(where)?.resident)?.id || world.people[0]?.id || "";
  } catch (e) {
    if (e.name === "AbortError" || e instanceof TypeError)
      throw Error(
        "Estate unreachable. Check the Unraid address, HTTPS and allowed Marinara origin. Refresh before retrying.",
      );
    throw e;
  } finally {
    window.clearTimeout(timeout);
  }
}
async function updateLinks(id, link) {
  const next = links.filter((l) => l.chat !== id);
  if (link) next.push(link);
  await marinara.storage.patch({ devotionLinks: next });
  const keepDraft = link && binding(id)?.resident === link.resident;
  links = next;
  if (!keepDraft) resetTools();
  lastSync = "";
  autoError = "";
}
function requireRP(id) {
  assertChat(id);
  if (chatState()?.isStreaming)
    throw Error("Wait for the current reply to finish.");
}
async function getChat(id) {
  requireRP(id);
  const data = await api(id, "/chats/" + enc(id));
  requireRP(id);
  if (data?.id !== id || data.mode !== "roleplay")
    throw Error("Open a roleplay chat to use this tool.");
  return data;
}
function invalidate(...keys) {
  const qc = hostApi()?.queryClient;
  for (const key of keys)
    qc?.invalidateQueries?.({ queryKey: [key] })?.catch?.(() => {});
}
async function metadata(id, partial) {
  requireRP(id);
  await api(id, "/chats/" + enc(id) + "/metadata", "PATCH", partial);
  invalidate("chats");
  assertChat(id);
}
function clean(text) {
  return String(text ?? "")
    .replace(/[<>{}\u0000-\u0008]/g, "")
    .trim();
}
function scene(r) {
  const skills = Object.entries(r.skills)
    .map(([name, value]) => name + " " + value + "/100")
    .join(", ");
  const recent = world.events.find((e) => e.who.includes(r.id));
  const relationships = world.bonds
    .filter((b) => [b.a, b.b].includes(r.id))
    .map(
      (b) =>
        (pick(b.a === r.id ? b.b : b.a)?.name || "Resident") + " · " + b.stage,
    );
  return clean(
    [
      "Project Devotion · " + world.name + " · " + stamp(world.time),
      "Fictional adults. Use these records as context. Leave player choices to the player.",
      "House limits · " + world.limits,
      r.name + ", " + r.age + " · " + r.role + " · " + r.room + " · " + r.mood,
      "Individual limits · " + r.limits,
      r.traits,
      "Goal · " + r.goal,
      "Currently · " + r.activity,
      "Wardrobe · " + r.wardrobe,
      "Training · " + skills,
      relationships.length ? "Bonds · " + relationships.join(", ") : "",
      recent ? "Last seen · " + recent.title + " — " + recent.body : "",
    ]
      .filter(Boolean)
      .join("\n"),
  ).slice(0, 6000);
}
function card(r) {
  return {
    name: clean(r.name),
    personality: clean(r.traits),
    description: clean(
      [
        r.age + " years old · " + r.role,
        r.look,
        r.wardrobe,
        "Limits · " + r.limits,
      ].join("\n"),
    ),
    scenario: clean(
      world.name + " · " + r.goal + "\nHouse limits · " + world.limits,
    ),
    tags: ["Project Devotion"],
    first_mes: "",
  };
}
async function syncScene(id, r, automatic = false) {
  if (!r || binding(id)?.resident !== r.id)
    throw Error("Link the correct resident first.");
  if (
    automatic &&
    (!binding(id)?.auto ||
      world.paused ||
      chatState()?.isStreaming ||
      document.hidden)
  )
    return;
  const value = scene(r);
  if (automatic && lastSync === id + value) return;
  await getChat(id);
  await storeScene(id, value);
  invalidate("lorebooks");
  lastSync = id + value;
  autoError = "";
}
function openChat(id) {
  const state = chatState();
  if (!state?.setActiveChatId) {
    notify6(
      "Open the linked chat from Chats → RP. Refresh Marinara if the list is stale.",
    );
    return;
  }
  if (state.isStreaming) throw Error("Wait for the current reply to finish.");
  state.setActiveChatId(id);
  closePanel();
}
async function createRP(r) {
  if (active() || !mount)
    throw Error("Create chats from the Estate tab on Home.");
  if (pairedWith(r)) throw Error("Open the existing link first.");
  const data = card(r);
  if (
    !confirm(
      "Create a new Marinara character and RP chat for " +
        data.name +
        "? To reuse an existing character, open that chat and link it instead.",
    )
  )
    return;
  if (partial?.resident !== r.id) partial = { resident: r.id };
  if (!partial.character) {
    const created = await api(null, "/characters", "POST", { data });
    if (!created?.id) throw Error("Check Characters before trying again.");
    partial.character = created.id;
    invalidate("characters");
  }
  if (!partial.chat) {
    const result = await api(null, "/chats", "POST", {
      mode: "roleplay",
      name: data.name + " · " + clean(world.name),
      characterIds: [partial.character],
    });
    if (!result?.id) throw Error("Check Chats before trying again.");
    partial.chat = result.id;
    invalidate("chats");
  }
  const chatId = partial.chat;
  await updateLinks(chatId, {
    chat: chatId,
    resident: r.id,
    estate: world.estate,
    auto: false,
  });
  partial = null;
  paint();
  if (!active() && !closed) openChat(chatId);
}
async function readTrackers(id) {
  const g = await api(id, "/chats/" + enc(id) + "/game-state");
  assertChat(id);
  if (!g || (g.chatId && g.chatId !== id))
    throw Error("No tracker state available for this chat.");
  const values = ["location", "date", "time", "weather"]
    .filter((k) => g[k])
    .map((k) => k + " · " + g[k]);
  for (const p of g.presentCharacters || [])
    if (p.name)
      values.push([p.name, p.mood, p.outfit].filter(Boolean).join(" · "));
  if (!values.length) throw Error("Trackers have no recorded facts yet.");
  return clean(values.join("\n")).slice(0, 800);
}
async function readReply(id) {
  const list = rows(await api(id, "/chats/" + enc(id) + "/messages?limit=20"));
  assertChat(id);
  const text = reviewableReply(list, id);
  if (!text) throw Error("No visible reply in the last 20 messages.");
  return text;
}
function backgroundChoice(item) {
  if (
    item?.source === "game_asset" &&
    item.url.startsWith("/api/game-assets/file/")
  )
    return {
      url: item.url,
      value:
        "gameAsset:" +
        decodeURIComponent(item.url.slice("/api/game-assets/file/".length)),
    };
  if (item?.source === "user" && item.filename && !/[\\/]/.test(item.filename))
    return {
      value: item.filename,
      url: "/api/backgrounds/file/" + enc(item.filename),
    };
  return null;
}

// Load only the original public artwork shipped with Devotion. User media and
// Chroma libraries stay on their respective servers.
const artUrls = new Map();
async function loadArt() {
  const source = conn;
  for (const img of panel.querySelectorAll("[data-art]")) {
    const item = img.dataset.art;
    if (
      !source ||
      !["estate", "elena", "claire", "vivian", "jade"].includes(item)
    )
      continue;
    const key = source.address + ":" + item;
    if (!artUrls.has(key))
      artUrls.set(
        key,
        fetch(source.address + "/static/" + item + ".png", {
          credentials: "omit",
          redirect: "error",
          referrerPolicy: "no-referrer",
        })
          .then(async (res) => {
            if (
              !res.ok ||
              res.headers.get("content-type") !== "image/png" ||
              closed
            )
              return "";
            const blob = await res.blob();
            return closed ? "" : URL.createObjectURL(blob);
          })
          .catch(() => ""),
      );
    const uri = await artUrls.get(key);
    if (!img.isConnected || closed || conn !== source) return;
    if (uri) {
      img.src = uri;
      img.hidden = false;
    }
  }
}
const h6 = escapeText;
const button6 = (cmd, label, arg = "", style = "") =>
  `<button type="button" data-p6="${cmd}" data-value="${h6(arg)}" class="${style}">${h6(label)}</button>`;
function pairingView() {
  return `<div class="dv-connect"><div class="dv-label">Project Devotion · Hybrid</div>
 <h2>Connect your estate</h2>
 <p>In Devotion on Unraid, open Marinara and issue a pairing key for <strong>${h6(location.origin)}</strong>.</p>
 <label>Estate address<input type="url" autocomplete="off" data-field="address" placeholder="https://estate.example.com" value="${h6(prefs.devotionAddress || "")}"></label>
 <label>Pairing key<input type="password" autocomplete="off" data-field="token" placeholder="Paste the key from Devotion"></label>
 <p>The key stays in this browser tab. Only pair on a trusted Marinara server. Other full-page extensions can access this tab.</p>
 ${button6("pair", "Connect to Unraid", "", "dv-primary")}
 </div>`;
}
function clockView() {
  const speeds = [...new Set([0, 1, 6, 24, 60, Number(world.speed)])];
  return `<div class="dv-clock"><div class="dv-row"><span class="dv-label">Estate clock</span><strong>${stamp(world.time)}</strong></div>
 ${
   world.paused
     ? "<p>Session stopped. Resume from Devotion.</p>"
     : `<div class="dv-row">
 <select aria-label="Server clock speed" data-field="speed">${speeds.map((k) => `<option value="${k}" ${world.speed === k ? "selected" : ""}>${k ? k + "× real time" : "Manual"}</option>`).join("")}</select>${button6("speed", "Set pace")}${button6("advance", "+1 hour")}</div>`
 }
 <small>${world.speed && !world.paused ? "Runs on Unraid with the browser closed." : "Time is paused between turns."} ${world.paid ? "Background jobs may spend provider credits." : ""}</small></div>`;
}
function dashboard() {
  const r = pick(selected);
  const open = world.invitations;
  const findName = (id) => h6(pick(id)?.name || "Resident");
  return `<div class="dv-hero"><img hidden alt="" data-art="estate"><div><div class="dv-label">Project Devotion &nbsp; / &nbsp; ${h6(world.view)}</div><h2>${h6(world.name)}</h2>
 <p>${world.people.length} residents &nbsp; · &nbsp; ${h6(world.mode)} decisions &nbsp; · &nbsp; ${h6(world.location)}</p></div>
 ${clockView()}</div>
 <div class="dv-grid">
 <div><h3>In residence</h3>
 ${world.people
   .map(
     (
       p,
     ) => `<button data-p6="select" data-value="${h6(p.id)}" aria-pressed="${selected === p.id}" class="dv-person">
 <span class="dv-avatar">${h6(p.name[0])}<img hidden alt="" data-art="${p.starterPortrait ? h6(p.id) : ""}"></span>
 <span><strong>${h6(p.name)}</strong><small>${h6(p.room)} · ${h6(p.mood)}</small></span></button>`,
   )
   .join("")}</div>
 <div>${
   r
     ? `<h3>Resident profile</h3><article><div class="dv-label">${h6(r.role)}</div><h2>${h6(r.name)}</h2>
 <p class="dv-now">${h6(r.activity)}</p><p>${h6(r.traits)}</p>
 <h4>Personal goal</h4><p>${h6(r.goal)}</p>
 <h4>Training</h4><div class="dv-skills">${Object.entries(r.skills)
   .map(([skill, value]) => `<span>${h6(skill)} <b>${h6(value)}</b></span>`)
   .join("")}</div>
 ${world.bonds
   .filter((b) => b.a === r.id || b.b === r.id)
   .map(
     (b) =>
       `<small>${findName(b.a === r.id ? b.b : b.a)} · ${h6(b.stage)}</small>`,
   )
   .join("")}
 <hr>${
   pairedWith(r)
     ? button6("open", "Open roleplay ↗", pairedWith(r).chat, "dv-primary") +
       button6("detach", "Forget link", pairedWith(r).chat)
     : `<p>Already have a chat? Open it and choose <b>♜ Estate → Link this chat</b> to keep its existing card, images and history.</p>
 <details><summary>Preview new character</summary><pre>${h6(Object.values(card(r)).join("\n"))}</pre></details>
 ${button6("create", partial?.resident === r.id ? "Continue creating chat" : "Create card & RP chat", "", "dv-primary")}`
 }</article>`
     : ""
 }</div>
 <div><h3>Requests <span>${open.length}</span></h3>
 ${
   open
     .map(
       (
         x,
       ) => `<article class="dv-letter"><div class="dv-label">${x.who.map(findName).join(" &amp; ")} · ${h6(x.kind)}</div><p>${h6(x.body)}</p><small>Until ${stamp(x.until)}</small>
 <div class="dv-row">${["Accept", "Later", "Decline", "Encourage"].map((choice) => button6("respond", choice, x.id)).join("")}</div></article>`,
     )
     .join("") || '<p class="dv-quiet">No unanswered invitations.</p>'
 }
 <h3>House journal</h3>
 ${
   world.events
     .slice(0, 6)
     .map(
       (e) =>
         `<article><small>${stamp(e.at)} · ${h6(e.room)}</small><h4>${h6(e.title)}</h4><p>${h6(e.body)}</p></article>`,
     )
     .join("") || "<p>No public events yet.</p>"
 }</div>
 </div>`;
}
function chatTools() {
  const link = binding(where),
    r = pick(link?.resident);
  if (!r)
    return `<article><h3>Link this chat</h3><p>Choose the resident that this RP chat represents. This leaves its character card and messages intact.</p>
 <label>Resident<select data-field="resident">${world.people.map((p) => `<option value="${h6(p.id)}" ${p.id === selected ? "selected" : ""}>${h6(p.name)} · ${h6(p.role)}</option>`).join("")}</select></label>
 ${button6("link", "Link this chat", "", "dv-primary")}</article>`;
  return `<article><div class="dv-label">${h6(world.name)} · ${stamp(world.time)}</div><h2>${h6(r.name)}</h2>
 <small>${h6(r.room)} · ${h6(r.mood)}</small><p>${h6(r.activity)}</p>
 <details><summary>Preview scene for this chat</summary><pre>${h6(scene(r))}</pre></details>
 <small>Applied scenes enter this chat’s lorebook and can reach its model. Auto updates follow the open chat every 15 seconds.</small>
 <div class="dv-row">${button6("scene", "Apply scene", "", "dv-primary")}${button6("auto", link.auto ? "Stop auto updates" : "Start auto updates")}${button6("clear", "Clear scene")}</div>
 </article>
 <article><h3>Scene & trackers</h3><p>Use Marinara’s library behind this chat. Add your own images through Backgrounds.</p>
 ${backgrounds.length ? `<select data-field="background" aria-label="Background photo">${backgrounds.map((b, i) => `<option value="${i}" ${i === backgroundIndex ? "selected" : ""}>${h6(b.filename)}</option>`).join("")}</select>${button6("applyBg", "Use photo")}${button6("pin", "Pin to " + r.room)}` : button6("photos", "Browse backgrounds")}
 ${button6("resetBg", "Reset background")}
 <hr>${button6("agents", "Enable World & Character trackers")}
 <small>Uses the chat’s agent settings and may incur model charges.</small></article>
 <article><h3>What should ${h6(r.name)} remember?</h3>
 <div class="dv-row">${button6("facts", "Read trackers")}${button6("reply", "Load last reply")}</div>
 <textarea data-field="note" aria-label="Memory to review" maxlength="800" rows="4" placeholder="Review or write a private memory">${h6(note)}</textarea>
 <small>Only the reviewed text is saved to this resident. It may inform future estate decisions.</small>${button6("memory", "Save to estate", "", "dv-primary")}</article>
 ${button6("unlink", "Clear scene & unlink chat")}`;
}
let paintedRevision;
function paint() {
  if (!panel.isConnected) return;
  paintedRevision = world?.revision;
  const scroll = panel.scrollTop;
  const opened = [...panel.querySelectorAll("details")].map((d) => d.open);
  const sameView = panel.dataset.context === where;
  panel.dataset.context = where;
  panel.innerHTML = `<div class="dv-shell">
 <div class="dv-bar"><span class="dv-label">♜ &nbsp; Estate</span>
 ${
   world
     ? `<span class="dv-status">${failures ? "Offline · saved view" : "Unraid · " + (world.speed && !world.paused ? "running" : "manual")}</span>
 ${button6("refresh", "Refresh")}<a href="${h6(conn.address)}" target="_blank" rel="noopener noreferrer">Admin ↗</a>${button6("forget", "Disconnect")}`
     : ""
 }
 ${!mount ? button6("legacy", "Legacy") : ""}${button6("close", "Close")}</div>
 <div role="status">${h6(toast6 || autoError)}</div>
 ${!world ? pairingView() : where ? chatTools() : dashboard()}</div>`;
  if (world) void loadArt();
  panel
    .querySelectorAll("details")
    .forEach((d, i) => (d.open = sameView && !!opened[i]));
  panel.scrollTop = sameView ? scroll : 0;
}

async function handleChat(cmd, id) {
  const review = ["facts", "reply", "memory"].includes(cmd);
  const captured = review ? {
    target: conn, estate: world?.estate, link: binding(id),
    epoch: panelEpoch, revision: noteRevision, text: note,
  } : null;
  const sameDraft = () => !closed && active() === id && where === id &&
    conn === captured.target && world?.estate === captured.estate &&
    binding(id) === captured.link && noteRevision === captured.revision;
  const requireDraft = () => {
    if (!sameDraft() || panelEpoch !== captured.epoch || !panel.isConnected)
      throw Error("Review changed. No new changes made.");
  };
  const data = await getChat(id);
  if (review) requireDraft();
  const link = binding(id);
  if (cmd === "link") {
    const r = pick(field6("resident")?.value);
    if (!r || link) throw Error("Choose an unlinked resident.");
    const previous = links.find((l) => l.chat === id);
    if (previous)
      throw Error(
        "This chat belongs to another estate. Unlink it there first.",
      );
    if (pairedWith(r))
      throw Error("Unlink this resident’s previous chat first.");
    if (
      !confirm(
        "Link " +
          r.name +
          " to " +
          (data.name || id) +
          "? Scene sharing stays off until you choose it.",
      )
    )
      return;
    assertChat(id);
    selected = r.id;
    await updateLinks(id, {
      chat: id,
      estate: world.estate,
      resident: r.id,
      auto: false,
    });
    return "Chat linked. Preview a scene below.";
  }
  const r = pick(link?.resident);
  if (!r) throw Error("Link a resident to this chat first.");
  if (cmd === "unlink" || cmd === "clear") {
    if (
      cmd === "unlink" &&
      !confirm(
        "Clear the linked scene and remove this link? Chat history, agents and pictures will remain.",
      )
    )
      return;
    if (link.auto) await updateLinks(id, { ...link, auto: false });
    await storeScene(id, "");
    invalidate("lorebooks");
    if (cmd === "unlink") await updateLinks(id, null);
    return cmd === "unlink"
      ? "Unlinked."
      : "Scene cleared. Auto updates are off.";
  }
  if (cmd === "scene" || cmd === "auto") {
    if (cmd === "auto" && link.auto) {
      await updateLinks(id, { ...link, auto: false });
      return "Auto updates off. Last scene retained.";
    }
    if (
      cmd === "auto" &&
      !confirm(
        "Update this chat’s lorebook from the live estate while the chat is active? Future prompts may include the displayed profile and changing events.",
      )
    )
      return;
    await syncScene(id, r);
    if (cmd === "auto") await updateLinks(id, { ...link, auto: true });
    return "Scene saved to this chat’s lorebook.";
  }
  if (cmd === "pin") {
    const choice = backgroundChoice(
      backgrounds[Number(field6("background")?.value)],
    );
    if (!choice || !r.room || choice.value.length > 512)
      throw Error("Choose a supported background and room.");
    const meta =
      typeof data.metadata === "string"
        ? JSON.parse(data.metadata)
        : data.metadata || {};
    const pins = meta.locationBackgroundPins ?? [];
    if (!Array.isArray(pins) || pins.length >= 100)
      throw Error(
        "Check the chat’s location pin list. Marinara allows 100 per chat.",
      );
    if (
      pins.some((pin) =>
        pin.names?.some((n) => n.toLowerCase() === r.room.toLowerCase()),
      )
    )
      throw Error(
        "This room is already pinned. Edit its photo in Marinara’s location pins.",
      );
    if (
      !confirm(
        "Use this photo when Marinara’s World State tracker reports " +
          r.room +
          "? Manage the pin in chat settings.",
      )
    )
      return;
    const pinId =
      "pin_" +
      Array.from(crypto.getRandomValues(new Uint8Array(8)), (n) =>
        n.toString(16).padStart(2, "0"),
      ).join("");
    await metadata(id, {
      locationBackgroundPins: [
        ...pins,
        { id: pinId, names: [r.room], placeId: null, background: choice.value },
      ],
    });
    return (
      "Pinned to " + r.room + ". Marinara follows the chat’s tracked location."
    );
  }
  if (cmd === "agents") {
    const meta =
      typeof data.metadata === "string"
        ? JSON.parse(data.metadata)
        : data.metadata || {};
    const enabled = meta.activeAgentIds ?? [];
    if (!Array.isArray(enabled)) throw Error("Check this chat’s agent list.");
    if (
      !confirm(
        "Enable agents and add World State and Character Tracker to this chat? Existing selections will also run. Check agent models and charges in Marinara.",
      )
    )
      return;
    await metadata(id, {
      enableAgents: true,
      activeAgentIds: [
        ...new Set([...enabled, "world-state", "character-tracker"]),
      ],
    });
    return "Trackers selected. Verify model connections in Agents.";
  }
  if (cmd === "photos") {
    backgroundIndex = 0;
    backgrounds = rows(await api(id, "/backgrounds")).filter((b) =>
      backgroundChoice(b),
    );
    assertChat(id);
    return backgrounds.length
      ? "Choose a photo for this chat."
      : "Add a photo to Marinara’s Backgrounds first.";
  }
  if (cmd === "applyBg" || cmd === "resetBg") {
    const item =
      cmd === "resetBg"
        ? { value: null, url: null }
        : backgroundChoice(backgrounds[Number(field6("background")?.value)]);
    if (!item) throw Error("Select a library background.");
    await metadata(id, { background: item.value });
    const ui = hostApi()?.stores?.ui?.getState?.();
    ui?.setChatBackground?.(item.url);
    return ui?.setChatBackground
      ? "Background saved."
      : "Background saved. Reopen the chat to see it.";
  }
  if (cmd === "facts" || cmd === "reply") {
    if (note && !confirm("Replace the current draft?")) return;
    const text = await (cmd === "facts" ? readTrackers(id) : readReply(id));
    requireDraft();
    setNote(text);
    return "Review the draft before saving.";
  }
  if (cmd === "memory") {
    requireDraft();
    const text = captured.text.trim();
    if (!text) throw Error("Write a memory first.");
    await request6("memory", { id: r.id, text });
    // The POST may already have committed. Never replay it or erase a newer edit.
    if (sameDraft()) {
      setNote("");
      // A reopened panel can display the exact submitted draft; acknowledge
      // it in place rather than repainting the destination view.
      const input = field6("note");
      if (input && input.value === captured.text) input.value = "";
    }
    return "Saved to " + r.name + "’s memories.";
  }
}
async function command6(b) {
  const cmd = b.dataset.p6,
    arg = b.dataset.value;
  if (cmd === "close") return closePanel();
  if (cmd === "legacy") {
    closePanel();
    expand(true);
    return;
  }
  if (cmd === "forget") {
    forget();
    return;
  }
  if (cmd === "pair") {
    const target = readConn(
      field6("address").value.trim(),
      field6("token").value.trim(),
    );
    await request6("read", {}, target);
    conn = target;
    prefs.devotionAddress = target.address;
    try {
      sessionStorage.setItem(sessionKey, JSON.stringify(conn));
    } catch {}
    try {
      await marinara.storage.patch({ devotionAddress: target.address });
    } catch {}
    return "Connected to " + world.name + ".";
  }
  if (!conn || !world) throw Error("Pair with Unraid first.");
  if (cmd === "refresh") {
    await request6();
    return "Updated just now.";
  }
  if (
    paintedRevision !== world.revision &&
    ["advance", "speed", "scene", "auto", "pin", "create", "respond"].includes(
      cmd,
    )
  ) {
    paint();
    throw Error("The estate changed. Review the new details and try again.");
  }
  if (where) return await handleChat(cmd, where);
  if (active()) throw Error("Chat changed. Reopen Estate.");
  if (cmd === "detach") {
    if (
      !confirm(
        "Forget this shortcut and stop its automatic updates? Its last lorebook scene will remain. Use Clear scene & unlink inside the chat to remove it instead.",
      )
    )
      return;
    await updateLinks(arg, null);
    return "Link forgotten.";
  }
  if (cmd === "select") {
    selected = arg;
    return;
  }
  if (cmd === "create") return await createRP(pick(selected));
  if (cmd === "open") return openChat(arg);
  if (cmd === "respond") {
    await request6("respond", { id: arg, choice: b.textContent });
    return "Response recorded.";
  }
  if (cmd === "speed" || cmd === "advance") {
    const speed = Number(field6("speed")?.value);
    if (cmd === "speed" && speed === world.speed) return "Clock unchanged.";
    if (
      (cmd === "advance" || speed > 0) &&
      world.paid &&
      !confirm(
        "This clock change may run configured AI or photo jobs and use provider credits. Continue?",
      )
    )
      return;
    await request6(cmd, cmd === "advance" ? {} : { speed });
    return "Estate clock updated.";
  }
}
panel.addEventListener("input", (e) => {
  if (e.target === field6("background"))
    backgroundIndex = e.target.selectedIndex;
  if (e.target === field6("note")) setNote(e.target.value);
});
panel.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-p6]");
  if (!b || !panel.contains(b) || closed) return;
  if (busy6) {
    if (b.dataset.p6 === "close") closePanel();
    else notify6("Finishing a request. Please try again shortly.");
    return;
  }
  busy6 = true;
  b.disabled = true;
  const started = where, view = panelEpoch;
  const review = ["facts", "reply", "memory"].includes(b.dataset.p6);
  const sameView = () => started === where && (!review || view === panelEpoch);
  notify6("");
  try {
    const info = await command6(b);
    if (sameView() && info) notify6(info);
    if (!closed && (!review || sameView())) paint();
  } catch (error) {
    if (sameView())
      notify6(error.message || "Could not complete the request.");
  } finally {
    b.disabled = false;
    busy6 = false;
  }
});
const tabSelector = '[data-component="HomeBrowserHub.TabList"][role="tablist"]';
function closePanel(focus = false) {
  panelEpoch++;
  const previous = mount;
  if (mount) {
    mount.content.removeAttribute("data-devotion-hidden");
    if (mount.home.hasAttribute("data-devotion-muted")) {
      mount.home.removeAttribute("data-devotion-muted");
      if (
        !mount.list.querySelector(
          "[aria-selected=true]:not(#devotion-estate-tab)",
        )
      )
        mount.home.setAttribute("aria-selected", "true");
    }
    mount.header.removeEventListener("click", nativeNav, true);
  }
  mount = null;
  panel.remove();
  entry.setAttribute("aria-selected", "false");
  launch.hidden = entry.isConnected;
  if (focus) (previous ? entry : launch).focus();
}
function nativeNav(e) {
  if (!entry.contains(e.target) && e.target.closest("button,a")) closePanel();
}
function openPanel(home) {
  if (closed) return;
  closePanel();
  expand(false);
  if (home) {
    const list = entry.closest(tabSelector),
      hub = list?.closest('[data-component="HomeBrowserHub"]');
    const content = hub?.querySelector(
      '[data-component="HomeBrowserHub.Content"]',
    );
    const homeTab = list?.querySelector("#marinara-home-tab-home");
    const header = list?.closest("header");
    if (!content || !header || !homeTab) {
      launch.hidden = false;
      return;
    }
    if (homeTab.getAttribute("aria-selected") !== "true") homeTab.click();
    mount = { list, content, home: homeTab, header };
    header.addEventListener("click", nativeNav, true);
    homeTab.setAttribute("aria-selected", "false");
    homeTab.setAttribute("data-devotion-muted", "");
    content.setAttribute("data-devotion-hidden", "");
    entry.setAttribute("aria-selected", "true");
    panel.className = "";
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", entry.id);
    content.after(panel);
  } else {
    panel.className = "dv-drawer";
    panel.setAttribute("role", "region");
    panel.removeAttribute("aria-labelledby");
    panel.setAttribute("aria-label", "Estate");
    document.body.append(panel);
    launch.hidden = true;
  }
  paint();
  panel.focus();
  if (failures) nextRead = 0;
}
function reconcile() {
  if (closed) return;
  const id = active();
  if (where !== id) {
    closePanel();
    where = id;
    resetTools();
    selected = binding(id)?.resident || selected;
    nextRead = 0;
  }
  const list = !id && document.querySelector(tabSelector);
  const canMount =
    list &&
    list.querySelector("#marinara-home-tab-home") &&
    list.closest("header") &&
    list
      .closest('[data-component="HomeBrowserHub"]')
      ?.querySelector('[data-component="HomeBrowserHub.Content"]');
  if (
    mount &&
    (!mount.content.isConnected ||
      mount.list !== list ||
      !entry.isConnected ||
      !panel.isConnected ||
      mount.list.querySelector(
        "[role=tab][aria-selected=true]:not(#devotion-estate-tab):not(#marinara-home-tab-home)",
      ))
  )
    closePanel();
  if (mount && mount.home.getAttribute("aria-selected") !== "false")
    mount.home.setAttribute("aria-selected", "false");
  if (canMount && entry.parentNode !== list) list.append(entry);
  if (!canMount && entry.parentNode) entry.remove();
  if (box.hidden)
    root.hidden = !!canMount || !!hostApi() || !!panel.isConnected || !!conn;
  launch.hidden = !!canMount || panel.isConnected || !box.hidden;
}
entry.addEventListener("click", () => {
  if (!mount) openPanel(true);
});
launch.addEventListener("click", () => openPanel(false));
panel.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    e.stopPropagation();
    closePanel(true);
  }
});
async function refresh6() {
  if (closed || busy6 || !conn || document.hidden || Date.now() < nextRead)
    return;
  const id = where;
  // Keep the requests count current on Home and on the chat launcher.
  busy6 = true;
  const old = world?.revision,
    stale = failures;
  try {
    await request6();
    if (closed || active() !== id) return;
    if (world.revision !== old || stale || paintedRevision !== world.revision) {
      const deferred = "The estate changed. Refresh to review the latest scene.";
      if (
        !panel.contains(document.activeElement) ||
        panel === document.activeElement
      ) {
        if (toast6 === deferred) toast6 = "";
        paint();
      } else if (world.revision !== old || stale)
        notify6(deferred);
    }
    if (binding(id)?.auto && !autoError) {
      try {
        await syncScene(id, pick(binding(id).resident), true);
      } catch (e) {
        if (!closed && active() === id) {
          autoError = "Auto update paused. " + e.message;
          notify6(autoError);
          launch.title = autoError;
        }
      }
    }
  } catch (e) {
    failures++;
    nextRead = Date.now() + Math.min(60000, 5000 * failures);
    if (!closed) {
      notify6(e.message);
      if (world && failures === 1) paint();
    }
  } finally {
    busy6 = false;
  }
}
const cleanup6 = () => {
  closePanel();
  launch.remove();
  entry.remove();
  for (const value of artUrls.values())
    value.then((uri) => {
      if (uri) URL.revokeObjectURL(uri);
    });
  artUrls.clear();
};
links = Array.isArray(prefs.devotionLinks) ? prefs.devotionLinks : [];
try {
  const saved = JSON.parse(sessionStorage.getItem(sessionKey));
  if (saved) conn = readConn(saved.address, saved.key);
} catch {}
reconcile();
marinara.setInterval(() => {
  reconcile();
  void refresh6();
}, 650);
void refresh6();
