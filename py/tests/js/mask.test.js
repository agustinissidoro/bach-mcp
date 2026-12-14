// [bachmcp.mask.1d] (GUI_parameters/bachmcp.mask.1d.js + bachmcp.gui.mask.js): masks stacked as lanes, made by
// "mask <name>", told one by one ("<name> <verb>") or all at once ("<verb>"), painted with the mouse and
// keys; out as one Max dictionary (dictionary <name>), a dictionary inside it for each mask.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { load, readDict, legacyRequire } = require("./maxmock.js");

const W = 606, H = 66;   // frame 3: lanes 600 px wide

function open(args) {
  const m = load("bachmcp.mask.1d.js", { args: args || ["density"], width: W, height: H });
  m.wait(100);   // the patch has restored the box: from now on it sends
  return m;
}

/** Every output: its dictionary's content (the outlet says only dictionary <name>). */
function sent(m) {
  return m.out.map((o) => {
    assert.deepEqual([o[0], o[1], o.length], [0, "dictionary", 3], "dictionary <name>, nothing else");
    return JSON.parse(JSON.stringify(readDict(o[2])));
  });
}
const last = (m) => sent(m).pop();

const boxOf = (m) => { m.ctx.masks.size = [W, H]; return m.ctx.masks; };
const lane = (m, i) => boxOf(m).lanes()[i || 0];
const x = (m, ms, i) => { const r = lane(m, i); return r.x + ms / boxOf(m).span() * r.w; };
const y = (m, i) => { const r = lane(m, i); return r.y + r.h / 2; };
const w = (m, ms, i) => boxOf(m).masks[i || 0].cells[Math.round(ms / boxOf(m).resolution)];

/** A stroke over times (ms) on lane i, mods: shift, alt. */
function stroke(m, times, mods = {}, i = 0) {
  m.ctx.onclick(x(m, times[0], i), y(m, i), 1, 0, mods.shift ? 1 : 0, 0, mods.alt ? 1 : 0, 0);
  for (const t of times.slice(1)) m.ctx.ondrag(x(m, t, i), y(m, i), 1);
  m.ctx.ondrag(x(m, times[times.length - 1], i), y(m, i), 0);
}

test("the part keeps to ES5 exports: it loads as the legacy engine loads it", () => {
  assert.equal(typeof legacyRequire("bachmcp.gui.mask.js").Masks, "function");
});

test("arguments are masks; mask <name> adds a lane each; nothing sent at load", () => {
  const m = open(["violin"]);
  assert.equal(m.out.length, 0);
  m.send("mask", "cello");
  m.send("mask", "viola", "bass");
  m.send("mask", "cello");   // there already: nothing
  const k = boxOf(m);
  assert.deepEqual(k.masks.map((s) => s.name), ["violin", "cello", "viola", "bass"]);
  assert.equal(k.strength, 0.1);
  const lanes = k.lanes();
  assert.equal(lanes.length, 4);
  assert.ok(lanes[1].y > lanes[0].y + lanes[0].h, "stacked, a gap between");
  assert.deepEqual(Object.keys(last(m)), ["violin", "cello", "viola", "bass"]);
  assert.equal(sent(m).length, 2, "one dictionary per change");
});

test("the dictionary: a dictionary inside for each mask, audio_mask's lane JSON, one Dict reused", () => {
  const m = open(["violin", "cello"]);
  m.send("violin", "range", 2, 40);
  m.send("violin", "log", 1);
  m.send("violin", "about", "sparse", "then", "a", "burst");
  const d = last(m);
  assert.deepEqual(Object.keys(d), ["violin", "cello"]);
  const v = d.violin;
  assert.equal(v.kind, "lane");
  assert.deepEqual([v.name, v.span_ms, v.step_ms, v.values.length], ["violin", 30000, 50, 601]);
  assert.deepEqual([v.range, v.log, v.about], [[2, 40], true, "sparse then a burst"]);
  assert.ok(!("target" in v) && !("follow" in v), "what a mask drives, the prompt says");
  assert.throws(() => m.ctx.masks.route("violin", ["target", "density"]), /no message target/);
  assert.equal(new Set(m.out.map((o) => o[2])).size, 1);
});

test("<name> <verb> tells one mask; <verb> alone tells every mask", () => {
  const m = open(["violin", "cello"]);
  m.send("fill", 0.5);
  assert.deepEqual([w(m, 0, 0), w(m, 0, 1)], [0.5, 0.5]);
  m.send("violin", "clear");
  assert.deepEqual([w(m, 0, 0), w(m, 0, 1)], [0, 0.5]);
  m.send("cello", "gradient");
  assert.deepEqual([w(m, 0, 1), w(m, 15000, 1), w(m, 30000, 1)], [0, 0.5, 1], "gradient alone: 0 to 1");
  m.send("clear");
  assert.ok(boxOf(m).masks.every((s) => s.cells.every((v) => v === 0)));
  m.send("violin", "bang");
  assert.deepEqual(Object.keys(last(m)), ["violin", "cello"], "always every mask");
});

test("remove and rename; the dictionary follows", () => {
  const m = open(["violin", "cello"]);
  m.send("violin", "remove");
  assert.deepEqual(Object.keys(last(m)), ["cello"]);
  m.send("cello", "name", "viola");
  assert.deepEqual(Object.keys(last(m)), ["viola"]);
  assert.equal(last(m).viola.name, "viola");
  m.send("remove");
  assert.deepEqual(last(m), {}, "every mask gone: an empty dictionary");
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  assert.ok(m.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && /mask <name>/.test(c[1])));
});

test("refusals are said, nothing sent", () => {
  const m = open(["violin"]);
  m.send("mask", "clear");
  m.send("mask", "1bad");
  m.send("cello", "clear");
  m.send("violin", "smudge");
  m.send("name", "x");
  m.send("violin");
  m.send("violin", "range", 0, 4);
  assert.equal(m.out.length, 1, "only the range");
  assert.match(m.posts[0], /cannot be called clear/);
  assert.match(m.posts[1], /letters/);
  assert.match(m.posts[2], /no mask cello; the masks: violin/);
  assert.match(m.posts[3], /violin: no message smudge/);
  assert.match(m.posts[4], /say which mask/);
  assert.match(m.posts[5], /violin <verb>/);
  assert.equal(m.posts.length, 6);
  m.send("violin", "log", 1);
  assert.match(m.posts[6], /log: the range must be above 0/);
});

test("nothing is sent while the patch restores the box", () => {
  const m = load("bachmcp.mask.1d.js", { args: ["d"], width: W, height: H });
  m.send("length", 20000);
  m.send("d", "about", "a", "swell");
  assert.equal(m.out.length, 0);
  m.wait(100);
  m.send("bang");
  assert.equal(last(m).d.span_ms, 20000);
});

test("the mouse paints the lane under it only: adds by strength, builds up; one dictionary when let go", () => {
  const m = open(["violin", "cello"]);
  m.ctx.onclick(x(m, 15000, 1), y(m, 1), 1, 0, 0, 0, 0, 0);
  assert.equal(m.out.length, 0);
  m.ctx.ondrag(x(m, 15000, 1), y(m, 1), 0);
  assert.ok(Math.abs(w(m, 15000, 1) - 0.1) < 1e-9);
  assert.equal(w(m, 15000, 0), 0, "the other lane untouched");
  assert.equal(m.out.length, 1);
  stroke(m, [15000], {}, 1);
  assert.ok(Math.abs(w(m, 15000, 1) - 0.19) < 1e-9, "layers: 1 - 0.9²");
  stroke(m, [5000, 25000, 5000, 25000], {}, 1);
  assert.ok(w(m, 15000, 1) > 0.3);
  const gap = lane(m, 0).y + lane(m, 0).h + 1;
  m.ctx.onclick(x(m, 15000), gap, 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(x(m, 15000), gap, 0);
  assert.equal(m.out.length, 3, "a click between lanes paints nothing");
});

test("option subtracts, shift blurs", () => {
  const m = open();
  m.send("fill", 0.5);
  stroke(m, [15000], { alt: true });
  assert.ok(Math.abs(w(m, 15000) - 0.45) < 1e-9);
  m.send("fill", 0);
  m.send("gradient", 1, 1, 14000, 16000);
  const edge = boxOf(m).masks[0].cells.indexOf(0, 300);
  stroke(m, [15500, 16500], { shift: true });
  assert.ok(boxOf(m).masks[0].cells[edge] > 0, "the edge softened");
});

test("the wheel: size; shift sharpens up, softens down; cmd strength; small deltas; keys over the box", () => {
  const m = open();
  const k = boxOf(m), r0 = k.radius, h0 = k.hardness;
  m.ctx.onwheel(100, 30, 0, 1, 0, 0, 0, 0, 0);
  assert.ok(k.radius > r0);
  m.ctx.onwheel(100, 30, 0, 1, 0, 1, 0, 0, 0);
  assert.ok(Math.abs(k.hardness - (h0 + 0.05)) < 1e-9);
  m.ctx.onwheel(100, 30, 0, -1, 0, 1, 0, 0, 0);
  m.ctx.onwheel(100, 30, 0, -1, 0, 1, 0, 0, 0);
  assert.ok(Math.abs(k.hardness - (h0 - 0.05)) < 1e-9);
  m.ctx.onwheel(100, 30, 0, 1, 1, 0, 0, 0, 0);
  assert.ok(Math.abs(k.strength - 0.11) < 1e-9);
  assert.equal(m.ctx.strength, k.strength, "the attribute follows");
  const r2 = k.radius;
  for (let i = 0; i < 10; i++) m.ctx.onwheel(100, 30, 0, -0.1, 0, 0, 0, 0, 0);
  assert.ok(Math.abs(k.radius - r2 / 1.15) < 1e-6, "a trackpad's tenths down");
  m.ctx.onwheel(100, 30, -1, 0, 0, 0, 0, 0, 0);
  assert.ok(k.radius < r2 / 1.15, "on the other axis too");
  const r1 = k.radius;
  m.ctx.onidleout();
  m.send("keypress", 93);
  assert.equal(k.radius, r1, "keys only while the pointer is over it");
  m.ctx.onidle(100, 30);
  m.send("keypress", 93);
  assert.ok(k.radius > r1);
  assert.equal(m.out.length, 0, "the brush is not a mask");
});

test("messages: invert, gradient over a part, feather, noise by seed", () => {
  const m = open(["d"]);
  m.send("gradient", 0, 1, 10000, 20000);
  let v = last(m).d.values;
  assert.deepEqual([v[0], v[200], v[300], v[400], v[600]], [0, 0, 0.5, 1, 0]);
  m.send("invert");
  assert.equal(last(m).d.values[0], 1);
  m.send("fill", 0);
  m.send("gradient", 1, 1, 14000, 16000);
  m.send("feather", 20);
  v = last(m).d.values;
  assert.ok(v[260] > 0 && v[300] < 1);
  m.send("fill", 0.5);
  m.send("noise", 0.2, 7);
  const a = last(m).d.values;
  assert.ok(a.every((u) => u >= 0.3 && u <= 0.7) && new Set(a).size > 100);
  m.send("fill", 0.5);
  m.send("d", "noise", 0.2, 7);
  assert.deepEqual(last(m).d.values, a);
});

test("length keeps the times; resolution resamples; every mask", () => {
  const m = open(["a", "b"]);
  m.send("gradient", 0, 1);
  m.send("length", 60000);
  let d = last(m);
  assert.equal(d.a.values.length, 1201);
  assert.equal(d.b.values.length, 1201);
  assert.ok(Math.abs(d.a.values[300] - 0.5) < 0.01 && d.a.values[900] === 0);
  m.send("length", 30000);
  m.send("resolution", 100);
  d = last(m);
  assert.deepEqual([d.b.step_ms, d.b.values.length], [100, 301]);
  m.send("resolution", 0.5);
  assert.match(m.posts.pop(), /at least 1 ms/);
});

test("it draws: a lane per mask with its name in contrast; grid and times off until asked", () => {
  const m = open(["violin", "cello"]);
  m.send("cello", "fill", 1);
  m.ctx.onidle(x(m, 15000), y(m, 0));
  m.ctx.paint();
  const calls = m.ctx.mgraphics.calls;
  const shown = () => calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.deepEqual([...new Set(shown())], ["violin", "cello"]);
  const inkBefore = (name) => { const k = calls.map((c) => c[0] === "show_text" && c[1] === name).lastIndexOf(true);
    return calls.slice(0, k).filter((c) => c[0] === "set_source_rgba").pop().slice(1, 4); };
  assert.deepEqual(inkBefore("violin"), [1, 1, 1], "light on the empty lane");
  assert.deepEqual(inkBefore("cello"), [0, 0, 0], "dark on the painted one");
  assert.ok(calls.some((c) => c[0] === "arc"), "the brush");
  m.send("show_grid", 1);
  m.ctx.size = undefined;
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  assert.equal(calls.filter((c) => c[0] === "rectangle" && c[3] === 1).length, 29 * 2, "lines in both lanes");
  const times = shown().filter((t) => / s$/.test(t));
  assert.ok(times.length > 0, "times, on the last lane");
});

test("saved with the patch and restored, sending nothing; a one-mask save comes back too", () => {
  const m = open(["violin", "cello"]);
  m.send("violin", "about", "the violin's part");
  m.send("cello", "gradient", 0.1, 0.9, 0, 5000);
  m.ctx.save();
  const [verb, ...parts] = m.embedded[0];
  assert.equal(verb, "restore");
  const n = load("bachmcp.mask.1d.js", { args: [], width: W, height: H });
  n.send("restore", ...parts);
  n.wait(100);
  assert.equal(n.out.length, 0);
  assert.equal(JSON.stringify(n.ctx.masks.snapshot()), JSON.stringify(m.ctx.masks.snapshot()));
  const old = load("bachmcp.mask.1d.js", { args: ["x"], width: W, height: H });
  old.send("restore", JSON.stringify({ name: "density", length: 30000, resolution: 50, cells: [500, 601] }));
  assert.deepEqual(old.ctx.masks.masks.map((s) => [s.name, s.cells[0]]), [["density", 0.5]]);
});

test("shift: + later, - earlier, wrap by default, cut and hold; less than a cell: offset, never averaged", () => {
  const m = open(["d"]);
  const k = () => boxOf(m).masks[0];
  m.send("clear");
  k().cells[10] = 1;                       // 500 ms
  m.send("shift", 1000);
  let d = last(m).d, v = d.values;
  assert.deepEqual([v[10], v[30], d.offset_ms], [0, 1, undefined], "+ to the right, whole cells: no offset");
  m.send("shift", -1000);
  assert.equal(last(m).d.values[10], 1, "- to the left: back again");
  m.send("shift", -1000);                  // 500 ms - 1000 ms: wraps to the end
  assert.equal(last(m).d.values[591], 1, "wrapped round: 601 cells, 10 - 20 is 591");
  m.send("shift", 1000);                   // back at 10
  m.send("shift", 20);                     // less than a cell: the cells sit 20 ms later, as sharp
  d = last(m).d;
  assert.deepEqual([d.values[10], d.values.filter((u) => u !== 0).length, d.offset_ms, d.ends], [1, 1, 20, "wrap"]);
  m.send("shift", 20);
  m.send("shift", 20);                     // 60 ms: one cell and 10 ms
  d = last(m).d;
  assert.deepEqual([d.values[11], d.offset_ms], [1, 10]);
  m.send("shift", -10);
  d = last(m).d;
  assert.deepEqual([d.values[11], d.offset_ms], [1, undefined], "back on the grid");
  m.send("shift", -15);                    // earlier by less than a cell: one cell back, 35 ms later
  d = last(m).d;
  assert.deepEqual([d.values[10], d.offset_ms], [1, 35]);
  m.send("shift", 15);
  m.send("clear");
  k().cells[10] = 1;
  m.send("shift", -1000, "cut");
  assert.ok(last(m).d.values.every((u) => u === 0), "cut: gone off the start");
  m.send("fill", 0);
  k().cells[0] = 1;
  m.send("shift", 100, "hold");
  v = last(m).d.values;
  assert.deepEqual([v[0], v[1], v[2], v[3], v[600]], [1, 1, 1, 0, 0], "hold: the start cell comes in, nothing wraps");
  m.send("fill", 1);
  m.send("d", "shift", 37.5, "cut");
  d = last(m).d;
  assert.deepEqual([d.values[0], d.offset_ms, d.ends], [1, 37.5, "cut"], "the cells untouched, 0 before the first");
  m.send("shift", 10, "loop");
  assert.ok(m.posts.some((p) => /shift: loop\?/.test(p)));
});

test("resolution 300, shift 100: every cell 100 ms later; saved and restored", () => {
  const m = open(["d"]);
  m.send("resolution", 300);
  m.send("clear");
  boxOf(m).masks[0].cells[10] = 1;         // 3000 ms
  m.send("shift", 100);
  const d = last(m).d;
  assert.deepEqual([d.step_ms, d.values[10], d.offset_ms], [300, 1, 100]);
  assert.equal(boxOf(m).masks[0].frac, 1 / 3, "drawn a third of a cell later");
  const again = open(["d"]);
  again.send("restore", JSON.stringify(boxOf(m).snapshot()));
  assert.deepEqual([again.ctx.masks.masks[0].offset, again.ctx.masks.masks[0].frac], [100, 1 / 3]);
  m.send("resolution", 50);                // 100 ms is two cells of 50: the cells move, no offset
  assert.equal(last(m).d.offset_ms, undefined);
});
