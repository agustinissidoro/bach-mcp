"""
calibrate_motion.py
-------------------
For the maintainer: the thresholds of the claims the listen test makes about time and difference
(analysis.py, worker.ends_line), set by his rules (2026-11-28): a measure hears the result alone, and
a claim is kept only when it catches at least BAR of what it names while about FALSE of the sounds
that do not have it are said to have it.

    python py/bach_mcp/utilities/calibrate_motion.py [--sounds 150]
        -> py/bach_mcp/audio_processing/motion_thresholds.json

1. "wobbles" (analysis.wobbles): the database's sounds as they are set each threshold (level,
   brightness) where FALSE of them are said to wobble. Then the same sounds with a tremolo (the level:
   2 to 10 times a second, 50 to 90% deep) and with a lowpass on an LFO (the brightness: 0.4 to 6 times
   a second, 300 to 6000 Hz): the share caught at the right rate (within 10%). A wobble that catches
   less than BAR is never claimed (its threshold written above 1).
2. "heard" (a quality's two ends, which the test renders itself, never the source): pairs that cannot
   be heard (the sound 0.3 dB louder, with noise 80 dB under its peak, lowpassed at 20 kHz) set the
   CLAP distance from which a pair would be said to be heard (FALSE of them above it); pairs that must
   be heard (filters, a room, a pitch step, a stretch, drive, a tremolo, echoes, reversed) say how many
   it catches. Under BAR the verdict is not made ("ends_apart": null) and CLAP is only a number. The
   distance is the database's (Corpus.centred: about 1 for any two of its files); "scale" keeps what a
   few changes measure, for the listen test to say next to its distances.

The thresholds belong to the database's CLAP: another CLAP needs them set again. Needs the database
with its CLAP, and audio_treat (pedalboard, scipy).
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
OUT = os.path.join(PY, "bach_mcp", "audio_processing", "motion_thresholds.json")
FALSE = 0.05   # the share of sounds without it that may be said to have it
BAR = 0.5      # a claim is kept when it catches this share of what it names
SR = 48000
NEVER = 1.01   # a wobble share threshold no sound reaches: the claim is not made
SCALE = (("room", "a room added"), ("lowpass 1500 Hz", "a lowpass at 1500 Hz"), ("pitch +300", "a pitch step of 300 cents"),
         ("noise 80 dB under", "noise 80 dB under the peak, not heard"))   # the medians said with every distance


def heard_pairs(x: np.ndarray, sr: float):
    """(name, the other end) of pairs that must be heard."""
    import audio_treat as at
    return [("lowpass 1500 Hz", at.filter(x, sr, "lowpass", 1500.0)), ("highpass 800 Hz", at.filter(x, sr, "highpass", 800.0)),
            ("room", at.room(x, sr, 1800.0, wet=0.35, rng=np.random.default_rng(1))), ("pitch +300", at.pitch(x, sr, 300.0)),
            ("stretch 1.4", at.stretch(x, sr, 1.4)), ("drive 18 dB", at.distort(x, sr, 18.0)),
            ("tremolo", at.tremolo(x, sr, 6.0, 0.7)), ("echoes", at.delay(x, sr, 250.0, 0.4, 0.4)),
            ("reversed", at.reverse(x))]


def unheard_pairs(x: np.ndarray, sr: float, rng: np.random.Generator):
    """(name, the other end) of pairs that cannot be heard."""
    import audio_core as ac
    import audio_treat as at
    peak = float(np.max(np.abs(x))) or 1.0
    return [("0.3 dB louder", (x * ac.db(0.3)).astype(np.float32)),
            ("noise 80 dB under", (x + rng.standard_normal(x.shape) * peak * 1e-4).astype(np.float32)),
            ("lowpass 20 kHz", at.filter(x, sr, "lowpass", 20000.0))]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Calibrate the motion and difference claims (see the docstring).")
    parser.add_argument("--sounds", type=int, default=150)
    args = parser.parse_args(argv)
    import audio_core as ac
    import audio_corpus
    import audio_treat as at
    from bach_mcp.audio_processing import analysis
    c = audio_corpus.corpus()
    c.clap()
    units = c.find(level="file", order="random", rng=np.random.default_rng(0), limit=int(args.sounds), per_file=1,
                   where={"duration_ms": [2500, 12000]})
    print(f"{len(units)} sounds of {c.path}", flush=True)
    rng = np.random.default_rng(1)
    raw = {"wobble_level": 0.0, "wobble_brightness": 0.0}
    plain = {"level": [], "brightness": []}          # the database's sounds as they are: each one's share
    treated = {"level": [], "brightness": []}        # (share at the rate given, or 0) with a wobble put in
    unheard, heard = [], []                          # (name, CLAP distance)

    def share_at(x, of, hz=None):
        """The share of the strongest wobble of `of` (at hz within 10% when given), with no threshold."""
        for w in analysis.wobbles(x, SR, raw):
            if w["of"] == of and (hz is None or abs(w["hz"] - hz) <= 0.1 * hz):
                return w["share"]
        return 0.0

    def embed(y):
        return c.centred(c.sound_embedding(np.asarray(y, np.float32), SR))

    for i, u in enumerate(units):
        try:
            x = np.asarray(u.samples(SR), np.float32)
        except Exception as exc:  # noqa: BLE001
            print(f"  {u.name}: {exc}")
            continue
        if len(x) < SR * 2 or not np.any(x):
            continue
        seconds = len(x) / SR
        plain["level"].append(share_at(x, "level"))
        plain["brightness"].append(share_at(x, "brightness"))
        rate = float(rng.uniform(max(2.0, 4.0 / seconds), 10.0))
        treated["level"].append(share_at(at.tremolo(x, SR, rate, float(rng.uniform(0.5, 0.9))), "level", rate))
        rate = float(rng.uniform(max(0.4, 4.0 / seconds), 6.0))
        treated["brightness"].append(share_at(at.filter(x, SR, "lowpass", ac.lfo(rate, 300.0, 6000.0), q=2.0), "brightness", rate))
        base = embed(x)
        for name, y in unheard_pairs(x, SR, rng):
            unheard.append((name, max(0.0, float(1.0 - base @ embed(y)))))
        for name, y in heard_pairs(x, SR):
            heard.append((name, max(0.0, float(1.0 - base @ embed(y)))))
        if i % 20 == 19:
            print(f"{i + 1} of {len(units)}", flush=True)

    found, measured = {}, {}
    for of in ("level", "brightness"):
        shares, caught = np.array(plain[of]), np.array(treated[of])
        t = max(float(np.quantile(shares, 1 - FALSE)), 1e-6)
        rate_caught, rate_false = float(np.mean(caught >= t)), float(np.mean(shares >= t))
        found[f"wobble_{of}"] = round(t, 4) if rate_caught >= BAR else NEVER
        measured[f"wobble_{of}"] = {"threshold": round(t, 4), "caught": round(rate_caught, 3), "false": round(rate_false, 3),
                                    "kept": rate_caught >= BAR}
        print(f"wobble {of:10} threshold {t:.3f}: caught {rate_caught:.0%}, false {rate_false:.0%}"
              + ("" if rate_caught >= BAR else " -> never claimed"))
    distances = np.array([d for _, d in unheard])
    t = max(float(np.quantile(distances, 1 - FALSE)), 1e-4)
    by_name = {}
    for name in dict.fromkeys(n for n, _ in heard):
        ds = np.array([d for n, d in heard if n == name])
        by_name[name] = {"caught": round(float(np.mean(ds >= t)), 3), "median": round(float(np.median(ds)), 3)}
    for name in dict.fromkeys(n for n, _ in unheard):
        ds = np.array([d for n, d in unheard if n == name])
        by_name[name] = {"said_heard": round(float(np.mean(ds >= t)), 3), "median": round(float(np.median(ds)), 4)}
    caught = float(np.mean([d >= t for _, d in heard]))
    found["ends_apart"] = round(t, 4) if caught >= BAR else None
    measured["ends_apart"] = {"threshold": round(t, 4), "caught": round(caught, 3), "kept": caught >= BAR,
                              "false": round(float(np.mean(distances >= t)), 3), "by_pair": by_name}
    scale = {words: by_name[name]["median"] for name, words in SCALE if name in by_name}
    print(f"heard (CLAP) threshold {t:.4f}: caught {caught:.0%} of the pairs that must be heard; "
          + ", ".join(f"{n} {v.get('caught', v.get('said_heard')):.0%}" for n, v in by_name.items())
          + ("" if caught >= BAR else " -> no verdict, CLAP only as a number"))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"clap": str(c.settings.get("clap", "")), "database": os.path.basename(c.path), "false": FALSE, "bar": BAR,
                   "sounds": len(plain["level"]), "thresholds": found, "scale": scale, "measured": measured}, f, indent=1)
    print(f"written {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
