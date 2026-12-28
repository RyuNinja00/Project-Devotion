// Neutral fixtures for the existing read-only review boundary. No extension
// services, prompts, image generation, credentials or physical device calls.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const src = readFileSync(new URL("../marinara/extension.js", import.meta.url), "utf8");
const slice = (start, end) => src.slice(src.indexOf(start), src.indexOf(end));
const reply = (content, extra, at = 2, more = {}) => ({
  role: "assistant", chatId: "fixture", content, extra,
  createdAt: String(at).padStart(4, "0"), ...more,
});
function fixture(list) {
  const calls = [];
  const ctx = vm.createContext({
    api: async (id, path) => {
      calls.push({ id, path });
      return list;
    },
    assertChat: id => assert.equal(id, "fixture"),
    enc: encodeURIComponent,
  });
  vm.runInContext(slice("function visible(row)", "async function storeScene") +
    slice("function clean(text)", "function scene(r)") +
    slice("async function readReply(id)", "function backgroundChoice"), ctx);
  return { read: () => vm.runInContext('readReply("fixture")', ctx), calls,
    visible: row => { ctx.row = row; return vm.runInContext("visible(row)", ctx); },
    review: () => { ctx.list = list; return vm.runInContext('reviewableReply(list,"fixture")', ctx); } };
}

const ordinary = reply("A neutral appointment reminder.", {}, 1);

test("job-level Chroma markers cannot be selected as ordinary text", async () => {
  const f = fixture([ordinary, reply("Generated media caption", { chromaServerJob: "job" })]);
  assert.equal(await f.read(), ordinary.content);
  assert.deepEqual(f.calls, [{ id: "fixture", path: "/chats/fixture/messages?limit=20" }]);
});
test("attachment-only marker from the updated shared contract is excluded", async () => {
  for (const type of ["image", "video"]) {
    const f = fixture([ordinary, reply("Media artifact", JSON.stringify({
      attachments: [{ type, chromaServerJob: "fixture-job" }],
    }))]);
    assert.equal(await f.read(), ordinary.content);
  }
});
test("malformed attachment metadata and hidden top-level scope fail closed", async () => {
  for (const latest of [
    reply("Malformed", { attachments: "bad" }),
    reply("Malformed", []),
    reply("Scoped", {}, 2, { hiddenFromAICharacterIds: ["other"] }),
  ]) assert.equal(await fixture([ordinary, latest]).read(), ordinary.content);
});
test("empty or markup-only latest rows do not replace real text", async () => {
  for (const latest of ["", "   ", "<think>fixture only</think>"]) {
    assert.equal(await fixture([ordinary, reply(latest, {})]).read(), ordinary.content);
  }
});
test("ordinary text and existing exclusions stay intact", async () => {
  const f = fixture([reply("Regular note", { handyPicture: { state: "done" } }, 3),
    reply("Excluded legacy", { chromaLikeness: true }, 7),
    reply("Excluded lock", { likenessLocked: true }, 8),
    reply("Hidden", { hiddenFromAI: true }, 9),
    reply("Wrong thread", {}, 10, { chatId: "other" })]);
  assert.equal(await f.read(), "Regular note");
});

test("the shared legacy/new review helper never substitutes an artifact-only result", async () => {
  const f = fixture([reply("Generated caption", { chromaServerJob: "fixture" }),
    reply("<think>internal</think>", {}), reply("Foreign chat", {}, 3, { chatId: "another" })]);
  assert.equal(f.review(), "");
  await assert.rejects(f.read(), /No visible reply/);
});
test("legacy and current paths share the bounded plain-text excerpt", async () => {
  const value = "A".repeat(850);
  const f = fixture([reply("<think>private analysis</think>" + value, {})]);
  assert.equal(f.review(), "A".repeat(800));
  assert.equal(await f.read(), f.review());
});

test("server.45 native video gallery metadata remains outside the text-review boundary", async () => {
  // The new server/client uses a character video ID and filename rather than
  // an image galleryId. Neither delivery path changes the Chroma markers.
  const video = {
    type: "video", videoId: "neutral-video", filename: "fixture.mp4",
    url: "/api/characters/fixture/gallery/videos/file/fixture.mp4",
    name: "Character video", durationSeconds: 5,
  };
  const native = { ...video, chromaServerJob: "fixture-job" };
  for (const extra of [
    { chromaLikeness: true, chromaServerJob: "fixture-job", attachments: [native] },
    { attachments: [native] }, // per-attachment marker remains sufficient
    JSON.stringify({ chromaLikeness: true, attachments: [video] }), // client delivery
  ]) {
    const f = fixture([ordinary, reply("Neutral media receipt", extra, 9)]);
    assert.equal(await f.read(), ordinary.content);
  }
});
