/*
bachmcp.server.playground.js
---------------------
Node for Max ([node.script]): makes sure a playground folder is there, with

    <path>/algorithms
    <path>/scores
    <path>/prompts
    <path>/gen
    <path>/recipes
    <path>/databases
    <path>/extensions          the user's extensions (<name>.py or <name>/extension.py), found when
                               the server starts (py/bach_mcp/audio_processing/extensions.py)
    <path>/context             everything the model reads:
    <path>/context/skills      the skill files the model's skill is built from (<name>.md)
    <path>/context/docs        reference docs, in folders (<folder>/.../<name>.md)
    <path>/context/profiles    the skills and doc folders of each profile (<name>.json)

Every folder of context is recursive: skills, docs and profiles may sit in subfolders.
And these files, made when missing:

    <path>/context/skills/core-algorithmic.md
                               a copy of the package's skill (py/bach_mcp/prompt/BACH_SKILL.md)
    <path>/context/skills/core-electronic.md
                               a copy of the sound skill (py/bach_mcp/prompt/GEN_SKILL.md): gen~,
                               for synth and fx instances
    <path>/context/skills/core-sound-design.md
                               a copy of the buffer skill (py/bach_mcp/prompt/BUFFER_SKILL.md)
    <path>/context/skills/quantizer.md
                               a copy of the quantizer skill (py/bach_mcp/prompt/QUANTIZER_SKILL.md)
    <path>/context/docs/...    a copy of each of the package's docs (py/bach_mcp/prompt/docs/...)
    <path>/context/profiles/minimal-algorithmic-composer.json
                               {"skills": ["core-algorithmic"], "docs": ["instruments"]}
    <path>/context/profiles/minimal-electronic-composer.json
                               {"skills": ["core-electronic"], "docs": []}
    <path>/context/profiles/minimal-sound-designer.json
                               {"skills": ["core-sound-design"], "docs": []}
                               profiles are made only when missing; a minimal-algorithmic-composer.json
                               that is still the old default ({"skills": ["core-algorithmic"]}) gets its "docs"
    <path>/extensions/_template.py
                               a copy of the package's extension template (py/bach_mcp/extensions/_template.py),
                               recorded in .copied.json as "../extensions/_template.py"

A copy of a package file stays in step with the package as long as the user has not
edited it: <path>/context/.copied.json keeps a sha256 of each copy as it was made (by its
path inside context), and a copy that still has it is replaced when the package's file
changes. An edited copy is the user's and is never touched; deleting it brings back the
package's. A copy made before .copied.json existed is recorded once it equals the package's.

A playground of the old layout (<path>/skills, <path>/skills/profiles) is moved into
context once: each file goes where it belongs unless one is already there (then it stays
where it was), .copied.json is carried over, the old .compiled files are dropped.

The same rules as py/bach_mcp/tools/playground.py, which the hub runs at set_playground.

    script start <path>

Whatever is missing is created, the folder itself included. The package's files are
found from where this script is (<package>/javascript/server_utilities).

Out of the outlet, once it is done:

    "playground found at: "          everything was already there
    "playground created at" <path>   something was missing and is there now
    error <message>         it could not be made (a file in the way, no permission)

Outside Max, `node bachmcp.server.playground.js <path>` prints the same messages.
*/

"use strict";

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

let Max = null;
try { Max = require("max-api"); } catch (e) { /* outside Max: print instead */ }

const CONTEXT = "context";
const SKILLS = path.join(CONTEXT, "skills");
const DOCS = path.join(CONTEXT, "docs");
const PROFILES_DIR = path.join(CONTEXT, "profiles");
const EXTENSIONS = "extensions";
const FOLDERS = ["algorithms", "scores", "prompts", "gen", "recipes", "databases", EXTENSIONS, CONTEXT, SKILLS, DOCS, PROFILES_DIR];
const PROMPT = path.join(__dirname, "..", "..", "py", "bach_mcp", "prompt");
const PACKAGE_DOCS = path.join(PROMPT, "docs");
// [the package's skill, its copy in the playground]; the docs are added by copies()
const CORES = [
    [path.join(PROMPT, "BACH_SKILL.md"), path.join(SKILLS, "core-algorithmic.md")],
    [path.join(PROMPT, "GEN_SKILL.md"), path.join(SKILLS, "core-electronic.md")],
    [path.join(PROMPT, "QUANTIZER_SKILL.md"), path.join(SKILLS, "quantizer.md")],
    [path.join(PROMPT, "BUFFER_SKILL.md"), path.join(SKILLS, "core-sound-design.md")],
    [path.join(PROMPT, "..", "extensions", "_template.py"), path.join(EXTENSIONS, "_template.py")],
];
const COPIED = path.join(CONTEXT, ".copied.json");  // {path inside context: sha256 of the copy as it was made}
// [a profile, what it holds, its old default (brought up to date) or null]
const PROFILES = [
    [path.join(PROFILES_DIR, "minimal-algorithmic-composer.json"), { skills: ["core-algorithmic"], docs: ["instruments"] },
     { skills: ["core-algorithmic"] }],
    [path.join(PROFILES_DIR, "minimal-electronic-composer.json"), { skills: ["core-electronic"], docs: [] }, null],
    [path.join(PROFILES_DIR, "minimal-sound-designer.json"), { skills: ["core-sound-design"], docs: [] }, null],
];
const OLD_SKILLS = "skills";  // the old layout: <path>/skills, <path>/skills/profiles

// Max quotes an atom with spaces in it, so a message is words; the path stays one atom.
function out(...atoms) {
    if (Max) return Max.outlet(...atoms);
    console.log(atoms.join(" "));
    return Promise.resolve();
}

// Max sends paths as "Macintosh HD:/Users/...": keep the part after the volume.
function localPath(folder) {
    const max = folder.match(/^[^/:]+:(\/.*)$/);
    return path.resolve(max ? max[1] : folder);
}

function sha256(file) {
    return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

function readRecord(file) {
    try {
        const record = JSON.parse(fs.readFileSync(file, "utf8"));
        return record && typeof record === "object" && !Array.isArray(record) ? record : {};
    } catch (e) {
        return {};
    }
}

// Keys sorted, two spaces, a final newline: the same text as playground.py writes.
function writeRecord(file, record) {
    const sorted = {};
    for (const key of Object.keys(record).sort()) sorted[key] = record[key];
    return fs.promises.writeFile(file, JSON.stringify(sorted, null, 2) + "\n");
}

function isFolder(dir) {
    return fs.existsSync(dir) && fs.statSync(dir).isDirectory();
}

// The docs under a folder, at any depth: [key, path], .md files, not README.md, not hidden (docs.py doc_paths).
function docPaths(root) {
    const found = [];
    const walk = (dir) => {
        if (!isFolder(dir)) return;
        const entries = fs.readdirSync(dir, { withFileTypes: true }).filter(e => !e.name.startsWith("."));
        for (const e of entries.filter(e => e.isFile()).map(e => e.name).sort()) {
            if (e.endsWith(".md") && e.toLowerCase() !== "readme.md") {
                const file = path.join(dir, e);
                found.push([path.relative(root, file).slice(0, -3).split(path.sep).join("/"), file]);
            }
        }
        for (const d of entries.filter(e => e.isDirectory()).map(e => e.name).sort()) walk(path.join(dir, d));
    };
    walk(root);
    return found;
}

// [the package's file, its copy inside the playground]: the core skills, the extension template, then every doc.
function copies() {
    return [...CORES, ...docPaths(PACKAGE_DOCS).map(([key, file]) => [file, path.join(DOCS, ...key.split("/")) + ".md"])];
}

function sameJson(file, value) {
    try { return JSON.stringify(JSON.parse(fs.readFileSync(file, "utf8"))) === JSON.stringify(value); }
    catch (e) { return false; }
}

// <root>/skills (old layout) into <root>/context; returns how many files moved.
async function moveOldLayout(root) {
    const old = path.join(root, OLD_SKILLS);
    if (!isFolder(old)) return 0;
    let moved = 0;
    const oldRecord = readRecord(path.join(old, ".copied.json"));
    if (Object.keys(oldRecord).length) {
        const recordFile = path.join(root, COPIED);
        const record = readRecord(recordFile);
        for (const [name, sha] of Object.entries(oldRecord)) {  // keyed by file name, now by the path inside context
            if (!(`skills/${name}` in record)) record[`skills/${name}`] = sha;
        }
        await writeRecord(recordFile, record);
    }
    for (const dropped of [".copied.json", ".compiled.md", ".DS_Store"]) {
        if (fs.existsSync(path.join(old, dropped))) await fs.promises.rm(path.join(old, dropped));
    }
    if (isFolder(path.join(old, ".compiled"))) await fs.promises.rm(path.join(old, ".compiled"), { recursive: true });
    for (const [source, target] of [[path.join(old, "profiles"), path.join(root, PROFILES_DIR)], [old, path.join(root, SKILLS)]]) {
        if (!isFolder(source)) continue;
        for (const name of fs.readdirSync(source).sort()) {
            if (source === old && name === "profiles") continue;
            if (name === ".DS_Store") { await fs.promises.rm(path.join(source, name)); continue; }
            if (fs.existsSync(path.join(target, name))) continue;  // its place is taken: it stays where it was
            await fs.promises.rename(path.join(source, name), path.join(target, name));
            moved++;
        }
        if (!fs.readdirSync(source).length) await fs.promises.rmdir(source);
    }
    if (isFolder(old) && !fs.readdirSync(old).length) await fs.promises.rmdir(old);
    return moved;
}

async function playground(folder) {
    try {
        if (!folder) throw new Error("use: script start <path>");
        const root = localPath(folder);
        const dirs = [root, ...FOLDERS.map(name => path.join(root, name))];
        for (const dir of dirs) {
            if (fs.existsSync(dir) && !isFolder(dir)) throw new Error(`${dir} is a file, not a folder`);
        }
        const missing = dirs.filter(dir => !isFolder(dir));
        for (const dir of missing) await fs.promises.mkdir(dir, { recursive: true });
        let made = missing.length;
        made += await moveOldLayout(root);
        const recordFile = path.join(root, COPIED);
        const record = readRecord(recordFile);
        const before = JSON.stringify(record);
        for (const [source, copy] of copies()) {
            const target = path.join(root, copy);
            const key = path.relative(CONTEXT, copy).split(path.sep).join("/");  // "skills/core-algorithmic.md", "docs/..."
            if (!fs.existsSync(source)) throw new Error(`the package's file is not at ${source}`);
            const shipped = sha256(source);
            if (fs.existsSync(target)) {
                const current = sha256(target);
                if (current === shipped) { record[key] = shipped; continue; }  // in step
                if (record[key] !== current) continue;  // edited by the user, or of unknown origin: theirs
            }
            await fs.promises.mkdir(path.dirname(target), { recursive: true });
            await fs.promises.copyFile(source, target);
            record[key] = shipped;
            made++;
        }
        if (JSON.stringify(record) !== before) await writeRecord(recordFile, record);
        for (const [file, content, oldDefault] of PROFILES) {
            const profile = path.join(root, file);
            if (fs.existsSync(profile) && !(oldDefault && sameJson(profile, oldDefault))) continue;
            await fs.promises.writeFile(profile, JSON.stringify(content, null, 2) + "\n");
            made++;
        }
        if (made) await out("playground created at", root);
        else await out("playground found at: ");
    } catch (e) {
        process.exitCode = 1;
        await out("error", ...e.message.split(" "));
    }
}

playground(process.argv.slice(2).join(" "));
