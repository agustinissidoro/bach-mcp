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
        "rect": [ 34.0, 92.0, 1437.0, 954.0 ],
        "boxes": [
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"title\":\"complex_texture\",\"description\":\"Noise, home-made grains, a pitched drone and close ASMR strokes: focus passes between them as a spectral morph (out of focus = blurred and tinted by the focused one).\",\"path\":\"Macintosh HD:/Users/agustin/Documents/GitHub/bach-mcp/playground/recipes/complex_texture.json\",\"type\":\"\",\"params\":[{\"name\":\"length_ms\",\"type\":\"slider\",\"range\":[8000,60000],\"step\":1,\"unit\":\"ms\",\"description\":\"How long the texture lasts.\",\"options\":null,\"value\":30000,\"default\":30000,\"kind\":\"time\",\"grid\":500,\"display\":\"\"},{\"name\":\"depth_db\",\"type\":\"slider\",\"range\":[0,20],\"step\":1,\"unit\":\"dB\",\"description\":\"How much quieter a layer gets out of focus.\",\"options\":null,\"value\":6,\"default\":6,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"sharpness\",\"type\":\"slider\",\"range\":[0.3,5],\"step\":0,\"unit\":\"\",\"description\":\"Low: layers share focus. High: one at a time comes forward.\",\"options\":null,\"value\":1.5,\"default\":1.5,\"kind\":\"\",\"grid\":0.05,\"display\":\"\"},{\"name\":\"blur\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How smeared and diffuse an out-of-focus layer becomes.\",\"options\":null,\"value\":0.7,\"default\":0.7,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"blur_ms\",\"type\":\"slider\",\"range\":[50,1500],\"step\":1,\"unit\":\"ms\",\"description\":\"How long the smear of an out-of-focus layer is.\",\"options\":null,\"value\":400,\"default\":400,\"kind\":\"time\",\"grid\":10,\"display\":\"\"},{\"name\":\"morph\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How much an out-of-focus layer takes on the colour of the focused one.\",\"options\":null,\"value\":0.6,\"default\":0.6,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"changes\",\"type\":\"slider\",\"range\":[2,12],\"step\":1,\"unit\":\"\",\"description\":\"How many times focus moves over the length.\",\"options\":null,\"value\":5,\"default\":5,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"glide\",\"type\":\"slider\",\"range\":[0.5,3],\"step\":0,\"unit\":\"\",\"description\":\"How slow and soft each shift of focus is.\",\"options\":null,\"value\":1.5,\"default\":1.5,\"kind\":\"\",\"grid\":0.02,\"display\":\"\"},{\"name\":\"noise_db\",\"type\":\"slider\",\"range\":[-12,12],\"step\":1,\"unit\":\"dB\",\"description\":\"Balance: the noise layer's level.\",\"options\":null,\"value\":0,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"grains_db\",\"type\":\"slider\",\"range\":[-12,12],\"step\":1,\"unit\":\"dB\",\"description\":\"Balance: the grain layer's level.\",\"options\":null,\"value\":-7,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"pitch_db\",\"type\":\"slider\",\"range\":[-12,12],\"step\":1,\"unit\":\"dB\",\"description\":\"Balance: the drone's level.\",\"options\":null,\"value\":0,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"asmr_db\",\"type\":\"slider\",\"range\":[-12,12],\"step\":1,\"unit\":\"dB\",\"description\":\"Balance: the ASMR layer's level.\",\"options\":null,\"value\":0,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"grain_density\",\"type\":\"slider\",\"range\":[2,80],\"step\":1,\"unit\":\"\",\"description\":\"Grains per second at the texture's middle.\",\"options\":null,\"value\":18,\"default\":20,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"grain_ms\",\"type\":\"slider\",\"range\":[10,250],\"step\":1,\"unit\":\"ms\",\"description\":\"Grain length: short glitter to long soft blooms.\",\"options\":null,\"value\":33,\"default\":80,\"kind\":\"time\",\"grid\":2,\"display\":\"\"},{\"name\":\"grain_pitch\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How many grains jump to fifths and octaves around the drone.\",\"options\":null,\"value\":0,\"default\":0.4,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"grain_source\",\"type\":\"menu\",\"range\":null,\"step\":0,\"unit\":\"\",\"description\":\"Which layer's material the grains are cut from.\",\"options\":[\"tonal\",\"noisy\",\"asmr\"],\"value\":\"tonal\",\"default\":\"tonal\",\"kind\":\"\",\"grid\":0,\"display\":\"\"},{\"name\":\"root_mc\",\"type\":\"slider\",\"range\":[1200,12700],\"step\":100,\"unit\":\"mc\",\"description\":\"Pitch of the drone (and the grains' tuning).\",\"options\":null,\"value\":5000,\"default\":5000,\"kind\":\"pitch\",\"grid\":100,\"display\":\"name\"},{\"name\":\"fifth\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How much of a fifth above sounds in the drone.\",\"options\":null,\"value\":0.4,\"default\":0.4,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"pitch_colour\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How much the drone takes the colour of a found tonal sound.\",\"options\":null,\"value\":0.5,\"default\":0.5,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"noise_hz\",\"type\":\"slider\",\"range\":[300,6000],\"step\":1,\"unit\":\"Hz\",\"description\":\"Centre of the noise band.\",\"options\":null,\"value\":1200,\"default\":1200,\"kind\":\"\",\"grid\":50,\"display\":\"\"},{\"name\":\"asmr_strokes\",\"type\":\"slider\",\"range\":[0.2,3],\"step\":0,\"unit\":\"\",\"description\":\"Brush strokes per second near the ears.\",\"options\":null,\"value\":1.2,\"default\":1.2,\"kind\":\"\",\"grid\":0.02,\"display\":\"\"},{\"name\":\"asmr_taps\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"How often little clusters of finger taps occur.\",\"options\":null,\"value\":0.4,\"default\":0.4,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"room_ms\",\"type\":\"slider\",\"range\":[300,5000],\"step\":1,\"unit\":\"ms\",\"description\":\"How long the shared room rings.\",\"options\":null,\"value\":1200,\"default\":1200,\"kind\":\"time\",\"grid\":50,\"display\":\"\"},{\"name\":\"room_wet\",\"type\":\"slider\",\"range\":[0,0.6],\"step\":0,\"unit\":\"\",\"description\":\"How much shared room is heard.\",\"options\":null,\"value\":0.33,\"default\":0.1,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"form\",\"type\":\"menu\",\"range\":null,\"step\":0,\"unit\":\"\",\"description\":\"The overall shape: one swell, waves, or a random drift.\",\"options\":[\"arch\",\"waves\",\"drift\"],\"value\":\"drift\",\"default\":\"arch\",\"kind\":\"\",\"grid\":0,\"display\":\"\"},{\"name\":\"variation\",\"type\":\"slider\",\"range\":[1,16],\"step\":1,\"unit\":\"\",\"description\":\"Another answer to the same request: other sounds, other chances.\",\"options\":null,\"value\":1,\"default\":1,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"seed\",\"type\":\"slider\",\"range\":[0,999],\"step\":1,\"unit\":\"\",\"options\":null,\"value\":0,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"}],\"snap\":true,\"sourceMode\":\"nondestructive\",\"involutive\":false,\"selectionOnly\":true,\"bypass\":false,\"autoDump\":true,\"mute\":false,\"withinSelection\":false,\"pitchSnap\":3,\"timeSnap\":0}" ]
                    ],
                    "filename": "bachmcp.gui.params.v8ui.js",
                    "id": "obj-32",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 609.0, 364.0, 348.0, 1986.0 ],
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
                    "id": "obj-30",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 557.0, 316.0, 49.0, 22.0 ],
                    "text": "remove"
                }
            },
            {
                "box": {
                    "id": "obj-29",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1163.0, 1014.0, 126.0, 22.0 ],
                    "text": "set complex_texture.2"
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
                        },
                        {
                            "number": 2,
                            "data": [ 5, "obj-7", "bachmcp.prompt", "set", "a texture composed of various layers including something noisy. something granular, something with pitch and a asmr layer. layers go in and out of focus as the general texture changes shape. " ]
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
                    "patching_rect": [ 30.0, 50.0, 616.0, 221.0 ],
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
                    "prompt_text": "a texture composed of various layers including something noisy. something granular, something with pitch and a asmr layer. layers go in and out of focus as the general texture changes shape. "
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "" ],
                    "patching_rect": [ 663.0, 232.0, 226.0, 22.0 ],
                    "text": "bachmcp.soundrender~ complex_texture"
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
                    "patching_rect": [ 1099.0, 1084.0, 174.0, 22.0 ],
                    "text": "mcs.play~ complex_texture.1 2"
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
                    "buffername": "complex_texture.1",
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
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-30", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-32", 0 ]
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
                    "destination": [ "obj-32", 0 ],
                    "order": 1,
                    "source": [ "obj-8", 1 ]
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