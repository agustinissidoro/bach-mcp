/*
bachmcp.gui.params.buffer.js
----------------------------
The panel of a buffer instance (bachmcp.soundrender~: a recipe, recipes/<name>.json): dials, and
four tabs under the title row.

  dials             the recipe's qualities first (its .json "qualities"), each a dial of its own
                    colour; turning one moves the parameters it moves (their breakpoints, as
                    recipe_spec.py's values_at), which take its colour. Then the parameters, as dials
                    (menus, toggles and the rest as they are).
  layers            the layers the sound is made of (the .json "layers": what each sounds like alone,
                    its part), with the files that feed each one and its level in the mix.
  materials         every file the sound (the candidate chosen) is made of, and where each comes from:
                    a database (its name and the file's folder), Freesound (who made it, its
                    license, its number) or a folder; the role and the layer it feeds, the part
                    taken, the options that use it. All options at once, or one (the chips).
  plans             the recipe's pre-composed plans (the .json "plan_cards", made from the model's
                    "plans"): each its name, what it is (its description) and its chain, each
                    layer's calls in order; a click makes that plan (its values set) and the recipe
                    renders there.

What the options are made of comes from the runner, after each option and each of the panel's verbs:
buffer_state, a Max dictionary (runner.py's _state_said). The rest comes in the spec (the recipe's
.json, spec_file).

Installed on the Panel (bachmcp.gui.params.panel.js) by install(Panel). ECMAScript 5, as the
panel, so it loads in the legacy engine and in Node.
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
var elements = need("bachmcp.gui.params.elements.js");
var THEME = base.THEME,
  clamp = base.clamp,
  inside = base.inside,
  box = base.box,
  rounded = base.rounded,
  label = base.label,
  outline = base.outline,
  dot = base.dot,
  color = base.color,
  copy = base.copy,
  clipTo = base.clipTo,
  unclip = base.unclip,
  formatNumber = base.formatNumber;

// Qualities (the macros) is the main tab; mixer and params are tabs of their own; the candidates are not
// a tab: they are always on the panel, over the tabs, and what the tabs show follows the one chosen.
var TABS = [
  { id: "qualities", text: "qualities" },
  { id: "mixer", text: "mixer" },
  { id: "params", text: "params" },
  { id: "layers", text: "layers" },
  { id: "materials", text: "materials" },
  { id: "material", text: "material" },
  { id: "use", text: "use only" },
  { id: "plans", text: "plans" }
];
var DIAL_TABS = { qualities: true, mixer: true, params: true };
var CAND_H = 96;     // the candidates block (at chrome 1): title row, write row, two rows of index buttons
var TAB_H = 236;     // the tab chosen: this high whatever it holds; more scrolls
var OLD_TABS = { quick: "plans", files: "materials" };   // a tab saved by an older panel: its new name

/** A tab id from an older panel (dials, candidates) or a patch: one that exists. */
function tabId(id) {
  if (OLD_TABS[id]) id = OLD_TABS[id];
  for (var i = 0; i < TABS.length; i++) if (TABS[i].id === id) return id;
  return "qualities";
}

// ── Colours ─────────────────────────────────────────────────────────────── //

/** h, s, l in 0..1 -> [r, g, b, 1]. */
function hsl(h, s, l) {
  function part(t) {
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
    t = (t + 1) % 1;
    if (t < 1 / 6) return p + (q - p) * 6 * t;
    if (t < 1 / 2) return q;
    if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
    return p;
  }
  return [part(h + 1 / 3), part(h), part(h - 1 / 3), 1];
}

// one hue for each quality, far apart, none the orange of the free parameters
var HUES = [195, 275, 335, 140, 225, 55, 300, 170, 250, 15];

/** The colour of the i-th quality (and of the parameters it moves). */
function qualityColour(i) {
  var round = Math.floor(i / HUES.length);
  return hsl(HUES[i % HUES.length] / 360, 0.62 - 0.12 * (round % 2), 0.62 - 0.06 * (round % 3));
}

/** A quality's track: from a dim grey of its hue (one end) to its colour (the other). */
function qualityGradient(i) {
  return [hsl(HUES[i % HUES.length] / 360, 0.16, 0.30), qualityColour(i)];
}

/** The colour of the i-th layer: the same wheel, paler. */
function layerColour(i) {
  return hsl(HUES[(i + 3) % HUES.length] / 360, 0.38, 0.66);
}

function alpha(c, a) {
  return [c[0], c[1], c[2], (c[3] === undefined ? 1 : c[3]) * a];
}

// ── A quality's parameters (recipe_spec.py's values_at) ───────────────────────── //

function isNumber(v) {
  return typeof v === "number" && isFinite(v);
}

/** Whether a parameter takes whole numbers: a whole step of 1 or more; without a step, a whole
 * declared value in a range of whole ends (JSON cannot tell 1 from 1.0 here). */
function whole(decl) {
  if (isNumber(decl.step) && decl.step > 0) return decl.step >= 1 && Math.round(decl.step) === decl.step;
  var d = decl.def !== undefined ? decl.def : decl.value, r = decl.range || [];
  return isNumber(d) && Math.round(d) === d && isNumber(r[0]) && isNumber(r[1]) &&
    Math.round(r[0]) === r[0] && Math.round(r[1]) === r[1] && r[1] - r[0] >= 2;
}

/**
 * The value of a parameter at position pos (0..1) from its breakpoints [[position, value], ...]:
 * a straight line between two of them, held outside them; a value that is not a number held from the
 * breakpoint at or before pos. decl: the parameter as the panel holds it (its step: whole numbers).
 */
function valueAt(points, pos, decl) {
  var pts = (points || []).filter(function (p) { return p && p.length === 2 && isNumber(p[0]); })
    .slice().sort(function (a, b) { return a[0] - b[0]; });
  if (!pts.length) return undefined;
  var v;
  if (!isNumber(pts[0][1])) {
    v = pts[0][1];
    for (var i = 0; i < pts.length; i++) if (pts[i][0] <= pos) v = pts[i][1];
    return v;
  }
  if (pos <= pts[0][0]) v = pts[0][1];
  else if (pos >= pts[pts.length - 1][0]) v = pts[pts.length - 1][1];
  else {
    for (var k = 1; k < pts.length; k++) {
      if (pos <= pts[k][0]) {
        var a = pts[k - 1], b = pts[k], t = b[0] === a[0] ? 1 : (pos - a[0]) / (b[0] - a[0]);
        v = a[1] + (b[1] - a[1]) * t;
        break;
      }
    }
  }
  if (decl && whole(decl)) v = Math.round(v);
  else v = Number(v.toFixed(6));
  return v;
}

/** Whether a parameter is a volume, for the mixer: a slider in dB, or named a gain, a level, a
 * volume (gain_db, rain_level, metal_volume, vol ...). */
function isVolume(decl) {
  if (!decl || decl.type !== "slider" || !decl.range) return false;
  if (/^db$/i.test(String(decl.unit || ""))) return true;
  return /(^|_)(gain|level|volume|vol)(_db)?$|_db$/i.test(String(decl.name || ""));
}

/** atoms for an outlet other than the runner's: 1 the player of the target (set <target>.<n>, 1),
 * 2 a file player (sfplay~: open <path>, seek <start> <end> | 1). Arrays as all messages, the
 * outlet a property the v8ui reads (not enumerable: compared as plain arrays). */
function to(n, atoms) {
  Object.defineProperty(atoms, "outlet", { value: n, enumerable: false });
  return atoms;
}

/** What stops a player: 0 for the target's and the file player, stop for render~ (outlet 2). */
function stopMessage(outlet) {
  return outlet === 2 ? to(2, ["stop"]) : to(outlet, [0]);
}

/** What a ▶ of a file's part is known by. */
function soundKey(path, start, end) {
  return [path, start, end].join("|");
}

/** A file played by a file player (outlet 3: sfplay~ open <path>, seek <start> <end> | 1): a part of it
 * (ms) or the whole of it. What is not a unit of a database (no id) has only this. */
function playFile(path, start, end) {
  if (!path) return [];
  var out = [to(3, ["open", String(path)])];
  if (isNumber(start) && isNumber(end) && end > start) out.push(to(3, ["seek", Math.round(start), Math.round(end)]));
  else out.push(to(3, [1]));
  return out;
}

/** A unit of a database played as bachmcp.database.render~ takes it (outlet 2: database <path>,
 * units <id>, play id <id>): a section, an event or a layer of a file, as the analysis made it. null
 * when the unit has no id or database (a plain file). */
function playUnit(u) {
  if (!u || !isNumber(u.id) || !u.database_path) return null;
  return [to(2, ["database", String(u.database_path)]), to(2, ["units", u.id]), to(2, ["play", "id", u.id])];
}

// ── Words ───────────────────────────────────────────────────────────────── //

/** A Creative Commons license URL (Freesound's) as its short name: CC0, CC BY 4.0, CC BY-NC 3.0 ... */
function licenseName(url) {
  var s = String(url || "");
  if (!s) return "";
  if (/publicdomain\/zero/i.test(s)) return "CC0";
  var m = s.match(/licenses\/([a-z-]+)\/(\d(?:\.\d)?)/i);
  if (m) return "CC " + m[1].toUpperCase() + " " + m[2];
  if (/sampling\+/i.test(s)) return "Sampling+";
  return s.replace(/^https?:\/\//, "");
}

/** A path with the home folder as ~. */
function homeless(path) {
  return String(path || "").replace(/^\/Users\/[^\/]+/, "~").replace(/^[A-Z]:\\Users\\[^\\]+/i, "~");
}

/** Text no wider than width, cut in its middle (paths: both ends say the most). */
function fitMiddle(g, text, width) {
  text = String(text);
  if (width <= 0) return "";
  if (g.text_measure(text)[0] <= width) return text;
  var keep = text.length;
  while (keep > 4) {
    keep -= 1;
    var head = Math.ceil(keep / 2), tail = keep - head;
    var cut = text.slice(0, head) + "…" + text.slice(text.length - tail);
    if (g.text_measure(cut)[0] <= width) return cut;
  }
  return "…";
}

function seconds(ms) {
  ms = Number(ms) || 0;
  return ms >= 1000 ? formatNumber(Math.round(ms / 100) / 10, 0.1) + " s" : Math.round(ms) + " ms";
}

/** The words of a plan's values, for its card's note: "length 4000 ms · room 0.6 ...". */
function valuesText(values) {
  var out = [];
  for (var k in values) {
    if (!values.hasOwnProperty(k)) continue;
    var v = values[k];
    out.push(k + " " + (isNumber(v) ? formatNumber(v, 0) : String(v)));
  }
  return out.join(" · ");
}

// ── What the options are made of ─────────────────────────────────────────── //

/**
 * The files of one option (n) or of all (0), each once: {path, name, folder, origin, database,
 * freesound, roles, layers, units, more_units, options: [option numbers]}.
 */
function filesOf(inUse, n) {
  var out = [], at = {};
  var members = (inUse && inUse.members) || [];
  var last = -1;   // an option rendered again leaves one member: the last one of that option is the sound
  for (var k = 0; k < members.length; k++) if (members[k].option === n) last = k;
  for (var i = 0; i < members.length; i++) {
    var m = members[i];
    if (n && i !== last) continue;
    var files = m.files || [];
    for (var j = 0; j < files.length; j++) {
      var f = files[j], kept = at[f.path];
      if (!kept) {
        kept = at[f.path] = copy(f);
        kept.options = [];
        out.push(kept);
      } else {
        merge(kept.roles, f.roles);
        merge(kept.layers, f.layers);
      }
      if (kept.options.indexOf(m.option) < 0) kept.options.push(m.option);
    }
  }
  return out;
}

function merge(into, more) {
  for (var i = 0; more && i < more.length; i++) if (into.indexOf(more[i]) < 0) into.push(more[i]);
}

/** The options the runner said (their numbers, in order). */
function optionsOf(inUse) {
  var out = [], members = (inUse && inUse.members) || [];
  for (var i = 0; i < members.length; i++) if (out.indexOf(members[i].option) < 0) out.push(members[i].option);
  return out.sort(function (a, b) { return a - b; });
}

/** The layers' levels in one option (n, else the first): {layer: {gain_db, pan, sounds}}. */
function layerLevels(inUse, n) {
  var members = (inUse && inUse.members) || [];
  for (var i = 0; i < members.length; i++) if (!n || members[i].option === n) return members[i].layers || {};
  return {};
}

// ── On the Panel ────────────────────────────────────────────────────────── //

function install(Panel) {
  var P = Panel.prototype;

  /** Whether this panel is a buffer instance's. */
  P.buffer = function () {
    return this.type === "buffer";
  };

  /** The buffer's own state, emptied by clear (the tab and the option chosen stay with the panel). */
  P.clearBuffer = function () {
    this.qualities = [];      // [{name, ends, description, moves, colour, item}]
    this.layersSpec = {};     // the .json's layers
    this.materials = {};      // the .json's material roles
    this.planCards = [];      // the .json's plan cards: {name, description, chain, values}
    this.planChosen = -1;
    this.bufferState = null;        // the runner's buffer_state: what each option is made of, candidates, pins
    this.shownSeq = 0;        // the runner's last batch to hear that the panel took
    this.soloSeq = 0;         // the runner's last layer alone that the panel played
    this.useOnly = {};        // the use only tab's choice: {layer (or role): [paths]}
    this.candRole = "";       // the role the candidates tab shows
    this.asked = {};          // the roles whose candidates were asked and not answered yet
    this.hits = [];           // where the tabs' and the candidates' things are, from the last paint
    this.scrolls = {};
    this.tabContent = 0;
    this.candContent = 0;
    this.candList = null;     // the candidates' list (a window of its own), from the last paint
    this.hoverNote = "";
    this.heardKey = "";       // the sound last played from a button (lit)
    this.playing = null;      // what sounds now, its ▶ a ■: {key, outlet, at, ms} (ms 0: length unknown)
    this.candQualities = {};  // candidate -> its own quality positions (the runner keeps its parameter values)
    this.allValues = null;    // what "all" held when a candidate was chosen: back to it with "all"
    this.againSeq = 0;        // the runner's last candidate rendered alone that the panel played
    this.writeLayers = false; // the write buttons: one file per layer
    this.writeDry = false;    // the write buttons: without fx
    this.allMode = false;     // all_candidates: a change is for every candidate and renders them all (the exception)
    this.soloPending = "";    // the layer asked alone, not heard yet
    this.renderSince = 0;     // when our sound code began what it is at
    this.presetData = {};     // the presets: slot -> {params, qualities}, kept here and saved with the patch
    this.tab = tabId(this.tab);
    if (this.option === undefined) this.option = 0;
  };

  /**
   * The spec's buffer parts (a recipe's .json): its qualities become dials (a position set here
   * kept when the quality is still there), each parameter they move takes their colour.
   */
  P.setBufferSpec = function (spec, positions) {
    this.layersSpec = spec.layers && typeof spec.layers === "object" ? spec.layers : {};
    this.materials = spec.materials && typeof spec.materials === "object" ? spec.materials : {};
    this.planCards = Array.isArray(spec.plan_cards) ? spec.plan_cards.slice() : [];
    if (this.planChosen >= this.planCards.length) this.planChosen = -1;
    this.sharedQualities = spec.qualities && typeof spec.qualities === "object" ? spec.qualities : {};
    this.buildQualities(positions);
    if (spec.useOnly && typeof spec.useOnly === "object") this.useOnly = copy(spec.useOnly);
    var roles = Object.keys(this.materials);
    if (roles.indexOf(this.candRole) < 0) this.candRole = roles[0] || "";
    this.places = null;
  };

  /** The plan the panel makes now (its plan menu), or "". */
  P.currentPlan = function () {
    var it = this.find("plan");
    return it && it.value !== undefined && it.value !== null ? String(it.value) : "";
  };

  /** A plan's own qualities ({name: quality}, from its card), {} when it has none. */
  P.ownQualities = function (plan) {
    for (var i = 0; i < (this.planCards || []).length; i++) {
      var c = this.planCards[i];
      if (c && String(c.name) === String(plan)) return c.qualities && typeof c.qualities === "object" ? c.qualities : {};
    }
    return {};
  };

  /**
   * The quality dials: the shared qualities, then the current plan's own (each plan its own controls).
   * A dial keeps its position while it is there (a plan's own by plan and name); positions: given ones.
   */
  P.buildQualities = function (positions) {
    var old = {}, i;
    this.ownPositions = this.ownPositions || {};
    for (i = 0; i < (this.qualities || []).length; i++) {
      var was = this.qualities[i];
      if (was.plan) this.ownPositions[was.plan + "\u0000" + was.name] = was.item.value;
      else old[was.name] = was.item.value;
    }
    var given = positions || {};
    this.qualities = [];
    var plan = this.currentPlan(), shared = this.sharedQualities || {}, own = this.ownQualities(plan);
    var found = {}, ownName = {}, k;
    for (k in shared) if (shared.hasOwnProperty(k)) found[k] = shared[k];
    for (k in own) if (own.hasOwnProperty(k) && !found.hasOwnProperty(k)) { found[k] = own[k]; ownName[k] = true; }
    var names = Object.keys(found);
    for (i = 0; i < this.items.length; i++) this.items[i].tint = null;
    for (i = 0; i < names.length; i++) {
      var q = found[names[i]] || {}, colour = qualityColour(i);
      var ends = q.ends && q.ends.length === 2 ? q.ends[0] + "  ↔  " + q.ends[1] : "";
      var start = isNumber(q.value) ? clamp(q.value, 0, 1) : 0.5;
      var item = elements.makeElement({ name: names[i], type: "slider", range: [0, 1], value: start,
        description: [ends, q.description || ""].filter(Boolean).join(". ") });
      item.quality = true;
      item.tint = colour;
      item.gradient = qualityGradient(i);
      if (q.ends && q.ends.length === 2) item.ends = [String(q.ends[0]), String(q.ends[1])];
      var key = plan + "\u0000" + names[i];
      var then = ownName[names[i]] ? (given[names[i]] !== undefined ? given[names[i]] : this.ownPositions[key])
        : (given[names[i]] !== undefined ? given[names[i]] : old[names[i]]);
      if (isNumber(then)) item.value = clamp(then, 0, 1);
      var moves = q.moves && typeof q.moves === "object" ? q.moves : {};
      for (var p in moves) {
        if (!moves.hasOwnProperty(p)) continue;
        var param = this.find(p);
        if (param) param.tint = colour;
      }
      this.qualities.push({ name: names[i], ends: q.ends, description: q.description || "", moves: moves,
        colour: colour, item: item, plan: ownName[names[i]] ? plan : "" });
    }
  };

  /**
   * After the plan changed (its menu, a plan card, a preset): the dials rebuilt for it, and its own
   * qualities' parameters set where its dials stand. Their messages for the runner.
   */
  P.planChanged = function () {
    this.buildQualities();
    var out = [];
    for (var i = 0; i < this.qualities.length; i++) if (this.qualities[i].plan) out = out.concat(this.qualityMessages(this.qualities[i]));
    this.places = null;
    if (this.width) this.layout(this.width, this.height);
    return out;
  };

  /** The quality of a slider (its item), or null. */
  P.qualityOf = function (item) {
    for (var i = 0; i < this.qualities.length; i++) if (this.qualities[i].item === item) return this.qualities[i];
    return null;
  };

  /** The quality that moves a parameter, or null. */
  P.qualityMoving = function (name) {
    for (var i = 0; i < this.qualities.length; i++) if (this.qualities[i].moves[name]) return this.qualities[i];
    return null;
  };

  /** A quality's dial moved: the parameters it moves set from their breakpoints; their messages. */
  P.qualityMessages = function (quality) {
    var out = [], pos = quality.item.value;
    for (var p in quality.moves) {
      if (!quality.moves.hasOwnProperty(p)) continue;
      var item = this.find(p);
      if (!item) continue;
      var v = valueAt(quality.moves[p], pos, item);
      if (v === undefined) continue;
      var before = JSON.stringify(item.atoms());
      if (item.accept([v]) && JSON.stringify(item.atoms()) !== before) out.push(this.message(item));
    }
    return out;
  };

  /** The messages a gesture on a row gives: a quality's parameters, or the parameter itself. */
  P.rowMessages = function (row, changed) {
    if (!changed) return [];
    var q = row.item.quality ? this.qualityOf(row.item) : null;
    if (!q && row.item.name === "plan") return [this.message(row.item)].concat(this.planChanged());
    return q ? this.qualityMessages(q) : [this.message(row.item)];
  };

  /** Plan i (from 0): its values set (the plan menu among them); the messages for the runner. */
  P.applyPlan = function (i) {
    var v = this.planCards[i];
    if (!v) return [];
    this.planChosen = i;
    var out = [], values = v.values || {};
    for (var p in values) {
      if (!values.hasOwnProperty(p)) continue;
      var item = this.find(p);
      if (!item) continue;
      item.accept(Array.isArray(values[p]) ? values[p] : [values[p]]);
      out.push(this.message(item));   // every value it names, changed or not: the recipe renders there
    }
    this.buildQualities();   // its own dials, at the values the card set (no messages: the card named them all)
    this.places = null;
    if (this.width) this.layout(this.width, this.height);
    return out;
  };

  /** buffer_state: what the runner says (runner.py's _state_said). True when taken. */
  P.setState = function (data) {
    if (!data || typeof data !== "object") return false;
    var before = this.rendering();
    this.bufferState = data;
    if (!before && this.rendering()) this.renderSince = this.clock();
    if (data.error) this.asked = {};
    var cands = data.candidates || {};
    for (var r in this.asked) if (this.asked.hasOwnProperty(r) && cands[r]) delete this.asked[r];
    this.followRole();
    var options = optionsOf(data);
    if (this.option && options.indexOf(this.option) < 0 && !data.rendering) this.option = 0;
    return true;
  };

  /** How many files the options use (all of them), for the tab's name. */
  P.filesCount = function () {
    return filesOf(this.bufferState, this.option).length;
  };

  /** The tab bar: one button each, as wide as its words need, sharing the width. */
  P.placeTabs = function (p, y, inner, m, v) {
    var need = [], total = 0, gap = v(3), i;
    for (i = 0; i < TABS.length; i++) {
      need.push(v(this.tabText(TABS[i]).length * 5.6 + 14));
      total += need[i];
    }
    // on two rows when one does not hold them
    var lines = total + gap * (TABS.length - 1) <= inner ? [[0, TABS.length]]
      : [[0, Math.ceil(TABS.length / 2)], [Math.ceil(TABS.length / 2), TABS.length]];
    var h = this.k.button + v(2);
    p.tabs = [];
    for (var l = 0; l < lines.length; l++) {
      var a = lines[l][0], b = lines[l][1], want = 0;
      for (i = a; i < b; i++) want += need[i];
      var grow = (inner - gap * (b - a - 1)) / want, x = m.pad;
      for (i = a; i < b; i++) {
        var w = need[i] * grow;
        p.tabs.push({ x: x, y: y, w: w, h: h, tab: TABS[i].id, index: i });
        x += w + gap;
      }
      y += h + (l < lines.length - 1 ? gap : 0);
    }
    return y;
  };

  P.tabText = function (t) {
    if (t.id === "layers") {
      var n = Object.keys(this.layersSpec || {}).length;
      return n ? t.text + " " + n : t.text;
    }
    if (t.id === "materials") {
      var f = this.bufferState ? this.filesCount() : 0;
      return f ? t.text + " " + f : t.text;
    }
    if (t.id === "plans") return this.planCards && this.planCards.length ? t.text + " " + this.planCards.length : t.text;
    if (t.id === "use") {
      var c = this.chosenCount();
      return c ? t.text + " " + c : t.text;
    }
    return t.text;
  };

  P.paintTabs = function (g, p) {
    var C = this.chrome || 1;
    for (var i = 0; i < p.tabs.length; i++) {
      var r = p.tabs[i], on = this.tab === r.tab;
      rounded(g, r.x, r.y, r.w, r.h, 4 * C, on ? THEME.card : (this.hot(r) ? THEME.buttonHover : THEME.header));
      if (on) box(g, r.x + 4 * C, r.y + r.h - 2 * C, r.w - 8 * C, 2 * C, THEME.fill);
      label(g, this.tabText(TABS[r.index]), r, "center", on ? THEME.text : THEME.dim, 10 * C, on ? THEME.bold : THEME.font);
    }
  };

  /** The tab chosen (a click on the tab bar). True when it changes. */
  P.chooseTab = function (tab) {
    tab = tabId(tab);
    if (tab === this.tab) return false;
    this.tab = tab;
    this.hits = [];
    this.places = null;
    return true;
  };

  /** Whether the tab chosen is one of the dial tabs (qualities, mixer, params): the panel places their rows. */
  P.isDialTab = function () {
    return DIAL_TABS[this.tab] === true;
  };

  /** What our sound code is at (not the model): {text, at} or null. A batch says rendering option k of n;
   * the runner's stage says the rest (a layer alone, writing, searching candidates). */
  P.rendering = function () {
    var u = this.bufferState;
    if (!u) return null;
    var text = "";
    if (u.stage) text = u.stage + (u.detail ? " · " + u.detail : "");
    else if (u.rendering) text = "rendering " + (u.options > 1 ? "option " + Math.min((u.done || 0) + 1, u.options) + " of " + u.options : "the sound");
    return text ? { text: "SOUND · " + text, at: this.clock() - (this.renderSince || this.clock()) } : null;
  };

  /** Whether the drawing moves by itself (a button lit, the sound being rendered): the v8ui redraws. */
  P.animating = function () {
    var p = this.buffer() && this.sounding();   // a ■ turns back into ▶ when its sound is over
    return this.pressWait() > 0 || Boolean(p && p.ms) || (this.buffer() && Boolean(this.rendering()));
  };

  /** The wheel over a scrolling part (the candidates' list, the tab, a long parameter list): scrolled. */
  P.wheel = function (x, y, dy) {
    var p = this.places;
    if (!p) return false;
    var key, h, content, relayout = false;
    if (this.buffer() && this.candList && inside(this.candList, x, y)) {
      key = "cand";
      h = this.candList.h;
      content = this.candContent;
    } else if (p.view && inside(p.view, x, y)) {
      key = this.buffer() ? this.tab : "params";
      h = p.view.h;
      content = this.tabContent;
      relayout = !this.buffer() || this.isDialTab();
    } else return false;
    var most = Math.max(0, content - h), before = this.scrolls[key] || 0;
    var next = clamp(before - dy * 40 * (this.chrome || 1), 0, most);
    this.scrolls[key] = next;
    if (next !== before && relayout && this.width) this.layout(this.width, this.height);
    return next !== before;
  };

  /** A thin bar on the right of a scrolling window, where it is in what it holds. */
  P.paintScrollbar = function (g, view, content, scroll) {
    var most = Math.max(0, content - view.h);
    if (most <= 0) return;
    var C = this.chrome || 1, bh = Math.max(16 * C, view.h * view.h / content);
    var by = view.y + (view.h - bh) * (scroll / most);
    rounded(g, view.x + view.w - 3 * C, by, 2 * C, bh, C, THEME.line);
  };

  /** A click inside the candidates block (zone "cand") or a tab (zone "tab"): what was hit in the last
   * paint. The button hit is lit (press); a sound heard stays marked. */
  P.tabClick = function (x, y, mods, zone) {
    mods = mods || {};
    for (var i = this.hits.length - 1; i >= 0; i--) {
      var h = this.hits[i];
      if ((zone && h.zone !== zone) || !inside(h, x, y)) continue;
      if (h.kind === "layer" || h.kind === "none") return [];   // the card behind a ▶, a button that cannot act: nothing
      if (h.kind === "toggle") {
        this[h.key] = !this[h.key];
        return [];
      }
      this.press(h);
      var button = h.kind === "option" ? (h.play ? "option " + h.option : "")
        : h.kind === "play" ? soundKey(h.path, h.start, h.end) : h.kind === "solo" ? "solo " + h.layer : "";
      if (button && this.isPlaying(button)) return this.stopPlaying();   // its ■
      if (h.kind === "option") {
        // the all-candidates button is a mode, the exception: on, it goes back to the first candidate
        if (!h.option && this.option === 0 && this.allMode) h = { option: optionsOf(this.bufferState)[0] || 0 };
        this.allMode = !h.option && optionsOf(this.bufferState).length > 0;
        var chosen = this.chooseOption(h.option);
        // only its ▶ plays it: choosing one syncs the dials to it and nothing more
        return chosen.concat(h.option && h.play ? this.hearOption(h.option) : []);
      }
      if (h.kind === "plan") return this.applyPlan(h.index);
      if (h.kind === "send") return h.messages.slice();
      if (h.kind === "play") return this.hearFile(h.path, h.start, h.end, mods.alt, h.unit);
      if (h.kind === "file") {
        var u = (h.file.units || [])[0];
        return this.hearFile(h.file.path, u && u.start_ms, u && u.end_ms, mods.alt, u);
      }
      if (h.kind === "solo") {
        this.soloPending = h.layer;
        this.heardKey = "solo " + h.layer;
        return [this.soloMessage(h.layer)];
      }
      if (h.kind === "pick") return this.pick(h.column, h.path);
      if (h.kind === "column") return this.clearColumn(h.column);
      if (h.kind === "role") {
        this.candRole = h.role;
        this.scrolls.cand = 0;
        return this.candidatesOf(h.role) || this.asked[h.role] ? [] : this.askCandidates(h.role);
      }
      if (h.kind === "unit") {
        // a click hears it; cmd or shift: the units inside it (a level down)
        if (mods.cmd || mods.shift) return this.askCandidates(h.role, h.unit.unit);
        return this.hearFile(h.unit.path, h.unit.start_ms, h.unit.end_ms, false, h.unit);
      }
      if (h.kind === "pin") return this.pinMessages(h.role, h.unit.unit);
      if (h.kind === "ask") return this.askCandidates(h.role);
      if (h.kind === "clear") return this.clearUseOnly();
      if (h.kind === "search") {
        var self = this, out = [];
        h.roles.forEach(function (role) { out = out.concat(self.askCandidates(role, null, true)); });
        return out;
      }
      return [];
    }
    return [];
  };

  /** A sound played: marked as the last heard, its ▶ a ■ for ms (0 or none: until stopped or another
   * plays). One sounds at a time: the other player is stopped first. Returns the messages. */
  P.hear = function (messages, key, ms) {
    if (!messages || !messages.length) return messages;
    var player = messages[0].outlet, before = this.sounding();
    var out = before && before.outlet !== player ? [stopMessage(before.outlet)].concat(messages) : messages;
    this.heardKey = String(key);
    this.playing = { key: this.heardKey, outlet: player, at: this.clock(), ms: ms > 0 ? ms : 0 };
    return out;
  };

  /** A file's part heard (whole: all of it), the ■ on the part's button. */
  P.hearFile = function (path, start, end, whole, unit) {
    var part = !whole && isNumber(start) && isNumber(end) && end > start;
    var render = part && !whole ? playUnit(unit) : null;   // a unit: through render~ (it can be a layer)
    var messages = render || (part ? playFile(path, start, end) : playFile(path));
    return this.hear(messages, soundKey(path, start, end), part ? end - start : this.lengthOfFile(path));
  };

  /** What sounds now, or null (none, or its length is over). */
  P.sounding = function () {
    var p = this.playing;
    if (p && p.ms && this.clock() - p.at >= p.ms) this.playing = null;
    return this.playing;
  };

  P.isPlaying = function (key) {
    var p = this.sounding();
    return Boolean(p) && p.key === key;
  };

  /** ■: the player of what sounds gets 0. */
  P.stopPlaying = function () {
    var p = this.sounding();
    this.playing = null;
    return p ? [stopMessage(p.outlet)] : [];
  };

  /** The length in ms of a buffer~ / of a sound file, 0 when unknown. The v8ui sets its own. */
  P.lengthOfBuffer = function () { return 0; };
  P.lengthOfFile = function () { return 0; };

  // ── Presets (kept here: params and quality positions, saved with the patch) ─────────── //

  /** A preset slot clicked: click recalls, shift-click saves, option-click removes (as the preset object). */
  P.bufferPreset = function (n, mods) {
    var held = this.presets.stored[n] === true, out = [], i;
    if (mods.shift) {
      var params = {}, qualities = {};
      for (i = 0; i < this.items.length; i++) params[this.items[i].name] = copy(this.items[i].atoms());
      for (i = 0; i < this.qualities.length; i++) qualities[this.qualities[i].name] = this.qualities[i].item.value;
      this.presetData[n] = { params: params, qualities: qualities };
      this.presets.stored[n] = true;
      this.presets.current = n;
      return [];
    }
    if (mods.alt) {
      if (held) {
        delete this.presetData[n];
        delete this.presets.stored[n];
        if (this.presets.current === n) this.presets.current = 0;
      }
      return [];
    }
    if (!held || !this.presetData[n]) return [];
    var data = this.presetData[n];
    for (var name in data.params) {
      if (!data.params.hasOwnProperty(name)) continue;
      var item = this.find(name);
      if (!item) continue;
      item.accept(copy(data.params[name]));
      out.push(this.message(item));   // every value it kept: the recipe renders there
    }
    this.buildQualities(data.qualities || {});   // the preset's plan may have qualities of its own
    this.presets.current = n;
    this.planChosen = -1;
    if (this.width) this.layout(this.width, this.height);
    return out;
  };

  // ── One candidate: what changes is for it alone ───────────────────────── //

  /** Where a quality sits for these values: the position (0..1) whose breakpoints come nearest to them. */
  P.fitQuality = function (quality, values) {
    var best = null, bestErr = Infinity, names = Object.keys(quality.moves);
    if (!names.length) return null;
    for (var step = 0; step <= 100; step++) {
      var pos = step / 100, err = 0, used = 0;
      for (var i = 0; i < names.length; i++) {
        var item = this.find(names[i]), want = values[names[i]];
        if (!item || want === undefined) continue;
        var v = valueAt(quality.moves[names[i]], pos, item);
        if (v === undefined) continue;
        used++;
        if (isNumber(v) && isNumber(want)) {
          var span = item.range ? Math.abs(item.range[1] - item.range[0]) || 1 : 1;
          err += Math.pow((v - want) / span, 2);
        } else if (String(v) !== String(want)) err += 1;
      }
      if (used && err < bestErr - 1e-12) {
        bestErr = err;
        best = pos;
      }
    }
    return best;
  };

  /** The values the runner holds for candidate n (its member in buffer_state), {name: value}, or null. */
  P.valuesOf = function (n) {
    var members = (this.bufferState && this.bufferState.members) || [];
    for (var i = 0; i < members.length; i++) if (members[i].option === n) return members[i].values || null;
    return null;
  };

  /**
   * Candidate n chosen (0: all). The runner is told (panel candidate n): from then a parameter or a quality
   * moved is for that candidate alone, and only it is rendered again. Here the dials show its own values
   * (the runner's, from buffer_state) and its own quality positions; "all" brings back what the dials held before.
   * Nothing is sent for the values shown: they are what the runner has. Returns the messages.
   */
  P.chooseOption = function (n) {
    n = n || 0;
    if (n === this.option) return [];
    var i, q, item;
    if (this.option > 0) {   // leaving a candidate: its quality positions stay with it
      var kept = {};
      for (i = 0; i < this.qualities.length; i++) kept[this.qualities[i].name] = this.qualities[i].item.value;
      this.candQualities[this.option] = kept;
    } else if (n > 0) {      // leaving "all": what its dials hold
      var held = { params: {}, qualities: {} };
      for (i = 0; i < this.items.length; i++) held.params[this.items[i].name] = copy(this.items[i].atoms());
      for (i = 0; i < this.qualities.length; i++) held.qualities[this.qualities[i].name] = this.qualities[i].item.value;
      this.allValues = held;
    }
    this.option = n;
    this.presets.current = 0;   // the dials are no longer a preset's
    this.showCandidate();
    return [["panel", "candidate", n || "all"]];
  };

  /**
   * Every part of the panel set for the candidate chosen (0: "all", what the dials held before): the
   * values, its plan, that plan's quality dials where they stand for it, the plan card, the material
   * role, and the tabs from their top. Nothing is sent.
   */
  P.showCandidate = function () {
    var n = this.option, values = null, own = null, q, name;
    if (n > 0) {
      own = this.valuesOf(n);
      if (own) {
        values = {};
        for (name in own) if (own.hasOwnProperty(name)) values[name] = Array.isArray(own[name]) ? own[name] : [own[name]];
      }
    } else if (this.allValues) values = this.allValues.params;
    for (name in (values || {})) {
      if (!values.hasOwnProperty(name)) continue;
      var item = this.find(name);
      if (item) item.accept(copy(values[name]));
    }
    this.buildQualities();   // the dials of the plan these values make
    var positions = n > 0 ? this.candQualities[n] : this.allValues && this.allValues.qualities;
    for (q = 0; q < this.qualities.length; q++) {
      var quality = this.qualities[q], at = positions ? positions[quality.name] : undefined;
      if (!isNumber(at) && own) at = this.fitQuality(quality, own);   // never moved here: where its values put it
      if (isNumber(at)) quality.item.value = clamp(at, 0, 1);
    }
    this.followRole();
    this.scrolls = { cand: this.scrolls.cand || 0 };
    this.revealPlan = true;
    this.hits = [];
    this.places = null;
    if (this.width) this.layout(this.width, this.height);
  };

  /** The material roles shown: with a candidate chosen, those of its plan and those every plan reads. */
  P.materialRoles = function () {
    var plan = this.option > 0 ? this.currentPlan() : "", materials = this.materials || {};
    return Object.keys(materials).filter(function (role) {
      var only = materials[role] && materials[role].plan;
      return !plan || !only || String(only) === plan;
    });
  };

  /** The material tab's role kept to the candidate's: the same part in its plan, else the first. */
  P.followRole = function () {
    var roles = this.materialRoles(), materials = this.materials || {};
    if (roles.indexOf(this.candRole) >= 0) return;
    var was = materials[this.candRole] || {}, part = was["of"] || this.candRole;
    var same = roles.filter(function (r) { return (materials[r]["of"] || r) === part; });
    this.candRole = same[0] || roles[0] || "";
  };

  /** After a buffer_state, the messages it calls for: a new batch's first option chosen and played
   * (not after the run on a patch's load, nor chosen in the all-candidates mode); the first candidate
   * chosen when none is; the candidate rendered again alone, and the layer asked alone, played. */
  P.stateMessages = function () {
    var s = this.bufferState || {}, out = [], firstOne = optionsOf(s)[0];
    var shown = s.shown;
    if (shown && shown.seq && shown.seq !== this.shownSeq) {
      this.shownSeq = shown.seq;
      if (!this.allMode) {
        out = this.chooseOption(shown.option);
        this.candQualities = {};   // new renders: positions of the batch before say nothing of them
        this.showCandidate();      // even when that number was the one chosen: its values are new
      }
      if (shown.play) out = out.concat(this.hearOption(shown.option));
    } else if (this.option === 0 && !this.allMode && firstOne) {
      out = this.chooseOption(firstOne);
    }
    var again = s.again;
    if (again && again.seq !== this.againSeq) {
      this.againSeq = again.seq;
      if (again.option === this.option) out = out.concat(this.hearOption(again.option));
    }
    var solo = s.solo;
    if (solo && solo.seq && solo.seq !== this.soloSeq) {
      this.soloSeq = solo.seq;
      out = out.concat(this.hearSolo(solo));
    }
    if (this.soloPending && s.stage !== "layer alone") this.soloPending = "";
    return out;
  };

  // ── Playing ───────────────────────────────────────────────────────────── //

  /** The target the options are in. */
  P.target = function () {
    return (this.bufferState && this.bufferState.target) || "";
  };

  /** The member (of the target) option n is in. */
  P.memberOf = function (n) {
    var members = (this.bufferState && this.bufferState.members) || [];
    for (var i = 0; i < members.length; i++) if (members[i].option === n && members[i].member) return members[i].member;
    return n;
  };

  /** A member of the target played: set <target>.<member>, then 1 (outlet 1). */
  P.playMember = function (member) {
    var target = this.target();
    if (!target || target === "none" || !member) return [];
    return [to(1, ["set", target + "." + member]), to(1, [1])];
  };

  P.playOption = function (n) {
    return this.playMember(this.memberOf(n));
  };

  /** A member of the target heard, as option n's. */
  P.hearMember = function (member, n) {
    var messages = this.playMember(member);
    return messages.length ? this.hear(messages, "option " + n, this.lengthOfBuffer(this.target() + "." + member)) : messages;
  };

  P.hearOption = function (n) {
    return this.hearMember(this.memberOf(n), n);
  };

  /** A layer of the option chosen, alone, as it is processed (the runner renders it into the
   * bachmcp.pshmbuffer~ <instance>.solo: panel solo). */
  P.soloMessage = function (layer) {
    var m = ["panel", "solo", layer];
    if (this.option) m.push(this.memberOf(this.option));
    return m;
  };

  /** The layer rendered alone ({layer, target, ms}): set <instance>.solo.1, 1 (outlet 1). */
  P.hearSolo = function (solo) {
    this.soloPending = "";
    return this.hear([to(1, ["set", solo.target + ".1"]), to(1, [1])], "solo " + solo.layer, solo.ms || 0);
  };

  // ── Candidates and pins ───────────────────────────────────────────────── //

  /** The candidates the runner found for a role ({show, units, parent}), or null. */
  P.candidatesOf = function (role) {
    var c = this.bufferState && this.bufferState.candidates;
    return (c && c[role]) || null;
  };

  /** Ask the runner for a role's candidates (free: as if no use only were set, for the use only tab). */
  P.askCandidates = function (role, unit, free) {
    this.asked[role] = true;
    var m = ["panel", "candidates", role];
    if (unit !== undefined && unit !== null) m.push(unit);
    if (free) m.push("free");
    return [m];
  };

  P.pinsOf = function (role) {
    var p = this.bufferState && this.bufferState.pins;
    return (p && p[role]) || [];
  };

  /** A unit pinned or unpinned for its role (the other pins of the role stay). */
  P.pinMessages = function (role, unit) {
    var pins = this.pinsOf(role).map(String), u = String(unit), at = pins.indexOf(u);
    if (at >= 0) pins.splice(at, 1);
    else pins.push(u);
    return pins.length ? [["panel", "pin", role].concat(pins)] : [["panel", "unpin", role]];
  };

  // ── Use only: which sound goes in which layer ─────────────────────────── //

  /** The columns: one a layer, with the roles that feed it; a role that feeds none is its own. */
  P.useColumns = function () {
    var out = [], at = {}, roles = this.materialRoles();
    var layers = Object.keys(this.layersSpec || {});
    for (var l = 0; l < layers.length; l++) {
      at[layers[l]] = { key: layers[l], layer: true, roles: [] };
    }
    for (var i = 0; i < roles.length; i++) {
      var m = this.materials[roles[i]] || {}, key = m.layer ? String(m.layer) : roles[i];
      if (!at[key]) at[key] = { key: key, layer: Boolean(m.layer), roles: [] };
      at[key].roles.push(roles[i]);
    }
    for (var k in at) if (at.hasOwnProperty(k) && at[k].roles.length) out.push(at[k]);
    return out;
  };

  /** The sounds a column offers: the files in use there, the candidates found (free), what is chosen
   * (first). */
  P.columnSounds = function (col) {
    var out = [], seen = {}, self = this;
    function add(s) {
      if (!s.path || seen[s.path]) return;
      seen[s.path] = true;
      out.push(s);
    }
    var chosen = this.useOnly[col.key] || [];
    filesOf(this.bufferState, this.option).forEach(function (f) {
      var feeds = (f.layers || []).indexOf(col.key) >= 0 ||
        (f.roles || []).some(function (r) { return col.roles.indexOf(r) >= 0; });
      if (!feeds) return;
      var u = (f.units || [])[0] || {};
      add({ path: f.path, name: f.name, from: "in use", origin: f.origin, start_ms: u.start_ms, end_ms: u.end_ms, unit: u });
    });
    col.roles.forEach(function (role) {
      var c = self.candidatesOf(role);
      ((c && c.units) || []).forEach(function (u) {
        add({ path: u.path, name: u.name || String(u.path).split(/[\\/]/).pop(), from: role, level: u.level,
          start_ms: u.start_ms, end_ms: u.end_ms, similarity: u.similarity, unit: u });
      });
    });
    chosen.forEach(function (path) {
      add({ path: path, name: String(path).split(/[\\/]/).pop(), from: "chosen" });
    });
    // the ones chosen first, each as it was found (its part, where it is from)
    var first = out.filter(function (x) { return chosen.indexOf(x.path) >= 0; });
    return first.concat(out.filter(function (x) { return chosen.indexOf(x.path) < 0; }));
  };

  /** A sound chosen or let go for a column: use_only layer <key> <paths...> (none: the column is free). */
  P.pick = function (key, path) {
    var now = (this.useOnly[key] || []).slice(), at = now.indexOf(path);
    if (at >= 0) now.splice(at, 1);
    else now.push(path);
    if (now.length) this.useOnly[key] = now;
    else delete this.useOnly[key];
    return [now.length ? ["use_only", "layer", key].concat(now) : ["use_only", "layer", key, "none"]];
  };

  P.clearColumn = function (key) {
    if (!this.useOnly[key]) return [];
    delete this.useOnly[key];
    return [["use_only", "layer", key, "none"]];
  };

  /** The clear button: every column free again (the instance's own use_only stays). */
  P.clearUseOnly = function () {
    this.useOnly = {};
    return [["use_only", "layer", "none"]];
  };

  P.chosenCount = function () {
    var n = 0;
    for (var k in this.useOnly) if (this.useOnly.hasOwnProperty(k)) n += this.useOnly[k].length;
    return n;
  };

  /** What the pointer rests on in a tab or in the candidates: a file's whole path, said in the status line. */
  P.tabHover = function (x, y) {
    var note = "", p = this.places || {}, zone = p.cand && inside(p.cand, x, y) ? "cand" :
      (p.tabArea && !this.isDialTab() && inside(p.tabArea, x, y) ? "tab" : "");
    for (var i = this.hits.length - 1; zone && i >= 0; i--) {
      if (this.hits[i].zone === zone && inside(this.hits[i], x, y) && this.hits[i].note) {
        note = this.hits[i].note;
        break;
      }
    }
    var changed = note !== this.hoverNote;
    this.hoverNote = note;
    return changed;
  };

  /** The tab chosen, drawn in the area under the tab bar (clipped to it: it scrolls). */
  P.paintTab = function (g, area) {
    var first = this.hits.length;
    var scroll = this.scrolls[this.tab] || 0;
    var y0 = area.y - scroll, end;
    var clipped = clipTo(g, area);
    if (this.tab === "layers") end = this.paintLayers(g, area, y0);
    else if (this.tab === "materials") end = this.paintFiles(g, area, y0);
    else if (this.tab === "use") end = this.paintUseOnly(g, area, y0);
    else if (this.tab === "material") end = this.paintMaterial(g, area, y0);
    else end = this.paintPlans(g, area, y0);
    if (clipped) unclip(g);
    this.tabContent = end - y0;
    var most = Math.max(0, this.tabContent - area.h);
    if (scroll > most) this.scrolls[this.tab] = most;
    this.paintScrollbar(g, area, this.tabContent, Math.min(scroll, most));
    for (var i = first; i < this.hits.length; i++) this.hits[i].zone = "tab";
  };

  /** A line of text inside the area (skipped when outside it: the list scrolls). */
  function line(g, area, text, x, y, w, h, c, size, font, align) {
    if (y + h < area.y || y > area.y + area.h) return;
    label(g, text, { x: x, y: y, w: w, h: h }, align || "left", c, size, font);
  }

  /** ▶ in a small button. */
  function triangle(g, r, c, C) {
    var cx = r.x + r.w / 2 + C, cy = r.y + r.h / 2, s = Math.min(r.w, r.h) * 0.28;
    color(g, c);
    g.move_to(cx - s, cy - s);
    g.line_to(cx + s, cy);
    g.line_to(cx - s, cy + s);
    g.close_path();
    g.fill();
  }

  /** The mark of a play button: ▶, or ■ in the fill colour while its sound plays. */
  function playMark(g, r, playing, c, C) {
    if (!playing) return triangle(g, r, c, C);
    var s = Math.min(r.w, r.h) * 0.48;
    box(g, r.x + (r.w - s) / 2, r.y + (r.h - s) / 2, s, s, THEME.fill);
  }

  function visible(area, y, h) {
    return y + h >= area.y && y <= area.y + area.h;
  }

  P.paintFiles = function (g, area, y) {
    var C = this.chrome || 1, self = this;
    if (!this.bufferState || !(this.bufferState.members || []).length) {
      line(g, area, this.bufferState && this.bufferState.rendering ? "rendering ..." : "Nothing rendered yet: no materials in use.",
        area.x, y, area.w, 18 * C, THEME.dim, 10.5 * C);
      return y + 18 * C;
    }
    var files = filesOf(this.bufferState, this.option);
    var from = {}, kinds = [];
    files.forEach(function (f) {
      var k = f.origin === "freesound" ? "Freesound" : f.origin === "database" ? (f.database || "database") : "folders";
      if (!from[k]) {
        from[k] = 0;
        kinds.push(k);
      }
      from[k] += 1;
    });
    var summary = files.length + " file" + (files.length === 1 ? "" : "s") + (kinds.length ? " · " +
      kinds.map(function (k) { return k + " " + from[k]; }).join(", ") : "");
    line(g, area, summary, area.x, y, area.w - 6 * C, 16 * C, THEME.text, 10.5 * C, THEME.bold);
    y += 18 * C;
    var lh = 14 * C, w = area.w - 8 * C;
    files.forEach(function (f, i) {
      var h = 3 * lh + 10 * C;
      var r = { x: area.x, y: y, w: area.w - 6 * C, h: h };
      if (visible(area, y, h)) {
        rounded(g, r.x, r.y, r.w, r.h, 4 * C, self.hot(r) ? THEME.cardHover : THEME.card);
        // where it comes from: the badge, coloured by origin
        var badge = f.origin === "freesound" ? "FREESOUND" : f.origin === "database" ? String(f.database || "database").toUpperCase() : "FILE";
        var bc = f.origin === "freesound" ? [0.36, 0.78, 0.72, 1] : f.origin === "database" ? [0.55, 0.66, 0.95, 1] : THEME.dim;
        g.select_font_face(THEME.bold);
        g.set_font_size(8.5 * C);
        var bw = Math.min(r.w * 0.4, g.text_measure(badge)[0] + 10 * C);
        var br = { x: r.x + r.w - bw - 5 * C, y: y + 5 * C, w: bw, h: lh - 2 * C };
        rounded(g, br.x, br.y, br.w, br.h, 3 * C, alpha(bc, 0.18));
        label(g, badge, br, "center", bc, 8.5 * C, THEME.bold);
        label(g, f.name, { x: r.x + 6 * C, y: y + 4 * C, w: br.x - r.x - 10 * C, h: lh }, "left", THEME.text, 10.5 * C, THEME.bold);
        // line 2: where it is from
        var where;
        if (f.origin === "freesound") {
          var fs = f.freesound || {};
          where = [fs.username ? "by " + fs.username : "", licenseName(fs.license), fs.id ? "freesound #" + fs.id : "",
            fs.original ? "original" : "preview"].filter(Boolean).join(" · ");
        } else where = homeless(f.folder);
        g.select_font_face(THEME.font);
        g.set_font_size(9.5 * C);
        label(g, fitMiddle(g, where, w - 6 * C), { x: r.x + 6 * C, y: y + 4 * C + lh, w: w - 6 * C, h: lh }, "left", THEME.dim, 9.5 * C);
        // line 3: what it does in the sound
        var feeds = (f.roles || []).join(", ") + ((f.layers || []).length ? " → " + f.layers.join(", ") : "");
        var units = f.units || [], part = "";
        if (units.length === 1) part = units[0].level + " " + seconds(units[0].start_ms) + "–" + seconds(units[0].end_ms);
        else if (units.length > 1) part = (units.length + (f.more_units || 0)) + " parts";
        var used = self.option ? "" : "option" + (f.options.length > 1 ? "s " : " ") + f.options.join(" ");
        var third = [feeds, part, used].filter(Boolean).join(" · ");
        var lc = (f.layers || []).length ? self.layerTint(f.layers[0]) : THEME.faint;
        dot(g, r.x + 9 * C, y + 4 * C + 2.5 * lh, 2.5 * C, lc);
        label(g, third, { x: r.x + 16 * C, y: y + 4 * C + 2 * lh, w: w - 16 * C, h: lh }, "left", THEME.faint, 9.5 * C);
        self.hits.push({ kind: "file", file: f, x: r.x, y: r.y, w: r.w, h: r.h,
          note: (f.origin === "freesound" && f.freesound && f.freesound.url ? f.freesound.url + "  ·  " + f.path : f.path) });
      }
      y += h + 4 * C;
    });
    return y;
  };

  /** The colour of a layer (by its place among the recipe's layers). */
  P.layerTint = function (name) {
    var names = Object.keys(this.layersSpec || {});
    var i = names.indexOf(name);
    return layerColour(i < 0 ? names.length : i);
  };

  P.paintLayers = function (g, area, y) {
    var C = this.chrome || 1, self = this;
    var names = Object.keys(this.layersSpec || {});
    var levels = layerLevels(this.bufferState, this.option);
    for (var extra in levels) if (levels.hasOwnProperty(extra) && names.indexOf(extra) < 0) names.push(extra);
    if (!names.length) {
      line(g, area, "This recipe names no layers.", area.x, y, area.w, 18 * C, THEME.dim, 10.5 * C);
      return y + 18 * C;
    }
    var files = filesOf(this.bufferState, this.option);
    var lh = 14 * C, w = area.w - 6 * C;
    var fed = null;
    names.forEach(function (name) {
      var spec = self.layersSpec[name] || {}, level = levels[name];
      var feeding = files.filter(function (f) { return (f.layers || []).indexOf(name) >= 0; });
      var roles = [];
      self.materialRoles().forEach(function (role) {
        if (self.materials[role] && self.materials[role].layer === name) roles.push(role);
      });
      var rows = 1 + (spec.text ? 1 : 0) + (spec.description ? 1 : 0) + 1;
      var h = rows * lh + 10 * C;
      var r = { x: area.x, y: y, w: w, h: h };
      if (visible(area, y, h)) {
        var tint = self.layerTint(name);
        rounded(g, r.x, r.y, r.w, r.h, 4 * C, THEME.card);
        if (name === fed) outline(g, r.x, r.y, r.w, r.h, 4 * C, alpha(tint, 0.6));
        box(g, r.x, r.y + 3 * C, 3 * C, r.h - 6 * C, tint);
        var yy = y + 4 * C;
        var said = level ? [isNumber(level.gain_db) ? (level.gain_db > 0 ? "+" : "") + formatNumber(level.gain_db, 0.1) + " dB" : "",
          isNumber(level.sounds) ? level.sounds + " sound" + (level.sounds === 1 ? "" : "s") : "",
          isNumber(level.files) && level.files !== level.sounds ? level.files + " file" + (level.files === 1 ? "" : "s") : ""].filter(Boolean).join(" · ") : "not in this option";
        label(g, said, { x: r.x + r.w * 0.55, y: yy, w: r.w * 0.45 - 6 * C, h: lh }, "right", level ? THEME.dim : THEME.faint, 9 * C);
        // ▶: this layer alone (the runner renders it into a file, which plays)
        var sb = { x: r.x + 6 * C, y: yy, w: 22 * C, h: lh };
        var asked = self.soloPending === name, heard = self.heardKey === "solo " + name;
        rounded(g, sb.x, sb.y, sb.w, sb.h, 3 * C, asked ? THEME.fill : (self.hot(sb) ? THEME.buttonHover : THEME.button));
        if (asked) label(g, "…", sb, "center", THEME.bg, 11 * C, THEME.bold);
        else playMark(g, sb, self.isPlaying("solo " + name), heard ? THEME.fill : tint, C);
        label(g, asked ? name + " · rendering alone" : name, { x: r.x + 33 * C, y: yy, w: r.w * 0.55 - 33 * C, h: lh }, "left", tint, 10.5 * C, THEME.bold);
        yy += lh;
        if (spec.text) {
          label(g, spec.text, { x: r.x + 9 * C, y: yy, w: r.w - 15 * C, h: lh }, "left", THEME.text, 9.5 * C);
          yy += lh;
        }
        if (spec.description) {
          label(g, spec.description, { x: r.x + 9 * C, y: yy, w: r.w - 15 * C, h: lh }, "left", THEME.dim, 9.5 * C);
          yy += lh;
        }
        var made = feeding.length ? feeding.map(function (f) { return f.name; }).join(", ")
          : roles.length ? "from " + roles.join(", ") + " (not rendered yet)" : "made in the code, from no file";
        label(g, (roles.length && feeding.length ? roles.join(", ") + ": " : "") + made,
          { x: r.x + 9 * C, y: yy, w: r.w - 15 * C, h: lh }, "left", THEME.faint, 9.5 * C);
        self.hits.push({ kind: "layer", x: r.x, y: r.y, w: r.w, h: r.h,
          note: feeding.map(function (f) { return f.path; }).join("  ·  ") });
        self.hits.push({ kind: "solo", layer: name, x: sb.x, y: sb.y, w: sb.w, h: sb.h,
          note: "hear " + name + " alone" + (self.option ? " (option " + self.option + ")" : "") });
      }
      y += h + 4 * C;
    });
    return y;
  };

  /** A small button: its rectangle drawn, its hit kept. */
  P.tabButton = function (g, area, r, text, hit, on) {
    var C = this.chrome || 1;
    if (!visible(area, r.y, r.h)) return;
    rounded(g, r.x, r.y, r.w, r.h, 3 * C, on ? THEME.fill : (this.hot(r) ? THEME.buttonHover : THEME.button));
    label(g, text, r, "center", on ? THEME.bg : THEME.text, 9 * C);
    hit.x = r.x;
    hit.y = r.y;
    hit.w = r.w;
    hit.h = r.h;
    this.hits.push(hit);
  };

  /** A row of a sound: its name, where it is from, ▶; chosen ones in the column's colour. */
  P.paintSound = function (g, area, r, s, tint, chosen, hit) {
    var C = this.chrome || 1;
    if (!visible(area, r.y, r.h)) return;
    rounded(g, r.x, r.y, r.w, r.h, 3 * C, chosen ? alpha(tint, 0.22) : (this.hot(r) ? THEME.cardHover : THEME.card));
    if (chosen) outline(g, r.x, r.y, r.w, r.h, 3 * C, alpha(tint, 0.8));
    var pb = { x: r.x + r.w - 17 * C, y: r.y + (r.h - 14 * C) / 2, w: 14 * C, h: 14 * C };
    var lh = r.h / 2;
    g.select_font_face(chosen ? THEME.bold : THEME.font);
    g.set_font_size(9.5 * C);
    label(g, fitMiddle(g, s.name, pb.x - r.x - 8 * C), { x: r.x + 5 * C, y: r.y + 1 * C, w: pb.x - r.x - 8 * C, h: lh },
      "left", chosen ? THEME.text : THEME.dim, 9.5 * C, chosen ? THEME.bold : THEME.font);
    var where = [s.from === "chosen" ? "chosen" : s.from === "in use" ? "in use" : s.from,
      s.level || "", isNumber(s.start_ms) && isNumber(s.end_ms) && s.end_ms > s.start_ms ? seconds(s.start_ms) + "–" + seconds(s.end_ms) : "",
      isNumber(s.similarity) ? "≈ " + formatNumber(s.similarity, 0.01) : ""].filter(Boolean).join(" · ");
    label(g, where, { x: r.x + 5 * C, y: r.y + lh - 1 * C, w: pb.x - r.x - 8 * C, h: lh }, "left", THEME.faint, 8.5 * C);
    hit.x = r.x;
    hit.y = r.y;
    hit.w = r.w;
    hit.h = r.h;
    hit.note = hit.note || s.path;
    this.hits.push(hit);
    rounded(g, pb.x, pb.y, pb.w, pb.h, 3 * C, this.hot(pb) ? THEME.buttonHover : THEME.button);
    var key = soundKey(s.path, s.start_ms, s.end_ms);
    playMark(g, pb, this.isPlaying(key), this.heardKey === key ? THEME.fill : (chosen ? tint : THEME.dim), C);
    this.hits.push({ kind: "play", path: s.path, start: s.start_ms, end: s.end_ms, unit: s.unit, x: pb.x, y: pb.y, w: pb.w, h: pb.h,
      note: (this.isPlaying(key) ? "stop " : "hear ") + s.name + " (alt: the whole file)  ·  " + s.path });
  };

  /**
   * use only: a column each layer (a role that feeds none, its own). Its sounds: the ones chosen,
   * the files in use there, the candidates found (search: every sound its roles could take). A click
   * chooses a sound for the layer or lets it go (use_only layer <layer> <files...>); ▶ hears it.
   */
  P.paintUseOnly = function (g, area, y) {
    var C = this.chrome || 1, self = this, cols = this.useColumns();
    if (!cols.length) {
      line(g, area, "This recipe takes no material: nothing to choose.", area.x, y, area.w, 18 * C, THEME.dim, 10.5 * C);
      line(g, area, "Its .json \"materials\" (roles, each with its layer) make the columns.", area.x, y + 16 * C, area.w, 16 * C, THEME.faint, 9.5 * C);
      return y + 34 * C;
    }
    // the bar: what is chosen, clear, render
    var bh = 16 * C, n = this.chosenCount(), right = area.x + area.w - 6 * C;
    var render = { x: right - 52 * C, y: y, w: 52 * C, h: bh };
    var clear = { x: render.x - 4 * C - 44 * C, y: y, w: 44 * C, h: bh };
    this.tabButton(g, area, render, "render", { kind: "send", messages: [["panel", "run"]], note: "render a batch with this choice" });
    this.tabButton(g, area, clear, "clear", { kind: "clear", note: "every layer free again: use_only layer none" });
    var said = n ? n + " sound" + (n === 1 ? "" : "s") + " chosen" : "nothing chosen: every layer free";
    line(g, area, said, area.x, y, clear.x - area.x - 6 * C, bh, n ? THEME.text : THEME.dim, 9.5 * C, n ? THEME.bold : THEME.font);
    y += bh + 6 * C;
    // the columns, side by side as the width allows
    var gap = 4 * C, width = area.w - 6 * C, per = Math.max(1, Math.min(cols.length, Math.floor((width + gap) / (118 * C + gap))));
    var cw = (width - (per - 1) * gap) / per, rh = 26 * C, rowTop = y;
    for (var start = 0; start < cols.length; start += per) {
      var bottom = rowTop;
      for (var c = start; c < Math.min(cols.length, start + per); c++) {
        var col = cols[c], x = area.x + (c - start) * (cw + gap), yy = rowTop;
        var tint = col.layer ? this.layerTint(col.key) : THEME.dim;
        var chosen = this.useOnly[col.key] || [];
        // its head: the layer, its roles, search, none
        if (visible(area, yy, 18 * C)) {
          box(g, x, yy + 16 * C, cw, 2 * C, tint);
          label(g, col.key, { x: x + 2 * C, y: yy, w: cw - 4 * C, h: 15 * C }, "left", tint, 10 * C, THEME.bold);
          if (chosen.length) label(g, String(chosen.length), { x: x, y: yy, w: cw - 2 * C, h: 15 * C }, "right", tint, 9.5 * C, THEME.bold);
        }
        yy += 20 * C;
        if (col.roles.length > 1 || col.roles[0] !== col.key) {
          line(g, area, col.roles.join(", "), x + 2 * C, yy, cw - 4 * C, 12 * C, THEME.faint, 8.5 * C);
          yy += 13 * C;
        }
        var asking = col.roles.some(function (role) { return self.asked[role]; });
        var search = { x: x, y: yy, w: (cw - gap) * 0.6, h: 14 * C };
        var none = { x: x + search.w + gap, y: yy, w: cw - search.w - gap, h: 14 * C };
        this.tabButton(g, area, search, asking ? "searching…" : "search", { kind: "search", roles: col.roles.slice(),
          note: "every sound " + col.roles.join(", ") + " could take (use only left aside)" });
        this.tabButton(g, area, none, "free", { kind: "column", column: col.key, note: col.key + ": any sound again" }, !chosen.length);
        yy += 18 * C;
        var sounds = this.columnSounds(col);
        if (!sounds.length) {
          line(g, area, "search to see its sounds", x + 2 * C, yy, cw - 4 * C, 14 * C, THEME.faint, 9 * C);
          yy += 16 * C;
        }
        for (var k = 0; k < sounds.length; k++) {
          var s = sounds[k], on = chosen.indexOf(s.path) >= 0;
          this.paintSound(g, area, { x: x, y: yy, w: cw, h: rh }, s, col.layer ? tint : THEME.fill, on,
            { kind: "pick", column: col.key, path: s.path,
              note: (on ? "click: let it go from " : "click: only this (with the others chosen) in ") + col.key + "  ·  " + s.path });
          yy += rh + 3 * C;
        }
        bottom = Math.max(bottom, yy);
      }
      rowTop = bottom + 8 * C;
    }
    return rowTop;
  };

  /** One line about an option (a final render): its layers' levels, else its files. */
  P.optionSummary = function (n) {
    var levels = layerLevels(this.bufferState, n), parts = [];
    for (var name in levels) {
      if (!levels.hasOwnProperty(name)) continue;
      var l = levels[name];
      parts.push(name + (isNumber(l.gain_db) ? " " + formatNumber(l.gain_db, 0.1) + " dB" : ""));
    }
    var files = filesOf(this.bufferState, n);
    var fs = files.filter(function (f) { return f.origin === "freesound"; }).length;
    var said = files.length ? files.length + " file" + (files.length === 1 ? "" : "s") + (fs ? " (" + fs + " Freesound)" : "") : "";
    return [parts.join(" · "), said].filter(Boolean).join(" · ");
  };

  /**
   * The candidates, always on the panel: each of the final renders the code made for the prompt (the
   * options of the batch), one card each: ▶ hears it, a click chooses it, and the tabs below show that
   * one (its layers, its files). One still rendering says so; the ones to come wait. "all" chooses none.
   */
  P.paintCandidatesBlock = function (g, area) {
    var C = this.chrome || 1, self = this, first = this.hits.length;
    rounded(g, area.x, area.y, area.w, area.h, 4 * C, [THEME.card[0], THEME.card[1], THEME.card[2], 0.55]);
    var inner = { x: area.x + 4 * C, y: area.y + 3 * C, w: area.w - 8 * C, h: area.h - 6 * C };
    var u = this.bufferState, done = optionsOf(u), total = u && u.rendering ? Math.max(u.options || 0, done.length) : done.length;
    var all = [];
    for (var n = 1; n <= Math.max(total, done.length ? done[done.length - 1] : 0); n++) all.push(n);
    var hh = 15 * C, gap = 3 * C;
    var wide = 84 * C;
    if (this.allMode) {
      line(g, inner, "ALL CANDIDATES: a change renders every one", inner.x + 2 * C, inner.y, inner.w - wide - 6 * C, hh,
        THEME.error, THEME.smallSize * C, THEME.bold);
    } else {
      line(g, inner, "CANDIDATES" + (all.length ? " · " + all.length : ""),
        inner.x + 2 * C, inner.y, inner.w - wide - 6 * C, hh, THEME.faint, THEME.smallSize * C, THEME.bold);
    }
    if (done.length) {
      var ab = { x: inner.x + inner.w - wide, y: inner.y, w: wide - 4 * C, h: hh };
      this.tabButton(g, inner, ab, "all candidates", { kind: "option", option: 0,
        note: this.allMode ? "back to one candidate" : "the exception: a change renders every candidate (only when the recipe is off for all)" },
        false);
      if (this.allMode) outline(g, ab.x, ab.y, ab.w, ab.h, 3 * C, THEME.error);
    }
    // the write row: write (the candidate chosen) / writeall, into <playground>/sounds; layers and dry make the variants
    var wy = inner.y + hh + gap, bx = inner.x, ww = [44 * C, 56 * C, 46 * C, 36 * C];
    var texts = ["write", "writeall", "layers", "dry"];
    var said = (this.writeLayers ? " layers" : "") + (this.writeDry ? " dry" : "");
    for (var wi = 0; wi < 4; wi++) {
      var r = { x: bx, y: wy, w: ww[wi], h: hh }, hit;
      if (wi < 2) {
        var every = wi === 1, target = this.option;
        var words = ["panel", every ? "writeall" : "write"].concat(this.writeLayers ? ["layers"] : [], this.writeDry ? ["dry"] : [],
          every ? [] : [target]);
        hit = { kind: "send", messages: [words], disabled: !done.length || (!every && !target),
          note: (every ? "writeall" : "write " + (target ? target : "(choose a candidate)")) + said + ": to <playground>/sounds" };
        if (hit.disabled) hit = { kind: "none", note: every ? "nothing rendered yet" : "choose a candidate to write" };
      } else {
        var key = wi === 2 ? "writeLayers" : "writeDry";
        hit = { kind: "toggle", key: key, note: wi === 2 ? "write one file per layer" : "write without fx" };
      }
      this.tabButton(g, inner, r, texts[wi], hit, wi >= 2 && this[wi === 2 ? "writeLayers" : "writeDry"] === true);
      bx += ww[wi] + gap;
    }
    // the candidates: one button each, its index, side by side (two rows, then the wheel)
    var list = { x: inner.x, y: wy + hh + gap, w: inner.w, h: inner.y + inner.h - (wy + hh + gap) };
    this.candList = list;
    var bw = 26 * C, bh = 22 * C, per = Math.max(1, Math.floor((list.w - 6 * C + gap) / (bw + gap)));
    var rows = Math.ceil(all.length / per);
    this.candContent = rows * (bh + gap);
    var most = Math.max(0, this.candContent - list.h), scroll = clamp(this.scrolls.cand || 0, 0, most);
    this.scrolls.cand = scroll;
    var clipped = clipTo(g, list);
    if (!all.length) {
      line(g, list, "Nothing rendered yet. Each final render the code makes for a prompt is a candidate.", list.x + 2 * C, list.y, list.w, 14 * C, THEME.faint, 9.5 * C);
    }
    all.forEach(function (n, i) {
      var r = { x: list.x + (i % per) * (bw + gap), y: list.y - scroll + Math.floor(i / per) * (bh + gap), w: bw, h: bh };
      if (!visible(list, r.y, r.h)) return;
      var ready = done.indexOf(n) >= 0, current = !ready && u && u.rendering && n === Math.min((u.done || 0) + 1, u.options || 1);
      var on = self.option === n, sounds = self.isPlaying("option " + n);
      rounded(g, r.x, r.y, r.w, r.h, 3 * C, on ? THEME.fill : (current ? alpha(THEME.fill, 0.35) : (ready && self.hot(r) ? THEME.buttonHover : THEME.button)));
      if (sounds) outline(g, r.x, r.y, r.w, r.h, 3 * C, THEME.text);
      label(g, String(n), r, "center", on ? THEME.bg : (ready ? THEME.text : THEME.faint), 10.5 * C, THEME.bold);
      if (ready) {
        // a click chooses it (its dials show its values) and hears it; again: stops
        self.hits.push({ kind: "option", option: n, play: true, x: r.x, y: r.y, w: r.w, h: r.h,
          note: "candidate " + n + ": choose and hear it (" + (sounds ? "click: stop" : "its dials show its values") + ")" });
      }
    });
    if (clipped) unclip(g);
    this.paintScrollbar(g, list, this.candContent, scroll);
    for (var k = first; k < this.hits.length; k++) this.hits[k].zone = "cand";
  };

  /**
   * material: the database's candidates for a role (not the renders: those are the candidates above).
   * The roles on top; ask, hear a sound, pin it for the role (pin again: free), cmd-click: the units inside.
   */
  P.paintMaterial = function (g, area, y) {
    var C = this.chrome || 1, self = this, roles = this.materialRoles();
    if (!roles.length) {
      line(g, area, "This recipe takes no material: nothing to pick.", area.x, y, area.w, 18 * C, THEME.dim, 10.5 * C);
      return y + 18 * C;
    }
    var x = area.x, h = 16 * C;
    g.select_font_face(THEME.font);
    g.set_font_size(9 * C);
    for (var i = 0; i < roles.length; i++) {
      var w = g.text_measure(roles[i])[0] + 14 * C;
      if (x + w > area.x + area.w - 6 * C && x > area.x) {
        x = area.x;
        y += h + 3 * C;
      }
      var pinned = this.pinsOf(roles[i]).length;
      this.tabButton(g, area, { x: x, y: y, w: w, h: h }, roles[i] + (pinned ? " •" : ""),
        { kind: "role", role: roles[i], note: (this.materials[roles[i]] || {}).text || roles[i] }, this.candRole === roles[i]);
      x += w + 3 * C;
    }
    y += h + 6 * C;
    var role = this.candRole, found = this.candidatesOf(role), pins = this.pinsOf(role).map(String);
    var spec = this.materials[role] || {}, lh = 14 * C;
    if (spec.text) {
      line(g, area, spec.text + (spec.layer ? "  → " + spec.layer : ""), area.x, y, area.w - 6 * C, lh, THEME.dim, 9.5 * C);
      y += lh + 2 * C;
    }
    var bx = area.x, bh = 15 * C;
    var ask = { x: bx, y: y, w: 60 * C, h: bh };
    this.tabButton(g, area, ask, this.asked[role] ? "asking…" : found ? "ask again" : "ask", { kind: "ask", role: role,
      note: "the database's candidates for " + role });
    bx += ask.w + 4 * C;
    if (found && found.parent !== null && found.parent !== undefined) {
      var up = { x: bx, y: y, w: 34 * C, h: bh };
      this.tabButton(g, area, up, "up", { kind: "ask", role: role, note: "back out of unit " + found.parent });
      bx += up.w + 4 * C;
    }
    if (pins.length) {
      var unpin = { x: bx, y: y, w: 50 * C, h: bh };
      this.tabButton(g, area, unpin, "unpin", { kind: "send", messages: [["panel", "unpin", role]], note: role + " picks by seed again" });
      bx += unpin.w + 4 * C;
    }
    var said = found ? (found.units || []).length + " sounds" + (found.parent !== null && found.parent !== undefined ? " inside unit " + found.parent : "")
      + (pins.length ? " · pinned " + pins.join(", ") : "") : "not asked yet";
    line(g, area, said, bx + 4 * C, y, area.x + area.w - bx - 10 * C, bh, THEME.faint, 9 * C, THEME.font, "right");
    y += bh + 6 * C;
    var member = ((this.bufferState && this.bufferState.members) || []).filter(function (x) { return x.option === self.option; })[0];
    var used = [].concat((member && member.materials && member.materials[role]) || []).map(String);
    if (used.length) {
      line(g, area, "candidate " + this.option + " uses unit " + used.join(", "), area.x, y, area.w - 6 * C, lh, THEME.text, 9.5 * C);
      y += lh + 4 * C;
    }
    var units = (found && found.units) || [], rh = 26 * C, tint = spec.layer ? this.layerTint(spec.layer) : THEME.fill;
    units.forEach(function (u) {
      var on = pins.indexOf(String(u.unit)) >= 0;
      var r = { x: area.x, y: y, w: area.w - 6 * C - 40 * C, h: rh };
      self.paintSound(g, area, r, { path: u.path, name: u.name || String(u.path || u.unit).split(/[\\/]/).pop(), from: "unit " + u.unit,
        level: u.level, start_ms: u.start_ms, end_ms: u.end_ms, similarity: u.similarity, unit: u }, tint, on,
        { kind: "unit", role: role, unit: u, note: "click: hear it, cmd-click: the units inside it  ·  " + u.path });
      self.tabButton(g, area, { x: r.x + r.w + 4 * C, y: y + (rh - 16 * C) / 2, w: 36 * C, h: 16 * C }, on ? "pinned" : "pin",
        { kind: "pin", role: role, unit: u, note: (on ? "unpin " : "pin ") + "unit " + u.unit + " for " + role }, on);
      y += rh + 3 * C;
    });
    return y;
  };

  /** text cut into lines that fit width (at most `most`, the last ending in … when more was left). */
  function wrapped(g, text, width, size, font, most) {
    g.select_font_face(font || THEME.font);
    g.set_font_size(size);
    var words = String(text || "").split(/\s+/).filter(Boolean), out = [], now = "";
    for (var i = 0; i < words.length; i++) {
      var next = now ? now + " " + words[i] : words[i];
      if (!now || g.text_measure(next)[0] <= width) { now = next; continue; }
      out.push(now);
      now = words[i];
      if (out.length === most) break;
    }
    if (now) {
      if (out.length < most) out.push(now);
      else out[most - 1] += " …";
    }
    return out;
  }

  /** A plan's chain as lines: "layer  step → step → step", the mix last. */
  function chainLines(chain) {
    var out = [], keys = Object.keys(chain || {}), mix = keys.indexOf("mix");
    if (mix >= 0) keys = keys.slice(0, mix).concat(keys.slice(mix + 1), ["mix"]);
    for (var i = 0; i < keys.length; i++) {
      var steps = Array.isArray(chain[keys[i]]) ? chain[keys[i]] : [];
      out.push({ layer: keys[i], text: steps.length ? steps.join("  →  ") : "as found" });
    }
    return out;
  }

  P.paintPlans = function (g, area, y) {
    var C = this.chrome || 1, self = this;
    if (!this.planCards.length) {
      line(g, area, "No plans in this recipe yet.", area.x, y, area.w, 18 * C, THEME.dim, 10.5 * C);
      line(g, area, "The model writes them with send_buffer_process (plans: description, chain).", area.x, y + 16 * C, area.w, 16 * C, THEME.faint, 9.5 * C);
      return y + 34 * C;
    }
    var gap = 5 * C, w = area.w - 6 * C, lh = 13 * C, pad = 6 * C, keyW = 54 * C;
    var now = this.currentPlan();
    var cards = this.planCards.map(function (v, i) {
      var about = wrapped(g, v.description || "", w - 2 * pad, 9.5 * C, null, 3);
      var chain = chainLines(v.chain);
      return { about: about, chain: chain, chosen: now ? String(v.name) === now : self.planChosen === i,
        h: pad + 16 * C + about.length * lh + (chain.length ? 4 * C + chain.length * lh : 0) + pad };
    });
    if (this.revealPlan) {
      this.revealPlan = false;
      var top = 0, total = 0, found = false;
      cards.forEach(function (c) {
        if (c.chosen) found = true;
        if (!found) top += c.h + gap;
        total += c.h + gap;
      });
      if (found) {
        var scroll = clamp(top, 0, Math.max(0, total - area.h));
        y += (this.scrolls.plans || 0) - scroll;
        this.scrolls.plans = scroll;
      }
    }
    this.planCards.forEach(function (v, i) {
      var about = cards[i].about, chain = cards[i].chain, h = cards[i].h;
      var r = { x: area.x, y: y, w: w, h: h };
      if (visible(area, y, h)) {
        var chosen = cards[i].chosen;
        rounded(g, r.x, r.y, r.w, r.h, 4 * C, self.hot(r) ? THEME.cardHover : THEME.card);
        if (chosen) outline(g, r.x, r.y, r.w, r.h, 4 * C, THEME.fill);
        var n = { x: r.x + pad, y: y + pad, w: 16 * C, h: 16 * C };
        rounded(g, n.x, n.y, n.w, n.h, 8 * C, chosen ? THEME.fill : THEME.button);
        label(g, String(i + 1), n, "center", chosen ? THEME.bg : THEME.dim, 9 * C, THEME.bold);
        label(g, v.name, { x: r.x + pad + 20 * C, y: y + pad, w: r.w - 2 * pad - 20 * C, h: 16 * C }, "left", THEME.text, 10.5 * C, THEME.bold);
        var yy = y + pad + 16 * C;
        about.forEach(function (t) {
          line(g, area, t, r.x + pad, yy, r.w - 2 * pad, lh, THEME.dim, 9.5 * C);
          yy += lh;
        });
        if (chain.length) yy += 4 * C;
        chain.forEach(function (c) {
          line(g, area, c.layer, r.x + pad, yy, keyW - 4 * C, lh, THEME.faint, 9 * C, THEME.bold);
          line(g, area, c.text, r.x + pad + keyW, yy, r.w - 2 * pad - keyW, lh, THEME.text, 9 * C);
          yy += lh;
        });
        self.hits.push({ kind: "plan", index: i, x: r.x, y: r.y, w: r.w, h: r.h,
          note: "click: make this plan  ·  " + valuesText(v.values || {}) });
      }
      y += h + gap;
    });
    return y;
  };
}

exports.install = install;
exports.TABS = TABS;
exports.TAB_H = TAB_H;
exports.CAND_H = CAND_H;
exports.tabId = tabId;
exports.isVolume = isVolume;
exports.qualityGradient = qualityGradient;
exports.playFile = playFile;
exports.valueAt = valueAt;
exports.qualityColour = qualityColour;
exports.licenseName = licenseName;
exports.filesOf = filesOf;
exports.optionsOf = optionsOf;
exports.fitMiddle = fitMiddle;
