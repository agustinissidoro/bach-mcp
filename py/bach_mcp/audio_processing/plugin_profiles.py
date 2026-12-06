"""
plugin_profiles.py
------------------
Profiles written by hand for the user's plugins that are worth reaching for. A profile is what a
sound designer knows about a plugin and the model does not:

    job         what it is for (saturate, compress, eq, limit, space, echo, modulate, crush, filter,
                gate, deess, transient, stereo, pitch, lofi)
    what        one line: its sound, and when to choose it
    params      the FEW parameters worth turning: short name -> (the plugin's own name, what moving it
                does and where its sweet spot is). Of Saturn 2's 956 parameters the model sees 5.
    fixed       set on every call (auto gain, wet solo off ...): never the model's problem
    presets     named starting points by sound-design intent ("tape", "glue", "plate"): the job verbs
                (audio_plugins.saturate / compress / space ...) pick one by its character word
    amount      (short name, at 0, at 1): what a job verb's amount (0..1) turns
    rank        first for its job when several are installed

A plugin without a profile is still offered by its scan (plugins.py), with fewer words. Names match
the plugin's name as pedalboard gives it. Short names are what the model writes (ap.use(x, sr,
"Saturn 2", drive=30)); the plugin's own names work too.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

PROFILES: Dict[str, Dict[str, Any]] = {
    # ── saturate ────────────────────────────────────────────────────────────
    "Saturn 2": {
        "job": "saturate", "rank": 10,
        "what": "the best general saturator: from a warm glow to broken metal, its level kept by you",
        "params": {
            "style": ("band_1_style", "the colour: Warm Tube (even, thick), Clean Tape / Old Tape (soft, rounded highs), "
                                      "Gentle / Heavy Saturation, Warm Transformer (weight), Smudge, Breakdown, "
                                      "Foldback, Rectify, Destroy (broken, metallic)"),
            "drive": ("band_1_drive", "0..100 %: 10-25 colour, 30-50 clearly driven, 60+ broken up"),
            "mix": ("band_1_mix", "0..100 %: the driven sound over the clean one (parallel saturation)"),
            "dynamics": ("band_1_dynamics", "-100..100: + keeps the attacks alive, - presses them"),
            "tone": ("band_1_treble", "-100..100 %: darker or brighter after the drive (tames fizz)"),
        },
        "presets": {
            "warm": {"style": "Warm Tube", "drive": 22, "mix": 100},
            "tape": {"style": "Old Tape", "drive": 30, "mix": 100, "tone": -10},
            "crunch": {"style": "Heavy Saturation", "drive": 45, "mix": 100},
            "broken": {"style": "Destroy", "drive": 55, "mix": 70},
            "fold": {"style": "Foldback", "drive": 40, "mix": 80},
            "rectify": {"style": "Rectify", "drive": 35, "mix": 70},
        },
        "amount": ("drive", 5.0, 80.0),
    },
    "UADx Oxide Tape Recorder": {
        "job": "saturate", "rank": 6,
        "what": "a tape machine: rounded transients, soft highs, glue; never harsh",
        "params": {
            "input": ("input_level", "-12..24 dB into the tape: 0 subtle, 6-12 compressed and warm, 18+ saturated"),
            "output": ("output_level", "-24..12 dB: bring the level back down"),
            "speed": ("ips", "7.5 IPS (darker, more bass bump) | 15 IPS (cleaner)"),
        },
        "fixed": {"noise_reduct": True, "path_select": "Repro"},
        "presets": {"tape": {"input": 9, "output": -6, "speed": "7.5 IPS"}},
        "amount": ("input", 0.0, 20.0),
    },
    "kHs Distortion": {
        "job": "saturate", "rank": 3,
        "what": "a plain waveshaper: overdrive, foldback, sine, hard clip; synthetic and direct",
        "params": {
            "type": ("type", "Overdrive | Saturate | Foldback | Sine | Hard Clip | Quantize"),
            "mix": ("mix", "0..100 %"),
            "dynamics": ("dynamics", "0..100 %: how much of the original dynamics come back"),
        },
        "presets": {"fold": {"type": "Foldback"}, "crunch": {"type": "Hard Clip"}},
    },

    # ── compress ────────────────────────────────────────────────────────────
    "Pro-C 3": {
        "job": "compress", "rank": 10,
        "what": "the general compressor: transparent to coloured, level kept automatically",
        "params": {
            "style": ("style", "Clean (transparent), Smooth (bus glue), Punch (drums), Opto (slow, round), "
                               "Vocal, Mastering (gentle), Upward (lifts the quiet parts)"),
            "threshold": ("threshold", "dB: set FROM THE SOUND, its loudest peaks minus 3..15 dB (ac.to_db)"),
            "ratio": ("ratio", "1.5 gentle, 2-4 normal, 8+ squashed (a number: the nearest step)"),
            "attack": ("attack", "ms: 0.1-3 presses the hits, 20-50 lets them through (punch)"),
            "release": ("release", "ms: 50 pumps, 150-300 smooth"),
            "dry": ("dry_gain", "dB (-inf default): the untouched sound under it (parallel)"),
        },
        "fixed": {"auto_gain": True},
        "presets": {
            "glue": {"style": "Smooth", "ratio": 2, "attack": 10, "release": 200},
            "punch": {"style": "Punch", "ratio": 4, "attack": 30, "release": 120},
            "squash": {"style": "Versatile", "ratio": 10, "attack": 0.5, "release": 60, "dry": -6},
            "gentle": {"style": "Mastering", "ratio": 1.5, "attack": 30, "release": 300},
            "smooth": {"style": "Opto", "ratio": 3, "attack": 15, "release": 400},
        },
        "amount": ("depth_db", 2.0, 18.0),   # threshold this far under the sound's loudest peaks
    },
    "FETish": {
        "job": "compress", "rank": 5,
        "what": "a 1176-style FET: fast, aggressive, adds bite and grit; drums, gritty textures",
        "params": {
            "input": ("input_db", "-96..0 dB: push into it (more compression); -20 moderate, -5 slammed"),
            "output": ("output_db", "0..36 dB makeup"),
            "attack": ("attack_us", "20..800 microseconds (all fast)"),
            "release": ("release_ms", "50..1100 ms"),
            "ratio": ("ratio", "4..20"),
            "mix": ("mix", "0..100 % (parallel)"),
        },
        "presets": {"squash": {"input": -10, "ratio": 20, "attack": 100, "release": 100, "mix": 60}},
    },

    # ── eq / filter ─────────────────────────────────────────────────────────
    "Pro-Q 4": {
        "job": "eq", "rank": 10,
        "what": "the equaliser: precise bands, clean; ap.eq(x, sr, bands) is the easy way in",
        "params": {
            "bands": ("bands", 'a list, one dict per band: {"shape": "Bell", "frequency": 300, "gain": -3, "q": 1}; '
                               "shapes Bell, Low Shelf, Low Cut, High Shelf, High Cut, Notch, Band Pass, Tilt Shelf"),
            "mode": ("processing_mode", "Zero Latency | Natural Phase | Linear Phase"),
        },
        "presets": {},
    },
    "Volcano 3": {
        "job": "filter", "rank": 8,
        "what": "a characterful filter that drives and screams: resonant sweeps, metal, tube tone",
        "params": {
            "shape": ("filter_1_shape", "Low Pass | High Pass | Band Pass | Bell | Notch"),
            "freq": ("filter_1_freq", "Hz"),
            "peak": ("filter_1_peak", "-1..1: resonance; 0.6+ sings, 0.9 rings"),
            "style": ("filter_1_style", "Classic, Smooth, Raw, Hard, Hollow, Extreme, Tube, Metal, Clean"),
            "drive": ("filter_1_drive", "-18..18 dB into the filter"),
        },
        "presets": {"metal": {"style": "Metal", "peak": 0.7, "drive": 6}, "tube": {"style": "Tube", "peak": 0.4, "drive": 6}},
    },
    "Micro": {
        "job": "filter", "rank": 4,
        "what": "a small resonant filter with envelope follower: wah, auto-filter",
        "params": {
            "freq": ("frequency", "Hz"), "peak": ("peak", "0..1 resonance"),
            "follow": ("ef_level", "-10..10: how much the sound's level opens (+) or closes (-) it"),
        },
        "presets": {},
    },

    # ── limit ───────────────────────────────────────────────────────────────
    "Pro-L 2": {
        "job": "limit", "rank": 10,
        "what": "the limiter: loudness without audible pumping; the very last step (every result ends through it, after your code)",
        "params": {
            "gain": ("gain", "0..30 dB into the limiter (louder)"),
            "ceiling": ("output_level", "-30..0 dB: no peak over it"),
            "style": ("style", "Transparent, Punchy, Dynamic, Allround, Aggressive, Modern, Bus, Safe"),
        },
        "fixed": {"true_peak_limiting": True, "oversampling": "4x"},
        "presets": {},
    },

    # ── space ───────────────────────────────────────────────────────────────
    "ValhallaSupermassive": {
        "job": "space", "rank": 8,
        "what": "huge modulated spaces and echo clouds: a character, not a natural room",
        "params": {
            "mode": ("mode", "the algorithm: Gemini, Hydra, Andromeda, Sagittarius ... each its own space"),
            "mix": ("mix", "0..100 % wet: 20-35 under the sound, 100 a layer of its own"),
            "length": ("feedback", "0..100: how long it rings (90+: near endless)"),
            "spacing": ("delay_ms", "ms between echoes: small = smooth wash, large = echo cloud"),
            "density": ("density", "0..100: separate echoes into a smooth wash"),
            "dark": ("highcut", "Hz: lower for a darker wash"),
        },
        "fixed": {"lowcut": 120.0},
        "presets": {
            "cloud": {"mode": "Gemini", "mix": 35, "length": 80, "spacing": 120, "density": 80},
            "hall": {"mode": "Andromeda", "mix": 30, "length": 60, "spacing": 40, "density": 90, "dark": 8000},
            "dark": {"mode": "Hydra", "mix": 30, "length": 75, "spacing": 80, "density": 90, "dark": 3500},
        },
        "amount": ("length", 30.0, 95.0),
        "fresh": True,   # the same sound only when loaded afresh (measured 2026-12-03); since 2026-12-06 never loaded afresh at run time (one instance)
    },
    "UADx Pure Plate Reverb": {
        "job": "space", "rank": 7,
        "what": "a plate: dense, bright, smooth; vocals, snares, metallic sounds",
        "params": {
            "decay": ("decay", "s"), "predelay": ("predelay", "0..250 ms"),
            "mix": ("mix", "0..100 % wet"), "bass": ("bass", "-12..12 dB"), "treble": ("treble", "-12..12 dB"),
        },
        "fixed": {"wet_solo": False, "low_cut": "180 Hz"},
        "presets": {"plate": {"decay": 2.0, "predelay": 20, "mix": 25}},
        "amount": ("decay", 0.6, 5.0),
    },
    "Lair": {
        "job": "space", "rank": 6,
        "what": "an unusual, dark, driven reverb: drones, horror, broken spaces",
        "params": {
            "mix": ("dry_wet", "0..100 %"), "length": ("reverberation", "0..10"),
            "device": ("device", "Artifact | Mirror | Rift: three characters"),
            "dark": ("darkness", "-10..10"), "drive": ("drive", "0..10: grit in the tail"),
        },
        "presets": {"broken": {"mix": 35, "length": 6, "device": "Rift", "drive": 4},
                    "dark": {"mix": 30, "length": 6, "device": "Mirror", "dark": 5}},
        "amount": ("length", 2.0, 9.0),
        "fresh": True,
    },

    # ── echo ────────────────────────────────────────────────────────────────
    "Cataclysm": {
        "job": "echo", "rank": 7,
        "what": "a multi-effect whose delay has exact milliseconds and tape / BBD / digital character",
        "params": {
            "ms": ("delay_delay_time", "0.1..4500 ms between echoes"),
            "feedback": ("delay_feedback", "0..1: how many repeats"),
            "mix": ("delay_mix", "0..100 %"),
            "device": ("delay_device", "Tape (warm, wobbling) | BBD (dark, gritty) | Data (clean)"),
            "spread": ("delay_stereo_delay_spread", "-1..1: echoes apart left and right"),
        },
        "presets": {"tape": {"device": "Tape", "mix": 30}, "dub": {"device": "BBD", "mix": 35},
                    "clean": {"device": "Data", "mix": 30}},
    },
    "UADx Galaxy Tape Echo": {
        "job": "echo", "rank": 4,
        "what": "a Space Echo: dub, wobbling tape repeats, spring reverb; its times are knobs, not ms",
        "params": {
            "rate": ("echo_rate_ms", "0..10 (a knob: the repeat rate)"),
            "feedback": ("feedback", "0..10: 6+ runs away"), "heads": ("head_sel", "1..11, Rev Only"),
            "echo": ("echo_vol", "0..10"), "spring": ("rev_vol", "0..10"),
        },
        "presets": {},
    },

    # ── modulate ────────────────────────────────────────────────────────────
    "kHs Chorus": {
        "job": "modulate", "rank": 6, "what": "a clean chorus",
        "params": {"rate": ("rate", "0.05..10 Hz"), "depth": ("depth", "0.5..100 ms"), "mix": ("mix", "0..100 %"),
                   "delay": ("delay", "0.5..100 ms")},
        "presets": {"chorus": {"rate": 0.6, "depth": 4, "mix": 50}},
        "amount": ("depth", 1.0, 12.0),
    },
    "kHs Flanger": {
        "job": "modulate", "rank": 6, "what": "a flanger: jet sweeps, metallic combs",
        "params": {"rate": ("rate", "0.1..10 Hz"), "depth": ("depth", "0..10 ms"), "feedback": ("feedback", "%"),
                   "mix": ("mix", "0..100 %")},
        "presets": {"flanger": {"rate": 0.2, "depth": 2, "mix": 50}},
        "amount": ("depth", 0.5, 8.0),
    },
    "kHs Phaser": {
        "job": "modulate", "rank": 6, "what": "a phaser: soft swirling notches",
        "params": {"rate": ("rate", "0.05..6 Hz"), "depth": ("depth", "0..100 %"), "order": ("order", "1..7: more notches"),
                   "cutoff": ("cutoff", "40..10000 Hz"), "mix": ("mix", "0..100 %")},
        "presets": {"phaser": {"rate": 0.3, "depth": 60, "mix": 60}},
        "amount": ("depth", 20.0, 100.0),
    },
    "ValhallaSpaceModulator": {
        "job": "modulate", "rank": 7, "what": "rich ensembles and through-zero flanging; wide, lush",
        "params": {"mode": ("mode", "Ensemble360, Symphonic, Doubler, TZFlange+, TriFlange, Ocho ..."),
                   "mix": ("wetdry", "0..100 %"), "rate": ("rate", "-10..10 Hz"), "depth": ("depth", "0..50 ms"),
                   "feedback": ("feedback", "-100..100 %")},
        "presets": {"ensemble": {"mode": "Ensemble360", "mix": 50}, "flanger": {"mode": "TZFlange+", "mix": 50}},
        "amount": ("depth", 2.0, 30.0),
    },
    "kHs Ring Mod": {
        "job": "modulate", "rank": 5, "what": "a ring modulator: metallic, bell-like, inharmonic",
        "params": {"freq": ("frequency", "10..10200 Hz carrier"), "mix": ("mix", "0..100 %"),
                   "spread": ("spread", "0..100 %: left and right apart")},
        "presets": {"ring": {"freq": 300, "mix": 60}},
    },

    # ── crush / lofi ────────────────────────────────────────────────────────
    "kHs Bitcrush": {
        "job": "crush", "rank": 6, "what": "bit and rate reduction: digital grit, aliasing",
        "params": {"bits": ("bits", "1..16"), "rate": ("rate", "172..44100 Hz"), "mix": ("mix", "0..100 %")},
        "presets": {},
    },
    "Lofi Oddity": {
        "job": "lofi", "rank": 6, "what": "worn media: corrupted, tape-wobbled, squashed",
        "params": {"corruption": ("corruption", "0..10"), "tape": ("tape", "0..10: wobble and wear"),
                   "comp": ("comp", "0..10"), "mix": ("mix", "0..100 %")},
        "presets": {"worn": {"corruption": 3, "tape": 5, "comp": 3}},
    },

    # ── gate / de-ess / transients / stereo / pitch ─────────────────────────
    "Pro-G": {
        "job": "gate", "rank": 8, "what": "a gate / expander: cut the noise or tails between hits",
        "params": {"threshold": ("threshold", "-60..0 dB"), "range": ("range", "0..100 dB how far down"),
                   "release": ("release", "0..999 ms"), "style": ("style", "Classic, Clean, Vocal, Guitar, Upward")},
        "presets": {},
    },
    "Pro-DS": {
        "job": "deess", "rank": 8, "what": "a de-esser: takes out harsh hiss and sibilance",
        "params": {"threshold": ("threshold", "dB"), "range": ("range", "0..24 dB"),
                   "mode": ("mode", "Single Vocal | Allround")},
        "presets": {},
    },
    "kHs Transient Shaper": {
        "job": "transient", "rank": 6, "what": "more or less attack and sustain",
        "params": {"attack": ("attack", "%: + sharper hits, - softer"), "sustain": ("sustain", "%: + longer body, - drier")},
        "presets": {},
    },
    "Ozone Imager 2": {
        "job": "stereo", "rank": 6, "what": "stereo width",
        "params": {"width": ("width", "-100..100"), "stereoize": ("enable_stereoize", "True: width from a mono sound")},
        "presets": {},
    },
    "kHs Pitch Shifter": {
        "job": "pitch", "rank": 3, "what": "a grain pitch shifter: grainy, robotic at extremes (at.pitch is cleaner)",
        "params": {"pitch": ("pitch", "semitones"), "jitter": ("jitter", "0..100 %"),
                   "grain": ("grain_size", "20..200 ms"), "mix": ("mix", "0..100 %")},
        "presets": {},
    },
}

# The job verbs of audio_plugins and the characters each understands (every character also has a
# library replacement in audio_plugins, so a verb always works).
CHARACTERS: Dict[str, Dict[str, str]] = {
    "saturate": {"warm": "tube: even harmonics, thicker", "tape": "soft, rounded highs, glue",
                 "crunch": "hard, buzzing, amp-like", "broken": "destroyed, metallic, fizz",
                 "fold": "folded: ringing overtones that multiply", "rectify": "an octave up, a ring"},
    "compress": {"glue": "a bus: holds a sound together", "punch": "slow attack: the hits come through",
                 "squash": "fast and heavy, the dry under it: pressure, grit", "gentle": "barely there, levels it",
                 "smooth": "slow and round (opto)"},
    "space": {"room": "a natural room, short", "hall": "a big natural space", "plate": "dense and bright",
              "cloud": "huge, modulated, echoing", "dark": "a dark wash", "broken": "a driven, unstable space"},
    "echo": {"tape": "warm wobbling repeats", "dub": "dark, gritty, many repeats", "clean": "exact digital repeats"},
    "modulate": {"chorus": "thicker, gently detuned", "ensemble": "lush, wide, many voices",
                 "flanger": "jet sweep, metallic", "phaser": "soft swirling notches",
                 "ring": "metallic, inharmonic", "tremolo": "the level pulsing"},
}


def profile(name: str) -> Optional[Dict[str, Any]]:
    """The profile of a plugin by its name (\"FabFilter Pro-C 3\" or \"Pro-C 3\")."""
    low = name.lower().strip()
    for key, prof in PROFILES.items():
        if low == key.lower() or low.endswith(key.lower()):
            return prof
    return None


def real_name(prof: Optional[Dict[str, Any]], key: str) -> str:
    """A short name of a profile ("drive") as the plugin's own ("band_1_drive"); any other as given."""
    if prof:
        spec = (prof.get("params") or {}).get(key.lower())
        if spec:
            return spec[0]
    return key


def real_params(prof: Optional[Dict[str, Any]]) -> list:
    """The plugin's own names of a profile's parameters (bands excepted)."""
    return [spec[0] for spec in (prof or {}).get("params", {}).values() if spec[0] != "bands"]
