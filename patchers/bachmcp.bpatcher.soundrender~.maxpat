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
            431.0,
            156.0,
            1000.0,
            780.0
        ],
        "openinpresentation": 1,
        "boxes": [
            {
                "box": {
                    "id": "obj-12",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "signal"
                    ],
                    "patching_rect": [
                        398.0,
                        630.0,
                        50.0,
                        22.0
                    ],
                    "text": "sig~ 0."
                }
            },
            {
                "box": {
                    "comment": "",
                    "id": "obj-11",
                    "index": 2,
                    "maxclass": "outlet",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        588.0,
                        791.0,
                        30.0,
                        30.0
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [
                        "",
                        ""
                    ],
                    "patching_rect": [
                        336.0,
                        594.0,
                        81.0,
                        22.0
                    ],
                    "text": "routepass set"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 2,
                    "outlettype": [
                        "multichannelsignal",
                        "signal"
                    ],
                    "patching_rect": [
                        336.0,
                        673.0,
                        113.0,
                        22.0
                    ],
                    "text": "mcs.groove~ idk #2"
                }
            },
            {
                "box": {
                    "comment": "",
                    "id": "obj-5",
                    "index": 1,
                    "maxclass": "inlet",
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        234.0,
                        21.0,
                        30.0,
                        30.0
                    ],
                    "varname": "in"
                }
            },
            {
                "box": {
                    "comment": "",
                    "id": "obj-4",
                    "index": 1,
                    "maxclass": "outlet",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        490.1666666666667,
                        795.0,
                        30.0,
                        30.0
                    ]
                }
            },
            {
                "box": {
                    "embed": 0,
                    "filename": "bachmcp.gui.params.v8ui.js",
                    "id": "obj-1",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [
                        "",
                        "",
                        "",
                        ""
                    ],
                    "parameter_enable": 0,
                    "patching_rect": [
                        393.5,
                        226.0,
                        309.0,
                        337.0
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        0.0,
                        0.0,
                        219.0,
                        22.0
                    ],
                    "textfile": {
                        "filename": "bachmcp.gui.params.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    },
                    "varname": "panel"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        757.0,
                        77.0,
                        136.0,
                        22.0
                    ],
                    "saved_object_attributes": {
                        "filename": "bachmcp.gui.resize.js",
                        "parameter_enable": 0
                    },
                    "text": "js bachmcp.gui.resize.js"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [
                        "",
                        ""
                    ],
                    "patching_rect": [
                        757.0,
                        110.0,
                        111.0,
                        22.0
                    ],
                    "text": "route patching_rect"
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        757.0,
                        143.0,
                        155.0,
                        22.0
                    ],
                    "text": "presentation_rect 0 0 $3 $4"
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [
                        "",
                        ""
                    ],
                    "patching_rect": [
                        40.0,
                        21.0,
                        2208.0,
                        22.0
                    ],
                    "text": "patcherargs instancename 2 @auto_dump 0 @skills global @profile minimal-sound-designer @database mydatabase @target none @source none @use_only @use_only_recursive 1 @use @database_mix -1 -1 @freesound 0 @freesound_candidates 10 @candidates 6 @database_levels all @allow_vst 1 @listen 0 @plans 1 @freesound_write_with_preview 1 @rubber_band_model r2 @placed_time_limit 600"
                }
            },
            {
                "box": {
                    "id": "obj-23",
                    "linecount": 13,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        40.0,
                        120.0,
                        216.0,
                        181.0
                    ],
                    "text": "the renderer's defaults (patcherargs, every attribute of bachmcp.soundrender~ listed). bachmcp.bpatcher.instance.js makes [bachmcp.soundrender~ #1 #2 @...] by script, with the typed attributes in place of the defaults, named 'instance', and wires it as it was: in -> it, panel outlet 1 -> it, its outlet 2 -> panel (panel outlet 2 -> play is a plain cord). Typed attributes live in this bpatcher's args as plain words (r1 2 listen 1 plans 3), saved with the patch; edit them there."
                }
            },
            {
                "box": {
                    "filename": "bachmcp.bpatcher.instance.js",
                    "id": "obj-30",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        234.0,
                        70.0,
                        528.0,
                        22.0
                    ],
                    "saved_object_attributes": {
                        "embed": 0,
                        "parameter_enable": 0
                    },
                    "text": "v8 bachmcp.bpatcher.instance.js bachmcp.soundrender~ in:0>self:0 panel:0>self:0 self:1>panel:0",
                    "textfile": {
                        "filename": "bachmcp.bpatcher.instance.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "id": "obj-24",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "bang"
                    ],
                    "patching_rect": [
                        234.0,
                        40.0,
                        58.0,
                        22.0
                    ],
                    "text": "loadbang"
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "patching_rect": [
                        398.0,
                        606.0,
                        40.0,
                        22.0
                    ],
                    "text": "t l l",
                    "outlettype": [
                        "",
                        ""
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-14",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "patching_rect": [
                        470.0,
                        630.0,
                        40.0,
                        22.0
                    ],
                    "text": "sel 1",
                    "outlettype": [
                        "bang",
                        ""
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-15",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "patching_rect": [
                        470.0,
                        654.0,
                        60.0,
                        22.0
                    ],
                    "text": "startloop",
                    "outlettype": [
                        ""
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-10",
                        0
                    ],
                    "source": [
                        "obj-1",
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
                        "obj-10",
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
                        "obj-12",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-30",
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
                        "obj-30",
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
                        "obj-1",
                        0
                    ],
                    "midpoints": [
                        766.5,
                        213.0,
                        403.0,
                        213.0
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
                        "obj-11",
                        0
                    ],
                    "source": [
                        "obj-9",
                        1
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-4",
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
                        "obj-13",
                        0
                    ],
                    "source": [
                        "obj-10",
                        1
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-12",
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
                        "obj-14",
                        0
                    ],
                    "source": [
                        "obj-13",
                        1
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-15",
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
                        "obj-9",
                        0
                    ],
                    "source": [
                        "obj-15",
                        0
                    ]
                }
            }
        ]
    }
}