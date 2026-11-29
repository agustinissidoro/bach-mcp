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
        "rect": [ 34.0, 95.0, 1444.0, 853.0 ],
        "boxes": [
            {
                "box": {
                    "id": "obj-29",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1201.0, 1045.0, 120.0, 22.0 ],
                    "text": "set metal_into_rain.2"
                }
            },
            {
                "box": {
                    "id": "obj-27",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 663.0, 24.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-7", "bachmcp.prompt", "set", "a struck metal sound whose resonance dissolves into rain" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 171.0, 385.0, 216.0, 220.0 ]
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "fontsize": 14.0,
                    "id": "obj-1",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 30.0, 20.0, 560.0, 22.0 ],
                    "text": "16 — navigating a buffer: a space of qualities, a space of materials"
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "linecount": 16,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 30.0, 50.0, 609.0, 221.0 ],
                    "text": "The recipe's .json names qualities (meanings: distance, weight ...), each moving several parameters together, and material roles (its searches of the database). The view on the right is their space.\n\nqualities: a sphere, the space as a continuum: its middle is every quality halfway, its surface every quality at some end. Three qualities place the cursor in it, three more are how it looks (size, colour, shape). Drag the cursor (shift: in depth), or, with the pointer over the view, move with W A S D (along the view) and Q E (down, up), turn with the arrows, shift for faster. Let go: it renders there, into a member of the pshmbuffer metal_into_rain.N, and plays. Every point rendered stays: click one to go back to it. While you move, the nearest rendered point plays. The wheel or two fingers on a pad: up and down zoom towards the cursor (zoomed in, the view follows it), sideways turns, with option tilts. The strips below set each quality exactly; their square locks one.\n\nhit, rain: the candidates of each role, real units of your database placed by their descriptors. Click: hear it from its file (sfplay~). Shift-click: use it (rendered where the cursor is). Double-click: the units inside it.\n\nThe panel keeps working: a slider moved is a point too (marked with a dot: off the qualities). end (in the view) goes back to one run, one memory."
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 30.0, 290.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 64.0, 290.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "dictionary", "" ],
                    "patching_rect": [ 30.0, 330.0, 301.0, 22.0 ],
                    "text": "bachmcp.server claude @model opus @effort medium"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 336.0, 324.5, 187.0, 33.0 ],
                    "text": "the server is only for prompting: navigating needs no model"
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-7",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 663.0, 92.0, 420.0, 120.0 ],
                    "prompt_sent": 0,
                    "prompt_text": "a struck metal sound whose resonance dissolves into rain"
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "" ],
                    "patching_rect": [ 663.0, 232.0, 220.0, 22.0 ],
                    "text": "bachmcp.soundrender~ metal_into_rain"
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"title\":\"metal_into_rain\",\"description\":\"A struck metal rings on in its own partials; its resonance breaks into drops, widens into hiss and becomes the rain.\",\"path\":\"Macintosh HD:/Users/agustin/Documents/GitHub/bach-mcp/playground/recipes/metal_into_rain.json\",\"type\":\"\",\"params\":[{\"name\":\"length_ms\",\"type\":\"slider\",\"range\":[5000,30000],\"step\":1,\"unit\":\"ms\",\"description\":\"How long the whole sound lasts, strike to rain.\",\"options\":null,\"value\":14000,\"default\":14000,\"kind\":\"time\",\"grid\":200,\"display\":\"\"},{\"name\":\"ring_ms\",\"type\":\"slider\",\"range\":[2000,25000],\"step\":1,\"unit\":\"ms\",\"description\":\"How long the metal would ring on its own: long keeps the bell full when it starts to dissolve.\",\"options\":null,\"value\":11374,\"default\":12000,\"kind\":\"time\",\"grid\":200,\"display\":\"\"},{\"name\":\"partials\",\"type\":\"slider\",\"range\":[4,40],\"step\":1,\"unit\":\"\",\"description\":\"How many of the metal's partials ring: few is a clear tone, many a rich gong.\",\"options\":null,\"value\":40,\"default\":20,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"begin\",\"type\":\"slider\",\"range\":[0.03,0.6],\"step\":0,\"unit\":\"\",\"description\":\"When the resonance starts to dissolve, as a share of the length.\",\"options\":null,\"value\":0.05,\"default\":0.12,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"span\",\"type\":\"slider\",\"range\":[0.2,0.9],\"step\":0,\"unit\":\"\",\"description\":\"How long the dissolution takes, as a share of the length: long is a slow transformation.\",\"options\":null,\"value\":0.9,\"default\":0.65,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"curve\",\"type\":\"slider\",\"range\":[0.4,2.5],\"step\":0,\"unit\":\"\",\"description\":\"Below 1 the bell gives way quickly at first; above 1 it holds and turns to rain late.\",\"options\":null,\"value\":1.12,\"default\":1,\"kind\":\"\",\"grid\":0.02,\"display\":\"\"},{\"name\":\"fragment\",\"type\":\"slider\",\"range\":[0,1.5],\"step\":0,\"unit\":\"\",\"description\":\"How much the ring breaks into drops: 0 it melts smoothly, high it shatters into droplets.\",\"options\":null,\"value\":0.14,\"default\":1,\"kind\":\"\",\"grid\":0.02,\"display\":\"\"},{\"name\":\"blur\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How much the bell's partials widen into hiss on the way: 0 the tones stay sharp, 1 they spread into noise.\",\"options\":null,\"value\":1,\"default\":0.7,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"rain_db\",\"type\":\"slider\",\"range\":[-18,6],\"step\":1,\"unit\":\"dB\",\"description\":\"Loudness of the rain at the end, against the bell's.\",\"options\":null,\"value\":-7,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"hit_db\",\"type\":\"slider\",\"range\":[-18,0],\"step\":1,\"unit\":\"dB\",\"description\":\"Level of the strike as recorded.\",\"options\":null,\"value\":-4,\"default\":-4,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"air_hz\",\"type\":\"slider\",\"range\":[1500,20000],\"step\":1,\"unit\":\"Hz\",\"description\":\"Highs kept: lower sounds farther and more muffled.\",\"options\":null,\"value\":16116,\"default\":20000,\"kind\":\"\",\"grid\":200,\"display\":\"\"},{\"name\":\"wet\",\"type\":\"slider\",\"range\":[0,0.8],\"step\":0,\"unit\":\"\",\"description\":\"How much room is heard.\",\"options\":null,\"value\":0.4,\"default\":0.08,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"room\",\"type\":\"slider\",\"range\":[0.2,0.95],\"step\":0,\"unit\":\"\",\"description\":\"Size of the room.\",\"options\":null,\"value\":0.72,\"default\":0.5,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"variation\",\"type\":\"slider\",\"range\":[1,16],\"step\":1,\"unit\":\"\",\"description\":\"Another metal and another rain.\",\"options\":null,\"value\":1,\"default\":1,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"seed\",\"type\":\"slider\",\"range\":[0,999],\"step\":1,\"unit\":\"\",\"options\":null,\"value\":329,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"}],\"snap\":true,\"sourceMode\":\"nondestructive\",\"involutive\":false,\"selectionOnly\":true,\"bypass\":false,\"autoDump\":true,\"mute\":false,\"withinSelection\":false,\"pitchSnap\":3,\"timeSnap\":0}" ]
                    ],
                    "filename": "bachmcp.gui.params.v8ui.js",
                    "id": "obj-9",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 663.0, 282.0, 320.0, 1091.0 ],
                    "textfile": {
                        "filename": "bachmcp.gui.params.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "embed": 0,
                    "filename": "bachmcp.gui.space.v8ui.js",
                    "id": "obj-10",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1003.0, 282.0, 380.0, 640.0 ],
                    "textfile": {
                        "filename": "bachmcp.gui.space.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "id": "obj-11",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1003.0, 252.0, 380.0, 20.0 ],
                    "text": "the space: soundrender~'s middle outlet in, its own messages back"
                }
            },
            {
                "box": {
                    "id": "obj-12",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "multichannelsignal", "bang" ],
                    "patching_rect": [ 1099.0, 1084.0, 168.0, 22.0 ],
                    "text": "mcs.play~ metal_into_rain.1 2"
                }
            },
            {
                "box": {
                    "id": "obj-25",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1099.0, 1124.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "mc.live.gain~",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~"
                }
            },
            {
                "box": {
                    "id": "obj-14",
                    "maxclass": "mc.ezdac~",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1099.0, 1315.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-15",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1092.0, 966.0, 33.0, 22.0 ],
                    "text": "stop"
                }
            },
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1064.0, 1014.0, 29.0, 22.0 ],
                    "text": "1"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "patching_rect": [ 1249.0, 1124.0, 60.0, 22.0 ],
                    "text": "route set"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1249.0, 1154.0, 72.0, 22.0 ],
                    "text": "prepend set"
                }
            },
            {
                "box": {
                    "buffername": "metal_into_rain.1",
                    "id": "obj-19",
                    "maxclass": "waveform~",
                    "numinlets": 5,
                    "numoutlets": 6,
                    "outlettype": [ "float", "float", "float", "float", "list", "" ],
                    "patching_rect": [ 1249.0, 1189.0, 230.0, 64.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1324.0, 1084.0, 161.0, 33.0 ],
                    "text": "the point playing (mcs.play~ on metal_into_rain.N)"
                }
            },
            {
                "box": {
                    "id": "obj-21",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 3,
                    "outlettype": [ "signal", "signal", "bang" ],
                    "patching_rect": [ 1364.0, 952.0, 60.0, 22.0 ],
                    "text": "sfplay~ 2"
                }
            },
            {
                "box": {
                    "id": "obj-22",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 1364.0, 992.0, 40.0, 22.0 ],
                    "text": "*~ 0.7"
                }
            },
            {
                "box": {
                    "id": "obj-23",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 1414.0, 992.0, 40.0, 22.0 ],
                    "text": "*~ 0.7"
                }
            },
            {
                "box": {
                    "id": "obj-24",
                    "maxclass": "ezdac~",
                    "numinlets": 2,
                    "numoutlets": 0,
                    "patching_rect": [ 1364.0, 1032.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-26",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1340.0, 922.0, 200.0, 20.0 ],
                    "text": "a candidate, heard from its file"
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "order": 1,
                    "source": [ "obj-10", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 0 ],
                    "order": 0,
                    "source": [ "obj-10", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-21", 0 ],
                    "source": [ "obj-10", 2 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-10", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-25", 0 ],
                    "source": [ "obj-12", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-15", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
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
                    "destination": [ "obj-19", 0 ],
                    "source": [ "obj-18", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-22", 0 ],
                    "source": [ "obj-21", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-23", 0 ],
                    "source": [ "obj-21", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-24", 0 ],
                    "source": [ "obj-22", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-24", 1 ],
                    "source": [ "obj-23", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "source": [ "obj-25", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-7", 0 ],
                    "source": [ "obj-27", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-29", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-5", 0 ],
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
                    "destination": [ "obj-13", 0 ],
                    "source": [ "obj-5", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-7", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-10", 0 ],
                    "order": 0,
                    "source": [ "obj-8", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-9", 0 ],
                    "order": 1,
                    "source": [ "obj-8", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-9", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-25": [ "mc.live.gain~", "mc.live.gain~", 0 ],
            "parameterbanks": {
                "0": {
                    "index": 0,
                    "name": "",
                    "parameters": [ "-", "-", "-", "-", "-", "-", "-", "-" ],
                    "buttons": [ "-", "-", "-", "-", "-", "-", "-", "-" ]
                }
            },
            "inherited_shortname": 1
        },
        "autosave": 0
    }
}