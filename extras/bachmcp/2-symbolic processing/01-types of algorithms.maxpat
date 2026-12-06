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
            357.0,
            93.0,
            1500.0,
            1500.0
        ],
        "boxes": [
            {
                "box": {
                    "id": "obj-3",
                    "linecount": 4,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        19.0,
                        18.0,
                        689.0,
                        60.0
                    ],
                    "text": "For this to work you need at least bach 0.9 (or one of its release candidates), using the flag 16 bit to mark selection.\n\nDepending on when you read these lines, this new version may be already publicly available on Max's Package Manager, or perhaps only as a dev-release on Patreon, or maybe just as a private release for the Ircam MusicaExMachina test group."
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-102",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        165.0,
                        490.0,
                        720.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-115",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        515.0,
                        165.0,
                        490.0,
                        720.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-128",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        1015.0,
                        165.0,
                        490.0,
                        720.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-142",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        1000.0,
                        1470.0,
                        250.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-146",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        1265.0,
                        1470.0,
                        215.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Types of algorithms: what each one reads and what it writes\n\nEvery instance is typed when it is made: generator, transformer or selector. The type only decides what the algorithm receives and what happens with its answer. The model is told which one it is writing; the connections are the same for the three.",
                    "linecount": 4,
                    "fontface": 1,
                    "id": "obj-101",
                    "patching_rect": [
                        19.0,
                        92.0,
                        1400.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "GENERATOR: Music from nothing.",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-103",
                    "patching_rect": [
                        19.0,
                        172.0,
                        470.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Reads: nothing from the roll, only its parameters.\nWrites: a whole NEW score, which replaces the roll's content.",
                    "linecount": 2,
                    "id": "obj-104",
                    "patching_rect": [
                        19.0,
                        200.0,
                        470.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "bwcompatibility": 80901,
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
                    "out": "nnnnnnnn",
                    "outlettype": [
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        ""
                    ],
                    "pitcheditrange": [
                        "null"
                    ],
                    "stafflines": [
                        5
                    ],
                    "textcolor": [
                        0,
                        0,
                        0,
                        1
                    ],
                    "versionnumber": 80901,
                    "voicenames": [
                        "[",
                        "]"
                    ],
                    "voicespacing": [
                        0.0,
                        17.0
                    ],
                    "id": "obj-105",
                    "patching_rect": [
                        19.0,
                        262.0,
                        470.0,
                        120.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s from.generator",
                    "id": "obj-106",
                    "patching_rect": [
                        19.0,
                        395.0,
                        127.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r to.generator",
                    "id": "obj-107",
                    "patching_rect": [
                        259.0,
                        395.0,
                        112.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "bang",
                    "id": "obj-108",
                    "patching_rect": [
                        19.0,
                        425.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r from.generator",
                    "id": "obj-109",
                    "patching_rect": [
                        19.0,
                        452.0,
                        127.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "args": [
                        "gen-demo",
                        "generator"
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
                        "",
                        ""
                    ],
                    "viewvisibility": 1,
                    "id": "obj-110",
                    "patching_rect": [
                        19.0,
                        485.0,
                        288.0,
                        365.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s to.generator",
                    "id": "obj-111",
                    "patching_rect": [
                        319.0,
                        485.0,
                        112.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "an algorithm that generates a slow chord progression in dorian",
                    "id": "obj-112",
                    "patching_rect": [
                        319.0,
                        520.0,
                        170.0,
                        58.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "prepend prompt",
                    "id": "obj-113",
                    "patching_rect": [
                        319.0,
                        640.0,
                        112.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<- output a score",
                    "linecount": 1,
                    "id": "obj-114",
                    "patching_rect": [
                        79.0,
                        426.0,
                        200.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "TRANSFORMER: Music from music.",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-116",
                    "patching_rect": [
                        520.0,
                        172.0,
                        470.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Reads: the score (all of it, or only the selection with process_only_selection).\nWrites: a modified copy of the score.",
                    "linecount": 3,
                    "id": "obj-117",
                    "patching_rect": [
                        520.0,
                        200.0,
                        470.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "bwcompatibility": 80901,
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
                    "out": "nnnnnnnn",
                    "outlettype": [
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        ""
                    ],
                    "pitcheditrange": [
                        "null"
                    ],
                    "stafflines": [
                        5
                    ],
                    "textcolor": [
                        0,
                        0,
                        0,
                        1
                    ],
                    "versionnumber": 80901,
                    "voicenames": [
                        "[",
                        "]"
                    ],
                    "voicespacing": [
                        0.0,
                        17.0
                    ],
                    "id": "obj-118",
                    "patching_rect": [
                        520.0,
                        262.0,
                        470.0,
                        120.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s from.transformer",
                    "id": "obj-119",
                    "patching_rect": [
                        520.0,
                        395.0,
                        141.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r to.transformer",
                    "id": "obj-120",
                    "patching_rect": [
                        760.0,
                        395.0,
                        127.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "dump",
                    "id": "obj-121",
                    "patching_rect": [
                        520.0,
                        425.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r from.transformer",
                    "id": "obj-122",
                    "patching_rect": [
                        520.0,
                        452.0,
                        141.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "args": [
                        "tr-demo",
                        "transformer"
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
                        "",
                        ""
                    ],
                    "viewvisibility": 1,
                    "id": "obj-123",
                    "patching_rect": [
                        520.0,
                        485.0,
                        288.0,
                        365.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s to.transformer",
                    "id": "obj-124",
                    "patching_rect": [
                        820.0,
                        485.0,
                        127.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "an algorithm that reverses the order of the pitches of every chord",
                    "id": "obj-125",
                    "patching_rect": [
                        820.0,
                        520.0,
                        170.0,
                        58.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "prepend prompt",
                    "id": "obj-126",
                    "patching_rect": [
                        820.0,
                        640.0,
                        112.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<- the roll sends its score",
                    "linecount": 1,
                    "id": "obj-127",
                    "patching_rect": [
                        580.0,
                        426.0,
                        200.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "SELECTOR: Choose, do not change.",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-129",
                    "patching_rect": [
                        1020.0,
                        172.0,
                        470.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Reads: the score.\nWrites: no notes at all, only SELECTIONS (sel ... messages) that mark notes in the roll.",
                    "linecount": 3,
                    "id": "obj-130",
                    "patching_rect": [
                        1020.0,
                        200.0,
                        470.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "bwcompatibility": 80901,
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
                    "out": "nnnnnnnn",
                    "outlettype": [
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        ""
                    ],
                    "pitcheditrange": [
                        "null"
                    ],
                    "stafflines": [
                        5
                    ],
                    "textcolor": [
                        0,
                        0,
                        0,
                        1
                    ],
                    "versionnumber": 80901,
                    "voicenames": [
                        "[",
                        "]"
                    ],
                    "voicespacing": [
                        0.0,
                        17.0
                    ],
                    "id": "obj-131",
                    "patching_rect": [
                        1020.0,
                        262.0,
                        470.0,
                        120.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s from.selector",
                    "id": "obj-132",
                    "patching_rect": [
                        1020.0,
                        395.0,
                        120.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r to.selector",
                    "id": "obj-133",
                    "patching_rect": [
                        1260.0,
                        395.0,
                        105.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "dump",
                    "id": "obj-134",
                    "patching_rect": [
                        1020.0,
                        425.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r from.selector",
                    "id": "obj-135",
                    "patching_rect": [
                        1020.0,
                        452.0,
                        120.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "args": [
                        "sel-demo",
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
                        "",
                        ""
                    ],
                    "viewvisibility": 1,
                    "id": "obj-136",
                    "patching_rect": [
                        1020.0,
                        485.0,
                        288.0,
                        365.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s to.selector",
                    "id": "obj-137",
                    "patching_rect": [
                        1320.0,
                        485.0,
                        105.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "an algorithm to select the highest note of every chord",
                    "id": "obj-138",
                    "patching_rect": [
                        1320.0,
                        520.0,
                        170.0,
                        58.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "prepend prompt",
                    "id": "obj-139",
                    "patching_rect": [
                        1320.0,
                        640.0,
                        112.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<- the roll sends its score",
                    "linecount": 1,
                    "id": "obj-140",
                    "patching_rect": [
                        1080.0,
                        426.0,
                        200.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "How it is wired: [bach.roll] outlet 0 -> bachmcp.bpatcher.algorithm inlet; its left outlet -> [bach.roll] inlet 0 (here with send / receive to keep the patch readable). The middle outlet bangs when a process is done; the right outlet is the dumpout (algo_loaded, algo_error, specs...). Inside, a bachmcp.translate on each side converts between bach's syntax and the JSON the algorithm sees. Prompt it with a message through [prepend prompt], or with bachmcp.prompt, and the model writes the algorithm, which loads by itself.",
                    "linecount": 3,
                    "id": "obj-141",
                    "patching_rect": [
                        19.0,
                        900.0,
                        1400.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The selection flag (selector, and transformers that work on a selection)",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-143",
                    "patching_rect": [
                        24.0,
                        1008.0,
                        1440.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Selectors write 'sel' messages to bach.roll and transformers can be told to process_only_selection: for this the roll must be able to mark selections for the algorithm. That is the bach 0.9 flag mentioned on top ('16 bit', see the note). Select notes in the roll with the mouse, set the transformer's process_only_selection to 1 (a checkbox in its panel) and only those are processed; a selector's result is shown as the roll's own selection, ready for the next algorithm. dump_selection_only 1 outputs just the selected material.",
                    "linecount": 3,
                    "id": "obj-144",
                    "patching_rect": [
                        24.0,
                        1035.0,
                        1440.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Tip: chain them. A selector marks notes, a transformer works on the selection: the roll is the common ground, the three types never talk to each other.",
                    "linecount": 1,
                    "id": "obj-145",
                    "patching_rect": [
                        24.0,
                        1130.0,
                        1440.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The short way: type the type with a NAME. Each of these replaces itself with a bpatcher, the same as above, at the same place (without a name it says so in the console and stays). Give distinct names: the name is how the model, the server and the files know the instance.",
                    "linecount": 2,
                    "fontface": 1,
                    "id": "obj-147",
                    "patching_rect": [
                        24.0,
                        1273.0,
                        1440.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [
                        "",
                        "",
                        ""
                    ],
                    "text": "bachmcp.generator g1",
                    "id": "obj-148",
                    "patching_rect": [
                        24.0,
                        1340.0,
                        156.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [
                        "",
                        "",
                        ""
                    ],
                    "text": "bachmcp.transformer t1",
                    "id": "obj-149",
                    "patching_rect": [
                        334.0,
                        1340.0,
                        170.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [
                        "",
                        "",
                        ""
                    ],
                    "text": "bachmcp.selector s1",
                    "id": "obj-150",
                    "patching_rect": [
                        644.0,
                        1340.0,
                        148.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Attributes follow the name, e.g. [bachmcp.transformer t1 @skills none @profile minimal-algorithmic-composer].",
                    "linecount": 1,
                    "id": "obj-151",
                    "patching_rect": [
                        24.0,
                        1370.0,
                        1440.0,
                        21.0
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-106",
                        0
                    ],
                    "source": [
                        "obj-105",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-105",
                        0
                    ],
                    "source": [
                        "obj-107",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-110",
                        0
                    ],
                    "source": [
                        "obj-108",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-110",
                        0
                    ],
                    "source": [
                        "obj-109",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-111",
                        0
                    ],
                    "source": [
                        "obj-110",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-113",
                        0
                    ],
                    "source": [
                        "obj-112",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-110",
                        0
                    ],
                    "source": [
                        "obj-113",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-119",
                        0
                    ],
                    "source": [
                        "obj-118",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-118",
                        0
                    ],
                    "source": [
                        "obj-120",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-118",
                        0
                    ],
                    "source": [
                        "obj-121",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-123",
                        0
                    ],
                    "source": [
                        "obj-122",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-124",
                        0
                    ],
                    "source": [
                        "obj-123",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-126",
                        0
                    ],
                    "source": [
                        "obj-125",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-123",
                        0
                    ],
                    "source": [
                        "obj-126",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-132",
                        0
                    ],
                    "source": [
                        "obj-131",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-131",
                        0
                    ],
                    "source": [
                        "obj-133",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-131",
                        0
                    ],
                    "source": [
                        "obj-134",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-136",
                        0
                    ],
                    "source": [
                        "obj-135",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-137",
                        0
                    ],
                    "source": [
                        "obj-136",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-139",
                        0
                    ],
                    "source": [
                        "obj-138",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-136",
                        0
                    ],
                    "source": [
                        "obj-139",
                        0
                    ]
                }
            }
        ],
        "autosave": 0,
        "patchlinecolor": [
            0.592156862745098,
            0.592156862745098,
            0.592156862745098,
            1.0
        ]
    }
}