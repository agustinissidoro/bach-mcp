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
                    "text": "js helpstarter bachmcp.algorithm~"
                }
            },
            {
                "box": {
                    "border": 0,
                    "filename": "helpname.js",
                    "id": "obj-2",
                    "ignoreclick": 1,
                    "jsarguments": [
                        "bachmcp.algorithm~"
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
                            760.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.algorithm~"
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
                                    "text": "An instance of type synth or fx: the model answers a prompt by writing GenExpr, saved as <playground>/gen/<name>.gendsp and loaded in the gen~ inside; its parameters (gen/<name>.json) become knobs in a bachmcp.gui.params. Needs a bachmcp.server running.",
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
                                        140.0,
                                        1040.0,
                                        36.0
                                    ],
                                    "text": "Type a prompt. The first argument is the name, the second the type: synth or fx. When the patch opens it loads the file of its name, if there is one. Turn the audio on.",
                                    "linecount": 2,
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
                                        175.0,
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
                                    "numinlets": 2,
                                    "numoutlets": 4,
                                    "patching_rect": [
                                        30.0,
                                        270.0,
                                        283.0,
                                        23.0
                                    ],
                                    "text": "bachmcp.algorithm~ help_synth synth",
                                    "outlettype": [
                                        "signal",
                                        "signal",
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
                                    "numoutlets": 1,
                                    "outlettype": [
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
                                        380.0,
                                        270.0,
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
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "patching_rect": [
                                        30.0,
                                        320.0,
                                        56.8,
                                        23.0
                                    ],
                                    "text": "*~ 0.3",
                                    "outlettype": [
                                        "signal"
                                    ],
                                    "id": "obj-7"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "patching_rect": [
                                        110.0,
                                        320.0,
                                        56.8,
                                        23.0
                                    ],
                                    "text": "*~ 0.3",
                                    "outlettype": [
                                        "signal"
                                    ],
                                    "id": "obj-8"
                                }
                            },
                            {
                                "box": {
                                    "maxclass": "ezdac~",
                                    "numinlets": 2,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        30.0,
                                        360.0,
                                        45.0,
                                        45.0
                                    ],
                                    "id": "obj-9"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [
                                        220.0,
                                        330.0,
                                        111.4,
                                        23.0
                                    ],
                                    "text": "print dumpout",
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
                                        380.0,
                                        670.0,
                                        600.0,
                                        51.0
                                    ],
                                    "text": "Inlets: messages and, for an fx, the audio to process (right inlet). Outlets: audio, audio, the panel (to bachmcp.gui.params and back), dumpout (name, type, the gen~ code's messages).",
                                    "linecount": 3,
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
                                        30.0,
                                        430.0,
                                        330.0,
                                        36.0
                                    ],
                                    "text": "A synth makes sound from nothing; an fx processes what comes into the right inlet.",
                                    "linecount": 2,
                                    "id": "obj-12"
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
                                        2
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
                                        "obj-8",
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
                                        "obj-9",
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
                                        "obj-9",
                                        1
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
                                        "obj-10",
                                        0
                                    ],
                                    "source": [
                                        "obj-5",
                                        3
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
                                        "bachmcp.algorithm~"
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
                                    "text": "[bachmcp.algorithm~ name synth @skills none @profile minimal-electronic-composer]",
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
                                        127.0,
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
                                        127.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "\"global\" (default): the skills the bachmcp.server chose. Otherwise names of skill files in playground/skills/ (no .md). Applied at the next prompt.",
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
                                        169.0,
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
                                        169.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "minimal-electronic-composer by default: a file in playground/skills/profiles/ (no .json); \"global\" uses the server's. Applied at the next prompt.",
                                    "linecount": 2,
                                    "id": "obj-6"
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
                            484.0
                        ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "ignoreclick": 1,
                                    "jsarguments": [
                                        "bachmcp.algorithm~"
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
                                    "text": "At the left inlet:",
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
                                        127.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "prompt <text>",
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
                                        127.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "Sends the text to this instance's conversation, after its skills and profile. The model, local or Claude (whichever bachmcp.server runs), answers by writing for this instance, and what it writes loads by itself.",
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
                                        169.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "open",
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
                                        169.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Opens the gen~ code.",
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
                                        196.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "name <name>",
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
                                        196.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Gives the instance a new name: the server and the model know it by this one from now on. One word.",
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
                                        223.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "get_name",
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
                                        223.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Sends name <name> out of the dumpout outlet.",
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
                                        250.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "get_type",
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
                                        250.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Sends type <type> out of the dumpout outlet.",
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
                                        277.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "set_as_active_instance",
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
                                        277.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Makes this the active instance: the one a Claude written to directly (Claude Desktop or Claude Code) works for.",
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
                                        304.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "remove",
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
                                        304.0,
                                        799.0,
                                        36.0
                                    ],
                                    "text": "The server forgets everything it holds for this instance: its answer (stopped), its prompts waiting, its conversation and its own skills. Files stay: prompts/<name>.jsonl is read again if it is prompted later.",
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
                                        346.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "param <name> <value>",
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
                                        346.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Sets a parameter of the gen~ code, e.g. param feedback 0.4. The panel sends these.",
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
                                        373.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "mute <on>",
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
                                        373.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "1: silence at both outlets. 0: sound.",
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
                                        400.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "bypass <on>",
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
                                        400.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "1: the input goes straight out, around the gen~ code. 0: through it.",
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
                                        427.0,
                                        225.0,
                                        21.0
                                    ],
                                    "text": "gen <path>",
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
                                        427.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "Loads a .gendsp file in the gen~ inside. What the model's send_gen does, by name.",
                                    "id": "obj-24"
                                }
                            }
                        ],
                        "lines": []
                    },
                    "varname": "messages_tab"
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
                                        "bachmcp.algorithm~"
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
                                        21.0
                                    ],
                                    "text": "bachmcp.algorithm (the symbolic one), bachmcp.gui.params, bachmcp.prompt, bachmcp.server",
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
                                        158.0,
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
                                        158.0,
                                        799.0,
                                        21.0
                                    ],
                                    "text": "audio processing; prompting; structure of a playground",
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
                    "id": "obj-7",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 0,
                    "patching_rect": [
                        570.0,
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
