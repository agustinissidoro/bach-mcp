/*
bachmcp.gui.mask.js
-------------------
The masks of one [bachmcp.mask.1d] or [bachmcp.mask.2d] box, stacked as lanes, painted (py/bach_mcp/
audio_processing/library/audio_mask.py):
  1d  a lane:  a weight 0..1 over time, a cell every `resolution` ms over `length` ms
  2d  a field: the same over time and up an axis (pitch, azimuth, frequency ...), a row a step of it,
      the first row its low end, drawn at the bottom
A 1d mask is a 2d one with one row and no axis: one code paints, draws and answers both.

Messages (Masks.route):
  mask <name> [<axis>] ...   a new mask (a lane) for each name; 2d: the axis after a name (pitch by default)
  <name> <verb> <args...>    to that mask only       e.g. violin clear, cello gradient
  <verb> <args...>           to every mask           e.g. clear
  verbs: clear, fill <0..1>, invert, gradient [<from> <to> [<start_ms> <end_ms>]], noise <amount> [<seed>],
         feather <cells>, shift <ms> [wrap|cut|hold] (less than a cell too: the cells keep their shape and sit
         offset_ms later), about <words...>, remove, bang;
         1d: range <low> <high>|none, log 0|1; 2d: y_axis <preset> | y_axis <name> <unit> <low> <high> [log] | y_axis <name> labels <label> ... [rows <n>] | y_axis <name> stops <v|label=v> ... [at <p> ...] [unit <u>] [rows <n>];
         to one mask only: name <new name>

The mouse, on the lane under it, and the keys held with it:
  drag            add       the weight rises where the brush passes (by strength, toward 1)
  option-drag     subtract  it falls (toward 0)
  shift-drag      blur      it softens (each cell toward its neighbours)
  wheel           the brush's size
  shift-wheel     its edge: up sharpens, down softens (hardness)
  cmd-wheel       its strength
  keys, from [key] → [prepend keypress] (the pointer over the box): [ ] size, { } soften / sharpen
The brush is a stretch of time on a 1d lane and a disc on a 2d one. A stroke builds up as it passes
again (an airbrush): strength 0.10 by default, so the weight comes in layers.

After a change (a stroke let go, a message) the box sends all its masks as one Max dictionary
(dictionary <name>, nothing else), a dictionary inside it for each mask by its name (Masks.dict):
  1d  {"name", "kind": "lane", "span_ms", "step_ms", "values": [w, ...], "range"?, "log"?, "about"?}
  2d  {"name", "kind": "field", "span_ms", "step_ms", "y_axis": {"name", "unit", "low", "high", "log"?, "labels"?, "stops"?: [{"at", "value", "label"?}]},
       "values": [[row low ...], ..., [row high ...]], "about"?}
  both, after a shift that is not whole cells: "offset_ms" (the cells sit that much later, under a cell) and
  "ends" (wrap, cut or hold: what is before the first cell)
What a mask drives, and how strictly, the prompt says by the mask's name: not the box.
The methods answer what changed as ["buffer_mask", <name>, <json> | "none"] lists; the box only asks
whether there are any.

Drawn: the lanes on a frame (bgcolor, frame px), empty in lanecolor, painted toward color, each name
inside its lane (dark or light by what is under it), a 2d lane's axis on its left edge, a grid every
grid_unit ms with its times on the last lane (show_grid, off by default; grid_color), the brush where
the pointer is (textcolor). The box may draw a 2d lane's cells itself (an Image: Masks.paint's
drawCells); rectangles otherwise. ECMAScript 5 with `exports` only.
*/
"use strict";

function need(name) {
  try {
    return require(name);
  } catch (e) {
    return require("./" + name);
  }
}

var base = need("bachmcp.gui.params.base.js");
var clamp = base.clamp, box = base.box, color = base.color, formatNumber = base.formatNumber, centsToName = base.centsToName;

var LIMITS = { minResolution: 1, maxCells: 240000, maxCols: 20000, minLength: 10, maxRadius: 400, maxMasks: 32, maxRows: 256, maxLabels: 24 };
var NAME = /^[A-Za-z_][A-Za-z0-9_\-.]*$/;
var AXES = {
  pitch: { unit: "mc", low: 3600, high: 9600, log: false, rows: 61 },        // a row a semitone
  azimuth: { unit: "deg", low: -180, high: 180, log: false, rows: 73 },      // a row every 5 degrees
  elevation: { unit: "deg", low: -90, high: 90, log: false, rows: 37 },
  frequency: { unit: "hz", low: 20, high: 20000, log: true, rows: 121 },     // a row every 1/12 decade
  distance: { unit: "m", low: 0, high: 30, log: false, rows: 61 },
  amount: { unit: "", low: 0, high: 1, log: false, rows: 33 },
  vowel: { labels: ["A", "E", "I", "O", "U"] }                                // equally far apart, LABEL_ROWS between
};
var LABEL_ROWS = 12;
var SHIFTS = ["wrap", "cut", "hold"];   // shift's ends   // rows between two labels
var UNITS = ["mc", "deg", "hz", "db", "m", "ms", ""];
// words a mask cannot be named: they are messages or attributes of the box
var RESERVED = ["mask", "remove", "name", "clear", "fill", "invert", "gradient", "noise", "feather", "shift", "range",
  "log", "about", "y_axis", "bang", "playhead", "keypress", "restore", "save", "length", "resolution", "radius",
  "strength", "hardness", "show_grid", "grid_unit", "grid_color", "bgcolor", "lanecolor", "color", "textcolor",
  "show_name", "frame"];
var VERBS = ["clear", "fill", "invert", "gradient", "noise", "feather", "shift", "range", "log", "about",
  "y_axis", "bang", "remove", "name"];

function zeros(n) {
  var a = new Array(n);
  for (var i = 0; i < n; i++) a[i] = 0;
  return a;
}

/** A seeded generator (xorshift32: ES5): the same seed, the same noise. */
function chances(seed) {
  var s = (Math.floor(Math.abs(Number(seed)) || 0) % 4294967295 + 1) >>> 0;
  return function () {
    s ^= s << 13; s >>>= 0;
    s ^= s >>> 17;
    s ^= s << 5; s >>>= 0;
    return s / 4294967296;
  };
}

/** The brush at d (0 its centre .. 1 its edge): full up to hardness, then a smooth fall to 0. */
function brush(d, hardness) {
  if (d >= 1) return 0;
  if (d <= hardness) return 1;
  var u = 1 - (d - hardness) / Math.max(1e-6, 1 - hardness);
  return u * u * (3 - 2 * u);
}

/** The cells as runs [thousandths, count, ...] (a mask has wide even stretches). */
function runs(cells) {
  var out = [], last = null, count = 0;
  for (var i = 0; i < cells.length; i++) {
    var v = Math.round(clamp(cells[i], 0, 1) * 1000);
    if (v === last) count++;
    else {
      if (last !== null) out.push(last, count);
      last = v;
      count = 1;
    }
  }
  if (last !== null) out.push(last, count);
  return out;
}

function unruns(list, n) {
  var out = [];
  for (var i = 0; i + 1 < list.length && out.length < n; i += 2) {
    for (var k = 0; k < list[i + 1] && out.length < n; k++) out.push(list[i] / 1000);
  }
  while (out.length < n) out.push(0);
  return out;
}

function timeText(ms) {
  return ms >= 1000 ? formatNumber(ms / 1000, 0.01) + " s" : formatNumber(ms, 1) + " ms";
}

function number(verb, x, what) {
  var n = Number(x);
  if (x === undefined || x === null || x === "" || !isFinite(n)) throw new Error(verb + ": " + what + " must be a number");
  return n;
}

function checkName(name) {
  var s = String(name);
  if (!NAME.test(s)) throw new Error("a mask's name: letters, digits, _ - . (not " + s + ")");
  if (RESERVED.indexOf(s) >= 0) throw new Error("a mask cannot be called " + s + ": it is a message of the box");
  return s;
}

/** The words after labels / stops: the items, then any of at <p>... , unit <u>, rows <n>. */
function splitTail(tokens, allowed) {
  var out = { items: [], at: [], unit: null, rows: null }, mode = "items", t;
  for (var i = 0; i < tokens.length; i++) {
    t = String(tokens[i]);
    if (t === "at" || t === "unit" || t === "rows") {
      if (allowed.indexOf(t) < 0) throw new Error("y_axis: " + t + " does not go here");
      mode = t;
      if (t !== "at" && i + 1 >= tokens.length) throw new Error("y_axis: " + t + " needs a value");
      continue;
    }
    if (mode === "items") out.items.push(t);
    else if (mode === "at") out.at.push(number("y_axis", t, "a position"));
    else if (mode === "unit") { out.unit = t === "none" ? "" : t; mode = "items"; }
    else { out.rows = number("y_axis", t, "rows"); mode = "items"; }
  }
  return out;
}

/** Rows between two neighbouring stops: the rows argument, else LABEL_ROWS; always inside the row limit. */
function rowsBetween(asked, count) {
  var want = asked === null ? LABEL_ROWS : Math.round(asked);
  if (want < 1) throw new Error("y_axis: rows is at least 1 (the rows between two stops)");
  return Math.max(1, Math.min(want, Math.floor((LIMITS.maxRows - 1) / (count - 1))));
}

/** y_axis <name> stops <v | label=v> ... [at <p> ...] [unit <u>] [rows <n>]: values at positions up the lane
 *  (equally spaced, or at 0..1 each), straight lines between; the values must rise. */
function stopsAxis(a) {
  if (!NAME.test(String(a[0]))) throw new Error("y_axis: its name, letters, digits, _ - .");
  var parts = splitTail(a.slice(2), ["at", "unit", "rows"]), n = parts.items.length, stops = [], seen = {}, i;
  if (n < 2) throw new Error("y_axis <name> stops <value> <value> ...: at least two stops");
  if (n > LIMITS.maxLabels) throw new Error("y_axis: at most " + LIMITS.maxLabels + " stops");
  var unit = parts.unit === null ? "" : parts.unit;
  if (UNITS.indexOf(unit) < 0) throw new Error("y_axis unit: one of mc deg hz db m ms none");
  if (parts.at.length && parts.at.length !== n) throw new Error("y_axis: at needs one position per stop (" + n + ")");
  for (i = 0; i < n; i++) {
    var tok = parts.items[i], eq = tok.indexOf("="), label = null, value;
    if (eq > 0) {
      label = tok.slice(0, eq);
      if (!NAME.test(label)) throw new Error("y_axis: a label is letters, digits, _ - . (not " + label + ")");
      if (seen[label]) throw new Error("y_axis: the label " + label + " twice");
      seen[label] = true;
      tok = tok.slice(eq + 1);
    }
    value = number("y_axis", tok, "a stop's value");
    var at = parts.at.length ? parts.at[i] : i / (n - 1);
    if (i > 0 && !(value > stops[i - 1].value)) throw new Error("y_axis: the values must rise, stop " + (i + 1) + " does not");
    if (i > 0 && !(at > stops[i - 1].at)) throw new Error("y_axis: the positions must rise");
    var stop = { at: at, value: value };
    if (label !== null) stop.label = label;
    stops.push(stop);
  }
  if (stops[0].at !== 0 || stops[n - 1].at !== 1) throw new Error("y_axis: the first position is 0 and the last 1");
  var per = rowsBetween(parts.rows, n);
  return { name: String(a[0]), unit: unit, low: stops[0].value, high: stops[n - 1].value, log: false, stops: stops,
    per: per, rows: (n - 1) * per + 1 };
}

/** An axis from its preset's name, or from <name> <unit> <low> <high> [log] (rows kept). Refusals throw. */
function makeAxis(a, rows) {
  var preset = AXES[String(a[0])];
  if (a.length === 1 && preset && preset.labels) return makeAxis([String(a[0]), "labels"].concat(preset.labels));
  if (a.length === 1 && preset) {
    return { name: String(a[0]), unit: preset.unit, low: preset.low, high: preset.high, log: preset.log, rows: preset.rows };
  }
  if (a.length >= 2 && String(a[1]) === "stops") return stopsAxis(a);
  if (a.length >= 2 && String(a[1]) === "labels") {   // y_axis <name> labels A E I O U [rows <n>]: categories, equally far apart
    if (!NAME.test(String(a[0]))) throw new Error("y_axis: its name, letters, digits, _ - .");
    var parts = splitTail(a.slice(2), ["rows"]);
    if (parts.unit || parts.at.length) throw new Error("y_axis labels: only rows <n> may follow the labels");
    var labels = parts.items;
    if (labels.length < 2) throw new Error("y_axis <name> labels <label> <label> ...: at least two labels");
    if (labels.length > LIMITS.maxLabels) throw new Error("y_axis: at most " + LIMITS.maxLabels + " labels");
    for (var i = 0; i < labels.length; i++) if (labels.indexOf(labels[i]) !== i) throw new Error("y_axis: the label " + labels[i] + " twice");
    // a label sits on every per-th row; the rows between are what a stroke passes through
    var per = rowsBetween(parts.rows, labels.length);
    return { name: String(a[0]), unit: "", low: 0, high: labels.length - 1, log: false, labels: labels,
      per: per, rows: (labels.length - 1) * per + 1 };
  }
  if (a.length < 4) throw new Error("y_axis <pitch|azimuth|elevation|frequency|distance|amount|vowel>, or y_axis <name> <unit> <low> <high> [log], or y_axis <name> labels <label> ...");
  if (!NAME.test(String(a[0]))) throw new Error("y_axis: its name, letters, digits, _ - .");
  var unit = String(a[1]) === "none" ? "" : String(a[1]);
  if (UNITS.indexOf(unit) < 0) throw new Error("y_axis unit: one of mc deg hz db m ms none");
  var lo = number("axis", a[2], "low"), hi = number("axis", a[3], "high"), log = String(a[4]) === "log";
  if (lo === hi) throw new Error("axis: low and high must differ");
  if (log && (lo <= 0 || hi <= 0)) throw new Error("axis: log needs low and high above 0");
  return { name: String(a[0]), unit: unit, low: lo, high: hi, log: log, rows: rows || 61 };
}

// ── One mask ────────────────────────────────────────────────────────────── //

/** A mask: rows x cols cells (row 0 the axis's low end); axis null: a 1d lane of one row. */
function Mask(name, cols, axis) {
  this.name = name;
  this.axis = axis || null;
  this.rows = axis ? axis.rows : 1;
  this.cols = cols;
  this.cells = zeros(this.rows * cols);
  this.range = null;       // 1d: [low, high], what 0..1 becomes
  this.log = false;
  this.about = "";
  this.offset = 0;         // ms the cells sit later than their grid (a shift less than a cell): 0 .. a cell
  this.frac = 0;           // the same in cells (offset / resolution): where they are drawn
  this.ends = "wrap";      // what comes in before the first cell when there is an offset (the last shift's)
  this.damage = "all";     // what changed since the box last drew its cells: "all", null or {c0, c1, r0, r1}
}

Mask.prototype.at = function (row, col) {
  return this.cells[row * this.cols + col];
};

Mask.prototype.touch = function (c0, c1, r0, r1) {
  if (this.damage === "all") return;
  if (!this.damage) this.damage = { c0: c0, c1: c1, r0: r0, r1: r1 };
  else {
    var d = this.damage;
    d.c0 = Math.min(d.c0, c0); d.c1 = Math.max(d.c1, c1); d.r0 = Math.min(d.r0, r0); d.r1 = Math.max(d.r1, r1);
  }
};

Mask.prototype.takeDamage = function () {
  var d = this.damage;
  this.damage = null;
  return d;
};

/** The cells resampled to rows x cols (bilinear). */
Mask.prototype.fit = function (rows, cols) {
  var old = this.cells, R = this.rows, C = this.cols, out = new Array(rows * cols);
  for (var r = 0; r < rows; r++) {
    var fr = R > 1 && rows > 1 ? r * (R - 1) / (rows - 1) : 0, r0 = Math.floor(fr), r1 = Math.min(R - 1, r0 + 1), ur = fr - r0;
    for (var c = 0; c < cols; c++) {
      var fc = C > 1 && cols > 1 ? c * (C - 1) / (cols - 1) : 0, c0 = Math.floor(fc), c1 = Math.min(C - 1, c0 + 1), uc = fc - c0;
      var top = old[r0 * C + c0] + (old[r0 * C + c1] - old[r0 * C + c0]) * uc;
      var bot = old[r1 * C + c0] + (old[r1 * C + c1] - old[r1 * C + c0]) * uc;
      out[r * cols + c] = top + (bot - top) * ur;
    }
  }
  this.rows = rows;
  this.cols = cols;
  this.cells = out;
  this.damage = "all";
};

/** The columns kept as they are (their times), cut, or 0 after. */
Mask.prototype.keepTimes = function (cols) {
  var C = this.cols, out = zeros(this.rows * cols);
  for (var r = 0; r < this.rows; r++) for (var c = 0; c < Math.min(C, cols); c++) out[r * cols + c] = this.cells[r * C + c];
  this.cols = cols;
  this.cells = out;
  this.damage = "all";
};

/** The cells moved d whole cells along time (+ later), what comes in by ends. */
Mask.prototype.move = function (d, ends) {
  var R = this.rows, C = this.cols, cells = this.cells, out = new Array(cells.length), r, c, k;
  for (r = 0; r < R; r++) {
    for (c = 0; c < C; c++) {
      k = c - d;   // the new cell c is the old cell c - d
      if (k < 0 || k >= C) {
        if (ends === "cut") { out[r * C + c] = 0; continue; }
        k = ends === "hold" ? (k < 0 ? 0 : C - 1) : ((k % C) + C) % C;
      }
      out[r * C + c] = cells[r * C + k];
    }
  }
  this.cells = out;
  this.damage = "all";
};

/** The offset (ms) kept within one cell of step ms: the whole cells of it move the cells themselves. */
Mask.prototype.settle = function (step) {
  var d = Math.floor(this.offset / step + 1e-9);
  if (d) this.move(d, this.ends);
  this.offset -= d * step;
  if (this.offset < 1e-6 || this.offset > step - 1e-6) this.offset = 0;
  this.frac = this.offset / step;
  this.damage = "all";
};

Mask.prototype.json = function (step) {
  var q = function (v) { return Math.round(v * 1000) / 1000; }, out;
  if (this.axis) {
    var values = [];
    for (var r = 0; r < this.rows; r++) values.push(this.cells.slice(r * this.cols, (r + 1) * this.cols).map(q));
    var axis = { name: this.axis.name, unit: this.axis.unit, low: this.axis.low, high: this.axis.high };
    if (this.axis.log) axis.log = true;
    if (this.axis.labels) axis.labels = this.axis.labels.slice();
    if (this.axis.stops) axis.stops = this.axis.stops.map(function (t) { return t.label ? { at: t.at, value: t.value, label: t.label } : { at: t.at, value: t.value }; });
    out = { name: this.name, kind: "field", span_ms: (this.cols - 1) * step, step_ms: step, y_axis: axis, values: values };
  } else {
    out = { name: this.name, kind: "lane", span_ms: (this.cols - 1) * step, step_ms: step, values: this.cells.map(q) };
    if (this.range) {
      out.range = [this.range[0], this.range[1]];
      if (this.log) out.log = true;
    }
  }
  if (this.offset) {   // the cells sit offset_ms later than every step_ms from 0; before the first, ends
    out.offset_ms = Math.round(this.offset * 1000) / 1000;
    out.ends = this.ends;
  }
  if (this.about) out.about = this.about;
  return out;
};

/** One verb on this mask (step: ms a column); true when the mask changed. Refusals throw. */
Mask.prototype.apply = function (verb, a, step) {
  var cells = this.cells, n = cells.length, R = this.rows, C = this.cols, span = (C - 1) * step, i, r, c;
  switch (verb) {
    case "clear":
      for (i = 0; i < n; i++) cells[i] = 0;
      this.damage = "all";
      return true;
    case "fill": {
      var v = clamp(number(verb, a[0], "the weight"), 0, 1);
      for (i = 0; i < n; i++) cells[i] = v;
      this.damage = "all";
      return true;
    }
    case "invert":
      for (i = 0; i < n; i++) cells[i] = 1 - cells[i];
      this.damage = "all";
      return true;
    case "gradient": {   // gradient [<from> <to> [<start_ms> <end_ms>]]: along time over that part, the rest kept
      var from = a.length ? clamp(number(verb, a[0], "from"), 0, 1) : 0;
      var to = a.length > 1 ? clamp(number(verb, a[1], "to"), 0, 1) : 1;
      var s = a.length > 2 ? clamp(number(verb, a[2], "start_ms"), 0, span) : 0;
      var e = a.length > 3 ? clamp(number(verb, a[3], "end_ms"), 0, span) : span;
      if (e <= s) throw new Error("gradient: end_ms after start_ms");
      for (c = 0; c < C; c++) {
        var t = c * step;
        if (t < s || t > e) continue;
        for (r = 0; r < R; r++) cells[r * C + c] = from + (to - from) * (t - s) / (e - s);
      }
      this.damage = "all";
      return true;
    }
    case "noise": {     // noise <amount> [<seed>]: every cell moved by chance, within 0..1
      var amount = clamp(number(verb, a[0], "amount"), 0, 1), rnd = chances(a.length > 1 ? number(verb, a[1], "seed") : 1);
      for (i = 0; i < n; i++) cells[i] = clamp(cells[i] + amount * (2 * rnd() - 1), 0, 1);
      this.damage = "all";
      return true;
    }
    case "feather": {   // feather <cells>: softened (a box blur, three times; 2d: both ways)
      var k = Math.round(number(verb, a[0], "cells"));
      if (k < 1) throw new Error("feather: at least 1 cell");
      for (var pass = 0; pass < 3; pass++) {
        var src = this.cells, out = new Array(n), j, sum, m;
        for (r = 0; r < R; r++) {
          for (c = 0; c < C; c++) {
            sum = 0; m = 0;
            for (j = Math.max(0, c - k); j <= Math.min(C - 1, c + k); j++) { sum += src[r * C + j]; m++; }
            out[r * C + c] = sum / m;
          }
        }
        if (R > 1) {
          var tmp = out.slice();
          for (c = 0; c < C; c++) {
            for (r = 0; r < R; r++) {
              sum = 0; m = 0;
              for (j = Math.max(0, r - k); j <= Math.min(R - 1, r + k); j++) { sum += tmp[j * C + c]; m++; }
              out[r * C + c] = sum / m;
            }
          }
        }
        this.cells = out;
      }
      this.damage = "all";
      return true;
    }
    case "shift": {     // shift <ms> [wrap|cut|hold]: along time, + later, - earlier; cells never averaged
      var how = a.length > 1 ? String(a[1]) : "wrap";
      if (SHIFTS.indexOf(how) < 0) throw new Error("shift: " + how + "? wrap (what leaves one end comes in at the other), cut (0 comes in) or hold (the end cell's weight comes in)");
      var by = number(verb, a[0], "the amount (ms)");
      if (!by) return false;
      this.ends = how;
      this.offset += by;
      this.settle(step);
      return true;
    }
    case "range": {
      if (this.axis) throw new Error(this.name + ": a 2d mask has a y_axis, not a range (y_axis ...)");
      if (!a.length || String(a[0]) === "none") {
        this.range = null;
        return true;
      }
      var lo = number(verb, a[0], "low"), hi = number(verb, a[1], "high");
      if (lo === hi) throw new Error("range: low and high must differ");
      if (this.log && (lo <= 0 || hi <= 0)) throw new Error("range: log needs both ends above 0");
      this.range = [lo, hi];
      return true;
    }
    case "log": {
      if (this.axis) throw new Error(this.name + ": a 2d mask's log is in its y_axis (y_axis <name> <unit> <low> <high> log)");
      var on = Boolean(number(verb, a[0], "log"));
      if (on && this.range && (this.range[0] <= 0 || this.range[1] <= 0)) throw new Error("log: the range must be above 0");
      this.log = on;
      return true;
    }
    case "y_axis": {
      if (!this.axis) throw new Error(this.name + ": a 1d mask has no y_axis (range, log)");
      var ax = makeAxis(a, this.rows);
      this.axis = ax;
      if (ax.rows !== this.rows) this.fit(ax.rows, C);
      this.damage = "all";
      return true;
    }
    case "about":
      this.about = a.join(" ");
      return true;
    default:
      throw new Error("bachmcp.mask: no message " + verb);
  }
};

/** A value on the axis at u (0..1, log geometrically). */
Mask.prototype.axisValue = function (u) {
  var x = this.axis;
  if (x.stops) {
    var st = x.stops, k = 1;
    while (k < st.length - 1 && u > st[k].at) k++;
    return st[k - 1].value + (st[k].value - st[k - 1].value) * clamp((u - st[k - 1].at) / (st[k].at - st[k - 1].at), 0, 1);
  }
  return x.log ? x.low * Math.pow(x.high / x.low, u) : x.low + (x.high - x.low) * u;
};

Mask.prototype.axisText = function (v) {
  var unit = this.axis.unit;
  if (this.axis.stops) {
    for (var k = 0; k < this.axis.stops.length; k++) {
      if (this.axis.stops[k].label && this.axis.stops[k].value === v) return this.axis.stops[k].label;
    }
  }
  if (this.axis.labels) return this.axis.labels[clamp(Math.round(v), 0, this.axis.labels.length - 1)];
  if (unit === "mc") return centsToName(Math.round(v / 100) * 100);
  if (unit === "hz") return v >= 1000 ? formatNumber(v / 1000, 0.1) + "k" : formatNumber(v, 1);
  if (unit === "deg") return formatNumber(v, 1) + "°";
  if (unit === "m") return formatNumber(v, 0.1) + " m";
  return formatNumber(v, Math.abs(this.axis.high - this.axis.low) <= 2 ? 0.01 : 0.1);
};

Mask.prototype.snapshot = function () {
  return { name: this.name, rows: this.rows, y_axis: this.axis, cells: runs(this.cells),
    range: this.range, log: this.log, about: this.about, offset: this.offset, ends: this.ends };
};

/** A saved mask as this box holds them (dims 1 or 2, cols); null when it cannot be one here. */
Mask.restore = function (s, cols, dims) {
  if (!s || !NAME.test(String(s.name)) || RESERVED.indexOf(String(s.name)) >= 0) return null;
  var axis = null;
  if (dims === 2) {
    try {
      var sa = s.y_axis || s.axis;   // "axis" is what older patches saved
      axis = !sa ? makeAxis(["pitch"])
        : sa.labels ? makeAxis([sa.name, "labels"].concat(sa.labels, ["rows", sa.per || LABEL_ROWS]), s.rows)
        : sa.stops ? makeAxis([sa.name, "stops"].concat(sa.stops.map(function (t) { return (t.label ? t.label + "=" : "") + t.value; }),
            ["at"], sa.stops.map(function (t) { return t.at; }), ["unit", sa.unit || "none", "rows", sa.per || LABEL_ROWS]), s.rows)
        : makeAxis([sa.name, sa.unit || "none", sa.low, sa.high].concat(sa.log ? ["log"] : []), s.rows);
    } catch (e) {
      axis = makeAxis(["pitch"]);
    }
    if (!axis.labels && !axis.stops) axis.rows = clamp(Math.round(Number(s.rows) || axis.rows), 2, LIMITS.maxRows);
  }
  var m = new Mask(String(s.name), cols, axis);
  var saved = Number(s.rows) || 1;
  if (dims === 2 && saved !== m.rows) return m;   // saved otherwise: empty here
  m.cells = unruns(s.cells || [], m.rows * cols);
  if (!axis) {
    m.range = s.range && s.range.length === 2 ? [Number(s.range[0]), Number(s.range[1])] : null;
    m.log = Boolean(s.log && m.range);
  }
  m.about = s.about || "";
  m.offset = Math.max(0, Number(s.offset) || 0);
  m.ends = SHIFTS.indexOf(s.ends) >= 0 ? s.ends : "wrap";
  return m;
};

// ── The box: its masks, their time, the brush, the look ─────────────────── //

/** names: the box's arguments (2d: a name may be followed by an axis preset's name). dims: 1 or 2. */
function Masks(names, dims) {
  this.dims = dims === 2 ? 2 : 1;
  this.length = 30000;     // ms
  this.resolution = 50;    // ms a column
  this.masks = [];
  // the brush
  this.radius = 24;        // px
  this.strength = 0.1;
  this.hardness = 0.5;
  // the look (the box's attributes)
  this.look = { bgcolor: [0, 0, 0, 1], lanecolor: [0.13, 0.13, 0.14, 1], color: [1, 1, 1, 1],
    textcolor: [1, 1, 1, 0.55], grid_color: [1, 1, 1, 0.12], show_grid: 0, grid_unit: 1000, show_name: 1, frame: 3 };
  this.size = [400, 60];
  this.stroke = null;
  this.hover = null;
  this.playhead = -1;
  try {
    this.route("mask", names || []);
  } catch (e) {
    // a bad argument is left out; the box says so when a message names it
  }
}

Masks.prototype.cols = function () {
  return Math.round(this.length / this.resolution) + 1;
};

Masks.prototype.span = function () {
  return (this.cols() - 1) * this.resolution;
};

Masks.prototype.find = function (name) {
  for (var i = 0; i < this.masks.length; i++) if (this.masks[i].name === String(name)) return this.masks[i];
  return null;
};

Masks.prototype.add = function (name, axisName) {
  var s = checkName(name);
  if (this.find(s)) return null;
  if (this.masks.length >= LIMITS.maxMasks) throw new Error("mask: at most " + LIMITS.maxMasks + " masks in one box");
  var axis = this.dims === 2 ? makeAxis([axisName || "pitch"]) : null;
  if (axis && axis.rows * this.cols() > LIMITS.maxCells) throw new Error("mask: too many cells (a coarser resolution, or shorter)");
  var m = new Mask(s, this.cols(), axis);
  this.masks.push(m);
  return m;
};

Masks.prototype.out = function (m) {
  return ["buffer_mask", m.name, m.json(this.resolution)];
};

Masks.prototype.names = function () {
  return this.masks.map(function (m) { return m.name; }).join(", ") || "none (mask <name>)";
};

/**
 * A message: mask <names...> | <name> <verb> <args...> | <verb> <args...> (every mask).
 * What it changed, as messages to send. Refusals throw.
 */
Masks.prototype.route = function (verb, args) {
  var a = args || [], out = [], i;
  verb = String(verb);
  if (verb === "mask") {   // 2d: mask violin pitch cello frequency: a name, then its axis if one is named
    if (!a.length) throw new Error("mask <name>: which mask?");
    for (i = 0; i < a.length; i++) {
      var name = a[i], axisName = this.dims === 2 && i + 1 < a.length && AXES[String(a[i + 1])] ? String(a[++i]) : null;
      var made = this.add(name, axisName);
      if (made) out.push(this.out(made));
    }
    return out;
  }
  if (verb === "playhead") {
    this.playhead = number(verb, a[0], "ms");
    return [];
  }
  var one = this.find(verb);
  if (one) {
    if (!a.length) throw new Error(verb + " <verb>: e.g. " + verb + " clear");
    return this.toMask(one, String(a[0]), a.slice(1));
  }
  if (VERBS.indexOf(verb) < 0) {
    throw new Error(NAME.test(verb) && RESERVED.indexOf(verb) < 0 ? "no mask " + verb + "; the masks: " + this.names()
      : "bachmcp.mask: no message " + verb);
  }
  if (verb === "name") throw new Error("name: say which mask, <mask> name <new name>");
  var all = this.masks.slice();
  for (i = 0; i < all.length; i++) out = out.concat(this.toMask(all[i], verb, a));
  return out;
};

/** A verb to one mask: its messages out. */
Masks.prototype.toMask = function (m, verb, a) {
  if (verb === "bang") return [this.out(m)];
  if (verb === "remove") {
    this.masks.splice(this.masks.indexOf(m), 1);
    return [["buffer_mask", m.name, "none"]];
  }
  if (verb === "name") {
    var s = checkName(a[0]);
    if (s === m.name) return [];
    if (this.find(s)) throw new Error("name: there is a mask " + s + " already");
    var was = m.name;
    m.name = s;
    return [["buffer_mask", was, "none"], this.out(m)];
  }
  if (VERBS.indexOf(verb) < 0) throw new Error(m.name + ": no message " + verb);
  if (verb === "axis" && makeAxis(a, m.rows).rows * m.cols > LIMITS.maxCells) throw new Error("axis: too many cells");
  return m.apply(verb, a, this.resolution) ? [this.out(m)] : [];
};

/** The box's output: every mask by its name, {<name>: its JSON, ...} (a Max dictionary of dictionaries). */
Masks.prototype.dict = function () {
  var out = {};
  for (var i = 0; i < this.masks.length; i++) out[this.masks[i].name] = this.masks[i].json(this.resolution);
  return out;
};

/** Every mask out. */
Masks.prototype.bang = function () {
  var self = this;
  return this.masks.map(function (m) { return self.out(m); });
};

// ── Settings: the box's attributes ──────────────────────────────────────── //

Masks.prototype.mostRows = function () {
  var most = 1;
  for (var i = 0; i < this.masks.length; i++) most = Math.max(most, this.masks[i].rows);
  return most;
};

/** One attribute: what it changed, as messages to send ([] none). Refusals throw. */
Masks.prototype.set = function (key, a) {
  a = a || [];
  var i, cols;
  switch (key) {
    case "length": {   // the duration of every mask: the cells' times stay, cut, or 0 after
      var ms = number(key, a[0], "the length (ms)");
      if (ms < LIMITS.minLength) throw new Error("length: at least " + LIMITS.minLength + " ms");
      cols = Math.round(ms / this.resolution) + 1;
      if (cols > LIMITS.maxCols || cols * this.mostRows() > LIMITS.maxCells) throw new Error("length: too many cells (a coarser resolution)");
      this.length = ms;
      for (i = 0; i < this.masks.length; i++) this.masks[i].keepTimes(cols);
      return this.bang();
    }
    case "resolution": {   // ms a column: every mask resampled
      var step = number(key, a[0], "the resolution (ms)");
      if (step < LIMITS.minResolution) throw new Error("resolution: at least " + LIMITS.minResolution + " ms");
      cols = Math.round(this.length / step) + 1;
      if (cols > LIMITS.maxCols || cols * this.mostRows() > LIMITS.maxCells) throw new Error("resolution: too many cells");
      var span = this.span();
      this.resolution = step;
      for (i = 0; i < this.masks.length; i++) {
        var m = this.masks[i];
        // the times kept: resampled over the same span, then cut or padded to the length
        m.fit(m.rows, Math.round(span / step) + 1);
        m.keepTimes(cols);
        m.settle(step);   // the offset stays in ms: whole cells of the new resolution move the cells
      }
      return this.bang();
    }
    case "radius":
      this.radius = clamp(number(key, a[0], "the radius (px)"), 1, LIMITS.maxRadius);
      return [];
    case "strength":
      this.strength = clamp(number(key, a[0], "the strength"), 0, 1);
      return [];
    case "hardness":
      this.hardness = clamp(number(key, a[0], "the hardness"), 0, 1);
      return [];
    case "show_grid": case "show_name":
      this.look[key] = number(key, a[0], key) ? 1 : 0;
      return [];
    case "grid_unit":
      this.look.grid_unit = Math.max(1, number(key, a[0], "the grid unit (ms)"));
      return [];
    case "frame":
      this.look.frame = clamp(number(key, a[0], "the frame (px)"), 0, 40);
      return [];
    case "bgcolor": case "lanecolor": case "color": case "textcolor": case "grid_color": {
      if (a.length < 3) throw new Error(key + ": r g b [a], 0..1");
      this.look[key] = [clamp(number(key, a[0], "r"), 0, 1), clamp(number(key, a[1], "g"), 0, 1),
        clamp(number(key, a[2], "b"), 0, 1), a.length > 3 ? clamp(number(key, a[3], "a"), 0, 1) : 1];
      for (i = 0; i < this.masks.length; i++) this.masks[i].damage = "all";
      return [];
    }
    default:
      throw new Error("bachmcp.mask: no attribute " + key);
  }
};

// ── Where things are ────────────────────────────────────────────────────── //

/** The lanes, top to bottom: [{x, y, w, h}], one a mask. */
Masks.prototype.lanes = function () {
  var f = this.look.frame, n = this.masks.length, gap = Math.max(1, Math.round(f));
  var w = Math.max(4, this.size[0] - 2 * f), all = Math.max(4, this.size[1] - 2 * f);
  var h = n ? Math.max(2, (all - gap * (n - 1)) / n) : all, out = [];
  for (var i = 0; i < n; i++) out.push({ x: f, y: f + i * (h + gap), w: w, h: h });
  return out;
};

/** The lane under a point: its index, or -1. */
Masks.prototype.laneAt = function (x, y) {
  var ls = this.lanes();
  for (var i = 0; i < ls.length; i++) {
    var r = ls[i];
    if (x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h) return i;
  }
  return -1;
};

/** A cell's centre on the screen: column c at x, row 0 at the bottom. */
function cellX(m, r, c) { return r.x + (m.cols > 1 ? (c + m.frac) / (m.cols - 1) : 0.5) * r.w; }
function cellY(m, r, row) { return m.rows > 1 ? r.y + r.h - (row + 0.5) * r.h / m.rows : r.y + r.h / 2; }

// ── The mouse and the keys ──────────────────────────────────────────────── //

Masks.prototype.mouseDown = function (x, y, mods) {
  mods = mods || {};
  this.stroke = null;
  var i = this.laneAt(x, y);
  if (i < 0) return [];
  var tool = mods.shift ? "blur" : mods.alt ? "subtract" : "add";
  this.stroke = { lane: i, tool: tool, last: [x, y], changed: false };
  this.hover = [x, y];
  this.dab(x, y);
  return [];
};

Masks.prototype.mouseDrag = function (x, y) {
  var s = this.stroke;
  if (!s) return [];
  this.hover = [x, y];
  var dx = x - s.last[0], dy = this.masks[s.lane] && this.masks[s.lane].rows > 1 ? y - s.last[1] : 0;
  var d = Math.sqrt(dx * dx + dy * dy), spacing = Math.max(1, this.radius * 0.25), steps = Math.floor(d / spacing);
  for (var i = 1; i <= steps; i++) this.dab(s.last[0] + dx * spacing * i / d, s.last[1] + dy * spacing * i / d);
  if (steps) s.last = [s.last[0] + dx * spacing * steps / d, s.last[1] + dy * spacing * steps / d];
  return [];
};

/** The gesture ends: the mask, as a message to send, when it changed. */
Masks.prototype.mouseUp = function () {
  var s = this.stroke;
  this.stroke = null;
  return s && s.changed && this.masks[s.lane] ? [this.out(this.masks[s.lane])] : [];
};

Masks.prototype.mouseMove = function (x, y) {
  var was = this.hover;
  this.hover = x === null || this.laneAt(x, y) < 0 ? null : [x, y];
  return Boolean(was || this.hover);
};

/** One dab at (x, y) on the stroke's lane: each cell under the brush moves by strength times the brush there. */
Masks.prototype.dab = function (x, y) {
  var s = this.stroke, m = this.masks[s.lane];
  if (!m) return;
  var r = this.lanes()[s.lane], R = this.radius, C = m.cols, rows = m.rows, cells = m.cells;
  var cw = r.w / Math.max(1, C - 1), rh = r.h / rows;
  var c0 = Math.max(0, Math.floor((x - R - r.x) / cw - m.frac)), c1 = Math.min(C - 1, Math.ceil((x + R - r.x) / cw - m.frac));
  var r0 = 0, r1 = rows - 1;
  if (rows > 1) {
    r0 = clamp(Math.floor((r.y + r.h - (y + R)) / rh), 0, rows - 1);
    r1 = clamp(Math.ceil((r.y + r.h - (y - R)) / rh), 0, rows - 1);
  }
  var before = s.tool === "blur" ? cells.slice() : null, row, c;
  for (row = r0; row <= r1; row++) {
    var dy = rows > 1 ? cellY(m, r, row) - y : 0;
    for (c = c0; c <= c1; c++) {
      var dx = cellX(m, r, c) - x, f = this.strength * brush(Math.sqrt(dx * dx + dy * dy) / R, this.hardness);
      if (f <= 0) continue;
      var k = row * C + c;
      if (s.tool === "add") cells[k] += (1 - cells[k]) * f;
      else if (s.tool === "subtract") cells[k] -= cells[k] * f;
      else {
        var sum = 0, n = 0;
        for (var j = Math.max(0, c - 1); j <= Math.min(C - 1, c + 1); j++) {
          for (var i = Math.max(0, row - 1); i <= Math.min(rows - 1, row + 1); i++) { sum += before[i * C + j]; n++; }
        }
        cells[k] = before[k] + (sum / n - before[k]) * Math.min(1, f * 4);
      }
      s.changed = true;
    }
  }
  m.touch(c0, c1, r0, r1);
};

/** The wheel over the box: size; shift: the edge (up sharpens, down softens); cmd: strength. Continuous. */
Masks.prototype.wheel = function (dy, mods) {
  mods = mods || {};
  var d = clamp(Number(dy) || 0, -1, 1);
  if (!d) return false;
  if (mods.shift) this.hardness = clamp(this.hardness + 0.05 * d, 0, 1);
  else if (mods.cmd) this.strength = clamp(this.strength + 0.01 * d, 0.01, 1);
  else this.radius = clamp(this.radius * Math.pow(1.15, d), 2, LIMITS.maxRadius);
  return true;
};

/** A key from [key] (its ascii): [ ] size, { } soften / sharpen. true when it did something. */
Masks.prototype.key = function (ascii) {
  var ch = String.fromCharCode(Number(ascii));
  if (ch === "[") this.wheel(-1, {});
  else if (ch === "]") this.wheel(1, {});
  else if (ch === "{") this.wheel(-1, { shift: true });
  else if (ch === "}") this.wheel(1, { shift: true });
  else return false;
  return true;
};

// ── Drawing ─────────────────────────────────────────────────────────────── //

/** A weight's colour: lanecolor toward color. */
Masks.prototype.cellColor = function (v) {
  var A = this.look.lanecolor, B = this.look.color, u = clamp(v, 0, 1);
  return [A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u, A[2] + (B[2] - A[2]) * u, A[3] + (B[3] - A[3]) * u];
};

/** A lane's cells as rectangles: runs of alike weights (64 levels) in each row. */
Masks.prototype.paintCells = function (g, m, r) {
  var C = m.cols, cw = r.w / Math.max(1, C - 1), rh = r.h / m.rows;
  for (var row = 0; row < m.rows; row++) {
    var y0 = m.rows > 1 ? r.y + r.h - (row + 1) * rh : r.y, h = m.rows > 1 ? rh + 0.5 : r.h, start = 0, level = -1, f = m.frac;
    if (f > 0.5 && m.ends !== "cut") {   // before the first cell: the last (wrap) or the first (hold)
      var lead = clamp(m.cells[row * C + (m.ends === "hold" ? 0 : C - 1)], 0, 1);
      if (lead > 0) box(g, r.x, y0, Math.min(r.w, (f - 0.5) * cw) + 0.5, h, this.cellColor(lead));
    }
    for (var c = 0; c <= C; c++) {
      var lv = c < C ? Math.round(clamp(m.cells[row * C + c], 0, 1) * 64) : -2;
      if (lv === level) continue;
      if (c > 0 && level > 0) {
        var x0 = Math.max(r.x, r.x + (start + f - 0.5) * cw), x1 = Math.min(r.x + r.w, r.x + (c + f - 0.5) * cw);
        box(g, x0, y0, x1 - x0 + 0.5, h, this.cellColor(level / 64));
      }
      start = c;
      level = lv;
    }
  }
};

/**
 * Draws the box. drawCells(g, mask, lane rect): the box's own drawing of a 2d lane's cells (an Image);
 * false or missing: rectangles.
 */
Masks.prototype.paint = function (g, drawCells) {
  var L = this.look, A = L.lanecolor, span = this.span(), lanes = this.lanes(), self = this;
  box(g, 0, 0, this.size[0], this.size[1], L.bgcolor);
  if (!this.masks.length) {
    g.select_font_face(base.THEME.font);
    g.set_font_size(11);
    color(g, L.textcolor);
    g.move_to(L.frame + 5, Math.min(this.size[1] - 4, L.frame + 14));
    g.show_text(this.dims === 2 ? "mask <name> [<axis>]" : "mask <name>");
    return;
  }
  // text read on any weight: dark or light by what is under it, with a halo of the other
  var ink = function (m, r, text, x, y, size, alpha) {
    var C = m.cols, cw = r.w / Math.max(1, C - 1), rh = r.h / m.rows;
    g.select_font_face(base.THEME.font);
    g.set_font_size(size);
    var tw = g.text_measure(text)[0];
    var c0 = clamp(Math.floor((x - r.x) / cw), 0, C - 1), c1 = clamp(Math.ceil((x + tw - r.x) / cw), 0, C - 1);
    var r0 = 0, r1 = m.rows - 1;
    if (m.rows > 1) {
      r0 = clamp(Math.floor((r.y + r.h - y) / rh), 0, m.rows - 1);
      r1 = clamp(Math.ceil((r.y + r.h - (y - size)) / rh), 0, m.rows - 1);
    }
    var sum = 0, n = 0;
    for (var row = r0; row <= r1; row++) for (var c = c0; c <= c1; c++) { sum += clamp(m.cells[row * C + c], 0, 1); n++; }
    var under = self.cellColor(sum / Math.max(1, n));
    var light = 0.2126 * under[0] + 0.7152 * under[1] + 0.0722 * under[2] > 0.5;
    var fg = light ? [0, 0, 0, alpha] : [1, 1, 1, alpha], halo = light ? [1, 1, 1, alpha * 0.5] : [0, 0, 0, alpha * 0.5];
    var at = [[-1, 0], [1, 0], [0, -1], [0, 1]];
    color(g, halo);
    for (var k = 0; k < at.length; k++) {
      g.move_to(x + at[k][0], y + at[k][1]);
      g.show_text(text);
    }
    color(g, fg);
    g.move_to(x, y);
    g.show_text(text);
  };
  for (var li = 0; li < this.masks.length; li++) {
    var m = this.masks[li], r = lanes[li];
    box(g, r.x, r.y, r.w, r.h, A);
    if (!(m.rows > 1 && drawCells && drawCells(g, m, r))) this.paintCells(g, m, r);
    if (L.show_grid && L.grid_unit / span * r.w >= 3) {
      // a line every grid_unit; on the last lane its time beside it, as often as there is room
      var px = L.grid_unit / span * r.w, every = Math.max(1, Math.ceil(44 / px)), last = li === this.masks.length - 1;
      for (var t = L.grid_unit, k = 1; t < span - 1e-9; t += L.grid_unit, k++) {
        var gx = Math.round(r.x + t / span * r.w);
        box(g, gx, r.y, 1, r.h, L.grid_color);
        if (last && k % every === 0 && r.h >= 24) ink(m, r, timeText(t), gx + 3, r.y + r.h - 4, 9, 0.75);
      }
    }
    var nameAt = r.x + 5;
    if (m.axis && r.h >= 30) {
      // the axis on the left edge: its values at even steps, as many as there is room for
      var marks = clamp(Math.floor(r.h / 26), 1, 8), stops = m.axis.stops;
      if (m.axis.labels) marks = m.axis.labels.length - 1;   // a label, each at its own row
      if (stops) marks = stops.length - 1;                    // a stop, each at its own place
      for (var q = 0; q <= marks; q++) {
        var u = stops ? stops[q].at : q / marks, yy = r.y + r.h - u * r.h;
        var ty = q === 0 ? r.y + r.h - 3 : q === marks ? r.y + 9 : yy + 3;
        if (q === marks && L.show_name && !m.axis.labels && !stops) continue;   // the top: the name's place
        ink(m, r, m.axisText(stops ? stops[q].value : m.axisValue(u)), r.x + 3, ty, 9, 0.7);
      }
      nameAt = r.x + 3;
    }
    if (L.show_name && r.h >= 10) ink(m, r, m.axis ? m.name + " · " + m.axis.name : m.name, nameAt, r.y + Math.min(13, r.h - 2), 11, 0.9);
  }
  var top = lanes[0], bottom = lanes[lanes.length - 1];
  if (this.playhead >= 0 && this.playhead <= span) {
    box(g, Math.round(top.x + this.playhead / span * top.w), top.y, 1, bottom.y + bottom.h - top.y, L.textcolor);
  }
  if (this.hover) {   // the brush: its reach and its full part (the edge)
    var hx = this.hover[0], hy = this.hover[1];
    color(g, [L.textcolor[0], L.textcolor[1], L.textcolor[2], 0.8]);
    g.set_line_width(1);
    g.arc(hx, hy, this.radius, 0, 2 * Math.PI);
    g.stroke();
    if (this.hardness > 0.02) {
      color(g, [L.textcolor[0], L.textcolor[1], L.textcolor[2], 0.35]);
      g.arc(hx, hy, this.radius * this.hardness, 0, 2 * Math.PI);
      g.stroke();
    }
  }
};

// ── Saved with the patch (the masks; the attributes save themselves) ────── //

Masks.prototype.snapshot = function () {
  return { dims: this.dims, length: this.length, resolution: this.resolution,
    masks: this.masks.map(function (m) { return m.snapshot(); }) };
};

Masks.prototype.restore = function (s) {
  if (s && s.step_ms && s.cols && !s.resolution) {   // [bachmcp.mask.paint]'s save, before: one field
    s = { length: (Number(s.cols) - 1) * Number(s.step_ms), resolution: Number(s.step_ms), masks: [s] };
  }
  if (!s || !(Number(s.resolution) >= LIMITS.minResolution) || !(Number(s.length) >= LIMITS.minLength)) return;
  this.resolution = Number(s.resolution);
  this.length = Number(s.length);
  var cols = this.cols(), list = s.masks || (s.name ? [s] : []), masks = [];   // s.name: a box of one mask, saved before
  for (var i = 0; i < list.length && masks.length < LIMITS.maxMasks; i++) {
    var m = Mask.restore(list[i], cols, this.dims);
    if (m) m.settle(this.resolution);
    if (m && !masks.some(function (x) { return x.name === m.name; })) masks.push(m);
  }
  this.masks = masks;
};

exports.Masks = Masks;
exports.Mask = Mask;
exports.AXES = AXES;
exports.brush = brush;
exports.LIMITS = LIMITS;
exports.RESERVED = RESERVED;
