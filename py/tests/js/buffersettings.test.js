// [bachmcp.gui.buffersettings]: the settings panel of a bachmcp.renderer~ / bachmcp.soundrender~
// (GUI_parameters/bachmcp.gui.buffersettings.v8ui.js + bachmcp.gui.buffersettings.model.js), and the patches
// it talks through (patchers/bachmcp.soundrender~.maxpat, bachmcp.bpatcher.gui.buffersettings.maxpat).
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { load, Dict, JS_DIR } = require("./maxmock.js");

const ROOT = path.join(JS_DIR, "..");
const rs = require(path.join(JS_DIR, "GUI_parameters", "bachmcp.gui.buffersettings.model.js"));
const W = 320, H = 1400;   // tall enough that every row shows, unscrolled

function open(globals) {
  return load("bachmcp.gui.buffersettings.v8ui.js", { width: W, height: H, globals });
}
/** The instance answers: a Max dictionary, as bachmcp.python makes one. */
function answer(m, settings, name = "r1") {
  const d = new Dict();
  d.parse(JSON.stringify({ name, settings }));
  m.send("settings", "dictionary", d.name);
}
const sent = (m) => m.out.filter((o) => o[0] === 0).map((o) => o.slice(1));
/** The screen point of a row's value (the panel's own layout, scrolled to the top). */
function rowAt(m, key) {
  const row = m.ctx.layout(W).rows.find((r) => r.spec && r.spec.key === key);
  if (!row) throw new Error(key);
  return [row.v.x + 4, 38 + row.v.y + row.v.h / 2];
}
/** The screen point of a level chip. */
function chipAt(m, key, choice) {
  const c = m.ctx.layout(W).rows.find((r) => r.spec && r.spec.key === key).chips.find((x) => x.choice === choice);
  return [c.x + 2, 38 + c.y + 2];
}
/** The screen point of a header button. */
function buttonAt(m, id) {
  const b = m.ctx.buttons().find((x) => x.id === id);
  return [b.x + 2, 19];
}

test("every setting of settings.py is in the panel, and the patch accepts each one by its name", () => {
  const py = fs.readFileSync(path.join(ROOT, "py", "bach_mcp", "audio_processing", "settings.py"), "utf8");
  const keys = py.match(/^KEYS = \(([\s\S]*?)\)/m)[1].match(/"([a-z_]+)"/g).map((s) => s.slice(1, -1));
  for (const k of keys) assert.ok(rs.BY_KEY[k], `${k} missing from the panel`);
  const patch = JSON.parse(fs.readFileSync(path.join(ROOT, "patchers", "bachmcp.soundrender~.maxpat"), "utf8"));
  const routed = new Set();
  for (const b of patch.patcher.boxes) {
    const t = String(b.box.text || "").split(/\s+/);
    if (t[0] === "routepass" || t[0] === "route") t.slice(1).forEach((w) => routed.add(w));
  }
  for (const s of rs.SPECS) {
    if (s.kind !== "shown") assert.ok(routed.has(s.key), `the patch does not take ${s.key}`);
  }
  assert.ok(routed.has("get_settings"));
});

test("the patch: get_settings asks the runner and the answer goes to the receive named", () => {
  const p = JSON.parse(fs.readFileSync(path.join(ROOT, "patchers", "bachmcp.soundrender~.maxpat"), "utf8")).patcher;
  const byText = (t) => p.boxes.find((b) => b.box.text === t).box.id;
  const cord = (a, ao, b) => p.lines.some((l) => l.patchline.source[0] === a && l.patchline.source[1] === ao && l.patchline.destination[0] === b);
  assert.ok(cord(byText("route get_settings"), 0, byText("t b l")));
  assert.ok(cord(byText("route settings"), 0, byText("prepend settings")));
  assert.ok(cord(byText("prepend settings"), 0, byText("forward")));
  // the runner's lines reach the panel through route settings, nothing else in between
  assert.ok(cord(byText("route settings"), 1, byText("routepass set buffer_state")));
  // a message setting after the runner started: "call buffer_settings <key> ...", the prefix once
  const sub = p.boxes.find((b) => b.box.text === "p manage_send_pass_buffer_settings").box.patcher;
  assert.ok(sub.boxes.some((b) => b.box.text === "prepend call"));
  assert.ok(!sub.boxes.some((b) => b.box.text === "prepend call buffer_settings"));
});

test("the bpatcher: its receive name goes with get_settings, the textedits feed the panel", () => {
  const p = JSON.parse(fs.readFileSync(path.join(ROOT, "patchers", "bachmcp.bpatcher.gui.buffersettings.maxpat"), "utf8")).patcher;
  const texts = p.boxes.map((b) => b.box.text);
  assert.ok(texts.includes("zl.reg #0settings") && texts.includes("r #0settings") && texts.includes("prepend get_settings"));
  const stub = JSON.parse(fs.readFileSync(path.join(ROOT, "patchers", "bachmcp.gui.buffersettings.maxpat"), "utf8")).patcher;
  assert.ok(stub.boxes.some((b) => /replace\.js bachmcp\.bpatcher\.gui\.buffersettings /.test(b.box.text || "")));
  // patcherargs with no argument says nothing: the box would never be replaced
  assert.ok(stub.boxes.some((b) => /^patcherargs \S/.test(b.box.text || "")));
});

test("no top-level name of the box script is one of Max's own globals (v8ui refuses to load it)", () => {
  const code = fs.readFileSync(path.join(JS_DIR, "GUI_parameters", "bachmcp.gui.buffersettings.v8ui.js"), "utf8");
  const names = [...code.matchAll(/^(?:function|const|let|var|class)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]);
  const MAX = ["box", "patcher", "max", "jsarguments", "inlets", "outlets", "inlet", "messagename", "autowatch",
    "mgraphics", "sketch", "editfontsize", "post", "error", "outlet", "Dict", "Task", "File", "Global", "Buffer"];
  for (const n of names) assert.ok(!MAX.includes(n), `${n} is a Max global`);
});

test("words: parsed and typed again, quotes keep a path whole", () => {
  assert.deepEqual(rs.parse('database "/Users/a/my sounds" 12 freesound:3'), ["database", "/Users/a/my sounds", 12, "freesound:3"]);
  assert.equal(rs.unparse(["database", "/Users/a/my sounds"]), 'database "/Users/a/my sounds"');
  const fx = rs.BY_KEY.fx;
  assert.deepEqual(rs.message(fx, []), ["fx", "all"]);
  assert.deepEqual(rs.message(rs.BY_KEY.use_only, []), ["use_only", "none"]);
  assert.equal(rs.display(rs.BY_KEY.use_only, ["/Users/a/b/c/d.wav"]), "…/c/d.wav");
  assert.equal(rs.display(rs.BY_KEY.variety, [0.4]), "0.4");
  assert.equal(rs.dragged(rs.BY_KEY.variations, 6, 3, false), 9);
  assert.equal(rs.dragged(rs.BY_KEY.variations, 6, -100, false), 1);
});

test("asks on start, shows the answer; one-word lists as Max keeps them", () => {
  const m = open();
  m.wait(800);
  assert.deepEqual(sent(m), [["get_settings"]]);
  answer(m, { listen: 0, variations: 6, use_only: "none", database_level: "all", soundfile_sources: ["database", "freesound"] });
  assert.equal(m.ctx.model.answered, true);
  assert.equal(m.ctx.model.name, "r1");
  assert.deepEqual(m.ctx.model.values.listen, [0]);
  assert.deepEqual(m.ctx.model.values.use_only, ["none"]);
});

test("a toggle sends its setting, then asks again", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 0 });
  m.out.length = 0;
  m.ctx.onclick(...rowAt(m, "listen"), 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m), [["listen", 1]]);
  m.flush();
  assert.deepEqual(sent(m)[1], ["get_settings"]);
  assert.deepEqual(m.ctx.model.mine, { listen: [1] });
});

test("a menu, a level chip, a number drag", () => {
  const m = open();
  m.wait(800);
  answer(m, { rubber_band_model: "r2", database_level: "all", variations: 6 });
  m.out.length = 0;
  const rb = rowAt(m, "rubber_band_model");
  m.ctx.onclick(rb[0] + 70, rb[1], 1, 0, 0, 0, 0, 0);   // the second segment, r3
  const [x, y] = rowAt(m, "variations");
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  m.ctx.ondrag(x, y - 4, 1, 0, 0);
  m.ctx.ondrag(x, y - 4, 0, 0, 0);
  assert.deepEqual(sent(m), [["rubber_band_model", "r3"], ["variations", 10]]);
  // the chips: one on, then every one: all
  m.out.length = 0;
  m.ctx.onclick(...chipAt(m, "database_level", "file"), 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m), [["database_level", "file"]]);
});

test("a row of words is edited in the field: Return sets it, empty is none", () => {
  const m = open();
  m.wait(800);
  answer(m, { use_only: ["/a/b.wav", "/my folder"] });
  m.out.length = 0;
  m.ctx.onclick(...rowAt(m, "use_only"), 1, 0, 0, 0, 0, 0);
  assert.deepEqual(m.out.filter((o) => o[0] === 1)[0], [1, "field", "set", '/a/b.wav "/my folder"']);
  m.send("field_text", '/a/b.wav "/my folder" 12');
  assert.deepEqual(sent(m), [["use_only", "/a/b.wav", "/my folder", 12]]);
  m.ctx.onclick(...rowAt(m, "use_only"), 1, 0, 0, 0, 0, 0);
  m.send("field_text", "bang");
  assert.deepEqual(sent(m)[1], ["use_only", "none"]);
});

test("saved: the values set here and the prompt; reopened, they are sent again, then asked", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 0, plans: 1 });
  m.ctx.onclick(...rowAt(m, "listen"), 1, 0, 0, 0, 0, 0);
  m.send("prompt_text", "metal rain, slowly");
  m.send("save");
  const saved = m.embedded[m.embedded.length - 1];
  const again = open();
  again.send("restore", saved[1]);
  again.wait(800);
  assert.deepEqual(again.out[0], [1, "prompt_box", "set", "metal rain, slowly"]);
  assert.deepEqual(sent(again), [["listen", 1], ["get_settings"]]);
  // the prompt goes only when asked
  again.out.length = 0;
  again.ctx.onclick(...buttonAt(again, "prompt"), 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(again), [["prompt", "metal rain, slowly"]]);
});

test("alt-click forgets: not sent again", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 0 });
  m.ctx.onclick(...rowAt(m, "listen"), 1, 0, 0, 0, 0, 0);
  m.ctx.onclick(...rowAt(m, "listen"), 1, 0, 0, 0, 1, 0);
  assert.deepEqual(m.ctx.model.messages(), []);
});

test("a cord out: asked once per new cord, none: not connected", () => {
  const cords = { outputs: [] };
  const m = open({ patcher: { box: { patchcords: cords } } });
  m.wait(800);
  m.out.length = 0;
  m.flush(true);   // the watch: no cord, nothing asked
  assert.deepEqual(sent(m), []);
  cords.outputs = [{ dstobject: { varname: "", getboxattr: () => "bachmcp.renderer~ r1" }, dstinlet: 0 }];
  m.flush(true);
  m.flush(true);
  assert.deepEqual(sent(m), [["get_settings"]]);
  answer(m, {});
  cords.outputs = [];
  m.flush(true);
  assert.equal(m.ctx.model.answered, false);
});

test("it draws", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 1, database_level: ["file", "event"], use_only: "/a/b.wav", variety: 0.5 });
  m.ctx.paint();
  assert.ok(m.ctx.mgraphics.calls.some((c) => c[0] === "show_text" && c[1] === "r1"));
});

test("a group title folds the group, and the fold is saved", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 0 });
  const g = m.ctx.layout(W).rows.find((r) => r.kind === "group" && r.title === "Options");
  m.ctx.onclick(20, 38 + g.y + 5, 1, 0, 0, 0, 0, 0);
  assert.ok(!m.ctx.layout(W).rows.some((r) => r.spec && r.spec.key === "listen"));
  m.send("save");
  const again = open();
  again.send("restore", m.embedded[m.embedded.length - 1][1]);
  assert.ok(!again.ctx.layout(W).rows.some((r) => r.spec && r.spec.key === "listen"));
});

test("narrow: the name above its value; every row still has a value place inside the box", () => {
  const m = open();
  for (const w of [220, 320, 600]) {
    for (const r of m.ctx.layout(w).rows.filter((x) => x.kind === "row")) {
      assert.ok(r.v.x >= 0 && r.v.x + r.v.w <= w, `${r.spec.key} at ${w}`);
      if (w < 280 && r.spec.kind !== "levels") assert.ok(r.v.y > r.ly - 2, `${r.spec.key}: value under its name`);
    }
  }
});

test("the bpatcher resized: the prompt, the panel and the field are laid out again", () => {
  const placed = {};
  const named = (n) => ({ setboxattr: (a, ...r) => { placed[n] = r; } });
  const bp = { rect: [10, 10, 410, 610], getboxattr: () => [0, 0, 0, 0] };
  const m = open({ patcher: { box: bp, getnamed: named }, box: named("panel") });
  m.ctx.arrange();
  assert.deepEqual(placed.prompt_box, [0, 0, 400, 120]);
  assert.deepEqual(placed.field, [0, 574, 400, 26]);
  assert.deepEqual(placed.panel, [0, 124, 400, 446]);
  bp.rect = [10, 10, 310, 410];
  m.ctx.arrange();
  assert.deepEqual(placed.field, [0, 374, 300, 26]);
});

test("outside paint Max cannot measure text: hover and clicks still work, with the widths of the last paint", () => {
  const m = open();
  m.wait(800);
  answer(m, { listen: 0 });
  m.ctx.paint();
  const g = m.ctx.mgraphics;
  const real = g.text_measure;
  let outside = 0;   // as in Max: no jgraphics context in onidle / onclick
  g.text_measure = () => { outside += 1; return null; };
  const [x, y] = rowAt(m, "listen");
  assert.doesNotThrow(() => m.ctx.onidle(x, y));
  m.out.length = 0;
  m.ctx.onclick(x, y, 1, 0, 0, 0, 0, 0);
  assert.deepEqual(sent(m), [["listen", 1]]);
  assert.equal(outside, 0, "mgraphics measured outside paint");
  g.text_measure = real;
});
