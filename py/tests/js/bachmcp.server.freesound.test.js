// bachmcp.server.freesound.js: messages read, licenses named, the cache kept under its size.
// Run: node --test "py/tests/js/*.test.js". No request goes to Freesound.
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const fsjs = require("../../../javascript/server_utilities/bachmcp.server.freesound.js");

test("search words, then attributes; a vector sent as one symbol is split", () => {
  const a = fsjs.parseArgs(["metal", "plate", "@filter", "tag:metal", "duration:[0.5", "TO", "4]", "@page_size", 5]);
  assert.deepEqual(a.words, ["metal", "plate"]);
  assert.equal(a.filter, "tag:metal duration:[0.5 TO 4]");
  assert.equal(a.pageSize, 5);
  assert.deepEqual(a.licenses, ["cc0", "by"]);
  assert.deepEqual(fsjs.parseArgs(["0.1 -0.2 0.3"]).words, ["0.1", "-0.2", "0.3"]);
});

test("licenses: CC0 and BY by default, all lifts the filter", () => {
  assert.equal(fsjs.licenseFilter(["cc0", "by"]), 'license:("Creative Commons 0" OR "Attribution")');
  assert.equal(fsjs.licenseFilter(["all"]), "");
  assert.equal(fsjs.licenseName("http://creativecommons.org/licenses/by-nc/4.0/"), "Attribution NonCommercial");
  assert.equal(fsjs.licenseName("https://creativecommons.org/publicdomain/zero/1.0/"), "Creative Commons 0");
  assert.equal(fsjs.licenseName("http://creativecommons.org/licenses/by/3.0/"), "Attribution");
});

test("reverbness: false unless the search says otherwise", () => {
  assert.equal(fsjs.parseArgs(["rain"]).reverbness, "false");
  assert.equal(fsjs.reverbFilter("false"), "reverbness:false");
  assert.equal(fsjs.reverbFilter("true"), "reverbness:true");
  assert.equal(fsjs.reverbFilter("any"), "");
  assert.equal(fsjs.reverbFilter("false", "tag:rain reverbness:true"), "");   // the @filter's own wins
  assert.equal(fsjs.parseArgs(["rain", "@reverbness", "any"]).reverbness, "any");
});

test("the cache drops the least used previews, never one freesound.db holds, and says nothing to bachmcp.database", async () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "bachmcp-freesound-"));
  const said = [];
  const log = console.log;
  console.log = line => said.push(line);
  try {
    await fsjs.setPlayground(root);
    const store = fsjs.state.store;
    const previews = path.join(root, "freesound", "previews");
    for (const [id, used] of [[1, "2026-01-02"], [2, "2026-01-01"], [3, "2026-01-03"], [4, "2026-01-01"]]) {
      const file = path.join(previews, `${id}.mp3`);
      fs.writeFileSync(file, Buffer.alloc(400000));
      store.prepare("INSERT INTO sounds(id, preview_path, used) VALUES(?, ?, ?)").run(id, file, used);
    }
    // Python analysed 4.mp3 into freesound.db: it stays, however old
    const { DatabaseSync } = require("node:sqlite");
    const analysis = new DatabaseSync(path.join(root, "databases", "freesound.db"));
    analysis.exec("CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT)");
    analysis.prepare("INSERT INTO files(path) VALUES(?)").run(path.join(previews, "4.mp3"));
    analysis.close();
    fsjs.state.cacheMB = 1.3;   // 1.6 MB in it: the oldest one not analysed goes
    await fsjs.trimCache();
    assert.deepEqual(fs.readdirSync(previews).sort(), ["1.mp3", "3.mp3", "4.mp3"]);
    assert.ok(!said.some(l => String(l).startsWith("database")));
    store.close();
  } finally {
    console.log = log;
    fs.rmSync(root, { recursive: true, force: true });
  }
});
