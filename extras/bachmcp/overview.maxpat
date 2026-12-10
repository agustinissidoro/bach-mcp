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
            60.0,
            80.0,
            960.0,
            720.0
        ],
        "openinpresentation": 1,
        "boxes": [
            {
                "box": {
                    "id": "obj-22",
                    "maxclass": "panel",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "bgcolor": [
                        0.7,
                        0.7,
                        0.74,
                        1.0
                    ],
                    "border": 0,
                    "mode": 0,
                    "patching_rect": [
                        700,
                        20,
                        200,
                        60
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        0.0,
                        0.0,
                        960.0,
                        140.0
                    ],
                    "background": 1
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "fontsize": 24.0,
                    "id": "obj-1",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        20,
                        14,
                        400,
                        33
                    ],
                    "text": "bachmcp overview"
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "linecount": 3,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        20,
                        52,
                        700,
                        48
                    ],
                    "text": "Everything in the package, listed from the folders themselves each time this patch loads. Type in the search field to filter as you type; two pages (Tutorials, Objects) and chips narrow the lists; click a tutorial or an object to open it, \"ref\" for its reference page. This window is the presentation view: no toolbars, fixed size."
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        20,
                        104,
                        700,
                        33
                    ],
                    "text": "To add or change a tutorial just save a .maxpat in extras/<folder>/ (the number before the dash orders it). Its description is the comment that starts with \"overview:\", or else the comment nearest its top left."
                }
            },
            {
                "box": {
                    "embed": 0,
                    "filename": "bachmcp.overview.v8ui.js",
                    "id": "obj-4",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "parameter_enable": 0,
                    "patching_rect": [
                        20,
                        330,
                        960,
                        580
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        0.0,
                        140.0,
                        960.0,
                        580.0
                    ],
                    "textfile": {
                        "filename": "bachmcp.overview.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "bang"
                    ],
                    "patching_rect": [
                        20,
                        160,
                        58.0,
                        22.0
                    ],
                    "text": "loadbang"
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
                        20,
                        190,
                        54.0,
                        22.0
                    ],
                    "text": "deferlow"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 4,
                    "outlettype": [
                        "",
                        "",
                        "",
                        ""
                    ],
                    "patching_rect": [
                        20,
                        990,
                        240,
                        22.0
                    ],
                    "text": "route load refer clear"
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        20,
                        1030,
                        80.0,
                        22.0
                    ],
                    "text": "prepend load"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        110,
                        1030,
                        90.0,
                        22.0
                    ],
                    "text": "prepend refer"
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        20,
                        1070,
                        60.0,
                        22.0
                    ],
                    "text": "pcontrol"
                }
            },
            {
                "box": {
                    "id": "obj-12",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        90,
                        190,
                        40.0,
                        22.0
                    ],
                    "text": "scan"
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "textedit",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [
                        "",
                        "int",
                        "",
                        ""
                    ],
                    "patching_rect": [
                        300,
                        190,
                        300,
                        26.0
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        70.0,
                        106.0,
                        876.0,
                        26.0
                    ],
                    "keymode": 1,
                    "lines": 1,
                    "wordwrap": 0,
                    "border": 0.0,
                    "rounded": 8.0,
                    "fontsize": 14.0,
                    "fontname": "Arial",
                    "bgcolor": [
                        0.97,
                        0.97,
                        0.98,
                        1.0
                    ],
                    "textcolor": [
                        0.08,
                        0.08,
                        0.1,
                        1.0
                    ],
                    "bordercolor": [
                        0,
                        0,
                        0,
                        0
                    ],
                    "parameter_enable": 0,
                    "autoscroll": 0,
                    "tabmode": 0
                }
            },
            {
                "box": {
                    "id": "obj-14",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [
                        "bang",
                        "bang"
                    ],
                    "patching_rect": [
                        300,
                        235,
                        40,
                        22.0
                    ],
                    "text": "t b b"
                }
            },
            {
                "box": {
                    "id": "obj-15",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        350,
                        270,
                        44,
                        22.0
                    ],
                    "text": "filter"
                }
            },
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        300,
                        270,
                        54,
                        22.0
                    ],
                    "text": "deferlow"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        300,
                        320,
                        100,
                        22.0
                    ],
                    "text": "prepend filter"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        250,
                        1030,
                        40,
                        22.0
                    ],
                    "text": "clear"
                }
            },
            {
                "box": {
                    "id": "obj-19",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [
                        "",
                        ""
                    ],
                    "patching_rect": [
                        600,
                        1030,
                        80,
                        22.0
                    ],
                    "text": "thispatcher"
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "patching_rect": [
                        600,
                        990,
                        420,
                        22.0
                    ],
                    "text": "window flags nogrow, window flags nozoom, window flags nominimize, window exec"
                }
            },
            {
                "box": {
                    "id": "obj-21",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "bang"
                    ],
                    "patching_rect": [
                        600,
                        950,
                        58,
                        22.0
                    ],
                    "text": "loadbang"
                }
            },
            {
                "box": {
                    "id": "obj-23",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontface": 1,
                    "fontsize": 34.0,
                    "textcolor": [
                        0.08,
                        0.08,
                        0.1,
                        1.0
                    ],
                    "text": "bachmcp",
                    "patching_rect": [
                        700,
                        100,
                        300,
                        44
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        10.0,
                        4.0,
                        500.0,
                        46.0
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-24",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 12.0,
                    "textcolor": [
                        0.25,
                        0.25,
                        0.3,
                        1.0
                    ],
                    "linecount": 4,
                    "text": "bachmcp brings large language models into Max as partners in computer-assisted composition. Through an MCP scaffolding, a model can see what is in your patch and act on it: writing, transforming and analysing symbolic music in bach, designing and shaping sound in DSP, and composing with audio in buffers, drawing on sound databases and references. Local models and Claude work the same way, so you steer the result with a prompt, algorithms you can read and edit, and parameters you can play with.",
                    "patching_rect": [
                        700,
                        160,
                        400,
                        60
                    ],
                    "presentation": 1,
                    "presentation_linecount": 4,
                    "presentation_rect": [
                        10.0,
                        50.0,
                        940.0,
                        56.0
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-25",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "fontsize": 13.0,
                    "textcolor": [
                        0.25,
                        0.25,
                        0.3,
                        1.0
                    ],
                    "text": "Search",
                    "patching_rect": [
                        700,
                        240,
                        60,
                        22
                    ],
                    "presentation": 1,
                    "presentation_rect": [
                        10.0,
                        108.0,
                        56.0,
                        22.0
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-4",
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
                        "obj-7",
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
                        0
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
                        "obj-9",
                        0
                    ],
                    "source": [
                        "obj-7",
                        1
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
                        "obj-8",
                        0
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
                        "obj-15",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-17",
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
                        "obj-4",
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
                        "obj-18",
                        0
                    ],
                    "source": [
                        "obj-7",
                        2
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
                        "obj-18",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-20",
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
                        "obj-19",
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
                        "obj-16",
                        0
                    ],
                    "source": [
                        "obj-13",
                        3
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
                        "obj-16",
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
                        "obj-14",
                        0
                    ]
                }
            }
        ],
        "autosave": 0,
        "toolbarvisible": 0,
        "statusbarvisible": 0,
        "enablehscroll": 0,
        "enablevscroll": 0,
        "devicewidth": 0.0,
        "default_fontname": "Arial",
        "title": "bachmcp overview",
        "boxanimatetime": 200
    }
}