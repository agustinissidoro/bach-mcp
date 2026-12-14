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
                    "id": "obj-28",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 543.0, 377.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 2043.0, 863.0, 150.0, 20.0 ],
                    "text": "example by Luki Becker"
                }
            },
            {
                "box": {
                    "id": "obj-19",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 1953.0, 16.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-3", "bachmcp.prompt", "set", "An experimental arrangement of Dubstep bass sounds, mixed with screaming voices. A dark atmospheric vibe, distorted and metallic sounds are mixed in too.", 5, "obj-3", "bachmcp.prompt", "set_negative", "" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1953.0, 867.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~[4]",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "output",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~[4]"
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-3",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1953.0, 80.0, 303.0, 270.0 ],
                    "prompt_sent": 0,
                    "prompt_text": "An experimental arrangement of Dubstep bass sounds, mixed with screaming voices. A dark atmospheric vibe, distorted and metallic sounds are mixed in too."
                }
            },
            {
                "box": {
                    "args": [ "lukis", 2, "plans", 2, "candidates", 4, "database", "mydatabase", "freesound", 1, "freesound_write_with_preview", 1, "freesound_candidates", 300 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-12",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 1953.0, 391.0, 309.0, 454.0 ],
                    "viewvisibility": 1
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1687.0, 863.0, 150.0, 20.0 ],
                    "text": "soundscape design"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1367.5, 863.0, 150.0, 33.0 ],
                    "text": "spatial tape composition example"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1036.0, 863.0, 150.0, 20.0 ],
                    "text": "tape composition example"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 713.0, 863.0, 150.0, 20.0 ],
                    "text": "sound-design example"
                }
            },
            {
                "box": {
                    "id": "obj-74",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1595.0, 863.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~[3]",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "output",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~[3]"
                }
            },
            {
                "box": {
                    "id": "obj-73",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 1595.0, 16.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-71", "bachmcp.prompt", "set", "A soundscape of a ficticious situation: I am a pedestrian walking in Paris late at night in the XVII century. Newton has published his philosophia naturae principia mathematica some days ago and I am taking a long walk thinking about that next to La Seine. Suddenly, someone comes running behind me, this person is screaming at me - he stabs me in the stomach with a knife. This is a POV immersive soundscape, naturalistic and ASMR at moments.", 5, "obj-71", "bachmcp.prompt", "set_negative", "music, electronics, videogame fx" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-71",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1595.0, 80.0, 300.0, 270.0 ],
                    "prompt_negative_text": "music, electronics, videogame fx",
                    "prompt_sent": 0,
                    "prompt_text": "A soundscape of a ficticious situation: I am a pedestrian walking in Paris late at night in the XVII century. Newton has published his philosophia naturae principia mathematica some days ago and I am taking a long walk thinking about that next to La Seine. Suddenly, someone comes running behind me, this person is screaming at me - he stabs me in the stomach with a knife. This is a POV immersive soundscape, naturalistic and ASMR at moments."
                }
            },
            {
                "box": {
                    "id": "obj-59",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 2258.0, 1056.0, 150.0, 20.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1471.0, 1231.0, 150.0, 20.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-65",
                    "linecount": 16,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 51.5, 638.0, 420.0, 221.0 ],
                    "text": "getting variation:\n\n@plans [integer] will ask the model to generate N different answers to the prompt by applying different techniques, approaches or strategies. Plans that are similar will be rejected by the same model, so it's a way of enforcing variety (but not quality!).\n\nThis is generally good if you're starting to look for a sound, so you can have an overview at first glance (or hearing :P).\n\nBut there one big caveat: increasing the number of plans drastically increases the generation time as well (and in a non-linear way). The model needs to design N ways of answering to the task and this will certainly produce many rejections, recalculations, etc.\n\nIf you do @plans 3, send the prompt, go make a coffee and come back."
                }
            },
            {
                "box": {
                    "id": "obj-64",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1284.0, 355.5, 153.0, 33.0 ],
                    "text": "@plans 3 \n@database_mix 0.5 0.5"
                }
            },
            {
                "box": {
                    "id": "obj-63",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 960.0, 355.5, 150.0, 33.0 ],
                    "text": "@plans 2\n@database_mix -1 -1"
                }
            },
            {
                "box": {
                    "id": "obj-62",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 616.0, 355.0, 150.0, 33.0 ],
                    "text": "@plans 1\n@database_mix -1 -1"
                }
            },
            {
                "box": {
                    "id": "obj-56",
                    "linecount": 19,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 53.0, 355.0, 420.0, 261.0 ],
                    "text": "getting your own sound:\n\nTo be able to generate buffers, you must already have built a database. In addition, you can also connect with freesound's API to improve results (very recommended). It is likely that any personal database won't have sufficient sound samples so as to produce interesting results. Enlarging the number of available sounds will improve the quality of the output.\n\nbachmcp allows for different ways of using sounds and databases. You can set @database_mix [list of databases floats] which will instruct to use a combinaton of sounds coming from all databases. For example, @databases mydatabase freesound and @database_mix 0.5 0.5 will instruct the model to use half of the sounds from mydatabase and half of the sounds from freesound.\n\nIf you want to enfore the usage of specific sounds, use @use [path to files or folder]. If you want the result to include only specific sounds, use @use_only [path to files or folder]. If you want to exclude certain samples, use @exclude [path to files or folder]"
                }
            },
            {
                "box": {
                    "id": "obj-42",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "multichannelsignal" ],
                    "patching_rect": [ 1269.5, 1017.0, 68.0, 22.0 ],
                    "text": "mc.stereo~"
                }
            },
            {
                "box": {
                    "id": "obj-40",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 1269.5, 16.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-36", "bachmcp.prompt", "set", "A micropolyphonic texture in the style of Gyorgy Ligeti with non-instrument sounds. However, it's important that each sound has a strong tonal quality, so that the mass aggregation is able to render the characteristic shifting harmonic clustering, which is its most relevant feature. The texture is very dense and it's soft and even in loudness. Its sonic qualities evolve and change gradually as they move through space. We listen a continued mass of clustered sound with no attacks at all, just slightly shifting focus on different layers. Some times we can hear internal beatings due to the proximity of layers and their different speeds. The movement is very organic. ", 5, "obj-36", "bachmcp.prompt", "set_negative", "noise, attacks, onsets, loops" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-39",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 605.0, 16.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-8", "bachmcp.prompt", "set", "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics, complex, with some internal irregular beatings, as if result of the inertia of the hit. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles, very short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual.", 5, "obj-8", "bachmcp.prompt", "set_negative", "crossfade, audible filtering" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-38",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 945.0, 16.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-11", "bachmcp.prompt", "set", "A sound collage like tape edit made of violin sounds. Each sample is different from the other, so we listen different versions of violins playing very different things - each sample is also differently processed so we understand them beloning to different places, perspectives, etc. It's important that we listen different spaces. Samples are meaningful gestures, attacks, one-shot techniques. Avoid samples too short that we can't relate to something musical - but also avoid samples that are too long.\nThe texture is dynamic and complex in density, space and rhythm. Changes are fast and abrupt. A collage means that a following event is really different and unrelated to the previous event.\n\nI want to control density over time with a function; I also want to control a spread of space and processing.", 5, "obj-11", "bachmcp.prompt", "set_negative", "granular" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "id": "obj-37",
                    "lastchannelcount": 8,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 1269.5, 863.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~[2]",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "output",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~[2]"
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-36",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1269.5, 80.0, 300.0, 270.0 ],
                    "prompt_negative_text": "noise, attacks, onsets, loops",
                    "prompt_sent": 0,
                    "prompt_text": "A micropolyphonic texture in the style of Gyorgy Ligeti with non-instrument sounds. However, it's important that each sound has a strong tonal quality, so that the mass aggregation is able to render the characteristic shifting harmonic clustering, which is its most relevant feature. The texture is very dense and it's soft and even in loudness. Its sonic qualities evolve and change gradually as they move through space. We listen a continued mass of clustered sound with no attacks at all, just slightly shifting focus on different layers. Some times we can hear internal beatings due to the proximity of layers and their different speeds. The movement is very organic. "
                }
            },
            {
                "box": {
                    "id": "obj-32",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 945.0, 863.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~[1]",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "output",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~[1]"
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-11",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 945.0, 80.0, 300.0, 270.0 ],
                    "prompt_negative_text": "granular",
                    "prompt_sent": 0,
                    "prompt_text": "A sound collage like tape edit made of violin sounds. Each sample is different from the other, so we listen different versions of violins playing very different things - each sample is also differently processed so we understand them beloning to different places, perspectives, etc. It's important that we listen different spaces. Samples are meaningful gestures, attacks, one-shot techniques. Avoid samples too short that we can't relate to something musical - but also avoid samples that are too long.\nThe texture is dynamic and complex in density, space and rhythm. Changes are fast and abrupt. A collage means that a following event is really different and unrelated to the previous event.\n\nI want to control density over time with a function; I also want to control a spread of space and processing."
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 101.0, 53.0, 35.0, 22.0 ],
                    "text": "open"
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
                    "patching_rect": [ 605.0, 863.0, 96.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "output",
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
                    "patching_rect": [ 605.0, 1115.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-8",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 605.0, 81.0, 313.0, 269.0 ],
                    "prompt_negative_text": "crossfade, audible filtering, beating",
                    "prompt_sent": 0,
                    "prompt_text": "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics and complex. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles or old vinyls, very warm, short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance evolves as a dense cluster and it morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual."
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 53.0, 52.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 53.0, 151.0, 195.0, 195.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 53.0, 102.0, 299.0, 22.0 ],
                    "text": "bachmcp.server claude @model opus @effort medium"
                }
            },
            {
                "box": {
                    "args": [ "violin_collage", 2 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-31",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 945.0, 391.0, 305.0, 454.0 ],
                    "viewvisibility": 1
                }
            },
            {
                "box": {
                    "args": [ "paris_at_night", 2 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-70",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 1595.0, 391.0, 310.0, 454.0 ],
                    "viewvisibility": 1
                }
            },
            {
                "box": {
                    "args": [ "ligetian_texture", 8, "freesound", 1, "freesound_candidates", 30, "database", "mydatabase", "database_mix", 0.5, 0.5, "plans", 3, "candidates", 3, "allow_vst", 1 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-16",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 1269.5, 393.0, 305.0, 452.0 ],
                    "viewvisibility": 1
                }
            },
            {
                "box": {
                    "args": [ "metal2rain", 2, "freesound", 1, "freesound_write_with_preview", 1, "plans", 1, "listen", 0, "allow_vst", 1, "candidates", 5, "database_mix", -1, -1, "database", "mydatabase" ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-6",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 605.0, 391.0, 309.0, 454.0 ],
                    "viewvisibility": 1
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-31", 0 ],
                    "source": [ "obj-11", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-13", 0 ],
                    "source": [ "obj-12", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "midpoints": [ 1962.5, 1071.9140625, 614.5, 1071.9140625 ],
                    "source": [ "obj-13", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-37", 0 ],
                    "source": [ "obj-16", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-18", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "source": [ "obj-19", 0 ]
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
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-28", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-3", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-32", 0 ],
                    "source": [ "obj-31", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "midpoints": [ 954.5, 1071.0390625, 614.5, 1071.0390625 ],
                    "source": [ "obj-32", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-16", 0 ],
                    "source": [ "obj-36", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-42", 0 ],
                    "source": [ "obj-37", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-11", 0 ],
                    "source": [ "obj-38", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-39", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-4", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-36", 0 ],
                    "source": [ "obj-40", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "midpoints": [ 1279.0, 1070.6796875, 614.5, 1070.6796875 ],
                    "source": [ "obj-42", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-25", 0 ],
                    "source": [ "obj-6", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-74", 0 ],
                    "source": [ "obj-70", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-70", 0 ],
                    "source": [ "obj-71", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-71", 0 ],
                    "source": [ "obj-73", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-14", 0 ],
                    "midpoints": [ 1604.5, 1071.12109375, 614.5, 1071.12109375 ],
                    "source": [ "obj-74", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-8", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-13": [ "mc.live.gain~[4]", "output", 0 ],
            "obj-25": [ "mc.live.gain~", "output", 0 ],
            "obj-32": [ "mc.live.gain~[1]", "output", 0 ],
            "obj-37": [ "mc.live.gain~[2]", "output", 0 ],
            "obj-74": [ "mc.live.gain~[3]", "output", 0 ],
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