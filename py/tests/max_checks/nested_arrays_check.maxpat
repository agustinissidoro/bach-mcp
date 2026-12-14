{
    "patcher": {
        "fileversion": 1,
        "appversion": {
            "major": 9,
            "minor": 2,
            "revision": 0,
            "architecture": "x64",
            "modernui": 1
        },
        "classnamespace": "box",
        "rect": [ 100.0, 100.0, 900.0, 680.0 ],
        "boxes": [
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 96.0, 129.0, 517.0, 22.0 ],
                    "text": "read /Users/agustin/Documents/GitHub/bach-mcp/py/tests/max_checks/nested_arrays_check.js"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "fontsize": 13.0,
                    "id": "obj-1",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 15.0, 900.0, 21.0 ],
                    "text": "Does a matrix (an array of arrays) survive a Max dictionary, and reach Python through bachmcp.shmdict?"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-2",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 40.0, 997.0, 21.0 ],
                    "text": "1. click make: the v8 box writes [[1, 2, 3], [4, 5, 6]] five ways, one key each (the Max window says what each gave back), and sends the dictionary to the memory nestcheck."
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-3",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 78.0, 900.0, 21.0 ],
                    "text": "2. in a terminal: .venv/bin/python py/tests/max_checks/nested_arrays_check.py   (each key: a matrix, flattened, or something else)"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-4",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 100.0, 900.0, 21.0 ],
                    "text": "3. back to Max: .venv/bin/python py/tests/max_checks/nested_arrays_check.py write, then click read back: does from_python come back as a matrix?"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-5",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 20.0, 150.0, 50.0, 23.0 ],
                    "text": "make"
                }
            },
            {
                "box": {
                    "filename": "nested_arrays_check.js",
                    "fontsize": 13.0,
                    "id": "obj-6",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 20.0, 185.0, 200.0, 23.0 ],
                    "saved_object_attributes": {
                        "embed": 0,
                        "parameter_enable": 0
                    },
                    "text": "v8 nested_arrays_check.js",
                    "textfile": {
                        "filename": "nested_arrays_check.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 260.0, 380.0, 240.0 ]
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-8",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 505.0, 380.0, 21.0 ],
                    "text": "what the v8 box made"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-9",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 440.0, 173.0, 80.0, 23.0 ],
                    "text": "bang"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-10",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 525.0, 150.0, 200.0, 21.0 ],
                    "text": "read back (the memory into Max)"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-11",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "patching_rect": [ 440.0, 215.0, 200.0, 23.0 ],
                    "text": "bachmcp.shmdict nestcheck"
                }
            },
            {
                "box": {
                    "id": "obj-12",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 440.0, 260.0, 380.0, 240.0 ]
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-13",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 440.0, 505.0, 380.0, 21.0 ],
                    "text": "the memory, read back into a Max dictionary"
                }
            },
            {
                "box": {
                    "fontsize": 13.0,
                    "id": "obj-14",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 650.0, 215.0, 82.0, 23.0 ],
                    "text": "print shmdict"
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "maxclass": "newobj",
                    "patching_rect": [ 20.0, 540.0, 420.0, 23.0 ],
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "", "", "", "" ],
                    "fontsize": 13.0,
                    "text": "dict.unpack parsed: js_nested: maxarray_parse: maxarray_rows:"
                }
            },
            {
                "box": {
                    "id": "obj-21",
                    "maxclass": "newobj",
                    "patching_rect": [ 20.0, 580.0, 125.0, 23.0 ],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "text": "print parsed"
                }
            },
            {
                "box": {
                    "id": "obj-22",
                    "maxclass": "newobj",
                    "patching_rect": [ 150.0, 580.0, 125.0, 23.0 ],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "text": "print js_nested"
                }
            },
            {
                "box": {
                    "id": "obj-23",
                    "maxclass": "newobj",
                    "patching_rect": [ 280.0, 580.0, 125.0, 23.0 ],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "text": "print maxarray_parse"
                }
            },
            {
                "box": {
                    "id": "obj-24",
                    "maxclass": "newobj",
                    "patching_rect": [ 410.0, 580.0, 125.0, 23.0 ],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "text": "print maxarray_rows"
                }
            },
            {
                "box": {
                    "id": "obj-30",
                    "maxclass": "comment",
                    "patching_rect": [ 20.0, 610.0, 860.0, 36.0 ],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "text": "Max window: \"print parsed: array u…\" = a real Max array; \"print parsed: 1 2 3 4 5 6\" (or a list) = a plain list. The v8 lines say the same in [brackets]: MaxArray or JS array."
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-11", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "source": [ "obj-11", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-16", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-5", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-11", 0 ],
                    "order": 0,
                    "source": [ "obj-6", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-7", 0 ],
                    "order": 1,
                    "source": [ "obj-6", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-11", 0 ],
                    "source": [ "obj-9", 0 ]
                }
            },
            {
                "patchline": {
                    "source": [ "obj-20", 0 ],
                    "destination": [ "obj-21", 0 ]
                }
            },
            {
                "patchline": {
                    "source": [ "obj-20", 1 ],
                    "destination": [ "obj-22", 0 ]
                }
            },
            {
                "patchline": {
                    "source": [ "obj-20", 2 ],
                    "destination": [ "obj-23", 0 ]
                }
            },
            {
                "patchline": {
                    "source": [ "obj-20", 3 ],
                    "destination": [ "obj-24", 0 ]
                }
            },
            {
                "patchline": {
                    "source": [ "obj-6", 0 ],
                    "destination": [ "obj-20", 0 ]
                }
            }
        ],
        "autosave": 0
    }
}