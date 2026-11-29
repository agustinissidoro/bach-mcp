/*
bachmcp.gui.space.v8ui.js — the space view of a buffer instance (v8ui).

Create it as [v8ui bachmcp.gui.space.v8ui.js] (its box must not ignore clicks; about 380 x 600).
Wire it beside the parameter panel:

  bachmcp.soundrender~'s middle outlet  ->  this inlet     (spec_file, space state; the panel's
                                                            other messages are ignored here)
  this left outlet    ->  bachmcp.soundrender~'s inlet     (space open | point | go | pin | unpin |
                                                            candidates | clear | off)
  this middle outlet  ->  a player of the pshmbuffer       (set <name>.<n>, then 1: mcs.play~ or play~)
  this right outlet   ->  [sfplay~ 2]                      (open <file>, then seek <start> <end>: a
                                                            candidate of a material role, from its file)

The recipe's qualities (its .json "qualities") are the space, drawn as a sphere: three of them
place the cursor in it (x, y, z), three more are how it looks (size, colour, shape); one with no
channel left is a strip only. Drag the cursor (shift: in depth) and let it go: the runner renders
there, into a member of the pshmbuffer, and that member plays. Or click the view (it takes the
keyboard) and move with W A S D (forward, left, back, right along the view) and Q E (down, up),
turn with the arrows, shift for farther: a step a press, the keyboard's repeat while held; when
the keys rest, it renders there. A render is a batch of options (6 by default): the first sits
on the point and plays, the others around it: click one, or press 1 .. 9. The row under the sphere
sets how many options, how varied their material (variety), and asks for another batch here.
Every point rendered stays: click one to go back to it. While moving, the nearest rendered point plays. Under the sphere, a strip for each
quality: drag it, or click its square to lock it (a locked quality does not move).
The wheel, or two fingers on a pad: up and down zoom towards the cursor (zoomed in, the view
follows the cursor), sideways turns, with option tilts. Drag the empty space to turn it;
double-click to set it straight; + and − zoom too; reset.

A tab for each material role (its .json "materials"): its candidates, real units of the
database, placed by their descriptors. Click: hear it from its file. Shift-click: the recipe
uses it (rendered where the cursor is). Double-click (or cmd-click): the units inside it.

Messages: spec_file <path> (the recipe's .json: what it shows before the runner answers; it
asks the runner with space open), space state <path> (the runner's state, a JSON file),
open (ask again), anything else is the panel's and ignored. The keys come to the view itself
(onkeydown), nothing in the patch.
*/

autowatch = 1;
inlets = 1;
outlets = 3;

mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

const lib = (() => {
  try {
    return require("bachmcp.gui.space.js");
  } catch (e) {
    return null;
  }
})();

const view = lib ? new lib.SpaceView() : null;
if (!view) post("bachmcp.gui.space: cannot load bachmcp.gui.space.js; the GUI_parameters folder must be in Max's search path\n");

setinletassist(0, "from bachmcp.soundrender~'s middle outlet: spec_file, space state");
setoutletassist(0, "to bachmcp.soundrender~: space open | point | go | pin | unpin | candidates | clear | off");
setoutletassist(1, "to the player: set <name>.<n>, then 1");
setoutletassist(2, "to sfplay~ 2: open <file>, then seek <start> <end>");

function emit(messages) {
  for (const m of messages) {
    const atoms = m.slice(1);
    outlet(m[0], atoms.length === 1 ? atoms[0] : atoms);
  }
}
emit.local = 1;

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
    return bytes;
  }
}
readText.local = 1;

function readJSON(pieces, what) {
  const path = pieces.join(" ");
  const text = readText(path);
  if (text === null) {
    post(`bachmcp.gui.space: ${what} cannot open ${path}\n`);
    return null;
  }
  try {
    return JSON.parse(text);
  } catch (e) {
    post(`bachmcp.gui.space: ${what} ${path} is not JSON (${e.message})\n`);
    return null;
  }
}
readJSON.local = 1;

// while the runner renders: the cursor's ring turns
const ticker = new Task(() => {
  mgraphics.redraw();
  if (!view || !view.animating()) ticker.cancel();
});
ticker.interval = 40;

// after keys: a render waits for them to rest
let moverOn = false;
const mover = new Task(() => {
  if (view) emit(view.tick(Date.now()));
  mgraphics.redraw();
  if (!view || !view.moving()) {
    mover.cancel();
    moverOn = false;
  }
});
mover.interval = 33;

function moveOn() {
  if (moverOn || !view || !view.moving()) return;
  moverOn = true;
  mover.repeat();
}
moveOn.local = 1;

function spec_file(...pieces) {
  if (!view) return;
  const about = readJSON(pieces, "spec_file");
  if (!about) return;
  emit(view.setRecipe(about));
  mgraphics.redraw();
}

function space(kind, ...pieces) {
  if (!view || kind !== "state") return;
  const state = readJSON(pieces, "space state");
  if (!state) return;
  emit(view.setState(state));
  if (view.animating()) ticker.repeat();
  mgraphics.redraw();
}

function open() {
  if (view) emit([[0, "space", "open"]]);
}

function anything() {}   // the panel's messages (set, prompt, ...): not for this view

function paint() {
  const [w, h] = mgraphics.size;
  if (view) {
    view.paint(mgraphics, w, h, Date.now());
    return;
  }
  mgraphics.set_source_rgba(0.11, 0.115, 0.125, 1);
  mgraphics.rectangle(0, 0, w, h);
  mgraphics.fill();
}

function onclick(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!view) return;
  emit(view.mouseDown(x, y, { shift: Boolean(shift), alt: Boolean(option), cmd: Boolean(cmd) }));
  mgraphics.redraw();
}
onclick.local = 1;

function ondrag(x, y, button, cmd, shift, capslock, option, ctrl) {
  if (!view) return;
  if (button) emit(view.mouseDrag(x, y, { shift: Boolean(shift) }));
  else emit(view.mouseUp());
  mgraphics.redraw();
}
ondrag.local = 1;

function ondblclick(x, y) {
  if (!view) return;
  emit(view.doubleClick(x, y));
  mgraphics.redraw();
}
ondblclick.local = 1;

function onidle(x, y) {
  if (view && view.mouseMove(x, y)) mgraphics.redraw();
}
onidle.local = 1;

function onidleout() {
  if (view && view.mouseMove(null)) mgraphics.redraw();
}
onidleout.local = 1;

/** The key in what onkeydown is given: a key code, a character, or an event with keyCode / key /
 * textCharacter; the first that moves something. null: none. */
function keyIn(args) {
  for (const a of args) {
    const tries = a && typeof a === "object" ? [a.key, a.textCharacter, a.keyCode, a.which, a.keycode]
      : [a];
    for (const t of tries) {
      const code = typeof t === "string" && t.length === 1 ? t.charCodeAt(0) : typeof t === "number" ? t : NaN;
      if (lib.keyOf(code) !== null) return code;
    }
  }
  return null;
}
keyIn.local = 1;

let keysSaid = false;

function onkeydown(...args) {
  if (!view) return;
  const code = keyIn(args);
  if (code === null) {
    // what arrives is not read: said once, so that the keys can be made to work
    if (!keysSaid && !args.some((a) => typeof a === "number" || typeof a === "string")) {
      keysSaid = true;
      post(`bachmcp.gui.space: keys arrive as ${JSON.stringify(args)}, not read\n`);
    }
    return;
  }
  const fast = typeof max !== "undefined" && Boolean(max.shiftkeydown);
  const said = view.keyDown(code, Date.now(), fast);
  if (said === null) return;
  emit(said);
  moveOn();
  mgraphics.redraw();
}
onkeydown.local = 1;

function onwheel(x, y, dx, dy, cmd, shift, capslock, option, ctrl) {
  if (view && view.wheel(x, y, dx, dy, { alt: Boolean(option), shift: Boolean(shift) })) mgraphics.redraw();
}
onwheel.local = 1;

function onresize() {
  mgraphics.redraw();
}
