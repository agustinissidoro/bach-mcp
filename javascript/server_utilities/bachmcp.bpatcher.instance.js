/*
bachmcp.bpatcher.instance.js
----------------------------
Inside a bpatcher: makes the real object by scripting, with its arguments and @attributes
typed in its box, as if typed by hand, and wires it. The object then reads its own
attributes with its own patcherargs; nothing is relayed after it is made.

    [patcherargs instancename 2 @database mydatabase @listen 0 ...]   the defaults
    |
    [v8 bachmcp.bpatcher.instance.js bachmcp.soundrender~ in:0>self:0 panel:0>self:0 self:1>panel:0]

The wiring words are <varname>:<outlet>><varname>:<inlet>; "self" is the object made.

What was typed is kept in the bpatcher's own args, as plain words after the positional ones
(r1 2 listen 1 plans 3): Max reads an @word in a bpatcher's @args as an attribute of the
bpatcher itself and drops it, plain words are saved with the patch. bachmcp.bpatcher.replace.js
writes them there; they can also be edited in the bpatcher's inspector (with or without @).
An attribute name is one that the patcherargs lists, so every attribute must be listed there.

The object made is [bachmcp.soundrender~ r1 2 @listen 1]: the positional words, then ONLY the
attributes typed. Every other attribute takes the object's own default (its own patcherargs):
the bpatcher's patcherargs lists the attribute names, its values are never copied (2026-12-09: a
bpatcher default of @database_mix 0.5 0.5 reached every instance that typed none, where the
object's own is -1 -1). The object is named "instance"; one already there (the bpatcher's file
saved after a load) is replaced.

Nothing here waits for a loadbang: a bpatcher made by script (bachmcp.bpatcher.replace.js) may
get none, and neither does the object made here. The script starts itself when it is created
and reads the bpatcher's args from the box (patcherargs, when it speaks, is used too). Once the
object is made and wired, its patcherargs and every [loadbang] inside it are banged, as typing
the box would (in bachmcp.soundrender~ the loadbang starts the Python runner: without it a
prompt goes nowhere). Only failures are said in the Max console.

Box texts are read with getboxattr("text"): Maxobj has no reliable boxtext.
*/
autowatch = 1;
inlets = 1;
outlets = 0;

const cls = String(jsarguments[1] || "");
const wiring = Array.from(jsarguments).slice(2).map(String).filter((w) => w.includes(">"));
const me = this.patcher;
const own = this.box;   // this script's box: the object goes below it
const NAME = "instance";
const WAIT_MS = 40;     // between looks at the bpatcher's args, while it is being made
const LOOKS = 25;       // then it goes on with what it has (about 1 s)
let words = null;       // the longest list patcherargs gave
let made = false;
let looks = 0;

const starter = new Task(start, this);
starter.schedule(0);

// patcherargs: the bpatcher's arguments as a list (or one word); a bang (loadbang): none
function bang() { heard([]); }
function list(...args) { heard(args); }
function anything(...args) { heard([messagename, ...args]); }
function loadbang() { heard([]); }

function heard(args) {
  if (made) return;
  if (words === null || args.length > words.length) words = args.slice();
  starter.cancel();
  starter.schedule(0);   // the patcher cannot be changed while it is loading
}
heard.local = 1;

/** Make the object once the bpatcher's args can be read (or patcherargs spoke, or after ~1 s). */
function start() {
  if (made) return;
  const saved = ownArgs();
  if (!saved.length && words === null && looks++ < LOOKS) {
    starter.schedule(WAIT_MS);
    return;
  }
  const heardWords = words || [];
  make(saved.length >= heardWords.length ? saved : heardWords);
}
start.local = 1;

/** A box's text as words ("" when it has none). */
function textOf(o) {
  let t = null;
  try { if (typeof o.boxtext === "string") t = o.boxtext; } catch (e) { t = null; }
  if (t === null) {
    try { t = o.getboxattr("text"); } catch (e) { t = null; }
  }
  if (Array.isArray(t)) t = t.join(" ");
  return t === null || t === undefined ? "" : String(t).trim();
}
textOf.local = 1;

/** [positional words, attributes]: the words before the first @word, and the rest. */
function split(all) {
  const at = all.findIndex((w) => String(w).startsWith("@"));
  return at < 0 ? [all.slice(), []] : [all.slice(0, at), all.slice(at)];
}
split.local = 1;

/** A word of a box text as Max would read it: a number when it is one. */
function word(w) {
  return typeof w === "string" && /^[-+]?(\d+\.?\d*|\.\d+)$/.test(w) ? Number(w) : w;
}
word.local = 1;

/** [[name, values], ...] from words starting with @name. */
function groupsAt(all) {
  const found = [];
  for (const w of all) {
    if (String(w).startsWith("@")) found.push([String(w).slice(1), []]);
    else if (found.length) found[found.length - 1][1].push(w);
  }
  return found;
}
groupsAt.local = 1;

/** The first box of a class in a patcher (its maxclass, or the first word of its text). */
function findClass(patcher, name) {
  for (let o = patcher && patcher.firstobject; o; o = o.nextobject) {
    if (o.maxclass === name || textOf(o).split(/\s+/)[0] === name) return o;
  }
  return null;
}
findClass.local = 1;

/** The patcherargs' defaults: {positional: [...], attributes: [[name, values], ...]}. */
function defaultsOf(patcher) {
  const o = findClass(patcher, "patcherargs");
  if (!o) return { positional: [], attributes: [] };
  const [positional, rest] = split(textOf(o).split(/\s+/).slice(1).filter((w) => w).map(word));
  return { positional, attributes: groupsAt(rest) };
}
defaultsOf.local = 1;

/**
 * The bpatcher's arguments read against the defaults: {positional, typed: Map name -> values,
 * unknown: [...]}. The first words are positional (as many as the defaults have, missing ones
 * take the default); then each attribute name (with or without @) opens its values.
 */
function read(args, defaults) {
  const names = new Set(defaults.attributes.map(([n]) => n));
  const isName = (w) => typeof w === "string" && (w.startsWith("@") || names.has(w));
  const count = defaults.positional.length;
  let cut = 0;
  while (cut < args.length && cut < count && !isName(args[cut])) cut++;
  const positional = args.slice(0, cut).concat(defaults.positional.slice(cut));
  const typed = new Map();
  const unknown = [];
  let current = null;
  for (const w of args.slice(cut)) {
    if (isName(w)) {
      current = String(w).replace(/^@/, "");
      typed.set(current, []);
    } else if (current) typed.get(current).push(w);
    else unknown.push(w);
  }
  return { positional, typed, unknown };
}
read.local = 1;

/** The object's box words: positional, then the typed attributes only (in the patcherargs' order):
 * what was not typed is the object's own default, never the bpatcher's copy of it. */
function boxWords(defaults, given) {
  const out = given.positional.slice();
  const seen = new Set();
  for (const [name] of defaults.attributes) {
    seen.add(name);
    if (given.typed.has(name)) out.push("@" + name, ...given.typed.get(name));
  }
  for (const [name, v] of given.typed) if (!seen.has(name)) out.push("@" + name, ...v);
  return out;
}
boxWords.local = 1;

/** The bpatcher's args as Max keeps them, when the box can say: [] otherwise. */
function ownArgs() {
  let box = null;
  try { box = me && me.box; } catch (e) { box = null; }
  if (!box) return [];
  for (const get of ["getattr", "getboxattr"]) {
    try {
      const a = box[get]("args");
      if (Array.isArray(a) && a.length) return a.map(word);
      if (a !== null && a !== undefined && a !== "" && !Array.isArray(a)) return String(a).trim().split(/\s+/).map(word);
    } catch (e) { /* the other way */ }
  }
  return [];
}
ownArgs.local = 1;

function make(args) {
  if (made || !cls || !me) return;
  made = true;
  const defaults = defaultsOf(me);
  if (!defaults.positional.length) error(`${cls}: no patcherargs with defaults found in the bpatcher\n`);
  const given = read(args, defaults);
  if (given.unknown.length) error(`${cls}: ignored ${given.unknown.join(" ")} (not an attribute)\n`);

  const old = me.getnamed(NAME);
  let [left, top] = own && own.rect ? [own.rect[0], own.rect[3] + 30] : [20, 60];
  if (old) {
    [left, top] = old.rect;
    me.remove(old);
  }
  const typedWords = boxWords(defaults, given);
  const obj = me.newdefault(left, top, cls, ...typedWords);
  if (!obj) {
    error(`${cls}: could not be made\n`);
    return;
  }
  obj.varname = NAME;
  for (const spec of wiring) {
    const m = /^([^:>]+):(\d+)>([^:>]+):(\d+)$/.exec(spec);
    if (!m) { error(`${cls}: wiring ${spec} is not name:outlet>name:inlet\n`); continue; }
    const from = m[1] === "self" ? obj : me.getnamed(m[1]);
    const to = m[3] === "self" ? obj : me.getnamed(m[3]);
    if (!from || !to) { error(`${cls}: wiring ${spec}: no object named ${!from ? m[1] : m[3]}\n`); continue; }
    me.connect(from, Number(m[2]), to, Number(m[4]));
  }
  wake(obj);
}
make.local = 1;

/** What typing the box would do: its patcherargs speaks, then every [loadbang] inside bangs. */
function wake(obj) {
  let p = null;
  try { p = obj.subpatcher(); } catch (e) { p = null; }
  if (!p) { error(`${cls}: made, but its patcher cannot be reached to start it\n`); return; }
  const args = findClass(p, "patcherargs");
  if (args) args.message("bang");
  loadbangs(p);
}
wake.local = 1;

/** Bang every [loadbang] in a patcher and its subpatchers. */
function loadbangs(p) {
  for (let o = p && p.firstobject; o; o = o.nextobject) {
    if (o.maxclass === "loadbang" || textOf(o).split(/\s+/)[0] === "loadbang") { o.message("bang"); continue; }
    let sub = null;
    try { sub = o.subpatcher(); } catch (e) { sub = null; }
    if (sub) loadbangs(sub);
  }
}
loadbangs.local = 1;
