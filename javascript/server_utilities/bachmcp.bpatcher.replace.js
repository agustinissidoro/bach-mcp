/*
bachmcp.bpatcher.replace.js
---------------------------
Inside a small abstraction (bachmcp.transformer, .selector, .generator): replaces
that abstraction's box, once the patch has loaded, with a bpatcher of the real
thing, at the same place. Typed @attributes (@skills, @profile, @source_mode, @auto_dump,
@input_mode, @dump_replacesel) go along after the name and are applied by
bachmcp.bpatcher.algorithm's own patcherargs.

    [v8 bachmcp.bpatcher.replace.js <bpatcher file> <width> <height> [fixed args...]]
    [patcherargs] -> its inlet

The typed arguments become the bpatcher's @args. Fixed arguments, if any, come
right after the first typed one (the instance's name), so that it stays #1:

    [v8 bachmcp.bpatcher.replace.js bachmcp.bpatcher.algorithm 288 365 transformer]
    [bachmcp.transformer t1]  ->  [bpatcher @name bachmcp.bpatcher.algorithm @args t1 transformer]

With fixed arguments a name is needed (without it the first fixed one would be
taken as the name): a box without one says so in the Max console and stays.

Positional arguments and @attributes are kept apart: the words before the first @word are
positional, the rest are attributes and always go after them. A positional argument not
typed takes the stub's patcherargs default, so the attributes never take its place:

    [patcherargs instancename 2]   (in bachmcp.renderer~)
    [bachmcp.renderer~ r1 @listen 1]  ->  [bpatcher ... @args r1 2 @listen 1]

With the word plain_attributes among the fixed arguments (it is not passed on), the attributes go
as plain words, without their @: Max reads an @word in a bpatcher's @args as an attribute of the
bpatcher itself and drops it, plain words are saved with the patch. The bpatcher then makes its
object with them typed (bachmcp.bpatcher.instance.js):

    [v8 bachmcp.bpatcher.replace.js bachmcp.bpatcher.soundrender~ 303 323 plain_attributes]
    [bachmcp.renderer~ r1 @listen 1]  ->  [bpatcher ... @args r1 2 listen 1]
*/
autowatch = 1;
inlets = 1;
outlets = 0;

const target = String(jsarguments[1] || "");
const width = Number(jsarguments[2]) || 128;
const height = Number(jsarguments[3]) || 128;
const PLAIN = "plain_attributes";
const plain = Array.from(jsarguments).slice(4).some((w) => String(w) === PLAIN);
const fixed = Array.from(jsarguments).slice(4).filter((w) => String(w) !== PLAIN);  // after the name, e.g. the type
const me = this.patcher;
let done = false;

// patcherargs: its arguments as a list (or one word), nothing typed: bang
function bang() { later([]); }
function list(...args) { later(args); }
function anything(...args) { later([messagename, ...args]); }

function later(args) {
  if (done) return;
  done = true;
  // the box cannot be deleted while it is loading
  const task = new Task(() => replace(args), this);
  task.schedule(0);
}
later.local = 1;

/** The bpatcher's @args: the typed ones, the fixed ones right after the first (the name). */
function argsFor(args) {
  if (!fixed.length) return args;
  return [args[0], ...fixed, ...args.slice(1)];
}
argsFor.local = 1;

/** A box's text ("" when it cannot say): Maxobj has no reliable boxtext, getboxattr("text") is. */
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

/**
 * What was typed after the class name, from the box's own text. patcherargs here declares no
 * attributes, so it may not hand @attributes on; the box text always has them. Empty when the
 * box cannot say (then patcherargs' list is used).
 */
function typedWords(box) {
  const text = textOf(box);
  return text ? text.split(/\s+/).slice(1) : [];
}
typedWords.local = 1;

/** [positional words, @attributes]: the words before the first @word, and the rest. */
function split(words) {
  const at = words.findIndex((w) => String(w).startsWith("@"));
  return at < 0 ? [words.slice(), []] : [words.slice(0, at), words.slice(at)];
}
split.local = 1;

/** A word of the box text as Max would read it: a number when it is one. */
function word(w) {
  return typeof w === "string" && /^[-+]?(\d+\.?\d*|\.\d+)$/.test(w) ? Number(w) : w;
}
word.local = 1;

/**
 * The positional arguments and the attributes. patcherargs gives the positional ones with its
 * defaults filled in; the box text, when there is one, says which were typed and has every
 * @attribute (patcherargs may not hand them on).
 */
function argumentsOf(args, typed, defaults) {
  let [given, attributes] = split(args);
  if (defaults.length > given.length) given = given.concat(defaults.slice(given.length));
  if (!typed.length) return [given, attributes];
  const [mine, theirs] = split(typed.map(word));
  return [mine.concat(given.slice(mine.length)), theirs];
}
argumentsOf.local = 1;

/** The stub's own patcherargs defaults (its box text's words before any @word): [] without one. */
function defaultsOf(patcher) {
  for (let o = patcher && patcher.firstobject; o; o = o.nextobject) {
    if (o.maxclass === "patcherargs" || textOf(o).split(/\s+/)[0] === "patcherargs") {
      return split(textOf(o).split(/\s+/).slice(1).filter((w) => w).map(word))[0];
    }
  }
  return [];
}
defaultsOf.local = 1;

function replace(args) {
  const box = me.box;
  const parent = me.parentpatcher;
  if (!box || !parent || !target) return;
  const [positional, attributes] = argumentsOf(args, typedWords(box), defaultsOf(me));
  if (fixed.length && !positional.length) {
    error(`bachmcp.${fixed[0]}: give the instance a name, e.g. [bachmcp.${fixed[0]} t1]\n`);
    return;
  }
  const [left, top] = box.rect;
  const words = ["@name", target];
  const given = argsFor(positional).concat(plain ? attributes.map((w) => String(w).startsWith("@") ? String(w).slice(1) : w) : attributes);
  if (given.length) words.push("@args", ...given);
  const bp = parent.newdefault(left, top, "bpatcher", ...words);
  if (bp) bp.rect = [left, top, left + width, top + height];
  parent.remove(box);
}
replace.local = 1;
