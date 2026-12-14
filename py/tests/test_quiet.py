"""The decoders' noise on stderr (libmpg123's line per damaged MP3 frame) dropped, everything else passed on."""

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

CHILD = r"""
import os, sys, time
sys.path.insert(0, %r)
from bach_mcp.utilities.quiet import filter_stderr, skipped
filter_stderr()
os.write(2, b"[src/libmpg123/layer3.c:INT123_do_layer3():1776] error: part2_3_length (3072) too large for available bit count (2712)\n")
print("a line of the code's own", file=sys.stderr, flush=True)
for _ in range(50):
    os.write(2, b"[src/libmpg123/layer3.c:INT123_do_layer3():1776] error: part2_3_length (2816) too large for available bit count (2712)\n")
os.write(2, b"a C library's other message\n")
time.sleep(0.3)
print("skipped", skipped(), file=sys.stderr, flush=True)
time.sleep(0.2)
"""


class Quiet(unittest.TestCase):
    def test_decoder_lines_dropped(self):
        got = subprocess.run([sys.executable, "-c", CHILD % os.path.join(HERE, "..")], capture_output=True,
                             text=True, timeout=30).stderr
        self.assertNotIn("part2_3_length", got)
        self.assertNotIn("damaged frames", got)
        self.assertIn("a line of the code's own", got)
        self.assertIn("a C library's other message", got)
        self.assertIn("skipped 51", got)


if __name__ == "__main__":
    unittest.main()
