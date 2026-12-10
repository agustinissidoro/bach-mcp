"""ShmDict: the dictionary of bachmcp.shmdict, from Python.

The Max object is not here: a small C++ program built from the same header stands in for it,
to check that both sides read and write the memory the same way.
"""

import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.utilities.shmdict import NoShmDict, ShmDict  # noqa: E402

HEADER_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "sources", "bachmcp.shmdict", "source")

STAND_IN = r'''
#include "bachmcp.shmdict.h"
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
// argv: name, "read" | "write <json>": the way the Max object does it
int main(int argc, char **argv) {
    std::string shm = std::string(SHMDICT_PREFIX) + argv[1];
    int fd = shm_open(shm.c_str(), O_RDWR, 0);
    if (fd < 0) return 2;
    struct stat st; fstat(fd, &st);
    t_shmdicthead *h = (t_shmdicthead *)mmap(0, st.st_size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (memcmp(h->magic, "BMSD", 4) || h->state != SHMDICT_LIVE) return 3;
    char *text = (char *)h + h->data_offset;
    if (!strcmp(argv[2], "read")) {
        if (h->serial & 1) return 4;
        fwrite(text, 1, h->length, stdout);
    } else {
        size_t n = strlen(argv[3]);
        if (n > h->capacity) return 5;
        h->serial++; memcpy(text, argv[3], n); h->length = n; h->serial++;
    }
    return 0;
}
'''


class ShmDictTest(unittest.TestCase):
    NAME = "tdict"

    def setUp(self):
        try:
            ShmDict(self.NAME).unlink()
        except NoShmDict:
            pass

    def tearDown(self):
        try:
            ShmDict(self.NAME).unlink()
        except NoShmDict:
            pass

    def test_roundtrip_and_mapping(self):
        d = ShmDict.create(self.NAME, {"a": 1})
        d["b"] = [1, 2.5, None]
        d.update(c={"é": "ñ"})
        self.assertEqual(d.read(), {"a": 1, "b": [1, 2.5, None], "c": {"é": "ñ"}})
        self.assertEqual(ShmDict(self.NAME).read(), d.read())
        self.assertIn("a", d)
        with self.assertRaises(TypeError):
            d.write([1, 2])

    def test_growth_is_followed(self):
        a = ShmDict.create(self.NAME)
        b = ShmDict(self.NAME)
        a.write({"big": "x" * 500000})
        self.assertEqual(len(b.read()["big"]), 500000)     # b followed the new object
        self.assertEqual(b.serial % 2, 0)

    def test_stand_in(self):
        cc = shutil.which("c++")
        if not cc:
            self.skipTest("no C++ compiler")
        with tempfile.TemporaryDirectory() as tmp:
            src, exe = os.path.join(tmp, "s.cpp"), os.path.join(tmp, "s")
            with open(src, "w") as f:
                f.write(STAND_IN)
            subprocess.run([cc, "-std=c++17", "-I", HEADER_DIR, src, "-o", exe], check=True)
            d = ShmDict.create(self.NAME, {"k": [1, 2]})
            out = subprocess.run([exe, self.NAME, "read"], check=True, capture_output=True, text=True).stdout
            self.assertEqual(out, d.text())
            subprocess.run([exe, self.NAME, "write", '{"from":"c++"}'], check=True)
            self.assertEqual(d.read(), {"from": "c++"})
            self.assertEqual(d.serial % 2, 0)

    def test_never_half_written(self):
        d = ShmDict.create(self.NAME, {})
        p = multiprocessing.Process(target=_hammer, args=(self.NAME, 300))
        p.start()
        while p.is_alive():
            v = d.read()
            if "pad" in v:
                self.assertEqual(len(v["pad"]), v["i"] * 700 % 200000)
        p.join()


def _hammer(name, n):
    d = ShmDict(name)
    for i in range(n):
        d.write({"i": i, "pad": "x" * (i * 700 % 200000)})


if __name__ == "__main__":
    unittest.main()
