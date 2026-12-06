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
                        200.0,
                        22.0
                    ],
                    "saved_object_attributes": {
                        "filename": "helpstarter",
                        "parameter_enable": 0
                    },
                    "text": "js helpstarter bachmcp.soundrender~"
                }
            },
            {
                "box": {
                    "border": 0,
                    "filename": "helpname.js",
                    "id": "obj-2",
                    "ignoreclick": 1,
                    "jsarguments": [
                        "bachmcp.soundrender~"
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
                    "patching_rect": [
                        10.0,
                        205.0,
                        71.5,
                        22.0
                    ],
                    "text": "p basic",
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
                            790.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.soundrender~"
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
                                        51.0
                                    ],
                                    "text": "An instance the model writes sound processing for: from the words you prompt, material from a bachmcp.database (and Freesound), and the processes it writes, it renders options into a bachmcp.pshmbuffer~ named like the instance (<name>.1, <name>.2 ...). Needs a bachmcp.server running, the Python environment and a database.",
                                    "linecount": 3,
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
                                        150.0,
                                        1040.0,
                                        21.0
                                    ],
                                    "text": "Type a prompt; the panel shows the options, the qualities and the material. Its second outlet goes to the panel, and the panel back in.",
                                    "id": "obj-3"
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
                                    "patching_rect": [
                                        30.0,
                                        185.0,
                                        330.0,
                                        80.0
                                    ],
                                    "id": "obj-4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 3,
                                    "patching_rect": [
                                        30.0,
                                        280.0,
                                        532.6,
                                        23.0
                                    ],
                                    "text": "bachmcp.soundrender~ help_render @database mydatabase @candidates 3",
                                    "outlettype": [
                                        "",
                                        "",
                                        ""
                                    ],
                                    "id": "obj-5"
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "filename": "bachmcp.gui.params.v8ui.js",
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 2,
                                    "outlettype": [
                                        "",
                                        ""
                                    ],
                                    "parameter_enable": 0,
                                    "textfile": {
                                        "filename": "bachmcp.gui.params.v8ui.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    },
                                    "patching_rect": [
                                        30.0,
                                        330.0,
                                        289.0,
                                        388.0
                                    ],
                                    "id": "obj-6"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        380.0,
                                        330.0,
                                        111.4,
                                        23.0
                                    ],
                                    "text": "print written",
                                    "id": "obj-7"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        380.0,
                                        380.0,
                                        127.0,
                                        23.0
                                    ],
                                    "text": "print panel_out",
                                    "id": "obj-8"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        380.0,
                                        430.0,
                                        111.4,
                                        23.0
                                    ],
                                    "text": "print dumpout",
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
                                        380.0,
                                        480.0,
                                        650.0,
                                        66.0
                                    ],
                                    "text": "Outlets: <name> <count> after a render writes the options (from the pshmbuffer~ inside); the panel (to bachmcp.gui.params, and back); dumpout (loading and running state of the Python runner). The panel's second outlet plays an option: connect it to what plays the buffer~s <name>.<n> (a play~, or mcs.play~ for several channels).",
                                    "linecount": 4,
                                    "id": "obj-10"
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-5",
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
                                        "obj-6",
                                        0
                                    ],
                                    "source": [
                                        "obj-5",
                                        1
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-5",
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
                                        "obj-6",
                                        1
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
                                        "obj-5",
                                        0
                                    ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [
                                        "obj-9",
                                        0
                                    ],
                                    "source": [
                                        "obj-5",
                                        2
                                    ]
                                }
                            }
                        ]
                    },
                    "varname": "basic_tab"
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        150.0,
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
                                        "bachmcp.soundrender~"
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
                                    "text": "[bachmcp.soundrender~ name @database mydb @candidates 6 @freesound 1 @database_mix 0.35 0.65]  Each is also a message, and any can be changed any time; they are the instance's settings.",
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
                                    "text": "@database",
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
                                    "text": "The database the material comes from: a name in databases/ or a path; several may be given with @freesound. Default mydatabase.",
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
                                    "text": "@source  @target",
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
                                        21.0
                                    ],
                                    "text": "The buffer~ it reads (a sound to process) and the buffer~ it writes (\"none\": the instance's own name).",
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
                                        211.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@candidates",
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
                                        211.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "How many options each run makes (default 6).",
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
                                        238.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@plans",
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
                                        238.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "How many plans a prompt pre-composes: 1 (default), one process; 2 or more, that many compositions written apart.",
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
                                        265.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@freesound",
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
                                        265.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "1: Freesound is among the sources: each material role is searched there too, at least half its candidates (database_mix sets the shares instead). Default 0.",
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
                                        307.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@freesound_candidates",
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
                                        307.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "How many sounds a whole run may bring from Freesound (default 10 here). @freesound_write_with_preview 1: files written from the previews (0, default: the originals).",
                                    "linecount": 2,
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
                                        349.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@database_mix",
                                    "fontface": 1,
                                    "id": "obj-15"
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
                                        349.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "Each database's share of the sounds a run places, in the order of the sources, Freesound last: 0.5 0.5 half and half; -1: no share (default: -1 -1).",
                                    "linecount": 2,
                                    "id": "obj-16"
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
                                        391.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@database_levels",
                                    "fontface": 1,
                                    "id": "obj-17"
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
                                        391.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "The levels of the database the material is drawn from: file, section, attack, event, layer, phase, grid; \"all\" (default) every level.",
                                    "linecount": 2,
                                    "id": "obj-18"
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
                                        433.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@use_only  @use_only_recursive",
                                    "fontface": 1,
                                    "id": "obj-19"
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
                                        433.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "Draw the material only from these files and folders (and, with recursive 1, the default, their subfolders); units by key limit every database.",
                                    "linecount": 2,
                                    "id": "obj-20"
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
                                        475.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@use",
                                    "fontface": 1,
                                    "id": "obj-21"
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
                                        475.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "These are always placed: every option places each at least once, in the role it fits best. Not a limit.",
                                    "id": "obj-22"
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
                                        502.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@allow_vst",
                                    "fontface": 1,
                                    "id": "obj-23"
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
                                        502.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "1 (default here): the user's own AU and VST3 plugins may be used and are preferred for their jobs. 0: the library only.",
                                    "linecount": 2,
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
                                        544.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@listen",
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
                                        240.0,
                                        544.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "0 (default): every plan rendered once and checked for failing, silent or clipping; 1: the full listen test as well (minutes).",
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
                                        586.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "@skills  @profile  @auto_dump",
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
                                        240.0,
                                        586.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "@skills global, @profile minimal-sound-designer by default, as in bachmcp.algorithm; @auto_dump 0: a parameter change does not render by itself.",
                                    "linecount": 2,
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
                                        628.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "negative prompt",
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
                                        240.0,
                                        628.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "A bachmcp.prompt with @negative 1 sends negative_prompt <words, words> first: what the options must not sound like.",
                                    "linecount": 2,
                                    "id": "obj-30"
                                }
                            }
                        ],
                        "lines": []
                    },
                    "varname": "attributes_tab"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        290.0,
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
                                        "bachmcp.soundrender~"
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
                                        51.0
                                    ],
                                    "text": "bachmcp.database (the material), bachmcp.pshmbuffer~ (the options), bachmcp.soundref~ (references), bachmcp.database.render~ (listen to what a query finds), bachmcp.gui.params, bachmcp.python, bachmcp.prompt, bachmcp.server, bachmcp.onnxb~",
                                    "linecount": 3,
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
                                        188.0,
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
                                        188.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "composing a buffer; creating a database; listening and finding sounds by references; processing out of max",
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
                    "id": "obj-6",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        430.0,
                        205.0,
                        41.5,
                        22.0
                    ],
                    "text": "p ?",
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
                    "varname": "q_tab"
                }
            }
        ],
        "lines": []
    }
}
