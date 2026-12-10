"""bachmcp.shmdict help: Python on the very dictionary Max holds.

    run examples/python/shmdicts.py

    call set <name> <key> <value...>    one key; several values: a list      → set <name> <key>
    call get <name> <key>               one key's value                       → get <name> <key> <value...>
    call keys <name>                    → keys <name> <key...>
    call transpose <name> <key> <mc>    every number under <key> plus <mc>   → transpose <name> <key>
    call big <name> <n>                 a score of n notes, nested dicts: what UDP could not carry comfortably
                                        → big <name> <n> <bytes>
    call watch <name>                   from now on, each change made in Max → changed <name> <bytes> <key...>

    eof                                 the script ends

Each write tells the Max object: with @notify 1 it then outputs its dictionary by itself.
"""
import os
import random
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "py")))  # the bach_mcp package

from bachmcp_max import loop, on, out  # noqa: E402

from bach_mcp.utilities.shmdict import ShmDict  # noqa: E402

watching = set()


@on("set")
def set_key(name, key, *values):
    d = ShmDict(name)
    d[key] = values[0] if len(values) == 1 else list(values)    # read, change, write: Max hears it
    return name, key


@on("get")
def get_key(name, key):
    value = ShmDict(name).get(key)
    return [name, key] + (value if isinstance(value, list) else [value])


@on("keys")
def keys(name):
    return [name] + list(ShmDict(name).keys())


@on("transpose")
def transpose(name, key, mc):
    d = ShmDict(name)
    data = d.read()

    def move(v):
        if isinstance(v, bool):
            return v
        if isinstance(v, (int, float)):
            return v + mc
        if isinstance(v, list):
            return [move(x) for x in v]
        if isinstance(v, dict):
            return {k: move(x) for k, x in v.items()}
        return v

    data[key] = move(data.get(key, []))
    d.write(data)
    return name, key


@on("big")
def big(name, n):
    rng = random.Random(n)
    notes = [{"onset": i * 125, "pitch": rng.choice([6000, 6200, 6400, 6700, 6900]) + 1200 * rng.randint(-1, 1),
              "dur": 125 * rng.randint(1, 4), "vel": rng.randint(40, 110)} for i in range(int(n))]
    d = ShmDict(name)
    d.write({"voices": [{"chords": [{"onset": x["onset"], "notes": [x]} for x in notes]}], "count": int(n)})
    return name, int(n), d.nbytes


@on("watch")
def watch(name):
    if name in watching:
        return
    d = ShmDict(name)
    d.listen()                              # from now on: nothing Max does is missed
    watching.add(name)

    def run():
        while d.wait():                     # sleeps until Max changes the memory
            out(*(["changed", name, d.nbytes] + list(d.keys())))

    threading.Thread(target=run, daemon=True).start()


out("ready")
loop()
