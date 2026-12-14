"""What Python gets from [bachmcp.shmdict nestcheck] (nested_arrays_check.maxpat), and what Max gets back.

    .venv/bin/python py/tests/max_checks/nested_arrays_check.py          read: each key, and whether it is a matrix
    .venv/bin/python py/tests/max_checks/nested_arrays_check.py write    write from_python: [[1, 2, 3], [4, 5, 6]]
                                                                         (then bang the read-back message in Max)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))  # the bach_mcp package

from bach_mcp.utilities.shmdict import NoShmDict, ShmDict  # noqa: E402

NAME = "nestcheck"
MATRIX = [[1, 2, 3], [4, 5, 6]]


def verdict(value) -> str:
    if value == MATRIX:
        return "a matrix: OK"
    if value == [x for row in MATRIX for x in row]:
        return "flattened"
    return "something else"


def main() -> None:
    try:
        d = ShmDict(NAME)
    except NoShmDict:
        sys.exit(f"no shared memory {NAME}: open nested_arrays_check.maxpat and click make first")
    if sys.argv[1:] == ["write"]:
        data = d.read()
        data["from_python"] = MATRIX
        d.write(data)
        print("wrote from_python; now click read back in Max")
        return
    print("the text in the memory:")
    print(d.text())
    print()
    for key, value in d.read().items():
        print(f"{key:16} {json.dumps(value):40} {verdict(value)}")


if __name__ == "__main__":
    main()
