/*
bachmcp.gui.params.v8ui.js — the parameter panel (v8ui).

Create it as [v8ui bachmcp.gui.params.v8ui.js] (its box must not ignore clicks), or
[bachmcp.gui.params] (init/bachmcp-objectmappings.txt); a first argument is the
name (as set_name), e.g. [bachmcp.gui.params t1]. Then:
  a runner's middle outlet  ->  this inlet           (spec, set, status, source, source_mode)
  this outlet               ->  the runner's inlet   (param <name> <value...>, ...; after a spec,
                                                     sync <message...>: the values it holds, which run nothing;
                                                     for a synth or an fx plain param messages: gen~ has no sync)

The panel builds itself from the spec the runner sends when it loads a file
(bachmcp.gui.params.panel.js, with the elements of bachmcp.gui.params.elements.js),
or from a file: spec_file <path> reads the same spec from a .json (the one send_gen writes
for a synth or an fx, gen/<name>.json):
  title       bypass ("bypass 0|1"), auto dump ("auto_dump 1|0", on by default; not for a synth or an fx);
              the algorithm's description under it, wrapped on up to four lines;
  options     drags land on round values (alt lets one through; on a card set free, alt snaps it);
              a source's process sel. ("process_only_selection 0|1"); a pitch card's snap toggle ½ | ¼ | free ("snap 0|1|3"),
              a time card's 100ms | 10ms | free;
              a transformer's source: capture and its mode,
              non-destructive | destructive (sends "source_mode 1|0");
              a selector's: the same, and whole score | selection only (sends "dump_selection_only 0|1")
  presets     ten slots (algorithms, not a synth or an fx): click recalls, shift-click saves,
              option-click removes; sends "preset <n> recall|save|remove". The runner keeps
              them in the algorithm's file and answers presets <current> <stored...>.
  parameters  one card each. Moving a control sends "param <name> <value...>".
              Rest the pointer on a name (750 ms): its description, if it has one.
              Double-click a control: back to its declared value. Click a
              pitch's value (highlighted) to show it as a name, midicents or
              MIDI (an interval: cents or semitones).
The panel resizes itself to its content (autosize 0 to stop).

It is saved with the patch (parameters, values and the file path) and shows
them again on reopening; it sends nothing then (no load to the runner). Presets are
not saved with it: they are in the algorithm's file.

The algorithm's description comes in the spec (the // comment that opens its file)
and is drawn under the title row, wrapped; one_line_description <text...> replaces
it by hand (no text removes it).

The prompt's progress: one animated icon left of the type, fed by bachmcp.server's
prompt info for this instance:
  prompt <stage> [detail...]
Stages: received, queued, starting, sent (grey), thinking (a swelling dot), writing,
calling / running <tool> (spinners), done (a check), stopped (a square): both fade
after 4 s; error (a cross) stays. prompt idle removes the icon.

A buffer (a recipe's .json by spec_file, or set_type buffer: bachmcp.gui.params.buffer.js) keeps one size:
presets (10 slots, kept in the panel and saved with the patch), the candidates (always there: each final
render the code made for the prompt, a card each: ▶ hears it, a click chooses it; the tabs follow the
one chosen), then tabs: qualities (the main one: the macros, sliders with a gradient), mixer (volumes as faders), params,
layers, files (where each file is from: buffer_state, the runner's), material (the database's sounds per role), use only, plans. A tab that holds
more than its window scrolls (the wheel); so does any panel's parameter list past a height. A button
clicked lights for a moment. The status line says what our sound code is at (buffer_state "stage":
rendering option k of n, a layer alone, writing ...). The layers tab hears a layer alone, as it is
processed (panel solo: the runner renders it into <instance>.solo, played from outlet 1); the materials tab hears a unit through bachmcp.database.render~ (click: its part, alt: all of it); use only is a column
each layer (use_only layer <layer> <files...>), search lists every sound it could take, clear frees them
all (use_only layer none), render runs.
Three more outlets then: 1 the player of the target (set <target>.<n>, 1: a new batch's first option,
a candidate button, a layer alone from <instance>.solo.1), 2 bachmcp.database.render~ (database <path>,
units <id>, play id <id>; stop), 3 a file player for a plain file (open <file>, seek <start> <end> | 1).
The candidate buttons' write row sends panel write / writeall [layers] [dry] [<n>] out of outlet 0.

set_type generator|transformer|selector|synth|fx|buffer: the base panel of that type before any
algorithm is loaded (title row, output and, for a transformer or a selector, the
source row); kept by clear and saved with the patch. The runner's type echo does
the same. A synth or an fx (a spec_file's "type") looks its own way: knobs instead
of sliders, mute in the title row (sends "mute 0|1"; bypass for an fx only), no
auto dump, no source row. mute 0|1 sets it from outside, as bypass 0|1 does.

Other messages: reset (all parameters to their declared values), bang (send
every value), clear, autosize 0/1, set_name [name] (drawn while no algorithm is
loaded; without a name, or with none set: "No algorithm loaded.").
*/

autowatch = 1;
inlets = 1;
outlets = 4;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

const gui = (() => {
  try {
    return require("bachmcp.gui.params.panel.js");
  } catch (e) {
    return null;
  }
})();

var panel = gui && gui.Panel ? new gui.Panel() : null;
// the box's first argument: the name, as set_name
if (panel && jsarguments.length > 1 && !String(jsarguments[1]).startsWith("@")) panel.setName(jsarguments[1]);
if (!panel) post("bachmcp.gui.params: cannot load bachmcp.gui.params.panel.js; the GUI_parameters folder must be in Max's search path\n");
let autosizing = true;

setinletassist(0, "from a runner's middle outlet: spec, set, status, source, source_mode; buffer_state dictionary <name> (a buffer's); one_line_description <text>; prompt <stage> [detail]");
setoutletassist(0, "to the runner: param <name> <value...>; capture, source_mode, auto_dump; bypass, mute; a buffer's panel ..., use_only layer ...");
setoutletassist(1, "a buffer's: to the player of the target: set <target>.<n>, then 1");
setoutletassist(2, "a buffer's: to bachmcp.database.render~: database <path>, units <id>, play id <id> (or stop)");
setoutletassist(3, "a buffer's: to sfplay~ 2, for a file that is not a unit of a database: open <file>, then seek <start> <end> (or 1: all of it)");

// how long a sound lasts (ms, 0 unknown): its ■ turns back into ▶ then
if (panel) {
  panel.lengthOfBuffer = (name) => {
    try {
      return Math.max(0, new Buffer(name).length() || 0);
    } catch (e) {
      return 0;
    }
  };
  panel.lengthOfFile = (path) => wavLength(path);
}

/** A WAV file's length in ms from its header; 0 for another format or a file that cannot be opened. */
function wavLength(path) {
  const f = new File(String(path), "read");
  if (!f.isopen) return 0;
  const bytes = (at, n) => {
    f.position = at;
    return f.readbytes(n) || [];
  };
  const text = (b) => String.fromCharCode(...b.map((c) => c & 255));
  const number = (b) => b.reduceRight((sum, c) => sum * 256 + (c & 255), 0);  // little-endian
  let ms = 0, rate = 0;
  const head = bytes(0, 12);
  if (text(head.slice(0, 4)) === "RIFF" && text(head.slice(8, 12)) === "WAVE") {
    for (let at = 12; at + 8 <= f.eof;) {
      const chunk = bytes(at, 8), id = text(chunk.slice(0, 4)), size = number(chunk.slice(4, 8));
      if (id === "fmt ") rate = number(bytes(at + 16, 4));   // bytes a second
      if (id === "data") {
        if (rate) ms = (1000 * Math.min(size, f.eof - at - 8)) / rate;
        break;
      }
      at += 8 + size + (size % 2);
    }
  }
  f.close();
  return ms;
}
wavLength.local = 1;

// a message's outlet: 0 (the runner) unless the panel marked it (a buffer's players: 1, 2)
function emit(messages) {
  for (const m of messages) outlet(m.outlet || 0, m.length === 1 ? m[0] : m);
}
emit.local = 1;

function fitHeight() {
  if (!autosizing || !panel) return;
  const need = Math.ceil(panel.layout(mgraphics.size[0]));
  const r = box.rect;
  if (r && Math.abs((r[3] - r[1]) - need) > 0.5) box.rect = [r[0], r[1], r[2], r[1] + need];
}
fitHeight.local = 1;

function refresh() {
  fitHeight();
  mgraphics.redraw();
}
refresh.local = 1;

// ── From the runner ────────────────────────────────────────────────────── //

function build(data) {
  const kept = panel.setSpec(data);
  refresh();
  // the values this panel holds, back to the runner: sync, so that they run nothing (a load is not a run).
  // gen~ (synth, fx) has no runner and knows no "sync": it gets them plain, so the user's values
  // survive a new version of the code. A buffer's runner (max_runner.py) knows no "sync" either: plain,
  // kept until its next run (auto dump 0; the run on load takes them)
  emit(panel.audio() || panel.buffer() ? kept : kept.map((m) => ["sync", ...m]));
}
build.local = 1;

function spec(text) {
  if (!panel) return;
  let data;
  try {
    data = JSON.parse(String(text));
  } catch (e) {
    post("bachmcp.gui.params: unreadable spec\n");
    return;
  }
  build(data);
}

/** The text of a file (UTF-8), or null if it cannot be opened. */
function readText(path) {
  const f = new File(path, "read");
  if (!f.isopen) return null;
  let bytes = "";
  while (f.position < f.eof) {
    const chunk = f.readbytes(Math.min(4096, f.eof - f.position));
    if (!chunk || !chunk.length) break;
    for (let i = 0; i < chunk.length; i++) bytes += String.fromCharCode(chunk[i] & 255);
  }
  f.close();
  try {
    return decodeURIComponent(escape(bytes));
  } catch (e) {
    return bytes;  // not UTF-8: as it is
  }
}
readText.local = 1;

/**
 * The declared params of a recipe's .json ({"name": {"type": ...}, ...}, as send_buffer_process
 * writes recipes/<name>.json) as the panel draws them: the algorithm runner's own normalizer
 * (bachmcp.runner.paramspec.js), each at its declared value. A list (send_gen's) passes as it is.
 */
function panelParams(params) {
  if (Array.isArray(params) || !params || typeof params !== "object") return params;
  const paramspec = require("bachmcp.runner.paramspec.js");
  return paramspec.normalizeParams(params).map((s) => Object.assign({}, s, { value: s.default }));
}
panelParams.local = 1;

/**
 * spec_file <path>: the spec read from a JSON file ({"description", "params": [...]}, as send_gen
 * writes gen/<name>.json; or "params": {...} by name, as a recipe's recipes/<name>.json). The path
 * may come in pieces (a message is split at its spaces). A file without a title or a path gets them
 * from where it is: <name>.json is titled <name>.
 */
function spec_file(...pieces) {
  if (!panel) return;
  const path = pieces.join(" ");
  if (!path) return post("bachmcp.gui.params: spec_file needs the path of a .json file\n");
  const text = readText(path);
  if (text === null) return post(`bachmcp.gui.params: spec_file cannot open ${path}\n`);
  let data;
  try {
    data = JSON.parse(text);
  } catch (e) {
    return post(`bachmcp.gui.params: spec_file ${path} is not JSON (${e.message})\n`);
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return post(`bachmcp.gui.params: spec_file ${path} must hold an object with "params"\n`);
  }
  // a recipe's .json (params by name, as send_buffer_process writes it): a buffer instance's panel
  const recipe = data.params && typeof data.params === "object" && !Array.isArray(data.params);
  if (recipe && !data.type) data.type = "buffer";
  try {
    data.params = panelParams(data.params);
  } catch (e) {
    return post(`bachmcp.gui.params: spec_file ${path}: ${e.message || e}\n`);
  }
  if (!data.title) data.title = path.split(/[\/:]/).pop().replace(/\.json$/i, "");
  if (!data.path) data.path = path;
  build(data);
}

/** presets <current> <stored...>: the runner's presets (current 0: none). */
function presets(current, ...stored) {
  if (panel && panel.setPresets(current, stored)) mgraphics.redraw();
}

function set_name(name) {
  if (panel && panel.setName(name)) mgraphics.redraw();
}

function set(name, ...atoms) {
  if (panel && panel.setValue(String(name), atoms)) {
    mgraphics.redraw();
  }
}

// the source's notes: commented out for now (the runner does not send it, the panel does not show it)
function source() {
  // if (!panel) return;
  // panel.setSource(notes, from);
  // mgraphics.redraw();
}

// the runner's request for a score (capture), meant for the roll beside the panel
function dump() {}

/** buffer_state dictionary <name>: what a buffer's runner says (runner.py's _state_said): what each
 *  option in the target is made of, its layers, the candidates of a role, the pins; what to play
 *  (outlet 1: set <target>.<member>, 1; a layer alone from <instance>.solo.1). Read at once: the
 *  dictionary lives until the runner's next message. */
function buffer_state(word, name) {
  if (!panel) return;
  if (word !== "dictionary") return post("bachmcp.gui.params: buffer_state wants dictionary <name>\n");
  let data;
  try {
    data = JSON.parse(new Dict(name).stringify());
  } catch (e) {
    return post(`bachmcp.gui.params: buffer_state ${name} cannot be read (${e.message})\n`);
  }
  if (panel.setState(data)) {
    emit(panel.stateMessages());
    mgraphics.redraw();
    startMoving();
  }
}

function source_mode(flag) {
  if (panel && panel.setSourceMode(flag)) mgraphics.redraw();
}

function involutive(flag) {
  if (panel && panel.setInvolutive(flag)) mgraphics.redraw();
}

function process_only_selection(flag) {
  if (panel && panel.setWithinSelection(flag)) mgraphics.redraw();
}

function bypass(flag) {
  if (panel && panel.setBypass(flag)) mgraphics.redraw();
}

function mute(flag) {
  if (panel && panel.setMute(flag)) mgraphics.redraw();
}

function snap(n) {
  if (panel && panel.setPitchSnap(n)) mgraphics.redraw();
}

function dump_selection_only(flag) {
  if (panel && panel.setSelectionOnly(flag)) mgraphics.redraw();
}

// a transformer's input_mode echo: nothing to show
function input_mode() {}

/** set_type generator|transformer|selector|synth|fx: the base panel of that type, before any algorithm is loaded. */
function set_type(t) {
  if (!panel) return;
  const changed = panel.setType(t);
  if (changed === null) return post(`bachmcp.gui.params: set_type is generator, transformer, selector, synth, fx or buffer, got ${t}\n`);
  if (changed) refresh();
}

// the runner's type echo: the same
function type(t) {
  set_type(t);
}

// the runner's auto_dump echo: the toggle shows it
function auto_dump(flag) {
  if (panel && panel.setAutoDump(flag)) mgraphics.redraw();
}

function one_line_description(...text) {
  if (panel && panel.setDescription(text.join(" "))) refresh();
}

// ── The prompt's progress ───────────────────────────────────────────────── //

// redraws while the icon moves; stops by itself once it is still or gone
const animation = new Task(() => {
  mgraphics.redraw();
  if (!panel || (!panel.promptMoving() && !panel.animating())) animation.cancel();
});
animation.interval = 50;

// a button lit, or the sound being rendered: redraws until it is over
function startMoving() {
  if (panel && (panel.promptMoving() || panel.animating())) animation.repeat();
}
startMoving.local = 1;

// prompt <stage> [detail...]
function prompt(stage, ...detail) {
  if (!panel) return;
  if (!panel.setPrompt(stage, detail.join(" "))) return;
  mgraphics.redraw();
  if (panel.promptMoving() || panel.animating()) animation.repeat(); else animation.cancel();
}

function status(kind, ...text) {
  if (!panel) return;
  panel.setStatus(kind, text.join(" "));
  mgraphics.redraw();
}

// ── Other messages ──────────────────────────────────────────────────────── //

function clear() {
  if (!panel) return;
  panel.clear();
  refresh();
}

function reset() {
  if (!panel) return;
  emit(panel.resetAll());
  mgraphics.redraw();
}

function bang() {
  if (panel) emit(panel.allMessages());
}

function autosize(on) {
  autosizing = Boolean(on);
  if (panel) panel.autoFit = autosizing;
  refresh();
}

// ── Drawing and the mouse ───────────────────────────────────────────────── //

function paint() {
  const [w, h] = mgraphics.size;
  if (panel) {
    panel.paint(mgraphics, w, h);
    return;
  }
  mgraphics.set_source_rgba(0.11, 0.115, 0.125, 1);
  mgraphics.rectangle(0, 0, w, h);
  mgraphics.fill();
  mgraphics.set_source_rgba(0.96, 0.4, 0.34, 1);
  mgraphics.select_font_face("Arial");
  mgraphics.set_font_size(11);
  mgraphics.move_to(8, 18);
  mgraphics.show_text("bachmcp.gui.params.panel.js not found (see the Max console)");
}

function onresize() {
  if (panel) panel.places = null;
  mgraphics.redraw();
}

function onclick(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!panel) return;
  emit(panel.mouseDown(x, y, { shift: Boolean(shift), alt: Boolean(option), cmd: Boolean(cmd) }));
  mgraphics.redraw();
  startMoving();   // the button clicked is lit for a moment
}
onclick.local = 1;

function ondrag(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!panel) return;
  if (button) emit(panel.mouseDrag(x, y, { shift: Boolean(shift), alt: Boolean(option) }));
  else panel.mouseUp();
  mgraphics.redraw();
}
ondrag.local = 1;

function ondblclick(x, y) {
  if (!panel) return;
  emit(panel.doubleClick(x, y));
  mgraphics.redraw();
}
ondblclick.local = 1;

// the wheel, or two fingers on a pad: a buffer's tab lists scroll
function onwheel(x, y, dx, dy) {
  if (panel && panel.wheel && panel.wheel(x, y, dy)) mgraphics.redraw();
}
onwheel.local = 1;

// the tooltip: one redraw once the pointer has rested on a name long enough
const tipTimer = new Task(() => mgraphics.redraw());

function onidle(x, y) {
  if (!panel) return;
  if (panel.mouseMove(x, y)) mgraphics.redraw();
  tipTimer.cancel();
  const wait = panel.tipWait();
  if (wait > 0) tipTimer.schedule(wait + 10);
}
onidle.local = 1;

function onidleout() {
  tipTimer.cancel();
  if (panel && panel.mouseMove(null)) mgraphics.redraw();
}
onidleout.local = 1;

// ── Saved with the patch ────────────────────────────────────────────────── //

function save() {
  if (!panel) return;
  if (panel.items.length || panel.path || panel.type) embedmessage("restore", JSON.stringify(panel.snapshot()));
}

function restore(text) {
  if (!panel) return;
  let snapshot;
  try {
    snapshot = JSON.parse(String(text));
  } catch (e) {
    return;
  }
  panel.restore(snapshot);
  refresh();
}
