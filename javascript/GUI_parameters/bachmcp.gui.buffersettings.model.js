/*
bachmcp.gui.buffersettings.model.js — what [bachmcp.gui.buffersettings] knows, without drawing
(bachmcp.gui.buffersettings.v8ui.js draws it).

Every buffer setting of a [bachmcp.soundrender~] / [bachmcp.renderer~] (py/bach_mcp/audio_processing/
settings.py), by group, with its kind and range; the values the instance answers (get_settings ->
settings <dictionary>: each setting as the words that set it again, settings.py as_words); the ones
set here (mine: saved with the patch and sent again when it reopens); and the message each one is
sent as, the setting's own name first (the object accepts every name: bachmcp.soundrender~'s
[routepass]es).

Kinds:  bool     0 | 1, a click flips it
        int      a number, dragged (min .. max)
        float    a number, dragged (min .. max, step)
        menu     one of choices, a click takes the next
        levels   any of choices, a chip each; none chosen: all
        words    words typed in the field below the panel (paths with spaces in "quotes");
                 nothing typed: none (all for fx)
        text     the same, one text (negative_prompt)
        shown    read only (channels: the object's argument)
ECMAScript 5, `exports` only (as every part in GUI_parameters/; v8ui's require and Node's alike).
*/
"use strict";

var GROUPS = [
  ["Sources", [
    ["soundfile_sources", "words", { hint: "database freesound mine.db <folder> ... | none" }],
    ["soundfile_sources_exclude", "words", { hint: "the same words, taken out | none" }],
    ["freesound", "bool"],
    ["freesound_candidates", "int", { min: 1, max: 1000 }],
    ["freesound_write_with_preview", "bool"],
    ["database_level", "levels", { choices: ["file", "section", "attack", "event", "layer", "phase", "grid"] }],
    ["database_mix", "words", { hint: "a share per database, 0..1 (-1: none) | none" }],
  ]],
  ["Material", [
    ["use_only", "words", { hint: "units (12, freesound:12), files, folders | none" }],
    ["use_only_recursive", "bool"],
    ["use", "words", { hint: "always placed: units, files, folders | none" }],
    ["material_exclude", "words", { hint: "never drawn: units, files, folders | none" }],
    ["style_reference", "words", { hint: "units, files, folders, a pack's name | none" }],
    ["negative_prompt", "text", { hint: "terms, separated by commas | none" }],
    ["become_mode", "bool"],
    ["sanity_check", "bool"],
    ["material_repeat", "float", { min: -1, max: 1, step: 0.01 }],
    ["repeat_consecutive", "float", { min: -1, max: 1, step: 0.01 }],
  ]],
  ["Options", [
    ["variations", "int", { min: 1, max: 64 }],
    ["plans", "int", { min: 1, max: 12 }],
    ["explore", "int", { min: 1, max: 30 }],
    ["variety", "float", { min: 0, max: 1, step: 0.01 }],
    ["listen", "bool"],
    ["auto_dump", "bool"],
  ]],
  ["Processing", [
    ["allow_vst", "bool"],
    ["fx", "words", { hint: "audio_treat functions | all", empty: "all" }],
    ["fx_exclude", "words", { hint: "audio_treat functions | none" }],
    ["rubber_band_model", "menu", { choices: ["r2", "r3"] }],
    ["placed_time_limit", "float", { min: 0, max: 3600, step: 1, unit: "s" }],
    ["length_ms", "float", { min: 0, max: 600000, step: 10, unit: "ms" }],
    ["extensions", "bool"],
    ["extension_use", "words", { hint: "<job> core | <job> <extension> ... (formants core) | none" }],
  ]],
  ["Instance", [
    ["target", "words", { hint: "a bachmcp.pshmbuffer~ or bachmcp.shmbuffer~ | none (its name)" }],
    ["source", "words", { hint: "a bachmcp.shmbuffer~ | none (<name>-in)" }],
    ["channels", "shown"],
  ]],
];

/** Every setting: {key, kind, group, min, max, step, choices, hint, empty, unit}. */
var SPECS = [];
var BY_KEY = {};
GROUPS.forEach(function (g) {
  g[1].forEach(function (row) {
    var spec = { key: row[0], kind: row[1], group: g[0], empty: "none" };
    var opts = row[2] || {};
    Object.keys(opts).forEach(function (k) { spec[k] = opts[k]; });
    SPECS.push(spec);
    BY_KEY[spec.key] = spec;
  });
});

/** A value as a list of atoms (a Max dictionary keeps a one-word list as that word). */
function atoms(v) {
  if (v === undefined || v === null) return [];
  return Array.isArray(v) ? v.slice() : [v];
}

/** The word a setting says nothing with: all (fx, the levels) or none. */
function nothing(spec) {
  return spec.kind === "levels" || spec.empty === "all" ? "all" : "none";
}

/** The words of a value, an empty list for its word for nothing (none, all). */
function plain(spec, words) {
  var w = atoms(words);
  if (w.length === 1 && (String(w[0]) === "none" || (String(w[0]) === "all" && nothing(spec) === "all"))) return [];
  return w;
}

/** A word as typed: a number when it is one. */
function word(w) {
  return typeof w === "string" && /^[-+]?(\d+\.?\d*|\.\d+)$/.test(w) ? Number(w) : w;
}

/** Typed text into words: spaces split them, "double quotes" keep a path with spaces whole. */
function parse(text) {
  var out = [];
  var re = /"([^"]*)"|(\S+)/g;
  var m;
  while ((m = re.exec(String(text || ""))) !== null) out.push(m[1] !== undefined ? m[1] : word(m[2]));
  return out;
}

/** Words as they are typed again (a word with a space in quotes). */
function unparse(words) {
  return atoms(words).map(function (w) { return /\s/.test(String(w)) ? '"' + w + '"' : String(w); }).join(" ");
}

/** A number as shown: no trailing zeros, a float's step decides its decimals. */
function formatNumber(spec, v) {
  var n = Number(v);
  if (!isFinite(n)) return String(v);
  if (spec.kind === "int") return String(Math.round(n));
  var decimals = spec.step && spec.step < 1 ? Math.max(0, Math.ceil(-Math.log(spec.step) / Math.LN10 - 1e-9)) : 0;
  return String(Number(n.toFixed(decimals)));
}

/** A path shown short: its last two parts. */
function shortPath(w) {
  var s = String(w);
  if (!/^(\/|~|[^\/:]+:\/)/.test(s)) return s;
  var parts = s.split("/").filter(function (p) { return p; });
  return parts.length > 2 ? "…/" + parts.slice(-2).join("/") : s;
}

/** What a row shows of its value. */
function display(spec, words) {
  var w = atoms(words);
  if (!w.length) return "—";
  if (spec.kind === "bool") return Number(w[0]) ? "on" : "off";
  if (spec.kind === "int" || spec.kind === "float") return formatNumber(spec, w[0]) + (spec.unit ? " " + spec.unit : "");
  var p = plain(spec, w);
  if (!p.length) return nothing(spec);
  return p.map(shortPath).join(" ");
}

/** The message that sets a value: [key, words...] (no words: none, or all for fx and the levels). */
function message(spec, words) {
  var w = atoms(words);
  if (spec.kind === "bool") return [spec.key, Number(w[0]) ? 1 : 0];
  if (spec.kind === "int" || spec.kind === "float") return [spec.key, Number(w[0])];
  var p = plain(spec, w);
  return [spec.key].concat(p.length ? p : [nothing(spec)]);
}

function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}

/** A number moved by a drag of dy pixels up (fine: a tenth as fast). */
function dragged(spec, start, dy, fine) {
  var span = spec.max - spec.min;
  var step = spec.step || 0.01;
  var perPixel = spec.kind === "int" ? Math.max(1, span / 400) : Math.max(step, span / 400);
  var v = Number(start) + dy * perPixel * (fine ? 0.1 : 1);
  v = spec.kind === "int" ? Math.round(v) : Math.round(v / step) * step;
  return Number(clamp(v, spec.min, spec.max).toFixed(6));
}

function has(o, k) {
  return Object.prototype.hasOwnProperty.call(o, k);
}

/**
 * The state: values (what the instance answered, or what was set here since), mine (set here:
 * saved, sent again on reopening), the instance's name and the prompt typed.
 */
function Model() {
  this.values = {};
  this.mine = {};
  this.name = "";
  this.prompt = "";
  this.answered = false;   // the instance has answered get_settings since the last cord
}

/** The instance's answer: {name, settings: {key: words}}. */
Model.prototype.answer = function (data) {
  if (!data || typeof data !== "object") return false;
  var settings = data.settings && typeof data.settings === "object" ? data.settings : {};
  var self = this;
  Object.keys(settings).forEach(function (key) {
    if (BY_KEY[key]) self.values[key] = atoms(settings[key]);
  });
  if (data.name !== undefined) this.name = String(data.name);
  this.answered = true;
  return true;
};

/** Set a value here: kept as mine; returns the message to send. */
Model.prototype.set = function (key, words) {
  var spec = BY_KEY[key];
  if (!spec || spec.kind === "shown") return null;
  var msg = message(spec, words);
  this.values[key] = msg.slice(1);
  this.mine[key] = msg.slice(1);
  return msg;
};

/** No longer mine: the value stays where it is, it is not sent again on reopening. */
Model.prototype.forget = function (key) {
  delete this.mine[key];
};

/** The messages that send every value set here again. */
Model.prototype.messages = function () {
  var self = this;
  return Object.keys(this.mine).filter(function (k) { return BY_KEY[k]; })
    .map(function (k) { return message(BY_KEY[k], self.mine[k]); });
};

/** A bool flipped, a menu's next choice, a level chip toggled: the message, or null. */
Model.prototype.click = function (key, choice) {
  var spec = BY_KEY[key];
  if (!spec) return null;
  var now = atoms(this.values[key]);
  if (spec.kind === "bool") return this.set(key, [Number(now[0]) ? 0 : 1]);
  if (spec.kind === "menu") {
    var i = spec.choices.indexOf(String(now[0]));
    return this.set(key, [spec.choices[(i + 1) % spec.choices.length]]);
  }
  if (spec.kind === "levels" && choice) {
    var on = plain(spec, now).map(String);
    var next = on.indexOf(choice) >= 0
      ? on.filter(function (c) { return c !== choice; })
      : spec.choices.filter(function (c) { return c === choice || on.indexOf(c) >= 0; });
    return this.set(key, next.length === spec.choices.length ? [] : next);
  }
  return null;
};

/** The text the field shows to edit a value. */
Model.prototype.fieldText = function (key) {
  var spec = BY_KEY[key];
  if (!spec) return "";
  var p = plain(spec, this.values[key]);
  if (spec.kind === "text") return p.map(String).join(" ");
  return unparse(p);
};

/** The field's text entered for a value: the message, or null. */
Model.prototype.enter = function (key, text) {
  var spec = BY_KEY[key];
  if (!spec || spec.kind === "shown") return null;
  if (spec.kind === "text") {
    var t = String(text || "").trim();
    return this.set(key, t ? [t] : []);
  }
  var words = parse(text);
  if (spec.kind === "int" || spec.kind === "float") {
    var n = Number(words[0]);
    if (words.length === 0 || !isFinite(n)) return null;
    return this.set(key, [clamp(spec.kind === "int" ? Math.round(n) : n, spec.min, spec.max)]);
  }
  if (spec.kind === "bool") return this.set(key, [Number(words[0]) ? 1 : 0]);
  return this.set(key, words);
};

Model.prototype.snapshot = function () {
  return { mine: this.mine, prompt: this.prompt, values: this.values, name: this.name };
};

Model.prototype.restore = function (s) {
  if (!s || typeof s !== "object") return;
  var self = this;
  this.mine = {};
  this.values = {};
  Object.keys(s.values || {}).forEach(function (k) { if (BY_KEY[k]) self.values[k] = atoms(s.values[k]); });
  Object.keys(s.mine || {}).forEach(function (k) {
    if (BY_KEY[k]) { self.mine[k] = atoms(s.mine[k]); self.values[k] = atoms(s.mine[k]); }
  });
  this.prompt = typeof s.prompt === "string" ? s.prompt : "";
  this.name = typeof s.name === "string" ? s.name : "";
};

exports.GROUPS = GROUPS;
exports.SPECS = SPECS;
exports.BY_KEY = BY_KEY;
exports.Model = Model;
exports.parse = parse;
exports.unparse = unparse;
exports.display = display;
exports.message = message;
exports.dragged = dragged;
exports.plain = plain;
exports.atoms = atoms;
exports.has = has;
exports.formatNumber = formatNumber;
