"""The library's exact calls in the buffer skill (tools/library_api.py), and the static check that
says every wrong name of a recipe in one answer (buffer_process_tools.static_check)."""
import ast
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.prompt.skill import BUFFER_SKILL_PATH, read_skill, skill_for
from bach_mcp.tools import buffer_process_tools as b
from bach_mcp.tools.library_api import MARKER, sheet

HEADER = ("import audio_compose\nimport audio_core as ac\nimport audio_treat as at\nimport audio_engines as ae\n"
          "import audio_plugins as ap\nimport audio_corpus\ncanvas = audio_compose.Canvas(48000)\n"
          "layer = canvas.layer(\"l\")\nev = layer.events(4)\n")


class SheetTest(unittest.TestCase):
    def test_made_from_the_code(self):
        text = sheet()
        play = next(line for line in text.splitlines() if "layer.play(" in line)
        self.assertIn("steady=0.5", play)
        self.assertNotIn("gain_db", play, "gain_db is an event's field, not play's")
        self.assertIn("gain_db", next(line for line in text.splitlines() if "an event's fields" in line))
        self.assertIn("choose=", next(line for line in text.splitlines() if "layer.scatter(" in line))
        self.assertIn("ae.grains(x, sr, millis", text)
        for gone in ("at.granulate(", "at.freeze(", "at.reverb(", "audio_compose.process("):
            self.assertNotIn(gone, text)

    def test_in_the_buffer_skill_only(self):
        raw = read_skill(BUFFER_SKILL_PATH)
        self.assertIn(MARKER, raw)
        buffer = skill_for(raw, "buffer")
        self.assertNotIn(MARKER, buffer)
        self.assertIn("## The library, exactly", buffer)
        self.assertIn("layer.play(events, voice", buffer)
        self.assertNotIn("The library, exactly", skill_for(read_skill(), "score"))

    def test_the_skills_examples_use_only_real_names(self):
        """Every call in the skill's code that parses names what the library has, with its arguments."""
        text = read_skill(BUFFER_SKILL_PATH)
        snippets = re.findall(r"```python\n(.*?)```", text, re.S)
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        snippets += [s.replace("\n", " ") for s in re.findall(r"`([^`]+)`", prose)]
        checked = 0
        for snippet in snippets:
            if "(" not in snippet:
                continue
            try:
                tree = ast.parse(HEADER + snippet)
            except SyntaxError:
                continue
            checked += 1
            wrong = (b._unknown_library_calls(tree) + b._unknown_keywords(tree) + b._replaced_calls(tree)
                     + b._unknown_members(tree))
            self.assertEqual([e["error"] for e in wrong], [], snippet)
        self.assertGreater(checked, 50)


class EveryProblemAtOnceTest(unittest.TestCase):
    def problems(self, code, declared=()):
        found = b.static_check(code, set(declared))
        self.assertFalse(found["ok"])
        return [e["error"] for e in found["problems"]]

    def test_several_wrong_names_in_one_answer(self):
        code = ("# t\nimport audio_compose\nimport audio_engines as ae\ndef process(x, sr, p):\n"
                "    s = audio_compose.source(x, sr)\n    s = s.grains(100, size=3)\n    y = ae.grainz(x, sr)\n"
                "    return s.hold(100, speed=2) if p['q'] else y\n")
        said = self.problems(code)
        self.assertEqual(len(said), 4, said)
        self.assertTrue(any("grainz" in e for e in said))
        self.assertTrue(any("speed" in e for e in said))
        self.assertTrue(any("p['q']" in e for e in said))

    def test_a_field_given_to_play(self):
        code = ("# t\nimport audio_compose\ndef process(x, sr, p):\n    cv = audio_compose.Canvas(sr)\n"
                "    ev = cv.events(4)\n    v = audio_compose.voice([x])\n    cv.play(ev, v, gain_db=-6)\n    return cv\n")
        (said,) = self.problems(code)
        self.assertIn("a field of each event", said)

    def test_a_module_never_imported(self):
        (said,) = self.problems("# t\ndef process(x, sr, p):\n    return audio_compose.Canvas(sr)\n")
        self.assertIn("add import audio_compose", said)

    def test_events_and_canvas_members(self):
        code = ("# t\nimport audio_compose\ndef process(x, sr, p):\n    cv = audio_compose.Canvas(sr)\n"
                "    ev = cv.layer('a').events(4)\n    ev = ev.thin(0.5)\n    ev.set('pan', 0.2, when_ms=3)\n"
                "    ev.shuffle()\n    ev.append({})\n    cv.place_at(x)\n    return cv\n")
        said = self.problems(code)
        self.assertEqual(len(said), 3, said)

    def test_a_right_file_passes(self):
        code = ("# t\nimport audio_compose\nimport numpy as np\ndef process(x, sr, p):\n"
                "    rng = audio_compose.rng(p)\n    cv = audio_compose.Canvas(sr, length_ms=1000)\n"
                "    l = cv.layer('a')\n    ev = l.events(4, regularity=0.2)\n"
                "    ev.set('gain_db', [-6, 0]).set('pan', lambda e, i: i % 2)\n"
                "    v = audio_compose.voice([audio_compose.source(x, sr)], pick='order', vary=0.2)\n"
                "    l.play(ev, v, steady=1, room=0.2)\n    for e in ev:\n"
                "        e['cents'] = float(rng.uniform(-100, 100))\n    print(len(ev), ev.times, ev.span_ms, np.pi)\n"
                "    return cv\n")
        self.assertTrue(b.static_check(code, set())["ok"])


if __name__ == "__main__":
    unittest.main()
