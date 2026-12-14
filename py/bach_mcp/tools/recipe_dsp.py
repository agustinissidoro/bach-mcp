"""recipe_dsp.py: the DSP a buffer recipe never writes itself (send_buffer_process's static check).

A recipe composes: it chooses material, calls engines, treatments and effects, sets their amounts and
curves, and places the results. The processing is the library's, written and tested once; every
version written inside a recipe sounded bad. What is refused here, each time with what does it:

  - modules and calls that are signal processing: scipy.signal / ndimage / fft, numpy.fft, a window
    (np.hanning ...), np.convolve, ac.stft, librosa's effects, decompositions, resampling, inverses and
    synthesis; getattr on a module (a name hidden from the check);
  - pedalboard (a recipe may not import it: buffer_process_tools.ALLOWED; read here too, for the reason);
    its codecs are ap.crush(codec=);
    the user's own plugins only through audio_plugins (ap), which keeps allow_vst and plugins.json;
  - numpy on samples. What holds a sound is followed through the file (a light data flow: the names
    that hold samples, the names that hold arrays numpy made, what each helper function returns), and
    on samples only this passes: slicing and joining, silence, a gain of one number, adding sounds,
    measuring them. Not a moving gain (fade, crossfade, envelope, a sine multiplied in), waveshaping
    (tanh, clip), a running sum or difference, reading at moving positions, numpy noise or tones;
  - loops that write sound: a sample-by-sample recursion (a filter, an envelope, a delay), overlap-add
    or tiling (a granulator, a stutter, a looper), a loop stepping through the samples.

Everything here reads the code (ast); nothing runs.
"""

from __future__ import annotations

import ast
from typing import Any, Dict, Iterable, List, Optional, Set

LIBRARY = ("audio_core", "audio_treat", "audio_engines", "audio_plugins", "audio_compose", "audio_corpus",
           "audio_reference", "audio_space")
ANALYSIS = ("numpy", "scipy", "sklearn", "librosa", "math", "cmath", "statistics")   # their calls are checked on samples

SPECTRAL = ("spectral work is the library's: ae.morph, ae.cross, ae.vocoder, at.match_spectrum, "
            "at.blur, at.spectral_gate, at.imprint, at.dissolve")
DSP_HAND = {   # module (as imported) -> why and what instead
    "scipy.signal": "filters, convolution and spectra are the library's: ap.eq (its bands may be curves) or at.band (filters), "
                    "ap.space(ir=<a recorded space>) or at.convolve (convolution), at.envelope / ac.follow (envelopes)",
    "scipy.ndimage": "smoothing and envelopes are the library's: at.envelope(x, sr, ms), ac.follow, ac.drift",
    "scipy.fft": SPECTRAL,
    "scipy.fftpack": SPECTRAL,
    "numpy.fft": SPECTRAL,
    "numpy.lib.stride_tricks": "cutting a sound into frames is the library's: ae.grains, ae.hold, ae.mosaic; "
                               "spectral work: " + SPECTRAL.split(": ", 1)[1],
    "librosa.effects": "at.stretch, at.pitch, at.harmonic / at.percussive, at.split",
    "librosa.decompose": "at.layers, at.decompose, at.harmonic / at.percussive",
    "librosa.feature.inverse": "a sound made back from features: ae.morph, ae.cross, at.recompose",
    "sklearn.decomposition": "a sound taken apart: at.layers, at.decompose (heard with at.rebuild), at.split",
}
DSP_CALLS = {   # a call written by hand (of numpy, scipy, audio_core, librosa) -> what instead
    "convolve": "ap.space(ir=<a recorded space>) or at.convolve (convolution), at.envelope / ac.follow (smoothing)",
    "correlate": "the library's calls align by themselves (ae.texture, ae.hold); ac.follow for a level that follows",
    "stft": SPECTRAL, "istft": SPECTRAL, "cqt": SPECTRAL, "icqt": SPECTRAL, "vqt": SPECTRAL,
    "pseudo_cqt": SPECTRAL, "hybrid_cqt": SPECTRAL, "reassigned_spectrogram": SPECTRAL, "iirt": SPECTRAL,
    "lfilter": "ap.eq (its bands may be curves) or at.band", "sosfilt": "ap.eq (its bands may be curves) or at.band", "filtfilt": "ap.eq (its bands may be curves) or at.band",
    "phase_vocoder": "at.stretch / ae.hold",
    "griffinlim": "ae.morph, ae.cross, at.recompose", "griffinlim_cqt": "ae.morph, ae.cross, at.recompose",
    "resample": "at.varispeed (pitch and length, as tape), at.stretch, at.pitch, ap.crush(rate_hz=)",
    "mu_compress": "waveshaping: ap.saturate", "mu_expand": "waveshaping: ap.saturate",
    "frame": "cutting a sound into frames is the library's: ae.grains, ae.hold, ae.mosaic",
    "tone": "material comes from the source, the database or a reference; a ringing pitch: ae.resonator",
    "chirp": "material comes from the source, the database or a reference; a glide: at.glide",
    "clicks": "material comes from the source, the database or a reference; repeats: ae.stutter",
}
WINDOWS = ("hanning", "hamming", "blackman", "bartlett", "kaiser")
WINDOW_WHY = ("a window is for grains or frames, and the library makes them: ae.grains (a cloud), ae.hold, "
              "ae.texture, ae.stutter; a gain that moves: at.shape(x, curve), ac.fade")

PEDAL_ALLOWED = ("MP3Compressor", "GSMFullRateCompressor")   # what nothing else has: run through at.fx
PEDAL_INSTEAD = {   # pedalboard what the library or ap does -> what instead
    "Pedalboard": "a chain is written as library calls; ae.finish for the end of it",
    "LowpassFilter": "ap.eq(x, sr, [{\"shape\": \"High Cut\", \"frequency\": hz}])", "HighpassFilter": "ap.eq(x, sr, [{\"shape\": \"Low Cut\", \"frequency\": hz}])",
    "LadderFilter": "ap.eq (a band's q for the resonance)", "PeakFilter": "ap.eq (a Bell band)",
    "LowShelfFilter": "ap.eq (a Low Shelf band), or ae.finish(body=) at the end",
    "HighShelfFilter": "ap.eq (a High Shelf band), or ae.finish(bright=) at the end",
    "IIRFilter": "ap.eq", "Compressor": "ap.compress(x, sr, \"<character>\", amount) or ae.finish(glue=)",
    "Limiter": "nothing: every result ends through a limiter after your code", "NoiseGate": "at.spectral_gate",
    "Reverb": "ap.space(x, sr, \"<character>\", size, wet); a recorded space ap.space(ir=)",
    "Convolution": "ap.space(ir=<a recorded space>) or at.convolve",
    "Distortion": "ap.saturate(x, sr, \"<character>\", amount)", "Clipping": "ap.saturate(\"crunch\")",
    "Gain": "a multiplication by one number (y * ac.db(-6)) or s.gain(db)", "Invert": "a multiplication (-y)",
    "Delay": "ap.echo", "Bitcrush": "ap.crush", "Resample": "ap.crush(rate_hz=)",
    "PitchShift": "at.pitch", "time_stretch": "at.stretch / ae.hold",
    "Chorus": "ap.modulate(x, sr, \"chorus\" or \"ensemble\", depth=, wet=)",
    "Phaser": "ap.modulate(x, sr, \"phaser\", depth=, wet=)",
    "load_plugin": "the user's plugins only through ap: the job verbs or ap.use(x, sr, \"<plugin>\", preset=) "
                   "(they keep the instance's allow_vst and the plugin files' \"use\")",
    "VST3Plugin": "the user's plugins only through ap (ap.use)", "AudioUnitPlugin": "the user's plugins only through ap (ap.use)",
    "ExternalPlugin": "the user's plugins only through ap (ap.use)",
}

# numpy and its kind on samples
NP_KEEP = {   # fine on samples: the result is still the sound (or a piece of it)
    "asarray", "array", "ascontiguousarray", "asfortranarray", "copy", "float32", "float64", "concatenate",
    "stack", "vstack", "hstack", "column_stack", "dstack", "append", "pad", "atleast_1d", "atleast_2d",
    "reshape", "squeeze", "expand_dims", "transpose", "swapaxes", "moveaxis", "flip", "fliplr", "flipud",
    "zeros_like", "ones_like", "empty_like", "full_like", "split", "array_split", "nan_to_num", "abs",
    "absolute", "isfinite", "isnan", "shape", "size", "ndim", "repeat", "broadcast_to", "real", "imag"}
NP_MEASURE = {   # what measures a sound: the result is a number (or numbers), not a sound
    "max", "min", "amax", "amin", "mean", "median", "sum", "std", "var", "ptp", "percentile", "quantile",
    "argmax", "argmin", "count_nonzero", "any", "all", "nanmax", "nanmin", "nanmean", "average", "norm",
    "allclose", "array_equal", "corrcoef", "histogram", "nonzero", "argwhere", "flatnonzero"}
NP_METHODS_KEEP = {"astype", "copy", "reshape", "transpose", "squeeze", "ravel", "flatten", "swapaxes", "view"}
NP_METHODS_DSP = {"cumsum", "cumprod", "clip", "round", "dot", "prod"}
MAKERS = {   # numpy (and random) calls that make an array of their own: a ramp, an oscillator, noise
    "linspace", "arange", "logspace", "geomspace", "sin", "cos", "tan", "exp", "exp2", "sinc", "power",
    "cumsum", "outer", "meshgrid", "tile"}
OSCILLATORS = {"sin", "cos", "tan", "sinc", "sawtooth", "square"}
NOISE_ANY = {"standard_normal", "rand", "randn", "random", "random_sample", "standard_cauchy",
             "standard_exponential"}   # an array from their first argument
NOISE_SIZED = {"normal", "uniform", "laplace", "exponential", "logistic", "poisson", "beta", "gamma",
               "triangular"}   # an array from their third argument or size=
LIB_MEASURE = {"to_db", "db", "ms", "loud_until", "level_at", "loudness", "reverberation_ms", "reverberation_of", "closeness", "timbre",
               "rng", "material", "corpus", "find", "children", "freesound_info", "process_tools", "chances",
               "seeds", "run_key", "is_curve", "partials"}
LIB_CURVES = {"curve", "lfo", "drift", "follow", "envelope", "as_curve", "values", "follower"}
SOUND_MAKERS = {"sound", "sounds", "become", "first", "last", "source", "Sound", "render", "samples", "toward",
                "process"}
BUILTIN_NUMBER = {"len", "float", "int", "bool", "round", "abs", "str", "repr", "isinstance", "type", "id",
                  "hash", "print"}

NP_INSTEAD = {   # numpy on samples -> what does it
    "tanh": "waveshaping: ap.saturate(x, sr, \"<character>\", amount)",
    "arctan": "waveshaping: ap.saturate", "arctanh": "waveshaping: ap.saturate",
    "sign": "waveshaping: ap.saturate(\"crunch\")",
    "clip": "clipping: ap.saturate(\"crunch\"); for the level, nothing: every result ends "
            "through a limiter after your code",
    "maximum": "clipping or rectifying: ap.saturate (\"crunch\", \"rectify\")",
    "minimum": "clipping or rectifying: ap.saturate (\"crunch\", \"rectify\")",
    "round": "quantising: ap.crush(bits=)", "rint": "quantising: ap.crush(bits=)",
    "around": "quantising: ap.crush(bits=)", "floor": "quantising: ap.crush(bits=)",
    "cumsum": "a running sum is a filter or an envelope: ap.eq, at.envelope, ac.follow",
    "diff": "a difference is a filter: ap.eq (a Low Cut band), at.transients",
    "gradient": "a difference is a filter: ap.eq (a Low Cut band), at.transients",
    "interp": "reading a sound at moving positions: at.varispeed, at.stretch, at.pitch, ae.hold, ae.grains",
    "roll": "a shifted copy is an echo: ap.echo; a sound placed later: layer.place(at_ms=)",
    "tile": "repeats: ae.stutter, ae.texture (no seam), ae.grains",
    "where": "a gate written by hand: at.spectral_gate, at.duck, at.transients",
    "sin": "an oscillator by hand: a moving amount is ac.lfo; a tremolo ap.modulate(\"tremolo\"); a tone is "
           "material, or ae.resonator", "cos": "an oscillator by hand: ac.lfo, ap.modulate(\"tremolo\"), ae.resonator",
    "exp": "waveshaping or an envelope by hand: ap.saturate, at.shape(x, curve), ac.fade",
    "log": "waveshaping by hand: ap.saturate", "power": "waveshaping by hand: ap.saturate",
    "multiply": "a gain that moves: at.shape(x, curve), ac.fade; X becoming Y: ae.morph",
    "outer": "a sound made with numpy: material comes from the source, the database or a reference",
    "dot": "a mix by matrix: ac.mix, layer.place(pan=), at.pan, at.width",
}
LOOP_RECURSION = ("a sample-by-sample recursion is a filter, an envelope or an echo written by hand: ap.eq, "
                  "at.envelope / ac.follow, ap.echo")
LOOP_OLA = ("adding pieces into a sound in a loop is a granulator, a stutter or a looper written by hand: ae.grains "
            "(a cloud), ae.stutter (repeats), ae.texture (a steady sound for any length), ae.hold; sounds at "
            "chosen times: layer.place(sound, at_ms=...)")
LOOP_SAMPLES = ("a loop stepping through the samples is DSP by hand: ae.grains, ae.hold, ae.stutter, ae.mosaic; "
                "to treat parts, s.slice(start_ms, end_ms), at.attack / at.body, and place them")


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def _refuse(node: ast.AST, error: str) -> Dict[str, Any]:
    return {"line": getattr(node, "lineno", None), "error": error}


class _Rules:
    def __init__(self, tree: ast.AST):
        self.tree = tree
        self.alias: Dict[str, str] = {}   # local name -> full module or object
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    self.alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                for a in node.names:
                    self.alias[a.asname or a.name] = f"{node.module}.{a.name}"
        self.functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        # names live in the function (or lambda) that assigns them: (scope, name); a name is looked up
        # in its own function, then the ones around it, then the module (scope 0)
        self.chain: Dict[int, tuple] = {}
        self._scope(tree, (0,))
        self.samples: Set[tuple] = set()
        self.arrays: Set[tuple] = set()
        self.noise: Set[tuple] = set()
        self.lengths: Set[tuple] = set()
        self.returning: Set[str] = set()   # helper functions that return samples
        self.measuring: Set[int] = set()   # ids of nodes inside a measure (their samples are measured)

    # ── names ── #

    def _scope(self, node: ast.AST, chain: tuple) -> None:
        self.chain[id(node)] = chain
        inner = (id(node),) + chain if isinstance(node, (ast.FunctionDef, ast.Lambda)) else chain
        if isinstance(node, (ast.FunctionDef, ast.Lambda)):
            for a in node.args.args + node.args.kwonlyargs + node.args.posonlyargs:
                self.chain[id(a)] = inner
        for child in ast.iter_child_nodes(node):
            self._scope(child, inner if child is not getattr(node, "decorator_list", None) else chain)

    def has(self, names: Set[tuple], node: ast.AST) -> bool:
        """Is this Name in the set, seen from where it is used."""
        return isinstance(node, ast.Name) and any((sc, node.id) in names for sc in self.chain.get(id(node), (0,)))

    def put(self, names: Set[tuple], node: ast.AST, name: str) -> None:
        """name assigned where node is (in its innermost function)."""
        names.add((self.chain.get(id(node), (0,))[0], name))

    def param(self, names: Set[tuple], fn: ast.AST, name: str) -> None:
        names.add((id(fn), name))

    def full(self, node: ast.AST) -> str:
        """The dotted name a reference stands for, through the imports ("" for a local value)."""
        name = _dotted(node)
        if not name:
            return ""
        head = name.split(".")[0]
        if head not in self.alias:
            return ""
        return name.replace(head, self.alias[head], 1)

    def library(self, full: str) -> bool:
        return full.split(".")[0] in LIBRARY

    # ── modules, calls, windows, pedalboard ── #

    def modules(self) -> Optional[Dict[str, Any]]:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    for bad, why in DSP_HAND.items():
                        if a.name == bad or a.name.startswith(bad + "."):
                            return _refuse(node, f"import {a.name}: a recipe writes no DSP of its own; {why}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                for a in node.names:
                    full = f"{node.module}.{a.name}"
                    for bad, why in DSP_HAND.items():
                        if node.module == bad or node.module.startswith(bad + ".") or full == bad \
                                or full.startswith(bad + "."):
                            return _refuse(node, f"from {node.module} import {a.name}: a recipe writes no DSP of "
                                           f"its own; {why}")
                    if node.module == "pedalboard" and a.name not in PEDAL_ALLOWED:
                        return _refuse(node, self._pedal_why(a.name))
                    if node.module.split(".")[0] == "numpy" and a.name in WINDOWS:
                        return _refuse(node, f"numpy.{a.name}: {WINDOW_WHY}")
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("getattr", "setattr") \
                    and node.args and self.full(node.args[0]):
                return _refuse(node, f"{node.func.id} on a module hides what is called: name it "
                               f"({_dotted(node.args[0])}.<name>)")
            elif isinstance(node, (ast.Attribute, ast.Name)) and isinstance(getattr(node, "ctx", None), ast.Load):
                full = self.full(node)
                if not full:
                    continue
                for bad, why in DSP_HAND.items():
                    if full == bad or full.startswith(bad + "."):
                        return _refuse(node, f"{_dotted(node)}: a recipe writes no DSP of its own; {why}")
                parts = full.split(".")
                if parts[0] == "numpy" and parts[-1] in WINDOWS:
                    return _refuse(node, f"{_dotted(node)}: {WINDOW_WHY}")
                if parts[0] == "pedalboard" and len(parts) > 1 and parts[1] not in PEDAL_ALLOWED:
                    return _refuse(node, self._pedal_why(parts[1]))
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            full = self.full(node.func)
            last = full.split(".")[-1] if full else ""
            if last in DSP_CALLS and full.split(".")[0] in ("numpy", "scipy", "audio_core", "librosa"):
                return _refuse(node, f"{_dotted(node.func)}: a recipe writes no DSP of its own; {DSP_CALLS[last]}")
        return None

    @staticmethod
    def _pedal_why(name: str) -> str:
        if name in PEDAL_INSTEAD:
            return f"pedalboard.{name}: {PEDAL_INSTEAD[name]}"
        return (f"pedalboard.{name}: a recipe does not use pedalboard; its codecs are s.crush(codec=\"mp3\" or "
                "\"gsm\"), every other effect a verb of s (s.saturate, s.eq, s.space ...)")

    def pedal_run_directly(self) -> Optional[Dict[str, Any]]:
        """A pedalboard codec is run only by at.fx(x, sr, plugin) / s.fx(plugin), where the audit hears it."""
        made: Set[str] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and \
                    self.full(node.value.func).startswith("pedalboard."):
                made.update(t.id for t in node.targets if isinstance(t, ast.Name))
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            target = fn.value if isinstance(fn, ast.Attribute) and fn.attr in ("process", "__call__") else fn
            plugin = (isinstance(target, ast.Call) and self.full(target.func).startswith("pedalboard.")) or \
                     (isinstance(target, ast.Name) and target.id in made)
            if plugin:
                return _refuse(node, "a pedalboard plugin is run by at.fx(x, sr, plugin) or s.fx(plugin), never "
                               "called on samples itself (the listen test hears it there)")
        return None

    # ── what holds samples ── #

    def is_samples(self, node: Optional[ast.AST]) -> bool:
        if node is None:
            return False
        if isinstance(node, ast.Name):
            return self.has(self.samples, node)
        if isinstance(node, ast.Attribute):
            if node.attr == "samples":
                return True
            return node.attr in ("T", "real", "imag", "flat") and self.is_samples(node.value)
        if isinstance(node, ast.Subscript):
            return self.is_samples(node.value)
        if isinstance(node, ast.Starred):
            return self.is_samples(node.value)
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return any(self.is_samples(e) for e in node.elts)
        if isinstance(node, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            return self.is_samples(node.elt)
        if isinstance(node, ast.IfExp):
            return self.is_samples(node.body) or self.is_samples(node.orelse)
        if isinstance(node, ast.BinOp):
            return self.is_samples(node.left) or self.is_samples(node.right)
        if isinstance(node, ast.UnaryOp):
            return self.is_samples(node.operand)
        if isinstance(node, ast.Call):
            return self._call_samples(node)
        return False

    def _args(self, node: ast.Call) -> List[ast.AST]:
        return list(node.args) + [k.value for k in node.keywords]

    def _axis(self, node: ast.Call) -> bool:
        return any(k.arg in ("axis", "keepdims") for k in node.keywords) or len(node.args) > 1

    def _call_samples(self, node: ast.Call) -> bool:
        fn = node.func
        full = self.full(fn)
        args = self._args(node)
        if full:
            last = full.split(".")[-1]
            if self.library(full):
                if last in LIB_MEASURE or last in LIB_CURVES:
                    return False
                return last in SOUND_MAKERS or any(self.is_samples(a) for a in args)
            if full.split(".")[0] in ANALYSIS:
                if last in NP_MEASURE:
                    return self._axis(node) and any(self.is_samples(a) for a in args)
                return last in NP_KEEP and any(self.is_samples(a) for a in args)
            return False
        if isinstance(fn, ast.Name):
            if fn.id in BUILTIN_NUMBER:
                return False
            if fn.id in self.functions:
                return fn.id in self.returning
            if fn.id in ("list", "tuple", "sorted", "reversed", "sum", "max", "min"):
                return any(self.is_samples(a) for a in node.args)
            return False
        if isinstance(fn, ast.Attribute):
            if fn.attr in SOUND_MAKERS:
                return True
            if fn.attr in LIB_MEASURE or fn.attr in LIB_CURVES or fn.attr in ("place",):
                return False
            if self.is_samples(fn.value):
                if fn.attr in NP_MEASURE:
                    return self._axis(node)
                return True   # a Sound's method (a treatment, an engine) or an array's that keeps it
        return False

    def is_array(self, node: Optional[ast.AST]) -> bool:
        """An array numpy made (a ramp, an oscillator, noise) or a curve: a gain that moves when it multiplies a sound."""
        if node is None or self.is_samples(node):
            return False
        if isinstance(node, ast.Name):
            return self.has(self.arrays, node)
        if isinstance(node, ast.Subscript):   # a part of it (a slice) is still an array; one element is a number
            return self._sliced(node) and self.is_array(node.value)
        if isinstance(node, ast.BinOp):
            return self.is_array(node.left) or self.is_array(node.right)
        if isinstance(node, ast.UnaryOp):
            return self.is_array(node.operand)
        if isinstance(node, ast.Call):
            if self.is_noise(node):
                return True
            full = self.full(node.func)
            last = full.split(".")[-1] if full else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
            if full and self.library(full):
                return last in LIB_CURVES
            if full and full.split(".")[0] in ANALYSIS:
                if last in NP_MEASURE and not self._axis(node):
                    return False
                return last in MAKERS or any(self.is_array(a) for a in self._args(node))
            if isinstance(node.func, ast.Attribute) and node.func.attr == "values":
                return True
            if isinstance(node.func, ast.Attribute) and node.func.attr in NP_METHODS_KEEP:
                return self.is_array(node.func.value)
        return False

    def is_noise(self, node: Optional[ast.AST]) -> bool:
        """Noise or a tone made with numpy: a sound that comes from no material."""
        if node is None or self.is_samples(node):
            return False
        if isinstance(node, ast.Name):
            return self.has(self.noise, node)
        if isinstance(node, (ast.BinOp,)):
            return self.is_noise(node.left) or self.is_noise(node.right)
        if isinstance(node, ast.UnaryOp):
            return self.is_noise(node.operand)
        if isinstance(node, ast.Subscript):
            return self._sliced(node) and self.is_noise(node.value)
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
            sized = any(k.arg == "size" for k in node.keywords)
            if name in NOISE_ANY and (node.args or sized):
                return True
            if name in NOISE_SIZED and (len(node.args) >= 3 or sized):
                return True
            full = self.full(fn)
            if full.split(".")[0] in ("numpy", "scipy") and full.split(".")[-1] in OSCILLATORS:
                return any(self.is_array(a) for a in node.args) and self._over_samples(node.args)
            if isinstance(fn, ast.Attribute) and fn.attr in NP_METHODS_KEEP:
                return self.is_noise(fn.value)
            if full and full.split(".")[0] in ANALYSIS and full.split(".")[-1] in NP_KEEP:
                return any(self.is_noise(a) for a in node.args)
        return False

    def is_length(self, node: Optional[ast.AST]) -> bool:
        if node is None:
            return False
        if isinstance(node, ast.Name):
            return self.has(self.lengths, node) or (self.rate is not None and node.id == self.rate)
        if isinstance(node, ast.Call) and self.full(node.func) == "audio_core.ms":
            return True   # a time in frames
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len":
            return bool(node.args) and self.is_samples(node.args[0])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("int", "min", "max"):
            return any(self.is_length(a) for a in node.args)
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "shape":
            frames = isinstance(node.slice, ast.Constant) and node.slice.value == 0   # shape[1]: the channels
            return frames and self.is_samples(node.value.value)
        if isinstance(node, ast.BinOp):
            return self.is_length(node.left) or self.is_length(node.right)
        return False

    @staticmethod
    def _sliced(node: ast.Subscript) -> bool:
        index = node.slice
        return isinstance(index, ast.Slice) or (isinstance(index, ast.Tuple) and any(
            isinstance(e, ast.Slice) or (isinstance(e, ast.Constant) and e.value is None) for e in index.elts))

    def follow(self) -> None:
        """The names that hold samples, arrays, noise, lengths; the helpers that return samples (to a fixed point)."""
        process = self.functions.get("process")
        entries = [process] if process is not None else [f for n, f in self.functions.items() if n.startswith("plan_")]
        self.rate = None
        for entry in entries:   # process, or each plan's own function (the runner calls it with x, sr, p)
            if entry.args.args:
                self.param(self.samples, entry, entry.args.args[0].arg)
                if len(entry.args.args) > 1:
                    self.rate = entry.args.args[1].arg   # sr: a time times sr is in frames
        passed_by_name = set()   # helpers handed to a call (layer.master(fn), at.attacks(x, sr, fn) ...)
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                for a in node.args:
                    if isinstance(a, ast.Name) and a.id in self.functions:
                        passed_by_name.add(a.id)
                for k in node.keywords:
                    if isinstance(k.value, ast.Name) and k.value.id in self.functions and k.arg != "key":
                        passed_by_name.add(k.value.id)
        keyed = {id(k.value) for n in ast.walk(self.tree) if isinstance(n, ast.Call) for k in n.keywords
                 if k.arg == "key"}
        for _ in range(12):
            before = (len(self.samples), len(self.arrays), len(self.noise), len(self.lengths), len(self.returning))
            for name in passed_by_name:
                fn = self.functions[name]
                if fn.args.args:
                    self.param(self.samples, fn, fn.args.args[0].arg)
            for node in ast.walk(self.tree):
                if isinstance(node, ast.Lambda) and id(node) not in keyed and node.args.args:
                    self.param(self.samples, node, node.args.args[0].arg)
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in self.functions:
                    fn = self.functions[node.func.id]
                    params = [a.arg for a in fn.args.args]
                    for i, a in enumerate(node.args):
                        if i < len(params) and self.is_samples(a):
                            self.param(self.samples, fn, params[i])
                    for k in node.keywords:
                        if k.arg in params and self.is_samples(k.value):
                            self.param(self.samples, fn, k.arg)
                elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and node.value is not None:
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    value = node.value
                    if isinstance(node, ast.AugAssign):
                        value = ast.BinOp(left=node.target, op=node.op, right=node.value)
                    for t in targets:
                        for name in self._names(t):
                            if self.is_samples(value):
                                self.put(self.samples, t, name)
                            elif self.is_noise(value):
                                self.put(self.noise, t, name)
                                self.put(self.arrays, t, name)
                            elif self.is_array(value):
                                self.put(self.arrays, t, name)
                            if self.is_length(value):
                                self.put(self.lengths, t, name)
                elif isinstance(node, (ast.For, ast.comprehension)) and self.is_samples(node.iter):
                    for name in self._names(node.target):
                        self.put(self.samples, node.target, name)
            for name, fn in self.functions.items():
                if name != "process" and any(isinstance(r, ast.Return) and self.is_samples(r.value)
                                             for r in ast.walk(fn)):
                    self.returning.add(name)
            if before == (len(self.samples), len(self.arrays), len(self.noise), len(self.lengths), len(self.returning)):
                break

    @staticmethod
    def _names(target: ast.AST) -> Iterable[str]:
        if isinstance(target, ast.Name):
            yield target.id
        elif isinstance(target, (ast.Tuple, ast.List)):
            for e in target.elts:
                yield from _Rules._names(e)
        elif isinstance(target, ast.Starred):
            yield from _Rules._names(target.value)

    # ── what is done to samples ── #

    def _mark_measures(self) -> None:
        """Nodes inside a measure (np.max(...), float(...), a comparison, librosa's analysis ...): samples
        there are measured, not processed."""
        def inside(node):
            for sub in ast.walk(node):
                self.measuring.add(id(sub))
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Compare):
                inside(node)
            elif isinstance(node, ast.Call):
                full = self.full(node.func)
                last = full.split(".")[-1] if full else ""
                fn = node.func
                if full and full.split(".")[0] in ANALYSIS and last in NP_MEASURE and not self._axis(node):
                    for a in self._args(node):
                        inside(a)
                elif full.startswith("librosa.") and not any(full.startswith(f"librosa.{m}") for m in
                                                             ("effects", "decompose", "feature.inverse")):
                    for a in self._args(node):
                        inside(a)   # librosa's analysis (feature, onset, beat, pyin ...) measures
                elif full and self.library(full) and last in LIB_MEASURE | {"follow", "envelope"}:
                    for a in self._args(node):
                        inside(a)
                elif isinstance(fn, ast.Name) and fn.id in ("float", "int", "len", "bool"):
                    for a in node.args:
                        inside(a)
                elif isinstance(fn, ast.Attribute) and fn.attr in NP_MEASURE and not self._axis(node):
                    inside(fn.value)

    def on_samples(self) -> Optional[Dict[str, Any]]:
        self._mark_measures()
        for node in ast.walk(self.tree):
            if id(node) in self.measuring:
                continue
            found = self._numpy_call(node) or self._operation(node) or self._reading(node) or self._made(node)
            if found:
                return found
        return self._loops()

    def _numpy_call(self, node: ast.AST) -> Optional[Dict[str, Any]]:
        if not isinstance(node, ast.Call):
            return None
        fn = node.func
        full = self.full(fn)
        if full and full.split(".")[0] in ANALYSIS and not full.startswith("librosa."):
            last = full.split(".")[-1]
            touched = [a for a in self._args(node) if self.is_samples(a)]
            if not touched:
                return None
            if last == "repeat":
                axis = next((k.value for k in node.keywords if k.arg == "axis"), node.args[2] if len(node.args) > 2 else None)
                if isinstance(axis, ast.Constant) and axis.value in (1, -1):
                    return None
                if isinstance(axis, ast.UnaryOp) and isinstance(axis.operand, ast.Constant) and axis.operand.value == 1:
                    return None
                return _refuse(node, f"{_dotted(fn)} along the samples repeats or holds them: ae.stutter (repeats), "
                               "ap.crush(rate_hz=) (held samples), ae.hold (slower)")
            if last == "pad":
                mode = next((k.value for k in node.keywords if k.arg == "mode"), node.args[2] if len(node.args) > 2 else None)
                if mode is None or (isinstance(mode, ast.Constant) and mode.value == "constant"):
                    return None
                return _refuse(node, f"{_dotted(fn)} with mode {ast.unparse(mode)} repeats or mirrors the sound: "
                               "ae.texture (a steady sound for any length), ae.stutter; silence: np.pad (constant)")
            if last in NP_KEEP or last in NP_MEASURE:
                return None
            why = NP_INSTEAD.get(last, "the library does it (chain rule 7)")
            return _refuse(node, f"{_dotted(fn)} on a sound is DSP written by hand; {why}")
        if isinstance(fn, ast.Attribute) and fn.attr in NP_METHODS_DSP and self.is_samples(fn.value) \
                and not self.full(fn.value):
            why = NP_INSTEAD.get(fn.attr, "the library does it (chain rule 7)")
            return _refuse(node, f".{fn.attr}() on a sound is DSP written by hand; {why}")
        return None

    def _operation(self, node: ast.AST) -> Optional[Dict[str, Any]]:
        if not isinstance(node, ast.BinOp):
            return None
        left, right = node.left, node.right
        if isinstance(node.op, (ast.Mult, ast.Div, ast.MatMult)):
            for a, b in ((left, right), (right, left)):
                if self.is_samples(a) and self.is_samples(b):
                    return _refuse(node, "a sound multiplied by a sound is ring modulation or an envelope written by "
                                   "hand: ap.modulate(x, sr, \"ring\", rate_hz=), at.shape(x, curve), at.duck, ae.cross / ae.vocoder")
                if self.is_samples(a) and self.is_array(b):
                    return _refuse(node, "a sound multiplied by an array or a curve is a gain that moves (a fade, a "
                                   "crossfade, an envelope, a tremolo) written by hand: at.shape(x, curve), "
                                   "ac.fade(x, sr, in_ms, out_ms), ap.modulate(\"tremolo\"); X becoming Y: ae.morph; "
                                   "a gain of one number is fine (y * 0.5)")
        if isinstance(node.op, (ast.Add, ast.Sub)):
            for a, b in ((left, right), (right, left)):
                if self.is_samples(a) and (self.is_noise(b) or self.is_array(b)):
                    return _refuse(node, "noise, a tone or an array made with numpy added to a sound: material comes "
                                   "from the source, the database or a reference (a hiss: a role found by words); "
                                   "sounds are added with layer.place or ac.mix")
        if isinstance(node.op, ast.Pow) and self.is_samples(left):
            return _refuse(node, "a sound raised to a power is waveshaping: ap.saturate (to measure a "
                           "level: at.loudness, ac.to_db)")
        return None

    def _reading(self, node: ast.AST) -> Optional[Dict[str, Any]]:
        """A sound read at moving positions (an index array) or every Nth sample (a slice step)."""
        if not isinstance(node, ast.Subscript) or not self.is_samples(node.value):
            return None
        index = node.slice
        parts = index.elts if isinstance(index, ast.Tuple) else [index]
        first = parts[0] if parts else None
        if isinstance(first, ast.Slice) and first.step is not None:
            step = first.step
            value = step.value if isinstance(step, ast.Constant) else (-step.operand.value if isinstance(step, ast.UnaryOp)
                                                                     and isinstance(step.operand, ast.Constant) else None)
            if value not in (1, -1):
                return _refuse(node, "every Nth sample is resampling by hand: at.varispeed (faster, higher), "
                               "ap.crush(rate_hz=) (a lower rate), at.stretch / ae.hold (another length)")
        if first is not None and not isinstance(first, ast.Slice) and (self.is_array(first) or self.is_samples(first)):
            return _refuse(node, "a sound read at an array of positions is resampling or scrubbing by hand: "
                           "at.varispeed, at.stretch, at.pitch, ae.hold (scan), ae.grains (position)")
        return None

    def _made(self, node: ast.AST) -> Optional[Dict[str, Any]]:
        """Noise or a tone made with numpy, given as a sound: returned, placed, or fed to the library."""
        if isinstance(node, ast.Return) and self.is_noise(node.value):
            return _refuse(node, "a sound made with numpy (noise, a tone): material comes from the source, the "
                           "database or a reference; a ringing pitch: ae.resonator")
        if isinstance(node, ast.Call):
            full = self.full(node.func)
            name = node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id \
                if isinstance(node.func, ast.Name) else ""
            if (full and self.library(full)) or name in ("place", "Sound", "mix", "then") or \
                    (isinstance(node.func, ast.Attribute) and self.is_samples(node.func.value)):
                for a in self._args(node):
                    if self.is_noise(a):
                        return _refuse(node, "noise or a tone made with numpy, used as a sound: material comes from "
                                       "the source, the database or a reference (a hiss, a hum: a role found by "
                                       "words); a ringing pitch: ae.resonator")
        if isinstance(node, ast.Call) and self.full(node.func).split(".")[0] in ("numpy", "scipy") and \
                self.full(node.func).split(".")[-1] in OSCILLATORS and any(self.is_array(a) for a in node.args) \
                and id(node) not in self.measuring and self._over_samples(node.args):
            # only a ramp over the samples (its length, or a time in seconds through sr): a sine over a
            # count of events or of units makes numbers (pans, gains), not a sound
            return _refuse(node, f"{_dotted(node.func)} of a time ramp is an oscillator written by hand: a moving "
                           "amount is ac.lfo(hz, low, high); a tremolo ap.modulate(\"tremolo\"); a ring ap.modulate(\"ring\"); a "
                           "tone is material, or ae.resonator")
        return None

    def _loops(self) -> Optional[Dict[str, Any]]:
        for loop in ast.walk(self.tree):
            if not isinstance(loop, (ast.For, ast.While)):
                continue
            changing = set(self._names(loop.target)) if isinstance(loop, ast.For) else set()
            for sub in ast.walk(loop):
                if isinstance(sub, (ast.Assign, ast.AugAssign)):
                    for t in (sub.targets if isinstance(sub, ast.Assign) else [sub.target]):
                        changing.update(self._names(t))
            stepping = (isinstance(loop, ast.For) and isinstance(loop.iter, ast.Call)
                        and isinstance(loop.iter.func, ast.Name) and loop.iter.func.id == "range"
                        and any(self.is_length(a) for a in loop.iter.args)) or \
                       (isinstance(loop, ast.While) and self.is_length(loop.test))
            loop_vars = set(self._names(loop.target)) if isinstance(loop, ast.For) else changing
            for sub in ast.walk(loop):
                if isinstance(sub, (ast.Assign, ast.AugAssign)):
                    targets = sub.targets if isinstance(sub, ast.Assign) else [sub.target]
                    for t in targets:
                        if not isinstance(t, ast.Subscript):
                            continue
                        base = _dotted(t.value)
                        held = self.is_samples(t.value) or self.has(self.arrays, t.value)
                        first = t.slice.elts[0] if isinstance(t.slice, ast.Tuple) and t.slice.elts else t.slice
                        # y[i] = ... y[i - 1] ...: a recursion (on samples, or in a loop through them)
                        if stepping or held:
                            for read in ast.walk(sub.value):
                                if isinstance(read, ast.Subscript) and _dotted(read.value) == base and base and \
                                        any(isinstance(b, ast.BinOp) and self._uses(b, loop_vars) for b in ast.walk(read.slice)):
                                    return _refuse(sub, LOOP_RECURSION)
                        # out[i:i + n] += piece: overlap-add, tiling (the samples' axis moving with the loop)
                        adds = isinstance(sub, ast.AugAssign) or any(
                            isinstance(r, ast.Subscript) and _dotted(r.value) == base for r in ast.walk(sub.value))
                        value = sub.value
                        if isinstance(first, ast.Slice) and self._uses(first, changing) and adds and \
                                (self.is_samples(value) or self.is_array(value) or self.is_noise(value)):
                            return _refuse(sub, LOOP_OLA)
                if stepping and isinstance(sub, ast.Subscript) and (self.is_samples(sub.value) or
                                                                    self.has(self.arrays, sub.value)) \
                        and self._uses(sub.slice, loop_vars):
                    return _refuse(sub, LOOP_SAMPLES)
        return None

    def _over_samples(self, args: Iterable[ast.AST]) -> bool:
        """Whether an array argument runs along a sound's samples: made from its length or the rate."""
        return any(self.is_length(sub) for a in args for sub in ast.walk(a))

    @staticmethod
    def _uses(node: ast.AST, names: Set[str]) -> bool:
        return any(isinstance(n, ast.Name) and n.id in names for n in ast.walk(node))


def dsp_refusal(tree: ast.AST) -> Optional[Dict[str, Any]]:
    """{"line", "error"} for the first DSP the recipe writes itself, or None."""
    rules = _Rules(tree)
    found = rules.modules() or rules.pedal_run_directly()
    if found:
        return found
    rules.follow()
    return rules.on_samples()
