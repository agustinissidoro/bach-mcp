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
            34.0,
            92.0,
            1500.0,
            1000.0
        ],
        "boxes": [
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
                        120.0,
                        720.0,
                        830.0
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
                    "id": "obj-123",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        750.0,
                        120.0,
                        740.0,
                        330.0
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
                    "id": "obj-127",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        750.0,
                        465.0,
                        740.0,
                        485.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The structure of a playground\n\nEverything the model writes and reads lives in ONE folder, the playground. Nothing is hidden: every file is plain text you can open, read, copy to another computer or put in git. Default: playground/ inside the package.",
                    "linecount": 4,
                    "fontface": 1,
                    "id": "obj-101",
                    "patching_rect": [
                        14.0,
                        12.0,
                        1000.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "1) What is inside (made by bachmcp.server when anything is missing)",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-103",
                    "patching_rect": [
                        24.0,
                        128.0,
                        600.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "algorithms/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-104",
                    "patching_rect": [
                        24.0,
                        160.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<name>.js: the algorithm of every generator, transformer and selector, plus <name>.json beside it with its settings and presets. Edit the .js yourself and the instance reloads it (it is watched).",
                    "linecount": 3,
                    "id": "obj-105",
                    "patching_rect": [
                        180.0,
                        160.0,
                        540.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "scores/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-106",
                    "patching_rect": [
                        24.0,
                        219.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<name>.json: scores read or written for an instance (JSON that mirrors bach: voices > chords > notes, in milliseconds and midicents).",
                    "linecount": 2,
                    "id": "obj-107",
                    "patching_rect": [
                        180.0,
                        219.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "prompts/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-108",
                    "patching_rect": [
                        24.0,
                        263.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<name>.jsonl: the whole conversation of an instance, one line per turn. Prompt it again tomorrow and it remembers; remove the file to forget.",
                    "linecount": 2,
                    "id": "obj-109",
                    "patching_rect": [
                        180.0,
                        263.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "gen/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-110",
                    "patching_rect": [
                        24.0,
                        307.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "gen~ code of synth and fx instances: <name>.genexpr, a <name>.gendsp that gen~ opens, and <name>.json.",
                    "linecount": 2,
                    "id": "obj-111",
                    "patching_rect": [
                        180.0,
                        307.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "recipes/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-112",
                    "patching_rect": [
                        24.0,
                        351.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "the recipes of buffer instances (sound processing and composing), plus what they render.",
                    "linecount": 2,
                    "id": "obj-113",
                    "patching_rect": [
                        180.0,
                        351.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "databases/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-114",
                    "patching_rect": [
                        24.0,
                        395.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "sound corpora (<name>.db, SQLite) made by bachmcp.database. A database may be moved or copied alone.",
                    "linecount": 2,
                    "id": "obj-115",
                    "patching_rect": [
                        180.0,
                        395.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "context/skills/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-116",
                    "patching_rect": [
                        24.0,
                        439.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "what the model is told: core-algorithmic.md, core-electronic.md, core-sound-design.md, quantizer.md.",
                    "linecount": 2,
                    "id": "obj-117",
                    "patching_rect": [
                        180.0,
                        439.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "context/docs/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-118",
                    "patching_rect": [
                        24.0,
                        483.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "reference documents the model can look up (e.g. instruments/), in folders.",
                    "linecount": 1,
                    "id": "obj-119",
                    "patching_rect": [
                        180.0,
                        483.0,
                        540.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "context/profiles/",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-120",
                    "patching_rect": [
                        24.0,
                        512.0,
                        150.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "<name>.json: which skills and docs an instance gets, e.g. minimal-algorithmic-composer = {\"skills\": [\"core-algorithmic\"], \"docs\": [\"instruments\"]}.",
                    "linecount": 2,
                    "id": "obj-121",
                    "patching_rect": [
                        180.0,
                        512.0,
                        540.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Other folders may appear as you use other features: freesound/ (searches and previews), plugins/ (scanned AU/VST3), sounds/.",
                    "linecount": 2,
                    "id": "obj-122",
                    "patching_rect": [
                        24.0,
                        560.0,
                        696.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "2) What is safe to edit by hand",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-124",
                    "patching_rect": [
                        760.0,
                        128.0,
                        700.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "YES: algorithms/<name>.js (the code is yours; keep the params block valid), scores/*.json, context/skills/*.md and context/profiles/*.json to teach the model your own way of working (see tutorial 08), new files in context/docs/.\n\nCOPIES THAT FOLLOW THE PACKAGE: the core skills and docs in context/ are copies of the package's. While you have not touched them they are refreshed whenever the package changes (context/.copied.json remembers each copy's fingerprint). Once you edit one it is YOURS and is never overwritten; delete it to get the package's version back.",
                    "linecount": 8,
                    "id": "obj-125",
                    "patching_rect": [
                        760.0,
                        160.0,
                        700.0,
                        126.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Do not rename files of an instance by hand while Max is open: the instance name IS the file name (hello.js, hello.json, hello.jsonl). Use the name message instead.",
                    "linecount": 2,
                    "fontface": 1,
                    "bgcolor": [
                        1.0,
                        0.0,
                        0.0,
                        1.0
                    ],
                    "id": "obj-126",
                    "patching_rect": [
                        760.0,
                        370.0,
                        700.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "3) Finding and changing the playground",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-128",
                    "patching_rect": [
                        760.0,
                        473.0,
                        700.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "int"
                    ],
                    "parameter_enable": 0,
                    "id": "obj-129",
                    "patching_rect": [
                        760.0,
                        510.0,
                        24.0,
                        24.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [
                        "dictionary",
                        ""
                    ],
                    "text": "bachmcp.server claude",
                    "id": "obj-130",
                    "patching_rect": [
                        760.0,
                        580.0,
                        163.0,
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
                    "text": "r to.server",
                    "id": "obj-131",
                    "patching_rect": [
                        890.0,
                        540.0,
                        91.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "start it",
                    "linecount": 1,
                    "id": "obj-132",
                    "patching_rect": [
                        795.0,
                        508.0,
                        90.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The playground is the server's @playground attribute. Empty means the package's playground/. Give a folder (it is created, with everything inside, if it does not exist) in the box, or send it:",
                    "linecount": 4,
                    "id": "obj-133",
                    "patching_rect": [
                        760.0,
                        610.0,
                        340.0,
                        66.0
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
                    "text": "playground ~/my-playground",
                    "id": "obj-134",
                    "patching_rect": [
                        1120.0,
                        520.0,
                        194.0,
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
                    "text": "playground",
                    "id": "obj-135",
                    "patching_rect": [
                        1120.0,
                        560.0,
                        82.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "(edit the path before clicking; the second form, alone, asks which one is in use). The same server in a box: bachmcp.server local @playground ~/my-playground",
                    "linecount": 3,
                    "id": "obj-136",
                    "patching_rect": [
                        1120.0,
                        590.0,
                        360.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Every instance (generator, transformer, selector, score, soundrender~...) asks the server where the playground is when it loads and keeps its files there, so changing the playground changes where ALL instances read and write. Use one playground per project and the folder becomes your project's memory.",
                    "linecount": 3,
                    "id": "obj-137",
                    "patching_rect": [
                        760.0,
                        745.0,
                        700.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The first time a folder is used, the server writes the skills, docs and profiles into context/ (reported as playground created at <path> in the Max console). An old layout (skills/ at the top level) is moved into context/ once.",
                    "linecount": 3,
                    "id": "obj-138",
                    "patching_rect": [
                        760.0,
                        845.0,
                        700.0,
                        51.0
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-130",
                        0
                    ],
                    "source": [
                        "obj-129",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-130",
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
                        "obj-130",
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
                        "obj-130",
                        0
                    ],
                    "source": [
                        "obj-135",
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