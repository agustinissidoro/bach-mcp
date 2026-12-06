"""PShmBuffer: the polybuffer of shared memories of bachmcp.pshmbuffer~, from Python.

The Max object is not here: a small C++ program built from the same header stands in for it,
to check that both sides read the index the same way.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer  # noqa: E402

HEADER_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "sources", "bachmcp.shmbuffer~", "source")

STANDIN = r"""
#include "bachmcp.shmbuffer.h"
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>
int main(int argc, char **argv) {
    char name[64];
    snprintf(name, sizeof(name), "%s%s", SHMBUFFER_PREFIX, argv[1]);
    int fd = shm_open(name, O_RDWR, 0);
    if (fd < 0) return 2;
    t_pshmindex *i = (t_pshmindex *)mmap(NULL, sizeof(t_pshmindex), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (memcmp(i->magic, "BMPB", 4) || i->state != SHMBUFFER_LIVE) return 3;
    unsigned last = i->count;
    snprintf(name, sizeof(name), "%s%s.%u", SHMBUFFER_PREFIX, argv[1], last);
    int f2 = shm_open(name, O_RDONLY, 0);
    t_shmheader h; memset(&h, 0, sizeof(h));
    if (f2 >= 0) { void *p = mmap(NULL, sizeof(h), PROT_READ, MAP_SHARED, f2, 0); memcpy(&h, p, sizeof(h)); }
    printf("%u %llu %llu %u\n", i->count, (unsigned long long)i->serial, (unsigned long long)h.frames, h.channels);
    return 0;
}
"""


class PShmBufferTests(unittest.TestCase):
    def setUp(self):
        self.name = f"t{os.getpid() % 100000}"
        self.poly = PShmBuffer.create(self.name)

    def tearDown(self):
        self.poly.unlink()

    def test_append_index_pop(self):
        p = self.poly
        self.assertEqual(len(p), 0)
        a = p.append(np.ones((100, 2)), sr=48000)
        p.append(frames=10)
        self.assertEqual(len(p), 2)
        self.assertEqual(a.name, f"{self.name}.1")
        self.assertEqual(p[1].array.shape, (100, 2))
        self.assertEqual(p[1].sr, 48000)
        self.assertEqual(p[-1].frames, 10)
        # the same memory by its own name, as any program would open it
        self.assertTrue(np.all(ShmBuffer(f"{self.name}.1").array == 1))
        with self.assertRaises(IndexError):
            p[0]
        serial = p.serial
        p[2].write(np.zeros(5))          # a member's touch raises the index too
        self.assertGreater(p.serial, serial)
        p.pop()
        self.assertEqual(len(p), 1)
        with self.assertRaises(NoShmBuffer):
            ShmBuffer(f"{self.name}.2")

    def test_join_and_clear(self):
        self.poly.append(np.zeros(4))
        other = PShmBuffer(self.name)
        self.assertEqual(len(other), 1)
        other.clear()
        self.assertEqual(len(self.poly), 0)
        with self.assertRaises(NoShmBuffer):
            PShmBuffer("nothing-here")

    def test_names(self):
        with self.assertRaises(ValueError):
            PShmBuffer.create("a-name-much-too-long")

    @unittest.skipUnless(shutil.which("c++"), "no C++ compiler")
    def test_the_header_reads_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, exe = os.path.join(tmp, "s.cpp"), os.path.join(tmp, "s")
            with open(src, "w") as f:
                f.write(STANDIN)
            subprocess.run(["c++", "-std=c++17", "-I", HEADER_DIR, src, "-o", exe], check=True)
            self.poly.append(frames=7, channels=3)
            out = subprocess.run([exe, self.name], capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(out, ["1", str(self.poly.serial), "7", "3"])


if __name__ == "__main__":
    unittest.main()
