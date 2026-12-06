"""Style and processing analysis, prototype (2026-12-02): a cheap profile of what a sound designer
listens for (profile.py), the effects a method may use (effects.py), what each effect does to the profile
(atlas.py), a method that copies a style or follows a written profile (transfer.py), the old probe-and-fit
method kept as a baseline (probe_fit.py), and the ground-truth bench that scores them (bench.py).

Nothing here is reached by the MCP, the runner or a recipe yet."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(os.path.dirname(HERE), "library")
PY = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for _p in (LIBRARY, PY):
    if _p not in sys.path:
        sys.path.insert(0, _p)
DATA = os.path.join(HERE, "data")
ROOT = os.path.dirname(PY)                 # the repository
