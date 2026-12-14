# _template.py: a working extension to copy. Copy it to <playground>/extensions/<name>.py (a lowercase name,
# not starting with _), change it, and start the server again (or send rescan_extensions): it is found, checked
# and tested on its own, nothing to plug. A name starting with _ (this file) is never used.
#
# A folder works too: <playground>/extensions/<name>/extension.py, with the files it needs beside it (a model,
# a table); its folder is on the import path while it loads.
#
# What the core does with it, and what keeps a run safe from it: an error, a wrong answer or a call past its
# TIMEOUT_S is a failure, said in the run's warnings, and the core's own code does the job instead (an offered
# call: the sound unchanged, no segments, no measures). The full contract: library/audio_ext.py.

CONTRACT = 1                 # required: the contract this file keeps

DESCRIPTION = "the voiced spans of a sound (a voice, a bowed or blown note): where a pitch is held"   # required:
#                              one line, what it does. The model reads it (an offered extension).

SLOT = "segment"             # required: what run gives
#                              "segment"  a list of {"start_ms", "end_ms", "label", "confidence"} (only start_ms
#                                         required; label any text; confidence 0..1)
#                              "measure"  {name: number or None} or None (nothing to measure); its MEASURES below
#                              "process"  samples (frames, channels) at sr: a new sound

# REPLACES = "formants"      # optional: a job of the core it ALWAYS does instead of the core's own code, for every
#                              instance (extension_use <job> core gives one instance the core's back):
#                              "formants"  SLOT "measure": gets the first 3 s of a sound, mono at 16 kHz; gives
#                                          {"f1": Hz, "f2": Hz, "f0": Hz or None}, or None when there is no vowel.
#                                          What "classes": {"by": "formants"} reads (the vowels a e i o u).
#                              "onsets"    SLOT "segment": gives where the attacks begin (each start_ms); every
#                                          engine that cuts at attacks reads it. run may take refractory_ms.

# OFFERED = True             # optional: the model may call it, as s.<name>(...). Default: True, unless REPLACES.
#                              An offered extension replaces nothing: it does one thing well, and the model is told
#                              to call it rather than build the same from the library. DESCRIPTION is what it reads.

PARAMS = {                   # optional: run's parameters, (default, low, high, what); a number given out of its
    "min_ms": (80.0, 10.0, 2000.0, "shortest span kept"),          # range is brought into it
    "voicing": (0.5, 0.1, 0.95, "how periodic a frame must be"),
}

# MEASURES = {"brightness": ("Hz", 0, 20000)}   # a "measure" extension's own: (unit, low, high). The model
#                              ranks and filters by them as <name>_<measure> (where, rank, unit["..."]).

# CHANNELS = "any"           # a "process": "any" (all channels at once), "mono" (each alone), "pairs" (stereo)
# LENGTH = "same"            # a "process": "same" (as long as what it got) or "free"
# REQUIRES = ["parselmouth"] # optional: the modules it imports; missing, it is not used and the console says so
# ISOLATE = False            # optional: True runs it in a process of its own (a real time limit: heavy models)
# TIMEOUT_S = 60             # optional: a call longer than this is a failure
# ENABLED = True             # optional: False keeps it here, unused

import numpy as np

FRAME_MS = 40.0
HOP_MS = 10.0


def run(x, sr, min_ms=80.0, voicing=0.5):
    """x: float32 (frames, channels); sr: Hz. Gives the voiced spans, each labelled with its median pitch."""
    y = x.mean(axis=1)
    n, hop = int(sr * FRAME_MS / 1000.0), int(sr * HOP_MS / 1000.0)
    if len(y) < n:
        return []
    starts = np.arange(0, len(y) - n, hop)
    frames = np.stack([y[s:s + n] for s in starts])
    frames = frames - frames.mean(axis=1, keepdims=True)
    level = 10.0 * np.log10(np.mean(frames ** 2, axis=1) + 1e-12)
    lo, hi = int(sr / 1000.0), int(sr / 60.0)          # periods from 1 ms to 1/60 s
    spec = np.fft.rfft(frames, n=2 * n, axis=1)
    ac = np.fft.irfft(np.abs(spec) ** 2, axis=1)[:, :n]
    energy = np.maximum(ac[:, 0], 1e-12)
    peak = ac[:, lo:hi].max(axis=1) / energy
    period = lo + np.argmax(ac[:, lo:hi], axis=1)
    voiced = (peak >= voicing) & (level > level.max() - 40.0)
    out = []
    k = 0
    while k < len(voiced):
        if not voiced[k]:
            k += 1
            continue
        j = k
        while j < len(voiced) and voiced[j]:
            j += 1
        start_ms, end_ms = starts[k] * 1000.0 / sr, (starts[j - 1] + n) * 1000.0 / sr
        if end_ms - start_ms >= min_ms:
            hz = float(np.median(sr / period[k:j]))
            out.append({"start_ms": start_ms, "end_ms": min(end_ms, len(y) * 1000.0 / sr),
                        "label": f"{hz:.0f} Hz", "confidence": float(np.clip(np.mean(peak[k:j]), 0.0, 1.0))})
        k = j
    return out
