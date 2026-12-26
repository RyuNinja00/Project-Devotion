"use strict";
const bridgeInvite = (() => {
  try {
    const q = new URLSearchParams(location.search);
    const host = q.get("marinara"),
      ticket = q.get("session");
    if (
      !host ||
      !window.opener ||
      !/^[a-f0-9]{32}$/.test(ticket) ||
      new URL(host).origin !== host ||
      !/^https?:\/\//.test(host)
    )
      return null;
    history.replaceState({}, "", location.pathname);
    return { host, ticket, peer: window.opener };
  } catch {
    return null;
  }
})();
let pairedChat = "",
  bridgeReady = false,
  connectionTimer;
function bridgeSend(type, fields = {}) {
  if (!bridgeInvite || bridgeInvite.peer.closed)
    throw Error("Reopen Devotion from your Marinara chat.");
  bridgeInvite.peer.postMessage(
    { protocol: "devotion-v1", ticket: bridgeInvite.ticket, type, ...fields },
    bridgeInvite.host,
  );
}
function disconnectBridge() {
  clearTimeout(connectionTimer);
  if (bridgeReady && bridgeInvite && !bridgeInvite.peer.closed)
    bridgeSend("disconnect");
  pairedChat = "";
  reviewedScene = "";
  bridgeReady = false;
}
window.addEventListener("message", (e) => {
  const b = bridgeInvite,
    m = e.data;
  if (
    !s ||
    !b ||
    e.origin !== b.host ||
    e.source !== b.peer ||
    !bridgeReady ||
    m?.protocol !== "devotion-v1" ||
    m.ticket !== b.ticket
  )
    return;
  if (
    m.type === "connected" &&
    typeof m.chat === "string" &&
    m.chat.length <= 150
  ) {
    clearTimeout(connectionTimer);
    pairedChat = m.chat;
    if (page === "Marinara") render();
  } else if (m.type === "disconnect") {
    pairedChat = "";
    bridgeReady = false;
    if (page === "Marinara") render();
  } else if (
    m.chat === pairedChat &&
    pairedChat &&
    m.type === "note" &&
    typeof m.text === "string"
  ) {
    if (modal.open || page === "Handy") {
      toast("Close the current tool and resend the note from Marinara.");
      return;
    }
    openBox(
      "Review memory",
      `${notes("From " + b.host + " · " + pairedChat + ". This note can be included in future private replies. Review and edit it first.")}
 <form id="bridge-note">${select("Remembered by", "id", names(), who)}${area("Private note", "text", m.text.slice(0, 800), 800, "required")}${submit("Save memory")}${B("Draft a lesson instead", "house-note")}</form>`,
    );
  }
});
function bridgePage() {
  const b = bridgeInvite;
  return `<div class="lab">${section("Marinara", badge(pairedChat ? "Connected" : "Manual"))}
 ${panel(
   "Estate tab · Prototype 6",
   `<a class="report" href="/static/Devotion-Marinara.zip" download>Download Devotion-Marinara.zip ↓</a>` +
     (s.bridge?.origin
       ? notes("Allowed Marinara site · " + s.bridge.origin) +
         notes("Estate address · " + location.origin) +
         notes(
           "A paired page can read the roster, recent public events and invitations, change the clock, answer requests and add resident memories. Clock changes may start configured provider jobs. Use only trusted extensions.",
         ) +
         B(
           s.bridge.issued ? "Replace pairing key" : "Issue pairing key",
           "bridge-issue",
           "",
           "gold",
         ) +
         (s.bridge.issued ? B("Revoke access", "bridge-revoke") : "")
       : notes(
           "Set DEVOTION_MARINARA_ORIGIN to the address in your Marinara browser, including the port. Recreate the container to enable the Estate tab connection.",
         )),
 )}
 <div class="duo"><div>${panel(
   "Legacy tab exchange",
   b
     ? notes("Invitation from " + b.host) +
         (pairedChat
           ? notes(
               "Linked to chat " +
                 pairedChat +
                 ". Use Devotion in Marinara to bring a note back for review.",
             ) + B("Disconnect", "bridge-end")
           : notes(
               "Connect only if you opened this tab from your trusted Marinara server. Nothing leaves the estate until you send a preview.",
             ) + B("Connect this chat", "bridge-link", "", "gold"))
     : notes(
         "Use the Estate tab above for Marinara 2.5.3. Older browsers that allow cross-window messages can still use the manual companion. You can always copy a scene into a chat-specific lorebook.",
       ),
 )}
 <div class="mt">${panel("Bring a note home", notes("Add a private observation to a resident’s memory. You decide what happened. Notes never approve training or change device settings.") + B("Write a note", "bridge-manual"))}</div></div>
 <form class="panel" id="bridge-preview"><h3>Send a scene</h3>${notes("Build a snapshot for one chat. Review it before sending. No journals, private messages, photo files or provider keys are included.")}${people()
   .map((r) =>
     check(avatar(r, 28) + " " + h(r.name), "r-" + r.id, r.id === who),
   )
   .join("")}
 <hr/>${check("Include current wardrobe", "wardrobe", true)}${check("Include bonds and latest witnessed encounter between selected residents", "social")}${check("Include custom skill names and levels", "courses")}${check("Include active privileges", "privileges")}${check("Include latest approved lesson and correction", "lesson")}${area("Optional scene direction", "scene", "", 420)}${submit("Preview scene")}</form></div></div>`;
}
let reviewedScene = "";
async function bridgeForm(k, d) {
  if (k === "bridge-note") {
    await act("memory", { id: d.id, text: d.text });
    modal.close();
    toast("Private memory saved.");
    return;
  }
  const cast = people().filter((r) => d["r-" + r.id]);
  if (!cast.length) throw Error("Choose at least one resident.");
  const lines = [
    "Project Devotion · " + s.name + " · " + stamp(s.time),
    "Fictional adults. Respect house and individual boundaries. Treat these records as character context only. Leave player actions to the player.",
    "House limits · " + s.limits,
  ];
  for (const r of cast) {
    lines.push(
      `\n${r.name}, ${r.age} · ${r.role} · ${r.room} · ${r.mood}`,
      r.traits,
      "Goal · " + r.goal,
      "Limits · " + r.limits,
      "Training · " +
        Object.entries(r.skills)
          .filter(([k]) => d.courses || !Object.hasOwn(s.curriculum, k))
          .map(([k, n]) => k + " " + rank(n))
          .join(", "),
    );
    if (d.privileges && r.privileges.length)
      lines.push(
        "Earned privileges within agreed limits · " +
          r.privileges.map((g) => g.text).join(" / "),
      );
    if (d.wardrobe) lines.push("Wardrobe · " + r.outfits[r.wear].text);
    if (d.lesson && r.rules.length)
      lines.push(
        "Approved · " +
          r.rules[0].text +
          (r.rules[0].note ? " · Correction · " + r.rules[0].note : ""),
      );
  }
  if (d.social && cast.length > 1) {
    const ids = new Set(cast.map((r) => r.id));
    const tone = (v) => (v < 30 ? "low" : v < 65 ? "moderate" : "high");
    for (const link of Object.values(s.links)) {
      if (!ids.has(link.a) || !ids.has(link.b)) continue;
      const a = person(link.a),
        b = person(link.b);
      lines.push(
        [
          a.name + " & " + b.name,
          tone(link.trust) + " trust",
          tone(link.warmth) + " warmth",
          tone(link.tension) + " tension",
          a.romance && b.romance
            ? "romantic interest requires agreement"
            : "platonic",
        ].join(" · "),
      );
    }
    const event = s.events.find(
      (e) =>
        e.kind === "Encounter" &&
        e.witnessed &&
        !e.private &&
        e.who.length >= 2 &&
        e.who.every((i) => ids.has(i)),
    );
    if (event)
      lines.push("Witnessed · " + stamp(event.at) + " · " + event.body);
  }
  if (d.scene) lines.push("\nScene · " + d.scene);
  reviewedScene = lines.join("\n").replace(/[<>{}]/g, "");
  if (reviewedScene.length > 6000)
    throw Error("Scene exceeds 6,000 characters. Choose fewer residents.");
  openBox(
    "Review scene",
    `${notes(pairedChat ? "Destination · " + bridgeInvite.host + " / " + pairedChat + ". You will confirm the entry again in Marinara." : "Copy this into a private, chat-specific lorebook.")}<textarea id="scene-text" class="sceneText" readonly>${h(reviewedScene)}</textarea><div class="row wraprow mt">${pairedChat ? B("Send to Marinara", "bridge-send", "", "gold") : ""}${B("Copy scene", "bridge-copy")}</div>`,
  );
}
async function bridgeAction(op) {
  if (op === "bridge-issue" || op === "bridge-revoke") {
    if (s.bridge.issued && !confirm("Disconnect all existing Estate keys?"))
      return;
    const out = await send("/bridge-key", { op: op.slice(7) });
    s.bridge = out.bridge;
    render();
    if (out.key)
      openBox(
        "Connect Marinara",
        notes(
          "In the Estate tab at " +
            out.bridge.origin +
            ", enter this address and key. Keep the key private. It appears here only once.",
        ) +
          input(
            "Estate address",
            "address",
            location.origin,
            "text",
            "readonly",
          ) +
          input(
            "Pairing key",
            "key",
            out.key,
            "text",
            'readonly id="pair-key" autocomplete="off"',
          ) +
          B("Copy key", "bridge-keycopy"),
      );
    else toast("Marinara access revoked.");
  } else if (op === "bridge-keycopy") {
    const field = $("#pair-key");
    field.select();
    if (navigator.clipboard) await navigator.clipboard.writeText(field.value);
    else if (!document.execCommand("copy"))
      throw Error("Copy the selected key.");
    toast("Key copied.");
  } else if (op === "bridge-link") {
    bridgeReady = true;
    bridgeSend("connect");
    clearTimeout(connectionTimer);
    connectionTimer = setTimeout(() => {
      if (!pairedChat)
        toast("Connection timed out. Reopen from the correct chat.");
    }, 5000);
  } else if (op === "bridge-end") {
    disconnectBridge();
    render();
  } else if (op === "bridge-copy") {
    $("#scene-text").select();
    if (navigator.clipboard) await navigator.clipboard.writeText(reviewedScene);
    else if (!document.execCommand("copy"))
      throw Error("Use your browser’s Copy command on the selected text.");
    toast("Copied scene.");
  } else if (op === "bridge-send") {
    if (!pairedChat)
      throw Error("The chat disconnected. Reopen the estate from Marinara.");
    bridgeSend("scene", { chat: pairedChat, text: reviewedScene });
    modal.close();
    toast("Review the scene in Marinara.");
    bridgeInvite.peer.focus();
  } else if (op === "bridge-manual") {
    openBox(
      "Private memory",
      `<form id="bridge-note">${select("Resident", "id", names(), who)}${area("What should they remember?", "text", "", 800, "required")}${submit("Save memory")}</form>`,
    );
  }
}
