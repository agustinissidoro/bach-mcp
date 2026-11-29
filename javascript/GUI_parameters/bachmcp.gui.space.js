/*
bachmcp.gui.space.js — the space view's parts, drawn by bachmcp.gui.space.v8ui.js.

A recipe's qualities (its .json "qualities", space.py) are the axes of a space: three of them are
the position in 3D (x, y, z) and three more are how the cursor and every point look (size, colour,
shape); a quality with no channel left is a strip only, and points far from the cursor in it fade.
The space is drawn as a sphere, a continuum: the cube of the three spatial qualities is mapped onto
the ball (ballOf), its middle at the centre, every corner on the surface. Each rendered point is a
member of the instance's pshmbuffer (runner.py): the view shows them, the runner renders only where
the cursor is let go. A render is a batch of options (the setting variations): the first sits on the
point and plays, the others around it, a click (or the keys 1 .. 9) away. Only the last batch is in
memory (members 1 .. N); earlier ones stay as faint places, and a click renders their batch again. Under the sphere: how many
options, how varied their material (variety), another batch here.

Moving: drag the cursor; or click the view (it takes the keyboard) and use W A S D (forward, left,
back, right along the view), Q E (down, up), the arrows (turn), shift farther: a step a press, the
keyboard's repeat while held; keys at rest, it renders there.
The wheel, or two fingers on a pad: up and down zoom towards the cursor, sideways turns, option
tilts. Zoomed in, the sphere is a window of each axis that follows the cursor near its edge.

A material role (its .json "materials") is a second kind of space: the role's candidates, real
units of the database, placed by their descriptors (the role's "show"). Nothing is rendered to
hear one: it is played from its file.

SpaceView keeps no Max objects: it takes the runner's state (setState) and the recipe's .json
(setRecipe), draws on an mgraphics context (paint), and turns gestures into messages, each
[outlet, ...atoms]:
  0  to the instance (bachmcp.soundrender~): space open | point <quality> <pos> ... | go <member> |
     pin <role> <unit> | unpin <role> | candidates <role> [<unit>] | more | again <batch> <option> | variations <n> |
     variety <v> | clear | off
  1  to the player of the pshmbuffer: set <target>.<member>, then 1
  2  to a file player (sfplay~): open <path>, then seek <start ms> <end ms>
*/
"use strict";

var CHANNELS = ["x", "y", "z", "size", "colour", "shape"];
var SPATIAL = ["x", "y", "z"];
var BAR = 24;
var STATUS = 18;
var CONTROLS = 20;       // the batch's row: options, variety, another batch
var OPTIONS_MAX = 12;
var RING = 12;           // a batch's other options: around their point, this far (px)
var ROW = 28;
var ZOOM_MAX = 32;       // the window of each axis down to 1/32 of it
var ZOOM_STEP = 1.6;     // + and −
var YAW = -0.62;
var PITCH = 0.38;
var CAMERA = 2.6;
var RAD = 0.72;          // the sphere's radius, in the camera's units
var STEP = 0.045;        // keys: each press (and each repeat while held) moves this much of the radius
var TURN = 0.07;         // and the arrows turn this much (radians); shift: 3 times both
var SETTLE = 600;        // no key for this long (ms, longer than the keyboard's first repeat): it renders
// key codes (letters in either case; arrows as Max's keys give them, -9 .. -12, or as [key] does,
// 28 .. 31): what each moves (forward, right, up: along the view) or turns
var KEYS = {
  119: { move: [1, 0, 0] }, 115: { move: [-1, 0, 0] }, 97: { move: [0, -1, 0] }, 100: { move: [0, 1, 0] },
  101: { move: [0, 0, 1] }, 113: { move: [0, 0, -1] },
  28: { turn: [-1, 0] }, 29: { turn: [1, 0] }, 30: { turn: [0, 1] }, 31: { turn: [0, -1] },
  "-11": { turn: [-1, 0] }, "-12": { turn: [1, 0] }, "-9": { turn: [0, 1] }, "-10": { turn: [0, -1] },
};

/** A key code as KEYS names it (letters lower case; the digits 1 .. 9 too: an option of the batch
 * playing), or null when it does nothing. */
function keyOf(code) {
  code = num(code, NaN);
  if (code >= 65 && code <= 90) code += 32;
  if (code >= 49 && code <= 57) return code;
  return KEYS[code] ? code : null;
}

var C = {
  bg: [0.105, 0.11, 0.12, 1],
  plot: [0.125, 0.13, 0.142, 1],
  edge: [0.32, 0.33, 0.36, 1],
  text: [0.86, 0.87, 0.89, 1],
  dim: [0.52, 0.54, 0.58, 1],
  faint: [0.3, 0.31, 0.34, 1],
  accent: [0.98, 0.66, 0.27, 1],
  error: [0.96, 0.42, 0.36, 1],
  white: [1, 1, 1, 1],
};

function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
}

function num(v, fallback) {
  var n = Number(v);
  return v === null || v === undefined || !isFinite(n) ? fallback : n;
}

function keys(o) {
  return o && typeof o === "object" ? Object.keys(o) : [];
}

function round(v, places) {
  var k = Math.pow(10, places);
  return Math.round(v * k) / k;
}

/** h, s, l in 0..1 -> [r, g, b]. */
function hsl(h, s, l) {
  function part(t) {
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
    t = (t + 1) % 1;
    if (t < 1 / 6) return p + (q - p) * 6 * t;
    if (t < 1 / 2) return q;
    if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
    return p;
  }
  return [part(h + 1 / 3), part(h), part(h - 1 / 3)];
}

/** The colour channel: cold blue at 0, through violet, to warm orange at 1. */
function tint(c) {
  return hsl(((220 + 170 * clamp(c, 0, 1)) % 360) / 360, 0.62, 0.58);
}

/** The cube [-1, 1]^3 onto the ball of radius 1, every point of the cube once: a corner (every
 * quality at an end) on the sphere, the middle at its centre. */
function ballOf(s) {
  var x = s[0], y = s[1], z = s[2], x2 = x * x, y2 = y * y, z2 = z * z;
  return [
    x * Math.sqrt(Math.max(0, 1 - y2 / 2 - z2 / 2 + (y2 * z2) / 3)),
    y * Math.sqrt(Math.max(0, 1 - z2 / 2 - x2 / 2 + (z2 * x2) / 3)),
    z * Math.sqrt(Math.max(0, 1 - x2 / 2 - y2 / 2 + (x2 * y2) / 3)),
  ];
}

/** The way back: a point of the ball (outside it: its place on the sphere) in the cube. fixed:
 * [x, y, z] with a number where that coordinate of the cube must stay (null: free). */
function cubeOf(b, fixed) {
  fixed = fixed || [null, null, null];
  var n = Math.sqrt(b[0] * b[0] + b[1] * b[1] + b[2] * b[2]);
  if (n > 1) b = [b[0] / n, b[1] / n, b[2] / n];
  var s = [0, 1, 2].map(function (i) { return fixed[i] === null ? clamp(b[i], -1, 1) : fixed[i]; });
  var free = [0, 1, 2].filter(function (i) { return fixed[i] === null; });
  for (var it = 0; it < 40 && free.length; it++) {   // Newton, on the free coordinates
    var f = ballOf(s);
    var r = free.map(function (i) { return f[i] - b[i]; });
    if (Math.max.apply(null, r.map(Math.abs)) < 1e-12) break;
    var h = 1e-7, J = free.map(function () { return []; });
    free.forEach(function (col, c) {
      var t = s.slice();
      t[col] += h;
      var g = ballOf(t);
      free.forEach(function (row, a) { J[a][c] = (g[row] - f[row]) / h; });
    });
    var d = solve(J, r.map(function (v) { return -v; }));
    if (!d) break;
    free.forEach(function (col, c) { s[col] = clamp(s[col] + d[c], -1, 1); });
  }
  return s;
}

/** A x = y for a small square A (Gaussian elimination); null when it cannot be solved. */
function solve(A, y) {
  var n = y.length, M = A.map(function (row, i) { return row.concat([y[i]]); });
  for (var c = 0; c < n; c++) {
    var p = c;
    for (var r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    if (Math.abs(M[p][c]) < 1e-12) return null;
    var tmp = M[c];
    M[c] = M[p];
    M[p] = tmp;
    for (var r2 = 0; r2 < n; r2++) {
      if (r2 === c) continue;
      var k = M[r2][c] / M[c][c];
      for (var j = c; j <= n; j++) M[r2][j] -= k * M[c][j];
    }
  }
  return M.map(function (row, i) { return row[n] / row[i]; });
}

/** Each quality's channel: its own "show" when free, then the free channels in order; null: none left. */
function assign(qualities) {
  var out = {}, used = {}, names = keys(qualities);
  names.forEach(function (q) {
    var want = (qualities[q] || {}).show;
    if (CHANNELS.indexOf(want) >= 0 && !used[want]) {
      out[q] = want;
      used[want] = true;
    }
  });
  names.forEach(function (q) {
    if (out[q]) return;
    var free = CHANNELS.filter(function (c) { return !used[c]; })[0];
    out[q] = free || null;
    if (free) used[free] = true;
  });
  return out;
}

function SpaceView() {
  this.data = null;        // the runner's state (runner.py's space state)
  this.recipe = null;      // {qualities, materials} of the recipe's .json, before any state
  this.tab = "qualities";
  this.cursor = {};
  this.locks = {};
  this.yaw = YAW;
  this.pitch = PITCH;
  this.zoom = 1;           // how much of each axis the sphere shows: 1 all, 2 half ...
  this.centre = {};        // the middle of that window, by quality
  this.roleZoom = 1;
  this.drag = null;
  this.hover = null;
  this.settleAt = 0;       // after keys: when to render (0: nothing waits)
  this.keyMoved = false;
  this.heard = "";         // target.member|visit last played after a state
  this.dragHeard = 0;      // the member played while dragging
  this.previewed = null;   // the unit last played from its file
  this.places = [];        // what was drawn, for hit-testing
  this.regions = null;
}

// ── What it knows ─────────────────────────────────────────────────────── //

SpaceView.prototype.qualities = function () {
  return (this.data && this.data.qualities) || (this.recipe && this.recipe.qualities) || {};
};

SpaceView.prototype.materials = function () {
  return (this.data && this.data.materials) || (this.recipe && this.recipe.materials) || {};
};

SpaceView.prototype.names = function () {
  return keys(this.qualities());
};

SpaceView.prototype.channels = function () {
  return assign(this.qualities());
};

/** The quality on a channel, or null. */
SpaceView.prototype.on = function (channel) {
  var ch = this.channels();
  var found = keys(ch).filter(function (q) { return ch[q] === channel; });
  return found.length ? found[0] : null;
};

SpaceView.prototype.trail = function () {
  return (this.data && this.data.trail) || [];
};

/** The options of a run (the setting variations) and their variety, as the runner says them. */
SpaceView.prototype.variations = function () {
  return Math.round(num(this.data && this.data.variations, 6));
};

SpaceView.prototype.variety = function () {
  return num(this.data && this.data.variety, 1);
};

/** The entry of a member, or null. */
SpaceView.prototype.entryOf = function (member) {
  if (!member) return null;
  return this.trail().filter(function (e) { return e.member === member; })[0] || null;
};

/** The options of the batch the member playing belongs to, by option. */
SpaceView.prototype.currentBatch = function () {
  var e = this.entryOf(this.data ? this.data.current : 0);
  if (!e) return [];
  return this.trail().filter(function (o) { return o.batch === e.batch && o.member; })
    .sort(function (a, b) { return num(a.option, 1) - num(b.option, 1); });
};

SpaceView.prototype.target = function () {
  return (this.data && this.data.target) || "";
};

SpaceView.prototype.position = function (q) {
  var d = this.qualities()[q] || {};
  return num(this.cursor[q], num(d.value, 0.5));
};

SpaceView.prototype.fullCursor = function () {
  var self = this, out = {};
  this.names().forEach(function (q) { out[q] = round(self.position(q), 4); });
  return out;
};

// ── From Max ──────────────────────────────────────────────────────────── //

/** The recipe's .json (spec_file): its qualities and roles, shown before the runner says more. */
SpaceView.prototype.setRecipe = function (about) {
  this.recipe = { qualities: (about && about.qualities) || {}, materials: (about && about.materials) || {} };
  if (!this.data) this.cursor = {};
  this.places = [];
  return [[0, "space", "open"]];
};

/** The runner's state. Returns the messages it calls for: the member to play when a point was
 * rendered or gone to. */
SpaceView.prototype.setState = function (state) {
  var out = [];
  this.data = state || {};
  if (!this.drag) this.cursor = Object.assign({}, this.data.point || {});
  if (this.tab !== "qualities" && !this.materials()[this.tab]) this.tab = "qualities";
  var current = this.data.current;
  var entry = this.trail().filter(function (e) { return e.member === current; })[0];
  if (entry) {
    var key = this.target() + "." + entry.member + "|" + entry.visit;
    if (key !== this.heard) {
      this.heard = key;
      this.dragHeard = entry.member;
      out = out.concat(this.play(entry.member));
    }
  }
  return out;
};

SpaceView.prototype.play = function (member) {
  if (!this.target() || !member) return [];
  return [[1, "set", this.target() + "." + member], [1, 1]];
};

SpaceView.prototype.animating = function () {
  return Boolean(this.data && this.data.rendering);
};

// ── Geometry ──────────────────────────────────────────────────────────── //

SpaceView.prototype.layout = function (w, h) {
  var rows = this.tab === "qualities" ? this.names().length : 4;
  var strips = rows * ROW + 6;
  var plotH = Math.max(80, h - BAR - CONTROLS - STATUS - strips);
  this.regions = {
    bar: { x: 0, y: 0, w: w, h: BAR },
    plot: { x: 0, y: BAR, w: w, h: plotH },
    controls: { x: 0, y: BAR + plotH, w: w, h: CONTROLS },
    strips: { x: 0, y: BAR + plotH + CONTROLS, w: w, h: strips },
    status: { x: 0, y: BAR + plotH + CONTROLS + strips, w: w, h: STATUS },
  };
  return BAR + plotH + CONTROLS + strips + STATUS;
};

/** The part of 0..1 an axis shows: all of it, or a window of 1/zoom around its centre. */
SpaceView.prototype.window = function (q) {
  if (this.zoom <= 1.0001 || !q) return [0, 1];
  var half = 0.5 / this.zoom;
  var c = clamp(num(this.centre[q], 0.5), half, 1 - half);
  return [c - half, c + half];
};

/** A point's place in the window: -1 .. 1 on x, y, z (beyond: outside the window); 0 where no
 * quality shows. */
SpaceView.prototype.local = function (point) {
  var self = this;
  return SPATIAL.map(function (ch) {
    var q = self.on(ch);
    if (!q) return 0;
    var win = self.window(q), v = num(point[q], 0.5);
    return ((v - win[0]) / (win[1] - win[0])) * 2 - 1;
  });
};

/** A place in the window on the sphere (in the camera's units); outside the window, outside it. */
function world(s) {
  var m = Math.max(Math.abs(s[0]), Math.abs(s[1]), Math.abs(s[2]), 1);
  var b = ballOf([s[0] / m, s[1] / m, s[2] / m]);
  return [b[0] * RAD * m, b[1] * RAD * m, b[2] * RAD * m];
}

/** A point of the space on the sphere. */
SpaceView.prototype.cube = function (point) {
  return world(this.local(point));
};

/** The cursor set from a place in the ball (radius 1): each spatial quality, unless locked or absent. */
SpaceView.prototype.setFromBall = function (b) {
  var self = this, before = this.local(this.fullCursor());
  var fixed = SPATIAL.map(function (ch, i) {
    var q = self.on(ch);
    return !q ? 0 : self.locks[q] ? clamp(before[i], -1, 1) : null;
  });
  var s = cubeOf(b, fixed);
  SPATIAL.forEach(function (ch, i) {
    var q = self.on(ch);
    if (!q || self.locks[q]) return;
    if (Math.abs(s[i] - before[i]) < 1e-9) return;
    var win = self.window(q);
    self.cursor[q] = clamp(win[0] + ((s[i] + 1) / 2) * (win[1] - win[0]), 0, 1);
  });
  this.follow();
};

/** Zoomed in: the window moves with the cursor when it nears its edge (the view follows). */
SpaceView.prototype.follow = function () {
  if (this.zoom <= 1.0001) return;
  var self = this, half = 0.5 / this.zoom, keep = 0.7 * half;
  SPATIAL.forEach(function (ch) {
    var q = self.on(ch);
    if (!q) return;
    var v = self.position(q), c = clamp(num(self.centre[q], 0.5), half, 1 - half);
    if (v - c > keep) c = v - keep;
    else if (c - v > keep) c = v + keep;
    self.centre[q] = clamp(c, half, 1 - half);
  });
};

/** Zoom by a factor, the cursor kept where it is on the screen. */
SpaceView.prototype.zoomBy = function (factor) {
  var self = this, next = clamp(this.zoom * factor, 1, ZOOM_MAX);
  if (this.tab !== "qualities") {
    this.roleZoom = clamp(this.roleZoom * factor, 1, 8);
    return;
  }
  var s = this.local(this.fullCursor());
  SPATIAL.forEach(function (ch, i) {
    var q = self.on(ch);
    if (!q) return;
    var half = 0.5 / next, v = self.position(q);
    self.centre[q] = clamp(v - clamp(s[i], -1, 1) * half, half, 1 - half);
  });
  this.zoom = next;
};

SpaceView.prototype.project = function (p) {
  var r = this.regions.plot;
  var cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
  var x1 = p[0] * cy + p[2] * sy;
  var z1 = -p[0] * sy + p[2] * cy;
  var y1 = p[1] * cp - z1 * sp;
  var z2 = p[1] * sp + z1 * cp;
  var f = Math.min(r.w, r.h) * 1.1;
  var s = f / (CAMERA + z2);
  return { x: r.x + r.w / 2 + x1 * s, y: r.y + r.h / 2 + 0.04 * r.h - y1 * s, depth: z2, scale: s / (f / CAMERA) };
};

/** The cube's axes as seen: a screen move (dx, dy) as a move in the cube, at a point's scale.
 * Flat (no quality on y, or y locked): the move slides over the floor, up on the screen is away. */
SpaceView.prototype.unproject = function (dx, dy, at, depth, flat) {
  var cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
  var r = this.regions.plot;
  var s = Math.min(r.w, r.h) * 1.1 / (CAMERA + at.depth);
  var right = [cy, 0, sy], up = [sy * sp, cp, -cy * sp], forward = [-sy * cp, sp, cy * cp];
  if (flat && !depth) {
    var k = 1 / (sp < 0 ? Math.min(sp, -0.25) : Math.max(sp, 0.25));   // seen from the side: not too fast
    up = [sy * k, 0, -cy * k];
  }
  return [0, 1, 2].map(function (i) {
    return depth ? (-dy / s) * forward[i] : (dx / s) * right[i] + (-dy / s) * up[i];
  });
};

/** How a point looks: its size, colour and shape qualities (or the descriptors of a candidate). */
SpaceView.prototype.look = function (point) {
  var self = this, out = {};
  ["size", "colour", "shape"].forEach(function (ch) {
    var q = self.on(ch);
    out[ch] = q ? num(point[q], 0.5) : ch === "shape" ? 0 : 0.5;
  });
  return out;
};

/** How far a point is from the cursor in the qualities that have no channel (0 .. 1). */
SpaceView.prototype.away = function (point) {
  var self = this, ch = this.channels(), hidden = keys(ch).filter(function (q) { return !ch[q]; });
  if (!hidden.length) return 0;
  var sum = 0;
  hidden.forEach(function (q) { sum += Math.pow(num(point[q], 0.5) - self.position(q), 2); });
  return Math.sqrt(sum / hidden.length);
};

/** The rendered point nearest the cursor, over every quality; null without any. */
SpaceView.prototype.nearest = function () {
  var self = this, best = null, bestD = Infinity;
  this.trail().forEach(function (e) {
    if (!e.member) return;   // not in memory: nothing to play
    var d = 0;
    self.names().forEach(function (q) { d += Math.pow(num(e.point[q], 0.5) - self.position(q), 2); });
    if (d < bestD) {
      bestD = d;
      best = e;
    }
  });
  return best;
};

// ── Drawing ───────────────────────────────────────────────────────────── //

function rgba(g, c, alpha) {
  g.set_source_rgba(c[0], c[1], c[2], alpha === undefined ? (c[3] === undefined ? 1 : c[3]) : alpha);
}

function text(g, s, x, y, size, colour, alpha) {
  g.select_font_face("Arial");
  g.set_font_size(size || 10);
  rgba(g, colour || C.text, alpha);
  g.move_to(x, y);
  g.show_text(String(s));
}

function width(g, s, size) {
  g.select_font_face("Arial");
  g.set_font_size(size || 10);
  return g.text_measure(String(s))[0];
}

/** s cut with "…" to fit in w. */
function fit(g, s, w, size) {
  s = String(s);
  if (width(g, s, size) <= w) return s;
  while (s.length > 1 && width(g, s + "…", size) > w) s = s.slice(0, -1);
  return s + "…";
}

/** A glyph: round at shape 0, a star at 1. */
function glyph(g, x, y, r, spiky) {
  var n = 8, inner = r * (1 - 0.58 * clamp(spiky, 0, 1));
  for (var i = 0; i <= 2 * n; i++) {
    var a = (Math.PI * i) / n - Math.PI / 2, rr = i % 2 ? inner : r;
    var px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr;
    if (i === 0) g.move_to(px, py);
    else g.line_to(px, py);
  }
  g.close_path();
}

function ring(g, x, y, r, colour, alpha, line) {
  g.set_line_width(line || 1.5);
  rgba(g, colour, alpha);
  g.move_to(x + r, y);
  g.arc(x, y, r, 0, 2 * Math.PI);
  g.stroke();
}

function line(g, a, b, colour, alpha, w) {
  g.set_line_width(w || 1);
  rgba(g, colour, alpha);
  g.move_to(a.x, a.y);
  g.line_to(b.x, b.y);
  g.stroke();
}

SpaceView.prototype.drawGlyph = function (g, at, look, alpha, outline) {
  var r = (3.5 + 9 * clamp(look.size, 0, 1)) * clamp(at.scale, 0.55, 1.6);
  var col = tint(look.colour);
  glyph(g, at.x, at.y, r, look.shape);
  g.set_source_rgba(col[0], col[1], col[2], alpha);
  g.fill();
  if (outline) {
    glyph(g, at.x, at.y, r, look.shape);
    g.set_line_width(outline.w || 1.5);
    rgba(g, outline.c, outline.a === undefined ? 1 : outline.a);
    g.stroke();
  }
  return r;
};

SpaceView.prototype.paint = function (g, w, h, now) {
  this.layout(w, h);
  this.places = [];
  rgba(g, C.bg);
  g.rectangle(0, 0, w, h);
  g.fill();
  this.paintBar(g);
  var r = this.regions.plot;
  rgba(g, C.plot);
  g.rectangle(r.x, r.y, r.w, r.h);
  g.fill();
  if (this.tab === "qualities") this.paintQualities(g, now || 0);
  else this.paintRole(g, this.tab);
  this.paintControls(g);
  if (this.tab === "qualities") this.paintStrips(g);
  else this.paintLegend(g, this.tab);
  this.paintStatus(g);
  this.paintTip(g);
};

SpaceView.prototype.paintBar = function (g) {
  var self = this, x = 8;
  var tabs = ["qualities"].concat(keys(this.materials()));
  tabs.forEach(function (t) {
    var tw = width(g, t, 11);
    var active = t === self.tab;
    text(g, t, x, 16, 11, active ? C.text : C.dim);
    if (active) {
      rgba(g, C.accent);
      g.rectangle(x, 20, tw, 2);
      g.fill();
    }
    self.places.push({ kind: "tab", name: t, x: x - 4, y: 0, w: tw + 8, h: BAR });
    x += tw + 14;
  });
  var buttons = [["reset", "reset"], ["zoom", "+", 1], ["zoom", "−", -1]];
  var right = this.regions.bar.w - 8;
  buttons.forEach(function (b) {
    var bw = width(g, b[1], 11);
    right -= bw;
    var least = (self.tab === "qualities" ? self.zoom : self.roleZoom) <= 1.01;
    text(g, b[1], right, 16, 11, b[0] === "zoom" && b[2] < 0 && least ? C.faint : C.dim);
    self.places.push({ kind: b[0], step: b[2], x: right - 4, y: 0, w: bw + 8, h: BAR });
    right -= 12;
  });
  var z = this.tab === "qualities" ? this.zoom : this.roleZoom;
  if (z > 1.01) {
    var label = "×" + (z < 10 ? z.toFixed(1) : Math.round(z));
    text(g, label, right - width(g, label, 10) + 4, 16, 10, C.accent);
  }
};

/** A circle of the sphere (radius rr, at height h on an axis), as projected points. */
SpaceView.prototype.circle = function (axis, rr, h) {
  var out = [];
  for (var i = 0; i <= 72; i++) {
    var a = (2 * Math.PI * i) / 72, u = Math.cos(a) * rr, v = Math.sin(a) * rr;
    var p = axis === "y" ? [u, h, v] : axis === "x" ? [h, u, v] : [u, v, h];
    out.push(this.project(p));
  }
  return out;
};

/** A projected path, its far half fainter. */
function path(g, pts, mid, colour, near, far, w) {
  g.set_line_width(w || 1);
  for (var i = 1; i < pts.length; i++) {
    var back = (pts[i - 1].depth + pts[i].depth) / 2 > mid.depth;
    rgba(g, colour, back ? far : near);
    g.move_to(pts[i - 1].x, pts[i - 1].y);
    g.line_to(pts[i].x, pts[i].y);
    g.stroke();
  }
}

/** The sphere: the space, a continuum. Its middle is every quality at the middle of its window,
 * its surface every quality somewhere at an end. labels: {x: {name}, ...} for a role's view. */
SpaceView.prototype.paintSphere = function (g, labels) {
  var self = this, r = this.regions.plot, mid = this.project([0, 0, 0]);
  var f = Math.min(r.w, r.h) * 1.1;
  var rs = (RAD * f) / Math.sqrt(CAMERA * CAMERA - RAD * RAD);
  // the body: a soft light from above left
  g.set_source_rgba(1, 1, 1, 0.025);
  g.move_to(mid.x + rs, mid.y);
  g.arc(mid.x, mid.y, rs, 0, 2 * Math.PI);
  g.fill();
  for (var k = 1; k <= 6; k++) {
    var rr = rs * (1 - k * 0.13);
    g.set_source_rgba(1, 1, 1, 0.012);
    g.move_to(mid.x - rs * 0.28 * (k / 6) + rr, mid.y - rs * 0.32 * (k / 6));
    g.arc(mid.x - rs * 0.28 * (k / 6), mid.y - rs * 0.32 * (k / 6), rr, 0, 2 * Math.PI);
    g.fill();
  }
  ring(g, mid.x, mid.y, rs, C.edge, 0.8, 1.2);
  // its circles: the equator and two meridians, and two latitudes
  path(g, this.circle("y", RAD, 0), mid, C.edge, 0.75, 0.3, 1);
  path(g, this.circle("x", RAD, 0), mid, C.edge, 0.45, 0.18, 1);
  path(g, this.circle("z", RAD, 0), mid, C.edge, 0.45, 0.18, 1);
  [-0.5, 0.5].forEach(function (h) { path(g, self.circle("y", RAD * Math.sqrt(1 - h * h), RAD * h), mid, C.edge, 0.3, 0.12, 1); });
  function label(s, x, y, size, colour) {   // centred on x, kept inside the plot
    var tw = width(g, s, size);
    text(g, s, clamp(x - tw / 2, r.x + 4, r.x + r.w - tw - 4), clamp(y, r.y + 12, r.y + r.h - 4), size, colour);
  }
  // the axes, from one end through the middle to the other
  SPATIAL.forEach(function (ch, i) {
    var q = labels ? labels[ch] : self.on(ch);
    if (!q) return;
    var lo = [0, 0, 0], hi = [0, 0, 0];
    lo[i] = -RAD;
    hi[i] = RAD;
    var a = self.project(lo), b = self.project(hi);
    line(g, a, b, C.dim, 0.55, 1.2);
    var name = typeof q === "string" ? q : q.name;
    var dx = b.x - a.x, dy = b.y - a.y, len = Math.max(1, Math.sqrt(dx * dx + dy * dy));
    var lx = b.x + (dx / len) * 16, ly = b.y + (dy / len) * 16 + 4;
    label(fit(g, ch + "  " + name, 150, 10), lx, ly, 10, C.text);
    if (labels) return;
    var win = self.window(q), words = (self.qualities()[q] || {}).ends;
    var zoomed = win[1] - win[0] < 0.999;
    var far = zoomed ? round(win[0], 2) + " – " + round(win[1], 2) : words && words.length === 2 ? "→ " + words[1] : "";
    if (far) label(fit(g, far, 130, 9), lx, ly + 12, 9, C.dim);
    if (!zoomed && words && words.length === 2) {
      label(fit(g, words[0], 120, 9), a.x - (dx / len) * 14, a.y - (dy / len) * 14 + 4, 9, C.faint);
    }
  });
  return { x: mid.x, y: mid.y, r: rs };
};

/** One faint line of help at the foot of the plot. */
SpaceView.prototype.hint = function (g, s) {
  var r = this.regions.plot;
  text(g, fit(g, s, r.w - 16, 9), r.x + 8, r.y + r.h - 6, 9, C.faint);
};

SpaceView.prototype.paintQualities = function (g, now) {
  var self = this;
  var r = this.regions.plot;
  if (!this.names().length) {
    text(g, "This recipe has no qualities.", r.x + 12, r.y + 24, 11, C.dim);
    text(g, "Ask the model for some, or add \"qualities\" to its .json.", r.x + 12, r.y + 40, 10, C.faint);
    return;
  }
  this.paintSphere(g);
  this.hint(g, "drag the cursor, let go: it renders · W A S D, Q E: move · 1 … 9: the options · wheel: zoom, sideways: turn");
  var spokes = [];
  var items = this.trail().map(function (e) {
    var at = self.project(self.cube(e.point));
    var n = num(e.options, 1), k = num(e.option, 1);
    if (n > 1 && k > 1) {   // the batch's other options: around the first, on a small ring
      var a = -Math.PI / 2 + (2 * Math.PI * (k - 2)) / (n - 1), rr = RING * clamp(at.scale, 0.7, 1.4);
      var centre = at;
      at = { x: centre.x + Math.cos(a) * rr, y: centre.y + Math.sin(a) * rr, depth: centre.depth, scale: centre.scale * 0.7 };
      spokes.push([centre, at, e]);
    }
    return { kind: "point", entry: e, at: at };
  });
  spokes.forEach(function (sp) {
    var far = self.away(sp[2].point);
    line(g, sp[0], sp[1], C.dim, 0.45 * (1 - Math.min(0.75, far * 1.6)), 1);
  });
  var cursorAt = this.project(this.cube(this.fullCursor()));
  items.push({ kind: "cursor", at: cursorAt });
  items.sort(function (a, b) { return b.at.depth - a.at.depth; });
  // the cursor's foot on the equator's plane: where it stands, above or under it
  var c3 = this.cube(this.fullCursor());
  var foot = this.project([c3[0], 0, c3[2]]);
  line(g, foot, cursorAt, C.white, 0.35, 1);
  rgba(g, C.white, 0.18);
  g.move_to(foot.x + 5, foot.y);
  g.arc(foot.x, foot.y, 5 * foot.scale, 0, 2 * Math.PI);
  g.fill();
  var current = this.data ? this.data.current : 0;
  items.forEach(function (it) {
    if (it.kind === "point") {
      var e = it.entry, look = self.look(e.point);
      var s = self.local(e.point), out = Math.max(Math.abs(s[0]), Math.abs(s[1]), Math.abs(s[2]));
      var alpha = 0.88 * (1 - Math.min(0.75, self.away(e.point) * 1.6)) * (out > 1 ? 0.3 : 1)   // out of the window
        * (e.member ? 1 : 0.3);                                                                  // not in memory
      var outline = e.member && e.member === current ? { c: C.white, w: 2, a: 0.95 } : null;
      var rr = self.drawGlyph(g, it.at, look, alpha, outline);
      if (e.edited && e.edited.length) {
        rgba(g, C.white, 0.9);
        g.move_to(it.at.x + 1.6, it.at.y);
        g.arc(it.at.x, it.at.y, 1.6, 0, 2 * Math.PI);
        g.fill();
      }
      self.places.push({ kind: "point", member: e.member, entry: e, x: it.at.x, y: it.at.y, r: rr + 3 });
    } else {
      var lookC = self.look(self.fullCursor());
      var rc = self.drawGlyph(g, it.at, lookC, 0.55, { c: C.white, w: 2 });
      if (self.animating()) {
        var t = ((now || 0) % 900) / 900;
        ring(g, it.at.x, it.at.y, rc + 4 + 10 * t, C.accent, 0.8 * (1 - t), 1.5);
      }
      self.places.push({ kind: "cursor", x: it.at.x, y: it.at.y, r: rc + 5 });
    }
  });
};

/** A candidate's place: its "at" on each channel (0.5 where it has no such descriptor), on the
 * sphere, spread by the role's zoom. */
function at3(u, zoom) {
  return world(SPATIAL.map(function (ch) { return (num((u.at || {})[ch], 0.5) * 2 - 1) * (zoom || 1); }));
}

SpaceView.prototype.roleState = function (role) {
  return ((this.data && this.data.candidates) || {})[role] || null;
};

SpaceView.prototype.usedUnits = function (role) {
  var current = this.data ? this.data.current : 0;
  var entry = this.trail().filter(function (e) { return e.member === current; })[0];
  return (entry && entry.materials && entry.materials[role]) || [];
};

SpaceView.prototype.paintRole = function (g, role) {
  var self = this;
  var r = this.regions.plot;
  var found = this.roleState(role);
  if (!found) {
    text(g, "Asking the database for the " + role + "'s candidates…", r.x + 12, r.y + 24, 11, C.dim);
    return;
  }
  var show = found.show || {};
  var labels = {};
  SPATIAL.forEach(function (ch) { if (show[ch]) labels[ch] = { name: show[ch] }; });
  this.paintSphere(g, labels);
  this.hint(g, "click: hear it · shift-click: use it · double-click: what is inside · wheel: zoom");
  var pinned = ((this.data && this.data.pins) || {})[role] || [];
  var used = this.usedUnits(role);
  var items = (found.units || []).map(function (u) { return { u: u, at: self.project(at3(u, self.roleZoom)) }; });
  items.sort(function (a, b) { return b.at.depth - a.at.depth; });
  items.forEach(function (it) {
    var a = it.u.at || {};
    var look = { size: num(a.size, 0.4), colour: num(a.colour, 0.5), shape: num(a.shape, 0) };
    var outline = pinned.indexOf(it.u.unit) >= 0 ? { c: C.accent, w: 2.2 }
      : used.indexOf(it.u.unit) >= 0 ? { c: C.white, w: 1.6 } : null;
    var s = (it.u.at || {}), far = self.roleZoom > 1 && SPATIAL.some(function (ch) { return Math.abs((num(s[ch], 0.5) * 2 - 1) * self.roleZoom) > 1; });
    var rr = self.drawGlyph(g, it.at, look, far ? 0.25 : 0.85, outline);
    if (self.previewed === it.u.unit) ring(g, it.at.x, it.at.y, rr + 4, C.white, 0.6, 1);
    self.places.push({ kind: "candidate", unit: it.u, x: it.at.x, y: it.at.y, r: rr + 3 });
  });
  if (!items.length) text(g, "Nothing found here.", r.x + 12, r.y + 24, 11, C.dim);
};

/** The batch's row: how many options a render makes, how varied their material, another batch here. */
SpaceView.prototype.paintControls = function (g) {
  var self = this, r = this.regions.controls, y = r.y + 14, x = 10;
  rgba(g, C.bg);
  g.rectangle(r.x, r.y, r.w, r.h);
  g.fill();
  function stepper(label, value, kind, lessOk, moreOk) {
    text(g, label, x, y, 9, C.dim);
    x += width(g, label, 9) + 6;
    text(g, "−", x, y, 11, lessOk ? C.text : C.faint);
    self.places.push({ kind: kind, step: -1, x: x - 4, y: r.y, w: 14, h: r.h });
    x += 12;
    text(g, value, x, y, 10, C.accent);
    x += width(g, value, 10) + 5;
    text(g, "+", x, y, 11, moreOk ? C.text : C.faint);
    self.places.push({ kind: kind, step: 1, x: x - 4, y: r.y, w: 14, h: r.h });
    x += 22;
  }
  var n = this.variations(), v = this.variety();
  stepper("options", String(n), "options", n > 1, n < OPTIONS_MAX);
  stepper("variety", v.toFixed(2), "variety", v > 0, v < 1);
  if (this.names().length || keys(this.materials()).length) {
    var label = "another batch here";
    var lw = width(g, label, 10), bx = r.w - lw - 10;
    if (bx > x) {
      text(g, label, bx, y, 10, C.dim);
      this.places.push({ kind: "more", x: bx - 4, y: r.y, w: lw + 8, h: r.h });
    }
  }
};

SpaceView.prototype.paintStrips = function (g) {
  var self = this, s = this.regions.strips, ch = this.channels();
  var trail = this.trail(), current = this.data ? this.data.current : 0;
  this.names().forEach(function (q, i) {
    var y = s.y + 4 + i * ROW, d = self.qualities()[q] || {};
    var locked = Boolean(self.locks[q]);
    // the lock
    rgba(g, locked ? C.accent : C.faint);
    g.rectangle(8, y + 4, 9, 9);
    if (locked) g.fill();
    else {
      g.set_line_width(1);
      g.stroke();
    }
    self.places.push({ kind: "lock", q: q, x: 4, y: y, w: 18, h: 18 });
    text(g, ch[q] || "–", 24, y + 12, 9, C.accent);
    text(g, q, 62, y + 12, 11, locked ? C.dim : C.text);
    var ends = d.ends && d.ends.length === 2 ? d.ends[0] + "  ↔  " + d.ends[1] : "";
    var nameW = width(g, q, 11);
    if (ends) {
      var e = fit(g, ends, s.w - 74 - nameW - 40, 9);
      text(g, e, s.w - 10 - width(g, e, 9), y + 12, 9, C.dim);
    }
    // the track, drawn in its channel's way
    var tx = 62, tw = s.w - 72, ty = y + 21;
    if (ch[q] === "colour") {
      for (var k = 0; k < 24; k++) {
        var col = tint(k / 23);
        g.set_source_rgba(col[0], col[1], col[2], 0.8);
        g.rectangle(tx + (tw * k) / 24, ty - 2, tw / 24 + 0.5, 4);
        g.fill();
      }
    } else if (ch[q] === "size") {
      rgba(g, C.faint);
      g.move_to(tx, ty);
      g.line_to(tx + tw, ty - 3);
      g.line_to(tx + tw, ty + 3);
      g.close_path();
      g.fill();
    } else {
      line(g, { x: tx, y: ty }, { x: tx + tw, y: ty }, C.faint, 1, 2);
    }
    if (ch[q] === "shape") {
      rgba(g, C.dim);
      glyph(g, tx - 6, ty, 3, 0);
      g.fill();
      glyph(g, tx + tw + 6, ty, 3.5, 1);
      g.fill();
    }
    trail.forEach(function (en) {
      var vx = tx + tw * num(en.point[q], 0.5);
      line(g, { x: vx, y: ty - 5 }, { x: vx, y: ty + 5 }, en.member === current ? C.white : C.dim, en.member === current ? 0.9 : 0.5);
    });
    var v = self.position(q), hx = tx + tw * v;
    var look = { size: ch[q] === "size" ? v : 0.35, colour: ch[q] === "colour" ? v : 0.5, shape: ch[q] === "shape" ? v : 0 };
    self.drawGlyph(g, { x: hx, y: ty, scale: 0.8 }, look, locked ? 0.4 : 1, { c: C.white, w: 1.2, a: locked ? 0.4 : 1 });
    self.places.push({ kind: "strip", q: q, x: tx - 4, y: y + 13, w: tw + 8, h: 14, tx: tx, tw: tw });
  });
};

SpaceView.prototype.paintLegend = function (g, role) {
  var self = this, s = this.regions.strips, found = this.roleState(role);
  var show = (found && found.show) || {};
  var y = s.y + 4;
  if (found && found.parent) {
    var p = found.parent;
    text(g, fit(g, "inside " + p.name + "  (" + p.level + " " + p.start_ms + "–" + p.end_ms + " ms)", s.w - 20, 10), 10, y + 12, 10, C.text);
  } else {
    var spec = this.materials()[role] || {};
    text(g, fit(g, spec.description || spec.text || role, s.w - 20, 10), 10, y + 12, 10, C.dim);
  }
  y += ROW * 0.8;
  CHANNELS.forEach(function (ch, i) {
    var col = i % 2, row = Math.floor(i / 2);
    var x = 10 + col * (s.w / 2), yy = y + row * 15 + 10;
    text(g, ch, x, yy, 9, C.accent);
    text(g, fit(g, show[ch] || "–", s.w / 2 - 50, 10), x + 38, yy, 10, show[ch] ? C.text : C.faint);
  });
  var by = s.y + s.h - 10, bx = 10;
  var buttons = [];
  if (found && found.parent) buttons.push(["back", "← back to the search"]);
  if (((this.data && this.data.pins) || {})[role]) buttons.push(["unpin", "let the seed choose"]);
  buttons.push(["refresh", "search again"]);
  buttons.forEach(function (b) {
    var bw = width(g, b[1], 10);
    text(g, b[1], bx, by, 10, C.dim);
    self.places.push({ kind: b[0], role: role, x: bx - 4, y: by - 12, w: bw + 8, h: 16 });
    bx += bw + 16;
  });
};

SpaceView.prototype.paintStatus = function (g) {
  var self = this, s = this.regions.status, d = this.data || {};
  var msg, colour = C.dim;
  if (d.error) {
    msg = d.error;
    colour = C.error;
  } else if (d.rendering) {
    var b = d.batch || {};
    msg = num(b.options, 1) > 1 ? "rendering option " + Math.min(num(b.done, 0) + 1, b.options) + " of " + b.options + "…"
      : "rendering where the cursor is…";
    colour = C.accent;
  } else if (this.trail().length) {
    var playing = this.entryOf(d.current);
    msg = this.trail().length + " heard · playing " + this.target() + "." + d.current
      + (playing && num(playing.options, 1) > 1 ? " (option " + playing.option + " of " + playing.options + ")" : "");
  } else {
    msg = this.names().length ? "move the cursor and let go: it renders there" : "";
  }
  var right = s.w - 8;
  if (d.on) {
    [["off", "end"], ["clear", "clear"]].forEach(function (b) {
      var bw = width(g, b[1], 10);
      right -= bw;
      text(g, b[1], right, s.y + 12, 10, C.dim);
      self.places.push({ kind: b[0], x: right - 4, y: s.y, w: bw + 8, h: STATUS });
      right -= 12;
    });
  }
  text(g, fit(g, msg, right - 16, 10), 8, s.y + 12, 10, colour);
};

SpaceView.prototype.paintTip = function (g) {
  var hv = this.hover;
  if (!hv) return;
  var lines = [];
  if (hv.kind === "point") {
    var e = hv.entry;
    lines.push((e.member ? this.target() + "." + e.member : "not in memory: click to render it again") + (num(e.options, 1) > 1 ? "  option " + e.option + " of " + e.options : "")
      + (e.ms ? "  " + (e.ms / 1000).toFixed(1) + " s" : "") + (e.edited && e.edited.length ? "  (moved on the panel: " + e.edited.join(", ") + ")" : ""));
    lines.push(this.names().map(function (q) { return q + " " + num(e.point[q], 0.5).toFixed(2); }).join("  "));
    var mats = keys(e.materials).map(function (r) { return r + " " + e.materials[r].join(","); }).join("  ");
    if (mats) lines.push(mats);
  } else if (hv.kind === "candidate") {
    var u = hv.unit;
    lines.push(u.name);
    lines.push(u.level + " " + u.start_ms + "–" + u.end_ms + " ms" + (u.similarity !== null && u.similarity !== undefined ? "  words " + u.similarity : ""));
    var vals = keys(u.values).map(function (k) { return k + " " + u.values[k]; }).join("  ");
    if (vals) lines.push(vals);
  } else if (hv.kind === "cursor") {
    var self = this;
    lines.push("the cursor: drag it (shift: in depth) or move with W A S D, Q E; let go to render");
    lines.push(this.names().map(function (q) { return q + " " + self.position(q).toFixed(2); }).join("  "));
  } else return;
  var r = this.regions.plot, size = 10, w = 0;
  lines = lines.map(function (l) { return fit(g, l, r.w - 24, size); });
  lines.forEach(function (l) { w = Math.max(w, width(g, l, size)); });
  var h = lines.length * 13 + 6, x = clamp(hv.x + 12, r.x + 4, r.x + r.w - w - 12), y = clamp(hv.y - h - 8, r.y + 4, r.y + r.h - h - 4);
  g.set_source_rgba(0.06, 0.065, 0.07, 0.92);
  g.rectangle(x, y, w + 10, h);
  g.fill();
  lines.forEach(function (l, i) { text(g, l, x + 5, y + 13 + i * 13, size, i ? C.dim : C.text); });
};

// ── Gestures ──────────────────────────────────────────────────────────── //

function inside(p, x, y) {
  if (p.r !== undefined) return Math.pow(x - p.x, 2) + Math.pow(y - p.y, 2) <= p.r * p.r;
  return x >= p.x && x <= p.x + p.w && y >= p.y && y <= p.y + p.h;
}

/** What is under (x, y): the nearest round thing, else a box; null for nothing. */
SpaceView.prototype.hit = function (x, y) {
  var best = null, bestD = Infinity;
  for (var i = 0; i < this.places.length; i++) {
    var p = this.places[i];
    if (!inside(p, x, y)) continue;
    var d = p.r !== undefined ? Math.pow(x - p.x, 2) + Math.pow(y - p.y, 2) : 1e9;
    if (p.kind === "cursor") d -= 4;   // the cursor wins over a point under it
    if (d < bestD) {
      bestD = d;
      best = p;
    }
  }
  return best;
};

SpaceView.prototype.inPlot = function (x, y) {
  var r = this.regions && this.regions.plot;
  return Boolean(r) && x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;
};

SpaceView.prototype.pointMessage = function () {
  var self = this, out = [0, "space", "point"];
  this.names().forEach(function (q) { out.push(q, round(self.position(q), 4)); });
  return out;
};

/** While dragging: the rendered point nearest the cursor, played when it changes. */
SpaceView.prototype.nearestPlay = function () {
  var e = this.nearest();
  if (!e || e.member === this.dragHeard) return [];
  this.dragHeard = e.member;
  return this.play(e.member);
};

SpaceView.prototype.mouseDown = function (x, y, mods) {
  mods = mods || {};
  var hit = this.hit(x, y);
  if (!hit) {
    if (this.inPlot(x, y)) this.drag = { kind: "rotate", x: x, y: y };
    return [];
  }
  var self = this;
  switch (hit.kind) {
    case "tab":
      this.tab = hit.name;
      this.hover = null;
      if (hit.name !== "qualities" && !this.roleState(hit.name)) return [[0, "space", "candidates", hit.name]];
      return [];
    case "zoom":
      this.zoomBy(hit.step > 0 ? ZOOM_STEP : 1 / ZOOM_STEP);
      return [];
    case "reset":
      this.yaw = YAW;
      this.pitch = PITCH;
      this.zoom = 1;
      this.roleZoom = 1;
      this.centre = {};
      return [];
    case "lock":
      this.locks[hit.q] = !this.locks[hit.q];
      return [];
    case "strip":
      if (this.locks[hit.q]) return [];
      this.drag = { kind: "strip", q: hit.q, place: hit };
      this.cursor[hit.q] = clamp((x - hit.tx) / hit.tw, 0, 1);
      return this.nearestPlay();
    case "cursor":
      this.drag = { kind: "cursor", x: x, y: y, moved: false, depth: Boolean(mods.shift) };
      return [];
    case "point":
      this.cursor = Object.assign({}, hit.entry.point);
      if (!hit.member) return [[0, "space", "again", hit.entry.batch, num(hit.entry.option, 1)]];
      return [[0, "space", "go", hit.member]];
    case "candidate":
      if (mods.shift) return [[0, "space", "pin", this.tab, hit.unit.unit]];
      if (mods.cmd || mods.alt) return [[0, "space", "candidates", this.tab, hit.unit.unit]];
      this.previewed = hit.unit.unit;
      return [[2, "open", hit.unit.path], [2, "seek", hit.unit.start_ms, hit.unit.end_ms]];
    case "back":
    case "refresh":
      return [[0, "space", "candidates", hit.role]];
    case "unpin":
      return [[0, "space", "unpin", hit.role]];
    case "options":
      var n = clamp(this.variations() + hit.step, 1, OPTIONS_MAX);
      if (n === this.variations()) return [];
      this.data = Object.assign({}, this.data || {}, { variations: n });
      return [[0, "space", "variations", n]];
    case "variety":
      var v = clamp(Math.round((this.variety() + hit.step * 0.25) * 4) / 4, 0, 1);
      if (v === this.variety()) return [];
      this.data = Object.assign({}, this.data || {}, { variety: v });
      return [[0, "space", "variety", v]];
    case "more":
      return [[0, "space", "more"]];
    case "clear":
      return [[0, "space", "clear"]];
    case "off":
      return [[0, "space", "off"]];
  }
  return [];
};

SpaceView.prototype.mouseDrag = function (x, y, mods) {
  var d = this.drag;
  if (!d) return [];
  mods = mods || {};
  if (d.kind === "rotate") {
    this.yaw += (x - d.x) * 0.01;
    this.pitch = clamp(this.pitch + (y - d.y) * 0.01, -1.45, 1.45);
    d.x = x;
    d.y = y;
    return [];
  }
  if (d.kind === "strip") {
    this.cursor[d.q] = clamp((x - d.place.tx) / d.place.tw, 0, 1);
    return this.nearestPlay();
  }
  if (d.kind === "cursor") {
    var w = this.cube(this.fullCursor());
    var at = this.project(w);
    var height = this.on("y");
    var move = this.unproject(x - d.x, y - d.y, at, d.depth || Boolean(mods.shift), !height || Boolean(this.locks[height]));
    this.setFromBall([(w[0] + move[0]) / RAD, (w[1] + move[1]) / RAD, (w[2] + move[2]) / RAD]);
    d.x = x;
    d.y = y;
    d.moved = true;
    return this.nearestPlay();
  }
  return [];
};

/** The end of a gesture: a cursor or a strip let go renders there. */
SpaceView.prototype.mouseUp = function () {
  var d = this.drag;
  this.drag = null;
  if (d && ((d.kind === "cursor" && d.moved) || d.kind === "strip")) return [this.pointMessage()];
  return [];
};

SpaceView.prototype.doubleClick = function (x, y) {
  var hit = this.hit(x, y);
  if (hit && hit.kind === "candidate") return [[0, "space", "candidates", this.tab, hit.unit.unit]];
  if (!hit && this.inPlot(x, y)) {
    this.yaw = YAW;
    this.pitch = PITCH;
  }
  return [];
};

/** The wheel or two fingers on a pad: up and down zoom (towards the cursor), sideways turns,
 * with option up and down tilts. Steps are clamped: a wheel's notch and a pad's glide both work. */
SpaceView.prototype.wheel = function (x, y, dx, dy, mods) {
  mods = mods || {};
  if (!this.inPlot(x, y)) return false;
  dx = clamp(num(dx, 0), -4, 4);
  dy = clamp(num(dy, 0), -4, 4);
  if (mods.alt) this.pitch = clamp(this.pitch + dy * 0.05, -1.45, 1.45);
  else if (dy) this.zoomBy(Math.exp(dy * 0.12));
  if (dx) this.yaw += dx * 0.05;
  return true;
};

/** A key pressed (the view has the keyboard: it was clicked): W A S D move along the view, Q E down
 * and up, the arrows turn; fast: 3 times as far. One step a press; held, the keyboard repeats it.
 * When no key has come for SETTLE ms, it renders there (tick). Returns the messages it calls for
 * (the nearest rendered point, played on the way); null when the key is not one of these. */
SpaceView.prototype.keyDown = function (code, now, fast) {
  var k = keyOf(code);
  if (k === null) return null;
  if (k >= 49 && k <= 57) {   // 1 .. 9: that option of the batch playing
    var o = this.currentBatch().filter(function (e) { return num(e.option, 1) === k - 48; })[0];
    return o && o.member !== (this.data && this.data.current) ? [[0, "space", "go", o.member]] : [];
  }
  if (this.tab !== "qualities" || !this.names().length) return null;
  var a = KEYS[k], m = fast ? 3 : 1;
  if (a.turn) {
    this.yaw += a.turn[0] * TURN * m;
    this.pitch = clamp(this.pitch + a.turn[1] * TURN * m, -1.45, 1.45);
    return [];
  }
  // forward is away from the eye along the equator's plane, right is the screen's right
  var cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
  var forward = [sy, 0, -cy], right = [cy, 0, sy], step = STEP * m;
  var w = this.cube(this.fullCursor());
  var b = [0, 1, 2].map(function (i) {
    return w[i] / RAD + step * (a.move[0] * forward[i] + a.move[1] * right[i] + (i === 1 ? a.move[2] : 0));
  });
  var before = JSON.stringify(this.fullCursor());
  this.setFromBall(b);
  if (JSON.stringify(this.fullCursor()) !== before) this.keyMoved = true;
  if (this.keyMoved) this.settleAt = num(now, 0) + SETTLE;
  return this.nearestPlay();
};

/** A render waits for the keys to rest: the view's clock must run. */
SpaceView.prototype.moving = function () {
  return this.settleAt > 0;
};

/** The clock (now in ms): the keys at rest for SETTLE ms, it renders where they left the cursor. */
SpaceView.prototype.tick = function (now) {
  if (!this.settleAt || num(now, 0) < this.settleAt) return [];
  this.settleAt = 0;
  var moved = this.keyMoved;
  this.keyMoved = false;
  return moved ? [this.pointMessage()] : [];
};

/** The pointer resting: what it is over, for the tip. True when that changed. */
SpaceView.prototype.mouseMove = function (x, y) {
  var hit = x === null ? null : this.hit(x, y);
  if (hit && ["point", "candidate", "cursor"].indexOf(hit.kind) < 0) hit = null;
  var same = (hit && this.hover && hit.kind === this.hover.kind && hit.x === this.hover.x && hit.y === this.hover.y) || (!hit && !this.hover);
  this.hover = hit;
  return !same;
};

exports.SpaceView = SpaceView;
exports.ballOf = ballOf;
exports.cubeOf = cubeOf;
exports.KEYS = KEYS;
exports.keyOf = keyOf;
exports.assign = assign;
exports.tint = tint;
exports.CHANNELS = CHANNELS;
