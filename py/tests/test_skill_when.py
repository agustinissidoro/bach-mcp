"""The skill's parts that wait for a setting (<!-- when plans --> ...): never in the system prompt,
added after the settings only while that setting is on (prompt/skill.py settings_skill,
BufferSettings.skill_conditions, the hub's _with_sound)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.prompt.modes import instance_skill  # noqa: E402
from bach_mcp.prompt.skill import BUFFER_SKILL_PATH, read_skill, settings_skill, skill_for  # noqa: E402

TEXT = """<!-- buffer -->
always
<!-- when plans -->
PLANS PART
<!-- /when -->
<!-- when listen negative -->
LISTEN OR NEGATIVE
<!-- /when -->
<!-- /buffer -->
<!-- score -->
<!-- when plans -->
SCORE PLANS
<!-- /when -->
<!-- /score -->
"""


class WhenTests(unittest.TestCase):
    def test_the_system_prompt_never_has_them(self):
        out = skill_for(TEXT, "buffer", instance_type="buffer")
        self.assertIn("always", out)
        self.assertNotIn("PLANS", out)
        self.assertNotIn("LISTEN", out)
        self.assertNotIn("<!--", out)

    def test_only_the_settings_that_are_on(self):
        self.assertEqual(settings_skill(TEXT, "buffer", set(), "buffer"), "")
        self.assertEqual(settings_skill(TEXT, "buffer", {"plans"}, "buffer").strip(), "PLANS PART")
        self.assertEqual(settings_skill(TEXT, "buffer", {"negative"}, "buffer").strip(), "LISTEN OR NEGATIVE")
        both = settings_skill(TEXT, "buffer", {"plans", "listen"}, "buffer")
        self.assertLess(both.index("PLANS PART"), both.index("LISTEN OR NEGATIVE"))
        self.assertNotIn("SCORE PLANS", both)   # another mode's part stays its own

    def test_conditions_from_the_settings(self):
        self.assertEqual(BufferSettings().skill_conditions(), set())
        self.assertEqual(BufferSettings(plans=3, variations=6, listen=True).skill_conditions(), {"plans", "listen"})
        self.assertEqual(BufferSettings(plans=3, variations=1).skill_conditions(), set())   # one option: no plans
        self.assertEqual(BufferSettings(negative="music", allow_vst=True, reference=["x"]).skill_conditions(),
                         {"negative", "vst", "reference"})

    def test_the_buffer_skill(self):
        raw = read_skill(BUFFER_SKILL_PATH)
        system = instance_skill(raw, "buffer", "buffer")
        self.assertNotIn("plan_<its name>", system)
        self.assertNotIn("PLANS OK", system)
        plans = settings_skill(raw, "buffer", {"plans"}, "buffer")
        self.assertIn("PLANS OK", plans)
        self.assertIn("plan_<its name>", plans)
        self.assertNotIn("<!--", plans)
        for name in ("listen", "negative", "reference", "vst"):
            self.assertTrue(settings_skill(raw, "buffer", {name}, "buffer").strip(), name)

    def test_the_space_only_on_more_than_two_channels(self):
        """A stereo buffer's skill has no scene, no az/el/distance and no sp; the speakers part has them all."""
        raw = read_skill(BUFFER_SKILL_PATH)
        system = instance_skill(raw, "buffer", "buffer")
        for word in ("canvas.scene", "sp.place", "import audio_space", "az=None", "sp.Room"):
            self.assertNotIn(word, system, word)
        self.assertIn("layer.place(", system)
        self.assertEqual(BufferSettings(channels=2).skill_conditions(), set())
        self.assertIn("speakers", BufferSettings(channels=8).skill_conditions())
        space = settings_skill(raw, "buffer", {"speakers"}, "buffer")
        for word in ("canvas.scene(", "canvas.place(", "az=None", "sp.place(", "sp.Room(", "sp.parts("):
            self.assertIn(word, space, word)
        self.assertNotIn("<!--", space)
        self.assertNotIn("## The library, exactly", space)   # only the space's calls, not the whole sheet again


if __name__ == "__main__":
    unittest.main()
