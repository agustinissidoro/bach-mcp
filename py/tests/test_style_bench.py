"""The style prototype (bach_mcp.audio_processing.style): profile, effects, atlas, method, bench scoring.
Synthetic sounds only; the method's tests use the data files built from the database (skipped without them)."""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from bach_mcp.audio_processing.style import DATA  # noqa: E402
from bach_mcp.audio_processing.style import atlas as A  # noqa: E402
from bach_mcp.audio_processing.style import bench as B  # noqa: E402
from bach_mcp.audio_processing.style import effects as E  # noqa: E402
from bach_mcp.audio_processing.style import profile as P  # noqa: E402

SR = 44100
HAVE_DATA = all(os.path.isfile(os.path.join(DATA, f)) for f in ("norms.json", "atlas.json"))


def hit(seconds=4.8, f0=220.0, seed=0, stereo=True):
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * seconds)) / SR
    x = (np.sin(2 * np.pi * f0 * t) * np.exp(-t * 6) + 0.3 * rng.standard_normal(len(t)) * np.exp(-t * 30)).astype(np.float32)
    x[int(SR * 4):] = 0
    x *= 0.1
    return np.stack([x, x * 0.9], 1) if stereo else x


class ProfileTests(unittest.TestCase):
    def test_silence_is_none(self):
        self.assertIsNone(P.profile(np.zeros((1000, 2), np.float32), SR))
        self.assertIsNone(P.profile(np.zeros((0, 2), np.float32), SR))

    def test_level_free(self):
        x = hit()
        a, b = P.profile(x, SR), P.profile(x * 0.01, SR)
        for name in P.NAMES:
            if name in ("side", "bits"):
                continue
            self.assertAlmostEqual(a[name], b[name], delta=0.05, msg=name)

    def test_vector_shape(self):
        p = P.profile(hit(), SR)
        self.assertEqual(p.vector().shape, (len(P.NAMES) + P.COLOUR_N,))
        self.assertTrue(np.all(np.isfinite(p.vector())))

    def test_moves_with_treatments(self):
        import audio_treat as at
        x = hit()
        dry = P.profile(x, SR)
        low = P.profile(at.filter(x, SR, "lowpass", 1500), SR)
        self.assertLess(low["highs"], dry["highs"] - 10)
        self.assertLess(low["centroid"], dry["centroid"])
        noise = np.repeat((np.random.default_rng(4).standard_normal(SR * 2) * np.exp(-np.arange(SR * 2) / SR * 3) * 0.1)[:, None], 2, 1).astype(np.float32)
        nd = P.profile(noise, SR)
        self.assertLess(P.profile(at.filter(noise, SR, "lowpass", 1500), SR)["high_edge"], nd["high_edge"] - 1.5)
        self.assertGreater(P.profile(at.filter(x, SR, "highpass", 1500), SR)["low_edge"], dry["low_edge"] + 1.5)
        self.assertLess(P.profile(at.crush(x, SR, 5), SR)["bits"], 7)
        self.assertGreater(P.profile(at.tremolo(x, SR, 7, 0.8), SR)["wobble"], dry["wobble"] + 3)
        self.assertGreater(P.profile(np.clip(x * 80, -0.1, 0.1), SR)["clip"], -2)
        self.assertGreater(P.profile(E.fit_length(at.room(x, SR, 2500, 0.8, wet=0.6), len(x)), SR)["decay"], dry["decay"] + 0.5)
        mono = P.profile(np.repeat(x[:, :1], 2, axis=1), SR)
        self.assertEqual(mono["side"], -40.0)

    def test_short_sound(self):
        p = P.profile(hit(0.05), SR)
        self.assertIsNotNone(p)
        self.assertEqual(p["wobble"], 0.0)


class EffectsTests(unittest.TestCase):
    def test_tools_keep_length_and_level(self):
        x = hit()
        rms = E.active_rms(x)
        for name in E.ORDER:
            y = E.apply_tools(x, SR, [name], [0.6])
            self.assertEqual(y.shape, x.shape, name)
            self.assertTrue(np.all(np.isfinite(y)), name)
            self.assertAlmostEqual(E.active_rms(y), rms, delta=rms * 0.05, msg=name)

    def test_strength_zero_is_untouched(self):
        x = hit()
        np.testing.assert_allclose(E.apply_tools(x, SR, ["drive", "reverb"], [0.0, 0.0]), x, atol=1e-6)

    def test_tools_do_not_depend_on_level(self):
        x = hit()
        a = E.apply_tools(x, SR, ["bitcrush", "gate", "compress"], [0.6, 0.5, 0.5])
        b = E.apply_tools(x * 0.05, SR, ["bitcrush", "gate", "compress"], [0.6, 0.5, 0.5])
        np.testing.assert_allclose(a, b / 0.05 * (E.active_rms(x) / E.active_rms(x)), atol=2e-3)

    def test_chain_order_is_fixed(self):
        x = hit()
        np.testing.assert_allclose(E.apply_tools(x, SR, ["reverb", "drive"], [0.5, 0.5]),
                                   E.apply_tools(x, SR, ["drive", "reverb"], [0.5, 0.5]), atol=1e-6)

    def test_hidden_kinds(self):
        x = hit()
        rng = np.random.default_rng(3)
        for _ in range(6):
            chain = B.random_chain(rng)
            self.assertTrue(2 <= len(chain) <= 4)
            y = E.render_chain(x, SR, chain)
            self.assertEqual(y.shape, x.shape)
            self.assertTrue(np.all(np.isfinite(y)))
        for name, chain in B.ARCHETYPES.items():
            self.assertEqual(E.render_chain(x, SR, chain).shape, x.shape, name)

    def test_every_kind_has_a_family(self):
        for name in E.ORDER:
            self.assertIn(name, E.FAMILY)
        for chain in B.ARCHETYPES.values():
            for kind, _ in chain:
                self.assertIn(kind, E.FAMILY)

    def test_eq_flat_is_identity(self):
        x = hit()
        np.testing.assert_allclose(E.apply_eq(x, SR, np.zeros(P.COLOUR_N)), x, atol=1e-4)

    def test_decimate_holds(self):
        x = hit()
        y = E.TOOLS["decimate"](x * 0.5, SR, 1.0)   # 2 kHz: each value held for ~22 samples
        self.assertTrue(np.all(y[1:10] == y[0]))

    def test_tools_are_the_library(self):
        import inspect
        src = inspect.getsource(E._tools)
        for weak in ("pb.Reverb", "pb.Distortion", "pb.Compressor", "pb.NoiseGate", "pb.Clipping", "pb.LadderFilter"):
            self.assertNotIn(weak, src)

    def test_tails_kept_when_asked(self):
        x = hit(seconds=1.0)   # it ends ringing: the room's tail goes past it
        short = E.apply_tools(x, SR, ["reverb big"], [0.8])
        long = E.apply_tools(x, SR, ["reverb big"], [0.8], tail=True)
        self.assertEqual(len(short), len(x))
        self.assertGreater(len(long), len(x))
        np.testing.assert_allclose(long, E.apply_tools(x, SR, ["reverb big"], [0.8], tail=True), atol=1e-6)


class AtlasTests(unittest.TestCase):
    def test_lines_recover_a_known_map(self):
        rng = np.random.default_rng(0)
        before = rng.normal(0, 3, (200, 4))
        after = 2.0 + 0.5 * before + rng.normal(0, 0.01, (200, 4))
        a, b, err = A._lines(before, after, np.ones(4))
        np.testing.assert_allclose(b, 0.5, atol=0.05)
        np.testing.assert_allclose(a, 2.0, atol=0.1)
        self.assertTrue(np.all(err < 0.05))

    def test_lines_pull_toward_a_shift_when_before_is_flat(self):
        before = np.full((50, 1), -40.0)
        after = before + 5.0
        a, b, _ = A._lines(before, after, np.ones(1))
        self.assertAlmostEqual(float(b[0]), 1.0, places=3)
        self.assertAlmostEqual(float((a + b * -40.0)[0]), -35.0, places=3)

    @unittest.skipUnless(HAVE_DATA, "atlas.json and norms.json not built")
    def test_predict(self):
        at = A.Atlas()
        v = A.norms()["p50"]
        np.testing.assert_allclose(at.predict(v, {}), v)
        low = at.predict(v, {"lowpass": 1.0})
        self.assertLess(low[P.INDEX["highs"]], v[P.INDEX["highs"]])
        mid = at.predict(v, {"lowpass": 0.375})        # between grid points
        self.assertTrue(np.all(np.isfinite(mid)))


@unittest.skipUnless(HAVE_DATA, "atlas.json and norms.json not built")
class MethodTests(unittest.TestCase):
    def setUp(self):
        from bach_mcp.audio_processing.style.transfer import Method
        self.m = Method()

    def test_spec_units(self):
        V0 = np.array([P.profile(hit(), SR).vector()])
        g = self.m.goals_from_spec({"dims": {"top": {"to": 2000}, "decay": {"times": 2}, "crest": {"by": -3},
                                             "bottom": {"min": 300}, "nonsense": {"to": 1}}}, V0)
        i = {n: k for k, n in enumerate(A.FULL)}
        self.assertAlmostEqual(g.g[0, i["top"]], math.log2(2000))
        self.assertAlmostEqual(g.g[0, i["decay"]], V0[0, i["decay"]] + 1.0)
        self.assertAlmostEqual(g.g[0, i["crest"]], V0[0, i["crest"]] - 3)
        self.assertGreaterEqual(g.g[0, i["bottom"]], math.log2(300) - 1e-9)
        self.assertTrue(any("unknown" in n for n in g.notes))
        self.assertEqual(g.w[i["top"]], 1.0)

    def test_spec_without_dims_and_by_in_hz(self):
        V0 = np.array([P.profile(hit(), SR).vector()])
        i = {n: k for k, n in enumerate(A.FULL)}
        g = self.m.goals_from_spec({"high_edge": {"by": -100}, "side": {"to": -40}}, V0)
        self.assertAlmostEqual(g.g[0, i["high_edge"]], math.log2(2 ** V0[0, i["high_edge"]] - 100), places=6)
        self.assertEqual(g.g[0, i["side"]], -40.0)

    def test_specs_kept_where_they_agree(self):
        V0 = np.array([P.profile(hit(), SR).vector()])
        i = {n: k for k, n in enumerate(A.FULL)}
        specs = [{"dims": {"crest": {"by": -2}, "wobble": {"to": 6}}}, {"dims": {"crest": {"by": -4}}},
                 {"dims": {"crest": {"by": -6}, "noise": {"by": 5}}}]
        g = self.m.goals_from_specs(specs, V0)
        self.assertAlmostEqual(g.g[0, i["crest"]], V0[0, i["crest"]] - 4)
        self.assertEqual(g.w[i["wobble"]], 0.15)
        self.assertAlmostEqual(g.g[0, i["noise"]], V0[0, i["noise"]])

    def test_colour_weights_only_where_asked(self):
        V0 = np.array([P.profile(hit(), SR).vector()])
        g = self.m.goals_from_spec({"colour": {"bands": {"1000": 6}}}, V0)
        w = g.w[len(P.NAMES):]
        self.assertGreater(w.max(), 0.5)
        self.assertLess(w.min(), 0.2)

    def test_follow_lowers_the_top(self):
        xs = [hit(seed=k, f0=200 + 60 * k) for k in range(3)]
        out = self.m.follow({"dims": {"top": {"max": 2000}, "highs": {"by": -20}}}, xs)
        self.assertTrue(set(out["info"]["chain"]) & {"lowpass", "ladder lp", "resample", "mp3"})
        for x, y in zip(xs, out["outputs"]["fitted"]):
            self.assertLess(P.profile(y, SR)["highs"], P.profile(x, SR)["highs"] - 5)
        self.assertLessEqual(out["info"]["counts"]["renders"], 3 * 14 + 3)

    def test_process_read(self):
        from bach_mcp.audio_processing.style.transfer import process_of
        self.assertEqual(process_of({"process": {"lowpass": 0.6, "nonsense": 1, "reverb": 2, "gate": 0}}),
                         {"lowpass": 0.6, "reverb": 1.0})
        self.assertEqual(process_of({"process": [{"tool": "drive", "amount": 0.3}, {"tool": "x"}]}), {"drive": 0.3})

    def test_follow_a_process_uses_only_its_tools(self):
        xs = [hit(seed=k, f0=200 + 60 * k) for k in range(3)]
        spec = {"process": {"lowpass": 0.5, "reverb": 0.4}, "dims": {"high_edge": {"max": 1500}}}
        for replan in (False, True):
            out = self.m.follow(spec, xs, replan=replan)
            self.assertLessEqual(set(out["info"]["chain"]), {"lowpass", "reverb"})
            for each in out["info"]["each"]:
                self.assertLessEqual(set(each), {"lowpass", "reverb"})
        out = self.m.follow({"process": {"lowpass": 0.2}, "dims": {"high_edge": {"max": 300}}}, xs)
        for each in [out["info"]["chain"]] + out["info"]["each"]:
            self.assertLessEqual(each.get("lowpass", 0), 0.45 + 1e-9)          # the leash: written 0.2 + 0.25
        V0 = self.m.measure(xs)
        chain, g = self.m.goals_from_process(spec, V0)
        i = {n: k for k, n in enumerate(A.FULL)}
        self.assertEqual(g.w[i["high_edge"]], 1.0)
        self.assertLessEqual(g.w[i["decay"]], 0.5)

    def test_occam_prefers_nothing_when_nothing_is_asked(self):
        xs = [hit(seed=k) for k in range(2)]
        V0 = self.m.measure(xs)
        from bach_mcp.audio_processing.style.transfer import Goals
        self.assertEqual(self.m.plan(V0, Goals(V0.copy(), np.ones(V0.shape[1]), [])), {})


class BenchTests(unittest.TestCase):
    def test_scores(self):
        x = hit()
        t = E.render_chain(x, SR, [["lowpass", {"hz": 1200}], ["room", {"decay_ms": 1500, "wet": 0.5}]])
        sc = B.Scorer(fx=False)
        fx, ft = sc.prepare([x, t])
        scale = np.ones(len(A.FULL))
        self.assertAlmostEqual(sc.score(ft, fx, ft, scale)["score"], 1.0, places=6)
        self.assertAlmostEqual(sc.score(fx, fx, ft, scale)["score"], 0.0, places=6)
        self.assertEqual(B.distances(fx, fx), {"mel": 0.0, "colour": 0.0, "envelope": 0.0})

    def test_jitter(self):
        rng = np.random.default_rng(1)
        chain = B.ARCHETYPES["hall"] + [["delay", {"ms": 100, "feedback": 0.85, "mix": 0.9}]]
        j = B.jitter(chain, rng)
        self.assertEqual([k for k, _ in j], [k for k, _ in chain])
        for (_, p), (_, q) in zip(chain, j):
            self.assertEqual(set(p), set(q))
        for _, q in j:
            for key in ("mix", "wet", "depth", "size", "damping"):
                if key in q:
                    self.assertLessEqual(q[key], 0.95)
            if "feedback" in q:
                self.assertLessEqual(q["feedback"], 0.9)

    def test_cases_are_deterministic(self):
        pool = [{"id": i, "path": f"/x/{i}.wav", "ms": 1000.0, "folder": f"f{i % 7}"} for i in range(70)]
        a = B.make_cases(pool, seed=5, quick=True)
        b = B.make_cases(pool, seed=5, quick=True)
        self.assertEqual(a, b)
        self.assertEqual(len(a["targets"]), B.N_TARGETS)
        taken = {r["id"] for r in a["targets"]}
        for case in a["style"]:
            self.assertEqual(len(case["refs"]), B.N_REFS)
            self.assertFalse(taken & {r["id"] for r in case["refs"]})
        kind = [c for c in a["style"] if c["ref_mode"] == "kind"][0]
        self.assertEqual(len({r["folder"] for r in kind["refs"]}), 1)


if __name__ == "__main__":
    unittest.main()
