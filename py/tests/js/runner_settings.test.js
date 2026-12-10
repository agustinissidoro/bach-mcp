// The runner tells the hub its settings: "<name> runner_settings ..." to [r bachmcp.server.s]
// (the chat page's settings view), once it has a name, coalesced, and on report_settings.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { load } = require("./maxmock.js");

const GENERATOR = `// climbs
const params = { times: { type: "slider", range: [1, 16], value: 4 } };
function produce(p) { const s = score(); const v = s.voice("Flute"); for (let i = 0; i < p.times; i++) v.note(i * 100, 6000 + i * 100, 100); return s; }`;

function file(text) {
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "bachmcp-settings-")), "my climb.js");
  fs.writeFileSync(f, text);
  return f;
}

/** What went to the server, as {name, settings} per line (the algorithm's file is the rest of the line). */
function told(runner) {
  return runner.named.filter(([to]) => to === "bachmcp.server.s").map(([, name, what, ...atoms]) => {
    assert.equal(what, "runner_settings");
    const settings = {};
    for (let i = 0; i < atoms.length; i += 2) {
      if (atoms[i] === "algorithm") { settings.algorithm = atoms.slice(i + 1).join(" "); break; }
      settings[atoms[i]] = atoms[i + 1];
    }
    return { name, settings };
  });
}

test("nothing is told before the instance has a name", () => {
  const runner = load("bachmcp.runner.js", { args: ["generator"] });
  runner.send("bypass", 1);
  runner.send("report_settings");
  runner.flush();
  assert.deepEqual(told(runner), []);
});

test("set_name, a load and a change are told, changes close together once", () => {
  const runner = load("bachmcp.runner.js", { args: ["transformer"] });
  runner.send("set_name", "t1");
  runner.send("load", file(GENERATOR.replace("produce(p)", "transform(source, p)")));
  runner.send("source_mode", 0);
  runner.send("snap", 1);
  runner.flush();
  const lines = told(runner);
  assert.equal(lines.length, 1, "coalesced: one line for everything that came together");
  assert.equal(lines[0].name, "t1");
  assert.deepEqual(lines[0].settings, {
    type: "transformer", auto_dump: 1, bypass: 0, snap: 1, source_mode: 0, process_only_selection: 0,
    dump_selection_only: 1, dump_replacesel: 1, involutive: 0, verbose: 0, watch: 1, preset: 0,
    algorithm: "my climb.js",
  });
  runner.send("auto_dump", 0);
  runner.flush();
  assert.equal(told(runner).length, 2);
  assert.equal(told(runner)[1].settings.auto_dump, 0);
});

test("report_settings tells them now, and a type change is told", () => {
  const runner = load("bachmcp.runner.js", { args: ["generator"] });
  runner.send("set_name", "g1");
  runner.flush();
  runner.send("report_settings");
  assert.equal(told(runner).length, 2, "at once, without waiting for a flush");
  runner.send("type", "selector");
  runner.flush();
  assert.equal(told(runner).at(-1).settings.type, "selector");
  assert.equal(told(runner).at(-1).settings.algorithm, "none");
});
