// A buffer instance's panel (bachmcp.gui.params.buffer.js on the Panel): a recipe's .json by spec_file,
// dials coloured by quality, no bypass / auto dump / presets, the tabs and the runner's buffer_state.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { load, Dict, legacyRequire } = require("./maxmock.js");

const RECIPE = {
  description: "A struck metal turns into rain.",
  params: {
    ring_ms: { type: "slider", range: [500, 12000], value: 4000, unit: "ms", description: "How long it rings." },
    ring_mix: { type: "slider", range: [0, 1], value: 0.5 },
    wet: { type: "slider", range: [0, 0.8], value: 0.1 },
    grains: { type: "slider", range: [1, 64], value: 8, step: 1 },
    mode: { type: "menu", options: ["melt", "shatter"], value: "melt" },
  },
  qualities: {
    ring: { ends: ["short, dry clang", "long, singing"], value: 0.5,
            moves: { ring_ms: [[0, 900], [0.5, 4000], [1, 12000]], ring_mix: [[0, 0.1], [1, 0.9]] } },
    distance: { ends: ["close", "far"], value: 0.2, moves: { wet: [[0, 0], [1, 0.75]] } },
  },
  layers: {
    strike: { text: "a heavy metal object struck hard", description: "the hit" },
    "rain bed": { text: "soft rain falling steadily" },
  },
  materials: { metal: { text: "a metal bell struck", layer: "strike" }, rain: { text: "rain", layer: "rain bed" } },
  plan_cards: [
    { name: "short dry clang", description: "a tight hit, no tail", chain: { strike: ["pitch +700"], mix: ["finish"] },
      values: { ring_ms: 600, wet: 0, plan: "short dry clang" } },
    { name: "far shattered", description: "the bell far away, broken into grains",
      chain: { strike: ["grains scan 0", "space hall 0.3"], "rain bed": [] },
      values: { wet: 0.7, mode: "shatter", grains: 40 } },
  ],
};

const IN_USE = {
  name: "free", target: "free", options: 2, done: 2, rendering: false,
  members: [
    { member: 1, option: 1, materials: { metal: [12] },
      files: [
        { path: "/Users/someone/Sounds/hits/bell.wav", name: "bell.wav", folder: "/Users/someone/Sounds/hits",
          origin: "database", database: "mydatabase", roles: ["metal"], layers: ["strike"], placed: 2,
          units: [{ unit: 12, id: 12, database_path: "/db/mydatabase.db", level: "attack", start_ms: 0, end_ms: 1280 }], more_units: 0 },
        { path: "/pg/freesound/previews/476874-rain.mp3", name: "476874-rain.mp3", folder: "/pg/freesound/previews",
          origin: "freesound", database: "freesound", freesound: { id: 476874, username: "someone", license:
          "http://creativecommons.org/licenses/by/4.0/", url: "https://freesound.org/s/476874/", original: false },
          roles: ["rain"], layers: ["rain bed"], placed: 1, units: [], more_units: 0 },
      ],
      layers: { strike: { gain_db: 0, sounds: 1 }, "rain bed": { gain_db: -6, sounds: 1 } } },
    { member: 2, option: 2, materials: {},
      files: [{ path: "/Users/someone/Sounds/hits/gong.wav", name: "gong.wav", folder: "/Users/someone/Sounds/hits",
        origin: "database", database: "mydatabase", roles: ["metal"], layers: ["strike"], placed: 1, units: [], more_units: 0 }],
      layers: { strike: { gain_db: -2, sounds: 1 } } },
  ],
};

/** The runner's buffer_state, as Max hands it over: dictionary <name>. */
function sayState(m, data) {
  const d = new Dict(`buffer_state_${Math.random().toString(36).slice(2)}`);
  d.parse(JSON.stringify(data));
  m.send("buffer_state", "dictionary", d.name);
}

function tmpFile(name, data) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "bachmcp-buffer-panel-"));
  const f = path.join(dir, name);
  fs.writeFileSync(f, JSON.stringify(data));
  return f;
}

/** The panel with the recipe loaded, as soundrender~'s load_UI does it (spec_file recipes/<name>.json). */
function bufferPanel(recipe = RECIPE) {
  const m = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  m.send("spec_file", tmpFile("free.json", recipe));
  return m;
}

function sent(m, from) {
  return m.out.slice(from).map(([, ...atoms]) => atoms);
}

function rowOf(panel, name) {
  return panel.rows.find((r) => r.item.name === name);
}

function centre(r) {
  return [r.x + r.w / 2, r.y + r.h / 2];
}

test("a recipe's .json makes a buffer panel: dials, its type, auto dump and process, no bypass", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  assert.equal(panel.type, "buffer");
  m.ctx.paint();
  const p = panel.places;
  assert.equal(p.bypass, null);
  assert.ok(p.autoDump && p.process, "auto dump and process in the title row");
  assert.equal(panel.autoDump, false, "auto dump off by default for a buffer");
  assert.equal(p.mute, null);
  assert.equal(p.presets.length, 10, "presets are back");
  assert.equal(panel.tab, "qualities", "qualities is the main tab");
  assert.ok(!rowOf(panel, "ring_ms"), "the parameters have a tab of their own");
  assert.ok(rowOf(panel, "ring").item.quality);
  assert.ok(!rowOf(panel, "ring").item.knob, "a quality is a slider, its track a gradient");
  assert.ok(rowOf(panel, "ring").item.gradient && rowOf(panel, "ring").item.ends);
  panel.chooseTab("params");
  m.ctx.paint();
  assert.ok(rowOf(panel, "ring_ms").item.knob, "sliders are dials");
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(shown.includes("buffer"), "the type in the title row");
  assert.ok(!shown.includes("bypass") && shown.includes("auto dump") && shown.includes("process"));
});

test("a buffer: auto dump 0 said on load, the toggle kept once clicked, process sends bang", () => {
  const m = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  m.send("spec_file", tmpFile("free.json", RECIPE));
  assert.deepEqual(sent(m).filter((a) => a[0] === "auto_dump"), [["auto_dump", 0]], "the runner told at load");
  const panel = m.ctx.panel;
  m.ctx.paint();
  let from = m.out.length;
  m.ctx.onclick(panel.places.process.x + 2, panel.places.process.y + 2, 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m, from), [["bang"]]);
  from = m.out.length;
  m.ctx.onclick(panel.places.remove.x + 2, panel.places.remove.y + 2, 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m, from), [["remove"]]);
  from = m.out.length;
  m.ctx.onclick(panel.places.autoDump.x + 2, panel.places.autoDump.y + 2, 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m, from), [["auto_dump", 1]]);
  const saved = panel.snapshot ? panel.snapshot() : null;
  if (saved) {
    const again = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
    again.ctx.panel.restore(saved);
    assert.equal(again.ctx.panel.autoDump, true, "a clicked toggle stays as set");
  }
});

test("a batch from the run on load (play 0) is chosen, not played; any other is played, once", () => {
  const m = bufferPanel();
  let from = m.out.length;
  sayState(m, Object.assign({}, IN_USE, { shown: { seq: 1, option: 1, play: 0 } }));
  assert.deepEqual(m.out.slice(from), [[0, "panel", "candidate", 1]]);   // chosen: changes are its alone
  from = m.out.length;
  const next = Object.assign({}, IN_USE, { shown: { seq: 2, option: 1, play: 1 } });
  sayState(m, next);
  assert.deepEqual(m.out.slice(from), [[1, "set", "free.1"], [1, 1]]);
  from = m.out.length;
  sayState(m, next);
  assert.deepEqual(m.out.slice(from), [], "the same batch again: nothing new to hear");
});

test("each quality has its colour; the parameters it moves take it, the others keep the panel's", () => {
  const panel = bufferPanel().ctx.panel;
  const [ring, distance] = panel.qualities;
  assert.notDeepEqual(ring.colour, distance.colour);
  assert.deepEqual(panel.find("ring_ms").tint, ring.colour);
  assert.deepEqual(panel.find("ring_mix").tint, ring.colour);
  assert.deepEqual(panel.find("wet").tint, distance.colour);
  assert.equal(panel.find("grains").tint, null);
});

test("turning a quality moves its parameters from their breakpoints, and sends them", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  m.ctx.paint();
  const dial = rowOf(panel, "ring");
  const [x, y] = centre(dial.control);
  const from = m.out.length;
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(x + 2000, y, 1, 0, 0, 0, 0, 0);   // all the way right: position 1
  const msgs = sent(m, from);
  assert.deepEqual(msgs.find((a) => a[1] === "ring_ms"), ["param", "ring_ms", 12000]);
  assert.deepEqual(msgs.find((a) => a[1] === "ring_mix"), ["param", "ring_mix", 0.9]);
  assert.ok(!msgs.some((a) => a[1] === "ring" || a[1] === "wet"), "the quality itself is not a parameter");
  m.ctx.ondblclick(x, y);   // back to where it starts: 0.5
  assert.equal(panel.find("ring_ms").value, 4000);
});

test("the tabs: a click on one shows it; the dials are not there to click", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  m.ctx.paint();
  const h = m.ctx.box.rect[3];
  const tab = panel.places.tabs.find((t) => t.tab === "materials");
  m.ctx.onclick(...centre(tab), 1, 0, 0, 0, 0, 0);
  m.ctx.paint();
  assert.equal(panel.tab, "materials");
  assert.equal(panel.rows.length, 0);
  assert.equal(m.ctx.box.rect[3], h, "the panel keeps its height");
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(shown.some((t) => /Nothing rendered yet/.test(t)));
});

test("files in use: each file once, where it comes from, what it feeds, which options", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  sayState(m, IN_USE);
  panel.chooseTab("materials");
  panel.allMode = true;   // every candidate's files, not the one chosen (the first is chosen by itself)
  panel.chooseOption(0);
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  for (const words of ["bell.wav", "gong.wav", "476874-rain.mp3", "FREESOUND", "MYDATABASE", "~/Sounds/hits",
    "3 files · mydatabase 2, Freesound 1"]) {
    assert.ok(shown.includes(words), `${words} in ${JSON.stringify(shown)}`);
  }
  assert.ok(shown.some((t) => t.startsWith("by someone · CC BY 4.0") && t.endsWith("#476874 · preview")));
  assert.ok(shown.some((t) => t.startsWith("metal → strike · attack 0 ms–1.3 s · option 1")));
  assert.equal(panel.tabText({ id: "materials", text: "materials" }), "materials 3");
  // one option: its files only
  const chip = panel.hits.find((x) => x.kind === "option" && x.option === 2);
  m.ctx.onclick(...centre(chip), 1, 0, 0, 0, 0, 0);
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  const two = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(two.includes("gong.wav") && !two.includes("bell.wav"));
  // the pointer on a file: its whole path in the status line
  const file = panel.hits.find((x) => x.kind === "file");
  m.ctx.onidle(...centre(file));
  assert.equal(panel.hoverNote, "/Users/someone/Sounds/hits/gong.wav");
});

test("layers: each with its text, its level in the option and the files that feed it", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  sayState(m, IN_USE);
  panel.chooseTab("layers");
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  for (const words of ["strike", "rain bed", "a heavy metal object struck hard", "-6 dB · 1 sound", "rain: 476874-rain.mp3"]) {
    assert.ok(shown.includes(words), `${words} in ${JSON.stringify(shown)}`);
  }
});

test("a plan: its description and chain shown, a click sets its values and sends them all", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  panel.chooseTab("plans");
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]).join(" | ");
  assert.match(shown, /broken into grains/);
  assert.match(shown, /grains scan 0  →  space hall 0\.3/);
  assert.match(shown, /as found/);   // a layer with no calls
  const second = panel.hits.find((x) => x.kind === "plan" && x.index === 1);
  const from = m.out.length;
  m.ctx.onclick(...centre(second), 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m, from), [["param", "wet", 0.7], ["param", "mode", "shatter"], ["param", "grains", 40]]);
  assert.equal(panel.find("mode").value, "shatter");
  assert.equal(panel.planChosen, 1);
});

test("no plans: the tab says so; an older panel's quick tab opens it", () => {
  const recipe = Object.assign({}, RECIPE, { plan_cards: undefined });
  const m = bufferPanel(recipe);
  m.ctx.panel.chooseTab("quick");
  assert.equal(m.ctx.panel.tab, "plans");
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(shown.some((t) => /No plans/.test(t)));
});

test("saved with the patch: the qualities where they were, the tab, the plans", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  panel.qualities[0].item.value = 0.9;
  panel.chooseTab("layers");
  m.ctx.save();
  const again = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  again.send("restore", m.embedded[0][1]);
  const back = again.ctx.panel;
  assert.equal(back.type, "buffer");
  assert.equal(back.tab, "layers");
  assert.equal(back.qualities[0].item.value, 0.9);
  assert.equal(back.qualities[0].item.def, 0.5);
  assert.equal(back.planCards.length, 2);
  assert.deepEqual(Object.keys(back.layersSpec), ["strike", "rain bed"]);
});

test("the buffer module keeps to exports (the legacy engine) and its numbers", () => {
  const b = legacyRequire("bachmcp.gui.params.buffer.js");
  assert.equal(b.valueAt([[0, 900], [0.5, 4000], [1, 12000]], 0.25, { step: 0, def: 4000, range: [500, 12000] }), 2450);
  assert.equal(b.valueAt([[0, 0.1], [1, 0.9]], 2, { step: 0, def: 0.5, range: [0, 1] }), 0.9);
  assert.equal(b.valueAt([[0, "melt"], [0.6, "shatter"]], 0.5, {}), "melt");
  assert.equal(b.licenseName("http://creativecommons.org/publicdomain/zero/1.0/"), "CC0");
  assert.equal(b.licenseName("https://creativecommons.org/licenses/by-nc/3.0/"), "CC BY-NC 3.0");
});

// ── Turn two: the mixer, the players, use only, candidates ───────────────── //

/** The hit of a kind (and whatever else matches) in the last paint of the tab. */
function hitOf(panel, kind, match = {}) {
  return panel.hits.find((h) => h.kind === kind && Object.keys(match).every((k) => h[k] === match[k]));
}

function click(m, r, mods = {}) {
  const from = m.out.length;
  m.ctx.onclick(...centre(r), 1, mods.cmd ? 1 : 0, mods.shift ? 1 : 0, 0, mods.alt ? 1 : 0, 0);
  m.ctx.paint();
  return m.out.slice(from);
}

function onTab(m, tab) {
  m.ctx.paint();
  click(m, m.ctx.panel.places.tabs.find((t) => t.tab === tab));
}

const STATE = {
  ...IN_USE,
  pins: {},
  candidates: { metal: { show: "x", parent: null, units: [
    { unit: 12, name: "bell.wav", path: "/s/bell.wav", level: "attack", start_ms: 100, end_ms: 900, similarity: 0.41 },
    { unit: 30, name: "pan lid.wav", path: "/s/pan lid.wav", level: "file", start_ms: 0, end_ms: 4000, similarity: 0.33 },
  ] } },
};

test("volumes go to a mixer of upright faders; the rest stay dials", () => {
  const recipe = Object.assign({}, RECIPE, { params: Object.assign({}, RECIPE.params, {
    rain_gain_db: { type: "slider", range: [-60, 6], value: -6, unit: "dB" },
    metal_level: { type: "slider", range: [0, 1], value: 0.8 },
  }) });
  const m = bufferPanel(recipe);
  const panel = m.ctx.panel;
  m.ctx.paint();
  assert.ok(panel.find("rain_gain_db").fader && panel.find("metal_level").fader);
  assert.ok(!panel.find("ring_mix").fader, "a mix is not a volume");
  assert.ok(!rowOf(panel, "rain_gain_db"), "the mixer is a tab of its own");
  panel.chooseTab("mixer");
  m.ctx.paint();
  assert.equal(panel.rows.length, 2, "only the two volumes");
  const fader = rowOf(panel, "rain_gain_db");
  const from = m.out.length;
  m.ctx.onclick(fader.control.x + fader.control.w / 2, fader.control.y + 1, 1, 0, 0, 0, 0, 0);   // the top: 6 dB
  assert.deepEqual(sent(m, from).pop(), ["param", "rain_gain_db", 6]);
  const b = legacyRequire("bachmcp.gui.params.buffer.js");
  assert.ok(b.isVolume({ name: "x", type: "slider", range: [-24, 0], unit: "dB" }));
  assert.ok(b.isVolume({ name: "bed_volume", type: "slider", range: [0, 1] }));
  assert.ok(!b.isVolume({ name: "gain_db", type: "menu", options: ["a"] }));
  assert.ok(!b.isVolume({ name: "levels", type: "slider", range: [0, 1] }));
});

test("the players: an option chip plays its member (outlet 1), a file its part (outlet 2)", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  onTab(m, "materials");
  const panel = m.ctx.panel;
  assert.deepEqual(click(m, hitOf(panel, "option", { option: 2 })), [[0, "panel", "candidate", 2], [1, "set", "free.2"], [1, 1]], "its button chooses and plays");
  click(m, hitOf(panel, "option", { option: 1 }));
  const bell = panel.hits.find((h) => h.kind === "file" && h.file.name === "bell.wav");
  // option 2 still sounds: its player is stopped first
  // a unit of a database goes out as bachmcp.database.render~ takes it (outlet 2)
  assert.deepEqual(click(m, bell), [[1, 0], [2, "database", "/db/mydatabase.db"], [2, "units", 12], [2, "play", "id", 12]]);
  // alt: the whole file, from the file player (outlet 3)
  assert.deepEqual(click(m, bell, { alt: true }), [[2, "stop"], [3, "open", "/Users/someone/Sounds/hits/bell.wav"], [3, 1]]);
});

test("a ▶ whose sound plays is a ■: it stops it, and turns back by itself when the sound is over", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  onTab(m, "materials");
  const panel = m.ctx.panel;
  let now = 1000;
  panel.clock = () => now;
  panel.lengthOfBuffer = () => 3000;
  const play = () => click(m, hitOf(panel, "option", { option: 2, play: true }));
  play();
  assert.ok(panel.isPlaying("option 2"));
  assert.deepEqual(play(), [[1, 0]], "■ stops");
  assert.ok(!panel.isPlaying("option 2"));
  assert.deepEqual(play(), [[1, "set", "free.2"], [1, 1]], "▶ again");
  now += 3001;
  assert.ok(!panel.isPlaying("option 2"));
  assert.deepEqual(play(), [[1, "set", "free.2"], [1, 1]], "over: it plays");
});

test("a layer alone: its ▶ asks the runner (panel solo), <instance>.solo plays when it is said", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  onTab(m, "layers");
  const panel = m.ctx.panel;
  click(m, hitOf(panel, "option", { option: 2 }));
  assert.deepEqual(click(m, hitOf(panel, "solo", { layer: "strike" })), [[0, "panel", "solo", "strike", 2]]);
  const from = m.out.length;
  const solo = { seq: 1, layer: "strike", member: 2, target: "free.solo", ms: 900 };
  sayState(m, Object.assign({}, IN_USE, { solo }));
  assert.deepEqual(m.out.slice(from), [[1, "set", "free.solo.1"], [1, 1]]);
  assert.ok(panel.isPlaying("solo strike"));
  sayState(m, Object.assign({}, IN_USE, { solo }));
  assert.equal(m.out.length, from + 2, "heard once");
});

test("use only: a column each layer; search, choose a sound for a layer, free it, clear, render", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  onTab(m, "use");
  const panel = m.ctx.panel;
  assert.deepEqual(panel.useColumns().map((c) => [c.key, c.roles]), [["strike", ["metal"]], ["rain bed", ["rain"]]]);
  assert.deepEqual(click(m, panel.hits.find((h) => h.kind === "search" && h.roles[0] === "metal")),
    [[0, "panel", "candidates", "metal", "free"]]);
  sayState(m, STATE);
  m.ctx.paint();
  const strike = panel.hits.filter((h) => h.kind === "pick" && h.column === "strike").map((h) => h.path);
  assert.deepEqual(strike, ["/Users/someone/Sounds/hits/bell.wav", "/s/bell.wav", "/s/pan lid.wav"],
    "the files the chosen candidate uses there first, then the candidates found");
  assert.deepEqual(click(m, hitOf(panel, "pick", { column: "strike", path: "/s/pan lid.wav" })),
    [[0, "use_only", "layer", "strike", "/s/pan lid.wav"]]);
  assert.deepEqual(click(m, hitOf(panel, "pick", { column: "strike", path: "/s/bell.wav" })),
    [[0, "use_only", "layer", "strike", "/s/pan lid.wav", "/s/bell.wav"]]);
  assert.deepEqual(click(m, hitOf(panel, "pick", { column: "strike", path: "/s/pan lid.wav" })),
    [[0, "use_only", "layer", "strike", "/s/bell.wav"]]);
  assert.equal(panel.tabText({ id: "use", text: "use only" }), "use only 1");
  assert.deepEqual(click(m, hitOf(panel, "play", { path: "/s/bell.wav" })), [[3, "open", "/s/bell.wav"], [3, "seek", 100, 900]]);
  assert.deepEqual(click(m, hitOf(panel, "send", { note: "render a batch with this choice" })), [[0, "panel", "run"]]);
  // saved with the patch
  m.ctx.save();
  const again = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  again.send("restore", m.embedded[0][1]);
  assert.deepEqual(again.ctx.panel.useOnly, { strike: ["/s/bell.wav"] });
  assert.deepEqual(click(m, hitOf(panel, "column", { column: "strike" })), [[0, "use_only", "layer", "strike", "none"]]);
  click(m, hitOf(panel, "pick", { column: "rain bed", path: "/pg/freesound/previews/476874-rain.mp3" }));
  assert.deepEqual(click(m, hitOf(panel, "clear")), [[0, "use_only", "layer", "none"]]);
  assert.deepEqual(panel.useOnly, {});
});

test("candidates: a role's, asked, heard, pinned and unpinned, a level down", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  onTab(m, "material");
  assert.equal(panel.candRole, "metal");
  assert.deepEqual(click(m, hitOf(panel, "ask", { role: "metal" })), [[0, "panel", "candidates", "metal"]]);
  assert.deepEqual(click(m, hitOf(panel, "role", { role: "rain" })), [[0, "panel", "candidates", "rain"]]);
  click(m, hitOf(panel, "role", { role: "metal" }));
  sayState(m, STATE);
  m.ctx.paint();
  const lid = panel.hits.find((h) => h.kind === "unit" && h.unit.unit === 30);
  assert.deepEqual(click(m, lid), [[3, "open", "/s/pan lid.wav"], [3, "seek", 0, 4000]]);
  assert.deepEqual(click(m, lid, { cmd: true }), [[0, "panel", "candidates", "metal", 30]]);
  assert.deepEqual(click(m, panel.hits.find((h) => h.kind === "pin" && h.unit.unit === 12)), [[0, "panel", "pin", "metal", "12"]]);
  sayState(m, Object.assign({}, STATE, { pins: { metal: [12] } }));
  m.ctx.paint();
  assert.deepEqual(click(m, panel.hits.find((h) => h.kind === "pin" && h.unit.unit === 30)), [[0, "panel", "pin", "metal", "12", "30"]]);
  assert.deepEqual(click(m, panel.hits.find((h) => h.kind === "pin" && h.unit.unit === 12)), [[0, "panel", "unpin", "metal"]]);
});

// ── Turn three: a panel that keeps its size, tabs of their own, candidates always there ───────── //

test("the panel keeps its height on every tab, and 20 parameters scroll instead of growing it", () => {
  const many = {};
  for (let i = 0; i < 20; i++) many[`p${i}`] = { type: "slider", range: [0, 1], value: 0.5 };
  const m = bufferPanel(Object.assign({}, RECIPE, { params: Object.assign({}, RECIPE.params, many) }));
  const panel = m.ctx.panel;
  const heights = {};
  for (const t of ["qualities", "mixer", "params", "layers", "materials", "use", "plans"]) {
    panel.chooseTab(t);
    m.ctx.paint();
    heights[t] = Math.ceil(panel.layout(320));
  }
  assert.equal(new Set(Object.values(heights)).size, 1, JSON.stringify(heights));
  panel.chooseTab("params");
  m.ctx.paint();
  const view = panel.places.view;
  assert.ok(panel.tabContent > view.h, "more than the window holds");
  const first = panel.rows[0].control.y;
  assert.equal(m.ctx.panel.wheel(view.x + 10, view.y + 10, -2), true);
  assert.ok(panel.rows[0].control.y < first, "the cards moved up");
  // a row scrolled out of the window answers no click
  const hidden = panel.rows.find((r) => r.control.y + r.control.h < view.y);
  if (hidden) assert.equal(panel.rowAt(hidden.control.x + 2, hidden.control.y + 1), null);
});

test("a plain algorithm panel with 20 parameters stops at a height and scrolls", () => {
  const params = [];
  for (let i = 0; i < 20; i++) params.push({ name: `p${i}`, type: "slider", range: [0, 1], value: 0.5, default: 0.5 });
  const m = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  m.send("spec", JSON.stringify({ title: "big", type: "generator", params }));
  const panel = m.ctx.panel;
  const tall = Math.ceil(panel.layout(320));
  assert.ok(tall < 600, `height ${tall}`);
  assert.ok(panel.tabContent > panel.places.view.h);
  m.ctx.paint();
  assert.equal(panel.wheel(30, panel.places.view.y + 20, -3), true);
});

test("candidates are the final renders, always on the panel; the tabs follow the one chosen", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  const panel = m.ctx.panel;
  for (const t of ["qualities", "layers", "use"]) {
    panel.chooseTab(t);
    m.ctx.paint();
    assert.ok(hitOf(panel, "option", { option: 1 }) && hitOf(panel, "option", { option: 2 }), `candidates on ${t}`);
  }
  panel.chooseTab("materials");
  m.ctx.paint();
  m.ctx.mgraphics.calls.length = 0;
  const out = click(m, panel.hits.filter((h) => h.kind === "option" && h.option === 2)[0]);
  assert.deepEqual(out, [[0, "panel", "candidate", 2], [1, "set", "free.2"], [1, 1]], "the index button chooses and plays it");
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(shown.includes("gong.wav") && !shown.includes("bell.wav"), "materials: only the chosen candidate's: " + JSON.stringify(shown));
  assert.ok(!shown.some((t) => /candidate \d/.test(t)), "the buttons carry only the index");
  // one still rendering, the rest waiting: their buttons are there, none to click
  sayState(m, { name: "free", target: "free", options: 4, done: 1, rendering: true, members: [IN_USE.members[0]] });
  m.ctx.paint();
  assert.ok(hitOf(panel, "option", { option: 1 }) && !panel.hits.some((h) => h.kind === "option" && h.option === 2));
});

test("write and writeall: the chosen candidate or all, layers and dry as toggles", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  const panel = m.ctx.panel;
  m.ctx.paint();
  const write = () => click(m, panel.hits.find((h) => h.kind === "send" && h.messages[0][1] === "write"));
  const all = () => click(m, panel.hits.find((h) => h.kind === "send" && h.messages[0][1] === "writeall"));
  assert.deepEqual(write(), [[0, "panel", "write", 1]]);
  assert.deepEqual(all(), [[0, "panel", "writeall"]]);
  click(m, panel.hits.find((h) => h.kind === "toggle" && h.key === "writeDry"));
  m.ctx.paint();
  assert.deepEqual(write(), [[0, "panel", "write", "dry", 1]]);
  click(m, panel.hits.find((h) => h.kind === "toggle" && h.key === "writeLayers"));
  m.ctx.paint();
  assert.deepEqual(write(), [[0, "panel", "write", "layers", "dry", 1]]);
  assert.deepEqual(all(), [[0, "panel", "writeall", "layers", "dry"]]);
});

test("presets: shift-click saves the dials, click recalls them, option-click removes", () => {
  const m = bufferPanel();
  const panel = m.ctx.panel;
  m.ctx.paint();
  const slot = (n) => panel.places.presets[n - 1];
  panel.find("wet").accept([0.4]);
  click(m, slot(3), { shift: true });
  assert.deepEqual(panel.presets.stored, { 3: true });
  panel.find("wet").accept([0.1]);
  const out = click(m, slot(3));
  assert.deepEqual(out.find((a) => a[2] === "wet"), [0, "param", "wet", 0.4]);
  assert.equal(panel.find("wet").value, 0.4);
  m.ctx.save();
  const again = load("bachmcp.gui.params.v8ui.js", { width: 320, height: 100 });
  again.send("restore", m.embedded[0][1]);
  assert.deepEqual(again.ctx.panel.presets.stored, { 3: true });
  click(m, slot(3), { alt: true });
  assert.deepEqual(panel.presets.stored, {});
});

test("a clicked button is lit for a moment, and the sound being rendered is said", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  const panel = m.ctx.panel;
  panel.chooseTab("layers");
  m.ctx.paint();
  const solo = hitOf(panel, "solo", { layer: "strike" });
  click(m, solo);
  assert.ok(panel.pressWait() > 0, "lit");
  assert.equal(panel.soloPending, "strike");
  sayState(m, Object.assign({}, IN_USE, { stage: "layer alone", detail: "strike (option 1)" }));
  assert.match(panel.rendering().text, /SOUND · layer alone · strike/);
  m.ctx.paint();
  const shown = m.ctx.mgraphics.calls.filter((c) => c[0] === "show_text").map((c) => c[1]);
  assert.ok(shown.some((t) => /SOUND · layer alone/.test(t)));
  assert.ok(panel.animating());
  sayState(m, Object.assign({}, IN_USE, { rendering: true, done: 0, options: 6 }));
  assert.match(panel.rendering().text, /rendering option 1 of 6/);
});

test("a layer of several words is asked by its name", () => {
  const m = bufferPanel();
  sayState(m, IN_USE);
  onTab(m, "layers");
  assert.deepEqual(click(m, hitOf(m.ctx.panel, "solo", { layer: "rain bed" }))[0].slice(0, 4), [0, "panel", "solo", "rain bed"]);
});

test("a candidate is chosen by itself; all candidates is a mode, the exception, that says so", () => {
  const m = bufferPanel();
  const from = m.out.length;
  sayState(m, IN_USE);
  const panel = m.ctx.panel;
  assert.equal(panel.option, 1);
  assert.deepEqual(sent(m, from)[0], ["panel", "candidate", 1]);
  m.ctx.paint();
  const all = panel.hits.find((h) => h.kind === "option" && h.option === 0);
  assert.deepEqual(click(m, all), [[0, "panel", "candidate", "all"]]);
  assert.equal(panel.allMode, true);
  m.ctx.mgraphics.calls.length = 0;
  m.ctx.paint();
  assert.ok(m.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && /ALL CANDIDATES/.test(c[1])));
  assert.equal(panel.option, 0, "and it stays all: no candidate is chosen again");
  sayState(m, IN_USE);
  assert.equal(panel.option, 0);
  // the button again: back to one
  m.ctx.paint();
  assert.deepEqual(click(m, panel.hits.find((h) => h.kind === "option" && h.option === 0))[0], [0, "panel", "candidate", 1]);
  assert.equal(panel.allMode, false);
});

test("with a candidate chosen its dials show its own values, and a change is sent as it was", () => {
  const m = bufferPanel();
  const inUse = JSON.parse(JSON.stringify(IN_USE));
  inUse.members[0].values = { wet: 0.1, ring_ms: 4000 };
  inUse.members[1].values = { wet: 0.6, ring_ms: 900 };
  sayState(m, inUse);
  const panel = m.ctx.panel;
  assert.equal(panel.find("wet").value, 0.1);
  m.ctx.paint();
  click(m, panel.hits.find((h) => h.kind === "option" && h.option === 2));
  assert.equal(panel.find("wet").value, 0.6);
  assert.equal(panel.find("ring_ms").value, 900);
});

test("choosing a candidate puts its qualities where its values are, though they were never moved there", () => {
  const m = bufferPanel();
  const inUse = JSON.parse(JSON.stringify(IN_USE));
  inUse.members[0].values = { ring_ms: 900, ring_mix: 0.1, wet: 0 };        // ring at 0, distance at 0
  inUse.members[1].values = { ring_ms: 12000, ring_mix: 0.9, wet: 0.75 };   // ring at 1, distance at 1
  sayState(m, inUse);
  const panel = m.ctx.panel;
  const at = (n) => panel.qualities.find((q) => q.name === n).item.value;
  assert.equal(at("ring"), 0);
  m.ctx.paint();
  click(m, panel.hits.find((h) => h.kind === "option" && h.option === 2));
  assert.equal(at("ring"), 1);
  assert.equal(at("distance"), 1);
});

test("a plan's own qualities: its dials while it is the plan, its parameters set when it comes", () => {
  const recipe = Object.assign({}, RECIPE, {
    params: Object.assign({}, RECIPE.params, { plan: { type: "menu", options: ["clang", "grains"], value: "clang" } }),
    plan_cards: [
      { name: "clang", description: "a dry hit", chain: { strike: [] }, values: { plan: "clang" } },
      { name: "grains", description: "torn to grains", chain: { strike: ["grains"] }, values: { plan: "grains", grains: 40 },
        qualities: { tear: { ends: ["whole", "dust"], value: 0.5, moves: { grains: [[0, 2], [1, 64]] } } } },
    ],
  });
  const m = bufferPanel(recipe);
  const panel = m.ctx.panel;
  assert.deepEqual(panel.qualities.map((q) => q.name), ["ring", "distance"]);   // shared only
  const plan = panel.find("plan");
  plan.accept(["grains"]);
  const said = panel.rowMessages({ item: plan }, true);
  assert.deepEqual(panel.qualities.map((q) => q.name), ["ring", "distance", "tear"]);
  assert.equal(panel.qualities[2].plan, "grains");
  assert.deepEqual(said, [["param", "plan", "grains"], ["param", "grains", 33]]);   // the plan, then its dial's parameter
  panel.qualities[2].item.value = 1;
  plan.accept(["clang"]);
  panel.rowMessages({ item: plan }, true);
  assert.deepEqual(panel.qualities.map((q) => q.name), ["ring", "distance"]);
  plan.accept(["grains"]);
  panel.rowMessages({ item: plan }, true);
  assert.equal(panel.qualities[2].item.value, 1);                                // its dial where it was left
  m.ctx.save();
  const saved = JSON.parse(JSON.stringify(m.embedded[0][1]));
  const snap = typeof saved === "string" ? JSON.parse(saved) : saved;
  const flat = JSON.stringify(snap);
  assert.ok(!/"qualities":\{[^}]*"tear":\{"ends"/.test(flat.replace(/"plan_cards".*$/, "")), "own quality not saved as shared");
});

test("choosing a candidate sets every panel for it: its plan's dials, card, files and material role", () => {
  const recipe = Object.assign({}, RECIPE, {
    params: Object.assign({}, RECIPE.params, { plan: { type: "menu", options: ["bell dissolve", "gong rebuilt"], value: "bell dissolve" } }),
    qualities: {},
    materials: { "metal_bell": { text: "bell", layer: "strike", plan: "bell dissolve", of: "metal" },
      "metal_gong": { text: "gong", layer: "strike", plan: "gong rebuilt", of: "metal" } },
    plan_cards: [
      { name: "bell dissolve", values: { plan: "bell dissolve" },
        qualities: { drift: { ends: ["steady", "restless"], value: 0.5, moves: { ring_ms: [[0, 900], [1, 12000]] } } } },
      { name: "gong rebuilt", values: { plan: "gong rebuilt" },
        qualities: { shimmer: { ends: ["still", "wobbling"], value: 0.5, moves: { wet: [[0, 0], [1, 0.8]] } } } },
    ],
  });
  const m = bufferPanel(recipe);
  const inUse = JSON.parse(JSON.stringify(IN_USE));
  inUse.members[0].values = { plan: "bell dissolve", ring_ms: 900, wet: 0.1 };
  inUse.members[1].values = { plan: "gong rebuilt", ring_ms: 4000, wet: 0.8 };
  sayState(m, inUse);
  const panel = m.ctx.panel;
  const dials = () => panel.qualities.map((q) => [q.name, q.item.value]);
  assert.deepEqual(dials(), [["drift", 0]]);
  assert.equal(panel.candRole, "metal_bell");
  m.ctx.paint();
  const out = click(m, panel.hits.find((h) => h.kind === "option" && h.option === 2));
  assert.deepEqual(out.slice(0, 1), [[0, "panel", "candidate", 2]]);
  assert.deepEqual(dials(), [["shimmer", 1]]);
  assert.equal(panel.currentPlan(), "gong rebuilt");
  assert.equal(panel.candRole, "metal_gong");
  assert.deepEqual(panel.materialRoles(), ["metal_gong"]);
  assert.equal(panel.filesCount(), 1);
  panel.chooseTab("qualities");
  m.ctx.paint();
  assert.ok(rowOf(panel, "shimmer") && !rowOf(panel, "drift"), "the rows drawn are its plan's");
  // a new batch: the candidate already chosen shows the new renders' values
  panel.chooseOption(1);
  const next = JSON.parse(JSON.stringify(inUse));
  next.members[0].values = { plan: "gong rebuilt", ring_ms: 900, wet: 0 };
  next.shown = { seq: 1, option: 1, play: 0 };
  sayState(m, next);
  assert.deepEqual(dials(), [["shimmer", 0]]);
});
