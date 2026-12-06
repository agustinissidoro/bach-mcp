/*
bachmcp.server.freesound.js
---------------------------
Node for Max ([node.script]): Freesound (https://freesound.org/docs/api/) without the Python hub.
It searches, keeps what it found in a small store, fetches previews into a cache and, when a
result is written to a file, the originals of the sounds it used. It never writes the analysis:
<playground>/databases/freesound.db is Python's alone (the freesound tool's preview analyses what the
recipe may use, with the core of bachmcp.database.mxo; recipes read it as audio_corpus.freesound()).
Previews fetched here are for listening; this script only reads freesound.db, so as never to remove
a preview analysed there (Python's own cache keeps those).

    <playground>/databases/freesound.db      the analysis: Python writes it, this script only reads it
    <playground>/freesound/search.db         what was found: name, tags, license, author,
                                             Freesound's descriptors, CLAP vector (laion_clap)
    <playground>/freesound/previews/<id>.mp3 the previews, a cache: the least used go first
                                             when it is over cache_size
    <playground>/freesound/<id>-<name>.<ext> the originals (author and license stay in search.db);
                                             never removed by the cache

The key and client id come from [audio] freesound_api_key / freesound_client_id of
bachmcp.local.toml (then bachmcp.toml) at the root of the package. The login (only needed for
originals) is kept in freesound_token.json there, the same file Python uses.

Messages in:

    playground <folder>               where everything goes (first)
    search <words ...> [@filter <filter ...>] [@sort <sort>] [@page_size <n>] [@page <n>]
           [@license <cc0 by nc sampling+ | all>] [@reverbness <false | true | any>]
                                      Freesound's search; @filter in its syntax: tag:metal
                                      duration:[0.5 TO 4] reverbness:false single_event:true
                                      pitch:[430 TO 450] ... @license: cc0 by (default)
                                      @reverbness: false (default: no reverby sounds, as
                                      Freesound's analysis flags them), true, any
    similar <id> | <512 numbers> [@filter ...] [@license ...] [@reverbness ...] [@page_size <n>]
                                      sounds like that one, or near that CLAP vector
                                      (LAION 630k-audioset-fusion: not our own CLAP models)
    info <id>                         one sound (from the store when it is there)
    preview <id ...>                  the previews into the cache (for listening: not analysed)
    original <id ...>                 the originals into freesound/ (needs the login); the runner's
                                      write fetches them itself (freesound.py), the same files
    forget <id ...>                   out of the store and the cache (originals stay); one analysed
                                      into freesound.db is refused (Python's)
    reverbness <false | true | any>   the default of @reverbness (false)
    license <cc0 by nc sampling+ | all>  the default of @license (cc0 by)
    clear_cache                       every preview out of the cache but those analysed in freesound.db
    cache_size <MB>                   the cache's limit (500 by default)
    login                             opens Freesound's authorization page (and sends its url)
    code <code or the whole url>      finishes the login with what that page shows
    usage                             today's requests, from Freesound (costs none)

Out of the outlet:

    results <dictionary>              {count, results: [{id, name, tags, license, username,
                                      duration, description, analysis, preview, original}]}
    sound <dictionary>                one sound, everything but its vector
    preview <id> <path>               in the cache
    original <id> <path>              in freesound/
    forgotten <id>
    login <url>                       open it, then send code <...>
    logged_in <username>
    usage <dictionary>                {minute: {num, limit}, day: {num, limit}} as Freesound says
    throttled <seconds>               Freesound said too many: waiting, then trying again
    error <message>

Outside Max: `node bachmcp.server.freesound.js <playground> <message> <args ...>` runs one message
and prints the same lines (dictionaries as JSON).
*/

"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

// node:sqlite is experimental in Max's Node (22): it works, but says so on every start.
const emitWarning = process.emitWarning;
process.emitWarning = (warning, ...rest) => {
    if (String(warning).includes("SQLite")) return;
    return emitWarning.call(process, warning, ...rest);
};
const { DatabaseSync } = require("node:sqlite");

let Max = null;
try { Max = require("max-api"); } catch (e) { /* outside Max: print instead */ }

const API = "https://freesound.org/apiv2";
const ROOT = path.resolve(__dirname, "..", "..");
const TOKEN_FILE = path.join(ROOT, "freesound_token.json");
const DEFAULT_REDIRECT = "https://freesound.org/home/app_permissions/permission_granted/";
const SPACE = "laion_clap";
const INFO = "id,name,tags,description,license,username,duration,samplerate,channels,bitdepth," +
             "type,filesize,avg_rating,num_downloads,created,url,previews";
// Freesound's analysis (Essentia, AudioCommons): none comes unless asked for by name.
const DESCRIPTORS = "pitch,pitch_var,pitch_confidence,note_midi,note_confidence,loudness,dynamic_range," +
                    "brightness,warmth,hardness,depth,roughness,sharpness,boominess,reverbness,inharmonicity," +
                    "spectral_centroid,spectral_flatness,log_attack_time,decay_strength,onset_count,bpm," +
                    "tonality,single_event,loopable";
const FIELDS = `${INFO},${DESCRIPTORS},sim_${SPACE}`;
const LICENSES = { cc0: "Creative Commons 0", by: "Attribution", nc: "Attribution NonCommercial",
                   "sampling+": "Sampling+" };
const MAX_TRIES = 3;

const state = {
    playground: "",
    store: null,          // search.db
    cacheMB: 500,
    reverbness: "false",  // @reverbness when a search does not say
    licenses: ["cc0", "by"],
    login: null,          // { verifier, state } between login and code
};


// ── Out ─────────────────────────────────────────────────────────────────── //

// Max quotes an atom with spaces in it, so words go out one by one; one() keeps a text whole (a path).
// Ids as Max sends them: atoms, or one symbol holding several.
function ids(args) {
    return args.flatMap(a => String(a).split(/\s+/)).filter(Boolean).map(Number).filter(n => Number.isInteger(n) && n > 0);
}

function one(text) {
    return { whole: String(text) };
}

function out(...atoms) {
    if (atoms.length === 2 && typeof atoms[1] === "object" && atoms[1] && atoms[1].whole === undefined) {
        if (Max) return Max.outlet(atoms[0], atoms[1]);   // a dictionary
        console.log(atoms[0] + " " + JSON.stringify(atoms[1], null, 1));
        return Promise.resolve();
    }
    atoms = atoms.flatMap(a => a && a.whole !== undefined ? [a.whole] : String(a).split(" ").filter(Boolean));
    if (Max) return Max.outlet(...atoms);
    console.log(atoms.join(" "));
    return Promise.resolve();
}

function fail(e) {
    return out("error", e && e.message ? e.message : String(e));
}


// ── Settings ────────────────────────────────────────────────────────────── //

// [audio] of bachmcp.local.toml, then bachmcp.toml: the first value found of each key.
function audioSettings() {
    const found = {};
    for (const name of ["bachmcp.local.toml", "bachmcp.toml"]) {
        const file = path.join(ROOT, name);
        if (!fs.existsSync(file)) continue;
        let section = "";
        for (const raw of fs.readFileSync(file, "utf8").split("\n")) {
            const line = raw.trim();
            const header = line.match(/^\[\s*([\w.-]+)\s*\]/);
            if (header) { section = header[1]; continue; }
            if (section !== "audio") continue;
            const kv = line.match(/^([\w-]+)\s*=\s*"((?:[^"\\]|\\.)*)"/);
            if (kv && !(kv[1] in found) && kv[2].trim()) found[kv[1]] = JSON.parse(`"${kv[2]}"`).trim();
        }
    }
    return found;
}

function key() {
    const k = audioSettings().freesound_api_key;
    if (!k) throw new Error("no Freesound key: [audio] freesound_api_key in bachmcp.local.toml (https://freesound.org/apiv2/apply)");
    return k;
}

function localPath(folder) {
    const max = String(folder).match(/^[^/:]+:(\/.*)$/);
    return path.resolve(max ? max[1] : String(folder).replace(/^~(?=\/|$)/, require("os").homedir()));
}


// ── The playground and the store ────────────────────────────────────────── //

function places() {
    if (!state.playground) throw new Error("no playground: send playground <folder> first");
    const base = path.join(state.playground, "freesound");
    return {
        base,
        previews: path.join(base, "previews"),
        originals: base,
        store: path.join(base, "search.db"),
        analysis: path.join(state.playground, "databases", "freesound.db"),
    };
}

async function setPlayground(...words) {
    const folder = localPath(words.join(" "));
    if (!fs.existsSync(folder)) return out("error", `no folder ${folder}`);
    if (state.store) state.store.close();
    state.playground = folder;
    const p = places();
    for (const dir of [p.previews, path.dirname(p.analysis)]) fs.mkdirSync(dir, { recursive: true });
    state.store = new DatabaseSync(p.store);
    state.store.exec(`
        PRAGMA busy_timeout=10000;
        PRAGMA journal_mode=DELETE;
        CREATE TABLE IF NOT EXISTS sounds(
            id INTEGER PRIMARY KEY, name TEXT, tags TEXT, description TEXT, license TEXT, username TEXT,
            duration REAL, samplerate REAL, channels INTEGER, type TEXT, filesize INTEGER, url TEXT,
            preview_url TEXT, analysis TEXT, clap BLOB, query TEXT, found TEXT,
            preview_path TEXT, used TEXT, original_path TEXT);
        CREATE TABLE IF NOT EXISTS requests(at REAL, kind TEXT);
    `);
    await out("playground", one(folder));
}

function now() {
    return new Date().toISOString();
}

function row(id) {
    return state.store.prepare("SELECT * FROM sounds WHERE id = ?").get(Number(id));
}

function remember(s, query) {
    const vector = s[`sim_${SPACE}`];
    const clap = Array.isArray(vector) ? Buffer.from(new Float32Array(vector).buffer) : null;
    const analysis = {};
    for (const k of DESCRIPTORS.split(",")) if (s[k] !== undefined && s[k] !== null) analysis[k] = s[k];
    if (typeof analysis.pitch === "number" && analysis.pitch > 0) {   // Hz, and in bach's units
        analysis.pitch_mc = Math.round(6900 + 1200 * Math.log2(analysis.pitch / 440));
    }
    if (typeof analysis.note_midi === "number") {   // Freesound names notes with A4 = 440: midicents only
        analysis.note_mc = Math.round(analysis.note_midi) * 100;
        delete analysis.note_midi;
    }
    const previews = s.previews || {};
    state.store.prepare(`
        INSERT INTO sounds(id, name, tags, description, license, username, duration, samplerate, channels,
                           type, filesize, url, preview_url, analysis, clap, query, found)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET name = excluded.name, tags = excluded.tags,
            description = excluded.description, license = excluded.license, analysis = excluded.analysis,
            preview_url = excluded.preview_url, clap = COALESCE(excluded.clap, sounds.clap)
    `).run(s.id, s.name || "", JSON.stringify(s.tags || []), s.description || "", licenseName(s.license),
           s.username || "", s.duration ?? null, s.samplerate ?? null, s.channels ?? null, s.type || "",
           s.filesize ?? null, s.url || "", previews["preview-hq-mp3"] || previews["preview-lq-mp3"] || "",
           JSON.stringify(analysis), clap, query || "", now());
    return short(row(s.id));
}

// Freesound gives the license as a URL: its name instead (Attribution, Creative Commons 0 ...).
function licenseName(url) {
    const u = String(url || "");
    if (/publicdomain\/zero/.test(u)) return "Creative Commons 0";
    if (/by-nc/.test(u)) return "Attribution NonCommercial";
    if (/sampling\+/.test(u)) return "Sampling+";
    if (/licenses\/by\//.test(u)) return "Attribution";
    return u;
}

// What the model and the patch read: everything but the vector.
function short(r, descriptionLength = 300) {
    if (!r) return null;
    return {
        id: r.id, name: r.name, tags: JSON.parse(r.tags || "[]"), license: r.license, username: r.username,
        duration: r.duration, description: (r.description || "").slice(0, descriptionLength),
        analysis: JSON.parse(r.analysis || "{}"), url: r.url,
        preview: r.preview_path || "", original: r.original_path || "",
    };
}


// ── Requests ────────────────────────────────────────────────────────────── //

function count(kind) {
    if (state.store) state.store.prepare("INSERT INTO requests(at, kind) VALUES(?, ?)").run(Date.now() / 1000, kind);
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

// One request to Freesound, waiting and trying again when it says too many (429).
async function request(url, { bearer = "", form = null, kind = "api", raw = false } = {}) {
    const headers = { "User-Agent": "bach-mcp" };
    if (bearer) headers.Authorization = `Bearer ${bearer}`;
    let body;
    if (form) {
        body = new URLSearchParams(form).toString();
        headers["Content-Type"] = "application/x-www-form-urlencoded";
    }
    for (let tries = 1; ; ++tries) {
        const res = await fetch(url, { method: form ? "POST" : "GET", headers, body });
        if (kind !== "file") count(kind);
        if (res.status === 429 && tries < MAX_TRIES) {
            const text = await res.text();
            const said = text.match(/(\d+)\s*seconds?/);
            const seconds = Number(res.headers.get("retry-after")) || (said ? Number(said[1]) : 60);
            if (seconds > 600) throw new Error(`Freesound: too many requests today (${text.slice(0, 200)})`);
            await out("throttled", seconds);
            await sleep(seconds * 1000);
            continue;
        }
        if (!res.ok) {
            const text = (await res.text()).slice(0, 300);
            throw new Error(`Freesound ${res.status}: ${text}`);
        }
        return raw ? Buffer.from(await res.arrayBuffer()) : res.json();
    }
}

// similar_to goes as it is: a vector with its commas and brackets encoded no longer fits in a URL
// Freesound takes (512 numbers, 4 decimals: about 3.5 kB as they are).
function apiUrl(route, params) {
    const q = new URLSearchParams();
    let raw = "";
    for (const [k, v] of Object.entries(params)) {
        if (v === undefined || v === null || v === "") continue;
        if (k === "similar_to") raw = `&similar_to=${v}`;
        else q.set(k, String(v));
    }
    q.set("token", key());
    return `${API}${route}?${q}${raw}`;
}


// ── Search ──────────────────────────────────────────────────────────────── //

// "metal plate @filter tag:metal duration:[0.5 TO 4] @sort score" → {words, filter, sort, ...}
function parseArgs(args) {
    const words = [], attrs = {};
    let at = null;
    for (const a of args.flatMap(x => String(x).split(/\s+/)).filter(Boolean)) {
        if (a.startsWith("@")) { at = a.slice(1).toLowerCase(); attrs[at] = []; continue; }
        (at ? attrs[at] : words).push(a);
    }
    const get = k => (attrs[k] || []).join(" ");
    return { words, filter: get("filter"), sort: get("sort"), pageSize: Number(get("page_size")) || 30,
             page: Number(get("page")) || 1,
             licenses: attrs.license ? attrs.license.map(l => l.toLowerCase()) : state.licenses,
             reverbness: attrs.reverbness ? get("reverbness").toLowerCase() : state.reverbness };
}

function licenseFilter(licenses) {
    if (licenses.includes("all")) return "";
    const names = licenses.map(l => LICENSES[l] || l).map(n => `"${n}"`);
    return names.length ? `license:(${names.join(" OR ")})` : "";
}

// A vector search asks for the ids only (the vector leaves no room in the URL for the fields), then
// for the sounds not in the store yet in a second request: two requests instead of one.
// reverbness:false unless the search says otherwise (any: no filter; the @filter's own reverbness wins).
function reverbFilter(value, filter = "") {
    const v = String(value).toLowerCase();
    if (/(^|\s)reverbness:/.test(filter) || v === "any" || v === "") return "";
    return `reverbness:${v === "true" || v === "1" ? "true" : "false"}`;
}

async function searchWith(params, a, query) {
    const filter = [a.filter, licenseFilter(a.licenses), reverbFilter(a.reverbness, a.filter)].filter(Boolean).join(" ");
    const pageSize = Math.max(1, Math.min(a.pageSize, 150));
    const byVector = String(params.similar_to || "").startsWith("[");
    const data = await request(apiUrl("/search/", {
        ...params, filter, fields: byVector ? "id" : FIELDS, page: a.page, page_size: pageSize,
    }));
    let found = data.results || [];
    if (byVector) {
        const missing = found.map(s => s.id).filter(id => !row(id));
        if (missing.length) {
            const more = await request(apiUrl("/search/", {
                filter: `id:(${missing.join(" OR ")})`, fields: FIELDS, page_size: missing.length,
            }));
            for (const s of more.results || []) remember(s, query);
        }
        found = found.map(s => row(s.id)).filter(Boolean);
    } else {
        found = found.map(s => { remember(s, query); return row(s.id); });
    }
    return out("results", { count: data.count || 0, page: a.page, results: found.map(r => short(r)) });
}

async function search(...args) {
    try {
        places();
        const a = parseArgs(args);
        if (!a.words.length && !a.filter) throw new Error("search needs words or @filter");
        await searchWith({ query: a.words.join(" "), sort: a.sort || "score" }, a, a.words.join(" "));
    } catch (e) { await fail(e); }
}

async function similar(...args) {
    try {
        places();
        const a = parseArgs(args);
        const numbers = a.words.map(Number);
        if (!numbers.length || numbers.some(Number.isNaN)) throw new Error("similar needs a sound id or a vector");
        const target = numbers.length === 1 ? String(Math.trunc(numbers[0])) : `[${numbers.map(n => +n.toFixed(4)).join(",")}]`;
        await searchWith({ similar_to: target, similarity_space: SPACE }, a,
                         numbers.length === 1 ? `similar ${target}` : "similar <vector>");
    } catch (e) { await fail(e); }
}

async function fetchSound(id) {
    let r = row(id);
    if (!r) {
        remember(await request(apiUrl(`/sounds/${Number(id)}/`, { fields: FIELDS })), "");
        r = row(id);
    }
    return r;
}

async function info(id) {
    try {
        places();
        await out("sound", short(await fetchSound(id), 4000));
    } catch (e) { await fail(e); }
}


// ── Previews, the cache, the analysis ───────────────────────────────────── //

// The files freesound.db holds (Python analysed them): read only, never written here.
function analysed() {
    const file = places().analysis;
    if (!fs.existsSync(file)) return new Set();
    let db;
    try {
        db = new DatabaseSync(file, { readOnly: true });
        return new Set(db.prepare("SELECT path FROM files").all().map(r => r.path));
    } catch (e) {
        return null;   // not readable now: nothing is removed
    } finally {
        if (db) db.close();
    }
}

function removable(file, held) {
    return held !== null && !held.has(file);
}

async function preview(...args) {
    try {
        const p = places();
        for (const id of ids(args)) {
            const r = await fetchSound(id);
            if (!r.preview_url) throw new Error(`${id} has no preview`);
            const file = path.join(p.previews, `${id}.mp3`);
            if (!fs.existsSync(file)) fs.writeFileSync(file, await request(r.preview_url, { kind: "file", raw: true }));
            state.store.prepare("UPDATE sounds SET preview_path = ?, used = ? WHERE id = ?").run(file, now(), id);
            await out("preview", id, one(file));
        }
        await trimCache(ids(args));
    } catch (e) { await fail(e); }
}

function cacheFiles() {
    return state.store.prepare("SELECT id, preview_path, used FROM sounds WHERE preview_path != '' ORDER BY used")
        .all().filter(r => fs.existsSync(r.preview_path))
        .map(r => ({ ...r, size: fs.statSync(r.preview_path).size }));
}

// The least used previews out until the cache is under its size (the ones just asked for stay, and
// those freesound.db holds: Python's cache removes them, with their analysis).
async function trimCache(keep = []) {
    const files = cacheFiles();
    const held = analysed();
    let total = files.reduce((n, f) => n + f.size, 0);
    for (const f of files) {
        if (total <= state.cacheMB * 1e6) break;
        if (keep.includes(f.id) || !removable(f.preview_path, held)) continue;
        fs.rmSync(f.preview_path, { force: true });
        state.store.prepare("UPDATE sounds SET preview_path = '' WHERE id = ?").run(f.id);
        total -= f.size;
    }
}

async function clearCache() {
    try {
        places();
        const held = analysed();
        const files = cacheFiles().filter(f => removable(f.preview_path, held));
        for (const f of files) {
            fs.rmSync(f.preview_path, { force: true });
            state.store.prepare("UPDATE sounds SET preview_path = '' WHERE id = ?").run(f.id);
        }
        await out("cleared", files.length);
    } catch (e) { await fail(e); }
}

async function forget(...args) {
    try {
        places();
        for (const id of ids(args)) {
            const r = row(id);
            if (!r) continue;
            const held = analysed();
            if (held === null || (r.preview_path && held.has(r.preview_path))) {
                await out("error", `forget ${id}: analysed into freesound.db (the recipe may use it): not removed`);
                continue;
            }
            if (r.preview_path && fs.existsSync(r.preview_path)) fs.rmSync(r.preview_path, { force: true });
            state.store.prepare("DELETE FROM sounds WHERE id = ?").run(id);
            await out("forgotten", id);
        }
    } catch (e) { await fail(e); }
}


// ── Originals: the login ────────────────────────────────────────────── //

function saveToken(token) {
    token.expires_at = Date.now() / 1000 + Number(token.expires_in || 86400) - 60;
    fs.writeFileSync(TOKEN_FILE, JSON.stringify(token, null, 2), { mode: 0o600 });
    return token;
}

async function tokenRequest(form) {
    const s = audioSettings();
    return saveToken(await request(`${API}/oauth2/access_token/`, {
        form: { ...form, client_id: s.freesound_client_id || "", client_secret: key() }, kind: "login",
    }));
}

async function accessToken() {
    let token;
    try { token = JSON.parse(fs.readFileSync(TOKEN_FILE, "utf8")); }
    catch (e) { throw new Error("not logged in to Freesound: send login"); }
    if (Date.now() / 1000 >= (token.expires_at || 0)) {
        try { token = await tokenRequest({ grant_type: "refresh_token", refresh_token: token.refresh_token }); }
        catch (e) { throw new Error("the Freesound login expired: send login again"); }
    }
    return token.access_token;
}

// PKCE (S256) and a random state, as Freesound asks of new credentials.
async function login() {
    try {
        const s = audioSettings();
        if (!s.freesound_client_id) throw new Error("the login needs [audio] freesound_client_id in bachmcp.local.toml");
        const verifier = crypto.randomBytes(48).toString("base64url");
        const st = crypto.randomBytes(12).toString("base64url");
        state.login = { verifier, state: st, redirect: s.freesound_redirect_uri || DEFAULT_REDIRECT };
        const challenge = crypto.createHash("sha256").update(verifier).digest("base64url");
        const url = `${API}/oauth2/authorize/?` + new URLSearchParams({
            client_id: s.freesound_client_id, response_type: "code", redirect_uri: state.login.redirect,
            code_challenge: challenge, code_challenge_method: "S256", state: st,
        });
        await out("login", one(url));
        if (process.platform === "darwin") require("child_process").spawn("open", [url], { stdio: "ignore", detached: true }).unref();
    } catch (e) { await fail(e); }
}

async function code(...words) {
    try {
        if (!state.login) throw new Error("send login first");
        let text = words.join("").trim();
        if (/^https?:/.test(text)) {
            const q = new URL(text).searchParams;
            if (q.get("error")) throw new Error(`Freesound answered ${q.get("error")}: access was not granted`);
            if (q.get("state") && q.get("state") !== state.login.state) throw new Error("that url is not this login's: send login again");
            text = q.get("code") || "";
        }
        await tokenRequest({ grant_type: "authorization_code", code: text, code_verifier: state.login.verifier,
                             redirect_uri: state.login.redirect });
        state.login = null;
        const me = await request(`${API}/me/`, { bearer: await accessToken() });
        await out("logged_in", me.username || "?");
    } catch (e) { await fail(e); }
}

function safe(name) {
    return String(name).replace(/[^\w\-. ]/g, "_").trim().slice(0, 100);
}

async function original(...args) {
    try {
        const p = places();
        for (const id of ids(args)) {
            const r = await fetchSound(id);
            if (r.original_path && fs.existsSync(r.original_path)) { await out("original", id, one(r.original_path)); continue; }
            let name = safe(`${id}-${r.name}`);
            if (!path.extname(name) && r.type) name += "." + r.type;
            const file = path.join(p.originals, name);
            const data = await request(`${API}/sounds/${id}/download/`, { bearer: await accessToken(), kind: "download", raw: true });
            fs.writeFileSync(file, data);
            state.store.prepare("UPDATE sounds SET original_path = ?, used = ? WHERE id = ?").run(file, now(), id);
            await out("original", id, one(file));   // not analysed: its preview stands for it in freesound.db
        }
    } catch (e) { await fail(e); }
}

async function usage() {
    try {
        const u = await request(apiUrl("/usage/", {}), { kind: "usage" });
        const c = u.current || u;
        await out("usage", { minute: c.burst || null, day: c.sustained || null });
    } catch (e) { await fail(e); }
}


// ── Starting ────────────────────────────────────────────────────────────── //

const handlers = {
    playground: setPlayground, search, similar, info, preview, original, forget,
    clear_cache: clearCache, login, code, usage,
    reverbness: value => { state.reverbness = String(value).toLowerCase(); return out("reverbness", state.reverbness); },
    license: (...names) => { state.licenses = names.map(n => String(n).toLowerCase()); return out("license", ...state.licenses); },
    cache_size: async mb => { state.cacheMB = Math.max(1, Number(mb) || 500); try { places(); await trimCache(); } catch (e) { /* no playground yet */ } },
};

if (Max) {
    for (const [name, fn] of Object.entries(handlers)) Max.addHandler(name, fn);
} else if (require.main === module) {
    const [folder, command, ...args] = process.argv.slice(2);
    (async () => {
        if (!folder || !command || !handlers[command]) {
            return out("error", `use: node bachmcp.server.freesound.js <playground> <${Object.keys(handlers).join("|")}> <args ...>`);
        }
        await setPlayground(folder);
        if (command === "code") {   // the login's verifier lives between two runs only in Max: keep it in a file
            const saved = path.join(places().base, ".login.json");
            if (fs.existsSync(saved)) state.login = JSON.parse(fs.readFileSync(saved, "utf8"));
            fs.rmSync(saved, { force: true });
        }
        await handlers[command](...args);
        if (command === "login" && state.login) {
            fs.writeFileSync(path.join(places().base, ".login.json"), JSON.stringify(state.login), { mode: 0o600 });
        }
        state.store.close();
    })();
}

module.exports = { parseArgs, licenseFilter, reverbFilter, licenseName, audioSettings, setPlayground, trimCache, state };   // for the tests
