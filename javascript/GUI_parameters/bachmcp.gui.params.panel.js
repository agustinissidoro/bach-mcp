/*
bachmcp.gui.params.panel.js
---------------------------
The Panel: a title row (the algorithm, its type, bypass and the "auto dump" toggle,
sent as "auto_dump 1|0", on by default), under it the algorithm's description when
its file has one (the spec's description: the // comment that opens the file),
wrapped on up to DESCRIPTION_LINES lines, then the sections.
Left of the type, one animated icon follows the instance's prompt (setPrompt).
Drags land on each slider's grid; alt lets one through. Pitch cards toggle ½ | ¼ | free ("snap 0|1|3"), time cards 100ms | 10ms | free; a transformer adds its source card:
capture and the source mode as two
segments, non-destructive (the source is held; every output starts again from
it) or destructive (every score at the runner's inlet becomes the source), sent
as "source_mode 1|0". A selector has the same card, and under the mode
two more segments, whole score | selection only (sent as "dump_selection_only 0|1"). "Parameters": one card each, its name and value above its
control. A status line closes the panel.

A parameter's description (its spec's "description": how it changes the result) shows
in a tooltip when the pointer rests on the parameter's name for TIP_DELAY ms; a click
hides it until the pointer leaves that name.

"Presets" (every type but a synth or an fx, once an algorithm is loaded): ten slots,
as the preset object: click recalls, shift-click saves, option-click removes, sent
as "preset <n> recall|save|remove". The runner keeps them in the algorithm's file
and answers "presets <current> <stored...>" (setPresets): the panel only shows that.

A synth or an fx (gen~: it makes sound) has its own look: its sliders are knobs
(elements' Knob: same messages), in a grid of cards before the toggles and menus;
mute in the title row ("mute 0|1"), and bypass for an fx only; no auto dump, no
source row, no snap toggles. gen~ takes numbers only: a menu shows its words and
sends the index of the chosen one, from 0 ("param shape 1").

Size: a bigger panel draws its parameters bigger (layout: the scale grows with
the width past M.baseWidth, up to M.maxScale, as long as the height still holds
it), and height left over goes to lists and curves (up to M.tallGrow times taller).
The rest (title row, buttons, section headers, status line) grows only
M.chromeGrow as much: the parameters are what a bigger panel is for.
Bigger controls are more precise: the elements mark finer steps and show free
values to the pixel (see bachmcp.gui.params.elements.js).

The Panel turns mouse gestures into "param <name> <value...>" messages for a runner
(runners/) and gives its state to be saved with the patch (snapshot, restore).
The presets are not part of it: they are in the algorithm's file.

Drawn by bachmcp.gui.params.v8ui.js. Kept in ECMAScript 5 with `exports` only,
so it also loads in the legacy engine and in Node (the tests draw it on a mock).
*/
"use strict";

// Max finds a file by its name, on the search path; Node by where it is.
function need(name) {
  try {
    return require(name);
  } catch (e) {
    return require("./" + name);
  }
}

var base = need("bachmcp.gui.params.base.js");
var elements = need("bachmcp.gui.params.elements.js");
var THEME = base.THEME,
  M = base.M,
  scaled = base.scaled,
  scaleFor = base.scaleFor,
  clamp = base.clamp,
  copy = base.copy,
  same = base.same,
  inside = base.inside,
  box = base.box,
  rounded = base.rounded,
  label = base.label,
  outline = base.outline,
  dot = base.dot,
  color = base.color,
  clipTo = base.clipTo,
  unclip = base.unclip;
var makeElement = elements.makeElement;
var buffer = need("bachmcp.gui.params.buffer.js");

// The algorithm's type (the spec's type), as the runner says it.
var TYPES = { generator: true, transformer: true, selector: true, fx: true, synth: true, buffer: true };
// The types that make sound (gen~): their own look (see place).
var AUDIO = { fx: true, synth: true };
// The types drawn with dials instead of sliders: gen~'s and a buffer's (bachmcp.gui.params.buffer.js).
var KNOBS = { fx: true, synth: true, buffer: true };
// Panels saved before the spec said type: their kind.
var TYPE_OF_KIND = { producer: "generator", transformer: "transformer", selector: "selector" };

function Panel() {
  this.name = "";  // set_name: shown while no algorithm is loaded; kept by clear
  this.type = "";  // set_type: the base layout while no algorithm is loaded; kept by clear
  this.prompt = { stage: "", detail: "", at: 0 };  // the prompt's progress (setPrompt); kept by clear
  this.clear();
}

/** The instance's name, drawn while no algorithm is loaded. */
Panel.prototype.setName = function (name) {
  var next = name === undefined || name === null ? "" : String(name);
  if (next === this.name) return false;
  this.name = next;
  return !this.title;
};

Panel.prototype.clear = function () {
  this.title = "";
  this.description = "";  // one line on what the algorithm does: the comment that opens its file
  this.path = "";
  // this.source = null;  // transformers: {notes, from}. Commented out for now: the panel does not show the source
  this.items = [];
  this.rows = [];
  this.state = { kind: "", text: "" };
  this.width = 0;
  this.active = null;
  this.places = null;
  this.hover = null;
  this.tip = null;  // the tooltip: { name, at } (at: when the pointer came on the name; null after a click)
  this.snap = true;  // drags snap to each element's grid; alt inverts it for one gesture
  this.sourceMode = "nondestructive";  // transformers: or "destructive" (see the runner)
  this.involutive = false;  // selectors: sel (false) or select (true)
  this.selectionOnly = true;  // selectors: dump_selection_only
  this.bypass = false;
  this.autoDump = true;  // "auto_dump 1|0": every change outputs a score (the runner's default); a buffer: off
  this.autoDumpChosen = false;  // the toggle clicked (kept with the patch): a buffer then keeps it as set
  this.mute = false;  // synth and fx: "mute 0|1"
  this.withinSelection = false;  // process_only_selection
  this.pitchSnap = 3;  // the output's pitches: 0 semitones, 1 quarter tones, 3 free
  this.timeSnap = 0;   // time sliders: 0 their own grid, 1 100 ms, 2 10 ms
  this.presets = { current: 0, stored: {} };  // as the runner says (setPresets)
  this.pressed = null;   // the button last clicked: {rect, at}, lit for PRESS_MS (see press)
  this.autoFit = true;   // the panel's height follows its content, up to VIEW_MAX (autosize 0: the box decides)
  this.clearBuffer();  // a buffer's qualities, layers, files in use, plans
};

var PRESS_MS = 320;      // a clicked button stays lit this long
var VIEW_MAX = 330;      // the most height (at chrome 1) the scrolling part of a panel takes: more scrolls

/** A click on a button: lit for PRESS_MS (the v8ui redraws once it is over). r: its rectangle. */
Panel.prototype.press = function (r, text) {
  if (!r) return;
  this.pressed = { x: r.x, y: r.y, w: r.w, h: r.h, at: this.clock(), text: text || "" };
};

/** The ms the lit button has left (0: none lit). */
Panel.prototype.pressWait = function () {
  if (!this.pressed) return 0;
  var left = PRESS_MS - (this.clock() - this.pressed.at);
  if (left <= 0) {
    this.pressed = null;
    return 0;
  }
  return left;
};

/** The lit button's overlay, over everything: a bright ring and a wash of the fill colour. */
Panel.prototype.paintPressed = function (g) {
  var left = this.pressWait();
  if (!left) return;
  var a = Math.min(1, left / (PRESS_MS * 0.6)), r = this.pressed, C = this.chrome || 1;
  rounded(g, r.x, r.y, r.w, r.h, 4 * C, [THEME.fill[0], THEME.fill[1], THEME.fill[2], 0.45 * a]);
  outline(g, r.x - C, r.y - C, r.w + 2 * C, r.h + 2 * C, 5 * C, [1, 1, 1, 0.9 * a]);
};

var PRESET_SLOTS = 10;

/** presets <current> <stored...>: what the runner holds (0: no current slot). */
Panel.prototype.setPresets = function (current, stored) {
  var next = { current: Number(current) || 0, stored: {} };
  for (var i = 0; i < (stored || []).length; i++) next.stored[Number(stored[i])] = true;
  if (JSON.stringify(next) === JSON.stringify(this.presets)) return false;
  this.presets = next;
  return true;
};

/** The presets row: algorithms only (not gen~), once one is loaded. */
Panel.prototype.hasPresets = function () {
  return !this.audio() && Boolean(this.title);
};

/**
 * set_type generator|transformer|selector: the panel of that type, before any algorithm
 * (its title row, output and, for a transformer or a selector, its source row).
 * Returns null for an unknown type, else whether anything changed.
 */
Panel.prototype.setType = function (type) {
  var t = String(type);
  if (!TYPES[t]) return null;
  if (t === this.type) return false;
  var wasKnobs = this.knobs();
  this.type = t;
  // sliders become knobs, or knobs sliders: the same parameters, drawn the other way
  if (this.items.length && wasKnobs !== this.knobs()) this.setSpec(this.snapshot());
  this.places = null;
  this.width = 0;
  return true;
};

/** Synths and fx make sound: knobs, mute, no output or source rows. */
Panel.prototype.audio = function () {
  return AUDIO[this.type] === true;
};

/** Dials instead of sliders: gen~ (synth, fx) and a buffer. */
Panel.prototype.knobs = function () {
  return KNOBS[this.type] === true;
};

/** Bypass: every type but a synth (it has no sound coming in to pass through) and a buffer
 *  (its recipe renders a new sound: there is nothing to pass through). */
Panel.prototype.hasBypass = function () {
  return this.type !== "synth" && this.type !== "buffer";
};

/** Transformers and selectors work on a source: they have the source card. */
Panel.prototype.hasSource = function () {
  return this.type === "transformer" || this.type === "selector";
};

/**
 * Show a new set of parameters (a file loaded, saved while watched, or the patch
 * reopened). A value the user set here (it differs from the old default) is kept
 * when the parameter still means the same: same name, type, kind and unit;
 * clamped to the new range, a menu's only if its option is still there (by name,
 * never by position). Everything else shows the spec's value, so a default edited
 * in the file shows at once. Returns the messages to send for the values kept.
 */
Panel.prototype.setSpec = function (spec) {
  var old = {}, i;
  for (i = 0; i < this.items.length; i++) old[this.items[i].name] = this.items[i];
  this.title = spec.title || "";
  var type = spec.type || TYPE_OF_KIND[spec.kind];
  if (TYPES[type]) this.type = type;
  this.setDescription(spec.description);
  this.path = spec.path || "";
  // this.source = spec.source || null;  // commented out for now: the panel does not show the source
  this.items = [];
  var messages = [];
  var params = spec.params || [];
  for (i = 0; i < params.length; i++) {
    // a buffer's volumes (a dB unit, a gain or level name) go to its mixer: upright faders
    var item = makeElement(params[i], { knobs: this.knobs(), fader: type === "buffer" && buffer.isVolume(params[i]) });
    var was = old[item.name];
    if (was && was.type === item.type && was.kind === item.kind && was.unit === item.unit) {
      if (params[i].display === undefined) item.display = was.display;
      if (keeps(was, item)) {
        var before = item.atoms();
        if (item.accept(was.atoms()) && !same(before, item.atoms())) messages.push(this.message(item));
      }
    }
    this.items.push(item);
  }
  this.applyGrids();
  if (this.buffer()) this.setBufferSpec(spec, spec.qualityPositions);
  else this.clearBuffer();
  this.active = null;
  this.width = 0;
  this.places = null;
  // the runner starts nondestructive: tell it the mode this panel is in
  if (this.hasSource() && this.sourceMode !== "nondestructive") messages.push(["source_mode", 0]);
  if (this.type === "selector" && !this.selectionOnly) messages.push(["dump_selection_only", 0]);
  if (this.bypass && this.hasBypass()) messages.push(["bypass", 1]);
  // a buffer: auto dump off unless clicked on (move many dials, then process); said on every load,
  // its runner starts at 0 as well
  if (this.buffer() && !this.autoDumpChosen) this.autoDump = false;
  if (this.buffer()) messages.unshift(["auto_dump", this.autoDump ? 1 : 0]);   // first: before the values
  else if (!this.autoDump && !this.knobs()) messages.push(["auto_dump", 0]);
  if (this.mute && this.audio()) messages.push(["mute", 1]);
  if (this.hasSource() && this.withinSelection) messages.push(["process_only_selection", 1]);
  if (this.pitchSnap !== 3) messages.push(["snap", this.pitchSnap]);
  return messages;
};

/** Whether a value set by the user carries over to the new declaration (see setSpec). */
function keeps(was, item) {
  if (same(was.value, was.def)) return false;
  if (item.type !== "menu") return true;
  for (var i = 0; i < item.options.length; i++) if (String(item.options[i]) === String(was.value)) return true;
  return false;
}

/** The source mode set from outside (the runner's echo): shown, not sent back. */
Panel.prototype.setSourceMode = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.sourceMode = String(flag) === "0" ? "destructive" : "nondestructive";
  return true;
};

/** A selector's mode set from outside (the runner's echo). */
Panel.prototype.setInvolutive = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.involutive = String(flag) === "1";
  return true;
};

/** A selector's dump_selection_only set from outside (the runner's echo). */
Panel.prototype.setSelectionOnly = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.selectionOnly = String(flag) === "1";
  return true;
};

/** bypass and snap set from outside (the runner's echo). */
Panel.prototype.setWithinSelection = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.withinSelection = String(flag) === "1";
  return true;
};

Panel.prototype.setBypass = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.bypass = String(flag) === "1";
  return true;
};

/** auto_dump set from outside (the runner's echo). */
Panel.prototype.setAutoDump = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.autoDump = String(flag) === "1";
  return true;
};

Panel.prototype.setMute = function (flag) {
  if (String(flag) !== "0" && String(flag) !== "1") return false;
  this.mute = String(flag) === "1";
  return true;
};

Panel.prototype.setPitchSnap = function (n) {
  if (["0", "1", "3"].indexOf(String(n)) < 0) return false;
  this.pitchSnap = Number(n);
  this.applyGrids();
  return true;
};

/**
 * The snap toggles, three states each, on the cards they act on. A pitch (or
 * interval) card's toggle is the runner's snap: ½ (semitones), ¼ (quarter
 * tones), free; it sets where those sliders drag to and is sent as "snap
 * 0|1|3". A time card's toggle only sets where time sliders drag to: 100 ms,
 * 10 ms, free. Free is free: no grid at all, every pixel a value (alt then
 * snaps to the card's own grid).
 */
var PITCH_SNAPS = [[0, "\u00bd", 100], [1, "\u00bc", 50], [3, "free", 0]];
var TIME_SNAPS = [[1, "100ms", 100], [2, "10ms", 10], [0, "free", 0]];

function pitchy(item) {
  return item.kind === "pitch" || item.kind === "interval";
}

function timed(item) {
  return item.kind === "time";
}

function snapStates(item) {
  return pitchy(item) ? PITCH_SNAPS : timed(item) ? TIME_SNAPS : null;
}

function stateOf(states, value) {
  for (var i = 0; i < states.length; i++) if (states[i][0] === value) return i;
  return states.length - 1;
}

/** The toggle's state for this item: [value, text, step], or null if it has none. */
Panel.prototype.snapState = function (item) {
  var states = this.knobs() ? null : snapStates(item);
  if (!states) return null;
  return states[stateOf(states, pitchy(item) ? this.pitchSnap : this.timeSnap)];
};

/** A click on an item's toggle: the next state; the messages for the runner. */
Panel.prototype.nextSnap = function (item) {
  var states = snapStates(item);
  var next = states[(stateOf(states, pitchy(item) ? this.pitchSnap : this.timeSnap) + 1) % states.length][0];
  if (pitchy(item)) this.pitchSnap = next;
  else this.timeSnap = next;
  this.applyGrids();
  return pitchy(item) ? [["snap", next]] : [];
};

Panel.prototype.applyGrids = function () {
  for (var i = 0; i < this.items.length; i++) {
    var it = this.items[i];
    if (it.baseGrid === undefined) it.baseGrid = it.grid;
    var st = this.snapState(it);
    if (st) it.grid = st[2];
  }
};

/** Whether a drag of this item snaps (before alt): on its toggle's step, never when free; else the panel's snap. */
Panel.prototype.snapping = function (item) {
  var st = this.snapState(item);
  return st ? st[2] > 0 : this.snap;
};

Panel.prototype.find = function (name) {
  for (var i = 0; i < this.items.length; i++) if (this.items[i].name === name) return this.items[i];
  return null;
};

/** A value set from outside (the runner's echo): shown, not sent back. */
Panel.prototype.setValue = function (name, atoms) {
  var item = this.find(name);
  return item ? item.accept(atoms) : false;
};

/** The algorithm's one-line description; "" removes it. True when it changes. */
Panel.prototype.setDescription = function (text) {
  var next = text === undefined || text === null ? "" : String(text).replace(/\s+/g, " ").trim();
  if (next === this.description) return false;
  this.description = next;
  this.places = null;
  return true;
};

var DESCRIPTION_LINES = 4;  // the description wraps on up to this many lines, the last cut with "…"
var DESCRIPTION_SIZE = 11;  // its font size at chrome 1

/**
 * Words in lines no wider than width, by measure(text) -> width; at most max lines,
 * the last one taking what is left (cut later by fit).
 */
function wrap(text, width, measure, max) {
  var words = String(text).split(" "), lines = [], line = "";
  for (var i = 0; i < words.length; i++) {
    var next = line ? line + " " + words[i] : words[i];
    if (line && measure(next) > width) {
      if (lines.length === max - 1) return lines.concat([line + " " + words.slice(i).join(" ")]);
      lines.push(line);
      line = words[i];
    } else line = next;
  }
  if (line) lines.push(line);
  return lines;
}

/** The description's lines for this width, as the layout counts them (no drawing context: by an average letter). */
Panel.prototype.descriptionLines = function (width, g) {
  if (!this.description) return [];
  var c = this.chrome || 1, w = width - 2 * (this.k || M).pad - 4 * c;
  var measure = g ? function (t) { return g.text_measure(t)[0]; } : function (t) { return t.length * 5.4 * c; };
  return wrap(this.description, w, measure, DESCRIPTION_LINES);
};

/** The height of the description under the title row (0 without one). */
Panel.prototype.descriptionHeight = function () {
  var c = this.chrome || 1;
  var n = this.descriptionLines(this.width || M.baseWidth).length;
  return n ? n * this.lineHeight() + 6 * c : 0;
};

Panel.prototype.lineHeight = function () {
  return Math.round(DESCRIPTION_SIZE * 1.35 * (this.chrome || 1));
};

// ── The prompt's progress ───────────────────────────────────────────────── //
// The server's "prompt <instance> <stage> [detail]" (bachmcp.server's prompt info) as one
// animated icon in the title row: received, queued <ahead>, starting, sent, thinking,
// writing, calling <tool>, running <tool>, then done <tokens> <ms>, stopped or error <text>.
// done and stopped fade out; error stays until the next prompt.

var PROMPT_FADE = 4000;  // ms that done and stopped stay

/** A stage of the prompt ("" or "idle": no icon). True when the drawing changes. */
Panel.prototype.setPrompt = function (stage, detail) {
  var next = stage === undefined || stage === null ? "" : String(stage);
  if (next === "idle") next = "";
  var text = detail === undefined || detail === null ? "" : String(detail);
  if (next === this.prompt.stage && text === this.prompt.detail) return false;
  this.prompt = { stage: next, detail: text, at: this.clock() };
  return true;
};

Panel.prototype.clock = function () {
  return new Date().getTime();
};

/** Whether the icon is shown at all. */
Panel.prototype.promptShown = function () {
  var s = this.prompt.stage;
  if (!s) return false;
  if (s === "done" || s === "stopped") return this.clock() - this.prompt.at < PROMPT_FADE;
  return true;
};

/** Whether the icon still moves (the drawing needs redraws): everything but error and no icon. */
Panel.prototype.promptMoving = function () {
  return this.promptShown() && this.prompt.stage !== "error";
};

function strokeArc(g, x, y, r, a0, a1, c, width) {
  color(g, c);
  g.set_line_width(width);
  g.arc(x, y, r, a0, a1);
  g.stroke();
}

function fade(c, alpha) {
  return [c[0], c[1], c[2], c[3] * alpha];
}

// The icon centred on (x, y), radius r, t ms after the stage began.
function promptIcon(g, stage, x, y, r, t) {
  var s = t / 1000, TAU = 2 * Math.PI;
  var pulse = 0.5 + 0.5 * Math.sin(s * TAU / 1.2);
  var spin = function (turnsPerSecond, c, length) {
    var a = s * turnsPerSecond * TAU;
    strokeArc(g, x, y, r, 0, TAU, fade(c, 0.18), 1.5);
    strokeArc(g, x, y, r, a, a + length, c, 1.5);
  };
  if (stage === "received" || stage === "queued") {
    // waiting its turn: a ring that breathes (slower while queued)
    var slow = stage === "queued" ? 0.5 + 0.5 * Math.sin(s * TAU / 2.4) : pulse;
    strokeArc(g, x, y, r, 0, TAU, fade(THEME.dim, 0.35 + 0.65 * slow), 1.5);
  } else if (stage === "starting" || stage === "sent") {
    spin(0.8, THEME.dim, 1.6);
  } else if (stage === "thinking") {
    // a dot that swells inside a faint ring
    strokeArc(g, x, y, r, 0, TAU, fade(THEME.fill, 0.25), 1.5);
    dot(g, x, y, r * (0.3 + 0.4 * pulse), fade(THEME.fill, 0.55 + 0.45 * pulse));
  } else if (stage === "writing") {
    spin(1.6, THEME.fill, 2.2);
  } else if (stage === "calling" || stage === "running") {
    spin(1.1, THEME.ok, 1.8);
    dot(g, x, y, 1.6, THEME.ok);
  } else if (stage === "done" || stage === "stopped") {
    var left = 1 - Math.min(1, Math.max(0, (t - PROMPT_FADE / 2) / (PROMPT_FADE / 2)));
    if (stage === "done") {
      color(g, fade(THEME.ok, left));
      g.set_line_width(1.8);
      g.move_to(x - r * 0.6, y + r * 0.05);
      g.line_to(x - r * 0.15, y + r * 0.5);
      g.line_to(x + r * 0.7, y - r * 0.5);
      g.stroke();
    } else {
      box(g, x - r * 0.55, y - r * 0.55, r * 1.1, r * 1.1, fade(THEME.dim, left));
    }
  } else if (stage === "error") {
    color(g, THEME.error);
    g.set_line_width(1.8);
    g.move_to(x - r * 0.55, y - r * 0.55);
    g.line_to(x + r * 0.55, y + r * 0.55);
    g.move_to(x + r * 0.55, y - r * 0.55);
    g.line_to(x - r * 0.55, y + r * 0.55);
    g.stroke();
  } else {
    spin(0.8, THEME.dim, 1.6);  // a stage this panel does not know: busy all the same
  }
  g.set_line_width(1);
}

Panel.prototype.setStatus = function (kind, text) {
  this.state = { kind: String(kind || ""), text: String(text || "") };
};

/* Commented out for now: the panel does not show the source.
// A transformer's source score: how many notes, and where it was taken from.
Panel.prototype.setSource = function (notes, from) {
  this.source = { notes: Number(notes) || 0, from: String(from || "") };
};
*/

/** Where the options are, for this width: computed by layout(). */
Panel.prototype.ui = function (width) {
  if (!this.places || width !== this.width) this.layout(width, this.height);
  return this.places;
};

/** The button that takes the score in the roll as the transformer's new source. */
Panel.prototype.captureRect = function (width) {
  return this.ui(width).capture;
};

/** The switch between holding the source (non-destructive) and working on every result (destructive). */
Panel.prototype.modeRect = function (width) {
  return this.ui(width).mode;
};

/** The button that sets every parameter back to its declared value. */
Panel.prototype.resetRect = function (width) {
  return this.ui(width).reset;
};

Panel.prototype.valueWidth = function () {
  var longest = 0;
  for (var i = 0; i < this.items.length; i++) longest = Math.max(longest, this.items[i].widest().length);
  var m = this.m || M;
  return clamp(Math.ceil(longest * m.charWidth) + 12 * (this.scale || 1), m.valueMin, m.valueMax);
};

/**
 * Place everything for this width (and height, when known); returns the height
 * the panel needs. Title row: the algorithm, its type, the bypass toggle and
 * the auto dump toggle (every type but a synth or an fx, also before an algorithm).
 * Then the description, wrapped. Pitch and time cards carry their snap toggle
 * (see snapState). "source"
 * (transformers, selectors; its header says how many notes): capture and the
 * toggles destructive and, for selectors, selection only. "parameters": its
 * header holds the grid toggle and reset; one card each. When everything does
 * not fit the height, the panel is compact: smaller headers, and each
 * parameter on one line (name, control, value).
 */
Panel.prototype.layout = function (width, height) {
  this.height = height || 0;
  var s = scaleFor(width);
  if (!(height > 0)) {
    this.compact = false;
    return this.place(width, false, s, 0);
  }
  // the height holds the panel at scale 1: grow as far as the width allows and the height holds
  var natural = this.place(width, false, 1, 0);
  if (natural > height + 0.5) {
    this.compact = true;
    return this.place(width, true, 1, 0);
  }
  this.compact = false;
  // the largest scale the width allows that the height still holds, in steps of 0.05
  var used = this.place(width, false, s, 0);
  while (used > height + 0.5 && s > 1) used = this.place(width, false, s = Math.max(1, Math.round((s - 0.05) * 20) / 20), 0);
  // what is left: to the lists and curves
  return height - used > 1 && this.hasTall() ? this.place(width, false, s, height - used) : used;
};

Panel.prototype.hasTall = function () {
  for (var i = 0; i < this.items.length; i++) if (this.items[i].tall) return true;
  return false;
};

/** Place everything at scale s; extra: height to share among the lists and curves. */
Panel.prototype.place = function (width, compact, s, extra) {
  s = s || 1;
  var c = 1 + (s - 1) * M.chromeGrow;  // the title row, buttons, headers, status: they grow less
  var m = scaled(s), u = function (n) { return n * s; };
  var k = scaled(c), v = function (n) { return n * c; };
  this.scale = s;
  this.chrome = c;
  this.m = m;
  this.k = k;
  this.width = width;
  this.rows = [];
  var p = { autoDump: null, process: null, within: null, bypass: null, mute: null, capture: null, mode: null, only: null,
    snap: null, reset: null, remove: null, presets: [], sections: [] };
  var audio = this.audio();
  this.places = p;
  var inner = width - 2 * m.pad;
  var section = compact ? v(14) : k.section;
  var y = k.title + this.descriptionHeight() + k.gap;
  var left = width - k.pad + v(4);
  if (!this.knobs() || this.buffer()) {   // a buffer too: auto dump and process (synths and fx: none)
    p.autoDump = { x: width - k.pad - v(62), y: (k.title - k.button) / 2, w: v(62), h: k.button };
    left = p.autoDump.x;
  }
  // process: bang, the current settings run now (what auto dump 0 waits for): a buffer's always,
  // another type's while auto dump is off
  if (this.buffer() || (!this.knobs() && !this.autoDump)) {
    p.process = { x: left - v(4) - v(52), y: (k.title - k.button) / 2, w: v(52), h: k.button };
    left = p.process.x;
  }
  if (this.buffer()) {   // a buffer's: the instance removed ("remove")
    p.remove = { x: left - v(4) - v(50), y: (k.title - k.button) / 2, w: v(50), h: k.button };
    left = p.remove.x;
  }
  if (!this.items.length && !this.title && !this.type) return y + k.row + k.status;
  if (this.hasBypass()) {
    p.bypass = { x: left - v(4) - v(56), y: (k.title - k.button) / 2, w: v(56), h: k.button };
    left = p.bypass.x;
  }
  if (audio) p.mute = { x: left - v(4) - v(46), y: (k.title - k.button) / 2, w: v(46), h: k.button };
  // source
  if (this.hasSource()) {
    p.sections.push({ text: "source", y: y, h: section, source: true });
    y += section;
    // each button as wide as its longest label needs; on two rows when one does not hold them
    var names = this.type === "selector" ? ["capture", "mode", "within", "only"] : ["capture", "mode", "within"];
    var words = { capture: "capture", mode: "non-destructive", within: "process sel.", only: "dump sel." };
    var gap = v(6), need = function (t) { return v(t.length * 5.6 + 18); };
    var total = (names.length - 1) * gap, j;
    for (j = 0; j < names.length; j++) total += need(words[names[j]]);
    var lines = total <= inner ? [names] : [names.slice(0, 2), names.slice(2)];
    for (var l = 0; l < lines.length; l++) {
      var line = lines[l], want = (line.length - 1) * gap;
      for (j = 0; j < line.length; j++) want += need(words[line[j]]);
      var grow = (inner - (line.length - 1) * gap) / (want - (line.length - 1) * gap), bx = m.pad;
      for (j = 0; j < line.length; j++) {
        var bw = need(words[line[j]]) * grow;
        p[line[j]] = { x: bx, y: y, w: bw, h: k.button };
        bx += bw + gap;
      }
      y += k.button + (l < lines.length - 1 ? gap : k.gap);
    }
  }
  // presets: ten slots on one row
  if (this.hasPresets()) {
    p.sections.push({ text: "presets", y: y, h: section });
    y += section;
    var pg = v(4), pw = (inner - (PRESET_SLOTS - 1) * pg) / PRESET_SLOTS;
    for (var ps = 0; ps < PRESET_SLOTS; ps++) p.presets.push({ x: m.pad + ps * (pw + pg), y: y, w: pw, h: k.button, slot: ps + 1 });
    y += k.button + k.gap;
  }
  // a buffer: the candidates, always there, then the tab bar; the tab chosen draws under it
  var tabsEnd = 0;
  if (this.buffer()) {
    p.cand = { x: m.pad, y: y, w: inner, h: v(buffer.CAND_H) };
    y += p.cand.h + k.gap;
    y = this.placeTabs(p, y, inner, m, v) + k.gap;
    tabsEnd = y;
  }
  // each element at this scale, and the value one pixel of its control moves (free values)
  var tall = 0, i, item, faders = [];
  for (i = 0; i < this.items.length; i++) {
    item = this.items[i];
    item.scale = s;
    item.resolution = item.range && !(item.step > 0) ? (item.range[1] - item.range[0]) / Math.max(1, inner - u(16)) : 0;
    if (item.tall) tall++;
    if (item.fader) faders.push(item);
  }
  var share = tall && extra > 0 ? extra / tall : 0;
  var vw = this.valueWidth();
  var lw = clamp(Math.round(inner * 0.28), m.labelMin, m.labelMax);
  var self = this;
  var placeRow = function (item, y) {
    var row = { item: item, y: y };
    var ch = item.tall ? u(item.tall) + Math.min(share, u(item.tall) * (M.tallGrow - 1)) : m.row;
    if (compact && !item.tall) {
      row.label = { x: m.pad + u(8), y: y + u(3), w: lw, h: m.row };
      row.value = { x: width - m.pad - u(6) - vw, y: y + u(3), w: vw, h: m.row };
      row.control = { x: row.label.x + lw + u(4), y: y + u(3), w: row.value.x - row.label.x - lw - u(10), h: m.row };
      row.h = m.row + u(6);
    } else {
      row.label = { x: m.pad + u(8), y: y + u(4), w: inner - vw - u(20), h: m.head };
      row.value = { x: width - m.pad - u(8) - vw, y: y + u(4), w: vw, h: m.head };
      row.control = { x: m.pad + u(8), y: y + u(4) + m.head + u(2), w: inner - u(16), h: ch };
      row.h = u(4) + m.head + u(2) + ch + u(6);
    }
    if (self.snapState(item)) {
      // the snap toggle, left of the value
      row.snapToggle = { x: row.value.x - u(42), y: row.value.y + (row.value.h - u(16)) / 2, w: u(38), h: u(16) };
      if (compact) row.control.w -= u(42);
      else row.label.w -= u(42);
    }
    self.rows.push(row);
    return y + row.h + (compact ? u(2) : m.gap);
  };
  var scrollTop, key, viewH, contentH, tab = this.tab;
  if (this.buffer()) {
    // a tab of its own each: qualities (the macros), mixer, params; the others paint themselves
    scrollTop = y;
    if (tab === "qualities") {
      // thin, one line each (name, ends and track, value), as tall as lets them all fit the window
      // (down to a minimum: then it scrolls)
      var nq = this.qualities.length, qgap = v(3), qwin = v(buffer.TAB_H);
      var qh = clamp((qwin - qgap * Math.max(0, nq - 1)) / Math.max(1, nq), v(13), v(22));
      var qlw = clamp(Math.round(inner * 0.24), m.labelMin, m.labelMax), qvw = Math.min(vw, v(46));
      for (var qd = 0; qd < nq; qd++) {
        var qi = this.qualities[qd].item;
        qi.scale = s;
        qi.resolution = 0;
        var lx = m.pad + u(6);
        var qrow = { item: qi, y: y, h: qh + qgap,
          label: { x: lx, y: y, w: qlw, h: qh },
          value: { x: width - m.pad - u(6) - qvw, y: y, w: qvw, h: qh } };
        qrow.control = { x: lx + qlw + u(4), y: y, w: qrow.value.x - lx - qlw - u(8), h: qh };
        this.rows.push(qrow);
        y += qh + qgap;
      }
    } else if (tab === "mixer") {
      if (faders.length) y = this.placeFaders(y, inner, compact, u, m, faders);
    } else if (tab === "params") {
      y = this.placeKnobs(y, inner, compact, u, m);
      for (i = 0; i < this.items.length; i++) {
        item = this.items[i];
        if (item.knob || item.fader) continue;
        y = placeRow(item, y);
      }
    }
    key = tab;
    contentH = y - scrollTop;
    viewH = v(buffer.TAB_H) + (this.autoFit ? 0 : Math.max(0, this.height - (tabsEnd + v(buffer.TAB_H) + k.status)));
  } else {
    // parameters: the header stays, the cards scroll in a window that does not grow past VIEW_MAX
    p.sections.push({ text: "parameters" + (this.items.length ? " \u00b7 " + this.items.length : ""), y: y, h: section });
    y += section + v(2);
    scrollTop = y;
    y = this.placeKnobs(y, inner, compact, u, m);
    for (i = 0; i < this.items.length; i++) {
      item = this.items[i];
      if (item.knob || item.fader) continue;
      y = placeRow(item, y);
    }
    key = "params";
    contentH = y - scrollTop;
    viewH = Math.min(contentH, v(this.viewMax || VIEW_MAX));
    if (!this.autoFit) viewH = this.height > 0 ? Math.min(contentH, Math.max(v(60), this.height - scrollTop - k.status)) : contentH;
  }
  // the window: what scrolls is moved up by the scroll, and only the window answers clicks
  var own = this.buffer() && !this.isDialTab();   // the other tabs scroll themselves, as they paint
  var most = Math.max(0, contentH - viewH);
  var scrolled = own ? 0 : clamp(this.scrolls[key] || 0, 0, most);
  if (!own) {
    this.scrolls[key] = scrolled;
    this.tabContent = contentH;
  }
  for (i = 0; i < this.rows.length; i++) {
    var rr = this.rows[i];
    rr.scrolled = true;
    rr.y -= scrolled;
    var rects = ["label", "value", "control", "card", "snapToggle"];
    for (var rk = 0; rk < rects.length; rk++) if (rr[rects[rk]]) rr[rects[rk]].y -= scrolled;
  }
  p.view = { x: m.pad, y: scrollTop, w: inner, h: viewH };
  if (this.buffer()) p.tabArea = p.view;
  return scrollTop + viewH + (this.buffer() ? v(4) : 0) + k.status;
};

/**
 * The knobs, first, in a grid of cards: the name above each knob, its value under
 * it (click the value to show it another way). Returns where the next row goes.
 */
Panel.prototype.placeKnobs = function (y, inner, compact, u, m, list) {
  var knobs = [], i, from = list || this.items;
  for (i = 0; i < from.length; i++) {
    var it = from[i];
    if (!it.knob) continue;
    knobs.push(it);
    // a free knob: the value one pixel of its travel moves (a log knob formats by its own magnitude)
    it.resolution = !(it.step > 0) && !it.log ? (it.range[1] - it.range[0]) / u(elements.KNOB_TRAVEL) : 0;
  }
  if (!knobs.length) return y;
  var gap = m.gap, size = u(compact ? 30 : 44);
  var cols = Math.max(1, Math.min(knobs.length, Math.floor((inner + gap) / (u(compact ? 64 : 76) + gap))));
  var cw = (inner - (cols - 1) * gap) / cols;
  var ch = u(4) + m.head + size + m.head + u(6);
  for (i = 0; i < knobs.length; i++) {
    var cx = m.pad + (i % cols) * (cw + gap), cy = y + Math.floor(i / cols) * (ch + gap);
    var card = { x: cx, y: cy, w: cw, h: ch };
    this.rows.push({
      item: knobs[i], y: cy, h: ch, card: card,
      label: { x: cx + u(4), y: cy + u(4), w: cw - u(8), h: m.head },
      control: { x: cx + u(4), y: cy + u(4) + m.head, w: cw - u(8), h: size },
      value: { x: cx + u(4), y: cy + u(4) + m.head + size, w: cw - u(8), h: m.head }
    });
  }
  return y + Math.ceil(knobs.length / cols) * (ch + gap);
};

/** A buffer's mixer: its volumes as upright faders, side by side, the name above, the value under. */
Panel.prototype.placeFaders = function (y, inner, compact, u, m, faders) {
  var gap = m.gap, h = u(compact ? 70 : 96);
  var cols = Math.max(1, Math.min(faders.length, Math.floor((inner + gap) / (u(compact ? 46 : 56) + gap))));
  var cw = (inner - (cols - 1) * gap) / cols;
  var ch = u(4) + m.head + h + m.head + u(6);
  for (var i = 0; i < faders.length; i++) {
    var it = faders[i];
    it.resolution = !(it.step > 0) ? (it.range[1] - it.range[0]) / Math.max(1, h - u(14)) : 0;
    var cx = m.pad + (i % cols) * (cw + gap), cy = y + Math.floor(i / cols) * (ch + gap);
    this.rows.push({
      item: it, y: cy, h: ch, card: { x: cx, y: cy, w: cw, h: ch },
      label: { x: cx + u(3), y: cy + u(4), w: cw - u(6), h: m.head },
      control: { x: cx + u(3), y: cy + u(4) + m.head, w: cw - u(6), h: h },
      value: { x: cx + u(3), y: cy + u(4) + m.head + h, w: cw - u(6), h: m.head }
    });
  }
  return y + Math.ceil(faders.length / cols) * (ch + gap);
};

function button(g, r, text, on, hot, s) {
  s = s || 1;
  rounded(g, r.x, r.y, r.w, r.h, 4 * s, on ? THEME.fill : (hot ? THEME.buttonHover : THEME.button));
  label(g, text, r, "center", on ? THEME.bg : THEME.text, 10 * s);
}

Panel.prototype.hot = function (r) {
  return Boolean(r && this.hover && inside(r, this.hover[0], this.hover[1]));
};

Panel.prototype.paint = function (g, width, height) {
  if (width !== this.width || height !== this.height || !this.places) this.layout(width, height);
  var p = this.places, m = this.m, k = this.k, S = this.scale, C = this.chrome;
  var u = function (n) { return n * S; }, v = function (n) { return n * C; };
  box(g, 0, 0, width, height, THEME.bg);
  // title row
  box(g, 0, 0, width, k.title, THEME.header);
  box(g, 0, k.title - 1, width, 1, THEME.line);
  var kindText = this.title || this.type ? this.type || "generator" : "";  // a buffer's too: "buffer"
  var titleLeftmost = p.mute || p.bypass || p.remove || p.process || p.autoDump;
  var titleRight = titleLeftmost ? titleLeftmost.x - v(6) : width - k.pad;
  if (kindText) {
    var kw = v(kindText.length * 6 + 14);
    var kr = { x: titleRight - kw, y: (k.title - v(16)) / 2, w: kw, h: v(16) };
    rounded(g, kr.x, kr.y, kr.w, kr.h, v(8), THEME.button);
    label(g, kindText, kr, "center", THEME.dim, v(THEME.smallSize));
    titleRight = kr.x - v(6);
  }
  // the prompt's progress: one icon left of the type
  if (this.promptShown()) {
    promptIcon(g, this.prompt.stage, titleRight - v(7), k.title / 2, v(6), this.clock() - this.prompt.at);
    titleRight -= v(20);
  }
  // no algorithm: the instance's name (set_name), if any, over "No algorithm loaded."
  if (this.title || this.name) {
    label(g, this.title || this.name, { x: k.pad + v(2), y: 0, w: titleRight - k.pad - v(2), h: k.title },
      "left", THEME.text, v(THEME.titleSize), THEME.bold);
  }
  if (this.description) {
    // measured with the font it is drawn in; no more lines than the layout made room for
    g.select_font_face(THEME.font);
    g.set_font_size(v(DESCRIPTION_SIZE));
    var lines = this.descriptionLines(width, g), lh = this.lineHeight();
    var room = Math.max(1, this.descriptionLines(width).length);
    if (lines.length > room) lines = lines.slice(0, room - 1).concat([lines.slice(room - 1).join(" ")]);
    for (var d = 0; d < lines.length; d++) {
      label(g, lines[d], { x: k.pad + v(2), y: k.title + v(3) + d * lh, w: width - 2 * k.pad - v(4), h: lh }, "left", THEME.dim, v(DESCRIPTION_SIZE));
    }
  }
  if (!this.items.length && !this.title && !this.type) {
    label(g, "No algorithm loaded.", { x: k.pad + v(2), y: k.title + this.descriptionHeight() + k.gap, w: width - 2 * k.pad, h: k.row },
      "left", THEME.dim, v(THEME.fontSize));
  }
  if (p.mute) button(g, p.mute, this.mute ? "muted" : "mute", this.mute, this.hot(p.mute), C);
  if (p.bypass) button(g, p.bypass, this.bypass ? "bypassed" : "bypass", this.bypass, this.hot(p.bypass), C);
  if (p.autoDump) button(g, p.autoDump, "auto dump", this.autoDump, this.hot(p.autoDump), C);
  if (p.process) button(g, p.process, "process", false, this.hot(p.process), C);
  if (p.remove) button(g, p.remove, "remove", false, this.hot(p.remove), C);
  for (var q = 0; q < p.sections.length; q++) {
    var sec = p.sections[q];
    var text = sec.text.toUpperCase(), tc = THEME.faint;
    /* Commented out for now: the panel does not show the source.
    if (sec.source) {
      var has = this.source && this.source.notes;
      text += has ? " · " + this.source.notes + " notes" + (this.source.from ? " · " + this.source.from : "") : " · none";
      if (!has) tc = THEME.error;
    }
    */
    label(g, text.toUpperCase(), { x: k.pad + v(2), y: sec.y, w: width - 2 * k.pad, h: sec.h - v(4) }, "left", tc, v(THEME.smallSize), THEME.bold);
  }
  if (this.buffer() && p.cand) {
    this.hits = [];
    this.paintCandidatesBlock(g, p.cand);
  }
  if (p.tabs) this.paintTabs(g, p);
  if (p.tabArea && !this.isDialTab()) this.paintTab(g, p.tabArea);
  if (p.capture) button(g, p.capture, "capture", false, this.hot(p.capture), C);
  if (p.mode) {
    var destructive = this.sourceMode === "destructive";
    button(g, p.mode, destructive ? "destructive" : "non-destructive", destructive, this.hot(p.mode), C);
  }
  if (p.within) button(g, p.within, "process sel.", this.withinSelection, this.hot(p.within), C);
  if (p.only) button(g, p.only, "dump sel.", this.selectionOnly, this.hot(p.only), C);
  if (p.reset) button(g, p.reset, "reset", false, this.hot(p.reset), C);
  for (var ps = 0; ps < p.presets.length; ps++) {
    var slot = p.presets[ps], n = slot.slot;
    var current = this.presets.current === n, stored = this.presets.stored[n] === true;
    var fill = current ? THEME.fill : (this.hot(slot) ? THEME.buttonHover : (stored ? THEME.button : THEME.card));
    rounded(g, slot.x, slot.y, slot.w, slot.h, v(4), fill);
    if (!stored && !current) outline(g, slot.x, slot.y, slot.w, slot.h, v(4), THEME.line);
    label(g, String(n), slot, "center", current ? THEME.bg : (stored ? THEME.text : THEME.faint), v(10));
  }
  if ((this.title || this.type) && !this.items.length) {
    label(g, this.title ? "no parameters" : "No algorithm loaded.", { x: k.pad + v(2), y: (p.sections.length ? p.sections[p.sections.length - 1].y : k.title) + k.section,
      w: width - 2 * k.pad, h: k.row }, "left", THEME.dim, v(THEME.fontSize));
  }
  var view = p.view, clipped = view && this.rows.length ? clipTo(g, view) : false;
  for (var i = 0; i < this.rows.length; i++) {
    var row = this.rows[i];
    if (row.y > height) break;
    if (row.scrolled && view) {
      var top = (row.card || row).y, bottom = top + (row.card || row).h;
      if (bottom < view.y || top > view.y + view.h) continue;
      if (!clipped && (top < view.y || bottom > view.y + view.h)) continue;   // no clipping: whole ones only
    }
    var active = this.active === row;
    var card = row.card || { x: m.pad, y: row.y, w: width - 2 * m.pad, h: row.h };
    var hovered = this.hover && this.hover[1] >= card.y && this.hover[1] <= card.y + card.h &&
      this.hover[0] >= card.x && this.hover[0] <= card.x + card.w;
    rounded(g, card.x, card.y, card.w, card.h, m.radius, active || hovered ? THEME.cardHover : THEME.card);
    if (active) outline(g, card.x, card.y, card.w, card.h, m.radius, row.item.tint ? [row.item.tint[0], row.item.tint[1], row.item.tint[2], 0.45] : THEME.fillDim);
    // a buffer's: the colour of the quality (its dial, or the one that moves this parameter)
    if (row.item.tint) box(g, card.x + m.radius, card.y, card.w - 2 * m.radius, u(2), row.item.tint);
    var centred = row.card ? "center" : "left";
    label(g, row.item.name, row.label, centred, THEME.text, u(THEME.fontSize), THEME.bold);
    row.item.paint(g, row.control);
    var st = this.snapState(row.item);
    if (st && row.snapToggle) button(g, row.snapToggle, st[1], st[2] > 0, this.hot(row.snapToggle), S);
    var t = row.item.text();
    if (t) {
      var switchable = row.item.displays().length > 1;
      if (switchable && this.hot(row.value)) rounded(g, row.value.x - u(2), row.value.y, row.value.w + u(4), row.value.h, u(3), THEME.button);
      label(g, t, row.value, row.card ? "center" : "right", switchable ? THEME.knob : THEME.dim, u(THEME.fontSize));
    }
  }
  if (clipped) unclip(g);
  if (view && view.h > 0 && (!this.buffer() || this.isDialTab())) {
    this.paintScrollbar(g, view, this.tabContent, this.scrolls[this.buffer() ? this.tab : "params"] || 0);
  }
  if (this.buffer() && this.isDialTab() && !this.rows.length && view) {
    var none = this.tab === "qualities" ? "This recipe has no qualities." : this.tab === "mixer" ? "No volumes (dB, gain, level) in this recipe." : "No parameters in this recipe.";
    label(g, none, { x: view.x + v(4), y: view.y + v(2), w: view.w, h: k.row }, "left", THEME.dim, v(THEME.fontSize));
  }
  var s = this.state;
  var sy = height - k.status;
  box(g, 0, sy, width, k.status, THEME.header);
  box(g, 0, sy, width, 1, THEME.line);
  var busy = this.buffer() ? this.rendering() : null;
  if (busy) {
    // our code doing sound (not the model): a spinner and what it is at
    promptIcon(g, "running", k.pad + v(8), sy + k.status / 2, v(5), this.clock() - busy.at);
    label(g, busy.text, { x: k.pad + v(20), y: sy, w: width - 2 * k.pad - v(20), h: k.status }, "left", THEME.fill, v(10), THEME.bold);
  } else if (!this.hoverNote && this.buffer() && this.bufferState && !this.bufferState.error && this.bufferState.note) {
    dot(g, k.pad + v(4), sy + k.status / 2, v(3), THEME.ok);
    label(g, String(this.bufferState.note), { x: k.pad + v(12), y: sy, w: width - 2 * k.pad - v(12), h: k.status }, "left", THEME.ok, v(10));
  } else if (!this.hoverNote && this.buffer() && this.bufferState && this.bufferState.error) {
    dot(g, k.pad + v(4), sy + k.status / 2, v(3), THEME.error);
    label(g, String(this.bufferState.error), { x: k.pad + v(12), y: sy, w: width - 2 * k.pad - v(12), h: k.status }, "left", THEME.error, v(10));
  } else if (this.hoverNote && this.buffer()) {
    // the whole path of what the pointer rests on in a tab
    g.select_font_face(THEME.font);
    g.set_font_size(v(9.5));
    label(g, buffer.fitMiddle(g, this.hoverNote, width - 2 * k.pad), { x: k.pad, y: sy, w: width - 2 * k.pad, h: k.status },
      "left", THEME.text, v(9.5));
  } else if (s.kind) {
    var sc = s.kind === "error" ? THEME.error : THEME.ok;
    dot(g, k.pad + v(4), sy + k.status / 2, v(3), sc);
    label(g, (s.kind === "ok" ? "" : s.kind + ": ") + s.text, { x: k.pad + v(12), y: sy, w: width - 2 * k.pad - v(12), h: k.status },
      "left", s.kind === "error" ? THEME.error : THEME.dim, v(10));
  }
  this.paintPressed(g);
  if (this.tipShown()) this.paintTip(g, width, height);  // last: over everything
};

/** The mouse over the panel without a button (null: it left). True when the drawing changes. */
Panel.prototype.mouseMove = function (x, y) {
  var before = JSON.stringify(this.hover), shown = this.tipShown();
  this.hover = x === null || x === undefined ? null : [x, y];
  var noted = this.buffer() ? this.tabHover(this.hover ? x : -1, this.hover ? y : -1) : false;
  var row = this.hover ? this.nameAt(x, y) : null;
  // the timer starts when the pointer comes on a name, and runs on while it stays there
  if (!row) this.tip = null;
  else if (!this.tip || this.tip.name !== row.item.name) this.tip = { name: row.item.name, at: this.clock() };
  return noted || JSON.stringify(this.hover) !== before || this.tipShown() !== shown;
};

// ── The tooltip: a parameter's description ─────────────────────────────────── //

var TIP_DELAY = 750;    // ms the pointer rests on a name before its description shows
var TIP_WIDTH = 240;    // its widest, at chrome 1
var TIP_SIZE = 10.5;    // its font size, at chrome 1
var TIP_LINES = 12;

/** The row whose name is under (x, y), if that parameter has a description. */
Panel.prototype.nameAt = function (x, y) {
  for (var i = 0; i < this.rows.length; i++) {
    var row = this.rows[i];
    if (!row.item.description || !row.label || !this.rowLive(row, x, y)) continue;
    var r = row.label;
    if (!row.card) {
      // a row's label spans the card: only the name itself counts
      var wide = row.item.name.length * M.charWidth * (this.scale || 1) + 8 * (this.scale || 1);
      r = { x: r.x, y: r.y, w: Math.min(r.w, wide), h: r.h };
    }
    if (inside(r, x, y)) return row;
  }
  return null;
};

/** Whether the tooltip is up: the pointer has rested TIP_DELAY ms on a name, with no click since. */
Panel.prototype.tipShown = function () {
  return Boolean(this.tip && this.tip.at !== null && this.clock() - this.tip.at >= TIP_DELAY);
};

/** The ms left before the tooltip shows (0: none waiting). For the v8ui's timer. */
Panel.prototype.tipWait = function () {
  if (!this.tip || this.tip.at === null) return 0;
  return Math.max(0, TIP_DELAY - (this.clock() - this.tip.at));
};

/** The tooltip box over the row's name: under it, or above when the panel ends first. */
Panel.prototype.paintTip = function (g, width, height) {
  var row = null, i;
  for (i = 0; i < this.rows.length; i++) if (this.rows[i].item.name === this.tip.name) row = this.rows[i];
  if (!row) return;
  var C = this.chrome || 1, pad = 6 * C, size = TIP_SIZE * C, lh = Math.round(size * 1.35);
  var w = Math.min(TIP_WIDTH * C, width - 2 * (this.k || M).pad);
  g.select_font_face(THEME.font);
  g.set_font_size(size);
  var lines = wrap(row.item.description, w - 2 * pad, function (t) { return g.text_measure(t)[0]; }, TIP_LINES);
  var longest = 0;
  for (i = 0; i < lines.length; i++) longest = Math.max(longest, g.text_measure(lines[i])[0]);
  w = Math.min(w, Math.ceil(longest) + 2 * pad);
  var h = lines.length * lh + 2 * pad - 2 * C;
  var r = row.label, x = clamp(r.x, 2, Math.max(2, width - w - 2)), y = r.y + r.h + 2 * C;
  if (y + h > height - 2 && r.y - h - 2 * C >= 0) y = r.y - h - 2 * C;
  y = clamp(y, 2, Math.max(2, height - h - 2));
  rounded(g, x, y, w, h, 4 * C, THEME.tip);
  outline(g, x, y, w, h, 4 * C, THEME.fillDim);
  for (i = 0; i < lines.length; i++) {
    label(g, lines[i], { x: x + pad, y: y + pad - C + i * lh, w: w - 2 * pad, h: lh }, "left", THEME.text, size);
  }
};

Panel.prototype.rowAt = function (x, y) {
  for (var i = 0; i < this.rows.length; i++) if (this.rowLive(this.rows[i], x, y) && inside(this.rows[i].control, x, y)) return this.rows[i];
  return null;
};

/** Whether a row can be reached at (x, y): one in the scrolling window only inside the window. */
Panel.prototype.rowLive = function (row, x, y) {
  var view = this.places && this.places.view;
  return !row.scrolled || !view || inside(view, x, y);
};

/** "param <name> <value...>". gen~ (synth, fx) takes numbers only: there a menu sends the index
 *  of its option, from 0, as the code's Param expects; it still shows its word. */
Panel.prototype.message = function (item) {
  if (item.type === "menu" && this.audio()) return ["param", item.name, item.index()];
  return ["param", item.name].concat(item.atoms());
};

Panel.prototype.mouseDown = function (x, y, mods) {
  var p = this.width ? this.ui(this.width) : {};
  this.active = null;
  if (this.tip) this.tip.at = null;  // a click hides the tooltip until the pointer leaves the name
  if (p.autoDump && inside(p.autoDump, x, y)) {
    this.press(p.autoDump);
    this.autoDump = !this.autoDump;
    this.autoDumpChosen = true;
    return [["auto_dump", this.autoDump ? 1 : 0]];
  }
  if (p.process && inside(p.process, x, y)) {
    this.press(p.process);
    return [["bang"]];
  }
  if (p.capture && inside(p.capture, x, y)) {
    this.press(p.capture);
    return [["capture"]];
  }
  for (var tb = 0; p.tabs && tb < p.tabs.length; tb++) {
    if (inside(p.tabs[tb], x, y)) {
      if (this.chooseTab(p.tabs[tb].tab) && this.width) this.layout(this.width, this.height);
      return [];
    }
  }
  if (this.buffer() && p.cand && inside(p.cand, x, y)) return this.tabClick(x, y, mods, "cand");
  if (p.tabArea && !this.isDialTab() && inside(p.tabArea, x, y)) return this.tabClick(x, y, mods, "tab");
  if (p.within && inside(p.within, x, y)) {
    this.press(p.within);
    this.withinSelection = !this.withinSelection;
    return [["process_only_selection", this.withinSelection ? 1 : 0]];
  }
  if (p.only && inside(p.only, x, y)) {
    this.press(p.only);
    this.selectionOnly = !this.selectionOnly;
    return [["dump_selection_only", this.selectionOnly ? 1 : 0]];
  }
  if (p.mode && inside(p.mode, x, y)) {
    this.press(p.mode);
    this.sourceMode = this.sourceMode === "destructive" ? "nondestructive" : "destructive";
    return [["source_mode", this.sourceMode === "destructive" ? 0 : 1]];
  }
  if (p.snap && inside(p.snap, x, y)) {
    this.snap = !this.snap;
    return [];
  }
  if (p.reset && inside(p.reset, x, y)) {
    this.press(p.reset);
    return this.resetAll();
  }
  for (var ps = 0; p.presets && ps < p.presets.length; ps++) {
    if (!inside(p.presets[ps], x, y)) continue;
    var n = p.presets[ps].slot, held = this.presets.stored[n] === true;
    mods = mods || {};
    this.press(p.presets[ps]);
    if (this.buffer()) return this.bufferPreset(n, mods);   // kept in the panel (and saved with the patch)
    // as the preset object: shift-click saves, option-click removes, click recalls
    if (mods.shift) return [["preset", n, "save"]];
    if (mods.alt) return held ? [["preset", n, "remove"]] : [];
    return held ? [["preset", n, "recall"]] : [];
  }
  if (p.remove && inside(p.remove, x, y)) {
    this.press(p.remove);
    return [["remove"]];
  }
  if (p.bypass && inside(p.bypass, x, y)) {
    this.press(p.bypass);
    this.bypass = !this.bypass;
    return [["bypass", this.bypass ? 1 : 0]];
  }
  if (p.mute && inside(p.mute, x, y)) {
    this.press(p.mute);
    this.mute = !this.mute;
    return [["mute", this.mute ? 1 : 0]];
  }
  for (var k = 0; k < this.rows.length; k++) {
    if (this.rows[k].snapToggle && this.rowLive(this.rows[k], x, y) && inside(this.rows[k].snapToggle, x, y)) {
      this.press(this.rows[k].snapToggle);
      return this.nextSnap(this.rows[k].item);
    }
  }
  for (var i = 0; i < this.rows.length; i++) {
    if (this.rowLive(this.rows[i], x, y) && inside(this.rows[i].value, x, y) && this.rows[i].item.nextDisplay()) {
      this.active = null;
      if (this.width) this.layout(this.width, this.height);  // the value column may need another width
      return [];
    }
  }
  var row = this.rowAt(x, y);
  this.active = row;
  if (!row) return [];
  mods = mods || {};
  row.item.snapping = this.snapping(row.item) !== Boolean(mods.alt);
  return this.rowMessages(row, row.item.down(row.control, x, y, mods));
};

Panel.prototype.mouseDrag = function (x, y, mods) {
  var row = this.active;
  if (!row) return [];
  mods = mods || {};
  row.item.snapping = this.snapping(row.item) !== Boolean(mods.alt);
  return this.rowMessages(row, row.item.drag(row.control, x, y, mods));
};

Panel.prototype.mouseUp = function () {
  if (this.active) this.active.item.grab = null;
  this.active = null;
};

/** Double-click on a control: back to the value the algorithm declares. */
Panel.prototype.doubleClick = function (x, y) {
  var row = this.rowAt(x, y);
  if (!row) return [];
  var before = row.item.atoms();
  row.item.reset();
  return this.rowMessages(row, !same(before, row.item.atoms()));
};

Panel.prototype.resetAll = function () {
  var out = [];
  for (var q = 0; q < (this.qualities || []).length; q++) this.qualities[q].item.reset();  // the params follow below
  this.planChosen = -1;
  for (var i = 0; i < this.items.length; i++) {
    var before = this.items[i].atoms();
    this.items[i].reset();
    if (!same(before, this.items[i].atoms())) out.push(this.message(this.items[i]));
  }
  return out;
};

Panel.prototype.allMessages = function () {
  var out = [];
  for (var i = 0; i < this.items.length; i++) out.push(this.message(this.items[i]));
  return out;
};

// ── Saving with the patch ──────────────────────────────────────── //

Panel.prototype.snapshot = function () {
  var params = [];
  for (var i = 0; i < this.items.length; i++) {
    var it = this.items[i];
    params.push({ name: it.name, type: it.type, range: it.range, step: it.step, unit: it.unit, description: it.description || undefined,
      options: it.options, value: copy(it.value), "default": copy(it.def),
      kind: it.kind, grid: it.baseGrid !== undefined ? it.baseGrid : it.grid, display: it.display });
  }
  var buffered = {};
  if (this.buffer()) {
    var positions = {}, qualities = {};
    for (var q = 0; q < this.qualities.length; q++) {
      var qq = this.qualities[q];
      positions[qq.name] = qq.item.value;
      if (qq.plan) continue;   // a plan's own: kept in its card (plan_cards), shown again with its plan
      qualities[qq.name] = { ends: qq.ends, description: qq.description || undefined, value: qq.item.def, moves: qq.moves };
    }
    buffered = { qualities: qualities, qualityPositions: positions, layers: this.layersSpec, materials: this.materials,
      plan_cards: this.planCards, tab: this.tab, useOnly: copy(this.useOnly), presetData: copy(this.presetData),
      presets: copy(this.presets), candRole: this.candRole };
  }
  return { title: this.title, description: this.description, path: this.path, type: this.type, params: params, snap: this.snap,
    qualities: buffered.qualities, qualityPositions: buffered.qualityPositions, layers: buffered.layers,
    materials: buffered.materials, plan_cards: buffered.plan_cards, tab: buffered.tab, useOnly: buffered.useOnly,
    presetData: buffered.presetData, presets: buffered.presets, candRole: buffered.candRole,
    sourceMode: this.sourceMode, involutive: this.involutive, selectionOnly: this.selectionOnly,
    bypass: this.bypass, autoDump: this.autoDump, autoDumpChosen: this.autoDumpChosen, mute: this.mute, withinSelection: this.withinSelection, pitchSnap: this.pitchSnap, timeSnap: this.timeSnap };
};

Panel.prototype.restore = function (snapshot) {
  this.setSpec({ title: snapshot.title, path: snapshot.path, type: snapshot.type, kind: snapshot.kind, params: [] });
  this.sourceMode = snapshot.sourceMode === "destructive" ? "destructive" : "nondestructive";
  this.involutive = snapshot.involutive === true;
  this.selectionOnly = snapshot.selectionOnly !== false;
  this.bypass = snapshot.bypass === true;
  this.autoDump = snapshot.autoDump !== false;
  this.autoDumpChosen = snapshot.autoDumpChosen === true;
  this.mute = snapshot.mute === true;
  this.withinSelection = snapshot.withinSelection === true;
  this.pitchSnap = [0, 1, 3].indexOf(snapshot.pitchSnap) < 0 ? 3 : snapshot.pitchSnap;
  this.timeSnap = [0, 1, 2].indexOf(snapshot.timeSnap) < 0 ? 0 : snapshot.timeSnap;
  if (snapshot.tab) this.tab = buffer.tabId(String(snapshot.tab));
  this.setSpec(snapshot);
  this.snap = snapshot.snap !== false;
  if (this.buffer() && snapshot.presetData) {
    this.presetData = copy(snapshot.presetData);
    this.presets = snapshot.presets ? copy(snapshot.presets) : { current: 0, stored: {} };
  }
  if (snapshot.candRole) this.candRole = String(snapshot.candRole);
};

buffer.install(Panel);  // a buffer's dials and tabs (bachmcp.gui.params.buffer.js)

exports.Panel = Panel;
exports.TIP_DELAY = TIP_DELAY;
