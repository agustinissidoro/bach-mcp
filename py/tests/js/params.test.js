// The parameter panel (v8ui: GUI_parameters/bachmcp.gui.params.*.js), run on a stand-in for Max.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { load, legacyRequire, JS_DIR } = require("./maxmock.js");

const SPEC = {
  title: "walkers",
  path: "/tmp/walkers.js",
  params: [
    { name: "times", type: "slider", range: [1, 64], step: 1, value: 16, default: 16 },
    { name: "amount", type: "slider", range: [0, 1], step: 0, value: 0.5, default: 0.5, unit: "x" },
    { name: "register", type: "range", range: [3600, 9600], step: 1, value: [4800, 8400], default: [4800, 8400], unit: "mc" },
    { name: "legato", type: "toggle", value: false, default: false },
    { name: "mode", type: "menu", options: ["up", "down", "both"], value: "up", default: "up" },
    { name: "many", type: "menu", options: ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"], value: "a", default: "a" },
    { name: "seed", type: "seed", range: [0, 9999], step: 1, value: 1, default: 1 },
    { name: "shape", type: "curve", range: [0, 1], step: 0, value: [[0, 0], [1, 1]], default: [[0, 0], [1, 1]] },
    { name: "durs", type: "list", range: [0, 1000], step: 1, value: [100, 200, 300, 400], default: [100, 200, 300, 400] },
  ],
};

// The parts keep to `exports` (no `module`), so they also load as the legacy engine would.
function loadPanel(options) {
  return load("bachmcp.gui.params.v8ui.js", Object.assign({ legacy: true }, options));
}

function panelWith(spec = SPEC) {
  const m = loadPanel({ width: 320, height: 100 });
  m.ctx.panel.viewMax = 100000;   // these tests reach every row: the window is as tall as the content
  m.send("spec", JSON.stringify(spec));
  return m;
}

function row(m, name) {
  return m.ctx.panel.rows.find((r) => r.item.name === name);
}

// A point inside a control: fx, fy as fractions of its width and height.
function at(m, name, fx, fy = 0.5) {
  const c = row(m, name).control;
  return [c.x + fx * c.w, c.y + fy * c.h];
}

function click(m, name, fx, fy, mods = {}) {
  const [x, y] = at(m, name, fx, fy);
  m.ctx.onclick(x, y, 1, 0, mods.shift ? 1 : 0, 0, 0, 0);
}

function drag(m, name, fx, fy, mods = {}) {
  const [x, y] = at(m, name, fx, fy);
  m.ctx.ondrag(x, y, 1, 0, mods.shift ? 1 : 0, 0, 0, 0);
}

function release(m) {
  m.ctx.ondrag(0, 0, 0, 0, 0, 0, 0, 0);
}

// What the panel sent, without the "param" in front of a parameter (checked here: a bare name fails).
function sent(m) {
  const names = new Set(m.ctx.panel.items.map((it) => it.name));
  const out = m.out.map((o) => {
    assert.ok(!names.has(o[1]), `"${o[1]}" was sent without "param"`);
    return o[1] === "param" ? o.slice(2) : o.slice(1);
  });
  m.out.length = 0;
  return out;
}

test("the panel builds itself, resizes to fit and draws every element", () => {
  const m = panelWith();
  assert.equal(m.ctx.panel.items.length, 9);
  const rect = m.ctx.box.rect;
  assert.ok(rect[3] - rect[1] > 250, "taller than the default box");
  m.ctx.mgraphics.size = [320, rect[3] - rect[1]];
  m.ctx.paint();
  const texts = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  for (const name of ["walkers", "times", "register", "16", "4800–8400 mc", "0.5 x", "off", "both", "2 points"]) {
    assert.ok(texts.includes(name), `draws ${name}`);
  }
  assert.ok(texts.includes("a"), "the long menu is a stepper showing its value");
  assert.equal(sent(m).length, 0, "building the panel sends nothing");
});

test("rows do not overlap and controls stay inside the panel", () => {
  const m = panelWith();
  const rows = m.ctx.panel.rows;
  for (let i = 1; i < rows.length; i++) assert.ok(rows[i].y >= rows[i - 1].y + rows[i - 1].h);
  for (const r of rows) assert.ok(r.control.x >= 0 && r.control.x + r.control.w <= 320, r.item.name);
});

test("an empty panel: No algorithm loaded., under the set_name name if there is one", () => {
  const m = loadPanel({ width: 200, height: 60 });
  const texts = () => {
    m.ctx.mgraphics.calls.length = 0;
    m.ctx.paint();
    return m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  };
  assert.deepEqual(texts(), ["No algorithm loaded.", "auto dump"]);
  m.send("set_name", "t1");
  assert.deepEqual(texts(), ["t1", "No algorithm loaded.", "auto dump"]);
  m.send("set_name");
  assert.deepEqual(texts(), ["No algorithm loaded.", "auto dump"], "auto dump is always there");
  const named = loadPanel({ width: 200, height: 60, args: ["t2"] });
  named.ctx.paint();
  assert.deepEqual(named.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]),
                   ["t2", "No algorithm loaded.", "auto dump"], "the box's first argument is the name");
});

test("slider: click jumps, drag follows, shift drag is fine, double-click resets", () => {
  const m = panelWith();
  click(m, "times", 1);
  assert.deepEqual(sent(m), [["times", 64]]);
  drag(m, "times", 0);
  assert.deepEqual(sent(m), [["times", 1]]);
  drag(m, "times", 0);
  assert.deepEqual(sent(m), [], "no change, nothing sent");
  release(m);
  click(m, "amount", 0.5);
  drag(m, "amount", 1, 0.5, { shift: true });
  const fine = sent(m).pop();
  assert.ok(fine[1] > 0.5 && fine[1] < 0.6, `fine drag moved ${fine[1]}`);
  release(m);
  const [x, y] = at(m, "times", 0.3);
  m.ctx.ondblclick(x, y);
  assert.deepEqual(sent(m), [["times", 16]]);
});

test("range: each end, and the middle moves both", () => {
  const m = panelWith();
  click(m, "register", 0);
  assert.deepEqual(sent(m), [["register", 3600, 8400]]);
  release(m);
  click(m, "register", 1);
  assert.deepEqual(sent(m), [["register", 3600, 9600]]);
  release(m);
  m.send("set", "register", 6000, 7000); // 0.4 to 0.567 of the track
  click(m, "register", 0.48);
  drag(m, "register", 0.58);
  const [[, lo, hi]] = sent(m).slice(-1);
  assert.equal(hi - lo, 1000, "the span is kept");
  assert.ok(lo > 6000);
});

test("a synth or an fx menu sends the index of its option: gen~ takes numbers only", () => {
  const m = panelWith(GEN_SPEC);
  click(m, "shape", 0.9);
  assert.deepEqual(sent(m), [["shape", 1]]);
  assert.equal(m.ctx.panel.find("shape").value, "saw", "it still shows the word");
  click(m, "drive", 0.05);
  assert.deepEqual(sent(m), [["drive", 1]]);
});

test("a new version of a synth or an fx sends the kept values plain, not sync: gen~ has no sync", () => {
  const m = panelWith(GEN_SPEC);
  m.send("set", "wet", 0.8);
  m.send("set", "shape", "saw");
  m.send("spec", JSON.stringify(GEN_SPEC));
  const out = sent(m);
  assert.ok(out.every((msg) => msg[0] !== "sync"), JSON.stringify(out));
  assert.deepEqual(out.find((msg) => msg[0] === "wet"), ["wet", 0.8]);
  assert.deepEqual(out.find((msg) => msg[0] === "shape"), ["shape", 1], "a menu as its index");
});

test("toggle, menu segments and menu stepper", () => {
  const m = panelWith();
  click(m, "legato", 0.05);
  assert.deepEqual(sent(m), [["legato", 1]]);
  click(m, "mode", 0.9);
  assert.deepEqual(sent(m), [["mode", "both"]]);
  click(m, "many", 0.9);
  assert.deepEqual(sent(m), [["many", "b"]]);
  click(m, "many", 0.1);
  click(m, "many", 0.1);
  assert.deepEqual(sent(m), [["many", "a"], ["many", "j"]]);
});

test("seed: the square draws a new seed, dragging changes it", () => {
  const m = panelWith();
  click(m, "seed", 0.99);
  const [[name, value]] = sent(m);
  assert.equal(name, "seed");
  assert.notEqual(value, 1);
  release(m);
  m.send("set", "seed", 10);
  click(m, "seed", 0.2);
  drag(m, "seed", 0.4);
  assert.ok(sent(m).pop()[1] > 10);
});

test("curve: click adds a point, drag moves it, shift-click removes it; the ends stay at 0 and 1", () => {
  const m = panelWith();
  click(m, "shape", 0.5, 0.2);
  const added = sent(m).pop();
  assert.equal(added.length, 1 + 6);
  assert.equal(added[3], 0.5);
  assert.ok(Math.abs(added[4] - 0.8) < 0.02);
  drag(m, "shape", 0.6, 0.5);
  const moved = sent(m).pop();
  assert.ok(Math.abs(moved[3] - 0.6) < 0.02 && Math.abs(moved[4] - 0.5) < 0.02);
  release(m);
  click(m, "shape", 0, 1);
  drag(m, "shape", 0.3, 0);
  const end = sent(m).pop();
  assert.deepEqual([end[1], end[2]], [0, 1], "the first point keeps x = 0");
  release(m);
  click(m, "shape", 0.6, 0.5, { shift: true });
  assert.equal(sent(m).pop().length, 1 + 4);
});

test("list: drawing across the bars sets each of them", () => {
  const m = panelWith();
  click(m, "durs", 0.05, 0);
  drag(m, "durs", 0.95, 0);
  const all = sent(m);
  assert.deepEqual(all[all.length - 1], ["durs", 1000, 1000, 1000, 1000]);
});

test("a new spec keeps the values of parameters with the same name and type, and sends them", () => {
  const m = panelWith();
  m.send("set", "times", 40);
  m.send("set", "mode", "down");
  const next = JSON.parse(JSON.stringify(SPEC));
  next.params[0].range = [1, 32];
  next.params[4].type = "slider";
  next.params[4].range = [0, 1];
  next.params[4].value = 0;
  m.send("spec", JSON.stringify(next));
  assert.deepEqual(sent(m), [["sync", "param", "times", 40]], "kept as it is, outside the new range too; mode changed type, so not kept; sync: it runs nothing");
});

test("status line, reset and bang", () => {
  const m = panelWith();
  m.send("status", "error", "something", "broke", "(line", "3)");
  assert.deepEqual(JSON.parse(JSON.stringify(m.ctx.panel.state)), { kind: "error", text: "something broke (line 3)" });
  m.send("set", "times", 3);
  m.send("reset");
  assert.deepEqual(sent(m), [["times", 16]]);
  m.send("bang");
  assert.equal(sent(m).length, 9);
});

test("saved with the patch: restore rebuilds the panel and sends nothing", () => {
  const m = panelWith();
  m.send("set", "times", 33);
  m.ctx.save();
  const [[selector, text]] = m.embedded;
  assert.equal(selector, "restore");
  const fresh = loadPanel({ width: 320, height: 100 });
  fresh.send("restore", text);
  assert.equal(fresh.ctx.panel.find("times").value, 33);
  fresh.flush();
  assert.deepEqual(sent(fresh), [], "no load on restore");
  // the runner answers with its spec at the declared values; the panel sends back what it kept
  fresh.send("spec", JSON.stringify(SPEC));
  assert.deepEqual(sent(fresh), [["sync", "param", "times", 33]]);
});

test("the panel is not a pattr client: presets are the runner's", () => {
  const m = panelWith();
  assert.equal(typeof m.ctx.getvalueof, "undefined");
  assert.equal(typeof m.ctx.setvalueof, "undefined");
});

// The parts (not the v8ui scripts: those that draw a box, mgraphics.init()) stay ECMAScript 5.
const GUI_DIR = path.join(JS_DIR, "GUI_parameters");
const isBox = (f) => /mgraphics\.init\(\)/.test(fs.readFileSync(path.join(GUI_DIR, f), "utf8"));
for (const file of fs.readdirSync(GUI_DIR).filter((f) => f.endsWith(".js") && !isBox(f))) {
  test(`${file} is ECMAScript 5`, () => {
    const code = fs.readFileSync(path.join(GUI_DIR, file), "utf8")
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/\/\/.*$/gm, "")
      .replace(/"(?:[^"\\]|\\.)*"/g, '""');
    for (const pattern of [/\blet\s/, /\bconst\s/, /=>/, /`/, /\bclass\s/, /\.\.\./, /\bof\s/]) {
      assert.doesNotMatch(code, pattern, `${file} uses ${pattern}`);
    }
  });
}

test("the panel loads through jsui's require (exports only, no module), and loads its parts", () => {
  assert.equal(typeof legacyRequire("bachmcp.gui.params.panel.js").Panel, "function");
  assert.equal(typeof legacyRequire("bachmcp.gui.params.elements.js").makeElement, "function");
});

test("without the element library the panel says so once and keeps working", () => {
  const broken = loadPanel({ width: 200, height: 60 });
  broken.ctx.panel = null; // what the script holds when require fails
  broken.ctx.paint();
  broken.send("spec", JSON.stringify(SPEC));
  broken.ctx.save();
  broken.ctx.onclick(10, 10, 1, 0, 0, 0, 0, 0);
  const texts = broken.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(texts.some((t) => t.includes("bachmcp.gui.params.panel.js not found")));
  assert.deepEqual(broken.out, []);
});

test("the panel uses no ES2015 built-ins", () => {
  // Every part runs in a context without them, as jsui's legacy engine would.
  const WITHOUT = `
    delete Object.assign; delete Object.entries; delete Object.values; delete Object.fromEntries;
    delete Array.from; delete Array.of; delete Array.prototype.find; delete Array.prototype.findIndex;
    delete Array.prototype.includes; delete Array.prototype.fill; delete Array.prototype.flat;
    delete Number.isInteger; delete Number.isFinite; delete Number.isNaN; delete Number.EPSILON;
    delete String.prototype.includes; delete String.prototype.startsWith; delete String.prototype.endsWith;
    delete String.prototype.repeat; delete String.prototype.padStart;
    delete Math.sign; delete Math.trunc; delete Math.log10; delete Math.hypot;
    delete globalThis.Map; delete globalThis.Set; delete globalThis.Symbol; delete globalThis.Promise;
  `;
  function strictRequire(name) {
    const ctx = { exports: {}, require: strictRequire };
    vm.createContext(ctx);
    vm.runInContext(WITHOUT, ctx);
    vm.runInContext(fs.readFileSync(path.join(GUI_DIR, path.basename(name)), "utf8"), ctx);
    return ctx.exports;
  }
  const gui = strictRequire("bachmcp.gui.params.panel.js");
  const panel = new gui.Panel();
  panel.setSpec(JSON.parse(JSON.stringify(SPEC)));
  const g = load("bachmcp.gui.params.v8ui.js").ctx.mgraphics;
  panel.paint(g, 320, panel.layout(320));
  const r = panel.rows;
  for (const row of r) {
    const c = row.control;
    panel.mouseDown(c.x + c.w * 0.7, c.y + c.h * 0.3, {});
    panel.mouseDrag(c.x + c.w * 0.2, c.y + c.h * 0.8, {});
    panel.mouseUp();
    panel.doubleClick(c.x + 1, c.y + 1);
  }
  panel.restore(panel.snapshot());
});

test("a transformer's panel has its source row and a capture button", () => {
  const m = panelWith(Object.assign({}, SPEC, { type: "transformer" }));
  m.ctx.paint();
  const texts = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(texts.includes("capture"));
  assert.ok(texts.includes("SOURCE"), "the source row, without its notes (for now)");
  const b = m.ctx.panel.captureRect(320);
  m.ctx.onclick(b.x + 5, b.y + 5, 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m), [["capture"]]);
  assert.ok(!texts.includes("write") && !texts.includes("repeat") && !texts.includes("OUTPUT"), "no output row");
  m.send("source", 12, "inlet");  // an old runner's message: taken, shown nowhere
  const generator = panelWith();
  generator.ctx.paint();
  assert.ok(!generator.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && c[1] === "capture"));
});

const KINDS = {
  title: "kinds",
  params: [
    { name: "target", type: "slider", kind: "pitch", grid: 100, unit: "mc", range: [0, 12700], step: 1, value: 6400, default: 6400 },
    { name: "step", type: "slider", kind: "interval", grid: 100, unit: "mc", range: [-1200, 1200], step: 1, value: 400, default: 400 },
    { name: "register", type: "range", kind: "pitch", grid: 100, unit: "mc", range: [0, 12700], step: 1, value: [4800, 8400], default: [4800, 8400] },
    { name: "gap", type: "slider", kind: "time", grid: 20, unit: "ms", range: [50, 2000], step: 1, value: 300, default: 300 },
  ],
};

function texts(m) {
  const rect = m.ctx.box.rect;
  m.ctx.mgraphics.size = [rect[2] - rect[0], rect[3] - rect[1]];  // Max resizes the drawing with the box
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  return m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
}

function clickValue(m, name) {
  const v = row(m, name).value;
  m.ctx.onclick(v.x + v.w / 2, v.y + v.h / 2, 1, 0, 0, 0, 0, 0);
  release(m);
}

test("a pitch shows as a name; clicking its value text switches to midicents, MIDI and back, sending nothing", () => {
  const m = panelWith(KINDS);
  let t = texts(m);
  for (const shown of ["E5", "+400 mc", "C4–C7", "300 ms"]) assert.ok(t.includes(shown), `draws ${shown}`);
  clickValue(m, "target");
  assert.ok(texts(m).includes("6400 mc"));
  clickValue(m, "target");
  assert.ok(texts(m).includes("64 midi"));
  clickValue(m, "target");
  assert.ok(texts(m).includes("E5"));
  clickValue(m, "step");
  assert.ok(texts(m).includes("+4 st"));
  clickValue(m, "gap");
  assert.ok(texts(m).includes("300 ms"), "a time has one way to be shown");
  assert.deepEqual(sent(m), []);
});

test("free is free: a drag lands anywhere, alt snaps it to the card's grid; ½ snaps, alt lets it through", () => {
  const m = panelWith(KINDS);
  const alt = (name, fx) => {
    const [x, y] = at(m, name, fx);
    m.ctx.onclick(x, y, 1, 0, 0, 0, 1, 0);
    const [[, v]] = sent(m);
    release(m);
    return v;
  };
  // pitches start free
  click(m, "target", 0.5513);  // about 7001 cents
  const [[, free]] = sent(m);
  assert.notEqual(free % 100, 0, `a free drag is free: ${free}`);
  release(m);
  assert.equal(alt("target", 0.5513) % 100, 0, "alt snaps it to semitones");
  click(m, "register", 0.0137);
  assert.notEqual(sent(m)[0][1] % 100, 0, "a free range too");
  release(m);
  // ½: snapped; alt lets it through
  m.send("snap", 0);
  click(m, "target", 0.6013);  // about 7637 cents
  assert.deepEqual(sent(m), [["target", 7600]]);
  release(m);
  assert.notEqual(alt("target", 0.5037) % 100, 0, "alt drag is free");
  // a time card starts free: no grid either
  const gap = m.ctx.panel.rows.find((r) => r.item.name === "gap");
  assert.equal(m.ctx.panel.snapState(gap.item)[1], "free");
  click(m, "gap", 0.3011);
  assert.notEqual(sent(m)[0][1] % 10, 0, "a free time is free");
  release(m);
  click(m, "gap", 0);
  assert.deepEqual(sent(m), [["gap", 50]], "the ends of the range stay reachable");
});

test("the display is saved with the patch, and kept when the code is reloaded", () => {
  const m = panelWith(KINDS);
  clickValue(m, "target");
  m.send("spec", JSON.stringify(KINDS));
  assert.equal(m.ctx.panel.find("target").display, "mc", "a new spec keeps the display");
  const snapshot = m.ctx.panel.snapshot();
  const n = loadPanel({ width: 320, height: 100 });
  n.ctx.panel.restore(snapshot);
  assert.equal(n.ctx.panel.find("target").display, "mc");
});

test("a transformer's source mode: click to switch, sent to the runner, kept with the patch", () => {
  const spec = Object.assign({}, SPEC, { type: "transformer" });
  const m = panelWith(spec);
  const r = m.ctx.panel.modeRect(m.ctx.panel.width);
  assert.ok(texts(m).includes("non-destructive"), "the label says the mode: non-destructive by default");
  m.ctx.onclick(r.x + 2, r.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["source_mode", 0]]);
  assert.ok(texts(m).includes("destructive") && !texts(m).includes("non-destructive"), "then destructive");
  m.send("spec", JSON.stringify(spec));
  assert.deepEqual(sent(m).filter((x) => x[1] === "source_mode"), [["sync", "source_mode", 0]], "a reload tells the runner");
  m.send("source_mode", 1);
  assert.equal(m.ctx.panel.sourceMode, "nondestructive");
  assert.deepEqual(sent(m), [], "the runner's echo is not sent back");
  m.ctx.onclick(r.x + 2, r.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  const n = loadPanel({ width: 320, height: 100 });
  n.ctx.panel.restore(m.ctx.panel.snapshot());
  assert.equal(n.ctx.panel.sourceMode, "destructive");
});

test("reset (a message: no button), and hovering a card redraws only when it changes", () => {
  const m = panelWith();
  click(m, "times", 1);
  release(m);
  sent(m);
  assert.equal(m.ctx.panel.resetRect(320), null, "no reset button");
  m.send("reset");
  assert.deepEqual(sent(m), [["times", 16]]);
  const before = m.ctx.mgraphics.redraws;
  const [x, y] = at(m, "amount", 0.5);
  m.ctx.onidle(x, y);
  m.ctx.onidle(x, y);
  assert.equal(m.ctx.mgraphics.redraws, before + 1);
  m.ctx.onidleout();
  assert.equal(m.ctx.mgraphics.redraws, before + 2);
});

const M_TITLE = 30;

test("auto dump sits in the title row, on by default, toggles auto_dump 0|1 and follows the runner's echo", () => {
  const m = panelWith(KINDS);
  const panel = m.ctx.panel;
  const p = panel.ui(panel.width);
  assert.ok(p.autoDump.y < M_TITLE && p.bypass.x + p.bypass.w <= p.autoDump.x, "on top, right of bypass");
  assert.equal(panel.autoDump, true);
  m.ctx.onclick(p.autoDump.x + 2, p.autoDump.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["auto_dump", 0]]);
  m.ctx.onclick(p.autoDump.x + 2, p.autoDump.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["auto_dump", 1]]);
  m.send("auto_dump", 0);
  assert.equal(panel.autoDump, false, "the runner's echo");
  m.ctx.save();
  const fresh = loadPanel({ width: 320, height: 100 });
  fresh.send("restore", m.embedded[m.embedded.length - 1][1]);
  assert.equal(fresh.ctx.panel.autoDump, false, "kept with the patch");
  assert.equal(JSON.stringify(fresh.ctx.panel.setSpec(KINDS).filter((x) => x[0] === "auto_dump")), JSON.stringify([["auto_dump", 0]]), "told to the runner on a load");
  const empty = loadPanel({ width: 320, height: 100 });
  assert.ok(empty.ctx.panel.ui(320).autoDump, "also with no algorithm");
});

test("the source buttons are never cut, a selector's on two rows when one does not hold them", () => {
  for (const type of ["transformer", "selector"]) {
    for (const width of [220, 300, 600]) {
      const m = loadPanel({ width, height: 100 });
      m.send("spec", JSON.stringify(Object.assign({}, SPEC, { type })));
      for (const mode of [1, 0]) {
        m.send("source_mode", mode);
        m.ctx.mgraphics.calls.length = 0;
        m.ctx.paint();
        const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
        for (const t of [mode ? "non-destructive" : "destructive", "capture", "process sel."]) assert.ok(shown.includes(t), `${type} ${width}: ${t}`);
      }
      const p = m.ctx.panel.ui(width);
      for (const r of [p.capture, p.mode, p.within, p.only].filter(Boolean)) assert.ok(r.x >= 0 && r.x + r.w <= width + 0.5);
    }
  }
});

test("bypass sits in the title row; a pitch card's toggle cycles ½ | ¼ | free, sets its grid and is sent as snap", () => {
  const m = panelWith(KINDS);
  const panel = m.ctx.panel;
  const p = panel.ui(panel.width);
  assert.ok(p.bypass.y < M_TITLE, "bypass on top");
  m.ctx.onclick(p.bypass.x + 2, p.bypass.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["bypass", 1]]);
  const row = panel.rows.find((r) => r.item.name === "target");
  assert.ok(row.snapToggle, "the toggle is on the pitch card");
  const t = row.snapToggle;
  m.ctx.onclick(t.x + 2, t.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["snap", 0]], "free -> ½");
  assert.equal(panel.find("target").grid, 100);
  m.ctx.onclick(t.x + 2, t.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["snap", 1]]);
  assert.equal(panel.find("target").grid, 50, "quarter tones");
  m.send("snap", 0);
  assert.equal(panel.find("target").grid, 100);
  assert.deepEqual(sent(m), [], "the echo is not sent back");
  click(m, "target", 0.5513);
  assert.equal(sent(m)[0][1] % 100, 0);
  release(m);
  const time = panel.rows.find((r) => r.item.kind === "time");
  if (time) {
    m.ctx.onclick(time.snapToggle.x + 2, time.snapToggle.y + 2, 1, 0, 0, 0, 0, 0);
    release(m);
    assert.deepEqual(sent(m), [], "a time toggle stays in the panel");
    assert.equal(time.item.grid, 100);
  }
});

test("the panel goes compact when its parameters do not fit the box: one line each", () => {
  const panel = loadPanel({ width: 320, height: 100 }).ctx.panel;
  panel.setSpec(KINDS);
  const full = panel.layout(320);
  assert.equal(panel.compact, false);
  const compact = panel.layout(320, full - 40);
  assert.equal(panel.compact, true);
  assert.ok(compact < full);
  const row = panel.rows[0];
  assert.equal(row.label.y, row.control.y, "name and control on one line");
});

test("process sel. toggles process_only_selection on a transformer's and a selector's source row", () => {
  for (const kind of ["transformer", "selector"]) {
    const m = panelWith(Object.assign({}, SPEC, { type: kind }));
    const r = m.ctx.panel.ui(m.ctx.panel.width).within;
    assert.ok(texts(m).includes("process sel."));
    m.ctx.onclick(r.x + 2, r.y + 2, 1, 0, 0, 0, 0, 0);
    release(m);
    assert.deepEqual(sent(m), [["process_only_selection", 1]]);
    m.send("process_only_selection", 0);
    assert.equal(m.ctx.panel.withinSelection, false);
    assert.deepEqual(sent(m), []);
  }
  const g = panelWith(SPEC);
  assert.equal(g.ctx.panel.ui(g.ctx.panel.width).within, null, "a generator has no source row");
});

test("the prompt's progress: prompt <stage> draws one icon in the title row", () => {
  const m = panelWith();
  const panel = m.ctx.panel;
  let now = 1000;
  panel.clock = () => now;
  const arcs = () => m.ctx.mgraphics.calls.filter((c) => c[0] === "arc" && c[2] < M_TITLE).length;
  const paint = () => { m.ctx.mgraphics.calls.length = 0; m.ctx.paint(); };

  paint();
  const idle = arcs();
  m.send("prompt", "thinking");
  assert.equal(panel.prompt.stage, "thinking");
  paint();
  assert.ok(arcs() > idle, "the icon is drawn in the title row");
  assert.ok(panel.promptMoving(), "and it moves");
  m.send("prompt", "calling", "get_chord");
  assert.deepEqual([panel.prompt.stage, panel.prompt.detail], ["calling", "get_chord"]);
  m.send("prompt", "done", 120, 3400);
  assert.ok(panel.promptShown());
  now += 5000;
  assert.ok(!panel.promptShown() && !panel.promptMoving(), "done fades out");
  m.send("prompt", "error", "the", "model", "is", "not", "ready");
  now += 60000;
  assert.ok(panel.promptShown() && !panel.promptMoving(), "an error stays, still");
  m.send("prompt", "idle");
  assert.ok(!panel.promptShown());
  for (const stage of ["received", "queued", "starting", "sent", "writing", "running", "stopped", "whatever"]) {
    m.send("prompt", stage);
    paint();
  }
});

test("the description comes with the spec, is drawn under the title and is kept with the patch", () => {
  const m = panelWith(Object.assign({}, SPEC, { description: "  Random walks,\n in a narrow range " }));
  const panel = m.ctx.panel;
  assert.equal(panel.description, "Random walks, in a narrow range");
  m.ctx.paint();
  assert.ok(m.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && String(c[1]).indexOf("Random walks") === 0));
  m.ctx.save();
  const fresh = loadPanel({ width: 320, height: 100 });
  fresh.send("restore", m.embedded[m.embedded.length - 1][1]);
  assert.equal(fresh.ctx.panel.description, "Random walks, in a narrow range");
  m.send("spec", JSON.stringify(SPEC));
  assert.equal(panel.description, "", "a file without one clears it");
});

test("a long description wraps on up to four lines, and the parameters move down to make room", () => {
  const long = "Random walks in a narrow range, each walker stepping by the interval it draws, " +
    "then folded back into the register; the times set how often a walker moves and how long it holds. " +
    "A last sentence that will not fit at all, whatever the panel does.";
  const m = panelWith(Object.assign({}, SPEC, { description: long }));
  const short = panelWith(Object.assign({}, SPEC, { description: "Random walks." }));
  const lines = m.ctx.panel.descriptionLines(320);
  assert.equal(lines.length, 4);
  assert.ok(m.ctx.panel.rows[0].y > short.ctx.panel.rows[0].y, "the parameters start lower");
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => String(c[1]));
  assert.ok(shown.some((t) => t.indexOf("Random walks") === 0), "the first line");
  assert.ok(shown.some((t) => /…$/.test(t)), "the last line cut");
});

test("a wider panel draws bigger, as far as its height holds it; height left over goes to lists and curves", () => {
  const panel = loadPanel({ width: 320, height: 100 }).ctx.panel;
  panel.setSpec(SPEC);
  const natural = panel.layout(300);
  assert.equal(panel.scale, 1);
  const small = panel.rows.find((r) => r.item.name === "amount").control;
  // twice as wide, height to spare: everything twice as big
  panel.layout(600, natural * 3);
  assert.equal(panel.scale, 2);
  const big = panel.rows.find((r) => r.item.name === "amount").control;
  assert.ok(big.h === small.h * 2 && big.w >= small.w * 2, "controls grow with the panel");
  // the rest grows less: the title row and its buttons a third as much
  assert.equal(panel.chrome, 1 + 0.33);
  assert.ok(Math.abs(panel.places.autoDump.h - 20 * 1.33) < 1e-9, "auto dump grows a third as much");
  assert.ok(panel.places.autoDump.w < 62 * 2, "in width too");
  // twice as wide, the same height: as big as the height holds (here, scale 1)
  panel.layout(600, natural);
  assert.equal(panel.scale, 1);
  // as wide, much taller: the list and the curve take the height, the slider does not
  panel.layout(300, natural + 200);
  assert.equal(panel.scale, 1);
  const list = panel.rows.find((r) => r.item.name === "durs").control;
  const curve = panel.rows.find((r) => r.item.name === "shape").control;
  assert.equal(panel.rows.find((r) => r.item.name === "amount").control.h, small.h);
  assert.ok(Math.abs(list.h - (58 + 100)) < 0.01 && Math.abs(curve.h - (76 + 100)) < 0.01, "the spare 200 px shared");
  // capped: a list at most M.tallGrow times its height
  panel.layout(300, natural + 5000);
  assert.ok(panel.rows.find((r) => r.item.name === "durs").control.h <= 58 * 4 + 0.01);
});

test("bigger controls are more precise: finer marks, free values to the pixel", () => {
  const base = legacyRequire("bachmcp.gui.params.base.js");
  // a semitone grid over 8 octaves: octave marks when narrow, semitones when wide enough
  assert.equal(base.tickStep(9600, 200, 100, 6, true), 1200);
  assert.equal(base.tickStep(9600, 700, 100, 6, true), 100);
  assert.equal(base.tickStep(100, 300, 1, 6, false), 2);
  assert.equal(base.tickStep(100, 600, 1, 6, false), 1);
  assert.equal(base.tickStep(1e6, 10, 1, 6, false), 0, "nothing when even the coarsest step does not fit");
  const panel = loadPanel({ width: 320, height: 100 }).ctx.panel;
  panel.setSpec(SPEC);
  const amount = panel.find("amount");
  amount.accept([0.123456]);
  panel.layout(300);
  const narrow = amount.text();
  panel.layout(300 * 20);  // far wider than scale 2: a pixel is worth a finer step
  assert.ok(amount.text().length >= narrow.length, `${amount.text()} vs ${narrow}`);
  assert.ok(amount.resolution < 0.001);
  // drawing at scale 2 works for every element
  const g = loadPanel({ width: 600, height: 2000 });
  g.send("spec", JSON.stringify(SPEC));
  g.ctx.paint();
});

// ── set_type: the base panel of a type, before any algorithm ───────────── //

test("set_type: the base panel of each type before any algorithm; kept by clear and with the patch", () => {
  const plain = loadPanel({ width: 320, height: 400 });
  assert.deepEqual(texts(plain).filter((t) => /algorithm|capture|generator|transformer/.test(t)), ["No algorithm loaded."],
    "no type: only the line");
  for (const [type, hasSource, dumpSel] of [["generator", false, false], ["transformer", true, false],
    ["selector", true, true]]) {
    const m = loadPanel({ width: 320, height: 400 });
    m.send("set_name", "a1");
    m.send("set_type", type);
    const p = m.ctx.panel;
    assert.equal(p.type, type);
    const shown = texts(m);
    assert.ok(shown.includes(type), `${type}: the type in the title row`);
    assert.ok(shown.includes("a1") && shown.includes("No algorithm loaded.") && shown.includes("bypass"), type);
    assert.equal(shown.includes("capture"), hasSource, `${type}: the source row`);
    assert.equal(shown.includes("dump sel."), dumpSel, type);
    m.send("clear");
    assert.equal(p.type, type, "clear keeps the type");
    m.ctx.save();
    const again = loadPanel({ width: 320, height: 400 });
    again.send("restore", m.embedded.pop()[1]);
    assert.equal(again.ctx.panel.type, type, "saved with the patch");
    assert.equal(again.ctx.panel.hasSource(), hasSource);
  }
});

test("set_type: a base panel's controls work before a load; a bad type is said once", () => {
  const m = loadPanel({ width: 320, height: 400 });
  m.send("set_type", "transformer");
  texts(m);
  const r = m.ctx.panel.captureRect(m.ctx.panel.width);
  m.ctx.onclick(r.x + 2, r.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["capture"]]);
  m.send("set_type", "sorter");
  assert.match(m.posts.join(""), /set_type is generator, transformer, selector, synth, fx or buffer, got sorter/);
  assert.equal(m.ctx.panel.type, "transformer");
  m.send("spec", JSON.stringify(Object.assign({}, SPEC, { type: "transformer" })));
  assert.ok(texts(m).includes("transformer"));
  assert.ok(!texts(m).includes("No algorithm loaded."));
});

test("a panel saved before the spec said type: its kind gives the type", () => {
  for (const [kind, type] of [["producer", "generator"], ["transformer", "transformer"], ["selector", "selector"]]) {
    const m = loadPanel({ width: 320, height: 400 });
    m.send("restore", JSON.stringify(Object.assign({}, SPEC, { kind })));
    assert.equal(m.ctx.panel.type, type, kind);
  }
});

test("spec_file builds the panel from a .json file (as send_gen writes for a synth or an fx)", () => {
  const folder = fs.mkdtempSync(path.join(require("os").tmpdir(), "bachmcp-spec "));  // a space in the path
  const file = path.join(folder, "jeje.json");
  fs.writeFileSync(file, JSON.stringify({
    description: "Une voix FM très brillante.", type: "synth",
    inlets: [{ index: 1, about: "pitch" }], outlets: [{ index: 1, about: "left" }],
    params: [
      { name: "ratio", type: "slider", kind: "", range: [0.5, 8], step: 0.01, value: 2, grid: 0.01, default: 2, send: 2 },
      { name: "shape", type: "menu", options: ["sine", "saw"], value: "saw", default: "saw", send: 1 },
      { name: "drive", type: "toggle", value: true, default: true, send: 1 },
    ],
    buffers: [],
  }));
  const m = loadPanel({ width: 320, height: 100 });
  m.send("spec_file", ...file.split(" "));  // as Max hands it over: split at the space
  assert.deepEqual(Array.from(m.ctx.panel.items, (it) => it.name), ["ratio", "shape", "drive"]);
  assert.equal(m.ctx.panel.title, "jeje");
  assert.equal(m.ctx.panel.path, file);
  assert.equal(m.ctx.panel.description, "Une voix FM très brillante.");
  assert.equal(m.posts.length, 0);

  m.send("spec_file", path.join(folder, "nobody.json"));
  assert.match(m.posts.pop(), /cannot open/);
  fs.writeFileSync(file, "{ not json");
  m.send("spec_file", file);
  assert.match(m.posts.pop(), /is not JSON/);
  assert.equal(m.ctx.panel.items.length, 3, "a file that cannot be read leaves the panel as it was");
  fs.rmSync(folder, { recursive: true });
});

test("spec_file builds the panel from a recipe's .json: params by name, as send_buffer_process writes them", () => {
  const folder = fs.mkdtempSync(path.join(require("os").tmpdir(), "bachmcp-recipe"));
  const file = path.join(folder, "crowd.json");
  fs.writeFileSync(file, JSON.stringify({
    description: "A crowd: several independent things at once.",
    params: {
      voices: { type: "slider", range: [1, 8], value: 5, step: 1, description: "How many separate things there are." },
      length_ms: { type: "slider", range: [3000, 40000], value: 14000, unit: "ms" },
      shape: { type: "menu", options: ["sine", "saw"], value: "saw" },
    },
    spread: { voices: [3, 7] }, prompt: "many separate things",
  }));
  // v8ui's require is the modern one (as the [v8] runner's, which loads paramspec in Max): module.exports works
  const m = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  m.send("spec_file", file);
  assert.equal(m.posts.length, 0, m.posts.join(""));
  assert.deepEqual(Array.from(m.ctx.panel.items, (it) => it.name), ["voices", "length_ms", "shape"]);
  assert.equal(m.ctx.panel.title, "crowd");
  assert.equal(m.ctx.panel.description, "A crowd: several independent things at once.");
  assert.deepEqual(m.ctx.panel.items[0].atoms(), [5]);                 // at its declared value
  assert.deepEqual(m.ctx.panel.items[2].atoms(), ["saw"]);

  fs.writeFileSync(file, JSON.stringify({ params: { bad: { type: "nonsense" } } }));
  m.send("spec_file", file);
  assert.match(m.posts.pop(), /spec_file .*crowd\.json: /);          // the normalizer's reason, said
  assert.equal(m.ctx.panel.items.length, 3, "a file that cannot be read leaves the panel as it was");
  fs.rmSync(folder, { recursive: true });
});

// ── synth and fx: knobs, mute ──────────────────────────────────────────── //

const GEN_SPEC = {
  title: "voice", type: "fx",
  params: [
    { name: "cutoff", type: "slider", range: [20, 20000], step: 0, value: 1000, default: 1000, unit: "Hz" },
    { name: "wet", type: "slider", range: [0, 1], step: 0.01, value: 0.5, default: 0.5 },
    { name: "pan", type: "slider", range: [-1, 1], step: 0.01, value: 0, default: 0 },
    { name: "shape", type: "menu", options: ["sine", "saw"], value: "sine", default: "sine" },
    { name: "drive", type: "toggle", value: false, default: false },
  ],
};

function knobDrag(m, name, dy, mods = {}) {
  const c = row(m, name).control;
  const x = c.x + c.w / 2, y = c.y + c.h / 2;
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(x, y - dy, 1, 0, mods.shift ? 1 : 0, 0, 0, 0);
  release(m);
}

test("an fx: sliders are knobs in a grid, no output or source rows, mute and bypass in the title row", () => {
  const m = panelWith(GEN_SPEC);
  const p = m.ctx.panel;
  assert.ok(p.find("cutoff").knob && p.find("wet").knob && !p.find("shape").knob);
  assert.equal(p.find("cutoff").type, "slider", "a knob is still a slider to the runner and to presets");
  const shown = texts(m);
  for (const t of ["mute", "bypass", "fx", "cutoff", "1000 Hz"]) assert.ok(shown.includes(t), t);
  for (const t of ["auto dump", "capture", "SOURCE"]) assert.ok(!shown.includes(t), t);
  const knobs = p.rows.filter((r) => r.card);
  assert.equal(knobs.length, 3);
  assert.equal(knobs[0].y, knobs[1].y, "side by side");
  const others = p.rows.filter((r) => !r.card);
  assert.ok(others.every((r) => r.y >= knobs[0].y + knobs[0].h), "toggles and menus after the knobs");
  for (const r of knobs) assert.ok(r.card.x >= 0 && r.card.x + r.card.w <= 320, r.item.name);
  const mr = p.ui(p.width).mute;
  m.ctx.onclick(mr.x + 2, mr.y + 2, 1, 0, 0, 0, 0, 0);
  release(m);
  assert.deepEqual(sent(m), [["mute", 1]]);
  assert.ok(texts(m).includes("muted"));
  m.ctx.save();
  const again = loadPanel({ width: 320, height: 100 });
  again.send("restore", m.embedded.pop()[1]);
  assert.equal(again.ctx.panel.mute, true, "mute is saved with the patch");
  assert.ok(again.ctx.panel.find("wet").knob, "and the knobs come back as knobs");
  again.send("mute", 0);
  assert.equal(again.ctx.panel.mute, false, "mute 0|1 from outside");
});

test("a synth has mute but no bypass; a score type has bypass but no mute", () => {
  const synth = panelWith(Object.assign({}, GEN_SPEC, { type: "synth" }));
  assert.ok(texts(synth).includes("mute") && !texts(synth).includes("bypass"));
  const gen = panelWith(Object.assign({}, SPEC, { type: "generator" }));
  assert.ok(!texts(gen).includes("mute") && texts(gen).includes("bypass"));
  assert.ok(!gen.ctx.panel.find("times").knob);
  gen.send("set_type", "fx");
  assert.ok(gen.ctx.panel.find("times").knob, "set_type to a sound type turns its sliders into knobs");
});

test("a knob turns by dragging up and down; shift is finer; a wide Hz range is logarithmic", () => {
  const m = panelWith(GEN_SPEC);
  const travel = 160 * m.ctx.panel.scale;
  knobDrag(m, "wet", travel / 4);
  assert.deepEqual(sent(m), [["wet", 0.75]], "a quarter of the travel up: a quarter of the range");
  knobDrag(m, "wet", -travel / 5, { shift: true });
  assert.deepEqual(sent(m), [["wet", 0.73]], "shift: a tenth as far");
  const cutoff = m.ctx.panel.find("cutoff");
  assert.ok(cutoff.log);
  assert.ok(Math.abs(cutoff.fraction(632.5) - 0.5) < 0.01, "the middle of 20..20000 Hz is about 632 Hz");
  knobDrag(m, "cutoff", travel / 4);
  const [[name, v]] = sent(m);
  assert.equal(name, "cutoff");
  assert.ok(v > 1000 && v < 6000 && Number(v.toPrecision(2)) === v, `a round value up from 1000 Hz, got ${v}`);
  assert.ok(!m.ctx.panel.find("wet").log && !m.ctx.panel.find("pan").log);
  const c = row(m, "wet").control;
  m.ctx.ondblclick(c.x + c.w / 2, c.y + c.h / 2);
  assert.deepEqual(sent(m), [["wet", 0.5]], "double-click: back to the declared value");
});


// ── Presets ────────────────────────────────────────────────────────────── //

function slotRect(m, n) {
  return m.ctx.panel.ui(320).presets[n - 1];
}

function clickSlot(m, n, mods = {}) {
  const r = slotRect(m, n);
  m.ctx.onclick(r.x + r.w / 2, r.y + r.h / 2, 1, 0, mods.shift ? 1 : 0, 0, mods.alt ? 1 : 0, 0);
}

test("presets: ten slots, as the preset object: shift-click saves, option-click removes, click recalls", () => {
  const m = panelWith();
  assert.equal(m.ctx.panel.ui(320).presets.length, 10);
  sent(m);
  clickSlot(m, 3);
  clickSlot(m, 3, { alt: true });
  assert.deepEqual(sent(m), [], "an empty slot: nothing to recall or remove");
  clickSlot(m, 3, { shift: true });
  assert.deepEqual(sent(m), [["preset", 3, "save"]]);
  m.send("presets", 3, 1, 3);  // the runner's answer: current 3, stored 1 and 3
  assert.deepEqual(JSON.parse(JSON.stringify(m.ctx.panel.presets)), { current: 3, stored: { 1: true, 3: true } });
  clickSlot(m, 1);
  clickSlot(m, 1, { alt: true });
  assert.deepEqual(sent(m), [["preset", 1, "recall"], ["preset", 1, "remove"]]);
});

test("presets: no row before an algorithm, nor for a synth or an fx", () => {
  const empty = loadPanel({ width: 320, height: 100 });
  empty.send("set_type", "generator");
  assert.equal(empty.ctx.panel.ui(320).presets.length, 0);
  const synth = panelWith(Object.assign({}, SPEC, { type: "synth" }));
  assert.equal(synth.ctx.panel.ui(320).presets.length, 0);
});

// ── The tooltip: a parameter's description ─────────────────────────────── //

function withDescriptions() {
  const spec = JSON.parse(JSON.stringify(SPEC));
  spec.params[0].description = "How many notes each voice plays: more notes, a longer piece.";
  spec.params[1].description = "How much of it: 0 none, 1 all. ".repeat(12).trim();
  return panelWith(spec);
}

// the middle of a parameter's name, where the pointer rests
function onName(m, name) {
  const l = row(m, name).label;
  return [l.x + 4, l.y + l.h / 2];
}

function tipDrawn(m, text) {
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  return m.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && String(c[1]).indexOf(text) === 0);
}

test("resting on a parameter's name shows its description after 750 ms; leaving hides it", () => {
  const m = withDescriptions();
  const panel = m.ctx.panel;
  let now = 1000;
  panel.clock = () => now;
  m.ctx.paint();
  const [x, y] = onName(m, "times");
  m.ctx.onidle(x, y);
  assert.ok(!panel.tipShown());
  assert.equal(panel.tipWait(), 750);
  assert.ok(!tipDrawn(m, "How many notes"));
  now += 400;
  m.ctx.onidle(x + 1, y);  // moving on the same name: the timer runs on
  assert.equal(panel.tipWait(), 350);
  now += 360;
  assert.ok(panel.tipShown());
  assert.ok(tipDrawn(m, "How many notes"));
  m.ctx.onidleout();
  assert.ok(!panel.tipShown());
  assert.ok(!tipDrawn(m, "How many notes"));
});

test("the tooltip: only on a name with a description, not on the control; a click hides it", () => {
  const m = withDescriptions();
  const panel = m.ctx.panel;
  let now = 1000;
  panel.clock = () => now;
  m.ctx.paint();
  m.ctx.onidle(...onName(m, "legato"));  // no description
  assert.equal(panel.tipWait(), 0);
  m.ctx.onidle(...at(m, "times", 0.5));  // the slider, not the name
  assert.equal(panel.tip, null);
  const [x, y] = onName(m, "times");
  m.ctx.onidle(x, y);
  now += 800;
  assert.ok(panel.tipShown());
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  assert.ok(!panel.tipShown(), "a click hides it");
  now += 2000;
  m.ctx.onidle(x, y);
  assert.ok(!panel.tipShown(), "until the pointer leaves the name");
  m.ctx.onidleout();
  m.ctx.onidle(x, y);
  now += 800;
  assert.ok(panel.tipShown());
});

test("a long description wraps inside the panel, and the tooltip stays inside it", () => {
  const m = withDescriptions();
  const panel = m.ctx.panel;
  let now = 1000;
  panel.clock = () => now;
  m.ctx.paint();
  m.ctx.mgraphics.size = [320, Math.ceil(panel.layout(320))];  // the box at the height it sizes itself to
  m.ctx.paint();
  m.ctx.onidle(...onName(m, "amount"));
  now += 800;
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  const texts = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => String(c[1]));
  const first = texts.findIndex((t) => t.indexOf("How much of it") === 0);
  assert.ok(first >= 0 && texts.length - first > 1, "on several lines, drawn last");
  const [w, h] = m.ctx.mgraphics.size;
  for (const c of m.ctx.mgraphics.calls.filter((c) => c[0] === "move_to")) {
    assert.ok(c[1] >= 0 && c[1] <= w && c[2] >= 0 && c[2] <= h, `drawn inside the panel: ${c}`);
  }
});

test("the description is kept with the patch, and comes from a spec_file (gen~) too", () => {
  const m = withDescriptions();
  m.ctx.save();
  const fresh = loadPanel({ width: 320, height: 100 });
  fresh.send("restore", m.embedded[m.embedded.length - 1][1]);
  assert.equal(fresh.ctx.panel.find("times").description, "How many notes each voice plays: more notes, a longer piece.");
  assert.equal(fresh.ctx.panel.find("legato").description, "");
});

test("paramspec keeps a parameter's description (and its aliases), and says which have none", () => {
  const paramspec = require(path.join(JS_DIR, "runners", "bachmcp.runner.paramspec.js"));
  const specs = paramspec.normalizeParams({
    times: { type: "slider", range: [1, 64], value: 16, description: "  How many\n notes. " },
    mode: { type: "menu", options: ["up", "down"], doc: "Which way." },
    seed: { type: "seed", value: 1, label: "ignored" },
  });
  assert.equal(specs[0].description, "How many notes.");
  assert.equal(specs[1].description, "Which way.");
  assert.equal(specs[2].description, undefined);
  assert.deepEqual(paramspec.undescribed(specs), ["seed"]);
  assert.equal(paramspec.describe(specs)[0], "times: slider 1..64 = 16", "the console line stays short");
  assert.equal(paramspec.describe(specs, null, true)[0], "times: slider 1..64 = 16 — How many notes.");
  assert.throws(() => paramspec.normalizeParams({ a: { type: "toggle", description: 3 } }), /"description" must be text/);
});

test("a value set from outside is held and shown as it is; only a gesture snaps", () => {
  const m = panelWith({
    title: "fine", path: "/tmp/fine.js",
    params: [{ name: "tempo_change", type: "slider", range: [-1, 1], step: 0.01, value: 0, default: 0 }],
  });
  const item = m.ctx.panel.find("tempo_change");
  m.send("set", "tempo_change", -0.266);
  assert.equal(item.value, -0.266, "not onto the step");
  assert.equal(item.fmt(item.value), "-0.266", "shown with its own digits");
  m.send("set", "tempo_change", 3);
  assert.equal(item.value, 3, "not into the range");
  assert.equal(item.fraction(item.value), 1, "drawn at the end it passed");
  m.out.length = 0;
  click(m, "tempo_change", 0.367);
  release(m);
  const v = sent(m).pop()[1];
  assert.equal(Math.round(v * 100) / 100, v, "a click lands on the step");
  assert.ok(v >= -1 && v <= 1, "inside the range");
});
