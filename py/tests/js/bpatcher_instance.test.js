// bachmcp.bpatcher.instance.js: the bpatcher makes [bachmcp.soundrender~ r1 2 @...] by script, typed attributes in it.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { load } = require("./maxmock.js");

const DEFAULTS = "patcherargs instancename 2 @auto_dump 0 @database mydatabase @use @database_mix 0.5 0.5 @listen 0 @plans 1";
const WIRING = ["in:0>self:0", "panel:0>self:0", "self:1>panel:0"];

/** A box as Max's Maxobj shows it: no boxtext, its text through getboxattr("text"). */
function maxobj(maxclass, text, extra = {}) {
  return { maxclass, getboxattr: (a) => (a === "text" ? text.split(" ") : null), ...extra };
}

/**
 * The script in a stand-in bpatcher. `args`: the bpatcher's saved args (getattr), `heard`: what its
 * patcherargs sends (none: a bpatcher made by script, where nothing speaks at load).
 */
function made({ heard, args, old, wiring = WIRING, argsLate = 0 } = {}) {
  const named = { in: { name: "in" }, panel: { name: "panel" } };
  if (old) named.instance = { name: "old", rect: [5, 6, 50, 28] };
  const log = { made: [], cords: [], removed: [], woken: [] };
  let asked = 0;
  const first = maxobj("loadbang", "loadbang", { nextobject: maxobj("patcherargs", DEFAULTS, { nextobject: null }) });
  const patcher = {
    firstobject: first,
    get box() {
      return { maxclass: "bpatcher", getattr: (a) => (a === "args" && args && ++asked > argsLate ? args : null) };
    },
    getnamed: (n) => named[n] || null,
    remove: (b) => { log.removed.push(b); delete named.instance; },
    newdefault: (x, y, cls, ...words) => {
      // inside the abstraction: its patcherargs, a loadbang, another in a subpatcher, an external
      const knock = (who) => (m) => log.woken.push(`${who} ${m}`);
      const sub = { firstobject: maxobj("loadbang", "loadbang", { message: knock("inner loadbang"), nextobject: null }) };
      const ext = maxobj("bachmcp.python", "bachmcp.python", { subpatcher: () => null, nextobject: null });
      const p = maxobj("patcher", "p check", { subpatcher: () => sub, nextobject: ext });
      const lb = maxobj("loadbang", "loadbang", { message: knock("loadbang"), nextobject: p });
      const pa = maxobj("patcherargs", "patcherargs instancename type", { message: knock("patcherargs"), nextobject: lb });
      const o = { name: "self", at: [x, y], cls, words, subpatcher: () => ({ firstobject: pa }) };
      log.made.push(o);
      return o;
    },
    connect: (a, o, b, i) => log.cords.push(`${a.name}:${o}>${b.name}:${i}`),
  };
  const m = load("bachmcp.bpatcher.instance.js", {
    args: ["bachmcp.soundrender~", ...wiring],
    globals: { patcher, box: { rect: [100, 40, 400, 62] } },
  });
  if (heard) m.send("list", ...heard);
  for (let i = 0; i < 40 && !log.made.length; i++) m.flush();
  return { ...log, posts: m.posts };
}

test("nothing typed: no attribute at all (the object's own defaults), wired as before, nothing said", () => {
  const r = made({ heard: ["r1", 2] });
  assert.equal(r.made.length, 1);
  assert.equal(r.made[0].cls, "bachmcp.soundrender~");
  // 2026-12-09: the bpatcher's @database_mix 0.5 0.5 was copied into every instance that typed none
  assert.deepEqual(r.made[0].words, ["r1", 2]);
  assert.equal(r.made[0].varname, "instance");
  assert.deepEqual(r.cords, ["in:0>self:0", "panel:0>self:0", "self:1>panel:0"]);
  assert.equal(r.posts.join(""), "", "the console stays quiet when all goes well");
});

test("started like a typed box: its patcherargs speaks first, then every loadbang, subpatchers too", () => {
  assert.deepEqual(made({ heard: ["r1", 2] }).woken, ["patcherargs bang", "loadbang bang", "inner loadbang bang"]);
});

test("a bpatcher made by script, where nothing speaks at load: made from its own args", () => {
  const r = made({ args: ["r1", 8, "listen", 1] });
  assert.equal(r.made.length, 1);
  assert.deepEqual(r.made[0].words.slice(0, 2), ["r1", 8]);
  assert.ok(r.made[0].words.join(" ").includes("@listen 1"));
  assert.equal(r.woken.length, 3);
});

test("args that cannot be read at first: it looks again", () => {
  const r = made({ args: ["r1", 2, "plans", 3], argsLate: 3 });
  assert.ok(r.made[0].words.join(" ").includes("@plans 3"));
});

test("typed attributes, as plain words in the bpatcher's args, take the place of their defaults", () => {
  const r = made({ heard: ["r1", 8, "listen", 1, "database_mix", 0.2, 0.8, "use"] });
  assert.deepEqual(r.made[0].words, ["r1", 8, "@use", "@database_mix", 0.2, 0.8, "@listen", 1]);
});

test("the longer of the bpatcher's args and patcherargs; @words accepted", () => {
  const r = made({ heard: ["r1", 2], args: ["r1", 2, "@plans", 3] });
  assert.deepEqual(r.made[0].words.slice(-2), ["@plans", 3]);
});

test("words that are no attribute are said and left out", () => {
  const r = made({ heard: ["r1", 2, "nonsense", "listen", 1] });
  assert.match(r.posts.join(""), /ignored nonsense/);
  assert.ok(r.made[0].words.join(" ").includes("@listen 1"));
});

test("an instance already there (the file saved after a load) is replaced in its place", () => {
  const r = made({ heard: ["r1", 2], old: true });
  assert.equal(r.removed.length, 1);
  assert.deepEqual(r.made[0].at, [5, 6]);
});

test("a wiring word that does not parse, or names nothing, is said", () => {
  const r = made({ heard: ["r1", 2], wiring: ["oops>x", "nobody:0>self:0"] });
  assert.equal(r.cords.length, 0);
  assert.match(r.posts.join(""), /oops>x is not/);
  assert.match(r.posts.join(""), /no object named nobody/);
});
