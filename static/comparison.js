"use strict";
const byId = (id) => document.getElementById(id);
const data = [
  [
    "Kimi K3.1 Pro",
    "kimi-k3-1-pro",
    87.6,
    94.6,
    88.3,
    90.0,
    87.8,
    86.4,
    84.2,
    18,
  ],
  ["GLM 5.3", "glm-5-3", 83.6, 92.5, 73.2, 84.2, 86.7, 85.8, 79.0, 16],
  [
    "GLM 5.3 Flash",
    "glm-5-3-flash",
    81.0,
    98.3,
    71.6,
    76.7,
    89.2,
    56.7,
    67.0,
    15,
  ],
  [
    "DeepSeek V4.1 Flash 1214",
    "deepseek-v4-1-flash-1214",
    80.6,
    84.9,
    80.7,
    85.0,
    79.2,
    74.8,
    70.7,
    17,
  ],
  [
    "Qwen4 35B A3B",
    "qwen4-35b-a3b",
    72.5,
    76.7,
    55.8,
    83.4,
    69.3,
    79.8,
    62.5,
    17,
  ],
];
const metrics = [
  "Index",
  "Voice",
  "Emotion",
  "Companion",
  "Group",
  "Recovery",
  "18+ romance",
  "Checks",
];
function sortBy(column) {
  byId("lenses").innerHTML = metrics
    .map(
      (m, i) =>
        `<button aria-pressed="${i === column}" data-i="${i}">${m}</button>`,
    )
    .join("");
  const sorted = [...data].sort((a, b) => b[column + 2] - a[column + 2]);
  document.querySelector("#scores tbody").innerHTML = sorted
    .map(
      ([name, slug, ...nums]) =>
        `<tr><td><a href="https://airoleplaybench.com/models/${slug}">${name}</a></td>${nums.map((n, i) => `<td style="${i === column ? "background:#263735;color:#a5ead9" : ""}">${i === 7 ? n + "/20" : n.toFixed(1)}</td>`).join("")}</tr>`,
    )
    .join("");
  byId("lensnote").textContent =
    metrics[column] +
    " · " +
    sorted[0][0] +
    " has the highest published value in this group. This is a shortlist for testing.";
}
byId("lenses").onclick = (e) => {
  if (e.target.dataset.i) sortBy(Number(e.target.dataset.i));
};
sortBy(0);
const num = (id) => Math.min(1e9, Math.max(0, Number(byId(id).value) || 0));
const cost = (calls, input, output, a, b, pool) =>
  (7 * calls * (input * a + output * b)) / 1e6 / pool;
function budget() {
  const id = byId("main").value,
    calls = num("calls"),
    input = num("prompt"),
    output = num("completion"),
    limit = Math.max(1, num("limit"));
  const rates = {
    rk: [2, 10, 10],
    rd: [0.3, 1.2, 10],
    rg: [1.4, 4.4, 4],
    rf: [0.15, 0.5, 2],
  };
  const nano =
    (7 * calls * input * (id === "nk" ? 2 : id === "nd" ? 1 : 0)) / 1e6;
  const red =
    (rates[id] ? cost(calls, input, output, ...rates[id]) : 0) +
    cost(num("helpers"), 2000, 180, 0.06, 0.36, 10) +
    cost(num("background"), 4000, 300, ...rates.rd) +
    cost(num("special"), 12000, 600, ...rates.rk);
  const card = (title, n, detail) =>
    `<div class="card"><div class="eyebrow">${title}</div><div class="metric">${(n * 100).toFixed(1)}%</div><div class="meter"><i style="width:${Math.min(100, 100 * n)}%;background:var(--${n > 1 ? "rose" : "mint"})"></i></div>${detail} · ${n > 1 ? "Over allowance" : "Within estimate"}</div>`;
  byId("usage").innerHTML =
    card(
      "NanoGPT",
      nano / limit,
      nano.toFixed(2) + "M of " + limit + "M input",
    ) + card("RedPill Lite", red, "Shared weekly pool");
}
document.querySelector(".controls").oninput = budget;
budget();
