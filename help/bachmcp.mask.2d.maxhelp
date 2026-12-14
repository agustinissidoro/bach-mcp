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
        "rect": [ 100.0, 100.0, 1069.0, 853.0 ],
        "showrootpatcherontab": 0,
        "boxes": [
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 10.0, 300.0, 200.0, 22.0 ],
                    "saved_object_attributes": {
                        "filename": "helpstarter",
                        "parameter_enable": 0
                    },
                    "text": "js helpstarter bachmcp.mask.2d"
                }
            },
            {
                "box": {
                    "border": 0,
                    "filename": "helpname.js",
                    "id": "obj-2",
                    "ignoreclick": 1,
                    "jsarguments": [ "bachmcp.mask.2d" ],
                    "maxclass": "jsui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 10.0, 10.0, 300.0, 57.6 ]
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "id": "obj-21",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 91.80000000000001, 1241.0, 150.0, 20.0 ]
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "linecount": 2,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 100.0, 1040.0, 36.0 ],
                                    "text": "Masks over time and up an axis: each a field of weights 0..1, painted with the mouse, one lane each. A recipe reads one by its name (ac.mask(\"melody\")) to place what it makes: pitches, positions in space, frequencies. Paint below: drag adds, option-drag takes away, shift-drag blurs."
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"melody\",\"rows\":61,\"y_axis\":{\"name\":\"pitch\",\"unit\":\"mc\",\"low\":3600,\"high\":9600,\"log\":false,\"rows\":61},\"cells\":[0,36661],\"range\":null,\"log\":false,\"about\":\"\"}]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-3",
                                    "jsarguments": [ "melody" ],
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 25.0, 178.0, 600.0, 160.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 25.0, 358.0, 189.60000000000002, 23.0 ],
                                    "text": "prepend call buffer_mask"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-5",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 25.0, 393.0, 86.0, 23.0 ],
                                    "text": "print mask"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-6",
                                    "linecount": 5,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 655.0, 178.0, 340.0, 79.0 ],
                                    "text": "The arguments are masks (here one, melody, on the pitch axis). After every change (a stroke let go, a message) the box sends dictionary <name>, nothing else: one Max dictionary, a dictionary inside it for each mask."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-7",
                                    "linecount": 2,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 225.0, 358.0, 810.0, 36.0 ],
                                    "text": "In a patch: [prepend call buffer_mask] → [bachmcp.python] running max_runner.py, the buffer instance's runner: these become the instance's masks (those not in the dictionary go). Here it only prints."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-8",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 25.0, 147.0, 37.6, 23.0 ],
                                    "text": "bang"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-9",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 85.0, 438.0, 600.0, 21.0 ],
                                    "text": "sends every mask again (after the runner starts: it does not save masks)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-10",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 5.0, 478.0, 1040.0, 21.0 ],
                                    "text": "Several masks in one box"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-11",
                                    "linecount": 2,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 5.0, 502.0, 892.0, 36.0 ],
                                    "text": "mask <name> [<axis>] makes a mask, a lane (pitch unless an axis follows the name). <name> <verb> tells that mask only; <verb> alone tells every mask."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-12",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 25.0, 548.0, 237.4, 23.0 ],
                                    "text": "mask melody, mask space azimuth"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-13",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 25.0, 578.0, 111.60000000000001, 23.0 ],
                                    "text": "space gradient"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-14",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 145.0, 578.0, 96.80000000000001, 23.0 ],
                                    "text": "melody clear"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-15",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 255.0, 578.0, 45.0, 23.0 ],
                                    "text": "clear"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-16",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 315.0, 578.0, 96.80000000000001, 23.0 ],
                                    "text": "space remove"
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-17",
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 25.0, 613.0, 600.0, 220.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-18",
                                    "maxclass": "dict.view",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 25.0, 850.0, 320.0, 169.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-19",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 655.0, 813.0, 380.0, 21.0 ],
                                    "text": "[dict.view]: what the box sends, one dictionary of masks."
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-12", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-13", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-14", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-15", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-16", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-18", 0 ],
                                    "source": [ "obj-17", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-4", 0 ],
                                    "source": [ "obj-3", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-5", 0 ],
                                    "source": [ "obj-4", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-3", 0 ],
                                    "source": [ "obj-8", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 10.0, 205.0, 87.5, 22.0 ],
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "linecount": 2,
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 100.0, 1040.0, 36.0 ],
                                    "text": "The mouse does the painting; keys held with it change what it does. The brush is a disc: a stretch of time and of the axis. A stroke builds up as it passes again, like an airbrush: with strength 0.10 the weight comes in layers."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-3",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 140.0, 225.0, 21.0 ],
                                    "text": "drag"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 140.0, 799.0, 21.0 ],
                                    "text": "add: the weight rises toward 1 where the brush passes."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-5",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 167.0, 225.0, 21.0 ],
                                    "text": "option-drag"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-6",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 167.0, 799.0, 21.0 ],
                                    "text": "subtract: it falls toward 0."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-7",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 194.0, 225.0, 21.0 ],
                                    "text": "shift-drag"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-8",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 194.0, 799.0, 21.0 ],
                                    "text": "blur: each cell moves toward its neighbours, in time and up the axis."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-9",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 221.0, 225.0, 21.0 ],
                                    "text": "wheel"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-10",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 221.0, 799.0, 21.0 ],
                                    "text": "the brush's size (the circle where the pointer is)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-11",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 248.0, 225.0, 21.0 ],
                                    "text": "shift-wheel"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-12",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 248.0, 799.0, 21.0 ],
                                    "text": "the brush's edge: up sharpens (hard), down softens (a long fall). The inner circle is its full part."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-13",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 275.0, 225.0, 21.0 ],
                                    "text": "cmd-wheel"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-14",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 275.0, 799.0, 21.0 ],
                                    "text": "the brush's strength."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-15",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 302.0, 225.0, 21.0 ],
                                    "text": "[  ]   {  }"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-16",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 302.0, 799.0, 21.0 ],
                                    "text": "with [key] connected: smaller / bigger, softer / sharper, while the pointer is over the box."
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"keys_demo\",\"rows\":61,\"y_axis\":{\"name\":\"pitch\",\"unit\":\"mc\",\"low\":3600,\"high\":9600,\"log\":false,\"rows\":61},\"cells\":[0,36661],\"range\":null,\"log\":false,\"about\":\"\"}]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-17",
                                    "jsarguments": [ "keys_demo" ],
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 30.0, 349.0, 600.0, 180.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-18",
                                    "maxclass": "newobj",
                                    "numinlets": 0,
                                    "numoutlets": 4,
                                    "outlettype": [ "int", "int", "int", "int" ],
                                    "patching_rect": [ 30.0, 549.0, 34.2, 23.0 ],
                                    "text": "key"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-19",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 584.0, 112.0, 23.0 ],
                                    "text": "prepend keypress"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-20",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 200.0, 549.0, 600.0, 21.0 ],
                                    "text": "[key] → [prepend keypress] → the mask: keys work only while the pointer is over it."
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-19", 0 ],
                                    "source": [ "obj-18", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-17", 0 ],
                                    "source": [ "obj-19", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 137.5, 205.0, 155.0, 22.0 ],
                    "text": "p mouse and keys",
                    "varname": "mouse_and_keys_tab"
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 99.0, 1040.0, 21.0 ],
                                    "text": "What a mask means, and painting by numbers. <verb> tells every mask; <name> <verb> tells one (level clear). Each change sends the dictionary."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-3",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 130.0, 225.0, 21.0 ],
                                    "text": "y_axis <preset>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 130.0, 799.0, 21.0 ],
                                    "text": "pitch (C2..C8, a row a semitone), azimuth, elevation, frequency (log), distance, amount, vowel (A E I O U); the rows resampled."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-5",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 157.0, 262.0, 21.0 ],
                                    "text": "y_axis <name> <unit> <low> <high> [log]"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-6",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 157.0, 799.0, 21.0 ],
                                    "text": "your own (units mc, deg, hz, db, m, ms, none); the rows kept. Labels, stops and rows: the y_axis tab."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-7",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 184.0, 225.0, 21.0 ],
                                    "text": "target <word> | none"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-8",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 184.0, 799.0, 21.0 ],
                                    "text": "what it is bound to (a parameter of the recipe, e.g. pitch, azimuth); none: free, the model decides."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-9",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 211.0, 225.0, 21.0 ],
                                    "text": "follow <0..1>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-10",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 211.0, 799.0, 21.0 ],
                                    "text": "how closely the recipe must follow it (1: exactly; less: a guide)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-11",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 238.0, 225.0, 21.0 ],
                                    "text": "about <words...>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-12",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 238.0, 799.0, 21.0 ],
                                    "text": "what it is for, in words, for the model."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-13",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 265.0, 225.0, 21.0 ],
                                    "text": "clear   fill <0..1>   invert"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-14",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 265.0, 799.0, 21.0 ],
                                    "text": "a whole mask at once."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-15",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 292.0, 297.0, 21.0 ],
                                    "text": "gradient [<from> <to> [<start_ms> <end_ms>]]"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-16",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 292.0, 799.0, 21.0 ],
                                    "text": "a ramp along time over that part, every row; the rest kept."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-17",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 319.0, 225.0, 21.0 ],
                                    "text": "noise <amount> [<seed>]"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-18",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 319.0, 799.0, 21.0 ],
                                    "text": "every cell moved by chance (the same seed, the same noise)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-19",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 346.0, 225.0, 21.0 ],
                                    "text": "feather <cells>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-20",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 346.0, 799.0, 21.0 ],
                                    "text": "softened, along time and up the axis."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-21",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 373.0, 225.0, 21.0 ],
                                    "text": "playhead <ms>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-22",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 373.0, 799.0, 21.0 ],
                                    "text": "a line where the music is (-1 hides it)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-23",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 400.0, 225.0, 21.0 ],
                                    "text": "mask <name> [<axis>] ..."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-24",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 400.0, 799.0, 21.0 ],
                                    "text": "a new mask for each name; a name cannot be a message of the box (clear, y_axis, length ...)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-25",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 427.0, 225.0, 21.0 ],
                                    "text": "remove   <name> name <new>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-26",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 427.0, 799.0, 21.0 ],
                                    "text": "<name> remove: that mask goes, remove alone every mask; renames one."
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"level\",\"rows\":61,\"y_axis\":{\"name\":\"pitch\",\"unit\":\"mc\",\"low\":3600,\"high\":9600,\"log\":false,\"rows\":61},\"cells\":[0,36661],\"range\":null,\"log\":false,\"about\":\"\"}]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-27",
                                    "jsarguments": [ "level" ],
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 30.0, 604.0, 600.0, 180.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-28",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 464.0, 133.4, 23.0 ],
                                    "text": "y_axis frequency"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-29",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 218.0, 464.0, 103.8, 23.0 ],
                                    "text": "y_axis pitch"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-30",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 452.0, 464.0, 185.60000000000002, 23.0 ],
                                    "text": "target pitch, follow 0.8"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-31",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 492.0, 156.0, 23.0 ],
                                    "text": "gradient 0 1 0 15000"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-32",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 218.0, 492.0, 185.60000000000002, 23.0 ],
                                    "text": "gradient 1 0 15000 30000"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-33",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 452.0, 492.0, 96.80000000000001, 23.0 ],
                                    "text": "noise 0.15 3"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-34",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 520.0, 74.60000000000001, 23.0 ],
                                    "text": "feather 3"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-35",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 218.0, 520.0, 52.400000000000006, 23.0 ],
                                    "text": "invert"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-36",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 452.0, 520.0, 45.0, 23.0 ],
                                    "text": "clear"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-37",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 548.0, 111.60000000000001, 23.0 ],
                                    "text": "playhead 12000"
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-28", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-29", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-30", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-31", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-32", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-33", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-34", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-35", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-36", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "source": [ "obj-37", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 332.5, 205.0, 110.0, 22.0 ],
                    "text": "p messages",
                    "varname": "messages_tab"
                }
            },
            {
                "box": {
                    "id": "obj-9",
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
                        "rect": [ 100.0, 126.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 99.0, 1117.0, 21.0 ],
                                    "text": "The y_axis says what the rows of a mask mean, from the bottom up. <name> y_axis ... sets one mask's; y_axis ... alone sets every mask's. A recipe reads it with the mask (ac.mask(\"<name>\"))."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-3",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 150.0, 300.0, 21.0 ],
                                    "text": "y_axis <preset>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 150.0, 733.0, 21.0 ],
                                    "text": "pitch, azimuth, elevation, frequency (log), distance, amount, vowel. Also after a name when it is made: mask voice vowel."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-5",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 177.0, 300.0, 21.0 ],
                                    "text": "y_axis <name> <unit> <low> <high> [log]"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-6",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 177.0, 733.0, 21.0 ],
                                    "text": "a straight range, low at the bottom. log: equal ratios up the lane instead of equal steps (frequencies)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-7",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 204.0, 300.0, 21.0 ],
                                    "text": "y_axis <name> labels <label> ..."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-8",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 204.0, 733.0, 21.0 ],
                                    "text": "categories, equally far apart: labels A E I O U. A recipe asks by label (at(ms, \"O\"), lane(\"O\")); draw() answers labels."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-9",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 231.0, 300.0, 21.0 ],
                                    "text": "y_axis <name> stops <value> ..."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-10",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 231.0, 733.0, 21.0 ],
                                    "text": "values at places up the lane, straight lines between; the values rise. A stop may carry a label: e=500."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-11",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 258.0, 300.0, 21.0 ],
                                    "text": "    ... at <position> ..."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-12",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 258.0, 733.0, 21.0 ],
                                    "text": "where each stop sits, 0 (bottom) .. 1 (top), the first 0 and the last 1. Without it, equally spaced."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-13",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 285.0, 300.0, 21.0 ],
                                    "text": "    ... unit <unit>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-14",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 285.0, 733.0, 21.0 ],
                                    "text": "the stops' unit (mc, deg, hz, db, m, ms, none)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-15",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 312.0, 300.0, 21.0 ],
                                    "text": "    ... rows <n>"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-16",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 317.0, 312.0, 733.0, 21.0 ],
                                    "text": "rows between two neighbouring labels or stops (12): more rows, finer painting between them."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-17",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 343.0, 1040.0, 21.0 ],
                                    "text": "Changing the y_axis keeps the painting where it is on the lane and resamples it to the new rows: what it means changes, not where it is."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-18",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 383.0, 103.8, 23.0 ],
                                    "text": "y_axis vowel"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-19",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 383.0, 550.0, 21.0 ],
                                    "text": "the preset: A E I O U, equally far apart."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-20",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 413.0, 281.4, 23.0 ],
                                    "text": "y_axis vowel labels A E I O U rows 4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-21",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 413.0, 550.0, 21.0 ],
                                    "text": "the same labels, 4 rows between them: coarser."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-22",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 443.0, 296.2, 23.0 ],
                                    "text": "y_axis hit labels kick snare hat crash"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-23",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 443.0, 550.0, 21.0 ],
                                    "text": "any categories: drums, materials, players."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-24",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 473.0, 451.6, 23.0 ],
                                    "text": "y_axis formant stops a=300 e=500 i=2000 at 0 0.25 1 unit hz"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-25",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 473.0, 550.0, 21.0 ],
                                    "text": "labelled values, placed freely: a and e close, i far."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-26",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 503.0, 259.2, 23.0 ],
                                    "text": "y_axis speed stops 0.25 0.5 1 2 4"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-27",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 503.0, 550.0, 21.0 ],
                                    "text": "numbers equally spaced, whatever their steps: each row up doubles here."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-28",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 533.0, 163.0, 23.0 ],
                                    "text": "y_axis height m 0 10"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-29",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 533.0, 550.0, 21.0 ],
                                    "text": "your own straight range."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-30",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 563.0, 103.8, 23.0 ],
                                    "text": "y_axis pitch"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-31",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 563.0, 550.0, 21.0 ],
                                    "text": "back to pitch."
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-32",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 30.0, 597.0, 96.4, 23.0 ],
                                    "text": "noise 0.5 1"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-33",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 130.0, 597.0, 52.0, 23.0 ],
                                    "text": "clear"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-34",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 500.0, 597.0, 550.0, 21.0 ],
                                    "text": "something painted, to watch it move with the axis; or paint it."
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"voice\",\"rows\":49,\"y_axis\":{\"name\":\"vowel\",\"unit\":\"\",\"low\":0,\"high\":4,\"log\":false,\"labels\":[\"A\",\"E\",\"I\",\"O\",\"U\"],\"per\":12,\"rows\":49},\"cells\":[0,29449],\"range\":null,\"log\":false,\"about\":\"\"}]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-35",
                                    "jsarguments": [ "voice", "vowel" ],
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 30.0, 637.0, 600.0, 200.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-36",
                                    "maxclass": "dict.view",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 655.0, 637.0, 395.0, 200.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-37",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 655.0, 842.0, 395.0, 21.0 ],
                                    "text": "[dict.view]: the y_axis as it leaves, inside each mask."
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-18", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-20", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-22", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-24", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-26", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-28", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-30", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-32", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-35", 0 ],
                                    "source": [ "obj-33", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-36", 0 ],
                                    "source": [ "obj-35", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 482.5, 205.0, 90.0, 22.0 ],
                    "text": "p y_axis",
                    "varname": "y_axis_tab"
                }
            },
            {
                "box": {
                    "id": "obj-6",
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 100.0, 1040.0, 21.0 ],
                                    "text": "Attributes: the Inspector, @ in the box, these attrui, or as messages. Colors are RGBA."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-3",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 130.0, 225.0, 21.0 ],
                                    "text": "length  resolution"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 130.0, 799.0, 21.0 ],
                                    "text": "its duration (ms) and its columns (ms each): length keeps the painted times, resolution resamples."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-5",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 157.0, 225.0, 21.0 ],
                                    "text": "radius  strength  hardness"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-6",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 157.0, 799.0, 21.0 ],
                                    "text": "the brush: size (px), how much one pass gives (0.10), its edge (0 soft .. 1 hard)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-7",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 184.0, 225.0, 21.0 ],
                                    "text": "show_grid  grid_unit  grid_color"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-8",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 184.0, 799.0, 21.0 ],
                                    "text": "off by default: a line every grid_unit ms, with its time as often as there is room."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-9",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 211.0, 225.0, 21.0 ],
                                    "text": "bgcolor  frame"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-10",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 211.0, 799.0, 21.0 ],
                                    "text": "the frame around the lanes, and its width (px)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-11",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 238.0, 225.0, 21.0 ],
                                    "text": "lanecolor  color"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-12",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 238.0, 799.0, 21.0 ],
                                    "text": "empty, and fully painted (between them, the weight)."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-13",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 265.0, 225.0, 21.0 ],
                                    "text": "textcolor  show_name"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-14",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 265.0, 799.0, 21.0 ],
                                    "text": "the brush and the playhead; and whether the names show (dark or light by what is under them)."
                                }
                            },
                            {
                                "box": {
                                    "border": 0,
                                    "embed": 0,
                                    "embedstate": [
                                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"look\",\"rows\":61,\"y_axis\":{\"name\":\"pitch\",\"unit\":\"mc\",\"low\":3600,\"high\":9600,\"log\":false,\"rows\":61},\"cells\":[0,36661],\"range\":null,\"log\":false,\"about\":\"\"}]}" ],
                                        [ "bgcolor", 0, 0, 0, 1 ],
                                        [ "color", 1, 1, 1, 1 ],
                                        [ "frame", 3 ],
                                        [ "grid_color", 1, 1, 1, 0.12 ],
                                        [ "grid_unit", 1000 ],
                                        [ "hardness", 0.5 ],
                                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                                        [ "length", 30000 ],
                                        [ "radius", 24 ],
                                        [ "resolution", 50 ],
                                        [ "show_grid", 0 ],
                                        [ "show_name", 1 ],
                                        [ "strength", 0.1 ],
                                        [ "textcolor", 1, 1, 1, 0.55 ]
                                    ],
                                    "filename": "bachmcp.mask.2d.js",
                                    "id": "obj-15",
                                    "jsarguments": [ "look" ],
                                    "maxclass": "v8ui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 20.0, 479.0, 600.0, 160.0 ],
                                    "textfile": {
                                        "filename": "bachmcp.mask.2d.js",
                                        "flags": 0,
                                        "embed": 0,
                                        "autowatch": 1
                                    }
                                }
                            },
                            {
                                "box": {
                                    "attr": "length",
                                    "id": "obj-16",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 20.0, 320.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "resolution",
                                    "id": "obj-17",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 270.0, 320.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "radius",
                                    "id": "obj-18",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 520.0, 320.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "strength",
                                    "id": "obj-19",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 770.0, 320.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "hardness",
                                    "id": "obj-20",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 20.0, 348.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "show_grid",
                                    "id": "obj-21",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 270.0, 348.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "grid_unit",
                                    "id": "obj-22",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 520.0, 348.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "frame",
                                    "id": "obj-23",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 770.0, 348.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "show_name",
                                    "id": "obj-24",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 20.0, 376.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "grid_color",
                                    "id": "obj-25",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 270.0, 376.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "bgcolor",
                                    "id": "obj-26",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 520.0, 376.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "lanecolor",
                                    "id": "obj-27",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 770.0, 376.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "color",
                                    "id": "obj-28",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 20.0, 404.0, 240.0, 22.0 ]
                                }
                            },
                            {
                                "box": {
                                    "attr": "textcolor",
                                    "id": "obj-29",
                                    "maxclass": "attrui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 270.0, 404.0, 240.0, 22.0 ]
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "source": [ "obj-16", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 279.5, 345.0, 267.0, 345.0, 267.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-17", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 529.5, 345.0, 516.0, 345.0, 516.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-18", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 779.5, 345.0, 765.0, 345.0, 765.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-19", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "source": [ "obj-20", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 279.5, 372.0, 267.0, 372.0, 267.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-21", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 529.5, 372.0, 516.0, 372.0, 516.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-22", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 779.5, 372.0, 765.0, 372.0, 765.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-23", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "source": [ "obj-24", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 279.5, 399.0, 267.0, 399.0, 267.0, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-25", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 529.5, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-26", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 779.5, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-27", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "source": [ "obj-28", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-15", 0 ],
                                    "midpoints": [ 279.5, 465.0, 29.5, 465.0 ],
                                    "source": [ "obj-29", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 602.5, 205.0, 80.0, 22.0 ],
                    "text": "p look",
                    "varname": "look_tab"
                }
            },
            {
                "box": {
                    "id": "obj-7",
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [
                            {
                                "box": {
                                    "border": 0,
                                    "filename": "helpdetails.js",
                                    "id": "obj-1",
                                    "ignoreclick": 1,
                                    "jsarguments": [ "bachmcp.mask.2d" ],
                                    "maxclass": "jsui",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 10.0, 10.0, 620.0, 76.0 ]
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-2",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 100.0, 1040.0, 21.0 ],
                                    "text": "Other bachmcp objects that work with it."
                                }
                            },
                            {
                                "box": {
                                    "fontface": 1,
                                    "fontsize": 13.0,
                                    "id": "obj-3",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 10.0, 131.0, 225.0, 21.0 ],
                                    "text": "objects"
                                }
                            },
                            {
                                "box": {
                                    "fontsize": 13.0,
                                    "id": "obj-4",
                                    "maxclass": "comment",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 240.0, 131.0, 799.0, 21.0 ],
                                    "text": "bachmcp.mask.1d (the same box over time only), bachmcp.python, bachmcp.soundrender~"
                                }
                            }
                        ],
                        "lines": []
                    },
                    "patching_rect": [ 722.5, 205.0, 102.5, 22.0 ],
                    "text": "p related",
                    "varname": "related_tab"
                }
            },
            {
                "box": {
                    "id": "obj-8",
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
                        "rect": [ 0.0, 26.0, 1069.0, 827.0 ],
                        "showontab": 1,
                        "boxes": [],
                        "lines": []
                    },
                    "patching_rect": [ 865.0, 205.0, 57.5, 22.0 ],
                    "text": "p ?",
                    "varname": "q_tab"
                }
            }
        ],
        "lines": [],
        "autosave": 0
    }
}