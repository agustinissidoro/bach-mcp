"""
train_effect_probe.py
---------------------
For the maintainer: trains the effect probe the listen test uses on the negative prompt
(worker.effect_match): whether a sound has an effect (reverb, delay, distortion, pitch shift, stretch,
chorus, granular, reverse, filtering, compression), read from the CLAP embedding of the sound ALONE:
no source to compare with (his rule, 2026-11-28: a measure that needs the before copy is not useful).

    python py/bach_mcp/utilities/train_effect_probe.py [--sounds 120]
        -> py/bach_mcp/audio_processing/effect_probe.json

Sounds of the database (varied by CLAP searches) are each treated many ways, with settings drawn at
random: each effect (pedalboard's plugins and audio_treat's own) and treatments that are none of them
(the untreated sound, gain, phaser, envelopes). A logistic regression per effect on the result's CLAP
embedding ([audio] clap_model, as listen.Clap.embed gives it); its threshold where FALSE of the other
versions, held out by sound (3 folds), say yes. Only the effects it then catches at least BAR of are
written (the others: nothing hears them well enough); how often the untreated sounds say yes is written
too. The probe belongs to that CLAP: another clap_model needs it trained again.
Needs scikit-learn, pedalboard and the CLAP model.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, PY)
sys.path.insert(0, os.path.join(PY, "bach_mcp", "audio_processing", "library"))
OUT = os.path.join(PY, "bach_mcp", "audio_processing", "effect_probe.json")
CLASSES = ("reverb", "delay", "distortion", "compressor", "pitch", "stretch", "chorus", "granular", "reverse", "filter")
FALSE = 0.05   # each effect's threshold: so that this share of the other treatments says yes (held out)
BAR = 0.5      # an effect is kept when its probe catches this share of it (held out by sound) at that threshold
PROMPTS = ("a short dry percussive hit", "a person speaking", "a melody played on an instrument", "rain",
           "an evolving electronic texture", "a dry acoustic guitar", "a synthesizer bass", "footsteps",
           "a bird singing", "a door closing", "a piano chord", "a violin note", "a kick drum", "glass breaking",
           "a car passing", "wind", "a choir", "a metal object struck", "water dripping", "an electric guitar riff")


def treatments(rng):
    """(name, class or None, function, from audio_treat) with this sound's random settings."""
    import audio_treat as at
    from pedalboard import Chorus, Compressor, Delay, Distortion, Reverb
    u = lambda lo, hi: float(rng.uniform(lo, hi))

    def ir(sr):   # a room's impulse: decaying noise
        n = int(sr * u(0.4, 2.5))
        return (rng.standard_normal(n) * np.exp(-np.arange(n) / (sr * u(0.1, 0.6)))).astype(np.float32)
    import pedalboard
    from pedalboard import Phaser, PitchShift
    away = lambda lo, hi: float(rng.choice([-1, 1]) * rng.uniform(lo, hi))   # a shift that is heard
    factor = lambda: float(rng.uniform(0.55, 0.85) if rng.random() < 0.5 else rng.uniform(1.2, 1.9))
    a2 = lambda x: np.asarray(x, np.float32).reshape(len(x), -1)
    return [
        ("reverb", "reverb", lambda x, sr: at.fx(x, sr, Reverb(room_size=u(0.2, 0.95), wet_level=u(0.1, 0.5), damping=u(0.2, 0.8))), False),
        ("reverb", "reverb", lambda x, sr: at.reverb(x, sr, size=u(0.3, 0.9), wet=u(0.15, 0.5)), True),
        ("convolve", "reverb", lambda x, sr: at.convolve(x, ir(sr)), True),
        ("delay", "delay", lambda x, sr: at.fx(x, sr, Delay(delay_seconds=u(0.08, 0.6), feedback=u(0.1, 0.6), mix=u(0.2, 0.6))), False),
        ("delay", "delay", lambda x, sr: at.fx(x, sr, Delay(delay_seconds=u(0.08, 0.6), feedback=u(0.1, 0.6), mix=u(0.2, 0.6))), False),
        ("distortion", "distortion", lambda x, sr: at.fx(x, sr, Distortion(drive_db=u(6, 30))), False),
        ("distort", "distortion", lambda x, sr: at.distort(x, sr, drive_db=u(6, 30)), True),
        ("crush", "distortion", lambda x, sr: at.crush(x, sr, bits=u(3, 7)), True),
        ("compressor", "compressor", lambda x, sr: at.fx(x, sr, Compressor(threshold_db=u(-40, -15), ratio=u(3, 10))), False),
        ("compress", "compressor", lambda x, sr: at.compress(x, sr, threshold_db=u(-40, -15), ratio=u(3, 10)), True),
        ("pitch", "pitch", lambda x, sr: at.pitch(x, sr, away(150, 1000)), True),
        ("pitchshift", "pitch", lambda x, sr: at.fx(x, sr, PitchShift(semitones=away(1.5, 10))), False),
        ("stretch", "stretch", lambda x, sr: at.stretch(x, sr, factor()), True),
        ("time_stretch", "stretch", lambda x, sr: pedalboard.time_stretch(a2(x).T.copy(), sr, stretch_factor=1.0 / factor()).T, False),
        ("chorus", "chorus", lambda x, sr: at.fx(x, sr, Chorus(depth=u(0.2, 0.8), mix=u(0.3, 0.8), rate_hz=u(0.3, 3))), False),
        ("chorus", "chorus", lambda x, sr: at.fx(x, sr, Chorus(depth=u(0.2, 0.8), mix=u(0.3, 0.8), rate_hz=u(0.3, 3))), False),
        ("granulate", "granular", lambda x, sr: at.granulate(x, sr, len(x) / sr * 1000.0, grain_ms=u(30, 120)), True),
        ("granulate", "granular", lambda x, sr: at.granulate(x, sr, len(x) / sr * 1000.0 * u(0.7, 1.5), grain_ms=u(20, 200)), True),
        ("reverse", "reverse", lambda x, sr: at.reverse(x), True),
        ("lowpass", "filter", lambda x, sr: at.band(x, sr, high=u(600, 5000)), True),
        ("highpass", "filter", lambda x, sr: at.band(x, sr, low=u(250, 2500)), True),
        ("dry", None, lambda x, sr: x, False),
        ("gain", None, lambda x, sr: np.asarray(x, np.float32) * u(0.2, 0.9), False),
        ("phaser", None, lambda x, sr: at.fx(x, sr, Phaser(rate_hz=u(0.2, 2), depth=u(0.3, 0.9), mix=u(0.3, 0.8))), False),
        ("decay", None, lambda x, sr: at.decay(x, sr, u(200, 1500)), True),
        ("swell", None, lambda x, sr: at.swell(x, sr, u(200, 1500)), True),
    ]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Train the effect probe of the negative prompt (see the docstring).")
    parser.add_argument("--sounds", type=int, default=120)
    args = parser.parse_args(argv)
    import audio_corpus
    from sklearn.linear_model import LogisticRegression
    from bach_mcp.audio_processing import listen
    from bach_mcp.config import load_config
    audio = load_config().audio
    name = audio.clap_model.strip()
    folder = audio.model_path(name)
    if not name or not listen.available(folder):
        raise SystemExit(f"no CLAP: [audio] clap_model {name!r} is not downloaded")
    clap = listen.Clap(folder)
    c = audio_corpus.corpus()
    per = max(1, args.sounds // len(PROMPTS))
    units, seen = [], set()
    for p in PROMPTS:
        for u in c.find(p, level="file", limit=60, where={"duration_ms": [800, 10000]})[::5][:per]:
            if u.file not in seen:
                seen.add(u.file)
                units.append(u)
    print(f"{len(units)} sounds", flush=True)
    rng = np.random.default_rng(0)
    rows = []   # (sound, name, class, embedding of the result alone)
    for i, u in enumerate(units):
        sr = 48000
        x = np.pad(u.samples(sr), ((0, sr), (0, 0)))
        for name_, kind, f, _own in [("untreated", None, lambda x, sr: x, False)] + treatments(rng):
            try:
                e = clap.embed(np.asarray(f(x, sr), np.float32), sr)
            except Exception as exc:  # noqa: BLE001
                print(f"  {name_}: {exc}")
                continue
            if e is not None:
                rows.append((i, name_, kind, np.asarray(e, np.float64)))
        if i % 20 == 19:
            print(f"{i + 1} of {len(units)}", flush=True)
    X = np.stack([r[3] for r in rows])
    sound = np.array([r[0] for r in rows])
    names = np.array([r[1] for r in rows])
    fit = lambda X, y: LogisticRegression(max_iter=4000, C=1.0, class_weight="balanced").fit(X, y)
    order = np.unique(sound)
    np.random.default_rng(1).shuffle(order)
    folds = np.array_split(order, 3)
    measured, thresholds = {}, {}
    for k in CLASSES:
        y = np.array([r[2] == k for r in rows])
        proba = np.zeros(len(rows))
        for test in folds:
            inside = np.isin(sound, test)
            proba[inside] = fit(X[~inside], y[~inside]).predict_proba(X[inside])[:, 1]
        t = float(np.quantile(proba[~y], 1 - FALSE))
        thresholds[k] = t
        measured[k] = {"threshold": round(t, 3), "caught": float(np.mean(proba[y] >= t)), "false": float(np.mean(proba[~y] >= t)),
                       "untreated_said_yes": float(np.mean(proba[names == "untreated"] >= t)),
                       "said_yes_by_treatment": {n: round(float(np.mean(proba[names == n] >= t)), 2) for n in sorted(set(names))}}
        m = measured[k]
        print(f"{k:10} threshold {t:.2f}: caught {m['caught']:.0%}, false {m['false']:.0%}, untreated sounds said yes {m['untreated_said_yes']:.0%}")
    probe = {"model": name, "input": "the CLAP embedding of the sound alone (listen.Clap.embed)",
             "false": FALSE, "bar": BAR, "sounds": len(units), "examples": len(rows), "measured": measured, "classes": {}}
    for k in CLASSES:
        if measured[k]["caught"] < BAR:
            continue
        clf = fit(X, np.array([r[2] == k for r in rows]))
        probe["classes"][k] = {"w": [round(float(v), 6) for v in clf.coef_[0]], "b": round(float(clf.intercept_[0]), 6),
                               "threshold": round(thresholds[k], 4)}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(probe, f, indent=1)
    print("kept: " + ", ".join(probe["classes"]) + "; left out: " + ", ".join(k for k in CLASSES if k not in probe["classes"]))
    print(f"written {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
