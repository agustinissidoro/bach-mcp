/*
bachmcp.overview.v8ui.js — the package overview (v8ui).

Create it as [v8ui bachmcp.overview.v8ui.js]. It scans the package every time it
loads (and on "scan"), so adding, renaming or removing a patch changes the page
without touching the patch:

  Tutorials   every .maxpat under <package>/extras/, one section per folder
              (folders and files are ordered by their number prefix: "01-...").
              The title is the file name without its number; the description is
              the first comment of the patch (the one nearest its top left).
  Objects     every bachmcp object: the externals (externals/*.mxo), the
              abstractions (patchers/*.maxpat), the help patches (help/*.maxhelp),
              and the names in interfaces/bachmcp-obj-qlookup.json, with their
              digest from there.

Click a tutorial to open it; click an object to open its help patch; "ref" opens
its reference page. "rescan" reads the package again.

Out: load <path>      (-> [pcontrol])   open a patch
     refer <object>   (-> [s max])      open an object's reference page
The box grows to fit its content, so the patcher window scrolls.

Messages in: scan, bang (same), root <path> (use this package folder instead of
looking for it above this patch).
*/

autowatch = 1;
inlets = 1;
outlets = 1;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

setinletassist(0, "scan, root <package folder>");
setoutletassist(0, "load <path> (to pcontrol), refer <object> (to s max)");

const thePatcher = this.patcher;
const jsthis = this;
const FONT = "Arial";
const PAD = 14;
const GAP = 14;
const HEAD = 30;     // section header height
const LINE = 14;     // description line height
const TITLE_ROW = 20;
const TWO_COLUMNS_FROM = 760;

const COLOR = {
  panel: [0.725, 0.725, 0.725, 1],
  hover: [0.62, 0.64, 0.7, 1],
  text: [0.08, 0.08, 0.08, 1],
  muted: [0.33, 0.33, 0.33, 1],
  accent: [0.2, 0.3, 0.7, 1],
  chip: [0.84, 0.84, 0.84, 1],
  chipOff: [0.78, 0.78, 0.78, 1],
  warn: [0.7, 0.1, 0.1, 1],
};

let rootOverride = "";
let model = { root: "", tutorials: [], objects: [], problems: [] };
let hits = [];
let hover = -1;

// ── Files ─────────────────────────────────────────────────────────────── //

function slash(p) { return String(p).replace(/\\/g, "/"); }
slash.local = 1;

function join(a, b) { return a.replace(/\/+$/, "") + "/" + b; }
join.local = 1;

function dirname(p) {
  const i = p.lastIndexOf("/");
  return i > 0 ? p.slice(0, i) : p;
}
dirname.local = 1;

/** "Macintosh HD:/Users/me/x" (Max style) -> "/Users/me/x"; other paths as they are. */
function posix(p) {
  p = slash(p);
  const m = p.match(/^[^/:]+:(\/.*)$/);
  return m ? m[1] : p;
}
posix.local = 1;

function exists(p) {
  try {
    const f = new File(p, "read");
    const ok = f.isopen;
    if (ok) f.close();
    return !!ok;
  } catch (e) { return false; }
}
exists.local = 1;

/** The entries of a folder: [{ name, dir }], sorted by name. */
function ls(dir) {
  const out = [];
  try {
    const f = new Folder(dir);
    while (!f.end) {
      if (f.filename && f.filename.charAt(0) !== ".") {
        out.push({ name: f.filename, dir: f.filetype === "fold" });
      }
      f.next();
    }
    f.close();
  } catch (e) { /* no such folder */ }
  return out;
}
ls.local = 1;

function readJSON(p) {
  try {
    const d = new Dict();
    d.import_json(p);
    const t = d.stringify();
    d.freepeer();
    return JSON.parse(t);
  } catch (e) { return null; }
}
readJSON.local = 1;

/** The package folder: the nearest folder above this patch holding package-info.json. */
function findRoot() {
  if (rootOverride) return rootOverride;
  let here = "";
  try { here = posix(thePatcher.filepath || ""); } catch (e) { /* unsaved */ }
  let p = here ? dirname(here) : "";
  for (let i = 0; i < 8 && p && p !== "/"; i++) {
    if (exists(join(p, "package-info.json"))) return p;
    p = dirname(p);
  }
  return "";
}
findRoot.local = 1;

// ── Names ─────────────────────────────────────────────────────────────── //

/** "03-generating a score" -> { order: 3, label: "03", title: "Generating a score" } */
function titled(name) {
  const base = name.replace(/\.(maxpat|maxhelp|mxo)$/i, "");
  const m = base.match(/^(\d+)[\s._-]+(.*)$/);
  const num = m ? m[1] : "";
  let title = (m ? m[2] : base).trim();
  title = title.charAt(0).toUpperCase() + title.slice(1);
  return { order: m ? parseInt(m[1], 10) : 1e9, label: num, title };
}
titled.local = 1;

function byOrder(a, b) {
  if (a.order !== b.order) return a.order - b.order;
  return a.title.localeCompare(b.title);
}
byOrder.local = 1;

// ── Scan ──────────────────────────────────────────────────────────────── //

/**
 * What a patch says about itself, as one line: a comment that starts with
 * "overview:" (what follows it), else the first comment (nearest the top left).
 */
function describe(file) {
  const json = readJSON(file);
  if (!json || !json.patcher || !json.patcher.boxes) return "";
  let best = null;
  for (const entry of json.patcher.boxes) {
    const b = entry.box;
    if (!b || b.maxclass !== "comment" || !b.text || !String(b.text).trim()) continue;
    const text = String(b.text);
    const said = text.match(/^\s*overview\s*:\s*([\s\S]*)$/i);
    if (said) return said[1].replace(/\s+/g, " ").trim();
    const r = b.patching_rect || [0, 0];
    const key = r[1] * 4 + r[0];
    if (!best || key < best.key) best = { key, text };
  }
  if (!best) return "";
  return best.text.replace(/\s+/g, " ").trim();
}
describe.local = 1;

function scanTutorials(root, self, problems) {
  const extras = join(root, "extras");
  const sections = [];

  function visit(dir, rel, depth) {
    const files = [];
    const folders = [];
    for (const e of ls(dir)) {
      if (e.dir) folders.push(e.name);
      else if (/\.maxpat$/i.test(e.name) && slash(join(dir, e.name)) !== self) files.push(e.name);
    }
    if (files.length) {
      const t = rel ? titled(rel.split("/").pop()) : { order: -1, label: "", title: "General" };
      sections.push({
        order: t.order, title: t.title, label: t.label,
        items: files.map((name) => {
          const ti = titled(name);
          const path = join(dir, name);
          let description = "";
          try { description = describe(path); } catch (e) { problems.push(name + ": " + e); }
          return { order: ti.order, label: ti.label, title: ti.title, description, path };
        }).sort(byOrder),
      });
    }
    if (depth < 3) folders.forEach((f) => visit(join(dir, f), rel ? rel + "/" + f : f, depth + 1));
  }

  // each folder directly under extras/ is a package of tutorials: look inside it
  for (const e of ls(extras)) {
    if (e.dir) visit(join(extras, e.name), "", 0);
  }
  // patches loose in extras/ itself
  visit(extras, "", 3);
  // sections inside a package folder are named by their own folder
  return sections.sort(byOrder);
}
scanTutorials.local = 1;

function scanObjects(root) {
  const byName = {};
  const get = (n) => (byName[n] || (byName[n] = { name: n, kind: "", digest: "", help: "", ref: false }));

  for (const e of ls(join(root, "externals"))) {
    if (/\.mxo$/i.test(e.name)) { const o = get(e.name.replace(/\.mxo$/i, "")); o.kind = "external"; }
  }
  for (const e of ls(join(root, "patchers"))) {
    if (/\.maxpat$/i.test(e.name)) { const o = get(e.name.replace(/\.maxpat$/i, "")); o.kind = "abstraction"; }
  }
  for (const e of ls(join(root, "help"))) {
    if (/\.maxhelp$/i.test(e.name)) get(e.name.replace(/\.maxhelp$/i, "")).help = join(join(root, "help"), e.name);
  }
  const refDir = join(root, "docs/refpages");
  for (const folder of ls(refDir)) {
    if (!folder.dir) continue;
    for (const e of ls(join(refDir, folder.name))) {
      if (/\.maxref\.xml$/i.test(e.name)) get(e.name.replace(/\.maxref\.xml$/i, "")).ref = true;
    }
  }
  const lookup = readJSON(join(root, "interfaces/bachmcp-obj-qlookup.json"));
  if (lookup) {
    for (const n of Object.keys(lookup)) {
      const o = get(n);
      o.digest = (lookup[n] && lookup[n].digest) || "";
    }
  }
  // only what is a bachmcp object: the help file of something else would be noise
  return Object.keys(byName)
    .map((n) => byName[n])
    .filter((o) => o.kind || o.digest || o.ref)
    .sort((a, b) => a.name.localeCompare(b.name));
}
scanObjects.local = 1;

function scan() {
  const problems = [];
  const root = findRoot();
  if (!root) {
    model = { root: "", tutorials: [], objects: [], problems: ["package folder not found (no package-info.json above this patch): send [root <folder>]"] };
  } else {
    let self = "";
    try { self = slash(posix(thePatcher.filepath || "")); } catch (e) { /* unsaved */ }
    let tutorials = [];
    let objects = [];
    try { tutorials = scanTutorials(root, self, problems); } catch (e) { problems.push("tutorials: " + e); }
    try { objects = scanObjects(root); } catch (e) { problems.push("objects: " + e); }
    model = { root, tutorials, objects, problems };
  }
  hover = -1;
  mgraphics.redraw();
}

function bang() { scan(); }
function root(...path) { rootOverride = posix(path.join(" ")); scan(); }

// ── Layout and drawing ────────────────────────────────────────────────── //

/** Cut text to fit `width` in at most `maxLines` lines (ending in an ellipsis). */
function fit(text, width, maxLines) {
  const g = mgraphics;
  const words = text.split(" ");
  const lines = [];
  let line = "";
  for (let i = 0; i < words.length; i++) {
    const next = line ? line + " " + words[i] : words[i];
    if (g.text_measure(next)[0] <= width || !line) { line = next; continue; }
    lines.push(line);
    line = words[i];
    if (lines.length === maxLines) break;
  }
  if (lines.length < maxLines && line) lines.push(line);
  const consumed = lines.join(" ").length;
  if (consumed < text.length) {
    let last = lines[lines.length - 1];
    while (last.length > 1 && g.text_measure(last + "…")[0] > width) last = last.slice(0, -1);
    lines[lines.length - 1] = last.replace(/[\s.,;:]+$/, "") + "…";
  }
  return lines;
}
fit.local = 1;

function paint() {
  const g = mgraphics;
  const [w] = g.size;
  hits = [];
  g.select_font_face(FONT);

  const two = w >= TWO_COLUMNS_FROM;
  const colW = two ? (w - 2 * PAD - GAP) / 2 : w - 2 * PAD;
  const leftX = PAD;
  const rightX = two ? PAD + colW + GAP : PAD;

  let y = PAD;
  const noteAt = y;

  if (model.problems.length) {
    g.set_font_size(11);
    g.set_source_rgba(...COLOR.warn);
    for (const p of model.problems) {
      g.move_to(PAD, y + 11);
      g.show_text(fit(p, w - 2 * PAD, 1)[0]);
      y += 16;
    }
    y += 4;
  }
  const top = y;

  // ── Tutorials
  y = sectionTitle(g, "Tutorials", model.tutorials.reduce((n, s) => n + s.items.length, 0), leftX, y, colW);
  for (const section of model.tutorials) {
    y = paintSection(g, section, leftX, y, colW);
  }
  if (!model.tutorials.length) y = emptyNote(g, "Nothing in extras/ yet.", leftX, y);
  const leftEnd = y;

  // ── Objects
  y = two ? top : leftEnd + GAP;
  y = sectionTitle(g, "Objects", model.objects.length, rightX, y, colW);
  y = paintObjects(g, rightX, y, colW);
  if (!model.objects.length) y = emptyNote(g, "No objects found.", rightX, y);
  const end = Math.max(two ? leftEnd : 0, y) + PAD;

  fitBox(end, noteAt);
}

function sectionTitle(g, text, count, x, y, w) {
  g.set_font_size(18);
  g.set_source_rgba(...COLOR.text);
  g.move_to(x, y + 18);
  g.show_text(text);
  const tw = g.text_measure(text)[0];
  g.set_font_size(11);
  g.set_source_rgba(...COLOR.muted);
  g.move_to(x + tw + 8, y + 18);
  g.show_text(count + "");
  // rescan: once, at the top right of the first title
  if (!hits.some((h) => h.action === "scan")) {
    g.set_font_size(10);
    const lw = g.text_measure("rescan")[0] + 14;
    chip(g, "rescan", x + w - lw, y, lw, 20, true, { action: "scan" });
  }
  return y + 32;
}
sectionTitle.local = 1;

function emptyNote(g, text, x, y) {
  g.set_font_size(12);
  g.set_source_rgba(...COLOR.muted);
  g.move_to(x, y + 14);
  g.show_text(text);
  return y + 24;
}
emptyNote.local = 1;

function chip(g, label, x, y, w, h, on, hit) {
  g.set_font_size(10);
  g.set_source_rgba(...(on ? COLOR.chip : COLOR.chipOff));
  g.rectangle_rounded(x, y, w, h, 5, 5);
  g.fill();
  g.set_source_rgba(...(on ? COLOR.text : [0.5, 0.5, 0.5, 1]));
  g.move_to(x + 7, y + h - 6);
  g.show_text(label);
  if (on && hit) hits.push({ x, y, w, h, ...hit });
}
chip.local = 1;

function paintSection(g, section, x, y, w) {
  // heights first, so the panel can be drawn behind
  g.set_font_size(11);
  const rows = section.items.map((it) => {
    const label = it.label ? 26 : 0;
    const lines = it.description ? fit(it.description, w - 2 * PAD - label, 2) : [];
    return { it, lines, h: TITLE_ROW + lines.length * LINE + 6 };
  });
  const total = HEAD + rows.reduce((n, r) => n + r.h, 0) + 6;

  g.set_source_rgba(...COLOR.panel);
  g.rectangle_rounded(x, y, w, total, 8, 8);
  g.fill();

  g.set_font_size(13);
  g.set_source_rgba(...COLOR.text);
  g.move_to(x + PAD, y + 20);
  g.show_text((section.label ? section.label + "   " : "") + section.title);

  let ry = y + HEAD;
  for (const r of rows) {
    const index = hits.length;
    const over = index === hover;
    if (over) {
      g.set_source_rgba(...COLOR.hover);
      g.rectangle_rounded(x + 4, ry, w - 8, r.h - 2, 5, 5);
      g.fill();
    }
    let tx = x + PAD;
    if (r.it.label) {
      g.set_font_size(11);
      g.set_source_rgba(...COLOR.muted);
      g.move_to(tx, ry + 14);
      g.show_text(r.it.label);
      tx += 26;
    }
    g.set_font_size(13);
    g.set_source_rgba(...(over ? COLOR.text : COLOR.accent));
    g.move_to(tx, ry + 14);
    g.show_text(r.it.title);
    g.set_font_size(11);
    g.set_source_rgba(...COLOR.muted);
    r.lines.forEach((ln, i) => { g.move_to(tx, ry + TITLE_ROW + 9 + i * LINE); g.show_text(ln); });
    hits.push({ x: x + 4, y: ry, w: w - 8, h: r.h - 2, action: "load", arg: r.it.path });
    ry += r.h;
  }
  return y + total + 10;
}
paintSection.local = 1;

function paintObjects(g, x, y, w) {
  g.set_font_size(11);
  const rows = model.objects.map((o) => ({
    o, lines: o.digest ? fit(o.digest, w - 2 * PAD - 120, 2) : [],
  })).map((r) => ({ ...r, h: Math.max(TITLE_ROW + 4, TITLE_ROW + r.lines.length * LINE) + 4 }));
  const total = 8 + rows.reduce((n, r) => n + r.h, 0);

  g.set_source_rgba(...COLOR.panel);
  g.rectangle_rounded(x, y, w, total, 8, 8);
  g.fill();

  let ry = y + 4;
  for (const r of rows) {
    const o = r.o;
    const index = hits.length;
    const over = index === hover && o.help;
    if (over) {
      g.set_source_rgba(...COLOR.hover);
      g.rectangle_rounded(x + 4, ry, w - 8, r.h - 2, 5, 5);
      g.fill();
    }
    g.set_font_size(13);
    g.set_source_rgba(...(o.help ? (over ? COLOR.text : COLOR.accent) : COLOR.muted));
    g.move_to(x + PAD, ry + 15);
    g.show_text(o.name);
    g.set_font_size(11);
    g.set_source_rgba(...COLOR.muted);
    r.lines.forEach((ln, i) => { g.move_to(x + PAD, ry + TITLE_ROW + 9 + i * LINE); g.show_text(ln); });

    if (o.help) hits.push({ x: x + 4, y: ry, w: w - 130, h: r.h - 2, action: "load", arg: o.help });
    // chips at the right: kind, ref
    const cx = x + w - 100;
    g.set_font_size(10);
    g.set_source_rgba(...COLOR.muted);
    g.move_to(cx - 78, ry + 14);
    g.show_text(o.kind || "ui");
    chip(g, "ref", cx + 24, ry + 3, 30, 18, o.ref, { action: "refer", arg: o.name });
    chip(g, "help", cx + 58, ry + 3, 34, 18, !!o.help, { action: "load", arg: o.help });
    ry += r.h;
  }
  return y + total + 10;
}
paintObjects.local = 1;

let lastHeight = 0;
function fitBox(height) {
  height = Math.ceil(height);
  if (height === lastHeight) return;
  lastHeight = height;
  const r = box.rect;
  if (r && Math.abs((r[3] - r[1]) - height) > 0.5) {
    // out of the draw call
    new Task(() => { const q = box.rect; box.rect = [q[0], q[1], q[2], q[1] + height]; }, jsthis).schedule(0);
  }
}
fitBox.local = 1;

// ── Mouse ─────────────────────────────────────────────────────────────── //

function hitAt(x, y) {
  // chips were pushed after their row: the last match is the innermost one
  for (let i = hits.length - 1; i >= 0; i--) {
    const h = hits[i];
    if (x >= h.x && x <= h.x + h.w && y >= h.y && y <= h.y + h.h) return i;
  }
  return -1;
}
hitAt.local = 1;

function onidle(x, y) {
  const i = hitAt(x, y);
  if (i !== hover) { hover = i; mgraphics.redraw(); }
}
function onidleout() {
  if (hover !== -1) { hover = -1; mgraphics.redraw(); }
}

function onclick(x, y) {
  const i = hitAt(x, y);
  if (i < 0) return;
  const h = hits[i];
  if (h.action === "scan") scan();
  else if (h.action === "load" && h.arg) outlet(0, "load", h.arg);
  else if (h.action === "refer" && h.arg) outlet(0, "refer", h.arg);
}

function onresize() { mgraphics.redraw(); }

