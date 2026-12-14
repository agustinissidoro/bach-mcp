"""An extension the recipe calls is called by every plan (his rule 2026-12-14)."""

import ast
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.tools.buffer_process_tools import extension_in_every_plan  # noqa: E402


def check(code, names=("vowelizer",)):
    tree = ast.parse(code)
    plans = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("plan_")]
    return extension_in_every_plan(tree, plans, set(names))


class ExtensionEveryPlanTest(unittest.TestCase):
    def test_one_plan_only_is_refused(self):
        got = check("def plan_a(x, sr, p):\n    return x.vowelizer()\n\ndef plan_b(x, sr, p):\n    return x\n")
        self.assertIsNotNone(got)
        self.assertIn("plan_b does not call s.vowelizer()", got["error"])
        self.assertEqual(got["line"], 4)

    def test_reached_through_a_helper_or_a_lambda(self):
        code = ("def cut(s):\n    return s.vowelizer(min_ms=40)\n\n"
                "def plan_a(x, sr, p):\n    return cut(x)\n\n"
                "def plan_b(x, sr, p):\n    f = lambda s: s.vowelizer()\n    return f(x)\n")
        self.assertIsNone(check(code))

    def test_no_extension_called_or_none_offered(self):
        code = "def plan_a(x, sr, p):\n    return x\n\ndef plan_b(x, sr, p):\n    return x.vowelizer()\n"
        self.assertIsNone(check("def plan_a(x, sr, p):\n    return x\n\ndef plan_b(x, sr, p):\n    return x\n"))
        self.assertIsNone(check(code, names=()))

    def test_another_plan_is_not_a_helper(self):
        code = ("def plan_a(x, sr, p):\n    return x.vowelizer()\n\n"
                "def plan_b(x, sr, p):\n    return plan_a(x, sr, p)\n")   # a plan reached is not this plan's own use
        self.assertIsNotNone(check(code))


if __name__ == "__main__":
    unittest.main()
