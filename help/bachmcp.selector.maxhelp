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
        "rect": [
            406.0,
            231.0,
            1069.0,
            853.0
        ],
        "showrootpatcherontab": 0,
        "autosave": 0,
        "boxes": [
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        10.0,
                        300.0,
                        209.0,
                        22.0
                    ],
                    "saved_object_attributes": {
                        "filename": "helpstarter",
                        "parameter_enable": 0
                    },
                    "text": "js helpstarter bachmcp.selector"
                }
            },
            {
                "box": {
                    "border": 0,
                    "filename": "helpname.js",
                    "id": "obj-2",
                    "ignoreclick": 1,
                    "jsarguments": [
                        "bachmcp.selector"
                    ],
                    "maxclass": "jsui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "parameter_enable": 0,
                    "patching_rect": [
                        10.0,
                        10.0,
                        300.0,
                        57.6
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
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
                        "rect": [
                            406.0,
                            257.0,
                            1069.0,
                            827.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.selector"
                                    ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "id": "obj-1",
                                    "patching_rect": [
                                        10.0,
                                        10.0,
                                        1040.0,
                                        100.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "Type [bachmcp.selector <name>] in a box and it replaces itself with this bpatcher, ready to connect.",
                                    "id": "obj-2",
                                    "patching_rect": [
                                        10.0,
                                        118.0,
                                        1040.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "Needs a bachmcp.server running in any open patch: it says where the playground is, and answers prompts.",
                                    "id": "obj-3",
                                    "patching_rect": [
                                        10.0,
                                        145.0,
                                        1040.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "1. Start a bachmcp.server, then type here and press Enter. The model, local or Claude, writes the algorithm and it loads by itself.",
                                    "linecount": 2,
                                    "id": "obj-4",
                                    "patching_rect": [
                                        500.0,
                                        170.0,
                                        540.0,
                                        36.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "color": [
                                        1.0,
                                        1.0,
                                        1.0,
                                        1.0
                                    ],
                                    "fontface": 0,
                                    "fontname": "Arial",
                                    "maxclass": "bachmcp.prompt",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "id": "obj-5",
                                    "patching_rect": [
                                        500.0,
                                        220.0,
                                        330.0,
                                        80.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "text": "clear, addchord [0 [6000 500 100]], addchord [500 [6400 500 100]], addchord [1000 [6700 500 100]], addchord [1500 [7200 500 100]]",
                                    "id": "obj-6",
                                    "patching_rect": [
                                        30.0,
                                        180.0,
                                        440.0,
                                        52.0
                                    ],
                                    "linecount": 3
                                }
                            },
                            {
                                "box": {
                                    "bwcompatibility": 80300,
                                    "defaultnoteslots": [
                                        "null"
                                    ],
                                    "fontface": 0,
                                    "fontname": "Arial",
                                    "fontsize": 12.0,
                                    "loop": [
                                        0.0,
                                        1000.0
                                    ],
                                    "maxclass": "bach.roll",
                                    "numinlets": 6,
                                    "numoutlets": 8,
                                    "numvoices": 1,
                                    "out": "nnnnnnn",
                                    "outlettype": [
                                        "",
                                        "",
                                        "",
                                        "",
                                        "",
                                        "",
                                        "",
                                        "bang"
                                    ],
                                    "pitcheditrange": [
                                        "null"
                                    ],
                                    "stafflines": [
                                        5
                                    ],
                                    "textcolor": [
                                        0.0,
                                        0.0,
                                        0.0,
                                        1.0
                                    ],
                                    "versionnumber": 80300,
                                    "voicenames": [
                                        "[",
                                        "]"
                                    ],
                                    "voicespacing": [
                                        0.0,
                                        17.0
                                    ],
                                    "id": "obj-7",
                                    "patching_rect": [
                                        30.0,
                                        245.0,
                                        420.0,
                                        118.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "args": [
                                        "help_selector",
                                        "selector"
                                    ],
                                    "bgmode": 0,
                                    "border": 0,
                                    "clickthrough": 0,
                                    "enablehscroll": 0,
                                    "enablevscroll": 0,
                                    "lockeddragscroll": 0,
                                    "lockedsize": 0,
                                    "maxclass": "bpatcher",
                                    "name": "bachmcp.bpatcher.algorithm.maxpat",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "offset": [
                                        0.0,
                                        0.0
                                    ],
                                    "outlettype": [
                                        "",
                                        "bang",
                                        ""
                                    ],
                                    "viewvisibility": 1,
                                    "id": "obj-8",
                                    "patching_rect": [
                                        500.0,
                                        310.0,
                                        288.0,
                                        365.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "connect it to the roll both ways: the roll's first outlet to its inlet, its outlet to the roll's first inlet. The notes it picks are selected in the roll.",
                                    "linecount": 2,
                                    "id": "obj-10",
                                    "patching_rect": [
                                        30.0,
                                        375.0,
                                        440.0,
                                        36.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "Everything bachmcp.algorithm takes also works here: see its reference page.",
                                    "id": "obj-11",
                                    "patching_rect": [
                                        500.0,
                                        685.0,
                                        540.0,
                                        21.0
                                    ]
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-7",
                                        0
                                    ],
                                    "source": [
                                        "obj-6",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-8",
                                        0
                                    ],
                                    "source": [
                                        "obj-7",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-8",
                                        0
                                    ],
                                    "source": [
                                        "obj-5",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-7",
                                        0
                                    ],
                                    "source": [
                                        "obj-8",
                                        0
                                    ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [
                        10.0,
                        205.0,
                        80.0,
                        22.0
                    ],
                    "text": "p basic",
                    "varname": "basic_tab"
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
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
                        "rect": [
                            0.0,
                            26.0,
                            1069.0,
                            827.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.selector"
                                    ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "id": "obj-1",
                                    "patching_rect": [
                                        10.0,
                                        10.0,
                                        1040.0,
                                        100.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "An algorithm is a JavaScript file: its parameters, then function select(source, p).",
                                    "id": "obj-2",
                                    "patching_rect": [
                                        10.0,
                                        125.0,
                                        900.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 12.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "const params = {\n  above: { type: \"slider\", range: [3600, 9600], value: 6500, unit: \"mc\" },\n};\n\nfunction select(source, p) {\n  const notes = [];\n  eachNote(source, (n) => { if (n.pitch >= p.above) notes.push(n); });\n  return notes;\n}",
                                    "fontname": "Menlo",
                                    "linecount": 9,
                                    "id": "obj-3",
                                    "patching_rect": [
                                        10.0,
                                        155.0,
                                        640.0,
                                        141.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "Types: slider, range, toggle, menu, seed, curve, list. Pitches in midicents, times in ms.",
                                    "id": "obj-4",
                                    "patching_rect": [
                                        10.0,
                                        305.0,
                                        900.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "Library in scope: javascript/algorithmic_core_library (bachmcp.lib.index.js lists it).",
                                    "id": "obj-5",
                                    "patching_rect": [
                                        10.0,
                                        330.0,
                                        900.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "File: <playground>/algorithms/<instance name>.js. Saving the file reloads it.",
                                    "id": "obj-6",
                                    "patching_rect": [
                                        10.0,
                                        355.0,
                                        900.0,
                                        21.0
                                    ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "text": "select returns the notes it picks: the note objects of source, or their addresses [voice, chord, note], 1-based.",
                                    "id": "obj-7",
                                    "patching_rect": [
                                        10.0,
                                        380.0,
                                        900.0,
                                        21.0
                                    ]
                                }
                            }
                        ],
                        "lines": []
                    },
                    "patching_rect": [
                        150.0,
                        205.0,
                        152.0,
                        22.0
                    ],
                    "text": "p own algorithms"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        430.0,
                        205.0,
                        109.0,
                        22.0
                    ],
                    "text": "p attributes",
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
                        "rect": [
                            0.0,
                            26.0,
                            1069.0,
                            837.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.selector"
                                    ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "patching_rect": [
                                        10.0,
                                        10.0,
                                        620.0,
                                        76.0
                                    ],
                                    "id": "obj-1"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        100.0,
                                        1040.0,
                                        36.0
                                    ],
                                    "text": "Typed after the name in the box, [bachmcp.selector t1 @skills none @auto_dump 0], or sent as messages. They are the attributes of bachmcp.algorithm, which does the work inside; here the box passes them on.",
                                    "linecount": 2,
                                    "id": "obj-2"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        142.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@skills",
                                    "fontface": 1,
                                    "id": "obj-3"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        142.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "\"global\" (default): the skills the bachmcp.server chose. Otherwise names of skill files in playground/skills/ (no .md), read after the profile's. Applied at the next prompt.",
                                    "linecount": 2,
                                    "id": "obj-4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        184.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@profile",
                                    "fontface": 1,
                                    "id": "obj-5"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        184.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "\"global\" (default): the server's profile. Otherwise a file in playground/skills/profiles/ (no .json), e.g. minimal-algorithmic-composer. Applied at the next prompt.",
                                    "linecount": 2,
                                    "id": "obj-6"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        226.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@auto_dump",
                                    "fontface": 1,
                                    "id": "obj-7"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        226.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "1 (default): a parameter change outputs a score. 0: only bang does.",
                                    "id": "obj-8"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        253.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@source_mode",
                                    "fontface": 1,
                                    "id": "obj-9"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        253.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "1 (default): the first run takes the roll's score as the source and every later run starts again from it. 0: every run asks the roll for its score, working on what it holds now.",
                                    "linecount": 2,
                                    "id": "obj-10"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        295.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@input_mode",
                                    "fontface": 1,
                                    "id": "obj-11"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        295.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "The old name of process_only_selection: 1 works only on the selected notes (bach's flag 16), 0 (default) on the whole score.",
                                    "linecount": 2,
                                    "id": "obj-12"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        337.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@dump_replacesel",
                                    "fontface": 1,
                                    "id": "obj-13"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        337.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Taken from bachmcp.algorithm and meaningful only for a transformer: a selector ignores it.",
                                    "id": "obj-14"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        370.0,
                                        1040.0,
                                        21.0
                                    ],
                                    "text": "Try them on the panel: the instance reports them as it changes (right outlet of the bpatcher, to the console).",
                                    "fontface": 1,
                                    "id": "obj-15"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        397.0,
                                        109.5,
                                        23.0
                                    ],
                                    "text": "source_mode 0",
                                    "id": "obj-16"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        425.0,
                                        109.5,
                                        23.0
                                    ],
                                    "text": "source_mode 1",
                                    "id": "obj-17"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        453.0,
                                        102.0,
                                        23.0
                                    ],
                                    "text": "input_mode 1",
                                    "id": "obj-18"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        481.0,
                                        102.0,
                                        23.0
                                    ],
                                    "text": "input_mode 0",
                                    "id": "obj-19"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        509.0,
                                        94.5,
                                        23.0
                                    ],
                                    "text": "auto_dump 0",
                                    "id": "obj-20"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        537.0,
                                        94.5,
                                        23.0
                                    ],
                                    "text": "auto_dump 1",
                                    "id": "obj-21"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        565.0,
                                        94.5,
                                        23.0
                                    ],
                                    "text": "skills none",
                                    "id": "obj-22"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        593.0,
                                        109.5,
                                        23.0
                                    ],
                                    "text": "skills global",
                                    "id": "obj-23"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        621.0,
                                        282.0,
                                        23.0
                                    ],
                                    "text": "profile minimal-algorithmic-composer",
                                    "id": "obj-24"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        649.0,
                                        117.0,
                                        23.0
                                    ],
                                    "text": "profile global",
                                    "id": "obj-25"
                                }
                            },
                            {
                                "box": {
                                    "args": [
                                        "help_selector_attrs",
                                        "selector"
                                    ],
                                    "bgmode": 0,
                                    "border": 0,
                                    "clickthrough": 0,
                                    "enablehscroll": 0,
                                    "enablevscroll": 0,
                                    "lockeddragscroll": 0,
                                    "lockedsize": 0,
                                    "maxclass": "bpatcher",
                                    "name": "bachmcp.bpatcher.algorithm.maxpat",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "offset": [
                                        0.0,
                                        0.0
                                    ],
                                    "outlettype": [
                                        "",
                                        "bang",
                                        ""
                                    ],
                                    "viewvisibility": 1,
                                    "patching_rect": [
                                        500.0,
                                        402.0,
                                        288.0,
                                        365.0
                                    ],
                                    "id": "obj-26"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        810.0,
                                        777.0,
                                        181.6,
                                        23.0
                                    ],
                                    "text": "print selector_dumpout",
                                    "id": "obj-27"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        687.0,
                                        460.0,
                                        36.0
                                    ],
                                    "text": "The same attributes in a box:  [bachmcp.selector t1 @auto_dump 0 @source_mode 0]",
                                    "linecount": 2,
                                    "id": "obj-28"
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-16",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-17",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-18",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-19",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-20",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-21",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-22",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-23",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-24",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-26",
                                        0
                                    ],
                                    "source": [
                                        "obj-25",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-27",
                                        0
                                    ],
                                    "source": [
                                        "obj-26",
                                        2
                                    ]
                                }
                            }
                        ]
                    },
                    "varname": "attributes_tab"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        570.0,
                        205.0,
                        94.0,
                        22.0
                    ],
                    "text": "p messages",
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
                        "rect": [
                            0.0,
                            26.0,
                            1069.0,
                            1101.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.selector"
                                    ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "patching_rect": [
                                        10.0,
                                        10.0,
                                        620.0,
                                        76.0
                                    ],
                                    "id": "obj-1"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        100.0,
                                        1040.0,
                                        36.0
                                    ],
                                    "text": "The instance takes these at its inlet (from a bachmcp.prompt, a message box, a patch cord from the roll...). Messages for the roll are ignored, so instances can be chained.",
                                    "linecount": 2,
                                    "id": "obj-2"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        146.0,
                                        42.0,
                                        23.0
                                    ],
                                    "text": "bang",
                                    "id": "obj-3"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        146.0,
                                        34.5,
                                        23.0
                                    ],
                                    "text": "run",
                                    "id": "obj-4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        174.0,
                                        57.0,
                                        23.0
                                    ],
                                    "text": "repeat",
                                    "id": "obj-5"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        174.0,
                                        72.0,
                                        23.0
                                    ],
                                    "text": "bypass 1",
                                    "id": "obj-6"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        202.0,
                                        72.0,
                                        23.0
                                    ],
                                    "text": "bypass 0",
                                    "id": "obj-7"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        202.0,
                                        57.0,
                                        23.0
                                    ],
                                    "text": "snap 1",
                                    "id": "obj-8"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        230.0,
                                        57.0,
                                        23.0
                                    ],
                                    "text": "snap 3",
                                    "id": "obj-9"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        230.0,
                                        79.5,
                                        23.0
                                    ],
                                    "text": "verbose 1",
                                    "id": "obj-10"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        258.0,
                                        79.5,
                                        23.0
                                    ],
                                    "text": "verbose 0",
                                    "id": "obj-11"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        258.0,
                                        64.5,
                                        23.0
                                    ],
                                    "text": "watch 0",
                                    "id": "obj-12"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        286.0,
                                        64.5,
                                        23.0
                                    ],
                                    "text": "watch 1",
                                    "id": "obj-13"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        286.0,
                                        72.0,
                                        23.0
                                    ],
                                    "text": "get_name",
                                    "id": "obj-14"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        314.0,
                                        72.0,
                                        23.0
                                    ],
                                    "text": "get_type",
                                    "id": "obj-15"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        314.0,
                                        79.5,
                                        23.0
                                    ],
                                    "text": "get_specs",
                                    "id": "obj-16"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        342.0,
                                        64.5,
                                        23.0
                                    ],
                                    "text": "capture",
                                    "id": "obj-17"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        342.0,
                                        94.5,
                                        23.0
                                    ],
                                    "text": "input clear",
                                    "id": "obj-18"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        370.0,
                                        169.5,
                                        23.0
                                    ],
                                    "text": "dump_selection_only 0",
                                    "id": "obj-19"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        370.0,
                                        169.5,
                                        23.0
                                    ],
                                    "text": "dump_selection_only 1",
                                    "id": "obj-20"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        10.0,
                                        398.0,
                                        117.0,
                                        23.0
                                    ],
                                    "text": "dump_selection",
                                    "id": "obj-21"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "patching_rect": [
                                        200.0,
                                        398.0,
                                        124.5,
                                        23.0
                                    ],
                                    "text": "clear_selection",
                                    "id": "obj-22"
                                }
                            },
                            {
                                "box": {
                                    "args": [
                                        "help_selector_msgs",
                                        "selector"
                                    ],
                                    "bgmode": 0,
                                    "border": 0,
                                    "clickthrough": 0,
                                    "enablehscroll": 0,
                                    "enablevscroll": 0,
                                    "lockeddragscroll": 0,
                                    "lockedsize": 0,
                                    "maxclass": "bpatcher",
                                    "name": "bachmcp.bpatcher.algorithm.maxpat",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "offset": [
                                        0.0,
                                        0.0
                                    ],
                                    "outlettype": [
                                        "",
                                        "bang",
                                        ""
                                    ],
                                    "viewvisibility": 1,
                                    "patching_rect": [
                                        500.0,
                                        146.0,
                                        288.0,
                                        365.0
                                    ],
                                    "id": "obj-23"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        810.0,
                                        526.0,
                                        181.6,
                                        23.0
                                    ],
                                    "text": "print selector_dumpout",
                                    "id": "obj-24"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        561.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "param <name> <value...>",
                                    "fontface": 1,
                                    "id": "obj-25"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        561.0,
                                        700.0,
                                        36.0
                                    ],
                                    "text": "Sets a parameter of the loaded algorithm (param times 32, param register 4800 8400; pitches take note names too: param root Db4).",
                                    "linecount": 2,
                                    "id": "obj-26"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        603.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "prompt <text>",
                                    "fontface": 1,
                                    "id": "obj-27"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        603.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Sends the text to this instance's conversation; what the model writes loads by itself.",
                                    "id": "obj-28"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        630.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "load / load_algo / try_load_algo <path>",
                                    "fontface": 1,
                                    "id": "obj-29"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        630.0,
                                        700.0,
                                        36.0
                                    ],
                                    "text": "Load an algorithm file (try_load_algo ignores a failure). A load is not a run: nothing goes out until a bang.",
                                    "linecount": 2,
                                    "id": "obj-30"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        672.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "reload",
                                    "fontface": 1,
                                    "id": "obj-31"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        672.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Reads the algorithm file again (it also happens when the file changes: watch).",
                                    "id": "obj-32"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        699.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "open",
                                    "fontface": 1,
                                    "id": "obj-33"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        699.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Opens the algorithm's code in an editor.",
                                    "id": "obj-34"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        726.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "name <name> / get_name / get_type",
                                    "fontface": 1,
                                    "id": "obj-35"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        726.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Rename the instance; report its name or type out of the dumpout outlet.",
                                    "id": "obj-36"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        753.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "set_as_active_instance",
                                    "fontface": 1,
                                    "id": "obj-37"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        753.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "The one a Claude written to directly (Claude Desktop or Claude Code) works for.",
                                    "id": "obj-38"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        780.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "remove",
                                    "fontface": 1,
                                    "id": "obj-39"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        780.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "The server forgets this instance's conversation, answer and prompts waiting. Files stay.",
                                    "id": "obj-40"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        807.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "write_to_playground",
                                    "fontface": 1,
                                    "id": "obj-41"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        807.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Writes the last score to <playground>/scores/<name>.json.",
                                    "id": "obj-42"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        834.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "llll / dictionary <name>",
                                    "fontface": 1,
                                    "id": "obj-43"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        834.0,
                                        700.0,
                                        36.0
                                    ],
                                    "text": "A score in. A generator only passes it through while bypassed; a transformer or selector take it as their source.",
                                    "linecount": 2,
                                    "id": "obj-44"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        876.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "sync ...",
                                    "fontface": 1,
                                    "id": "obj-45"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        876.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "What the panel sends after a load (sync param..., sync snap...): applied without a run.",
                                    "id": "obj-46"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        903.0,
                                        325.0,
                                        36.0
                                    ],
                                    "text": "source_mode <0|1>, process_only_selection <0|1>, input_mode <0|1>",
                                    "fontface": 1,
                                    "linecount": 2,
                                    "id": "obj-47"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        903.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "As the attributes of the same names.",
                                    "id": "obj-48"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        945.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "capture, input clear",
                                    "fontface": 1,
                                    "id": "obj-49"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        945.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Take a new source from the roll; forget the source.",
                                    "id": "obj-50"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        972.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "dump_selection_only <0|1>",
                                    "fontface": 1,
                                    "id": "obj-51"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        972.0,
                                        700.0,
                                        36.0
                                    ],
                                    "text": "1 (default): the score outlet sends only the selected notes. 0: the whole source, the selected notes flagged.",
                                    "linecount": 2,
                                    "id": "obj-52"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        1014.0,
                                        325.0,
                                        21.0
                                    ],
                                    "text": "dump_selection, clear_selection, involutive",
                                    "fontface": 1,
                                    "id": "obj-53"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        340.0,
                                        1014.0,
                                        700.0,
                                        21.0
                                    ],
                                    "text": "Output the selection; select nothing; involutive is kept for later and ignored.",
                                    "id": "obj-54"
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-3",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-4",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-5",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-6",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-7",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-8",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-9",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-10",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-11",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-12",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-13",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-14",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-15",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-16",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-17",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-18",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-19",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-20",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-21",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-23",
                                        0
                                    ],
                                    "source": [
                                        "obj-22",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-24",
                                        0
                                    ],
                                    "source": [
                                        "obj-23",
                                        2
                                    ]
                                }
                            }
                        ]
                    },
                    "varname": "messages_tab"
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        710.0,
                        205.0,
                        86.5,
                        22.0
                    ],
                    "text": "p related",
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
                        "rect": [
                            0.0,
                            26.0,
                            1069.0,
                            827.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.selector"
                                    ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "patching_rect": [
                                        10.0,
                                        10.0,
                                        620.0,
                                        76.0
                                    ],
                                    "id": "obj-1"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        100.0,
                                        1040.0,
                                        21.0
                                    ],
                                    "text": "Other bachmcp objects that work with it, and the tutorials (Extras menu, bachmcp folder) that use it. Tutorials are named here by title only.",
                                    "id": "obj-2"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        131.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "objects",
                                    "fontface": 1,
                                    "id": "obj-3"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        131.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "bachmcp.algorithm (the engine inside), bachmcp.bpatcher.algorithm, bachmcp.gui.params, bachmcp.translate, bachmcp.prompt, bachmcp.server, bach.roll; the other types: bachmcp.generator, bachmcp.transformer",
                                    "linecount": 2,
                                    "id": "obj-4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        10.0,
                                        173.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "tutorials",
                                    "fontface": 1,
                                    "id": "obj-5"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        240.0,
                                        173.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "operating on selection; types of algorithms; prompting",
                                    "id": "obj-6"
                                }
                            }
                        ],
                        "lines": []
                    },
                    "varname": "related_tab"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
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
                        "rect": [
                            0.0,
                            26.0,
                            1069.0,
                            827.0
                        ],
                        "showontab": 1,
                        "boxes": [],
                        "lines": []
                    },
                    "patching_rect": [
                        290.0,
                        205.0,
                        48.0,
                        22.0
                    ],
                    "text": "p ?",
                    "varname": "q_tab"
                }
            }
        ],
        "lines": []
    }
}
