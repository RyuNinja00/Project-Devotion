// Run with Node 22.7+ or 24. No network calls.
import assert from "node:assert/strict";
import {
  build,
  description,
  library,
  profile,
  STARTER_LIBRARY,
} from "../static/plan.js";
import { synthesize } from "../static/synth.js";

let seed = 13;
Math.random = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
};
const sample = {
  id: "example@250",
  rate: 1.1,
  amp: 40,
  center: 55,
  start: 30,
  strokes: [
    [450, 75],
    [450, 35],
    [450, 75],
  ],
};
const custom = library({
  acts: { test: { ...STARTER_LIBRARY.acts.teasing, motifs: [sample] } },
});
const prefs = profile({
  acts: { test: { rateMul: 0.95, n: 6 } },
  motifs: { "example@250": 1 },
  banned: { "example@250": true },
  key: "ignored",
  characters: { foo: {} },
});
assert.ok(!prefs.key && !prefs.characters);
for (const invalid of [
  {},
  { acts: {} },
  { acts: { bad: { rate: 3 } } },
  {
    acts: {
      bad: {
        ...STARTER_LIBRARY.acts.teasing,
        motifs: [{ ...sample, strokes: [] }],
      },
    },
  },
  {
    acts: {
      bad: {
        ...STARTER_LIBRARY.acts.teasing,
        motifs: [{ ...sample, id: "constructor" }],
      },
    },
  },
  JSON.parse('{"acts":{"__proto__":{}}}'),
])
  assert.throws(() => library(invalid));
assert.throws(() => profile({ acts: {}, motifs: { test: "text" } }));
for (let i = 0; i < 50; i++) {
  const x = synthesize({
    lib: custom,
    intent: { act: "test" },
    prefs,
    limits: {},
    durationMs: 15000,
  });
  assert.ok(x.used.every((part) => part.motif !== "example@250"));
}
const res = (traits, Rhythm) => ({ traits, skills: { Rhythm } });
const a = res("Reserved and shy, thoughtful", 14),
  b = res("Bold, teasing, playful", 95);
assert.notEqual(description(a), description(b));
let tests = 0;
for (const lib of [STARTER_LIBRARY, custom])
  for (const pattern of Object.keys(lib.acts))
    for (const seconds of [5, 15, 30, 60])
      for (const cap of [10, 45, 160])
        for (const [low, high] of [
          [0, 100],
          [35, 65],
        ])
          for (const partner of [null, a, b])
            for (const reverse of [false, true]) {
              const { actions } = build(b, partner, lib, prefs, {
                seconds,
                cap,
                low,
                high,
                pattern,
                pace: reverse ? 90 : 10,
                duet: partner === a ? "alternate" : "together",
                reverse,
              });
              assert.equal(actions[0].at, 0);
              assert.equal(actions.at(-1).at, seconds * 1000);
              assert.ok(actions.length > 1 && actions.length <= 1200);
              for (let i = 0; i < actions.length; i++) {
                const { at, pos } = actions[i];
                assert.ok(
                  Number.isInteger(pos) &&
                    pos >= low &&
                    pos <= high &&
                    Number.isInteger(at),
                );
                if (i) {
                  const dt = at - actions[i - 1].at;
                  assert.ok(
                    dt >= 80 &&
                      Math.abs(pos - actions[i - 1].pos) * 1000 <= dt * cap,
                  );
                }
              }
              tests++;
            }
console.log(
  "PASS • " +
    tests +
    " motion plans, import validation and banned motif filtering.",
);
