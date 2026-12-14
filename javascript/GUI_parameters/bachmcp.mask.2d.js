/*
bachmcp.mask.2d.js — 2d masks painted, stacked as fields: each a weight 0..1 over time and up an axis (pitch, azimuth, elevation, frequency, distance,
amount, vowel, or your own) (v8ui).

Create it as [bachmcp.mask.2d <names...>] (init/bachmcp-objectmappings.txt) or [v8ui bachmcp.mask.2d.js <names...>];
its box must not ignore clicks. Each mask is of kind "field" (py/bach_mcp/audio_processing/library/
audio_mask.py). A recipe reads one as ac.mask("<name>"). [bachmcp.mask.1d] is the same box, the
same code (bachmcp.gui.mask.js), with 1 dimension: this file and bachmcp.mask.1d.js differ in
this comment and the DIMS line only.

Messages (bachmcp.gui.mask.js, Masks.route):
  mask <name> [<axis>] ...  (pitch by default)
  <name> <verb> <args...>  to that mask only                          e.g. violin clear, cello gradient
  <verb> <args...>         to every mask                              e.g. clear
  verbs: clear, fill <0..1>, invert, gradient [<from> <to> [<start_ms> <end_ms>]], noise <amount> [<seed>],
         feather <cells>, shift <ms> [wrap|cut|hold], about <words...>, remove, bang;
         y_axis <preset> | y_axis <name> <unit> <low> <high> [log] | y_axis <name> labels <label> ... [rows <n>] (A E I O U: equal steps) | y_axis <name> stops <v|label=v> ... [at <p> ...] [unit <u>] [rows <n>]; to one mask only: name <new name>
  playhead <ms> (-1 hides it), keypress <ascii> (from [key] → [prepend keypress]: [ ] size, { } soften / sharpen, over the box)

The mouse, on the lane under it, and the keys held with it:
  drag          add            option-drag   subtract            shift-drag   blur
  wheel         brush size     shift-wheel   sharpen (up) / soften (down)    cmd-wheel   strength

Out: dictionary <name>, nothing else: one Max dictionary, a dictionary inside it for each mask by its
  name, after every change (a stroke let go, a message). -> [bachmcp.shmdict <instance>]: those are the
  buffer instance's masks, read by every run when it starts. What each drives, the prompt says by its name.
  Nothing is sent on reopening, and nothing needs to be: the masks travel with the recipe ("masks" in
  recipes/<instance>.json, kept there by the runner). Send them again only to change them.

Attributes (Inspector, @ in the box, or as messages), of the whole box:
  length <ms> (30000)  resolution <ms a cell> (50)
  radius <px> (24)  strength <0..1> (0.10)  hardness <0..1> (0.5)
  show_grid 0|1 (0, the grid and its times)  grid_unit <ms> (1000)  grid_color  bgcolor  lanecolor  color
  textcolor (r g b a)  show_name 0|1 (1)  frame <px> (3)

Saved with the patch (the masks, and the attributes); it sends nothing on reopening.
*/

autowatch = 1;
inlets = 1;
outlets = 1;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

setinletassist(0, "mask <name> [<axis>], <name> <verb> (one mask), <verb> (every mask): clear, fill, invert, gradient, noise, feather, shift, range, log, y_axis, about, remove, bang; attributes; playhead, keypress");
setoutletassist(0, "dictionary <name>: every mask, a dictionary each (to bachmcp.shmdict <instance>)");

const gui = (() => {
  try {
    return require("bachmcp.gui.mask.js");
  } catch (e) {
    return null;
  }
})();
if (!gui) post("bachmcp.mask.*: cannot load bachmcp.gui.mask.js; the GUI_parameters folder must be in Max's search path\n");

const DIMS = 2;   // the one line [bachmcp.mask.1d] and [bachmcp.mask.2d] differ in (a test holds them to it)
const NAME = `bachmcp.mask.${DIMS}d`;
const names = [];
for (let i = 1; i < jsarguments.length && !String(jsarguments[i]).startsWith("@"); i++) names.push(String(jsarguments[i]));
var masks = gui ? new gui.Masks(names, DIMS) : null;
const out = new Dict();
let ready = false;   // nothing is sent while the patch restores the box; a moment after loading, it is
const settle = new Task(() => { ready = true; });
settle.schedule(100);

/** After a change (changes: what the module says changed): every mask out, one dictionary. */
function emit(changes) {
  if (!ready || !masks || !changes || !changes.length) return;
  out.clear();
  out.parse(JSON.stringify(masks.dict()));
  outlet(0, "dictionary", out.name);
}
emit.local = 1;

function attempt(fn) {
  if (!masks) return;
  try {
    emit(fn());
  } catch (e) {
    post(`${NAME}: ${e.message}\n`);
  }
  mgraphics.redraw();
}
attempt.local = 1;

// ── Attributes ──────────────────────────────────────────────────────────── //
// each a var (the getter reads it) and a setter that gives it to the masks

const ATTRIBUTES = [
  ["length", { type: "float", default: 30000, label: "Length (ms)", category: "Mask" }],
  ["resolution", { type: "float", default: 50, label: "Resolution (ms a cell)", category: "Mask" }],
  ["radius", { type: "float", default: 24, label: "Brush size (px)", category: "Brush" }],
  ["strength", { type: "float", default: 0.1, min: 0, max: 1, label: "Brush strength", category: "Brush" }],
  ["hardness", { type: "float", default: 0.5, min: 0, max: 1, label: "Brush hardness", category: "Brush" }],
  ["show_grid", { type: "long", style: "onoff", default: 0, label: "Show grid and times", category: "Look" }],
  ["grid_unit", { type: "float", default: 1000, label: "Grid unit (ms)", category: "Look" }],
  ["grid_color", { style: "rgba", default: [1, 1, 1, 0.12], label: "Grid color", category: "Look" }],
  ["bgcolor", { style: "rgba", default: [0, 0, 0, 1], label: "Background (frame) color", category: "Look" }],
  ["lanecolor", { style: "rgba", default: [0.13, 0.13, 0.14, 1], label: "Empty color", category: "Look" }],
  ["color", { style: "rgba", default: [1, 1, 1, 1], label: "Painted color", category: "Look" }],
  ["textcolor", { style: "rgba", default: [1, 1, 1, 0.55], label: "Brush and playhead color", category: "Look" }],
  ["show_name", { type: "long", style: "onoff", default: 1, label: "Show names", category: "Look" }],
  ["frame", { type: "float", default: 3, label: "Frame (px)", category: "Look" }],
];

var length = 30000, resolution = 50, radius = 24, strength = 0.1, hardness = 0.5, show_grid = 0, grid_unit = 1000,
  grid_color = [1, 1, 1, 0.12], bgcolor = [0, 0, 0, 1], lanecolor = [0.13, 0.13, 0.14, 1], color = [1, 1, 1, 1],
  textcolor = [1, 1, 1, 0.55], show_name = 1, frame = 3;

/** The attribute's var, as the masks hold it. */
function sync() {
  if (!masks) return;
  const L = masks.look;
  length = masks.length; resolution = masks.resolution;
  radius = masks.radius; strength = masks.strength; hardness = masks.hardness;
  show_grid = L.show_grid; grid_unit = L.grid_unit; grid_color = L.grid_color; bgcolor = L.bgcolor;
  lanecolor = L.lanecolor; color = L.color; textcolor = L.textcolor; show_name = L.show_name; frame = L.frame;
}
sync.local = 1;

function setAttribute(key, a) {
  attempt(() => masks.set(key, a));
  sync();
}
setAttribute.local = 1;

function set_length(...a) { setAttribute("length", a); }
function set_resolution(...a) { setAttribute("resolution", a); }
function set_radius(...a) { setAttribute("radius", a); }
function set_strength(...a) { setAttribute("strength", a); }
function set_hardness(...a) { setAttribute("hardness", a); }
function set_show_grid(...a) { setAttribute("show_grid", a); }
function set_grid_unit(...a) { setAttribute("grid_unit", a); }
function set_grid_color(...a) { setAttribute("grid_color", a); }
function set_bgcolor(...a) { setAttribute("bgcolor", a); }
function set_lanecolor(...a) { setAttribute("lanecolor", a); }
function set_color(...a) { setAttribute("color", a); }
function set_textcolor(...a) { setAttribute("textcolor", a); }
function set_show_name(...a) { setAttribute("show_name", a); }
function set_frame(...a) { setAttribute("frame", a); }

for (const [attr, options] of ATTRIBUTES) {
  declareattribute(attr, Object.assign({ setter: `set_${attr}`, embed: 1, paint: 1 }, options));
}

// ── Messages ────────────────────────────────────────────────────────────── //

/** mask <name> ...: a new mask for each name. */
function mask(...a) { attempt(() => masks.route("mask", a)); }

/** bang: every mask out. */
function bang() { emit([true]); }

/** keypress <ascii> ... from [key] → [prepend keypress] (v8ui owns "key" and refuses it): [ ] size, { } soften / sharpen; only while the pointer is over the box. */
function keypress(ascii) {
  if (!masks || !masks.hover) return;
  if (masks.key(ascii)) {
    sync();
    mgraphics.redraw();
  }
}

/** <name> <verb> <args...> (one mask), <verb> <args...> (every mask), playhead <ms>. */
function anything(...a) {
  attempt(() => masks.route(messagename, a));
}

// ── Drawing and the mouse ───────────────────────────────────────────────── //

// A 2d lane's cells: an Image, one pixel a cell, made again where they changed, drawn scaled onto the
// lane. Where there is no Image (false), the module's rectangles.
const images = new Map();   // mask -> {image, cols, rows}
let canImage = true;

function drawCells(g, m, r) {
  if (!canImage) return false;
  try {
    let held = images.get(m);
    let damage = m.takeDamage();
    if (!held || held.cols !== m.cols || held.rows !== m.rows) {
      held = { image: new Image(m.cols, m.rows), cols: m.cols, rows: m.rows };
      images.set(m, held);
      damage = "all";
    }
    if (damage) {
      const d = damage === "all" ? { c0: 0, c1: m.cols - 1, r0: 0, r1: m.rows - 1 } : damage;
      for (let row = d.r0; row <= d.r1; row++) {
        const y = m.rows - 1 - row;   // the first row (the axis's low end) at the bottom
        for (let c = d.c0; c <= d.c1; c++) {
          const k = masks.cellColor(m.cells[row * m.cols + c]);
          held.image.setpixel(c, y, k[0], k[1], k[2], k[3]);
        }
      }
    }
    if (!(m.frac > 0)) {
      g.image_surface_draw(held.image, 0, 0, m.cols, m.rows, r.x, r.y, r.w, r.h);
      return true;
    }
    // cells offset (a shift under a cell): drawn that much later; before the first, the last (wrap), the first (hold)
    const dx = m.frac * r.w / Math.max(1, m.cols - 1), px = dx * m.cols / r.w;
    g.image_surface_draw(held.image, 0, 0, m.cols - px, m.rows, r.x + dx, r.y, r.w - dx, r.h);
    if (m.ends === "wrap") g.image_surface_draw(held.image, m.cols - px, 0, px, m.rows, r.x, r.y, dx, r.h);
    else if (m.ends === "hold") g.image_surface_draw(held.image, 0, 0, 1, m.rows, r.x, r.y, dx, r.h);
    return true;
  } catch (e) {
    canImage = false;
    return false;
  }
}
drawCells.local = 1;

function paint() {
  if (!masks) return;
  masks.size = mgraphics.size;
  for (const m of images.keys()) if (!masks.masks.includes(m)) images.delete(m);
  masks.paint(mgraphics, drawCells);
}
paint.local = 1;

function onclick(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!masks) return;
  ready = true;
  masks.size = mgraphics.size;
  masks.mouseDown(x, y, { cmd: Boolean(cmd), shift: Boolean(shift), alt: Boolean(option) });
  mgraphics.redraw();
}
onclick.local = 1;

function ondrag(x, y, button) {
  if (!masks) return;
  if (button) masks.mouseDrag(x, y);
  else emit(masks.mouseUp());
  mgraphics.redraw();
}
ondrag.local = 1;

function onwheel(x, y, dx, dy, cmd, shift, capslock, option, ctrl) {
  if (!masks) return;
  masks.hover = [x, y];
  // a trackpad may give its motion on either axis: the larger one counts
  const d = Math.abs(Number(dy) || 0) >= Math.abs(Number(dx) || 0) ? dy : dx;
  if (masks.wheel(d, { cmd: Boolean(cmd), shift: Boolean(shift) })) {
    sync();
    mgraphics.redraw();
  }
}
onwheel.local = 1;

function onidle(x, y) {
  if (masks && masks.mouseMove(x, y)) mgraphics.redraw();
}
onidle.local = 1;

function onidleout() {
  if (masks && masks.mouseMove(null, null)) mgraphics.redraw();
}
onidleout.local = 1;

function onresize() { mgraphics.redraw(); }
onresize.local = 1;

// ── Saved with the patch ────────────────────────────────────────────────── //

// The masks as JSON, in parts: Max cuts one symbol at 32767 characters, and a 2d mask is longer.
const PART = 30000;

function save() {
  if (!masks) return;
  const text = JSON.stringify(masks.snapshot()), parts = [];
  for (let i = 0; i < text.length; i += PART) parts.push(text.slice(i, i + PART));
  embedmessage("restore", ...parts);
}

function restore(...parts) {
  if (!masks) return;
  try {
    masks.restore(JSON.parse(parts.map(String).join("")));
  } catch (e) {
    post(`${NAME}: the saved masks could not be read (${e.message})\n`);
    return;
  }
  sync();
  mgraphics.redraw();
}
