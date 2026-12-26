// Devotion adapter for Handy Adaptive. Never import credentials, command
// strings or arbitrary provider settings from a library or profile.
import { STARTER_LIBRARY, synthesize, enforceLimits, posAt } from "./synth.js";
import { seedStyle, effect, describe } from "./charstyle.js";
export { STARTER_LIBRARY, posAt };
function verify(
  ok,
  msg = "Invalid data in this Adaptive file. Check the export format.",
) {
  if (!ok) throw Error(msg);
}
function numeric(n, min, max) {
  verify(Number.isFinite(n) && n >= min && n <= max);
  return n;
}
function entries(src, max = 50000) {
  verify(src && typeof src === "object" && !Array.isArray(src));
  const pairs = Object.entries(src);
  verify(pairs.length <= max);
  for (const [key] of pairs)
    verify(
      key.length > 0 &&
        key.length <= 240 &&
        !(key in Object.prototype) &&
        !key.includes("\0"),
    );
  return pairs;
}
export function library(input) {
  const acts = Object.create(null);
  let count = 0;
  for (const [name, a] of entries(input?.acts, 512)) {
    verify(
      name.length <= 80 && a?.rate && a.amp && a.center,
      "Choose a motion_library.json file.",
    );
    const profile = {};
    for (const k of ["rate", "amp", "center"])
      profile[k] = { mean: numeric(a[k].mean, 0, k === "rate" ? 100 : 150) };
    for (const k of ["irregularity", "asym", "pause_frac", "amp_std"])
      if (a[k] != null) profile[k] = numeric(a[k], 0, 1000);
    verify(Array.isArray(a.motifs ?? []));
    profile.motifs = (a.motifs ?? []).map((m) => {
      verify(
        m &&
          Array.isArray(m.strokes) &&
          m.strokes.length >= 2 &&
          m.strokes.length <= 2048 &&
          ++count <= 40000,
      );
      const id = String(m.id ?? "");
      verify(
        id.length > 0 &&
          id.length < 200 &&
          !(id in Object.prototype) &&
          ["string", "number"].includes(typeof m.id),
      );
      return {
        id,
        rate: numeric(m.rate, 0.00001, 200),
        amp: numeric(m.amp, 0, 150),
        center: numeric(m.center, 0, 100),
        strokes: m.strokes.map((x) => {
          verify(Array.isArray(x) && x.length === 2);
          return [numeric(x[0], 0, 600000), numeric(x[1], 0, 100)];
        }),
      };
    });
    acts[name] = profile;
  }
  verify(Object.keys(acts).length, "This library has no acts.");
  return { acts };
}
export function profile(input) {
  verify(
    input?.acts && (input?.motifs || input?.banned),
    "Choose an exported handy-profile.json.",
  );
  const result = { acts: Object.create(null) };
  for (const [name, settings] of entries(input.acts, 2048)) {
    const a = (result.acts[name] = {});
    for (const k of [
      "rateMul",
      "ampMul",
      "variation",
      "centerShift",
      "keptSec",
      "n",
      "loves",
    ])
      if (settings?.[k] != null) a[k] = numeric(settings[k], -1e7, 1e7);
  }
  for (const type of ["motifs", "phaseMotifs", "trans", "banned"]) {
    const map = (result[type] = Object.create(null));
    for (const [key, v] of entries(input[type] ?? {}, 150000)) {
      if (type === "banned") {
        verify(typeof v === "boolean" || Number.isFinite(v));
        map[key] = !!v;
      } else map[key] = numeric(v, -1e7, 1e7);
    }
  }
  return result;
}
function traits(r) {
  const t = seedStyle([r.traits, r.role, r.goal].join(". ")).traits;
  t.exp = r.skills.Rhythm / 100;
  return t;
}
export const description = (r) => describe(traits(r));
export function build(
  r,
  partner,
  lib,
  prefs,
  { low, high, cap, pace, seconds, pattern, duet, reverse },
) {
  verify(
    [low, high, cap, pace].every(Number.isInteger) &&
      low >= 0 &&
      high <= 100 &&
      high - low >= 5 &&
      cap >= 10 &&
      cap <= 160 &&
      pace >= 10 &&
      pace <= 90,
    "Use a 0–100% travel window at least 5 points wide, a 10–160%/s speed cap and a 10–90 tempo.",
  );
  verify(
    [5, 15, 30, 60].includes(seconds) && Object.hasOwn(lib.acts, pattern),
    "Select a pattern and a duration.",
  );
  const durationMs = 1000 * seconds;
  const style = effect(traits(r));
  const intent = { act: pattern, intensity: pace / 100, style };
  if (partner) {
    intent.styles = [style, effect(traits(partner))];
    intent.duet = duet;
  }
  const seq = synthesize({
    lib,
    prefs,
    intent,
    limits: { minMs: 90, maxVel: 600 },
    durationMs,
  });
  const mapped = seq.actions.map(({ at, pos }) => ({
    at,
    pos: low + ((reverse ? 100 - pos : pos) * (high - low)) / 100,
  }));
  const timed = enforceLimits(mapped, {
    floor: low,
    ceil: high,
    maxVel: cap,
    minMs: 90,
  });
  const actions = [];
  for (const pt of timed) {
    const last = actions.at(-1);
    if (last)
      pt.at = Math.max(
        pt.at,
        last.at + 90,
        last.at + Math.ceil((1000 * Math.abs(pt.pos - last.pos)) / cap),
      );
    if (pt.at > durationMs) break;
    actions.push(pt);
  }
  const prev = actions.at(-1);
  const dt = durationMs - prev.at;
  if (dt >= 80) {
    const delta = posAt(timed, durationMs) - prev.pos;
    const dx =
      Math.sign(delta) *
      Math.min(Math.round(Math.abs(delta)), Math.floor((dt * cap) / 1000));
    actions.push({ at: durationMs, pos: prev.pos + dx });
  } else prev.at = durationMs;
  verify(
    actions.length >= 2 &&
      actions[0].at === 0 &&
      actions.every(
        (p) =>
          Number.isInteger(p.pos) &&
          p.pos >= low &&
          p.pos <= high &&
          Number.isInteger(p.at),
      ) &&
      new Set(actions.map((x) => x.pos)).size > 1,
    "No usable motion. Adjust the window or choose a different pattern.",
  );
  return { low, high, cap, actions };
}
