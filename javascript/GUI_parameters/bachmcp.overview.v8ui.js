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

Click a tutorial to open it; click an object to open its help patch. A search box ([textedit])
filters the page as you type; two pages, Tutorials and Objects; chips
narrow the objects by kind; a section header folds its list; the wheel scrolls.
The box keeps its size: the content scrolls inside it.

Out: load <path>      (-> [pcontrol])   open a patch
     refer <object>   (-> [s max])      open an object's reference page
     clear            (-> [textedit])   the "x" in the search field

Messages in: scan, bang (same), root <path> (use this package folder instead of
looking for it above this patch), filter <words...> (search; none = show all).
*/

autowatch = 1;
inlets = 1;
outlets = 1;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

setinletassist(0, "scan, root <package folder>");
setoutletassist(0, "load <path> (to pcontrol), refer <object> (to s max), clear (to the search field)");

const thePatcher = this.patcher;
const jsthis = this;
const FONT = "Arial";
const PAD = 14;
const GAP = 14;
const HEAD = 30;     // section header height
const LINE = 14;     // description line height
const TITLE_ROW = 20;
const TOP = 40;      // the fixed strip: the two pages and the chips (the title, description and search field are objects of the patch, above this one)
const SCROLLBAR = 8;
const ROW_CULL = 60;   // rows this far outside the window are not drawn

const COLOR = {
  bg: [0.80, 0.80, 0.82, 1],
  panel: [0.89, 0.89, 0.91, 1],
  head: [0.70, 0.70, 0.74, 1],
  hover: [0.78, 0.82, 0.95, 1],
  text: [0.08, 0.08, 0.10, 1],
  muted: [0.38, 0.38, 0.42, 1],
  accent: [0.15, 0.27, 0.72, 1],
  chip: [0.97, 0.97, 0.98, 1],
  chipOn: [0.15, 0.27, 0.72, 1],
  chipOff: [0.82, 0.82, 0.85, 1],
  mark: [1.0, 0.86, 0.35, 0.8],
  warn: [0.7, 0.1, 0.1, 1],
};

let rootOverride = "";
let model = { root: "", tutorials: [], objects: [], problems: [] };
let hits = [];
let hover = -1;
let query = "";          // the search words, lower case
let terms = [];
let tab = "tutorials";   // tutorials | objects (two pages)
let kindFilter = "";     // "" | external | abstraction | ui
let scroll = 0;
let headerMode = false;
let thumb = null;        // the scrollbar thumb: { y, h, most, room }
let dragging = null;     // while the thumb is held: { y, scroll }
let contentHeight = 0;
const unfolded = {};     // section title -> true when opened (every one starts folded)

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

/** UTF-8 bytes -> string (the files are read as bytes: a [dict] import complains about patches). */
function utf8(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length;) {
    const c = bytes[i++] & 255;
    if (c < 0x80) s += String.fromCharCode(c);
    else if (c >= 0xc0 && c < 0xe0) s += String.fromCharCode(((c & 31) << 6) | (bytes[i++] & 63));
    else if (c >= 0xe0 && c < 0xf0) { s += String.fromCharCode(((c & 15) << 12) | ((bytes[i] & 63) << 6) | (bytes[i + 1] & 63)); i += 2; }
    else if (c >= 0xf0) {
      const cp = ((c & 7) << 18) | ((bytes[i] & 63) << 12) | ((bytes[i + 1] & 63) << 6) | (bytes[i + 2] & 63);
      i += 3;
      s += String.fromCharCode(0xd800 + ((cp - 0x10000) >> 10), 0xdc00 + ((cp - 0x10000) & 1023));
    }
  }
  return s;
}
utf8.local = 1;

/** A JSON file as an object; null when it cannot be read or is not JSON (never a console error). */
function readJSON(p) {
  try {
    const f = new File(p, "read");
    if (!f.isopen) return null;
    const bytes = [];
    while (f.position < f.eof) {
      const chunk = f.readbytes(Math.min(16384, f.eof - f.position));
      if (!chunk || !chunk.length) break;
      for (let i = 0; i < chunk.length; i++) bytes.push(chunk[i]);
    }
    f.close();
    return JSON.parse(utf8(bytes));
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

// ── Search ────────────────────────────────────────────────────────────── //

function filter(...words) {
  query = words.join(" ").toLowerCase().trim();
  terms = query ? query.split(/\s+/) : [];
  scroll = target = 0;
  mgraphics.redraw();
}

function matches(...fields) {
  if (!terms.length) return true;
  const hay = fields.join(" ").toLowerCase();
  return terms.every((t) => hay.indexOf(t) >= 0);
}
matches.local = 1;

function visibleTutorials() {
  const out = [];
  for (const s of model.tutorials) {
    const items = s.items.filter((it) => matches(it.title, it.description, s.title));
    if (items.length) out.push({ section: s, items });
  }
  return out;
}
visibleTutorials.local = 1;

function visibleObjects() {
  return model.objects.filter((o) =>
    (!kindFilter || (o.kind || "ui") === kindFilter) &&
    matches(o.name, o.digest, o.kind));
}
visibleObjects.local = 1;

// ── Layout and drawing ────────────────────────────────────────────────── //

/** Cut text to fit `width` in at most `maxLines` lines (ending in an ellipsis). */
const fitCache = {};
function fit(text, width, maxLines) {
  const key = maxLines + "|" + Math.round(width) + "|" + text;
  return fitCache[key] || (fitCache[key] = fitNow(text, width, maxLines));
}
fit.local = 1;

function fitNow(text, width, maxLines) {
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
fitNow.local = 1;

/** Text with the search words marked behind it. */
function marked(g, text, x, y, size) {
  g.set_font_size(size);
  if (terms.length) {
    const low = text.toLowerCase();
    g.set_source_rgba(...COLOR.mark);
    for (const t of terms) {
      const at = low.indexOf(t);
      if (at < 0) continue;
      const px = x + g.text_measure(text.slice(0, at))[0];
      g.rectangle_rounded(px - 1, y - size, g.text_measure(text.slice(at, at + t.length))[0] + 2, size + 4, 2, 2);
      g.fill();
    }
  }
}
marked.local = 1;

function paint() {
  const g = mgraphics;
  const [w, h] = g.size;
  hits = [];
  headerMode = false;
  g.select_font_face(FONT);

  g.set_source_rgba(...COLOR.bg);
  g.rectangle(0, 0, w, h);
  g.fill();

  const tutorials = visibleTutorials();
  const objects = visibleObjects();
  const nTut = tutorials.reduce((n, s) => n + s.items.length, 0);
  const wantT = tab === "tutorials";
  const wantO = !wantT;
  const colW = w - 2 * PAD - SCROLLBAR;
  const leftX = PAD;

  // the body, scrolled; the header is painted over its top edge afterwards
  let y = TOP + PAD - scroll;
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
  let end = y;

  if (wantT) {
    for (const s of tutorials) y = paintSection(g, s, leftX, y, colW);
    if (!nTut) y = emptyNote(g, query ? "No tutorial matches." + (objects.length ? " Try the Objects page." : "") : "Nothing in extras/ yet.", leftX, y);
  } else {
    y = paintObjects(g, objects, leftX, y, colW);
    if (!objects.length) y = emptyNote(g, query || kindFilter ? "No object matches." + (nTut ? " Try the Tutorials page." : "") : "No objects found.", leftX, y);
  }
  end = y + PAD;

  contentHeight = end + scroll - TOP;
  const view = h - TOP;
  const most = Math.max(0, contentHeight - view);
  if (scroll > most) { scroll = target = most; }
  if (most > 0) {
    const bar = Math.max(24, view * view / contentHeight);
    const by = TOP + (view - bar) * (scroll / most);
    thumb = { y: by, h: bar, most, room: view - bar };
    g.set_source_rgba(0.3, 0.3, 0.35, dragging ? 0.75 : 0.45);
    g.rectangle_rounded(w - SCROLLBAR - 2, by, SCROLLBAR, bar, 4, 4);
    g.fill();
  } else {
    thumb = null;
  }

  paintHeader(g, w, nTut, objects.length);
}

function paintHeader(g, w, nTut, nObj) {
  headerMode = true;
  g.set_source_rgba(...COLOR.head);
  g.rectangle(0, 0, w, TOP);
  g.fill();
  g.set_source_rgba(0.45, 0.45, 0.5, 1);
  g.rectangle(0, TOP - 1, w, 1);
  g.fill();

  // the two pages
  const ty = 8;
  let x = PAD;
  const tabs = [["tutorials", "Tutorials", nTut], ["objects", "Objects", nObj]];
  for (const t of tabs) {
    x += 6 + chip(g, t[1] + "  " + t[2], x, ty, 24, tab === t[0], { action: "tab", arg: t[0] });
  }
  if (query) {
    x += 10;
    x += 6 + chip(g, "clear search: " + query, x, ty, 24, false, { action: "clear" });
  }
  // object filters, on the right of the Objects page
  if (tab === "objects") {
    const filters = [["", "all kinds"], ["external", "external"], ["abstraction", "abstraction"], ["ui", "ui"]];
    const widths = filters.map((f) => chip(g, f[1], 0, -100, 24, false));
    const fw = widths.reduce((a, b) => a + b + 4, 0) - 4;
    let fx = w - PAD - fw;
    filters.forEach((f, i) => {
      chip(g, f[1], fx, ty, 24, kindFilter === f[0], { action: "kind", arg: f[0] });
      fx += widths[i] + 4;
    });
  }
}
paintHeader.local = 1;

function emptyNote(g, text, x, y) {
  g.set_font_size(12);
  g.set_source_rgba(...COLOR.muted);
  g.move_to(x, y + 14);
  g.show_text(text);
  return y + 24;
}
emptyNote.local = 1;

/** A rounded label; returns its width. y < 0 only measures. `on` = lit (a selected tab / filter). */
function chip(g, label, x, y, h, on, hit, tabLike) {
  g.set_font_size(11);
  const w = g.text_measure(label)[0] + 18;
  if (y < 0) return w;
  const over = hit && hits.length === hover;
  g.set_source_rgba(...(on ? COLOR.chipOn : (over ? COLOR.hover : COLOR.chipOff)));
  g.rectangle_rounded(x, y, w, h, h / 2, h / 2);
  g.fill();
  g.set_source_rgba(...(on ? [1, 1, 1, 1] : COLOR.text));
  g.move_to(x + 9, y + h - 7);
  g.show_text(label);
  if (hit) hits.push({ x, y, w, h, header: headerMode, ...hit });
  return w;
}
chip.local = 1;

function chevron(g, x, y, open) {
  g.set_source_rgba(...COLOR.muted);
  if (open) { g.move_to(x, y - 3); g.line_to(x + 8, y - 3); g.line_to(x + 4, y + 3); }
  else { g.move_to(x + 1, y - 6); g.line_to(x + 1, y + 4); g.line_to(x + 7, y - 1); }
  g.close_path();
  g.fill();
}
chevron.local = 1;

function paintSection(g, entry, x, y, w) {
  const section = entry.section;
  const open = terms.length > 0 || !!unfolded[section.title];
  g.set_font_size(11);
  const rows = open ? entry.items.map((it) => {
    const label = it.label ? 26 : 0;
    const lines = it.description ? fit(it.description, w - 2 * PAD - label, 2) : [];
    return { it, lines, h: TITLE_ROW + lines.length * LINE + 6 };
  }) : [];
  const total = HEAD + rows.reduce((n, r) => n + r.h, 0) + (open ? 6 : 0);

  g.set_source_rgba(...COLOR.panel);
  g.rectangle_rounded(x, y, w, total, 8, 8);
  g.fill();

  const headIndex = hits.length;
  if (headIndex === hover) {
    g.set_source_rgba(...COLOR.hover);
    g.rectangle_rounded(x + 4, y + 3, w - 8, HEAD - 6, 5, 5);
    g.fill();
  }
  chevron(g, x + PAD - 2, y + 15, open);
  g.set_font_size(13);
  g.set_source_rgba(...COLOR.text);
  g.move_to(x + PAD + 14, y + 20);
  g.show_text((section.label ? section.label + "   " : "") + section.title);
  g.set_font_size(11);
  g.set_source_rgba(...COLOR.muted);
  const cnt = entry.items.length + "";
  g.move_to(x + w - PAD - g.text_measure(cnt)[0], y + 20);
  g.show_text(cnt);
  hits.push({ x: x + 4, y: y + 3, w: w - 8, h: HEAD - 6, action: "fold", arg: section.title });

  let ry = y + HEAD;
  const [, vh] = g.size;
  for (const r of rows) {
    if (ry + r.h < TOP - ROW_CULL || ry > vh + ROW_CULL) { ry += r.h; continue; }
    const over = hits.length === hover;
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
    marked(g, r.it.title, tx, ry + 14, 13);
    g.set_source_rgba(...COLOR.accent);
    g.move_to(tx, ry + 14);
    g.show_text(r.it.title);
    g.set_font_size(11);
    g.set_source_rgba(...COLOR.muted);
    r.lines.forEach((ln, i) => { g.move_to(tx, ry + TITLE_ROW + 9 + i * LINE); g.show_text(ln); });
    // the arrow that says "opens"
    if (over) {
      g.set_font_size(13);
      g.set_source_rgba(...COLOR.accent);
      g.move_to(x + w - PAD - 12, ry + 14);
      g.show_text("→");
    }
    hits.push({ x: x + 4, y: ry, w: w - 8, h: r.h - 2, action: "load", arg: r.it.path });
    ry += r.h;
  }
  return y + total + 10;
}
paintSection.local = 1;

function paintObjects(g, list, x, y, w) {
  if (!list.length) return y;
  g.set_font_size(11);
  const rows = list.map((o) => ({
    o, lines: o.digest ? fit(o.digest, w - 2 * PAD - 100, 2) : [],
  })).map((r) => ({ ...r, h: Math.max(TITLE_ROW + 4, TITLE_ROW + r.lines.length * LINE) + 4 }));
  const total = 8 + rows.reduce((n, r) => n + r.h, 0);

  g.set_source_rgba(...COLOR.panel);
  g.rectangle_rounded(x, y, w, total, 8, 8);
  g.fill();

  let ry = y + 4;
  const [, vh] = g.size;
  for (const r of rows) {
    if (ry + r.h < TOP - ROW_CULL || ry > vh + ROW_CULL) { ry += r.h; continue; }
    const o = r.o;
    const over = hits.length === hover && o.help;
    if (over) {
      g.set_source_rgba(...COLOR.hover);
      g.rectangle_rounded(x + 4, ry, w - 8, r.h - 2, 5, 5);
      g.fill();
    }
    marked(g, o.name, x + PAD, ry + 15, 13);
    g.set_source_rgba(...(o.help ? COLOR.accent : COLOR.muted));
    g.move_to(x + PAD, ry + 15);
    g.show_text(o.name);
    g.set_font_size(11);
    g.set_source_rgba(...COLOR.muted);
    r.lines.forEach((ln, i) => { g.move_to(x + PAD, ry + TITLE_ROW + 9 + i * LINE); g.show_text(ln); });

    // the row opens the help patch; the kind sits at the right
    hits.push({ x: x + 4, y: ry, w: w - 8, h: r.h - 2, action: o.help ? "load" : "", arg: o.help });
    g.set_font_size(10);
    g.set_source_rgba(...COLOR.muted);
    const kind = o.kind || "ui";
    g.move_to(x + w - PAD - g.text_measure(kind)[0], ry + 15);
    g.show_text(kind);
    ry += r.h;
  }
  return y + total + 10;
}
paintObjects.local = 1;

// ── Mouse ─────────────────────────────────────────────────────────────── //

function hitAt(x, y) {
  // chips were pushed after their row: the last match is the innermost one;
  // the header is fixed over the scrolled body, so each only answers in its own area
  const inHeader = y < TOP;
  for (let i = hits.length - 1; i >= 0; i--) {
    const h = hits[i];
    if (Boolean(h.header) !== inHeader) continue;
    if (x >= h.x && x <= h.x + h.w && y >= h.y && y <= h.y + h.h) return i;
  }
  return -1;
}
hitAt.local = 1;

function onidle(x, y) {
  const i = hitAt(x, y);
  const live = i >= 0 && hits[i].action ? i : -1;
  if (live !== hover) { hover = live; mgraphics.redraw(); }
}
function onidleout() {
  if (hover !== -1) { hover = -1; mgraphics.redraw(); }
}

function onclick(x, y) {
  const [w] = mgraphics.size;
  dragging = null;
  if (thumb && x >= w - SCROLLBAR - 10 && y >= TOP) {
    glide.cancel();
    if (y >= thumb.y && y <= thumb.y + thumb.h) dragging = { y, scroll };
    else {   // the track: a page up or down
      const [, h] = mgraphics.size;
      scroll = target = Math.min(thumb.most, Math.max(0, scroll + (y < thumb.y ? -1 : 1) * (h - TOP) * 0.9));
    }
    mgraphics.redraw();
    return;
  }
  const i = hitAt(x, y);
  if (i < 0) return;
  const h = hits[i];
  if (h.action === "scan") scan();
  else if (h.action === "load" && h.arg) outlet(0, "load", h.arg);
  else if (h.action === "refer" && h.arg) outlet(0, "refer", h.arg);
  else if (h.action === "fold") { unfolded[h.arg] = !unfolded[h.arg]; mgraphics.redraw(); }
  else if (h.action === "tab") { tab = h.arg; scroll = target = 0; mgraphics.redraw(); }
  else if (h.action === "kind") { kindFilter = h.arg; scroll = target = 0; mgraphics.redraw(); }
  else if (h.action === "clear") { outlet(0, "clear"); filter(); }
}

// the wheel sets where to scroll to; the view eases there (about 60 frames a second)
let target = 0;
const glide = new Task(() => {
  const d = target - scroll;
  if (Math.abs(d) < 0.5) { scroll = target; mgraphics.redraw(); return; }
  scroll += d * 0.3;
  mgraphics.redraw();
  glide.schedule(16);
}, jsthis);

function ondrag(x, y, button) {
  if (!dragging) return;
  if (!button) { dragging = null; mgraphics.redraw(); return; }
  if (thumb && thumb.room > 0) {
    scroll = target = Math.min(thumb.most, Math.max(0, dragging.scroll + (y - dragging.y) * thumb.most / thumb.room));
    mgraphics.redraw();
  }
}

function onwheel(x, y, dx, dy) {
  const [, h] = mgraphics.size;
  const most = Math.max(0, contentHeight - (h - TOP));
  target = Math.min(most, Math.max(0, target - dy * 45));
  glide.cancel();
  glide.schedule(0);
}

function onresize() { mgraphics.redraw(); }
