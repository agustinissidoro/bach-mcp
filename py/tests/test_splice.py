"""A resend after a refusal may carry only the functions it changes: send_buffer_process puts them into the last
file (buffer_process_tools._splice)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.tools.buffer_process_tools import _splice  # noqa: E402

LAST = '''# Three plans of a bell.
import numpy as np
from bach_mcp.audio_processing.library import audio_compose as ac

LEVEL = 0.5


def helper(s):
    return s


# the first plan
def plan_a(x, sr, p):
    return helper(x)


@staticmethod
def plan_b(x, sr, p):
    return x * LEVEL


def plan_c(x, sr, p):
    return x
'''


class SpliceTest(unittest.TestCase):
    def test_one_function_replaced_the_rest_kept(self):
        new = "\ndef plan_b(x, sr, p):\n    return x * 0.25\n"
        text, said = _splice(LAST, new)
        self.assertTrue(text.startswith("# Three plans of a bell.\n"))
        self.assertIn("return x * 0.25", text)
        self.assertNotIn("x * LEVEL", text)
        self.assertNotIn("@staticmethod", text)
        self.assertIn("# the first plan\ndef plan_a", text)
        self.assertIn("def plan_c", text)
        self.assertEqual(said, ["replaced plan_b"])
        compile(text, "x", "exec")

    def test_comment_above_replaced_with_its_function(self):
        text, _ = _splice(LAST, "# the first plan, louder\ndef plan_a(x, sr, p):\n    return 2 * x\n")
        self.assertIn("# the first plan, louder\ndef plan_a", text)
        self.assertNotIn("# the first plan\n", text)

    def test_new_helper_constant_and_import_added(self):
        new = "import math\nLEVEL = 0.1\ndef louder(s):\n    return s * 2\ndef plan_c(x, sr, p):\n    return louder(x)\n"
        text, said = _splice(LAST, new)
        self.assertIn("LEVEL = 0.1", text)
        self.assertNotIn("LEVEL = 0.5", text)
        self.assertIn("def louder", text)
        self.assertIn("import math", text)
        self.assertLess(text.index("import math"), text.index("LEVEL"))
        self.assertEqual(said, ["replaced LEVEL, plan_c", "added louder", "imported import math"])
        compile(text, "x", "exec")

    def test_a_whole_file_is_not_spliced(self):
        self.assertIsNone(_splice(LAST, LAST.replace("0.5", "0.6")))

    def test_top_level_code_or_bad_syntax_not_spliced(self):
        self.assertIsNone(_splice(LAST, "def plan_a(x, sr, p):\n    return x\nprint(1)\n"))
        self.assertIsNone(_splice(LAST, "def plan_a(x, sr, p:\n"))
        self.assertIsNone(_splice(LAST, "import math\n"))

ONE = """# A bell into rain.
import numpy as np
import audio_compose


def helper(s):
    return s


def process(x, sr, p):
    return helper(x)
"""


class ProcessAloneTest(unittest.TestCase):
    """A file without plans has process only: a resend of process alone is a part, its imports kept."""

    def test_process_alone_is_spliced(self):
        text, said = _splice(ONE, "def process(x, sr, p):\n    return 2 * x\n")
        self.assertIn("import audio_compose", text)
        self.assertIn("return 2 * x", text)
        self.assertIn("def helper", text)
        self.assertTrue(text.startswith("# A bell into rain.\n"))
        self.assertEqual(said, ["replaced process"])

    def test_process_with_its_own_comment_is_spliced(self):
        text, _ = _splice(ONE, "# louder\ndef process(x, sr, p):\n    return 2 * x\n")
        self.assertIn("import numpy as np", text)
        self.assertTrue(text.startswith("# A bell into rain.\n"))

    def test_whole_file_with_other_imports_is_whole(self):
        whole = "# Another idea.\nimport math\n\n\ndef process(x, sr, p):\n    return x\n"
        self.assertIsNone(_splice(ONE, whole))
        self.assertIsNone(_splice(ONE, ONE.replace("helper(x)", "x")))


if __name__ == "__main__":
    unittest.main()
