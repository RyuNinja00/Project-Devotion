// Personal extension. All network calls are same-origin Marinara REST requests.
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
const active = () =>
  document.querySelector("[data-chat-composer][data-chat-id]")?.dataset
    .chatId || "";
const msg = (text) => {
  el("status").textContent = text;
};
const expand = (yes) => {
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
  assertChat(id);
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
    return !(
      row.hidden ||
      row.isHidden ||
      row.isSystem ||
      row.hiddenFromAI ||
      extra?.hidden ||
      extra?.hiddenFromAI ||
      extra?.hiddenFromAICharacterIds?.length ||
      extra?.chromaLikeness ||
      extra?.likenessLocked
    );
  } catch {
    return false;
  }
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
        const last = list
          .filter(
            (r) =>
              r.role === "assistant" &&
              visible(r) &&
              (!r.chatId || r.chatId === id) &&
              typeof r.content === "string",
          )
          .sort((a, b) =>
            String(a.createdAt || "").localeCompare(String(b.createdAt || "")),
          )
          .at(-1);
        if (!last) throw Error("No visible reply found. Type a note instead.");
        el("note").value = last.content
          .replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, "")
          .replace(/<[^>]*>/g, "")
          .slice(0, 800);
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
});
