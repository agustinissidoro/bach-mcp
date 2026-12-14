/*
bachmcp.gui.buffersettings.v8ui.js — the settings panel of [bachmcp.gui.buffersettings] (v8ui).

It lives in patchers/bachmcp.bpatcher.gui.buffersettings.maxpat, between two [textedit]s: the prompt
above it, the field below it (where a setting made of words is typed). The model is
bachmcp.gui.buffersettings.model.js.

Connect the bpatcher's outlet to a [bachmcp.renderer~] or a [bachmcp.soundrender~]: the panel asks it
for its settings (get_settings <reply>: the bpatcher adds its own [receive] name) as soon as the cord
is there, and shows what the instance holds now, whatever set it (typed @attributes, messages, this
panel). Every change here goes out at once as the setting's own message (listen 1, use_only ...,
variations 6) and the panel asks again, so what it shows is what the runner took (a refused value
comes back as it was, and the Max console says why).

The mouse:
  click         a toggle flips, a menu segment is chosen, a level chip turns on or off;
                a row of words (sources, use_only, fx ...) opens it in the field below: type,
                Return sets it (nothing typed: none; paths with spaces in "quotes"; files can be
                dropped into the field)
  drag          a number, up and down (shift: finer); double-click to type it in the field
  alt-click     a row set here is forgotten (not sent again on reopening; nothing changes now)
  wheel         scrolls
  a group title folds or unfolds the group (saved with the patch)
  header        send prompt (the prompt above, as prompt <text>), run (bang), get (ask again)
The footer says what the row under the pointer is and what it takes. Rows that matter only when
another is on (freesound candidates, use only recursive) are dimmed while it is off.

Resize the bpatcher: the prompt (a fifth of the height), this panel and the field follow it; under
280 px wide a row's name goes above its value.

A dot before a name marks a value set here (mine); orange when the instance holds something else
(refused, or another instance).

Saved with the patch: the values set here, the prompt, and the last values seen. On reopening the
values set here are sent again (the instance keeps them over its typed @attributes), then asked for:
no need to retype the object. The prompt is never sent by itself.

In:  settings dictionary <name>   the instance's answer ({name, settings: {key: words}})
     field_text <text>            the field's Return;  prompt_text <text>  the prompt as typed
     get (or bang)                ask again;  push  send every value set here again
Out: 0  to the instance: <setting> <words...>, prompt <text>, bang, get_settings
     1  to the textedits: field set <text> | field select | prompt_box set <text> | prompt_box bang
*/

autowatch = 1;
inlets = 1;
outlets = 2;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

setinletassist(0, "settings dictionary <name> (the instance's answer), field_text, prompt_text, get, push");
setoutletassist(0, "to the instance: <setting> <words>, prompt <text>, bang, get_settings");
setoutletassist(1, "to the textedits: field ..., prompt_box ...");

const rs = (() => {
  try {
    return require("bachmcp.gui.buffersettings.model.js");
  } catch (e) {
    error(`bachmcp.gui.buffersettings: bachmcp.gui.buffersettings.model.js not found (${e})\n`);
    return null;
  }
})();

var model = rs ? new rs.Model() : null;   // var: a test reads it
const me = this;   // the box's patcher (the bpatcher's) for cords()

let scroll = 0;
let editing = "";        // the setting the field edits now
let drag = null;         // {key, y, start}
let lit = "";            // a header button clicked, lit for a moment
let pendingPrompt = false;
let lastSig;             // the cords out of the bpatcher, as last seen
let tries = 0;           // asks without an answer, when cords cannot be read

// ── Talking to the instance ────────────────────────────────────────────── //

function send(msg) {
  if (msg && msg.length) outlet(0, msg);
}
send.local = 1;

function ask() {
  outlet(0, "get_settings");
}
ask.local = 1;

const askSoon = new Task(() => ask());
function askLater() {
  askSoon.cancel();
  askSoon.schedule(400);
}
askLater.local = 1;

function emit(msg) {
  if (!msg) return;
  send(msg);
  askLater();
  mgraphics.redraw();
}
emit.local = 1;

function get() { ask(); }
function bang() { ask(); }

function push() {
  if (!model) return;
  const all = model.messages();
  for (const m of all) send(m);
  if (all.length) askLater();
}

/** settings dictionary <name>: the instance's answer. */
function settings(kind, name) {
  if (!model) return;
  const dictName = kind === "dictionary" ? name : kind;
  let data;
  try {
    data = JSON.parse(new Dict(String(dictName)).stringify());
  } catch (e) {
    return;
  }
  if (model.answer(data)) {
    tries = 0;
    mgraphics.redraw();
  }
}

function field_text(...words) {
  if (!model || !editing) return;
  const key = editing;
  editing = "";
  if (words.length === 1 && String(words[0]) === "bang") words = [];   // an empty field
  outlet(1, "field", "set", "");
  emit(model.enter(key, words.join(" ")));
}

function prompt_text(...words) {
  if (!model) return;
  model.prompt = words.length === 1 && String(words[0]) === "bang" ? "" : words.join(" ");
  if (pendingPrompt) sendPrompt();
}

function sendPrompt() {
  pendingPrompt = false;
  const text = model.prompt.trim();
  if (text) send(["prompt", text]);
}
sendPrompt.local = 1;

// ── The cord: ask as soon as one goes out ──────────────────────────────── //

/** What the bpatcher's outlet is connected to, as a string ("" none), or null when Max cannot say. */
function cords() {
  try {
    const box = me.patcher && me.patcher.box;
    if (!box || !box.patchcords) return null;
    return box.patchcords.outputs.map((c) => {
      const o = c.dstobject;
      let t = "";
      try { t = String(o.getboxattr("text") || ""); } catch (e) { t = String(o.maxclass || ""); }
      return `${o.varname || ""}:${c.dstinlet}:${t}`;
    }).join("|");
  } catch (e) {
    return null;
  }
}
cords.local = 1;

const watch = new Task(() => {
  const sig = cords();
  if (sig === null) {                       // cannot see cords: ask until an answer comes
    if (!model.answered && tries < 40) { tries++; ask(); }
    return;
  }
  if (sig === lastSig) return;
  lastSig = sig;
  if (sig) ask();
  else { model.answered = false; mgraphics.redraw(); }
});
watch.interval = 1500;

const start = new Task(() => {
  if (!model) return;
  if (model.prompt) outlet(1, "prompt_box", "set", model.prompt);
  for (const m of model.messages()) send(m);   // the values set here, over the typed @attributes
  ask();
  watch.repeat();
});
start.schedule(800);

// ── Layout ─────────────────────────────────────────────────────────────── //

const FONT = "Arial";
const PAD = 12;          // the margins
const HEAD = 38;         // the header: the instance, the buttons
const FOOT = 24;         // the footer: what the row under the pointer is
const GROUP = 30;        // a group's title
const ROW = 28;          // a row
const CHIP = 22;         // a level chip
const NARROW = 280;      // under this width a row's name goes above its value
const SIZE = 12;         // the text
const C = {
  bg: [0.105, 0.11, 0.12, 1], head: [0.14, 0.145, 0.16, 1], text: [0.9, 0.91, 0.93, 1], label: [0.68, 0.7, 0.74, 1],
  dim: [0.45, 0.46, 0.5, 1], group: [0.55, 0.68, 0.85, 1], line: [0.17, 0.175, 0.19, 1], field: [0.16, 0.165, 0.18, 1],
  hover: [0.135, 0.14, 0.155, 1], editing: [0.14, 0.18, 0.24, 1], accent: [0.35, 0.7, 0.95, 1], on: [0.3, 0.62, 0.9, 1],
  off: [0.26, 0.27, 0.29, 1], warn: [0.95, 0.6, 0.25, 1], ok: [0.35, 0.8, 0.45, 1], button: [0.2, 0.205, 0.225, 1],
  lit: [0.3, 0.45, 0.6, 1], knob: [0.95, 0.95, 0.97, 1], bar: [0.3, 0.31, 0.34, 1],
};
/** Rows that matter only when another is on: dimmed while it is off (or none). */
const DEPENDS = { freesound_candidates: "freesound", freesound_write_with_preview: "freesound", use_only_recursive: "use_only" };
const KIND_HINT = { bool: "click to switch", int: "drag up or down (shift: finer), double-click to type",
  float: "drag up or down (shift: finer), double-click to type", menu: "click for the next", levels: "click a level; none lit: all",
  shown: "the object's argument", words: "click to edit below", text: "click to edit below" };

let folded = {};         // group title -> true when folded (saved with the patch)
let hover = "";          // the row (or group) under the pointer

/** A setting's name as shown: its words. */
function labelOf(key) {
  return key.replace(/_/g, " ");
}
labelOf.local = 1;

/** Text width. Max measures only while painting (outside paint, e.g. in
    onidle or onclick, text_measure has no context and returns null), so
    widths measured in paint are kept and reused by the mouse handlers;
    a string never painted yet gets an estimate. */
const widths = new Map();
function measure(s, size) {
  const z = size || SIZE;
  const k = `${z}|${s}`;
  let m = null;
  if (painting) {
    try {
      mgraphics.select_font_face(FONT);
      mgraphics.set_font_size(z);
      m = mgraphics.text_measure(String(s));
    } catch (e) {
      m = null;
    }
  }
  if (m && typeof m[0] === "number") {
    if (widths.size > 4000) widths.clear();
    widths.set(k, m[0]);
    return m[0];
  }
  if (widths.has(k)) return widths.get(k);
  return String(s).length * z * 0.56;
}
measure.local = 1;

/** Off: a row whose DEPENDS setting is off or none. */
function inactive(key) {
  const on = DEPENDS[key];
  if (!on || !model.values[on]) return false;
  const v = rs.plain(rs.BY_KEY[on], model.values[on]);
  return !v.length || (rs.BY_KEY[on].kind === "bool" && !Number(v[0]));
}
inactive.local = 1;

/**
 * Every group and row with its places, in content coordinates (before scrolling):
 * [{kind: "group", y, h, title} | {kind: "row", y, h, spec, lx, ly, v: {x, y, w, h}, chips?}], and the height.
 * Wide: the name left, the value right of a column as wide as the longest name; narrow: the name above.
 */
function layout(w) {
  const narrow = w < NARROW;
  let longest = 0;
  for (const s of rs.SPECS) longest = Math.max(longest, measure(labelOf(s.key)));
  const col = narrow ? PAD + 8 : Math.round(Math.min(Math.max(longest + 2 * PAD + 6, 120), w * 0.5));
  const vw = w - col - PAD - 4;   // 4: the scroll bar
  const rows = [];
  let y = 4;
  for (const [title, list] of rs.GROUPS) {
    rows.push({ kind: "group", y, h: GROUP, title });
    y += GROUP;
    if (folded[title]) continue;
    for (const [key] of list) {
      const spec = rs.BY_KEY[key];
      const top = narrow ? 18 : 0;   // the name's line, above the value
      if (spec.kind === "levels") {   // the chips on their own line(s) under the name, the whole width
        const x0 = PAD + 8, cwide = w - x0 - PAD - 4;
        const per = Math.max(1, Math.min(spec.choices.length, Math.floor((cwide + 4) / 42)));
        const lines = Math.ceil(spec.choices.length / per);
        const cw = (cwide - (per - 1) * 4) / per;
        const chips = spec.choices.map((c, i) => ({ choice: c, x: x0 + (i % per) * (cw + 4),
          y: y + 22 + Math.floor(i / per) * (CHIP + 4), w: cw, h: CHIP }));
        const h = 22 + lines * (CHIP + 4) + 6;
        rows.push({ kind: "row", y, h, spec, lx: x0, ly: y + 15, v: { x: x0, y: y + 22, w: cwide, h: h - 28 }, chips });
        y += h;
      } else {
        const h = ROW + top;
        rows.push({ kind: "row", y, h, spec, lx: PAD + 8, ly: y + (narrow ? 13 : ROW / 2 + 4), v: { x: col, y: y + top + 4, w: vw, h: ROW - 8 } });
        y += h;
      }
    }
    y += 6;   // air under a group
  }
  return { rows, height: y };
}
layout.local = 1;

function body() {
  const [w, h] = mgraphics.size;
  return { x: 0, y: HEAD, w, h: Math.max(0, h - HEAD - FOOT) };
}
body.local = 1;

function clampScroll(height) {
  const b = body();
  scroll = Math.max(0, Math.min(scroll, Math.max(0, height - b.h)));
}
clampScroll.local = 1;

/** The header buttons: [{id, label, x, w}], from the right, as wide as their words. */
function buttons() {
  const [w] = mgraphics.size;
  const out = [];
  let x = w - PAD;
  for (const [id, label] of [["get", "get"], ["run", "run"], ["prompt", "send prompt"]]) {
    const bw = Math.round(measure(label) + 20);
    x -= bw;
    out.push({ id, label, x, w: bw });
    x -= 6;
  }
  return out;
}
buttons.local = 1;

/** The group or row under (x, y), and the chip if any: {row, chip} or null. */
function hit(x, y) {
  const b = body();
  if (y < b.y || y > b.y + b.h) return null;
  const yy = y - b.y + scroll;
  const row = layout(b.w).rows.find((r) => yy >= r.y && yy < r.y + r.h);
  if (!row) return null;
  if (row.chips) {
    const chip = row.chips.find((c) => x >= c.x && x <= c.x + c.w && yy >= c.y && yy <= c.y + c.h);
    return { row, chip: chip ? chip.choice : "" };
  }
  return { row, chip: "" };
}
hit.local = 1;

// ── Drawing ────────────────────────────────────────────────────────────── //

function rgba(c, alpha) { mgraphics.set_source_rgba(c[0], c[1], c[2], alpha === undefined ? c[3] : alpha); }
rgba.local = 1;

function fillRect(x, y, w, h, c, r, alpha) {
  rgba(c, alpha);
  if (r) mgraphics.rectangle_rounded(x, y, w, h, r, r);
  else mgraphics.rectangle(x, y, w, h);
  mgraphics.fill();
}
fillRect.local = 1;

function text(s, x, y, c, size, alpha) {
  rgba(c, alpha);
  mgraphics.select_font_face(FONT);
  mgraphics.set_font_size(size || SIZE);
  mgraphics.move_to(x, y);
  mgraphics.show_text(String(s));
}
text.local = 1;

/** s cut to fit width px, with an ellipsis. */
function fit(s, width, size) {
  s = String(s);
  if (measure(s, size) <= width) return s;
  while (s.length > 1 && measure(s + "…", size) > width) s = s.slice(0, -1);
  return s + "…";
}
fit.local = 1;

function same(a, b) {
  return JSON.stringify(rs.atoms(a).map(String)) === JSON.stringify(rs.atoms(b).map(String));
}
same.local = 1;

function dot(x, y, r, c) {
  rgba(c);
  mgraphics.arc(x, y, r, 0, Math.PI * 2);
  mgraphics.fill();
}
dot.local = 1;

/** A row, its content top at dy (the body's top less the scroll). */
/** A menu's segment width, and the choice under x (null: none). */
function menuWidth(spec, row) {
  return Math.min(64, (row.v.w - (spec.choices.length - 1) * 4) / spec.choices.length);
}
menuWidth.local = 1;

function menuChoice(spec, row, x) {
  const i = Math.floor((x - row.v.x) / (menuWidth(spec, row) + 4));
  return i >= 0 && i < spec.choices.length ? spec.choices[i] : null;
}
menuChoice.local = 1;

function paintRow(row, dy, w) {
  const spec = row.spec;
  const y = row.y + dy;
  const words = model.values[spec.key];
  const known = words !== undefined;
  const off = inactive(spec.key);
  const a = off ? 0.45 : 1;   // a dimmed row
  if (editing === spec.key) fillRect(4, y + 1, w - 8, row.h - 2, C.editing, 4);
  else if (hover === spec.key) fillRect(4, y + 1, w - 8, row.h - 2, C.hover, 4);
  if (Object.prototype.hasOwnProperty.call(model.mine, spec.key)) {
    dot(PAD, row.ly + dy - 4, 2.5, same(model.mine[spec.key], words) ? C.accent : C.warn);
  }
  const labelWidth = spec.kind === "levels" || row.v.x <= row.lx ? w - row.lx - PAD : row.v.x - row.lx - 8;
  text(fit(labelOf(spec.key), labelWidth), row.lx, row.ly + dy, spec.kind === "shown" ? C.dim : C.label, SIZE, a);
  const v = { x: row.v.x, y: row.v.y + dy, w: row.v.w, h: row.v.h };
  if (spec.kind === "bool") {
    const on = known && Number(rs.atoms(words)[0]);
    const sw = 34;
    fillRect(v.x, v.y, sw, v.h, known ? (on ? C.on : C.off) : C.line, v.h, a);
    dot(on ? v.x + sw - v.h / 2 : v.x + v.h / 2, v.y + v.h / 2, v.h / 2 - 3, C.knob);
    text(known ? (on ? "on" : "off") : "…", v.x + sw + 8, v.y + v.h / 2 + 4, known ? C.label : C.dim, 11, a);
  } else if (spec.kind === "menu") {
    const cw = menuWidth(spec, row);
    spec.choices.forEach((c, i) => {
      const on = known && String(rs.atoms(words)[0]) === c;
      const x = v.x + i * (cw + 4);
      fillRect(x, v.y, cw, v.h, on ? C.on : C.button, 4, a);
      text(c, x + (cw - measure(c)) / 2, v.y + v.h / 2 + 4, C.text, SIZE, a);
    });
  } else if (spec.kind === "levels") {
    const on = known ? rs.plain(spec, words).map(String) : [];
    for (const c of row.chips) {
      const lit = known && (on.length === 0 || on.includes(c.choice));
      const cy = c.y + dy;
      fillRect(c.x, cy, c.w, c.h, lit ? C.on : C.button, 4, on.length === 0 && lit ? 0.55 : a);
      const t = fit(c.choice, c.w - 8, 11);
      text(t, c.x + (c.w - measure(t, 11)) / 2, cy + c.h / 2 + 4, C.text, 11, a);
    }
  } else {
    const shown = known ? rs.display(spec, words) : "…";
    const blank = !known || shown === "none" || shown === "all" || shown === "—";
    if (spec.kind !== "shown") fillRect(v.x, v.y, v.w, v.h, C.field, 4, a);
    const pad = spec.kind === "shown" ? 0 : 8;
    text(fit(shown, v.w - 2 * pad), v.x + pad, v.y + v.h / 2 + 4, spec.kind === "shown" || blank ? C.dim : C.text, SIZE, a);
  }
}
paintRow.local = 1;

function paintGroup(row, dy, w) {
  const y = row.y + dy;
  if (hover === "group:" + row.title) fillRect(4, y + 2, w - 8, row.h - 4, C.hover, 4);
  const arrow = folded[row.title] ? "▸" : "▾";
  text(arrow, PAD - 2, y + row.h / 2 + 5, C.group, 11);
  text(row.title.toUpperCase(), PAD + 12, y + row.h / 2 + 4, C.group, 10);
  const list = rs.GROUPS.find((g) => g[0] === row.title)[1];
  const mine = list.filter(([k]) => Object.prototype.hasOwnProperty.call(model.mine, k)).length;
  const tx = PAD + 18 + measure(row.title.toUpperCase(), 10);
  if (mine) text(`${mine} set here`, tx, y + row.h / 2 + 4, C.dim, 10);
  fillRect(tx + (mine ? measure(`${mine} set here`, 10) + 8 : 0), y + row.h / 2, Math.max(0, w - PAD - tx - (mine ? measure(`${mine} set here`, 10) + 8 : 0)), 1, C.line);
}
paintGroup.local = 1;

/** Max draws, and so measures, only inside paint: everywhere else a call to
    mgraphics prints "no jgraphics context". */
let painting = false;
function paint() {
  painting = true;
  try {
    draw();
  } finally {
    painting = false;
  }
}
draw.local = 1;
function draw() {
  const [w, h] = mgraphics.size;
  fillRect(0, 0, w, h, C.bg);
  if (!model) {
    text("bachmcp.gui.buffersettings.model.js not found (see the Max console)", PAD, 20, C.warn);
    return;
  }
  const b = body();
  const lay = layout(w);
  clampScroll(lay.height);
  const dy = b.y - scroll;
  for (const row of lay.rows) {
    if (row.y + dy + row.h < b.y || row.y + dy > b.y + b.h) continue;
    if (row.kind === "group") paintGroup(row, dy, w);
    else paintRow(row, dy, w);
  }
  // the scroll bar, when there is more than shows
  if (lay.height > b.h) {
    const bh = Math.max(24, b.h * b.h / lay.height);
    const by = b.y + (b.h - bh) * scroll / (lay.height - b.h);
    fillRect(w - 5, by, 3, bh, C.bar, 1.5);
  }
  // the header, over the rows
  fillRect(0, 0, w, HEAD, C.head);
  dot(PAD + 4, HEAD / 2, 4, model.answered ? C.ok : C.off);
  const bs = buttons();
  const title = model.answered ? model.name || "(no name)" : model.name ? `${model.name} · not connected` : "not connected";
  text(fit(title, bs[bs.length - 1].x - PAD - 26, 13), PAD + 16, HEAD / 2 + 5, model.answered ? C.text : C.dim, 13);
  for (const bt of bs) {
    fillRect(bt.x, 8, bt.w, HEAD - 16, lit === bt.id ? C.lit : C.button, 5);
    text(bt.label, bt.x + 10, HEAD / 2 + 4, C.text);
  }
  // the footer: the field's setting, else the row under the pointer
  fillRect(0, h - FOOT, w, FOOT, C.head);
  const key = editing || (hover && !hover.startsWith("group:") ? hover : "");
  const spec = key && rs.BY_KEY[key];
  let foot = "alt-click a row: not sent again on reopening";
  if (editing) foot = `${labelOf(editing)}: ${spec.hint || "type a value"} — Return sets it`;
  else if (spec) foot = `${labelOf(key)}: ${spec.hint || KIND_HINT[spec.kind] || ""}`;
  text(fit(foot, w - 2 * PAD, 11), PAD, h - FOOT / 2 + 4, editing ? C.accent : C.dim, 11);
}

// ── The mouse ──────────────────────────────────────────────────────────── //

const unlight = new Task(() => { lit = ""; mgraphics.redraw(); });

function beginField(key) {
  editing = key;
  outlet(1, "field", "set", model.fieldText(key));
  outlet(1, "field", "select");
  mgraphics.redraw();
}
beginField.local = 1;

function onclick(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!model) return;
  drag = null;
  if (y < HEAD) {
    const bt = buttons().find((b) => x >= b.x && x <= b.x + b.w);
    if (!bt) return;
    lit = bt.id;
    unlight.schedule(200);
    if (bt.id === "get") ask();
    else if (bt.id === "run") send(["bang"]);
    else if (bt.id === "prompt") {
      pendingPrompt = true;
      outlet(1, "prompt_box", "bang");      // the prompt as typed comes back as prompt_text, then goes
      if (pendingPrompt) sendPrompt();       // (or goes now with the text kept)
    }
    mgraphics.redraw();
    return;
  }
  const at = hit(x, y);
  if (!at) return;
  if (at.row.kind === "group") {
    folded[at.row.title] = !folded[at.row.title];
    mgraphics.redraw();
    return;
  }
  const spec = at.row.spec;
  if (option) {
    model.forget(spec.key);
    mgraphics.redraw();
    return;
  }
  if (spec.kind === "menu") emit(model.set(spec.key, [menuChoice(spec, at.row, x) || spec.choices[0]]));
  else if (spec.kind === "bool") emit(model.click(spec.key));
  else if (spec.kind === "levels") { if (at.chip) emit(model.click(spec.key, at.chip)); }
  else if (spec.kind === "int" || spec.kind === "float") {
    const now = Number(rs.atoms(model.values[spec.key])[0]);
    drag = { key: spec.key, y, start: Number.isFinite(now) ? now : spec.min, moved: false };
  } else if (spec.kind === "words" || spec.kind === "text") beginField(spec.key);
}
onclick.local = 1;

function ondrag(x, y, button, cmd, shift) {
  if (!model || !drag) return;
  const spec = rs.BY_KEY[drag.key];
  if (button) {
    const v = rs.dragged(spec, drag.start, drag.y - y, Boolean(shift));
    if (drag.y !== y) drag.moved = true;
    model.values[drag.key] = [v];
    mgraphics.redraw();
    return;
  }
  const done = drag;
  drag = null;
  if (done.moved) emit(model.set(done.key, model.values[done.key]));
}
ondrag.local = 1;

function ondblclick(x, y) {
  if (!model) return;
  const at = hit(x, y);
  if (at && at.row.kind === "row" && (at.row.spec.kind === "int" || at.row.spec.kind === "float")) beginField(at.row.spec.key);
}
ondblclick.local = 1;

function onwheel(x, y, dx, dy) {
  scroll -= dy * 40;
  mgraphics.redraw();
}
onwheel.local = 1;

function onidle(x, y) {
  if (!model) return;
  const at = hit(x, y);
  const now = !at ? "" : at.row.kind === "group" ? "group:" + at.row.title : at.row.spec.key;
  if (now !== hover) { hover = now; mgraphics.redraw(); }
}
onidle.local = 1;

function onidleout() {
  if (hover) { hover = ""; mgraphics.redraw(); }
}
onidleout.local = 1;

function onresize() {
  mgraphics.redraw();
}
onresize.local = 1;

// ── The bpatcher's size: the prompt, this panel and the field follow it ── //

let lastFrame = "";
let lastRects = { patching: "", presentation: "" };

/** The bpatcher's size [w, h], from the rect that changed last (patching or presentation), or null. */
function frameSize() {
  const bp = me.patcher && me.patcher.box;
  if (!bp) return null;
  let patching = null, presentation = null;
  try { const r = bp.rect; patching = [r[2] - r[0], r[3] - r[1]]; } catch (e) { patching = null; }
  try { const r = bp.getboxattr("presentation_rect"); presentation = r && r.length === 4 ? [r[2], r[3]] : null; } catch (e) { presentation = null; }
  const p = JSON.stringify(patching), q = JSON.stringify(presentation);
  const changed = q !== lastRects.presentation && lastRects.presentation !== "" ? presentation
    : p !== lastRects.patching ? patching : (lastRects.used || patching);
  lastRects = { patching: p, presentation: q, used: changed };
  return changed && changed[0] > 0 && changed[1] > 0 ? changed : null;
}
frameSize.local = 1;

function place(o, rect) {
  if (!o) return;
  try { o.setboxattr("presentation_rect", rect[0], rect[1], rect[2], rect[3]); } catch (e) { /* not in this Max */ }
}
place.local = 1;

/** The prompt on top (a fifth of the height, 56..160 px), this panel, the field at the bottom. */
function arrange() {
  const size = frameSize();
  if (!size) return;
  const [w, h] = size;
  const key = `${w}x${h}`;
  if (key === lastFrame) return;
  lastFrame = key;
  const promptH = Math.round(Math.min(160, Math.max(56, h * 0.2)));
  const fieldH = 26, gap = 4;
  let prompt = null, field = null;
  try { prompt = me.patcher.getnamed("prompt_box"); field = me.patcher.getnamed("field"); } catch (e) { return; }
  place(prompt, [0, 0, w, promptH]);
  place(me.box, [0, promptH + gap, w, Math.max(80, h - promptH - fieldH - 2 * gap)]);
  place(field, [0, h - fieldH, w, fieldH]);
}
arrange.local = 1;

const follow = new Task(() => arrange());
follow.interval = 300;
follow.repeat();

// ── Saved with the patch ───────────────────────────────────────────────── //

function save() {
  if (model) embedmessage("restore", JSON.stringify(Object.assign(model.snapshot(), { folded })));
}

function restore(textIn) {
  if (!model) return;
  let s;
  try {
    s = JSON.parse(String(textIn));
  } catch (e) {
    return;
  }
  model.restore(s);
  folded = s && s.folded && typeof s.folded === "object" ? s.folded : {};
  mgraphics.redraw();
}
