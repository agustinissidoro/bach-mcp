// [bachmcp.mask.2d] (GUI_parameters/bachmcp.mask.2d.js + bachmcp.gui.mask.js): the 1d box with an axis.
// Masks stacked as lanes, each a field over time and up its axis, painted with a disc; out as one Max
// dictionary, a dictionary inside it for each mask (kind field).
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { load, readDict, JS_DIR } = require("./maxmock.js");

const W = 606, H = 246;   // frame 3: lanes 600 px wide

function open(args) {
  const m = load("bachmcp.mask.2d.js", { args: args || ["melody"], width: W, height: H });
  m.wait(100);
  return m;
}
const last = (m) => JSON.parse(JSON.stringify(readDict(m.out[m.out.length - 1][2])));
const boxOf = (m) => { m.ctx.masks.size = [W, H]; return m.ctx.masks; };
const lane = (m, i) => boxOf(m).lanes()[i || 0];
/** The screen point of (ms, a fraction up the axis) in lane i. */
const at = (m, ms, u, i) => { const r = lane(m, i); return [r.x + ms / boxOf(m).span() * r.w, r.y + r.h - u * r.h]; };
/** The weight of the cell nearest (ms, a fraction up the axis) in mask i. */
const w = (m, ms, u, i) => {
  const k = boxOf(m).masks[i || 0], row = Math.min(k.rows - 1, Math.floor(u * k.rows)), col = Math.round(ms / boxOf(m).resolution);
  return k.cells[row * k.cols + col];
};

test("the 1d and 2d scripts are one: they differ in their comment and the DIMS line only", () => {
  const read = (f) => fs.readFileSync(path.join(JS_DIR, "GUI_parameters", f), "utf8").replace(/^\/\*[\s\S]*?\*\/\n/, "");
  const one = read("bachmcp.mask.1d.js").split("\n"), two = read("bachmcp.mask.2d.js").split("\n");
  assert.equal(one.length, two.length);
  const differ = one.map((l, i) => (l === two[i] ? null : [l, two[i]])).filter(Boolean);
  assert.deepEqual(differ, [["const DIMS = 1;   // the one line [bachmcp.mask.1d] and [bachmcp.mask.2d] differ in (a test holds them to it)",
    "const DIMS = 2;   // the one line [bachmcp.mask.1d] and [bachmcp.mask.2d] differ in (a test holds them to it)"]]);
});

test("mask <name> [<axis>]: pitch by default; a field leaves in the dictionary", () => {
  const m = open(["melody"]);
  m.send("mask", "space", "azimuth", "air", "frequency");
  const d = last(m);
  assert.deepEqual(Object.keys(d), ["melody", "space", "air"]);
  assert.deepEqual(d.melody.y_axis, { name: "pitch", unit: "mc", low: 3600, high: 9600 });
  assert.equal(d.melody.kind, "field");
  assert.deepEqual([d.melody.values.length, d.melody.values[0].length, d.melody.step_ms, d.melody.span_ms], [61, 601, 50, 30000]);
  assert.deepEqual(d.space.y_axis, { name: "azimuth", unit: "deg", low: -180, high: 180 });
  assert.deepEqual([d.air.y_axis.log, d.air.values.length], [true, 121]);
});

test("axis: a preset or your own; range and log are the 1d box's", () => {
  const m = open(["a"]);
  m.send("a", "y_axis", "elevation");
  assert.equal(last(m).a.values.length, 37);
  m.send("a", "y_axis", "height", "m", 0, 10);
  assert.deepEqual(last(m).a.y_axis, { name: "height", unit: "m", low: 0, high: 10 });
  assert.equal(last(m).a.values.length, 37, "your own axis keeps the rows");
  m.send("a", "range", 1, 2);
  m.send("a", "y_axis", "x", "parsec", 0, 1);
  assert.match(m.posts[0], /a y_axis, not a range/);
  assert.match(m.posts[1], /y_axis unit/);
});

test("y_axis <name> labels ...: categories equally far apart, out with their labels", () => {
  const m = open(["vowel"]);
  m.send("vowel", "y_axis", "vowel", "labels", "A", "E", "I", "O", "U");
  const a = last(m).vowel.y_axis;
  assert.deepEqual([a.name, a.unit, a.low, a.high, a.labels], ["vowel", "", 0, 4, ["A", "E", "I", "O", "U"]]);
  assert.equal(last(m).vowel.values.length, 4 * 12 + 1, "12 rows between two labels");
  m.send("vowel", "y_axis", "v", "labels", "A");
  assert.match(m.posts[m.posts.length - 1], /at least two labels/);
  m.send("vowel", "y_axis", "v", "labels", "A", "A");
  assert.match(m.posts[m.posts.length - 1], /twice/);
});

test("the vowel preset: A E I O U as labels, by y_axis or after a name", () => {
  const m = open(["v", "vowel", "w"]);
  m.send("w", "y_axis", "vowel");
  const d = last(m);
  assert.deepEqual(d.w.y_axis.labels, ["A", "E", "I", "O", "U"]);
  assert.deepEqual(d.v.y_axis.labels, ["A", "E", "I", "O", "U"], "mask v vowel");
  assert.equal(d.v.values.length, 49);
});

test("y_axis stops and rows: values at places, labels with values, rows between stops by argument", () => {
  const m = open(["f"]);
  m.send("f", "y_axis", "formant", "stops", "a=300", "e=500", "i=2000", "at", 0, 0.25, 1, "unit", "hz", "rows", 4);
  const a = last(m).f.y_axis;
  assert.deepEqual(a.stops, [{ at: 0, value: 300, label: "a" }, { at: 0.25, value: 500, label: "e" }, { at: 1, value: 2000, label: "i" }]);
  assert.equal(last(m).f.values.length, 2 * 4 + 1);
  m.send("f", "y_axis", "v", "labels", "A", "E", "I", "rows", 3);
  assert.equal(last(m).f.values.length, 2 * 3 + 1);
  m.send("f", "y_axis", "x", "stops", 5, 1);
  assert.match(m.posts[m.posts.length - 1], /must rise/);
  m.send("f", "y_axis", "x", "stops", 1, 2, "at", 0, 0.5);
  assert.match(m.posts[m.posts.length - 1], /last 1/);
});

test("the brush is a disc: it paints near the pointer in time and up the axis, one lane only", () => {
  const m = open(["melody", "bass"]);
  m.send("strength", 1);
  m.send("hardness", 1);
  m.send("radius", 12);
  const [x, y] = at(m, 15000, 0.5);
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(x, y, 0);
  assert.ok(w(m, 15000, 0.5) > 0.99);
  assert.equal(w(m, 15000, 0.95), 0, "far up the axis: untouched");
  assert.equal(w(m, 2000, 0.5), 0, "far in time: untouched");
  assert.ok(boxOf(m).masks[1].cells.every((v) => v === 0), "the other lane untouched");
  assert.equal(m.out.length, 1);
  assert.equal(last(m).melody.values[30][300], 1);
});

test("a stroke up the axis follows the pointer; option subtracts; shift blurs", () => {
  const m = open(["melody"]);
  m.send("strength", 1);
  m.send("radius", 8);
  m.send("hardness", 1);
  const a = at(m, 5000, 0.1), b = at(m, 25000, 0.9);
  m.ctx.onclick(a[0], a[1], 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(b[0], b[1], 1);
  m.ctx.ondrag(b[0], b[1], 0);
  assert.ok(w(m, 15000, 0.5) > 0.99, "the middle of the line");
  assert.equal(w(m, 15000, 0.1), 0, "a diagonal, not a band");
  m.send("fill", 0.5);
  m.send("strength", 0.1);
  const c = at(m, 15000, 0.5);
  m.ctx.onclick(c[0], c[1], 1, 0, 0, 0, 1, 0);
  m.ctx.ondrag(c[0], c[1], 0);
  assert.ok(Math.abs(w(m, 15000, 0.5) - 0.45) < 1e-9);
  m.send("clear");
  m.send("melody", "gradient", 1, 1, 14000, 16000);
  const edge = boxOf(m).masks[0].cells.indexOf(0, 30 * 601 + 300);
  const e = at(m, 15500, 0.5), f = at(m, 16500, 0.5);
  m.ctx.onclick(e[0], e[1], 1, 0, 1, 0, 0, 0);
  m.ctx.ondrag(f[0], f[1], 1);
  m.ctx.ondrag(f[0], f[1], 0);
  assert.ok(boxOf(m).masks[0].cells[edge] > 0, "the edge softened");
});

test("messages to all and to one; feather blurs both ways", () => {
  const m = open(["a", "b"]);
  m.send("fill", 0.5);
  m.send("b", "clear");
  assert.deepEqual([w(m, 0, 0, 0), w(m, 0, 0, 1)], [0.5, 0]);
  m.send("a", "clear");
  const k = boxOf(m).masks[0];
  k.cells[30 * k.cols + 300] = 1;
  m.send("a", "feather", 2);
  assert.ok(k.cells[32 * k.cols + 300] > 0 && k.cells[30 * k.cols + 302] > 0, "up the axis and along time");
});

test("length and resolution keep every row", () => {
  const m = open(["a"]);
  m.send("gradient");
  m.send("resolution", 100);
  let d = last(m).a;
  assert.deepEqual([d.values.length, d.values[0].length], [61, 301]);
  assert.ok(Math.abs(d.values[60][150] - 0.5) < 0.01);
  m.send("length", 60000);
  d = last(m).a;
  assert.equal(d.values[0].length, 601);
  m.send("resolution", 1);
  assert.match(m.posts.pop(), /too many cells/);
});

test("it draws: the axis on the lane's left, the name with its axis, and an Image when there is one", () => {
  const m = open(["melody"]);
  m.ctx.paint();
  const texts = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(texts.includes("melody · pitch"));
  assert.ok(texts.includes("C3"), texts.join(" | "));   // the axis's low end (bach: C5 = 6000)
  const drawn = [];
  const n = load("bachmcp.mask.2d.js", { args: ["melody"], width: W, height: H, globals: {
    Image: class { constructor(w, h) { this.size = [w, h]; } setpixel(...a) { drawn.push(a); } } } });
  n.ctx.mgraphics.image_surface_draw = (...a) => drawn.push(["draw", ...a]);
  n.ctx.paint();
  assert.equal(drawn.filter((d) => d[0] !== "draw").length, 61 * 601, "every cell once");
  assert.ok(drawn.some((d) => d[0] === "draw"));
});

test("saved and restored, sending nothing", () => {
  const m = open(["melody"]);
  m.send("mask", "space", "azimuth");
  m.send("melody", "gradient", 0.2, 0.8);
  m.ctx.save();
  const parts = m.embedded[0].slice(1);
  const n = load("bachmcp.mask.2d.js", { args: [], width: W, height: H });
  n.send("restore", ...parts);
  n.wait(100);
  assert.equal(n.out.length, 0);
  assert.equal(JSON.stringify(n.ctx.masks.snapshot()), JSON.stringify(m.ctx.masks.snapshot()));
  assert.equal(n.ctx.masks.masks[1].axis.name, "azimuth");
});

test("a big painting is saved in parts Max can hold (a symbol: 32767 characters at most), and comes back whole", () => {
  const m = open(["a", "b"]);
  m.send("noise", 1, 5);
  m.ctx.save();
  const [verb, ...parts] = m.embedded[0];
  assert.equal(verb, "restore");
  assert.ok(parts.length > 1, `${parts.length} parts`);
  assert.ok(parts.every((p) => typeof p === "string" && p.length <= 32767));
  const n = load("bachmcp.mask.2d.js", { args: [], width: W, height: H });
  n.send("restore", ...parts);
  assert.equal(JSON.stringify(n.ctx.masks.snapshot()), JSON.stringify(m.ctx.masks.snapshot()));
  n.send("restore", parts[0]);
  assert.match(n.posts.pop(), /could not be read/);
});

test("shift moves every row along time, wrapping", () => {
  const m = open(["a"]);
  const k = boxOf(m).masks[0];
  m.send("clear");
  k.cells[5 * k.cols + 0] = 1;
  k.cells[40 * k.cols + 600] = 1;
  m.send("a", "shift", 50);
  const v = last(m).a.values;
  assert.ok(v.every((row) => row.every((u) => u === 0 || u === 1)), "nothing averaged");
  assert.deepEqual([v[5][0], v[5][1], v[40][600], v[40][0]], [0, 1, 0, 1], "row 40's last cell wrapped to the start");
});
