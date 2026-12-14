/*
bachmcp.runner.engine.js
------------------------
What the runner does, whatever its type: load an algorithm file (with the
loader and the algorithmic core library), check that it is of the runner's
type, hand its parameters to the panel, run it again when asked, and say what
happened. The runner ([v8] bachmcp.runner.js) creates one engine and gives it a
type (bachmcp.runner.type.*.js), which adds only what that type needs. Text
files are read and written by bachmcp.runner.files.js.

    const engine = createEngine(max)
    engine.setType(type)

max: what the runner's [v8] has and a module does not (outlet, post, Dict, Task,
File), passed in by the runner.

type: what the runner is now:
    name        "generator" | "transformer" | "selector"   shown in the Max console and in errors
    needs       how such a file starts, for the error, e.g. "function produce(p) { ... }"
    messages    {name: fn}: the messages only this type takes (see bachmcp.runner.js)
  and the hooks, all optional:
    source()            the score a run works on (a transformer's or a selector's source)
    output(score)       a run's score -> the score sent (process_only_selection 1 puts back the rest)
    prefix()            after output: the atoms before "dictionary <name>" on outlet 0, or nothing
                        (a transformer's "addchords replacesel", dump_replacesel 1)
    spec()              more to tell the panel with the algorithm's spec
    request()           before a run; true if the type asked the roll for the score and calls process() when it comes
    stale()             true: the last output cannot be trusted (the roll may have changed), so bang runs again
    ran(result)         after a run, with the loader's result ({score} or a selector's {selection});
                        a selector sends what the run made itself, the engine sends only scores
    repeated()          after the last score is sent again: what else the type sends (a selector's commands)
    bypassed(on)        bypass changed
    setting(name)       a setting of the types with a source changed (source_mode ...)
    deleted(replaced)   the type is replaced (true), or the object deleted: stop what it started

The outlets, the same for every type:
    0  SCORE    dictionary <name>                           only scores (bachjson-complete)
                addchords replacesel dictionary <name>      dump_replacesel 1: a transformer's result
                                                            alone, no header, to replace the roll's selection
    1  BACH     dump, clearselection, sel note [v c n] ...  to bach.roll
    2  PANEL    spec, set, status, type, the settings,      to bachmcp.gui.params
                clear (the type changed with a file loaded)
    3  DONE     bang                                        a process is done: after its score (and a selector's commands)
    4  STATUS   <name> algo_loaded <file>                   dumpout: what happened, debugging, errors
                <name> algo_done <notes> <ms>
                <name> algo_error <message>                 the algorithm could not load or run
                <name> error <message>                      a message the runner cannot take
                <name> processing 0|1, <name> timeout 1     waiting for the roll's score
                <name> specs 1|0                            get_specs: the spec sent again, or none loaded
                <name> params <param> <value...> ...        get_params: every parameter and its current value
                <name> params_names <param> ...             get_params_names: the parameters' names only
                <name> param <param> <value...>             a parameter changed (param, sync, preset recall)
                <name> <setting> <value>                    a setting changed: auto_dump, bypass, snap,
                                                            source_mode, process_only_selection,
                                                            dump_selection_only, dump_replacesel,
                                                            involutive, verbose, watch

Running. A load is not a run: it compiles the file and says algo_loaded (outlet
4); a patch that wants a score then sends bang. bang outputs the score the
algorithm gives with the current settings: the last one again if nothing
changed since (no run), otherwise a new run. A parameter change outputs a
score only with auto_dump 1 (the default); with auto_dump 0 it only marks the
settings as changed, for the next bang. run always runs. repeat always sends
the last score again.

The done bang (outlet 3) closes every process, after everything it sent: a
run, and a bang that sent the last score again. It does not come after a run
that failed (algo_error), nor after repeat, a score passed through while
bypassed, or a selector's dump_selection and clear_selection.

Every type also takes bypass 0/1 (runs do nothing; a score at the inlet goes
straight out of outlet 0, see passThrough) and snap 0/1/3: the pitches of every
score sent rounded to semitones (0), quarter tones (1) or left free (3, default).

The settings are also told to the hub (the chat page's settings view): once the
instance has a name, every change sends one line to [r bachmcp.server.s], which the
server forwards to the hub, coalesced (SETTINGS_MS):

    <name> runner_settings type <t> auto_dump 0|1 bypass 0|1 snap 0|1|3 source_mode 0|1
        process_only_selection 0|1 dump_selection_only 0|1 dump_replacesel 0|1 involutive 0|1
        verbose 0|1 watch 0|1 preset <n> algorithm <file>       (algorithm last: a name may have spaces)

report_settings sends it now (the hub asks when an instance joins its map).

The last score sent is also kept in a dict of its own (lastScore), for bang,
repeat and write_to_playground: writeScore() writes it to the playground's
scores folder, <playground>/scores/<name>.json (the algorithm is in
<playground>/algorithms/).
*/
"use strict";

// Max finds a file by its name, on the search path; Node by where it is.
function need(name) {
  const places = ["", "./", "../", "../algorithmic_core_library/", "../runners/"];
  for (const place of places) {
    try {
      return require(place + name);
    } catch (e) {
      if (place === places[places.length - 1]) throw e;
    }
  }
}

const loader = need("bachmcp.runner.loader.js");
const paramspec = need("bachmcp.runner.paramspec.js");
const { makeFiles, basename } = need("bachmcp.runner.files.js");
const presetFile = need("bachmcp.runner.presets.js");
const { copy } = need("bachmcp.lib.build.js");

const OUT = { SCORE: 0, BACH: 1, PANEL: 2, DONE: 3, STATUS: 4 };
const DEBOUNCE_MS = 20;
const SETTINGS_MS = 30;   // settings changes this close together are told to the hub once
const SERVER = "bachmcp.server.s";  // the [receive] the server forwards to the hub
const WATCH_MS = 1000;
const SNAP_STEPS = { 0: 100, 1: 50, 3: 0 };  // snap -> midicents (0: free)

/** Every note's pitch rounded to a step of midicents, in place. */
function snapPitches(score, step) {
  if (!step) return;
  const round = (x) => (typeof x === "number" ? Math.round(x / step) * step : x);
  for (const v of (score && score.voices) || []) {
    for (const c of (v && v.chords) || []) {
      for (const n of (c && c.notes) || []) {
        if (n) n.pitch = round(n.pitch);
      }
    }
  }
}

/** A 0/1 flag from a message, or null. */
function flag(x) {
  const m = Number(x);
  return m === 0 || m === 1 ? m : null;
}

function createEngine(max) {
  const files = makeFiles(max.File);
  let type = null;
  const state = {
    name: "algo",        // the instance's name, from set_name
    path: "",            // the algorithm file
    text: "",
    compiled: null,
    values: {},
    presets: {},         // the file's presets: {slot: {name: value}} (bachmcp.runner.presets.js)
    preset: 0,           // the slot last saved or recalled (0: none)
    autorun: true,       // auto_dump 1: a change outputs a score
    syncing: false,      // inside sync: changes are applied, never run (see quietly)
    changed: true,       // something changed since the last run: bang runs instead of sending the last score
    watching: true,
    loading: false,      // inside load_algo: a file that does not compile is "impossible to load"
    waiting: null,       // try_load_algo before the type: {path, text}, tried again when the type comes
    bypass: false,       // bypass 1: runs do nothing, inputs pass through
    snap: 3,             // the output's pitches: 0 semitones, 1 quarter tones, 3 free
    // Settings of the types with a source (transformer, selector), kept here so that every
    // runner takes them, at any time (before its type, too) and keeps them across a type change:
    destructive: false,  // source_mode 0: every run asks the roll for its score
    selectedOnly: false, // process_only_selection 1: a run sees only the selected notes
    selectionOnly: true, // dump_selection_only 1: a selector sends only the selected notes
    replaceSel: true,    // dump_replacesel 1: a transformer with process_only_selection 1 sends
                         // only its result, as "addchords replacesel dictionary <name>"
    involutive: false,   // involutive 1: kept for later, ignored for now
    verbose: false,      // verbose 1: say in the Max console what happens (errors are always said)
    named: false,        // set_name came: the settings are told to the hub from now on
  };
  const scoreDict = new max.Dict();
  const lastScore = new max.Dict();
  const pending = new max.Task(autoRun);
  const watcher = new max.Task(checkFile);
  watcher.interval = WATCH_MS;
  const telling = new max.Task(reportSettings);

  // ── Saying what happened ─────────────────────────────────────────────── //

  function post(message) {
    max.post(`${type ? type.name : "runner"} ${state.name}: ${message}\n`);
  }

  function say(message) {
    if (state.verbose) post(message);
  }

  function status(...atoms) {
    max.outlet(OUT.STATUS, state.name, ...atoms);
  }

  /** A setting changed: echoed on dumpout, <name> <setting> <value>. */
  function echoSetting(key, value) {
    status(key, value);
  }

  /** A parameter changed: echoed on dumpout, <name> param <param> <value...>. */
  function echoParam(spec, value) {
    status("param", spec.name, ...paramspec.valueAtoms(spec, value));
  }

  function report(what, e) {
    const message = typeof e === "string" ? e : (e.message || String(e)) + (e.line ? ` (line ${e.line})` : "");
    post(`error: ${message}`);
    max.outlet(OUT.PANEL, "status", "error", message);
    status(what, message);
  }

  /** The algorithm could not be loaded or run: algo_error. */
  function fail(e) {
    report("algo_error", e);
  }

  /** A message the runner cannot take (a bad value, a message of another type): error. */
  function refuse(e) {
    report("error", e);
  }

  /** A setting the panel shows: its value back to the panel. */
  function tellPanel(name, ...atoms) {
    max.outlet(OUT.PANEL, name, ...atoms);
  }

  // ── The type ─────────────────────────────────────────────────────────── //

  /**
   * The runner becomes another type: what the old one held goes, a loaded file must be of the new one.
   * quiet: nothing to the panel (the box's argument, while the patch is still loading).
   */
  function setType(next, quiet = false) {
    const had = type;
    if (type && type.deleted) type.deleted(true);  // replaced: it closes what it left open (processing)
    type = next;
    pending.cancel();
    state.changed = true;
    settingsChanged();
    if (!quiet) tellPanel("type", type.name);
    if (state.waiting && !state.text) {  // a try_load_algo that came before the type
      const { path, text } = state.waiting;
      state.waiting = null;
      return tryTake(path, text);
    }
    if (!state.text) return;
    const before = state.compiled;
    state.compiled = null;
    if (had) {
      tellPanel("clear");  // the old type's panel: a file of the new type rebuilds it
      tellSettings();      // a cleared panel is back at its defaults: the settings kept here, again
    }
    compile(before);              // a file loaded before the first type compiles now
  }

  /** Every setting the panel shows, as it is here: after a clear, which puts the panel back at its defaults. */
  function tellSettings() {
    tellPanel("bypass", state.bypass ? 1 : 0);
    tellPanel("snap", state.snap);
    tellPanel("source_mode", state.destructive ? 0 : 1);
    tellPanel("process_only_selection", state.selectedOnly ? 1 : 0);
    tellPanel("dump_selection_only", state.selectionOnly ? 1 : 0);
    tellPanel("involutive", state.involutive ? 1 : 0);
  }
  /** The settings, as the hub keeps them: [key, value, ...], the algorithm's file last. */
  function settingsAtoms() {
    return ["type", type ? type.name : "none", "auto_dump", state.autorun ? 1 : 0, "bypass", state.bypass ? 1 : 0,
            "snap", state.snap, "source_mode", state.destructive ? 0 : 1,
            "process_only_selection", state.selectedOnly ? 1 : 0, "dump_selection_only", state.selectionOnly ? 1 : 0,
            "dump_replacesel", state.replaceSel ? 1 : 0, "involutive", state.involutive ? 1 : 0,
            "verbose", state.verbose ? 1 : 0, "watch", state.watching ? 1 : 0, "preset", state.preset,
            "algorithm", state.path ? basename(state.path) : "none"];
  }

  /** <name> runner_settings ... to the hub, now (report_settings) or for a change (settingsChanged). */
  function reportSettings() {
    if (!state.named || typeof max.messnamed !== "function") return;
    max.messnamed(SERVER, state.name, "runner_settings", ...settingsAtoms());
  }

  /** A setting changed: the hub is told, once for changes that come together. */
  function settingsChanged() {
    if (!state.named) return;
    telling.cancel();
    telling.schedule(SETTINGS_MS);
  }

  function hook(name, ...args) {
    return type && typeof type[name] === "function" ? type[name](...args) : undefined;
  }

  // ── Messages ──────────────────────────────────────────────────────────── //

  function setname(name, file) {
    state.name = String(name);
    state.named = true;
    if (file !== undefined && !state.path) load(file);
    settingsChanged();
  }

  function load(path) {
    if (path === undefined) return fail("load needs a file path");
    const text = files.read(String(path));
    if (text === null) return fail(`cannot read ${path}`);
    take(path, text);
  }

  /** load, but a file that cannot be read or compiled is reported as "impossible to load". */
  function loadAlgo(path) {
    if (path === undefined) return fail("error: impossible to load: load_algo needs a file path");
    const text = files.read(String(path));
    if (text === null) return fail(`error: impossible to load ${path}: cannot read it`);
    state.loading = true;
    try {
      take(path, text);
    } finally {
      state.loading = false;
    }
  }

  /**
   * load, silently: a file that cannot be read, or is not a working file of this type, is
   * ignored (verbose 1 says why). Before the runner has a type (a patch still initialising),
   * the file is kept and tried when the type comes: the order things arrive in does not matter.
   */
  function tryLoadAlgo(path) {
    if (path === undefined) return;
    const text = files.read(String(path));
    if (text === null) return say(`try_load_algo: no file at ${path}`);
    if (!type) {
      state.waiting = { path: String(path), text };
      return say(`try_load_algo: ${basename(path)} waits for the type`);
    }
    tryTake(path, text);
  }

  /** take a file of this type; anything else is skipped, said only with verbose 1. */
  function tryTake(path, text) {
    let found;
    try {
      found = loader.compile(text).type;
    } catch (e) {
      return say(`try_load_algo: ${basename(path)} skipped, it does not compile: ${e.message || e}`);
    }
    if (found !== type.name) return say(`try_load_algo: ${basename(path)} skipped, it is a ${found}, this runner a ${type.name}`);
    take(path, text);
  }

  function take(path, text) {
    state.waiting = null;  // a file loaded: an earlier try_load_algo waits no more
    state.path = String(path);
    state.text = text;
    compile();
    if (state.watching) watcher.repeat();
    settingsChanged();
  }

  function reload() {
    if (!state.path) return fail("nothing loaded");
    load(state.path);
  }

  function verbose(on) {
    state.verbose = Boolean(Number(on));
    echoSetting("verbose", state.verbose ? 1 : 0);
    settingsChanged();
  }

  /** auto_dump 1 (default): a parameter change outputs a score; 0: only bang does. */
  function autoDump(on) {
    const m = flag(on);
    if (m === null) return refuse(`auto_dump is 0 or 1, got ${on}`);
    state.autorun = m === 1;
    tellPanel("auto_dump", m);
    echoSetting("auto_dump", m);
    settingsChanged();
  }

  function watch(on) {
    state.watching = Boolean(Number(on));
    if (state.watching && state.path) watcher.repeat();
    else watcher.cancel();
    echoSetting("watch", state.watching ? 1 : 0);
    settingsChanged();
  }

  function setParam(name, args) {
    const compiled = state.compiled;
    if (!compiled) return refuse(`no algorithm loaded (received "param ${name}")`);
    const spec = compiled.specs.find((s) => s.name === name);
    if (!spec) {
      return refuse(`"${name}" is not a parameter. Parameters: ${compiled.specs.map((s) => s.name).join(", ")}`);
    }
    try {
      state.values[name] = paramspec.coerce(spec, args);
    } catch (e) {
      return refuse(e);
    }
    tellPanel("set", name, ...paramspec.valueAtoms(spec, state.values[name]));
    echoParam(spec, state.values[name]);
    changed();
  }

  /** Something the output depends on changed: the next bang runs, and with auto_dump 1 a run is scheduled. */
  function changed() {
    state.changed = true;
    if (state.autorun && state.compiled && !state.syncing) schedule();
  }

  /**
   * fn's changes are applied but run nothing, whatever auto_dump says: for sync, the panel
   * telling the runner the values it holds after a load (a load is not a run).
   */
  function quietly(fn) {
    state.syncing = true;
    try {
      fn();
    } finally {
      state.syncing = false;
    }
  }

  /** bypass 1: no runs; what comes in passes straight through (passThrough). */
  function setBypass(on) {
    const m = flag(on);
    if (m === null) return refuse(`bypass is 0 or 1, got ${on}`);
    state.bypass = m === 1;
    if (state.bypass) pending.cancel();
    hook("bypassed", state.bypass);
    tellPanel("bypass", m);
    echoSetting("bypass", m);
    settingsChanged();
  }

  /** snap 0 semitones, 1 quarter tones, 3 free: the output's pitches. */
  function setSnap(n) {
    const m = Number(n);
    if (!(m in SNAP_STEPS)) return refuse(`snap is 0 (semitones), 1 (quarter tones) or 3 (free), got ${n}`);
    state.snap = m;
    tellPanel("snap", m);
    echoSetting("snap", m);
    settingsChanged();
    changed();
  }

  // ── Settings of the types with a source ──────────────────────────────── //
  // Every runner takes them: a generator keeps them unused, a type uses what it needs.

  /** source_mode 0 destructive (every run asks the roll), 1 non-destructive (the source is held). */
  function setSourceMode(value) {
    const m = flag(value);
    if (m === null) return refuse(`source_mode is 0 (destructive) or 1 (non-destructive), got ${value}`);
    state.destructive = m === 0;
    hook("setting", "source_mode");
    tellPanel("source_mode", m);
    echoSetting("source_mode", m);
    settingsChanged();
  }

  /** process_only_selection 0 the whole score (default), 1 only its selected notes. */
  function setProcessOnlySelection(value) {
    const m = flag(value);
    if (m === null) return refuse(`process_only_selection is 0 (the whole score) or 1 (only the selected notes), got ${value}`);
    const was = state.selectedOnly;
    state.selectedOnly = m === 1;
    if (was !== state.selectedOnly) hook("setting", "process_only_selection");
    tellPanel("process_only_selection", m);
    echoSetting("process_only_selection", m);
    settingsChanged();
    changed();
  }

  /** dump_selection_only: a selector's score out, the selected notes (1, default) or the whole source flagged (0). */
  function setDumpSelectionOnly(value) {
    const m = flag(value);
    if (m === null) return refuse(`dump_selection_only is 0 or 1, got ${value}`);
    state.selectionOnly = m === 1;
    tellPanel("dump_selection_only", m);
    echoSetting("dump_selection_only", m);
    settingsChanged();
    changed();
  }

  /**
   * dump_replacesel 1 (default): a transformer working on the selection (process_only_selection 1)
   * sends only its result, without header, as "addchords replacesel dictionary <name>": the roll
   * replaces its selection with it. 0: the whole score, the other notes put back.
   */
  function setDumpReplaceSel(value) {
    const m = flag(value);
    if (m === null) return refuse(`dump_replacesel is 0 (the whole score) or 1 (addchords replacesel), got ${value}`);
    state.replaceSel = m === 1;
    echoSetting("dump_replacesel", m);
    settingsChanged();
    changed();
  }

  /** involutive 0: sel (adds to the selection), 1: select (toggles). Kept for later: ignored for now. */
  function setInvolutive(value) {
    const m = flag(value);
    if (m === null) return refuse(`involutive is 0 (sel) or 1 (select), got ${value}`);
    state.involutive = m === 1;
    tellPanel("involutive", m);
    echoSetting("involutive", m);
    settingsChanged();
  }

  /** A score at the inlet while bypassed: out of outlet 0 as it came. */
  function passThrough(name) {
    max.outlet(OUT.SCORE, "dictionary", String(name));
  }

  function hasLastScore() {
    const text = lastScore.stringify();
    return Boolean(text && text !== "{}" && JSON.parse(text).voices);
  }

  /** bang: the score of the current settings. The last one again if nothing changed, else a run. */
  function bang() {
    if (!state.compiled || state.bypass) return runNow();
    if (!state.changed && hasLastScore() && !hook("stale")) {
      repeat();
      return done();
    }
    runNow();
  }

  /** A process is done: the bang, after its score. */
  function done() {
    max.outlet(OUT.DONE, "bang");
  }

  /** repeat: the last score sent, out of outlet 0 again (and what the type sends with it). */
  function repeat() {
    if (!hasLastScore()) return refuse("repeat: no score sent yet");
    sendScore(JSON.parse(lastScore.stringify()), state.lastPrefix);
    hook("repeated");
  }

  function deleted() {
    pending.cancel();
    watcher.cancel();
    telling.cancel();
    hook("deleted");
  }

  // ── Compiling and running ─────────────────────────────────────────────── //

  /**
   * The file in hand, compiled for this type. Before the runner has a type the file waits:
   * setType compiles it, so a load and the type can come in either order.
   */
  function compile(before = state.compiled) {
    if (!type) return say(`${basename(state.path)} waits for the type`);
    let next;
    try {
      next = loader.compile(state.text);
      if (next.type !== type.name) {
        throw new Error(`this is a ${type.name}: the file must define ${type.needs}`);
      }
    } catch (e) {
      return fail(state.loading ? `error: impossible to load ${basename(state.path)}: ${e.message || e}` : e);
    }
    state.values = keptValues(next, before);
    state.compiled = next;
    state.changed = true;
    state.presets = next.presets;
    if (!state.presets[state.preset]) state.preset = 0;
    sendSpec();
    say(`loaded ${basename(state.path)}: ${paramspec.describe(next.specs, state.values).join("; ")}`);
    status("algo_loaded", basename(state.path));  // a load is not a run: bang for a score
  }

  /** The loaded algorithm's spec to the panel, with the current values: on every load, and on get_specs. */
  function sendSpec() {
    const compiled = state.compiled;
    const params = compiled.specs.map((s) => Object.assign({}, s, { value: state.values[s.name] }));
    tellPanel("spec", JSON.stringify(Object.assign({
      title: basename(state.path).replace(/\.js$/, ""), description: compiled.description || "", path: state.path,
      type: compiled.type, params,
    }, hook("spec") || {})));
    sendPresets();
  }

  /**
   * get_specs: the spec again, out of outlet 2 (a panel that came later, or was cleared). It
   * always answers on dumpout, as get_name and get_type do: <name> specs 1 (sent), or
   * <name> specs 0 (no algorithm loaded, nothing sent).
   */
  function getSpecs() {
    if (!state.compiled) return status("specs", 0);
    sendSpec();
    status("specs", 1);
  }

  /**
   * get_params: every parameter of the loaded algorithm and its current value, in one list
   * on dumpout: <name> params <param> <value...> <param> <value...> ... (just <name> params
   * when no algorithm is loaded).
   */
  function getParams() {
    const atoms = [];
    for (const spec of state.compiled ? state.compiled.specs : []) {
      atoms.push(spec.name, ...paramspec.valueAtoms(spec, state.values[spec.name]));
    }
    status("params", ...atoms);
  }

  /** get_params_names: the loaded algorithm's parameter names, in one list on dumpout: <name> params_names <param> ... */
  function getParamsNames() {
    status("params_names", ...(state.compiled ? state.compiled.specs.map((spec) => spec.name) : []));
  }

  // ── Presets ──────────────────────────────────────────────────────────── //

  /** To the panel: presets <current slot, 0 none> <stored slots...>. */
  function sendPresets() {
    tellPanel("presets", state.preset, ...presetFile.slots(state.presets));
    settingsChanged();
  }

  /** preset <index> save | recall | remove: slots 1 to 10, kept in the algorithm's file. */
  function preset(index, action) {
    const n = Number(index);
    const what = String(action === undefined ? "recall" : action);
    if (!(Number.isInteger(n) && n >= 1 && n <= presetFile.MAX_SLOT)) {
      return refuse(`preset <index> save|recall|remove: the index is 1 to ${presetFile.MAX_SLOT}, got ${index}`);
    }
    if (!state.compiled) return refuse(`no algorithm loaded (received "preset ${index} ${what}")`);
    if (what === "save") return savePreset(n);
    if (what === "recall") return recallPreset(n);
    if (what === "remove") return removePreset(n);
    refuse(`preset ${index}: save, recall or remove, got ${action}`);
  }

  function savePreset(n) {
    const kept = {};
    for (const spec of state.compiled.specs) kept[spec.name] = copy(state.values[spec.name]);
    const next = Object.assign({}, state.presets, { [n]: kept });
    if (!writePresets(next)) return;
    state.preset = n;
    sendPresets();
    say(`preset ${n} saved`);
  }

  function removePreset(n) {
    if (!state.presets[n]) return;
    const next = Object.assign({}, state.presets);
    delete next[n];
    if (!writePresets(next)) return;
    if (state.preset === n) state.preset = 0;
    sendPresets();
    say(`preset ${n} removed`);
  }

  /** The presets into the file (only their block changes); the watcher does not take it for an edit. */
  function writePresets(next) {
    const text = presetFile.withPresets(state.text, next);
    if (!files.write(state.path, text)) {
      refuse(`cannot write the presets into ${basename(state.path)}`);
      return false;
    }
    state.text = text;
    state.presets = next;
    return true;
  }

  /**
   * A stored preset back: each value to its parameter by name, as param would set it, and one
   * run for all of them (auto_dump 1). A name the algorithm no longer has, or a value it cannot
   * take, is skipped: that parameter keeps its value.
   */
  function recallPreset(n) {
    const stored = state.presets[n];
    if (!stored) return say(`preset ${n} is empty`);
    let any = false;
    for (const spec of state.compiled.specs) {
      if (!(spec.name in stored)) continue;
      let value;
      try {
        value = paramspec.coerce(spec, paramspec.valueAtoms(spec, stored[spec.name]));
      } catch (e) {
        say(`preset ${n}: ${e.message || e}: ${spec.name} keeps its value`);
        continue;
      }
      if (JSON.stringify(value) === JSON.stringify(state.values[spec.name])) continue;
      state.values[spec.name] = value;
      tellPanel("set", spec.name, ...paramspec.valueAtoms(spec, value));
      echoParam(spec, value);
      any = true;
    }
    state.preset = n;
    sendPresets();
    if (any) changed();
  }

  /**
   * The values for a new version of the file (saved while watched, or reloaded).
   * A value the user set (it differs from the old default) carries over when the
   * parameter still means the same: same name, type, kind and unit; clamped to the
   * new range, a menu's only if its option is still there (by name, never by
   * position). Everything else takes the file's (possibly new) default, so a
   * default edited in the file shows at once.
   */
  function keptValues(next, before) {
    const kept = {};
    for (const spec of next.specs) {
      kept[spec.name] = copy(spec.default);
      const old = before && before.specs.find((s) => paramspec.sameMeaning(s, spec));
      const value = state.values[spec.name];
      if (!old || value === undefined || JSON.stringify(value) === JSON.stringify(old.default)) continue;
      if (spec.type === "menu") {
        const hit = spec.options.find((o) => String(o) === String(value));
        if (hit !== undefined) kept[spec.name] = hit;
        continue;
      }
      try {
        kept[spec.name] = paramspec.coerce(spec, paramspec.valueAtoms(old, value));
      } catch (e) {
        // not a value of the new declaration: the default
      }
    }
    return kept;
  }

  function schedule() {
    pending.cancel();
    pending.schedule(DEBOUNCE_MS);
  }

  /** The output a change asked for (auto_dump 1). */
  function autoRun() {
    if (state.bypass) return;
    runNow();
  }

  /** A run: unless the type first asks the roll for the score (request), then runs when it comes in. */
  function runNow() {
    pending.cancel();
    if (!state.compiled || state.bypass) return;
    if (hook("request")) return;
    process();
  }

  /** Run on the score in hand: the score out of outlet 0. */
  function process() {
    pending.cancel();
    if (!state.compiled || state.bypass) return;
    let result;
    let prefix = null;
    try {
      result = loader.run(state.compiled, state.values, hook("source") || null);
      if (result.score && type.output) result.score = type.output(result.score);
      prefix = (result.score && hook("prefix")) || null;
      if (result.score && !prefix) ownMarkers(result.score);  // addchords takes no header
    } catch (e) {
      return fail(e);
    }
    state.changed = false;
    const what = result.score ? "notes" : "notes selected";
    tellPanel("status", "ok", `${result.notes} ${what}, ${result.ms} ms`);
    status("algo_done", result.notes, result.ms);
    hook("ran", result);  // a selector sends its score and commands
    if (result.score) sendScore(result.score, prefix);
    done();
  }

  /**
   * Markers reach the roll only when the algorithm writes some: a score without any has no
   * "markers" in its header, and the roll keeps its own. The one exception is the run after
   * one that wrote markers: it sends an empty list once, so that what the algorithm put in
   * the roll does not stay there when it stops writing it.
   */
  function ownMarkers(score) {
    const markers = score.header && score.header.markers;
    if (Array.isArray(markers) && markers.length) {
      state.wroteMarkers = true;
    } else if (state.wroteMarkers) {
      score.header = Object.assign({}, score.header, { markers: [] });
      state.wroteMarkers = false;
    } else if (score.header && Array.isArray(markers)) {
      delete score.header.markers;  // an empty list it never filled: nothing to say to the roll
    }
  }

  /** A score out of outlet 0, as dictionary <name>; prefix: atoms before it (addchords replacesel). */
  function sendScore(score, prefix = null) {
    snapPitches(score, SNAP_STEPS[state.snap]);
    scoreDict.clear();
    scoreDict.parse(JSON.stringify(score));
    lastScore.clear();
    lastScore.parse(JSON.stringify(score));
    state.lastPrefix = prefix;
    max.outlet(OUT.SCORE, ...(prefix || []), "dictionary", scoreDict.name);
  }

  /** write_to_playground: the last score sent, to <playground>/scores/<name>.json. */
  function writeScore() {
    if (!state.path) return refuse("write_to_playground: no algorithm loaded, so no playground to write to");
    if (!hasLastScore()) return refuse("write_to_playground: no score sent yet");
    const playground = state.path.replace(/[^\/:]*$/, "").replace(/[^\/:]+[\/:]$/, "");
    const path = playground + "scores/" + state.name + ".json";
    if (!files.write(path, lastScore.stringify())) return refuse(`write_to_playground: could not write ${path}`);
    tellPanel("status", "ok", `score written to ${path}`);
  }

  function checkFile() {
    if (!state.path || !state.watching) return;
    const text = files.read(state.path);
    if (text !== null && text !== state.text) {
      state.text = text;
      say(`${basename(state.path)} changed on disk`);
      compile();
    }
  }

  return {
    OUT, state, files, max,
    say, fail, refuse, status, tellPanel, flag,
    setType, setname, getSpecs, getParams, getParamsNames, reportSettings, load, loadAlgo, tryLoadAlgo, reload, autoDump, verbose, watch, setParam,
    preset,
    changed, quietly, setBypass, setSourceMode, setProcessOnlySelection, setDumpSelectionOnly, setDumpReplaceSel, setInvolutive, setSnap, passThrough, bang, repeat, runNow, process, schedule, sendScore, writeScore, deleted,
    get type() { return type; },
  };
}

module.exports = { createEngine, OUT, flag };
