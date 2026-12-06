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
            1700.0,
            1240.0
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
                        560.0,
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
                    "id": "obj-108",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        465.0,
                        560.0,
                        760.0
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
                    "id": "obj-117",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        590.0,
                        120.0,
                        560.0,
                        1105.0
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
                    "id": "obj-143",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        1165.0,
                        120.0,
                        535.0,
                        1105.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Creating a sound database\n\nbachmcp.database analyses folders of sounds once and keeps the result in ONE SQLite file. Afterwards you (or the model, inside bachmcp.soundrender~) can ask it for sounds: by words, by a reference sound, by descriptors. The analysis runs on worker threads: Max never blocks.",
                    "linecount": 4,
                    "fontface": 1,
                    "id": "obj-101",
                    "patching_rect": [
                        14.0,
                        12.0,
                        1100.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "1) Before the first time",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-103",
                    "patching_rect": [
                        24.0,
                        128.0,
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
                    "text": "Apple Silicon only. The analysis models run through ONNX Runtime (support/) and three models, downloaded once from a terminal in the package:",
                    "linecount": 2,
                    "id": "obj-104",
                    "patching_rect": [
                        24.0,
                        158.0,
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
                    "text": "python py/main.py install\npython py/main.py download ced-base\npython py/main.py download laion-clap-freesound\npython py/main.py download penn",
                    "linecount": 4,
                    "fontface": 1,
                    "id": "obj-105",
                    "patching_rect": [
                        24.0,
                        232.0,
                        540.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "ced-base: what a sound is (AudioSet tags: Drum, Speech...). laion-clap-freesound: embeddings to find sounds by words or by another sound. penn: pitch. Without a model the analysis goes on without that descriptor and marks the sounds stale until reanalyse.",
                    "linecount": 4,
                    "id": "obj-106",
                    "patching_rect": [
                        24.0,
                        318.0,
                        540.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "bachmcp.database must sit next to bachmcp.onnxb~ in the package (they share the models).",
                    "linecount": 2,
                    "id": "obj-107",
                    "patching_rect": [
                        24.0,
                        398.0,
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
                    "text": "2) Make or open one",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-109",
                    "patching_rect": [
                        24.0,
                        473.0,
                        540.0,
                        21.0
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
                    "text": "bachmcp.database tutorial @verbose 1",
                    "id": "obj-110",
                    "patching_rect": [
                        24.0,
                        520.0,
                        260.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The argument is the database: a name (-> databases/tutorial.db in the playground-independent package folder) or a path to a .db. If it exists it is opened, otherwise build writes there. @verbose 0 (default) keeps the console silent, 1 reports changes and warnings, 2 every file.",
                    "linecount": 4,
                    "id": "obj-111",
                    "patching_rect": [
                        24.0,
                        555.0,
                        540.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "id": "obj-112",
                    "patching_rect": [
                        24.0,
                        660.0,
                        540.0,
                        270.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "print db",
                    "id": "obj-113",
                    "patching_rect": [
                        24.0,
                        945.0,
                        69.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "LEFT outlet: answers, as dictionaries (query, match, sql, info, files, analysis). RIGHT outlet: everything else (start, plan, progress, done, open, stale, warning, error...): watch it in the Max console with print.",
                    "linecount": 3,
                    "id": "obj-114",
                    "patching_rect": [
                        24.0,
                        975.0,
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
                    "text": "Edit the paths in the messages (right) before you click them.",
                    "linecount": 1,
                    "fontface": 1,
                    "bgcolor": [
                        1.0,
                        0.0,
                        0.0,
                        1.0
                    ],
                    "id": "obj-115",
                    "patching_rect": [
                        24.0,
                        1048.0,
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
                    "text": "Quote a path with spaces: build \"~/My Sounds\". Paths may be ~/..., /Users/... or Max style.",
                    "linecount": 2,
                    "id": "obj-116",
                    "patching_rect": [
                        24.0,
                        1085.0,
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
                    "text": "3) Fill it and keep it up to date",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-118",
                    "patching_rect": [
                        600.0,
                        128.0,
                        540.0,
                        21.0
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
                    "text": "build ~/sounds/drums",
                    "id": "obj-119",
                    "patching_rect": [
                        600.0,
                        160.0,
                        152.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Make a new database from a folder (add @recursive 1 to search subfolders; @path ~/drums.db to choose the file). One that already exists there is replaced.",
                    "linecount": 2,
                    "id": "obj-120",
                    "patching_rect": [
                        600.0,
                        188.0,
                        540.0,
                        36.0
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
                    "text": "add ~/sounds/more",
                    "id": "obj-121",
                    "patching_rect": [
                        600.0,
                        234.0,
                        131.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Add folders or files to the sources; only sounds not in yet are analysed.",
                    "linecount": 1,
                    "id": "obj-122",
                    "patching_rect": [
                        600.0,
                        262.0,
                        540.0,
                        21.0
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
                    "text": "update",
                    "id": "obj-123",
                    "patching_rect": [
                        600.0,
                        293.0,
                        54.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Look at every source again: new sounds are analysed, unchanged ones skipped, changed ones redone, moved ones found by content, gone ones marked missing (@prune 1 removes them).",
                    "linecount": 3,
                    "id": "obj-124",
                    "patching_rect": [
                        600.0,
                        321.0,
                        540.0,
                        51.0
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
                    "text": "remove ~/sounds/more",
                    "id": "obj-125",
                    "patching_rect": [
                        600.0,
                        382.0,
                        152.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Take sounds and folders out, with their units.",
                    "linecount": 1,
                    "id": "obj-126",
                    "patching_rect": [
                        600.0,
                        410.0,
                        540.0,
                        21.0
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
                    "text": "cancel",
                    "id": "obj-127",
                    "patching_rect": [
                        600.0,
                        441.0,
                        54.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Stop the running job; what was done stays done.",
                    "linecount": 1,
                    "id": "obj-128",
                    "patching_rect": [
                        600.0,
                        469.0,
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
                    "text": "Add @for <minutes> or @files <n> to any of them to stop by itself and finish another day (info says how much is left).",
                    "linecount": 2,
                    "id": "obj-129",
                    "patching_rect": [
                        600.0,
                        500.0,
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
                    "text": "4) What the analysis cuts",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-130",
                    "patching_rect": [
                        600.0,
                        552.0,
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
                    "text": "Every sound becomes UNITS at several levels, each with its own descriptors: file (whole), section (where the character changes), attack (from one strong attack to the next), layer (the sound taken apart by content). On request: event, phase, grid.",
                    "linecount": 4,
                    "id": "obj-131",
                    "patching_rect": [
                        600.0,
                        578.0,
                        540.0,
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
                    "text": "analysis levels file section attack layer event",
                    "id": "obj-132",
                    "patching_rect": [
                        600.0,
                        652.0,
                        341.0,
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
                    "text": "analysis",
                    "id": "obj-133",
                    "patching_rect": [
                        600.0,
                        682.0,
                        68.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "alone: shows the settings (dictionary, left outlet). With keys and values it changes them (analysis hpss 0 clap_min_ms 500).",
                    "linecount": 2,
                    "id": "obj-134",
                    "patching_rect": [
                        700.0,
                        682.0,
                        440.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Changing settings of an open database makes its sounds STALE: nothing is lost, and reanalyse redoes only the stale parts (a new CLAP redoes only the embeddings).",
                    "linecount": 3,
                    "fontface": 1,
                    "bgcolor": [
                        1.0,
                        0.0,
                        0.0,
                        1.0
                    ],
                    "id": "obj-135",
                    "patching_rect": [
                        600.0,
                        726.0,
                        540.0,
                        51.0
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
                    "text": "reanalyse",
                    "id": "obj-136",
                    "patching_rect": [
                        600.0,
                        785.0,
                        75.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "5) Save, copy, close",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-137",
                    "patching_rect": [
                        600.0,
                        819.0,
                        540.0,
                        21.0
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
                    "text": "write ~/backup/tutorial.db",
                    "id": "obj-138",
                    "patching_rect": [
                        600.0,
                        845.0,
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
                    "text": "compact",
                    "id": "obj-139",
                    "patching_rect": [
                        820.0,
                        845.0,
                        61.0,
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
                    "text": "close",
                    "id": "obj-140",
                    "patching_rect": [
                        895.0,
                        845.0,
                        47.0,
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
                    "text": "read tutorial",
                    "id": "obj-141",
                    "patching_rect": [
                        955.0,
                        845.0,
                        103.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The database saves itself as it changes: write is only for a copy. compact gives back unused disk space. read opens another database (alone: a dialog).",
                    "linecount": 2,
                    "id": "obj-142",
                    "patching_rect": [
                        600.0,
                        879.0,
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
                    "text": "6) Ask it things",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-144",
                    "patching_rect": [
                        1175.0,
                        128.0,
                        515.0,
                        21.0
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
                    "text": "info",
                    "id": "obj-145",
                    "patching_rect": [
                        1175.0,
                        160.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Everything about the database: files, units per level, stale parts, settings, to do.",
                    "linecount": 2,
                    "id": "obj-146",
                    "patching_rect": [
                        1175.0,
                        188.0,
                        515.0,
                        36.0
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
                    "text": "files",
                    "id": "obj-147",
                    "patching_rect": [
                        1175.0,
                        234.0,
                        47.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The sounds with their state and duration.",
                    "linecount": 1,
                    "id": "obj-148",
                    "patching_rect": [
                        1175.0,
                        262.0,
                        515.0,
                        21.0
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
                    "text": "query level: event where: { envelope: impulse } order: -peak_db limit: 5",
                    "id": "obj-149",
                    "patching_rect": [
                        1175.0,
                        293.0,
                        505.0,
                        40.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Units that match: level, conditions, order, limit (dictionary syntax).",
                    "linecount": 1,
                    "id": "obj-150",
                    "patching_rect": [
                        1175.0,
                        339.0,
                        515.0,
                        21.0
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
                    "text": "query near: { text: \"a bowed string\" } limit: 5",
                    "id": "obj-151",
                    "patching_rect": [
                        1175.0,
                        370.0,
                        341.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "By words: the first such query loads CLAP (a second or two).",
                    "linecount": 1,
                    "id": "obj-152",
                    "patching_rect": [
                        1175.0,
                        398.0,
                        515.0,
                        21.0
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
                    "text": "sql \"SELECT level, count(*) AS n FROM units GROUP BY level\"",
                    "id": "obj-153",
                    "patching_rect": [
                        1175.0,
                        429.0,
                        505.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "One SELECT, answered at once; quote it so commas do not end the message.",
                    "linecount": 1,
                    "id": "obj-154",
                    "patching_rect": [
                        1175.0,
                        457.0,
                        515.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "match finds sounds like another one: match embedding <numbers>, or an MFCC/array (see the refpage). Queries run beside a running job, so you can query while the database grows.",
                    "linecount": 3,
                    "id": "obj-155",
                    "patching_rect": [
                        1175.0,
                        488.0,
                        515.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "7) Momentary sounds",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-156",
                    "patching_rect": [
                        1175.0,
                        555.0,
                        515.0,
                        21.0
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
                    "text": "add_momentary buffer mybuffer",
                    "id": "obj-157",
                    "patching_rect": [
                        1175.0,
                        581.0,
                        215.0,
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
                    "text": "forget",
                    "id": "obj-158",
                    "patching_rect": [
                        1425.0,
                        581.0,
                        54.0,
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
                    "text": "keep",
                    "id": "obj-159",
                    "patching_rect": [
                        1480.0,
                        581.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Analyse a buffer~ or the shared memory of a bachmcp.shmbuffer~ / pshmbuffer~ WITHOUT writing it into the .db: it is held in memory, seen by every object with this database open, and gone when the last one closes. forget drops them; keep writes them into the database. This is how soundref~ references get analysed.",
                    "linecount": 5,
                    "id": "obj-160",
                    "patching_rect": [
                        1175.0,
                        613.0,
                        515.0,
                        81.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "8) Hear what you found: bachmcp.database.render~",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-161",
                    "patching_rect": [
                        1175.0,
                        710.0,
                        515.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [
                        "signal",
                        "signal",
                        ""
                    ],
                    "text": "bachmcp.database.render~ 2",
                    "id": "obj-162",
                    "patching_rect": [
                        1175.0,
                        736.0,
                        190.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "ezdac~",
                    "numinlets": 2,
                    "numoutlets": 0,
                    "id": "obj-163",
                    "patching_rect": [
                        1175.0,
                        886.0,
                        45.0,
                        45.0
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
                    "text": "play 1",
                    "id": "obj-164",
                    "patching_rect": [
                        1380.0,
                        736.0,
                        54.0,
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
                    "text": "stop",
                    "id": "obj-165",
                    "patching_rect": [
                        1435.0,
                        736.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "print render",
                    "id": "obj-166",
                    "patching_rect": [
                        1380.0,
                        796.0,
                        98.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Connect the left outlet (the answer of query or match) to it, then play n.",
                    "linecount": 3,
                    "id": "obj-167",
                    "patching_rect": [
                        1175.0,
                        796.0,
                        185.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "It rebuilds each candidate from its file in the background, and plays it: play 1 is the best match. Messages out: ready n, prepared, playing n id, done, error.",
                    "linecount": 3,
                    "id": "obj-168",
                    "patching_rect": [
                        1175.0,
                        991.0,
                        515.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "9) The model uses it too",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-169",
                    "patching_rect": [
                        1175.0,
                        1058.0,
                        515.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Give a bachmcp.soundrender~ (the buffer instance) @database tutorial: the model's recipes search it (@use_only restricts to folders or sounds, @database_mix sets shares between databases), and the answers carry the database path so render~ can play them.",
                    "linecount": 4,
                    "id": "obj-170",
                    "patching_rect": [
                        1175.0,
                        1084.0,
                        515.0,
                        66.0
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-112",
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
                        "obj-110",
                        1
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
                        "obj-119",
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
                        "obj-121",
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
                        "obj-123",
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
                        "obj-125",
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
                        "obj-127",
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
                        "obj-132",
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
                        "obj-133",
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
                        "obj-136",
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
                        "obj-138",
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
                        "obj-139",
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
                        "obj-140",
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
                        "obj-141",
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
                        "obj-145",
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
                        "obj-147",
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
                        "obj-149",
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
                        "obj-151",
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
                        "obj-153",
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
                        "obj-157",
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
                        "obj-158",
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
                        "obj-159",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-162",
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
                        "obj-163",
                        0
                    ],
                    "source": [
                        "obj-162",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-163",
                        1
                    ],
                    "source": [
                        "obj-162",
                        1
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-162",
                        0
                    ],
                    "source": [
                        "obj-164",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-162",
                        0
                    ],
                    "source": [
                        "obj-165",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-166",
                        0
                    ],
                    "source": [
                        "obj-162",
                        2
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