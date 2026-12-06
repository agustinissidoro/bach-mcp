/*
bachmcp.gui.params.elements.js
------------------------------
One element per parameter type: slider, range, toggle, menu, seed, curve, list
(and knob: a slider drawn as a dial, for synth and fx panels).
Each one holds its value, draws itself and turns mouse gestures into a new value;
makeElement(spec) makes the right one for a parameter as the runner describes it:
  { name: "times", type: "slider", range: [1, 64], step: 1, unit: "", value: 16, default: 16 }

The runner also says what a number is (`kind`: pitch, interval, time or plain)
and where a drag snaps to (`grid`): a pitch shows as a name, midicents or MIDI,
an interval as cents or semitones (click the value text to switch).

The panel sets each element's `scale` (its size: bigger panels draw bigger) and
`resolution` (the value one pixel of its control moves). The bigger the control,
the more precise it gets: finer marks under sliders and in lists and curves, one
more decimal for a free value once a pixel is worth it, each bar's value written
in a list once the bars are wide enough.

Written in ECMAScript 5, because jsui runs Max's legacy JavaScript engine (it
also runs unchanged in v8ui and in Node, where the tests draw it on a mock).
jsui's require gives a module only `exports`, so every name leaves through it.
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
var THEME = base.THEME,
  M = base.M,
  clamp = base.clamp,
  tidy = base.tidy,
  snap = base.snap,
  formatNumber = base.formatNumber,
  centsToName = base.centsToName,
  DISPLAYS = base.DISPLAYS,
  copy = base.copy,
  same = base.same,
  inside = base.inside,
  color = base.color,
  box = base.box,
  rounded = base.rounded,
  dot = base.dot,
  label = base.label,
  tickStep = base.tickStep;

function Element(spec) {
  this.name = spec.name;
  this.type = spec.type;
  this.range = spec.range ? spec.range.slice() : null;
  this.step = spec.step || 0;
  this.unit = spec.unit || "";
  this.description = spec.description ? String(spec.description) : "";  // the tooltip on its name
  this.options = spec.options ? spec.options.slice() : null;
  this.value = copy(spec.value);
  this.def = copy(spec["default"] !== undefined ? spec["default"] : spec.value);
  this.kind = spec.kind || "";
  this.grid = spec.grid || 0;
  var shown = DISPLAYS[this.kind] || [];
  this.display = shown.indexOf(spec.display) >= 0 ? spec.display : (shown[0] || "");
  this.snapping = false;  // set by the panel for each gesture
  this.tall = false;
  this.grab = null;
  this.scale = 1;       // set by the panel: how big to draw
  this.resolution = 0;  // set by the panel: the value one pixel moves (free values only)
}

/** A size at this element's scale. */
Element.prototype.u = function (n) {
  return n * this.scale;
};

/** Whether marks go by octaves (pitches and intervals). */
Element.prototype.octaves = function () {
  return this.kind === "pitch" || this.kind === "interval";
};

/** The step between marks along `pixels` of this element's range (0: none fit). */
Element.prototype.ticks = function (pixels, minPx) {
  if (!this.range) return 0;
  // marks on the card's own grid, whatever its snap toggle says (free has none)
  return tickStep(this.range[1] - this.range[0], pixels, this.baseGrid || this.grid || this.step, minPx, this.octaves());
};

/** Lines across a well at every `step` of the range, bottom to top (lists, curves). */
Element.prototype.paintGuides = function (g, r, step) {
  if (!(step > 0)) return;
  var lo = this.range[0], hi = this.range[1];
  for (var v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    var y = r.y + r.h - this.fraction(v) * r.h;
    if (y <= r.y + 0.5 || y >= r.y + r.h - 0.5) continue;
    box(g, r.x + 1, Math.round(y), r.w - 2, 1, THEME.guide);
  }
};

/** The ways this value can be shown (empty: only one). */
Element.prototype.displays = function () {
  return DISPLAYS[this.kind] || [];
};

/** Show the value the next way; false if there is no other way. */
Element.prototype.nextDisplay = function () {
  var shown = this.displays();
  if (shown.length < 2) return false;
  this.display = shown[(shown.indexOf(this.display) + 1) % shown.length];
  return true;
};

/** One number as this element shows it, without the unit. */
Element.prototype.fmt = function (x) {
  if (this.display === "name") return centsToName(x);
  if (this.display === "midi" || this.display === "semitones") {
    var t = formatNumber(x / 100, (this.step || this.resolution) / 100);
    return this.display === "semitones" && x > 0 ? "+" + t : t;
  }
  if (this.kind === "interval" && x > 0) return "+" + formatNumber(x, this.step || this.resolution);
  return formatNumber(x, this.step || this.resolution);
};

/** What follows the numbers: the unit, or what the display is. */
Element.prototype.suffix = function () {
  if (this.display === "name") return "";
  if (this.display === "midi") return " midi";
  if (this.display === "semitones") return " st";
  return this.unit ? " " + this.unit : "";
};

/** A value from a gesture: on the grid while snapping (the ends of the range stay reachable). */
Element.prototype.gesture = function (x) {
  var lo = this.range[0], hi = this.range[1];
  var grid = this.grid > 0 ? this.grid : this.baseGrid;  // free: alt snaps to the card's own grid
  if (!this.snapping || !(grid > 0) || x <= lo || x >= hi) return snap(this, x);
  return snap(this, Math.round(x / grid) * grid);
};

Element.prototype.atoms = function () {
  return [].concat(this.value);
};

// A value from atoms ("set" messages, pattr), held exactly as it comes: only a gesture
// snaps (to the step, inside the range). Returns false if unusable.
Element.prototype.accept = function (atoms) {
  var n = Number(atoms[0]);
  if (isNaN(n)) return false;
  this.value = n;
  return true;
};

Element.prototype.text = function () {
  return this.fmt(this.value) + this.suffix();
};

// The longest value text this element can show, to size the value column.
Element.prototype.widest = function () {
  var keep = this.value, out = "";
  var probes = this.range ? [this.range[0], this.range[1]] : [];
  if (this.range && this.step < 1) probes.push(this.range[0] + (this.range[1] - this.range[0]) / 3);
  for (var i = 0; i < probes.length; i++) {
    this.value = this.type === "range" ? [probes[i], probes[(i + 1) % probes.length]] : probes[i];
    if (this.text().length > out.length) out = this.text();
  }
  this.value = keep;
  return out || this.text();
};

// Where a value sits on the control, 0 to 1: a value set from outside the range (a
// message) is held as it is and drawn at the end it passed.
Element.prototype.fraction = function (v) {
  return clamp((v - this.range[0]) / (this.range[1] - this.range[0]), 0, 1);
};

Element.prototype.at = function (r, x) {
  return this.range[0] + clamp((x - r.x) / r.w, 0, 1) * (this.range[1] - this.range[0]);
};

Element.prototype.down = function () {
  return false;
};

Element.prototype.drag = function () {
  return false;
};

Element.prototype.reset = function () {
  this.value = copy(this.def);
};

Element.prototype.paintTrack = function (g, r, from, to) {
  var th = this.u(6), y = r.y + r.h / 2 - th / 2;
  // marks under the track, finer as it grows (at least 6 px apart)
  var step = this.ticks(r.w, 6);
  if (step > 0) {
    var lo = this.range[0], hi = this.range[1], ty = y + th + this.u(2), tl = this.u(3);
    for (var v = Math.ceil(lo / step) * step; v <= hi; v += step) {
      box(g, Math.round(r.x + this.fraction(v) * r.w), ty, 1, tl, THEME.line);
    }
  }
  rounded(g, r.x, y, r.w, th, th / 2, THEME.track);
  rounded(g, r.x + from * r.w, y, (to - from) * r.w, th, th / 2, THEME.fill);
};

// slider: one number in a range
function Slider(spec) {
  Element.call(this, spec);
}
Slider.prototype = Object.create(Element.prototype);

Slider.prototype.down = function (r, x, y, mods) {
  r = this.trackRect(r);
  this.grab = { x: x, value: this.value };
  return this.drag(r, x, y, mods, true);
};

Slider.prototype.drag = function (r, x, y, mods, inner) {
  if (!inner) r = this.trackRect(r);
  var v = mods && mods.shift && this.grab
    ? this.grab.value + ((x - this.grab.x) / r.w) * (this.range[1] - this.range[0]) / 10
    : this.at(r, x);
  var old = this.value;
  this.value = this.gesture(v);
  return this.value !== old;
};

/** Where the track is: the whole control, or between the words of its ends (a buffer's quality:
 * "dark" left of it, "bright" right of it; their widths from the last paint). */
Slider.prototype.trackRect = function (r) {
  if (!this.ends || !this.endsWidth) return r;
  var a = Math.min(this.endsWidth[0], r.w * 0.3), b = Math.min(this.endsWidth[1], r.w * 0.3), gap = this.u(6);
  return { x: r.x + a + gap, y: r.y, w: Math.max(this.u(20), r.w - a - b - 2 * gap), h: r.h };
};

/** The colour at f (0..1) of a gradient [from, to]. */
function mix(c, f) {
  var a = c[0], b = c[1];
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, 1];
}

Slider.prototype.paint = function (g, r) {
  var f = clamp(this.fraction(this.value), 0, 1);
  if (this.ends) {
    // a quality: its ends in words, each side of the track
    var size = this.u(9);
    g.select_font_face(THEME.font);
    g.set_font_size(size);
    this.endsWidth = [g.text_measure(String(this.ends[0]))[0], g.text_measure(String(this.ends[1]))[0]];
    var t = this.trackRect(r);
    label(g, String(this.ends[0]), { x: r.x, y: r.y, w: t.x - r.x - this.u(4), h: r.h }, "right",
      f < 0.5 ? THEME.text : THEME.dim, size);
    label(g, String(this.ends[1]), { x: t.x + t.w + this.u(4), y: r.y, w: r.x + r.w - t.x - t.w - this.u(4), h: r.h }, "left",
      f >= 0.5 ? THEME.text : THEME.dim, size);
    r = t;
  }
  if (!this.gradient) {
    this.paintTrack(g, r, 0, f);
    dot(g, r.x + f * r.w, r.y + r.h / 2, this.u(5), THEME.knob);
    return;
  }
  // a gradient from one end of the quality to the other, in small steps
  var th = this.u(7), y = r.y + r.h / 2 - th / 2, n = Math.max(8, Math.round(r.w / this.u(4)));
  dot(g, r.x + th / 2, y + th / 2, th / 2, mix(this.gradient, 0));
  dot(g, r.x + r.w - th / 2, y + th / 2, th / 2, mix(this.gradient, 1));
  for (var i = 0; i < n; i++) {
    var x0 = r.x + th / 2 + (r.w - th) * i / n;
    box(g, x0, y, (r.w - th) / n + 0.5, th, mix(this.gradient, (i + 0.5) / n));
  }
  var cx = r.x + f * r.w;
  dot(g, cx, r.y + r.h / 2, this.u(6.5), THEME.knob);
  dot(g, cx, r.y + r.h / 2, this.u(4.5), mix(this.gradient, f));
};

// fader: one number in a range, upright (a buffer's mixer: its volumes)
function Fader(spec) {
  Element.call(this, spec);
  this.fader = true;
}
Fader.prototype = Object.create(Element.prototype);

/** The track inside the control: upright, centred. */
Fader.prototype.trackRect = function (r) {
  var pad = this.u(7);
  return { x: r.x + r.w / 2 - this.u(3), y: r.y + pad, w: this.u(6), h: Math.max(this.u(10), r.h - 2 * pad) };
};

Fader.prototype.down = function (r, x, y, mods) {
  this.grab = { y: y, value: this.value };
  return this.drag(r, x, y, mods);
};

Fader.prototype.drag = function (r, x, y, mods) {
  var t = this.trackRect(r), span = this.range[1] - this.range[0];
  var v = mods && mods.shift && this.grab
    ? this.grab.value + ((this.grab.y - y) / t.h) * span / 10
    : this.range[0] + clamp((t.y + t.h - y) / t.h, 0, 1) * span;
  var old = this.value;
  this.value = this.gesture(v);
  return this.value !== old;
};

Fader.prototype.paint = function (g, r) {
  var t = this.trackRect(r), f = clamp(this.fraction(this.value), 0, 1);
  rounded(g, t.x, t.y, t.w, t.h, t.w / 2, THEME.track);
  // unity (0 dB) marked when the range has it
  if (this.range[0] < 0 && this.range[1] >= 0) {
    var z = t.y + t.h * (1 - this.fraction(0));
    box(g, t.x - this.u(4), Math.round(z), t.w + this.u(8), 1, THEME.line);
  }
  var top = t.y + t.h * (1 - f);
  rounded(g, t.x, top, t.w, t.y + t.h - top, t.w / 2, this.tint || THEME.fill);
  rounded(g, t.x - this.u(5), top - this.u(3), t.w + this.u(10), this.u(6), this.u(2), THEME.knob);
};

// range: two numbers, low and high
function Range(spec) {
  Element.call(this, spec);
}
Range.prototype = Object.create(Element.prototype);

Range.prototype.accept = function (atoms) {
  var a = Number(atoms[0]), b = Number(atoms[1]);
  if (isNaN(a) || isNaN(b)) return false;
  this.value = [Math.min(a, b), Math.max(a, b)];
  return true;
};

Range.prototype.text = function () {
  return this.fmt(this.value[0]) + "–" + this.fmt(this.value[1]) + this.suffix();
};

Range.prototype.down = function (r, x) {
  var x0 = r.x + this.fraction(this.value[0]) * r.w;
  var x1 = r.x + this.fraction(this.value[1]) * r.w;
  if (x > x0 + this.u(M.grab) && x < x1 - this.u(M.grab)) this.grab = { which: "both", x: x, value: this.value.slice() };
  else this.grab = { which: Math.abs(x - x0) <= Math.abs(x - x1) ? 0 : 1 };
  if (this.grab.which === 0 && x0 === x1 && x > x1) this.grab.which = 1;
  return this.drag(r, x);
};

Range.prototype.drag = function (r, x) {
  var old = this.value.slice();
  if (!this.grab) return false;
  if (this.grab.which === "both") {
    var span = this.range[1] - this.range[0];
    var d = ((x - this.grab.x) / r.w) * span;
    var grid = this.grid > 0 ? this.grid : this.baseGrid;
    if (this.snapping && grid > 0) d = Math.round(d / grid) * grid;
    d = clamp(d, this.range[0] - this.grab.value[0], this.range[1] - this.grab.value[1]);
    this.value = [snap(this, this.grab.value[0] + d), snap(this, this.grab.value[1] + d)];
  } else {
    var v = this.gesture(this.at(r, x));
    if (this.grab.which === 0) this.value = [Math.min(v, this.value[1]), this.value[1]];
    else this.value = [this.value[0], Math.max(v, this.value[0])];
  }
  return !same(old, this.value);
};

Range.prototype.paint = function (g, r) {
  var a = clamp(this.fraction(this.value[0]), 0, 1);
  var b = clamp(this.fraction(this.value[1]), 0, 1);
  this.paintTrack(g, r, a, b);
  dot(g, r.x + a * r.w, r.y + r.h / 2, this.u(5), THEME.knob);
  dot(g, r.x + b * r.w, r.y + r.h / 2, this.u(5), THEME.knob);
};

// toggle: on or off
function Toggle(spec) {
  Element.call(this, spec);
  this.value = Boolean(this.value);
  this.def = Boolean(this.def);
}
Toggle.prototype = Object.create(Element.prototype);

Toggle.prototype.atoms = function () {
  return [this.value ? 1 : 0];
};

Toggle.prototype.accept = function (atoms) {
  var a = atoms[0];
  this.value = a === "true" || a === "on" || (Number(a) !== 0 && !isNaN(Number(a)));
  return true;
};

Toggle.prototype.text = function () {
  return this.value ? "on" : "off";
};

Toggle.prototype.down = function () {
  this.value = !this.value;
  return true;
};

Toggle.prototype.paint = function (g, r) {
  var s = Math.min(this.u(14), r.h - this.u(4)), k = this.u(4);
  var y = r.y + (r.h - s) / 2;
  rounded(g, r.x, y, s, s, this.u(3), this.value ? THEME.fill : THEME.track);
  if (this.value) rounded(g, r.x + k, y + k, s - 2 * k, s - 2 * k, this.u(2), THEME.bg);
};

// menu: one of a list of options (segments, or a stepper when they do not fit)
function Menu(spec) {
  Element.call(this, spec);
}
Menu.prototype = Object.create(Element.prototype);

Menu.prototype.index = function () {
  for (var i = 0; i < this.options.length; i++) if (String(this.options[i]) === String(this.value)) return i;
  return 0;
};

Menu.prototype.accept = function (atoms) {
  for (var i = 0; i < this.options.length; i++) {
    if (String(this.options[i]) === String(atoms[0])) {
      this.value = this.options[i];
      return true;
    }
  }
  var n = Number(atoms[0]);
  if (n === Math.floor(n) && n >= 0 && n < this.options.length) {
    this.value = this.options[n];
    return true;
  }
  return false;
};

Menu.prototype.text = function () {
  return "";
};

Menu.prototype.segmented = function (r) {
  return r.w / this.options.length >= this.u(34);
};

Menu.prototype.down = function (r, x) {
  var old = this.value;
  var i = this.index();
  if (this.segmented(r)) i = clamp(Math.floor(((x - r.x) / r.w) * this.options.length), 0, this.options.length - 1);
  else i = (i + (x < r.x + r.w / 2 ? this.options.length - 1 : 1)) % this.options.length;
  this.value = this.options[i];
  return this.value !== old;
};

Menu.prototype.paint = function (g, r) {
  var i = this.index(), u = this.u.bind(this), fs = u(THEME.fontSize);
  rounded(g, r.x, r.y + u(2), r.w, r.h - u(4), u(3), THEME.track);
  if (this.segmented(r)) {
    var w = r.w / this.options.length;
    rounded(g, r.x + i * w, r.y + u(2), w, r.h - u(4), u(3), THEME.fill);
    for (var k = 0; k < this.options.length; k++) {
      label(g, this.options[k], { x: r.x + k * w + u(3), y: r.y, w: w - u(6), h: r.h }, "center", k === i ? THEME.bg : THEME.text, fs);
    }
  } else {
    label(g, "‹", { x: r.x + u(4), y: r.y, w: u(10), h: r.h }, "left", THEME.dim, fs);
    label(g, "›", { x: r.x + r.w - u(14), y: r.y, w: u(10), h: r.h }, "right", THEME.dim, fs);
    label(g, this.value, { x: r.x + u(16), y: r.y, w: r.w - u(32), h: r.h }, "center", THEME.text, fs);
  }
};

// seed: an integer, dragged like a number box; the square on the right draws a new one
function Seed(spec) {
  Element.call(this, spec);
  if (!this.range) this.range = [0, 9999];
  this.step = 1;
}
Seed.prototype = Object.create(Element.prototype);

Seed.prototype.dice = function (r) {
  return { x: r.x + r.w - r.h, y: r.y, w: r.h, h: r.h };
};

Seed.prototype.down = function (r, x, y) {
  if (inside(this.dice(r), x, y)) {
    var old = this.value;
    while (this.value === old && this.range[1] > this.range[0]) {
      this.value = this.range[0] + Math.floor(Math.random() * (this.range[1] - this.range[0] + 1));
    }
    this.grab = null;
    return true;
  }
  this.grab = { x: x, y: y, value: this.value };
  return false;
};

Seed.prototype.drag = function (r, x, y) {
  if (!this.grab) return false;
  var old = this.value;
  this.value = snap(this, this.grab.value + Math.round((x - this.grab.x) / 4 - (y - this.grab.y) / 4));
  return this.value !== old;
};

Seed.prototype.paint = function (g, r) {
  var d = this.dice(r), u = this.u.bind(this);
  rounded(g, r.x, r.y + u(2), r.w - d.w - u(4), r.h - u(4), u(3), THEME.track);
  label(g, "drag", { x: r.x + u(6), y: r.y, w: r.w - d.w - u(16), h: r.h }, "left", THEME.dim, u(THEME.fontSize));
  rounded(g, d.x + u(2), d.y + u(2), d.w - u(4), d.h - u(4), u(3), THEME.fill);
  dot(g, d.x + d.w / 2 - u(3), d.y + d.h / 2 - u(3), u(1.6), THEME.bg);
  dot(g, d.x + d.w / 2 + u(3), d.y + d.h / 2 + u(3), u(1.6), THEME.bg);
};

// curve: breakpoints [[x, y], ...], x from 0 to 1; click adds a point, shift-click removes one
function Curve(spec) {
  Element.call(this, spec);
  this.tall = M.curve;
}
Curve.prototype = Object.create(Element.prototype);

Curve.prototype.atoms = function () {
  var out = [];
  for (var i = 0; i < this.value.length; i++) out.push(this.value[i][0], this.value[i][1]);
  return out;
};

Curve.prototype.accept = function (atoms) {
  if (atoms.length < 4 || atoms.length % 2) return false;
  var pts = [];
  for (var i = 0; i < atoms.length; i += 2) {
    var x = Number(atoms[i]), y = Number(atoms[i + 1]);
    if (isNaN(x) || isNaN(y)) return false;
    pts.push([tidy(clamp(x, 0, 1)), y]);
  }
  pts.sort(function (a, b) { return a[0] - b[0]; });
  pts[0][0] = 0;
  pts[pts.length - 1][0] = 1;
  this.value = pts;
  return true;
};

Curve.prototype.text = function () {
  return this.value.length + " points";
};

Curve.prototype.toPixel = function (r, p) {
  return [r.x + p[0] * r.w, r.y + r.h - this.fraction(p[1]) * r.h];
};

Curve.prototype.fromPixel = function (r, x, y) {
  var fy = clamp((r.y + r.h - y) / r.h, 0, 1);
  return [tidy(clamp((x - r.x) / r.w, 0, 1)), this.gesture(this.range[0] + fy * (this.range[1] - this.range[0]))];
};

Curve.prototype.down = function (r, x, y, mods) {
  var best = -1, bestD = this.u(M.grab);
  for (var i = 0; i < this.value.length; i++) {
    var p = this.toPixel(r, this.value[i]);
    var d = Math.sqrt((p[0] - x) * (p[0] - x) + (p[1] - y) * (p[1] - y));
    if (d <= bestD) {
      best = i;
      bestD = d;
    }
  }
  if (best >= 0 && mods && mods.shift) {
    this.grab = null;
    if (best > 0 && best < this.value.length - 1) {
      this.value.splice(best, 1);
      return true;
    }
    return false;
  }
  if (best < 0) {
    if (this.value.length >= 64) return false;
    var q = this.fromPixel(r, x, y);
    best = 0;
    while (best < this.value.length && this.value[best][0] <= q[0]) best++;
    if (best === 0) best = 1;
    if (best >= this.value.length) best = this.value.length - 1;
    this.value.splice(best, 0, q);
  }
  this.grab = { index: best };
  this.drag(r, x, y);
  return true;
};

Curve.prototype.drag = function (r, x, y) {
  if (!this.grab) return false;
  var i = this.grab.index, pts = this.value;
  var q = this.fromPixel(r, x, y);
  var old = copy(pts[i]);
  if (i === 0) q[0] = 0;
  else if (i === pts.length - 1) q[0] = 1;
  else q[0] = clamp(q[0], pts[i - 1][0], pts[i + 1][0]);
  pts[i] = q;
  return !same(old, q);
};

Curve.prototype.paint = function (g, r) {
  var u = this.u.bind(this), small = u(THEME.smallSize);
  rounded(g, r.x, r.y, r.w, r.h, u(4), THEME.well);
  var i, p;
  // guides: values across (at least 8 px apart), time along (tenths once they are 20 px apart, else quarters)
  this.paintGuides(g, r, this.ticks(r.h, 8));
  var tx = r.w / 10 >= 20 ? 0.1 : 0.25;
  for (var t = tx; t < 1 - 1e-9; t += tx) box(g, Math.round(r.x + t * r.w), r.y + 1, 1, r.h - 2, THEME.guide);
  color(g, THEME.fillDim);
  g.move_to(r.x, r.y + r.h);
  for (i = 0; i < this.value.length; i++) {
    p = this.toPixel(r, this.value[i]);
    g.line_to(p[0], p[1]);
  }
  g.line_to(r.x + r.w, r.y + r.h);
  g.close_path();
  g.fill();
  color(g, THEME.fill);
  g.set_line_width(u(1.5));
  for (i = 0; i < this.value.length; i++) {
    p = this.toPixel(r, this.value[i]);
    if (i === 0) g.move_to(p[0], p[1]);
    else g.line_to(p[0], p[1]);
  }
  g.stroke();
  for (i = 0; i < this.value.length; i++) {
    p = this.toPixel(r, this.value[i]);
    dot(g, p[0], p[1], u(3.5), THEME.knob);
  }
  g.set_line_width(1);
  label(g, this.fmt(this.range[1]), { x: r.x + u(3), y: r.y, w: u(60), h: u(12) }, "left", THEME.dim, small);
  label(g, this.fmt(this.range[0]), { x: r.x + u(3), y: r.y + r.h - u(12), w: u(60), h: u(12) }, "left", THEME.dim, small);
  // the point being dragged: its time and value beside it
  if (this.grab && this.value[this.grab.index]) {
    var q = this.value[this.grab.index];
    p = this.toPixel(r, q);
    var lw = u(84), right = p[0] + u(8) + lw <= r.x + r.w;
    label(g, formatNumber(q[0], 0.01) + " \u00b7 " + this.fmt(q[1]),
      { x: right ? p[0] + u(8) : p[0] - u(8) - lw, y: clamp(p[1] - u(14), r.y, r.y + r.h - u(12)), w: lw, h: u(12) },
      right ? "left" : "right", THEME.knob, small);
  }
};

// list: several numbers, drawn as bars; drag across them to draw
function List(spec) {
  Element.call(this, spec);
  this.tall = M.list;
}
List.prototype = Object.create(Element.prototype);

List.prototype.accept = function (atoms) {
  var out = [];
  for (var i = 0; i < atoms.length && i < 256; i++) {
    var n = Number(atoms[i]);
    if (isNaN(n)) return false;
    out.push(n);
  }
  if (!out.length) return false;
  this.value = out;
  return true;
};

List.prototype.text = function () {
  var shown = [];
  for (var i = 0; i < this.value.length && i < 6; i++) shown.push(this.fmt(this.value[i]));
  return shown.join(" ") + (this.value.length > 6 ? " …" : "") + this.suffix();
};

List.prototype.indexAt = function (r, x) {
  return clamp(Math.floor(((x - r.x) / r.w) * this.value.length), 0, this.value.length - 1);
};

List.prototype.valueAt = function (r, y) {
  return this.gesture(this.range[0] + clamp((r.y + r.h - y) / r.h, 0, 1) * (this.range[1] - this.range[0]));
};

List.prototype.down = function (r, x, y) {
  this.grab = { index: this.indexAt(r, x) };
  var i = this.grab.index, old = this.value[i];
  this.value[i] = this.valueAt(r, y);
  return this.value[i] !== old;
};

List.prototype.drag = function (r, x, y) {
  if (!this.grab) return false;
  var i = this.indexAt(r, x), v = this.valueAt(r, y), changed = false;
  var from = this.grab.index, step = i >= from ? 1 : -1;
  for (var k = from; k !== i + step; k += step) {
    if (this.value[k] !== v) {
      this.value[k] = v;
      changed = true;
    }
  }
  this.grab.index = i;
  return changed;
};

List.prototype.paint = function (g, r) {
  var u = this.u.bind(this), small = u(THEME.smallSize);
  rounded(g, r.x, r.y, r.w, r.h, u(4), THEME.well);
  // guides across, finer as the list grows taller (at least 8 px apart)
  this.paintGuides(g, r, this.ticks(r.h, 8));
  var n = this.value.length, w = r.w / n;
  var base = clamp(this.fraction(0), 0, 1);
  var y0 = r.y + r.h - base * r.h;
  var gap = Math.min(u(1), w / 4);
  // each bar's value once the bars are wide enough to hold it, and the list tall enough
  var written = r.h >= u(70) && w >= u(26);
  for (var i = 0; i < n; i++) {
    var y = r.y + r.h - clamp(this.fraction(this.value[i]), 0, 1) * r.h;
    box(g, r.x + i * w + gap, Math.min(y, y0), Math.max(1, w - 2 * gap), Math.max(1.5, Math.abs(y0 - y)), THEME.fill);
    if (written) {
      var above = y - u(13) >= r.y;
      label(g, this.fmt(this.value[i]), { x: r.x + i * w, y: above ? y - u(13) : y + u(1), w: w, h: u(12) },
        "center", above ? THEME.dim : THEME.bg, small);
    }
  }
  // the range, left, once there is room for it
  if (!written && r.h >= u(50)) {
    label(g, this.fmt(this.range[1]), { x: r.x + u(3), y: r.y, w: u(60), h: u(12) }, "left", THEME.dim, small);
    label(g, this.fmt(this.range[0]), { x: r.x + u(3), y: r.y + r.h - u(12), w: u(60), h: u(12) }, "left", THEME.dim, small);
  }
};

// knob: a slider drawn as a dial, for synth and fx panels (its type stays "slider":
// the same messages, presets and saved values). Dragged up and down, not around:
// KNOB_TRAVEL pixels (at scale 1) turn it all the way; shift is ten times finer and
// can be pressed mid-drag without a jump. A frequency or a time whose range spans two
// decades or more (Hz, kHz, ms, s; low end above 0) turns on a log scale.
var KNOB_TRAVEL = 160;
var KNOB_START = 0.75 * Math.PI, KNOB_SWEEP = 1.5 * Math.PI;  // from 7:30 to 4:30, clockwise

function logScale(range, unit) {
  return Boolean(range && range[0] > 0 && range[1] / range[0] >= 100 && /^(hz|khz|ms|s)$/i.test(String(unit || "")));
}

function Knob(spec) {
  Element.call(this, spec);
  this.knob = true;
  this.log = logScale(this.range, this.unit);
}
Knob.prototype = Object.create(Element.prototype);

Knob.prototype.fraction = function (v) {
  if (!this.log) return Element.prototype.fraction.call(this, v);
  return clamp(Math.log(Math.max(v, this.range[0]) / this.range[0]) / Math.log(this.range[1] / this.range[0]), 0, 1);
};

/** The value at a fraction of the knob's turn. */
Knob.prototype.valueAt = function (f) {
  var lo = this.range[0], hi = this.range[1];
  f = clamp(f, 0, 1);
  return this.log ? lo * Math.pow(hi / lo, f) : lo + f * (hi - lo);
};

// The step that keeps n significant digits of x (a log knob's precision).
function significant(x, n) {
  return Math.pow(10, Math.floor(Math.log(Math.max(Math.abs(x), 1e-9)) / Math.LN10) - (n - 1));
}

/** A log knob lands on round values while snapping (two digits: 20, 21 ... 1000, 1100), three with alt. */
Knob.prototype.gesture = function (x) {
  if (!this.log) return Element.prototype.gesture.call(this, x);
  var lo = this.range[0], hi = this.range[1];
  if (x <= lo || x >= hi) return snap(this, x);
  var q = significant(x, this.snapping ? 2 : 3);
  return snap(this, Math.round(x / q) * q);
};

Knob.prototype.fmt = function (x) {
  if (this.log && !(this.step >= 1)) return formatNumber(x, Math.max(this.step, significant(x, 3)));
  return Element.prototype.fmt.call(this, x);
};

Knob.prototype.down = function (r, x, y) {
  this.grab = { y: y, f: clamp(this.fraction(this.value), 0, 1) };
  return false;
};

Knob.prototype.drag = function (r, x, y, mods) {
  if (!this.grab) return false;
  // from the last point, so that shift can come and go mid-drag
  this.grab.f = clamp(this.grab.f + (this.grab.y - y) / this.u(KNOB_TRAVEL) * (mods && mods.shift ? 0.1 : 1), 0, 1);
  this.grab.y = y;
  var old = this.value;
  this.value = this.gesture(this.valueAt(this.grab.f));
  return this.value !== old;
};

Knob.prototype.paint = function (g, r) {
  var u = this.u.bind(this);
  var cx = r.x + r.w / 2, cy = r.y + r.h / 2, rad = Math.max(u(4), Math.min(r.w, r.h) / 2 - u(2));
  var f = clamp(this.fraction(this.value), 0, 1);
  // a range across 0 fills from 0 (a pan, a detune), any other from its low end
  var from = !this.log && this.range[0] < 0 && this.range[1] > 0 ? clamp(this.fraction(0), 0, 1) : 0;
  var width = Math.max(2, rad * 0.16);
  g.set_line_width(width);
  color(g, THEME.track);
  g.arc(cx, cy, rad, KNOB_START, KNOB_START + KNOB_SWEEP);
  g.stroke();
  if (f !== from) {
    color(g, this.tint || THEME.fill);   // a buffer's: the colour of the quality that moves it
    g.arc(cx, cy, rad, KNOB_START + Math.min(f, from) * KNOB_SWEEP, KNOB_START + Math.max(f, from) * KNOB_SWEEP);
    g.stroke();
  }
  dot(g, cx, cy, rad - width * 1.6, THEME.button);
  var a = KNOB_START + f * KNOB_SWEEP, inner = (rad - width * 1.6) * 0.85;
  color(g, THEME.knob);
  g.set_line_width(Math.max(1.5, width * 0.8));
  g.move_to(cx + Math.cos(a) * inner * 0.3, cy + Math.sin(a) * inner * 0.3);
  g.line_to(cx + Math.cos(a) * inner, cy + Math.sin(a) * inner);
  g.stroke();
  g.set_line_width(1);
};

var TYPES = { slider: Slider, range: Range, toggle: Toggle, menu: Menu, seed: Seed, curve: Curve, list: List };

/** The element for a parameter; options.knobs: sliders as knobs (synth and fx panels); options.fader:
 * a slider upright (a buffer's mixer). */
function makeElement(spec, options) {
  var Kind = TYPES[spec.type];
  if (!Kind) throw new Error("unknown parameter type " + spec.type);
  if (Kind === Slider && options && options.fader) Kind = Fader;
  else if (Kind === Slider && options && options.knobs) Kind = Knob;
  return new Kind(spec);
}

exports.Element = Element;
exports.makeElement = makeElement;
exports.TYPES = TYPES;
exports.Knob = Knob;
exports.Fader = Fader;
exports.Slider = Slider;
exports.KNOB_TRAVEL = KNOB_TRAVEL;
