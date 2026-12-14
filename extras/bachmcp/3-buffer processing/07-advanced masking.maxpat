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
        "rect": [ 395.0, 215.0, 1538.0, 954.0 ],
        "boxes": [
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 220.0, 693.0, 58.0, 22.0 ],
                    "text": "loadbang"
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 220.0, 728.0, 76.0, 22.0 ],
                    "text": "extensions 0"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 964.0, 553.0, 95.0, 20.0 ],
                    "text": "combine masks "
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 477.0, 294.0, 263.0, 20.0 ],
                    "text": "1d mask to control unidimensional params"
                }
            },
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1018.0, 294.0, 263.0, 20.0 ],
                    "text": "2d mask to control multidimensional parameters"
                }
            },
            {
                "box": {
                    "bgcolor": [ 1.0, 0.788235, 0.470588, 1.0 ],
                    "fontname": "Arial Bold",
                    "hint": "",
                    "id": "obj-13",
                    "ignoreclick": 1,
                    "legacytextcolor": 1,
                    "maxclass": "textbutton",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 798.0, 616.0, 22.0, 21.5 ],
                    "rounded": 60.0,
                    "text": "3",
                    "textcolor": [ 0.34902, 0.34902, 0.34902, 1.0 ]
                }
            },
            {
                "box": {
                    "bgcolor": [ 1.0, 0.788235, 0.470588, 1.0 ],
                    "fontname": "Arial Bold",
                    "hint": "",
                    "id": "obj-12",
                    "ignoreclick": 1,
                    "legacytextcolor": 1,
                    "maxclass": "textbutton",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 420.0, 143.0, 22.0, 21.5 ],
                    "rounded": 60.0,
                    "text": "2",
                    "textcolor": [ 0.34902, 0.34902, 0.34902, 1.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-11",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 394.0, 211.0, 58.0, 22.0 ],
                    "text": "loadbang"
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 394.0, 293.0, 75.0, 22.0 ],
                    "text": "r playhead.2"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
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
                        "rect": [ 1082.0, 223.0, 1000.0, 780.0 ],
                        "boxes": [
                            {
                                "box": {
                                    "id": "obj-11",
                                    "maxclass": "button",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "parameter_enable": 0,
                                    "patching_rect": [ 140.0, 36.0, 24.0, 24.0 ]
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-5",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 158.0, 197.0, 35.0, 22.0 ],
                                    "text": "clear"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-27",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 343.0, 197.0, 77.0, 22.0 ],
                                    "text": "y_axis vowel"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-2",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 140.0, 374.0, 84.0, 22.0 ],
                                    "text": "resolution 300"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-1",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 7,
                                    "outlettype": [ "bang", "bang", "bang", "bang", "bang", "bang", "bang" ],
                                    "patching_rect": [ 50.0, 95.0, 82.0, 22.0 ],
                                    "text": "t b b b b b b b"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-22",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 65.0, 310.0, 319.0, 22.0 ],
                                    "text": "soprano shift 0, alto shift 75, tenor shift 150, bass shift 225"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-42",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 108.0, 255.0, 411.0, 22.0 ],
                                    "text": "soprano noise 1 1211, alto noise 1 555, tenor noise 1 556, bass noise 1 323"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-38",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 225.0, 203.0, 78.0, 22.0 ],
                                    "text": "length 30000"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-36",
                                    "maxclass": "message",
                                    "numinlets": 2,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 50.0, 150.0, 349.0, 22.0 ],
                                    "text": "mask soprano, mask alto, mask tenor, mask bass"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-4",
                                    "index": 1,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "bang" ],
                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-7",
                                    "index": 2,
                                    "maxclass": "outlet",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 306.0, 553.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-8",
                                    "index": 1,
                                    "maxclass": "outlet",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 65.0, 546.0, 30.0, 30.0 ]
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-2", 0 ],
                                    "source": [ "obj-1", 4 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-22", 0 ],
                                    "source": [ "obj-1", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-27", 0 ],
                                    "order": 0,
                                    "source": [ "obj-1", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-36", 0 ],
                                    "source": [ "obj-1", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-38", 0 ],
                                    "order": 1,
                                    "source": [ "obj-1", 5 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-42", 0 ],
                                    "source": [ "obj-1", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-5", 0 ],
                                    "source": [ "obj-1", 6 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-1", 0 ],
                                    "source": [ "obj-11", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-8", 0 ],
                                    "source": [ "obj-2", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-8", 0 ],
                                    "source": [ "obj-22", 0 ]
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
                                    "destination": [ "obj-8", 0 ],
                                    "source": [ "obj-36", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-7", 0 ],
                                    "order": 0,
                                    "source": [ "obj-38", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-8", 0 ],
                                    "order": 1,
                                    "source": [ "obj-38", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-1", 0 ],
                                    "order": 1,
                                    "source": [ "obj-4", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-38", 0 ],
                                    "order": 0,
                                    "source": [ "obj-4", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-8", 0 ],
                                    "source": [ "obj-42", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-8", 0 ],
                                    "source": [ "obj-5", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 394.0, 259.0, 558.0, 22.0 ],
                    "text": "p set-masks"
                }
            },
            {
                "box": {
                    "bgcolor": [ 1.0, 0.788235, 0.470588, 1.0 ],
                    "fontname": "Arial Bold",
                    "hint": "",
                    "id": "obj-44",
                    "ignoreclick": 1,
                    "legacytextcolor": 1,
                    "maxclass": "textbutton",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 40.0, 74.0, 22.0, 21.5 ],
                    "rounded": 60.0,
                    "text": "1",
                    "textcolor": [ 0.34902, 0.34902, 0.34902, 1.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-25",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 96.0, 109.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 39.0, 202.0, 204.0, 204.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 39.0, 108.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 39.0, 153.0, 299.0, 22.0 ],
                    "text": "bachmcp.server claude @model opus @effort medium"
                }
            },
            {
                "box": {
                    "id": "obj-50",
                    "linecount": 5,
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1123.0, 661.0, 260.0, 76.0 ],
                    "text": "bachmcp.renderer~ advanced_mask 2 @database @freesound 1 @freesound_candidates 400 @freesound_write_with_preview 1 @plans 3 @allow_vst 1 @candidates 3"
                }
            },
            {
                "box": {
                    "id": "obj-40",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 933.0, 293.0, 75.0, 22.0 ],
                    "text": "r playhead.2"
                }
            },
            {
                "box": {
                    "id": "obj-29",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 721.0, 1231.0, 74.0, 22.0 ],
                    "text": "playhead $1"
                }
            },
            {
                "box": {
                    "id": "obj-30",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 721.0, 1266.0, 77.0, 22.0 ],
                    "text": "s playhead.2"
                }
            },
            {
                "box": {
                    "id": "obj-35",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 721.0, 1196.0, 53.0, 22.0 ],
                    "text": "* 30000."
                }
            },
            {
                "box": {
                    "fontface": 0,
                    "fontname": "Arial",
                    "fontsize": 12.0,
                    "id": "obj-37",
                    "maxclass": "number~",
                    "mode": 2,
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "float" ],
                    "patching_rect": [ 684.0, 1158.0, 56.0, 22.0 ],
                    "sig": 0.0
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-92",
                    "maxclass": "bachmcp.prompt",
                    "negative": 1,
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 766.0, 661.0, 334.0, 413.0 ],
                    "prompt_negative_text": "noise, noisy, instruments, pitch-shift",
                    "prompt_sent": 1,
                    "prompt_text": "A sliced-chopped texture made entirely of vocal and speaking samples with vowels. The texture has 4 individual voices: soprano, alto, tenor and bass. Each voice has samples in their own register. It is important that the vowel formants are inteligeble. The slices are attacks or onsets and are sharp cutted. So the texture is very \"onsety\". Put singers in a shared room so we hear them all coming from the same space. It is also very imortant that samples come from many different voices of people speaking for each register; I don't want a single identity per voice, but many. Samples sound very natural, with almost no processing at all (only what's necessary to make the mix good) So gather hundreds or thousands of different vocal samples with different timbre, quality, etc.\nMasks: soprano, alto, tenor and bass control density and onset placement. Vowel mask controls the distribution of samples in relation to each vowel formant. Transition between vowels are very important. It is important that we hear distinctly the vowels at their extremes."
                }
            },
            {
                "box": {
                    "id": "obj-90",
                    "maxclass": "mc.ezdac~",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 394.0, 1275.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-91",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 394.0, 1101.0, 59.0, 136.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_longname": "mc.live.gain~[1]",
                            "parameter_mmax": 6.0,
                            "parameter_mmin": -70.0,
                            "parameter_modmode": 3,
                            "parameter_shortname": "mc.live.gain~",
                            "parameter_type": 0,
                            "parameter_unitstyle": 4
                        }
                    },
                    "varname": "mc.live.gain~[1]"
                }
            },
            {
                "box": {
                    "id": "obj-86",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 766.0, 614.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-84",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 502.0, 493.0, 150.0, 33.0 ],
                    "text": "check inside, masks are dictionaries with arrays ;)"
                }
            },
            {
                "box": {
                    "id": "obj-82",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "dictionary" ],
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
                        "rect": [ 0.0, 0.0, 1000.0, 780.0 ],
                        "boxes": [
                            {
                                "box": {
                                    "id": "obj-72",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "dictionary" ],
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
                                        "rect": [ 663.0, 209.0, 1000.0, 780.0 ],
                                        "boxes": [
                                            {
                                                "box": {
                                                    "id": "obj-1",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "bang", "" ],
                                                    "patching_rect": [ 50.0, 410.0, 29.5, 22.0 ],
                                                    "text": "t b l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-62",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 375.0, 110.0, 22.0 ],
                                                    "text": "prepend set values"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-61",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 3,
                                                    "outlettype": [ "", "", "" ],
                                                    "patching_rect": [ 50.0, 321.0, 40.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "array"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-60",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 279.0, 182.0, 22.0 ],
                                                    "text": "vexpr $f1 > 0.35 @scalarmode 1"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-59",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 244.0, 63.0, 22.0 ],
                                                    "text": "array.tolist"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-56",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 205.0, 111.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0
                                                    },
                                                    "text": "dict.unpack values:"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-55",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 5,
                                                    "outlettype": [ "dictionary", "", "", "", "" ],
                                                    "patching_rect": [ 137.0, 447.0, 61.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0,
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "dict"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-54",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 100.0, 106.0, 22.0 ],
                                                    "text": "t l l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-67",
                                                    "index": 1,
                                                    "maxclass": "inlet",
                                                    "numinlets": 0,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-68",
                                                    "index": 1,
                                                    "maxclass": "outlet",
                                                    "numinlets": 1,
                                                    "numoutlets": 0,
                                                    "patching_rect": [ 137.0, 508.0, 30.0, 30.0 ]
                                                }
                                            }
                                        ],
                                        "lines": [
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-54", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-56", 0 ],
                                                    "source": [ "obj-54", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-68", 0 ],
                                                    "source": [ "obj-55", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-59", 0 ],
                                                    "source": [ "obj-56", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-60", 0 ],
                                                    "source": [ "obj-59", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-61", 0 ],
                                                    "source": [ "obj-60", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-62", 0 ],
                                                    "source": [ "obj-61", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-1", 0 ],
                                                    "source": [ "obj-62", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-54", 0 ],
                                                    "source": [ "obj-67", 0 ]
                                                }
                                            }
                                        ]
                                    },
                                    "patching_rect": [ 194.0, 206.0, 78.0, 22.0 ],
                                    "text": "p clip_values"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-71",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "dictionary" ],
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
                                        "rect": [ 663.0, 209.0, 1000.0, 780.0 ],
                                        "boxes": [
                                            {
                                                "box": {
                                                    "id": "obj-1",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "bang", "" ],
                                                    "patching_rect": [ 50.0, 410.0, 29.5, 22.0 ],
                                                    "text": "t b l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-62",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 375.0, 110.0, 22.0 ],
                                                    "text": "prepend set values"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-61",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 3,
                                                    "outlettype": [ "", "", "" ],
                                                    "patching_rect": [ 50.0, 321.0, 40.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "array"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-60",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 279.0, 182.0, 22.0 ],
                                                    "text": "vexpr $f1 > 0.35 @scalarmode 1"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-59",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 244.0, 63.0, 22.0 ],
                                                    "text": "array.tolist"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-56",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 205.0, 111.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0
                                                    },
                                                    "text": "dict.unpack values:"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-55",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 5,
                                                    "outlettype": [ "dictionary", "", "", "", "" ],
                                                    "patching_rect": [ 137.0, 447.0, 61.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0,
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "dict"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-54",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 100.0, 106.0, 22.0 ],
                                                    "text": "t l l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-67",
                                                    "index": 1,
                                                    "maxclass": "inlet",
                                                    "numinlets": 0,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-68",
                                                    "index": 1,
                                                    "maxclass": "outlet",
                                                    "numinlets": 1,
                                                    "numoutlets": 0,
                                                    "patching_rect": [ 137.0, 508.0, 30.0, 30.0 ]
                                                }
                                            }
                                        ],
                                        "lines": [
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-54", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-56", 0 ],
                                                    "source": [ "obj-54", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-68", 0 ],
                                                    "source": [ "obj-55", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-59", 0 ],
                                                    "source": [ "obj-56", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-60", 0 ],
                                                    "source": [ "obj-59", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-61", 0 ],
                                                    "source": [ "obj-60", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-62", 0 ],
                                                    "source": [ "obj-61", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-1", 0 ],
                                                    "source": [ "obj-62", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-54", 0 ],
                                                    "source": [ "obj-67", 0 ]
                                                }
                                            }
                                        ]
                                    },
                                    "patching_rect": [ 146.0, 162.0, 78.0, 22.0 ],
                                    "text": "p clip_values"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-70",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "dictionary" ],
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
                                        "rect": [ 663.0, 209.0, 1000.0, 780.0 ],
                                        "boxes": [
                                            {
                                                "box": {
                                                    "id": "obj-1",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "bang", "" ],
                                                    "patching_rect": [ 50.0, 410.0, 29.5, 22.0 ],
                                                    "text": "t b l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-62",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 375.0, 110.0, 22.0 ],
                                                    "text": "prepend set values"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-61",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 3,
                                                    "outlettype": [ "", "", "" ],
                                                    "patching_rect": [ 50.0, 321.0, 40.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "array"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-60",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 279.0, 182.0, 22.0 ],
                                                    "text": "vexpr $f1 > 0.35 @scalarmode 1"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-59",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 244.0, 63.0, 22.0 ],
                                                    "text": "array.tolist"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-56",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 205.0, 111.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0
                                                    },
                                                    "text": "dict.unpack values:"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-55",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 5,
                                                    "outlettype": [ "dictionary", "", "", "", "" ],
                                                    "patching_rect": [ 137.0, 447.0, 61.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0,
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "dict"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-54",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 100.0, 106.0, 22.0 ],
                                                    "text": "t l l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-67",
                                                    "index": 1,
                                                    "maxclass": "inlet",
                                                    "numinlets": 0,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-68",
                                                    "index": 1,
                                                    "maxclass": "outlet",
                                                    "numinlets": 1,
                                                    "numoutlets": 0,
                                                    "patching_rect": [ 137.0, 508.0, 30.0, 30.0 ]
                                                }
                                            }
                                        ],
                                        "lines": [
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-54", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-56", 0 ],
                                                    "source": [ "obj-54", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-68", 0 ],
                                                    "source": [ "obj-55", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-59", 0 ],
                                                    "source": [ "obj-56", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-60", 0 ],
                                                    "source": [ "obj-59", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-61", 0 ],
                                                    "source": [ "obj-60", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-62", 0 ],
                                                    "source": [ "obj-61", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-1", 0 ],
                                                    "source": [ "obj-62", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-54", 0 ],
                                                    "source": [ "obj-67", 0 ]
                                                }
                                            }
                                        ]
                                    },
                                    "patching_rect": [ 98.0, 206.0, 78.0, 22.0 ],
                                    "text": "p clip_values"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-69",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 1,
                                    "outlettype": [ "dictionary" ],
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
                                        "rect": [ 663.0, 209.0, 1000.0, 780.0 ],
                                        "boxes": [
                                            {
                                                "box": {
                                                    "id": "obj-1",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "bang", "" ],
                                                    "patching_rect": [ 50.0, 410.0, 29.5, 22.0 ],
                                                    "text": "t b l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-62",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 375.0, 110.0, 22.0 ],
                                                    "text": "prepend set values"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-61",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 3,
                                                    "outlettype": [ "", "", "" ],
                                                    "patching_rect": [ 50.0, 321.0, 40.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "array"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-60",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 279.0, 182.0, 22.0 ],
                                                    "text": "vexpr $f1 > 0.35 @scalarmode 1"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-59",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 244.0, 63.0, 22.0 ],
                                                    "text": "array.tolist"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-56",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 205.0, 111.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0
                                                    },
                                                    "text": "dict.unpack values:"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-55",
                                                    "maxclass": "newobj",
                                                    "numinlets": 2,
                                                    "numoutlets": 5,
                                                    "outlettype": [ "dictionary", "", "", "", "" ],
                                                    "patching_rect": [ 137.0, 447.0, 61.0, 22.0 ],
                                                    "saved_object_attributes": {
                                                        "legacy": 0,
                                                        "parameter_enable": 0,
                                                        "parameter_mappable": 0
                                                    },
                                                    "text": "dict"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "id": "obj-54",
                                                    "maxclass": "newobj",
                                                    "numinlets": 1,
                                                    "numoutlets": 2,
                                                    "outlettype": [ "", "" ],
                                                    "patching_rect": [ 50.0, 100.0, 106.0, 22.0 ],
                                                    "text": "t l l"
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-67",
                                                    "index": 1,
                                                    "maxclass": "inlet",
                                                    "numinlets": 0,
                                                    "numoutlets": 1,
                                                    "outlettype": [ "" ],
                                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                                }
                                            },
                                            {
                                                "box": {
                                                    "comment": "",
                                                    "id": "obj-68",
                                                    "index": 1,
                                                    "maxclass": "outlet",
                                                    "numinlets": 1,
                                                    "numoutlets": 0,
                                                    "patching_rect": [ 137.0, 508.0, 30.0, 30.0 ]
                                                }
                                            }
                                        ],
                                        "lines": [
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-1", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-55", 0 ],
                                                    "source": [ "obj-54", 1 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-56", 0 ],
                                                    "source": [ "obj-54", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-68", 0 ],
                                                    "source": [ "obj-55", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-59", 0 ],
                                                    "source": [ "obj-56", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-60", 0 ],
                                                    "source": [ "obj-59", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-61", 0 ],
                                                    "source": [ "obj-60", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-62", 0 ],
                                                    "source": [ "obj-61", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-1", 0 ],
                                                    "source": [ "obj-62", 0 ]
                                                }
                                            },
                                            {
                                                "patchline": {
                                                    "destination": [ "obj-54", 0 ],
                                                    "source": [ "obj-67", 0 ]
                                                }
                                            }
                                        ]
                                    },
                                    "patching_rect": [ 50.0, 162.0, 78.0, 22.0 ],
                                    "text": "p clip_values"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-53",
                                    "maxclass": "newobj",
                                    "numinlets": 5,
                                    "numoutlets": 1,
                                    "outlettype": [ "dictionary" ],
                                    "patching_rect": [ 50.0, 266.0, 211.0, 22.0 ],
                                    "text": "dict.pack soprano: alto: tenor: bass:"
                                }
                            },
                            {
                                "box": {
                                    "id": "obj-43",
                                    "maxclass": "newobj",
                                    "numinlets": 1,
                                    "numoutlets": 5,
                                    "outlettype": [ "", "", "", "", "" ],
                                    "patching_rect": [ 50.0, 100.0, 211.0, 22.0 ],
                                    "saved_object_attributes": {
                                        "legacy": 0
                                    },
                                    "text": "dict.unpack soprano: alto: tenor: bass:"
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-80",
                                    "index": 1,
                                    "maxclass": "inlet",
                                    "numinlets": 0,
                                    "numoutlets": 1,
                                    "outlettype": [ "" ],
                                    "patching_rect": [ 50.0, 40.0, 30.0, 30.0 ]
                                }
                            },
                            {
                                "box": {
                                    "comment": "",
                                    "id": "obj-81",
                                    "index": 1,
                                    "maxclass": "outlet",
                                    "numinlets": 1,
                                    "numoutlets": 0,
                                    "patching_rect": [ 50.0, 348.0, 30.0, 30.0 ]
                                }
                            }
                        ],
                        "lines": [
                            {
                                "patchline": {
                                    "destination": [ "obj-69", 0 ],
                                    "source": [ "obj-43", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-70", 0 ],
                                    "source": [ "obj-43", 1 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-71", 0 ],
                                    "source": [ "obj-43", 2 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-72", 0 ],
                                    "source": [ "obj-43", 3 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-81", 0 ],
                                    "source": [ "obj-53", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-53", 0 ],
                                    "source": [ "obj-69", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-53", 1 ],
                                    "source": [ "obj-70", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-53", 2 ],
                                    "source": [ "obj-71", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-53", 3 ],
                                    "source": [ "obj-72", 0 ]
                                }
                            },
                            {
                                "patchline": {
                                    "destination": [ "obj-43", 0 ],
                                    "source": [ "obj-80", 0 ]
                                }
                            }
                        ]
                    },
                    "patching_rect": [ 280.0, 499.0, 96.0, 22.0 ],
                    "text": "p process_mask"
                }
            },
            {
                "box": {
                    "id": "obj-41",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 394.0, 603.0, 85.0, 22.0 ],
                    "text": "prepend mask"
                }
            },
            {
                "box": {
                    "id": "obj-39",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "dictionary" ],
                    "patching_rect": [ 394.0, 552.0, 558.0, 22.0 ],
                    "text": "dict.join"
                }
            },
            {
                "box": {
                    "id": "obj-47",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 394.0, 143.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"dims\":1,\"length\":30000,\"resolution\":300,\"masks\":[{\"name\":\"soprano\",\"rows\":1,\"y_axis\":null,\"cells\":[0,1,669,1,172,1,789,1,0,1,566,1,343,1,364,1,811,1,0,2,270,1,0,1,760,1,0,1,341,1,552,1,975,1,0,1,28,1,562,1,0,1,45,1,194,1,0,1,431,1,969,1,0,4,76,1,177,1,773,1,58,1,351,1,139,1,0,4,347,1,0,1,345,1,0,1,30,1,831,1,0,4,373,1,489,1,430,1,237,1,0,3,115,1,896,1,0,1,305,1,266,1,664,1,0,1,521,1,0,1,34,1,29,1,0,2,829,1,131,1,497,1,539,1,0,1,862,1,468,1,0,4,8,1,632,1,752,1,876,1,352,1,599,1,553,1,0,2,372,1,0,2,46,1,0,1,92,1,0,2,728,1,403,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":0,\"ends\":\"wrap\"},{\"name\":\"alto\",\"rows\":1,\"y_axis\":null,\"cells\":[0,1,258,1,614,1,101,1,749,1,0,1,862,1,0,1,829,1,0,2,674,1,0,1,444,1,553,1,851,1,0,1,314,1,0,2,851,1,744,1,0,1,123,1,0,2,692,1,0,1,534,1,331,1,258,1,899,1,0,2,965,1,214,1,0,1,380,1,0,2,136,1,0,3,202,1,497,1,0,2,621,1,470,1,0,2,347,1,0,2,57,1,872,1,251,1,609,1,513,1,0,1,579,1,571,1,396,1,0,6,652,1,0,1,363,1,0,1,528,1,589,1,0,3,404,1,0,1,987,1,275,1,213,1,516,1,987,1,0,2,848,1,602,1,0,1,574,1,0,2,28,1,0,1,899,1,0,2,527,1,0,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":75,\"ends\":\"wrap\"},{\"name\":\"tenor\",\"rows\":1,\"y_axis\":null,\"cells\":[155,1,0,1,290,1,0,1,240,1,0,2,593,1,0,1,232,1,634,1,289,1,118,1,359,1,470,1,530,1,0,4,780,1,0,8,946,1,0,1,269,1,0,2,180,1,267,1,260,1,356,1,908,1,0,2,824,1,767,1,0,1,202,1,228,1,0,1,708,1,182,1,0,3,463,1,409,1,46,1,0,1,22,1,537,1,688,1,718,1,0,2,656,1,757,1,40,1,0,1,569,1,327,1,83,1,0,1,657,1,0,3,522,1,0,1,155,1,98,1,500,1,0,2,576,1,0,2,132,1,778,1,0,3,935,1,0,2,684,1,304,1,453,1,874,1,0,1,86,1,0,1,78,1,591,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":50,\"ends\":\"wrap\"},{\"name\":\"bass\",\"rows\":1,\"y_axis\":null,\"cells\":[149,1,0,2,392,1,90,1,512,1,887,1,0,1,715,1,901,1,0,1,992,1,733,1,0,7,833,1,20,1,0,2,761,1,136,1,0,2,417,1,360,1,0,7,316,1,0,5,897,1,522,1,448,1,994,1,823,1,0,1,88,1,0,1,532,1,188,1,182,1,753,1,0,2,91,1,64,1,0,1,643,1,0,1,959,1,0,2,490,1,0,1,472,1,53,1,0,6,412,1,630,1,0,1,796,1,0,3,501,1,297,1,56,1,0,5,941,1,0,1,182,1,72,1,770,1,0,3,309,1,0,1,895,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":25,\"ends\":\"wrap\"}]}" ],
                        [ "bgcolor", 0, 0, 0, 1 ],
                        [ "color", 1, 1, 1, 1 ],
                        [ "frame", 3 ],
                        [ "grid_color", 1, 1, 1, 0.12 ],
                        [ "grid_unit", 1000 ],
                        [ "hardness", 0.5 ],
                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                        [ "length", 30000 ],
                        [ "radius", 37.86977749493984 ],
                        [ "resolution", 300 ],
                        [ "show_grid", 0 ],
                        [ "show_name", 1 ],
                        [ "strength", 0.1 ],
                        [ "textcolor", 1, 1, 1, 0.55 ]
                    ],
                    "filename": "bachmcp.mask.1d.js",
                    "id": "obj-34",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 394.0, 328.0, 520.0, 112.0 ],
                    "textfile": {
                        "filename": "bachmcp.mask.1d.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"dims\":2,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"voice\",\"rows\":49,\"y_axis\":{\"name\":\"vowel\",\"unit\":\"\",\"low\":0,\"high\":4,\"log\":false,\"labels\":[\"A\",\"E\",\"I\",\"O\",\"U\"],\"per\":12,\"rows\":49},\"cells\":[0,130,1,1,4,1,8,1,16,1,29,1,46,1,67,1,95,1,128,1,167,1,211,1,254,1,299,1,343,1,384,1,423,1,457,1,488,1,514,1,536,1,553,1,568,1,580,1,588,1,595,1,601,1,604,1,606,2,604,1,601,1,595,1,587,1,578,1,566,1,552,1,533,1,511,1,484,1,449,1,405,1,354,1,300,1,244,1,188,1,138,1,98,1,69,1,50,1,33,1,20,1,10,1,2,1,0,545,1,1,6,1,13,1,23,1,42,1,67,1,97,1,134,1,177,1,224,1,274,1,326,1,377,1,423,1,467,1,506,1,540,1,567,1,590,1,609,1,625,1,639,1,652,1,663,1,674,1,684,1,693,1,699,1,703,1,705,1,707,1,706,1,705,1,703,1,699,1,693,1,685,1,676,1,665,1,652,1,635,1,615,1,592,1,563,1,526,1,481,1,431,1,376,1,320,1,263,1,210,1,166,1,131,1,100,1,73,1,49,1,27,1,11,1,3,1,0,540,1,1,6,1,15,1,27,1,52,1,89,1,132,1,179,1,232,1,288,1,341,1,394,1,442,1,485,1,525,1,560,1,590,1,616,1,638,1,657,1,673,1,687,1,701,1,716,1,729,1,742,1,754,1,767,1,778,1,787,1,793,1,797,1,801,1,803,1,804,1,802,1,799,1,795,1,789,1,780,1,769,1,756,1,741,1,724,1,705,1,685,1,660,1,629,1,593,1,551,1,503,1,450,1,394,1,338,1,284,1,233,1,188,1,144,1,103,1,67,1,39,1,19,1,6,1,0,536,1,1,5,1,19,1,42,1,74,1,114,1,164,1,218,1,275,1,333,1,390,1,441,1,486,1,529,1,565,1,597,1,624,1,647,1,668,1,688,1,705,1,721,1,737,1,752,1,765,1,776,1,791,1,806,1,819,1,830,1,840,1,850,1,858,1,863,1,867,1,870,1,872,2,871,1,868,1,863,1,856,1,847,1,838,1,828,1,815,1,801,1,785,1,768,1,748,1,722,1,691,1,655,1,613,1,567,1,516,1,464,1,410,1,353,1,298,1,244,1,187,1,130,1,80,1,43,1,18,1,4,1,0,531,3,1,13,1,28,1,48,1,76,1,111,1,154,1,202,1,257,1,318,1,379,1,435,1,486,1,531,1,572,1,606,1,634,1,658,1,680,1,698,1,715,1,730,1,745,1,757,1,770,1,784,1,797,1,810,1,821,1,831,1,841,1,851,1,859,1,867,1,874,1,881,1,886,1,890,1,891,1,892,2,891,2,889,1,887,1,883,1,879,1,874,1,867,1,860,1,850,1,838,1,824,1,808,1,788,1,763,1,734,1,700,1,662,1,619,1,570,1,519,1,463,1,403,1,339,1,270,1,200,1,136,1,82,1,43,1,19,1,7,1,2,1,0,519,1,1,3,1,6,1,11,1,19,1,30,1,45,1,65,1,90,1,120,1,151,1,184,1,220,1,259,1,306,1,357,1,408,1,455,1,503,1,549,1,587,1,620,1,649,1,675,1,698,1,717,1,732,1,746,1,759,1,770,1,780,1,790,1,801,1,813,1,823,1,832,1,840,1,847,1,853,1,858,1,862,1,868,1,873,1,878,1,882,1,885,1,887,1,888,3,887,1,888,1,891,1,894,1,897,1,899,1,898,1,897,1,894,1,889,1,881,1,872,1,862,1,849,1,832,1,812,1,788,1,759,1,724,1,686,1,643,1,595,1,539,1,476,1,410,1,337,1,259,1,182,1,117,1,68,1,35,1,18,1,8,1,2,1,0,512,3,1,7,1,13,1,24,1,39,1,58,1,83,1,111,1,143,1,176,1,213,1,252,1,292,1,333,1,373,1,413,1,454,1,492,1,527,1,561,1,594,1,625,1,652,1,676,1,700,1,722,1,742,1,756,1,769,1,781,1,792,1,800,1,807,1,815,1,822,1,828,1,833,1,840,1,847,1,853,1,857,1,861,1,863,2,862,1,861,1,862,1,863,1,866,1,869,1,872,1,874,4,875,1,878,1,883,1,891,1,899,1,906,1,910,1,913,1,914,1,911,1,907,1,902,1,895,1,885,1,873,1,859,1,841,1,820,1,794,1,764,1,729,1,687,1,639,1,582,1,517,1,446,1,367,1,283,1,203,1,134,1,80,1,48,1,26,1,11,1,3,1,0,506,1,2,4,1,10,1,19,1,31,1,50,1,75,1,104,1,139,1,179,1,222,1,269,1,318,1,368,1,417,1,463,1,508,1,552,1,593,1,630,1,662,1,690,1,713,1,733,1,750,1,765,1,779,1,791,1,800,1,807,1,814,1,821,1,828,1,833,1,838,1,844,1,849,1,853,1,857,1,859,1,862,1,864,1,866,2,865,1,861,1,856,1,851,1,848,1,845,2,846,1,850,1,855,1,861,1,865,1,866,2,865,2,867,1,874,1,881,1,891,1,901,1,911,1,918,1,923,1,924,1,923,1,920,1,915,1,908,1,899,1,887,1,875,1,859,1,840,1,817,1,790,1,757,1,716,1,664,1,600,1,525,1,445,1,363,1,278,1,198,1,130,1,83,1,50,1,25,1,8,1,1,1,0,497,2,1,5,1,10,1,17,1,25,1,33,1,42,1,51,1,61,1,73,1,88,1,104,1,123,1,150,1,182,1,217,1,260,1,307,1,354,1,399,1,444,1,485,1,527,1,570,1,611,1,651,1,690,1,724,1,753,1,777,1,797,1,813,1,825,1,835,1,842,1,849,1,855,1,859,1,861,2,859,1,858,2,859,1,861,1,863,1,867,1,871,1,874,1,876,2,874,1,870,1,865,1,858,1,849,1,841,1,836,1,835,1,839,1,846,1,854,1,862,1,870,1,875,1,877,1,878,1,876,1,874,2,877,1,883,1,891,1,901,1,912,1,921,1,929,1,932,1,934,1,933,1,930,1,924,1,917,1,908,1,898,1,886,1,872,1,856,1,835,1,808,1,773,1,727,1,667,1,593,1,510,1,422,1,332,1,245,1,171,1,113,1,71,1,36,1,11,1,1,1,0,469,4,1,8,1,13,1,15,8,13,1,11,1,8,1,4,1,1,1,0,2,1,1,3,1,5,1,8,1,11,1,15,1,20,1,28,1,36,1,46,1,60,1,75,1,92,1,110,1,131,1,152,1,172,1,190,1,210,1,233,1,257,1,281,1,311,1,345,1,379,1,413,1,449,1,485,1,520,1,556,1,592,1,629,1,667,1,704,1,737,1,768,1,795,1,817,1,836,1,852,1,863,1,871,1,878,1,885,1,892,1,897,1,900,1,903,2,901,1,896,1,890,1,883,1,876,1,871,1,867,1,868,1,870,1,873,1,877,1,880,1,879,1,876,1,871,1,865,1,857,1,850,1,845,2,848,1,854,1,862,1,870,1,876,1,881,1,884,1,886,2,885,2,887,1,891,1,896,1,905,1,914,1,924,1,932,1,937,1,940,1,941,1,939,1,936,1,931,1,924,1,916,1,907,1,897,1,885,1,869,1,847,1,818,1,777,1,722,1,653,1,569,1,474,1,371,1,274,1,196,1,133,1,82,1,40,1,12,1,1,1,0,405,8,1,32,1,73,1,120,1,167,1,205,1,234,1,250,1,251,1,255,1,264,1,287,1,312,1,332,1,349,1,358,1,365,2,362,1,357,1,348,1,342,1,335,1,332,2,331,1,332,1,331,3,330,1,331,1,329,1,328,1,322,1,313,1,297,1,272,1,242,1,203,1,164,1,129,1,103,1,86,1,72,1,57,1,45,1,33,1,26,1,25,1,24,1,26,1,27,1,33,1,41,1,57,1,83,1,113,1,146,1,179,1,212,1,248,1,281,1,312,1,338,1,359,1,378,1,393,1,409,1,422,1,433,1,445,1,459,1,469,1,467,1,443,1,403,1,346,1,282,1,218,1,161,1,114,1,84,1,69,1,72,1,77,1,88,1,107,1,128,1,149,1,171,1,196,1,224,1,255,1,286,1,315,1,341,1,365,1,386,1,406,1,427,1,448,1,469,1,489,1,512,1,539,1,564,1,588,1,615,1,644,1,672,1,699,1,726,1,754,1,782,1,807,1,829,1,849,1,866,1,879,1,888,1,896,1,902,1,907,1,911,1,915,1,920,1,924,1,928,1,930,1,931,1,930,1,925,1,916,1,905,1,892,1,879,1,868,1,862,1,861,1,866,1,873,1,881,1,887,1,890,2,886,1,881,1,875,1,870,1,866,1,864,2,866,1,869,1,875,1,879,1,882,1,885,1,886,1,887,1,889,1,891,1,896,1,901,1,909,1,917,1,926,1,934,1,939,1,943,1,945,2,943,1,939,1,935,1,931,1,925,1,918,1,909,1,896,1,879,1,854,1,819,1,769,1,703,1,621,1,523,1,413,1,303,1,210,1,139,1,84,1,40,1,12,1,1,1,0,404,177,1,310,1,452,1,576,1,685,1,767,1,824,1,867,1,899,1,922,1,938,1,948,1,952,1,953,1,954,1,953,2,952,1,951,1,950,1,949,2,948,1,946,1,944,1,943,1,942,2,941,4,940,2,939,1,937,1,935,1,933,1,930,1,928,1,926,1,924,1,922,1,918,1,915,1,912,4,909,1,904,1,897,1,888,1,878,1,870,1,864,1,860,2,861,1,863,1,865,1,867,1,871,1,874,1,875,1,877,2,879,1,881,1,885,1,889,1,892,1,897,1,899,2,896,1,889,1,885,1,881,1,876,1,865,1,843,1,813,1,774,1,739,1,703,1,668,1,634,1,602,1,575,1,557,1,544,1,538,1,545,1,569,1,607,1,644,1,671,1,685,1,688,1,685,1,678,1,674,1,675,1,683,1,698,1,719,1,739,1,758,1,776,1,794,1,810,1,826,1,841,1,855,1,868,1,880,1,890,1,899,1,906,1,912,1,917,1,921,1,923,1,925,1,927,1,930,1,933,1,937,1,939,1,941,2,940,1,936,1,929,1,918,1,904,1,886,1,868,1,855,1,849,1,851,1,861,1,875,1,889,1,899,1,905,1,908,1,907,1,904,1,900,1,895,1,891,1,887,1,885,1,886,1,889,1,892,1,895,1,897,1,899,1,900,1,903,1,907,1,911,1,916,1,923,1,930,1,936,1,941,1,944,1,946,1,948,3,947,1,944,1,942,1,938,1,932,1,924,1,913,1,898,1,877,1,847,1,803,1,745,1,669,1,573,1,461,1,346,1,239,1,154,1,88,1,40,1,12,1,1,1,0,404,411,1,568,1,696,1,795,1,864,1,911,1,940,1,958,1,970,1,976,1,981,1,984,1,987,1,988,1,990,1,991,3,990,3,989,2,988,2,987,1,986,1,985,1,984,1,983,3,984,2,985,2,986,2,987,2,988,3,989,5,988,2,986,1,984,1,982,1,979,1,977,1,973,1,970,1,968,1,966,1,965,1,966,2,967,1,968,1,969,1,970,1,972,1,974,1,975,1,976,1,978,1,979,1,981,1,982,1,984,2,985,3,983,1,979,1,972,1,963,1,952,1,941,1,927,1,910,1,889,1,867,1,855,1,853,1,856,1,859,1,861,1,862,1,860,1,858,1,853,1,849,1,844,1,837,1,828,1,818,1,810,1,806,1,812,1,823,1,840,1,856,1,870,1,883,1,893,1,902,1,909,1,914,1,919,1,923,1,927,1,929,1,931,1,932,2,933,2,932,1,931,3,933,1,935,1,936,1,937,1,936,1,932,1,926,1,916,1,902,1,884,1,864,1,847,1,837,1,835,1,843,1,857,1,874,1,889,1,901,1,908,1,912,1,913,1,912,1,909,1,906,1,904,1,903,1,904,1,908,1,912,1,915,1,917,1,918,1,920,1,921,1,924,1,928,1,932,1,937,1,942,1,947,1,950,1,952,1,953,3,952,1,951,1,950,1,948,1,945,1,939,1,932,1,921,1,907,1,888,1,861,1,824,1,774,1,709,1,627,1,525,1,412,1,300,1,196,1,108,1,49,1,14,1,1,1,0,404,388,1,530,1,648,1,743,1,820,1,878,1,919,1,945,1,960,1,968,1,973,1,976,1,979,1,981,1,982,1,983,3,982,1,983,9,982,2,980,1,979,1,978,1,976,1,975,2,976,1,978,1,979,1,980,1,981,1,982,1,983,1,984,1,985,2,986,3,985,1,983,1,981,1,979,1,977,1,975,1,972,1,969,1,968,1,967,1,969,1,971,1,973,1,975,1,977,1,978,1,980,1,981,1,982,2,983,2,984,1,985,1,986,5,985,1,983,1,981,1,978,1,973,1,968,1,962,1,952,1,939,1,925,1,911,1,902,1,896,1,891,1,888,1,885,1,884,1,885,2,884,1,880,1,875,1,868,1,859,1,850,1,843,1,842,1,850,1,863,1,879,1,892,1,904,1,913,1,921,1,927,1,931,1,935,1,938,1,941,1,943,1,944,3,943,1,940,1,936,1,931,1,926,1,921,1,917,1,915,2,914,1,913,2,910,1,904,1,895,1,884,1,869,1,852,1,837,1,826,1,820,1,823,1,832,1,845,1,859,1,873,1,885,1,894,1,900,1,903,1,905,2,907,1,908,1,911,1,915,1,919,1,923,1,926,1,929,1,930,1,932,1,934,1,937,1,940,1,944,1,949,1,953,1,956,1,958,1,959,3,958,1,956,1,954,1,952,1,948,1,943,1,934,1,924,1,910,1,891,1,866,1,834,1,794,1,742,1,676,1,591,1,491,1,382,1,268,1,160,1,74,1,22,1,3,1,0,404,151,1,264,1,377,1,467,1,534,1,575,1,599,1,617,1,633,1,654,1,674,1,699,1,721,1,739,1,752,1,759,1,767,1,771,1,779,1,789,1,800,1,812,1,820,1,826,1,831,1,834,1,838,1,839,1,842,1,841,1,840,2,837,2,835,1,833,1,831,1,828,3,830,1,832,1,834,1,835,1,834,2,836,2,835,1,832,1,826,1,819,1,808,1,798,1,786,1,779,2,788,1,807,1,829,1,850,1,868,1,884,1,898,1,909,1,918,1,924,4,926,1,928,1,929,2,928,1,926,1,925,1,927,1,928,2,925,1,918,1,906,1,890,1,870,1,848,1,825,1,803,1,786,1,781,1,782,1,788,1,795,1,804,1,811,1,817,1,822,1,824,1,823,1,820,1,818,1,819,1,824,1,834,1,848,1,864,1,879,1,892,1,904,1,913,1,921,1,926,1,930,1,933,1,936,1,939,1,942,1,945,1,947,1,949,1,950,2,949,1,946,1,941,1,934,1,926,1,918,1,910,1,903,1,896,1,890,1,884,1,878,1,871,1,862,1,853,1,846,1,838,1,831,1,826,1,823,1,821,1,820,2,825,1,833,1,845,1,858,1,869,1,878,1,886,1,893,1,899,1,905,1,910,1,914,1,919,1,924,1,928,1,931,1,934,1,937,1,939,1,941,1,944,1,947,1,951,1,955,1,959,1,962,1,963,1,964,2,962,1,960,1,957,1,953,1,949,1,942,1,934,1,923,1,908,1,890,1,866,1,837,1,804,1,764,1,714,1,648,1,565,1,466,1,354,1,236,1,129,1,51,1,11,1,0,405,3,1,22,1,62,1,114,1,167,1,216,1,253,1,282,1,303,1,319,1,333,1,341,1,346,1,347,2,348,1,349,3,350,1,362,1,387,1,427,1,473,1,518,1,554,1,581,1,595,1,604,1,606,1,604,1,600,1,591,1,586,1,576,1,568,1,557,1,544,1,532,1,519,1,510,1,497,1,488,1,484,1,479,2,478,3,475,2,471,1,470,1,466,1,460,1,466,1,483,1,520,1,558,1,598,1,633,1,665,1,691,1,712,1,722,1,723,1,709,1,688,1,671,1,660,1,652,1,646,1,641,1,635,1,630,1,627,1,639,1,652,1,666,1,670,1,676,1,677,1,678,1,677,1,671,1,652,1,620,1,577,1,539,1,510,1,504,1,516,1,540,1,573,1,611,1,651,1,687,1,718,1,745,1,770,1,790,1,808,1,826,1,843,1,859,1,874,1,887,1,899,1,908,1,914,1,919,1,922,1,925,1,926,1,928,1,931,1,935,1,939,1,943,1,947,1,950,1,953,1,954,1,953,1,950,1,945,1,938,1,930,1,921,1,910,1,899,1,887,1,876,1,864,1,852,1,843,1,838,1,836,2,835,1,832,1,826,1,819,1,808,1,798,1,795,1,799,1,808,1,823,1,839,1,856,1,871,1,884,1,893,1,902,1,908,1,914,1,920,1,925,1,930,1,934,1,937,1,940,1,942,1,944,1,946,1,949,1,954,1,958,1,961,1,964,1,966,1,965,1,964,1,961,1,958,1,953,1,947,1,940,1,930,1,918,1,903,1,884,1,862,1,836,1,807,1,776,1,738,1,690,1,624,1,538,1,434,1,317,1,202,1,106,1,41,1,9,1,0,411,3,1,6,1,7,16,16,1,47,1,91,1,143,1,194,1,240,1,275,1,301,1,320,1,334,1,345,1,352,1,356,1,358,1,357,2,356,1,355,1,353,1,350,1,345,1,338,1,329,1,321,1,309,1,295,1,276,1,252,1,227,1,199,1,172,1,144,1,124,1,119,1,135,1,159,1,186,1,209,1,220,1,217,1,199,1,173,1,144,1,112,1,81,1,63,1,68,1,91,1,130,1,181,1,236,1,292,1,348,1,403,1,453,1,489,1,503,1,496,1,478,1,451,1,412,1,378,1,355,1,341,1,336,1,355,1,395,1,442,1,488,1,534,1,577,1,616,1,651,1,684,1,712,1,737,1,760,1,782,1,803,1,821,1,839,1,855,1,868,1,879,1,888,1,894,1,900,1,903,1,906,1,908,1,910,1,914,1,919,1,925,1,931,1,938,1,943,1,947,1,950,1,951,1,949,1,946,1,941,1,935,1,927,1,918,1,909,1,899,1,888,1,879,1,871,1,865,1,860,1,857,1,853,1,847,1,838,1,825,1,807,1,787,1,771,1,761,1,762,1,773,1,793,1,817,1,841,1,861,1,877,1,889,1,898,1,906,1,913,1,920,1,925,1,930,1,935,1,938,1,940,1,941,1,943,1,945,1,949,1,953,1,956,1,960,1,962,1,963,1,962,1,960,1,956,1,951,1,944,1,936,1,925,1,912,1,897,1,877,1,855,1,832,1,809,1,785,1,757,1,719,1,666,1,592,1,498,1,390,1,277,1,170,1,89,1,36,1,11,1,1,1,0,433,1,1,5,1,10,1,13,1,14,1,13,7,12,1,11,1,10,1,9,1,6,1,5,1,2,1,0,27,10,1,35,1,73,1,124,1,169,1,198,1,210,2,200,1,191,1,182,1,184,1,195,1,221,1,254,1,290,1,329,1,370,1,412,1,455,1,498,1,539,1,578,1,614,1,648,1,679,1,708,1,736,1,762,1,785,1,804,1,822,1,837,1,849,1,858,1,865,1,871,1,876,1,880,1,882,1,886,1,893,1,900,1,908,1,916,1,924,1,930,1,934,1,936,2,934,1,932,1,928,1,924,1,919,1,913,1,908,1,902,1,897,1,892,1,887,1,882,1,876,1,868,1,856,1,839,1,817,1,792,1,768,1,747,1,734,1,735,1,752,1,778,1,808,1,834,1,855,1,872,1,887,1,898,1,908,1,915,1,923,1,929,1,934,1,937,1,939,1,940,2,941,1,943,1,945,1,948,1,952,1,954,1,956,2,955,1,952,1,946,1,939,1,930,1,918,1,904,1,887,1,870,1,851,1,832,1,814,1,796,1,774,1,742,1,696,1,635,1,555,1,455,1,344,1,236,1,143,1,76,1,33,1,10,1,1,1,0,482,2,1,6,1,10,1,14,1,20,1,27,1,33,1,41,1,51,1,65,1,81,1,99,1,120,1,145,1,172,1,202,1,237,1,279,1,324,1,370,1,416,1,463,1,506,1,550,1,592,1,632,1,669,1,702,1,731,1,755,1,776,1,794,1,809,1,820,1,828,1,836,1,841,1,846,1,852,1,861,1,872,1,883,1,894,1,903,1,911,1,917,1,920,1,921,1,920,1,918,1,915,1,912,1,909,1,907,1,904,1,901,1,896,1,891,1,885,1,875,1,862,1,847,1,827,1,803,1,779,1,757,1,742,1,737,1,745,1,763,1,789,1,815,1,842,1,865,1,884,1,899,1,912,1,922,1,930,1,937,1,941,1,944,1,946,3,945,1,944,1,945,1,946,1,947,1,949,1,951,1,952,1,951,1,949,1,945,1,938,1,928,1,915,1,900,1,882,1,865,1,848,1,834,1,821,1,808,1,790,1,763,1,725,1,672,1,602,1,515,1,412,1,302,1,202,1,122,1,64,1,28,1,7,1,0,494,2,1,6,1,12,1,21,1,34,1,51,1,72,1,95,1,125,1,161,1,201,1,246,1,294,1,345,1,400,1,457,1,514,1,565,1,613,1,655,1,689,1,718,1,743,1,762,1,777,1,788,1,797,1,807,1,819,1,833,1,848,1,863,1,878,1,889,1,898,1,903,1,906,2,903,1,901,1,899,1,898,1,896,1,894,1,891,1,886,1,879,1,868,1,856,1,842,1,827,1,811,1,796,1,783,1,775,2,781,1,791,1,807,1,829,1,853,1,875,1,893,1,909,1,923,1,935,1,943,1,950,1,954,1,957,1,958,1,959,1,958,1,956,1,954,1,953,1,952,3,953,1,954,1,955,1,954,1,950,1,945,1,936,1,924,1,910,1,893,1,876,1,861,1,848,1,835,1,822,1,804,1,781,1,749,1,705,1,646,1,570,1,478,1,374,1,270,1,178,1,102,1,49,1,18,1,3,1,0,174,2,1,5,1,9,1,12,1,16,1,19,1,21,1,22,2,21,1,19,1,16,1,13,1,9,1,6,1,2,1,0,310,1,1,5,1,12,1,23,1,39,1,63,1,94,1,132,1,178,1,233,1,293,1,356,1,420,1,481,1,537,1,588,1,633,1,670,1,700,1,723,1,740,1,755,1,771,1,789,1,808,1,827,1,844,1,858,1,870,1,876,1,879,1,880,3,879,1,878,1,876,1,873,1,867,1,858,1,847,1,835,1,824,1,813,1,804,1,800,2,802,1,806,1,815,1,827,1,840,1,853,1,867,1,881,1,896,1,911,1,924,1,936,1,945,1,953,1,958,1,962,1,964,1,965,2,963,1,962,1,960,1,957,1,956,1,955,1,956,1,957,3,956,1,952,1,946,1,936,1,924,1,911,1,897,1,884,1,872,1,860,1,846,1,827,1,804,1,774,1,735,1,686,1,622,1,542,1,447,1,344,1,244,1,155,1,83,1,33,1,8,1,1,1,0,161,2,1,4,1,7,1,12,1,17,1,22,1,27,1,33,1,38,1,46,1,56,1,67,1,79,1,91,1,103,1,116,1,126,1,133,1,138,1,140,1,141,1,137,1,131,1,124,1,116,1,105,1,95,1,86,1,78,1,70,1,63,1,58,2,57,3,58,1,57,3,58,1,57,1,56,1,55,1,54,1,53,1,50,1,48,1,46,1,44,1,42,1,40,1,38,1,36,1,34,1,32,1,31,1,28,1,25,1,23,1,20,1,16,1,14,1,13,1,11,1,10,4,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,1,10,3,9,4,8,2,7,1,5,1,4,1,3,1,2,1,1,3,0,6,1,7,0,207,1,1,3,1,9,1,19,1,36,1,63,1,97,1,141,1,194,1,255,1,320,1,384,1,446,1,502,1,553,1,594,1,627,1,655,1,682,1,711,1,738,1,764,1,786,1,805,1,819,1,829,1,836,1,838,1,840,1,841,1,840,1,838,1,833,1,825,1,815,1,804,1,793,1,783,1,775,1,773,1,776,1,783,1,792,1,804,1,817,1,829,1,840,1,851,1,860,1,869,1,880,1,893,1,907,1,920,1,932,1,943,1,951,1,957,1,960,1,962,3,960,1,958,1,955,1,953,1,952,1,953,1,954,1,955,1,956,2,954,1,949,1,943,1,934,1,925,1,916,1,907,1,898,1,887,1,874,1,857,1,834,1,805,1,768,1,724,1,672,1,605,1,521,1,422,1,317,1,219,1,134,1,63,1,19,1,2,1,0,157,4,1,12,1,21,1,34,1,49,1,66,1,82,1,98,1,115,1,130,1,145,1,162,1,184,1,209,1,235,1,262,1,290,1,316,1,338,1,357,1,373,1,386,1,395,1,401,1,404,2,400,1,393,1,384,1,372,1,357,1,341,1,324,1,307,1,293,1,283,1,275,1,268,1,264,1,262,1,259,1,257,1,253,1,249,1,247,1,246,1,243,1,242,1,243,2,245,1,248,1,250,1,251,1,253,1,256,2,255,1,254,2,253,1,250,1,248,1,246,1,243,1,239,1,235,1,231,1,224,1,217,1,212,1,207,1,201,1,194,1,189,1,184,1,178,1,173,1,168,1,164,1,158,1,153,1,149,1,146,1,141,1,137,1,136,1,135,1,134,1,133,1,135,1,136,2,134,3,132,1,131,1,130,3,129,2,130,2,129,2,130,2,128,1,129,2,128,1,126,1,124,1,123,1,121,1,118,1,114,1,112,1,109,1,105,1,102,1,100,1,99,2,101,1,105,1,110,1,114,1,119,1,123,1,124,1,123,1,119,1,112,1,101,1,90,1,77,1,64,1,51,1,40,1,29,1,21,1,14,1,9,1,5,1,1,1,0,205,2,1,7,1,19,1,38,1,67,1,107,1,156,1,211,1,269,1,326,1,378,1,425,1,467,1,510,1,554,1,598,1,638,1,673,1,703,1,727,1,745,1,758,1,766,1,769,2,767,1,761,1,753,1,741,1,730,1,720,1,713,1,712,1,715,1,723,1,736,1,751,1,769,1,785,1,799,1,812,1,821,1,828,1,835,1,846,1,860,1,877,1,894,1,910,1,923,1,934,1,942,1,947,1,949,1,950,2,949,1,947,1,945,1,943,1,942,2,943,1,946,1,948,1,950,2,948,1,944,1,939,1,932,1,926,1,920,1,913,1,906,1,895,1,880,1,861,1,836,1,803,1,764,1,718,1,662,1,591,1,501,1,400,1,292,1,191,1,108,1,45,1,11,1,0,153,1,1,5,1,16,1,32,1,51,1,73,1,99,1,126,1,154,1,182,1,210,1,237,1,261,1,286,1,315,1,349,1,386,1,428,1,469,1,507,1,542,1,574,1,601,1,621,1,638,1,652,1,663,1,672,1,677,1,681,1,684,1,685,1,682,1,678,1,671,1,662,1,649,1,636,1,622,1,609,1,597,1,590,1,584,1,581,1,578,1,576,1,574,1,570,1,566,1,562,1,558,1,555,1,554,1,553,1,552,1,553,1,555,1,557,1,559,1,562,1,567,1,571,1,574,1,578,1,583,1,587,1,589,1,592,1,595,1,597,1,598,2,597,1,595,1,591,1,586,1,582,1,577,1,570,1,563,1,556,1,549,1,539,1,529,1,520,1,511,1,501,1,490,1,479,1,470,1,461,1,450,1,440,1,429,1,417,1,406,1,396,1,387,1,375,1,364,1,355,1,346,1,336,1,327,1,321,1,317,1,312,1,308,1,306,2,305,1,304,2,305,1,306,1,305,2,308,1,309,1,311,1,314,1,321,1,327,1,333,1,341,1,352,1,364,1,376,1,390,1,405,1,419,1,432,1,443,1,450,1,453,1,450,1,443,1,432,1,414,1,391,1,363,1,332,1,297,1,258,1,218,1,178,1,141,1,108,1,80,1,56,1,38,1,25,1,16,1,8,1,2,1,0,207,1,1,7,1,20,1,41,1,70,1,104,1,141,1,180,1,220,1,263,1,313,1,366,1,420,1,472,1,518,1,558,1,590,1,614,1,632,1,642,1,645,1,642,1,636,1,627,1,618,1,610,1,606,1,607,1,614,1,628,1,648,1,671,1,694,1,716,1,736,1,752,1,764,1,773,1,781,1,794,1,811,1,833,1,854,1,874,1,891,1,905,1,914,1,919,1,923,1,925,1,926,2,925,1,923,1,920,1,918,2,920,1,924,1,930,1,934,1,938,1,939,1,938,1,936,1,932,1,928,1,923,1,918,1,913,1,905,1,894,1,879,1,858,1,833,1,802,1,762,1,714,1,656,1,579,1,483,1,375,1,263,1,161,1,81,1,30,1,7,1,1,1,0,149,1,1,7,1,18,1,38,1,65,1,97,1,136,1,181,1,227,1,275,1,323,1,372,1,419,1,463,1,507,1,556,1,607,1,657,1,705,1,746,1,780,1,808,1,830,1,846,1,857,1,867,1,874,1,881,1,886,1,891,1,895,1,899,1,902,1,905,1,907,1,908,1,907,1,905,1,902,1,897,1,891,1,885,1,880,1,875,1,872,1,870,1,868,1,866,1,864,1,861,1,858,1,856,1,854,1,851,1,848,1,846,2,845,1,844,3,845,2,846,1,848,1,850,1,851,1,852,1,854,1,856,1,857,1,858,1,859,1,860,1,861,1,862,1,863,1,864,2,863,1,862,1,861,1,859,1,856,1,852,1,850,1,846,1,841,1,836,1,831,1,824,1,816,1,807,1,797,1,785,1,772,1,758,1,744,1,729,1,713,1,698,1,684,1,668,1,652,1,637,1,624,1,610,1,596,1,585,1,577,1,569,1,563,1,560,1,558,1,557,2,558,1,560,1,563,1,567,1,573,1,582,1,590,1,597,1,608,1,619,1,628,1,638,1,652,1,667,1,679,1,691,1,703,1,712,1,717,1,718,1,717,1,711,1,701,1,686,1,668,1,646,1,619,1,587,1,551,1,508,1,461,1,408,1,352,1,294,1,236,1,183,1,136,1,97,1,67,1,47,1,30,1,16,1,6,1,1,1,0,208,1,1,3,1,10,1,20,1,32,1,45,1,65,1,93,1,129,1,176,1,227,1,276,1,323,1,366,1,401,1,428,1,448,1,461,1,467,2,463,1,458,1,453,1,455,1,464,1,479,1,501,1,527,1,558,1,590,1,619,1,642,1,662,1,678,1,692,1,709,1,733,1,759,1,786,1,811,1,832,1,847,1,857,1,864,1,870,1,875,1,878,1,880,1,881,1,880,1,878,1,875,2,878,1,886,1,897,1,907,1,915,1,921,1,924,1,925,1,924,1,922,1,919,1,917,1,914,1,910,1,902,1,891,1,876,1,858,1,836,1,807,1,771,1,726,1,666,1,586,1,485,1,368,1,246,1,139,1,62,1,19,1,3,1,0,148,3,1,11,1,29,1,58,1,97,1,144,1,200,1,264,1,332,1,402,1,471,1,538,1,602,1,660,1,714,1,764,1,810,1,851,1,884,1,911,1,931,1,945,1,956,1,962,1,967,1,970,1,972,1,973,1,975,1,976,1,978,1,979,1,980,1,981,1,982,1,983,4,982,1,981,1,980,1,979,1,978,1,976,2,975,3,974,2,973,3,972,2,971,2,970,3,969,2,968,1,967,1,966,1,965,1,964,1,963,1,962,1,961,1,960,1,959,4,960,1,961,3,962,4,961,2,960,1,959,1,958,1,956,1,954,1,952,1,949,1,946,1,941,1,937,1,931,1,925,1,918,1,911,1,905,1,897,1,889,1,882,1,875,1,866,1,858,1,850,1,842,1,834,1,827,1,822,1,817,1,814,1,811,1,810,1,809,1,810,1,812,1,814,1,816,1,818,1,820,1,822,1,824,1,825,1,826,1,830,1,835,1,840,1,845,1,851,1,856,1,860,1,862,1,864,1,863,1,862,1,859,1,854,1,848,1,841,1,831,1,818,1,802,1,780,1,752,1,716,1,670,1,615,1,550,1,479,1,402,1,325,1,253,1,190,1,138,1,101,1,70,1,44,1,27,1,16,1,8,1,2,1,0,211,1,1,3,1,6,1,14,1,32,1,59,1,91,1,124,1,158,1,190,1,218,1,241,1,259,1,270,1,276,1,277,1,274,1,273,1,276,1,284,1,300,1,323,1,352,1,383,1,417,1,451,1,482,1,510,1,535,1,562,1,590,1,621,1,654,1,684,1,709,1,728,1,742,1,749,1,757,1,765,1,773,1,779,1,784,1,789,1,793,1,796,1,799,1,808,1,823,1,840,1,860,1,877,1,889,1,898,1,904,1,907,1,909,1,910,1,911,1,912,1,911,1,907,1,901,1,892,1,881,1,867,1,850,1,829,1,801,1,762,1,706,1,628,1,527,1,405,1,274,1,153,1,65,1,14,1,0,147,1,1,12,1,31,1,62,1,106,1,164,1,235,1,315,1,400,1,484,1,565,1,639,1,705,1,762,1,813,1,854,1,888,1,916,1,939,1,956,1,968,1,977,1,983,1,987,1,989,1,991,1,992,1,993,3,994,3,995,3,996,6,995,3,994,16,993,3,992,2,991,1,990,1,989,2,988,1,987,1,986,2,985,10,984,3,983,2,982,2,981,1,980,1,978,1,977,1,975,1,973,1,970,1,968,1,965,1,962,1,959,1,956,1,953,1,949,1,946,1,943,1,939,1,935,1,931,1,928,1,925,1,921,1,920,1,919,3,920,1,921,1,922,1,923,3,922,1,920,1,919,1,918,1,919,1,921,1,923,1,927,1,932,1,935,1,938,1,940,1,942,2,941,2,940,1,938,1,935,1,932,1,927,1,921,1,912,1,901,1,885,1,864,1,836,1,798,1,749,1,684,1,608,1,526,1,441,1,352,1,270,1,204,1,153,1,109,1,73,1,47,1,32,1,19,1,9,1,2,1,0,215,5,1,15,1,29,1,45,1,60,1,75,1,89,1,101,1,110,1,116,1,119,1,118,1,115,1,113,1,115,1,120,1,132,1,151,1,176,1,203,1,231,1,260,1,288,1,317,1,348,1,382,1,415,1,444,1,469,1,491,1,506,1,514,1,519,1,529,1,544,1,562,1,580,1,597,1,613,1,632,1,650,1,671,1,699,1,733,1,768,1,801,1,829,1,851,1,869,1,882,1,891,1,898,1,904,1,908,1,910,1,909,1,907,1,903,1,897,1,891,1,883,1,873,1,860,1,841,1,811,1,764,1,696,1,605,1,490,1,359,1,225,1,114,1,43,1,11,1,1,1,0,144,5,1,21,1,47,1,84,1,140,1,218,1,309,1,402,1,495,1,586,1,668,1,737,1,795,1,843,1,881,1,910,1,932,1,950,1,964,1,974,1,981,1,986,1,990,1,993,1,994,1,995,1,996,2,997,5,998,25,997,6,996,2,995,2,994,3,993,2,992,3,991,3,990,5,989,4,988,2,987,1,986,1,985,2,983,1,982,1,981,1,979,1,977,1,975,1,973,1,971,1,969,1,967,1,965,1,963,1,962,1,960,1,958,1,956,1,954,1,953,1,952,4,953,1,954,2,955,1,954,3,953,1,952,1,953,1,954,1,955,1,958,1,961,1,964,1,967,1,969,1,971,1,972,1,973,3,972,1,971,1,969,1,967,1,964,1,961,1,957,1,952,1,945,1,936,1,924,1,907,1,883,1,851,1,806,1,747,1,673,1,590,1,498,1,403,1,316,1,241,1,179,1,127,1,87,1,58,1,38,1,24,1,11,1,3,1,0,217,2,1,5,1,10,1,14,1,18,1,22,1,25,1,27,1,28,2,27,1,24,1,22,1,21,1,22,1,25,1,30,1,41,1,57,1,73,1,88,1,103,1,119,1,134,1,150,1,168,1,185,1,200,1,210,1,219,1,228,1,244,1,266,1,295,1,327,1,357,1,386,1,416,1,450,1,494,1,550,1,610,1,672,1,729,1,778,1,816,1,846,1,867,1,881,1,893,1,900,1,905,1,908,1,909,3,907,1,905,1,902,1,897,1,889,1,876,1,855,1,821,1,770,1,698,1,601,1,482,1,350,1,221,1,119,1,53,1,18,1,4,1,0,142,6,1,20,1,47,1,85,1,147,1,235,1,334,1,435,1,539,1,636,1,718,1,783,1,836,1,877,1,909,1,932,1,949,1,961,1,971,1,979,1,984,1,988,1,991,1,994,1,995,1,996,1,997,2,998,33,997,3,996,3,995,3,994,3,993,3,992,3,991,5,990,4,989,3,988,1,987,1,986,1,985,1,984,1,983,1,982,1,980,1,979,1,977,1,976,1,974,1,973,1,972,1,970,1,969,1,968,1,967,1,965,2,964,2,963,1,964,2,965,2,966,4,967,2,968,1,969,1,970,1,972,1,974,1,976,1,978,1,980,1,981,1,982,1,983,4,982,1,981,1,980,1,978,1,976,1,974,1,971,1,968,1,963,1,957,1,950,1,939,1,923,1,901,1,870,1,827,1,770,1,698,1,614,1,521,1,428,1,338,1,256,1,187,1,127,1,80,1,50,1,32,1,18,1,7,1,1,1,0,233,1,1,2,1,3,1,4,1,5,1,6,1,7,1,12,1,18,1,26,1,33,1,41,1,51,1,62,1,77,1,93,1,112,1,135,1,157,1,178,1,198,1,223,1,262,1,322,1,403,1,495,1,586,1,670,1,739,1,792,1,830,1,857,1,875,1,888,1,897,1,904,1,910,1,913,1,916,1,918,1,920,2,919,1,917,1,912,1,904,1,890,1,869,1,836,1,786,1,715,1,621,1,503,1,374,1,247,1,143,1,74,1,34,1,12,1,2,1,0,139,4,1,13,1,30,1,59,1,115,1,202,1,303,1,412,1,526,1,632,1,722,1,792,1,845,1,885,1,914,1,935,1,950,1,962,1,970,1,977,1,982,1,986,1,989,1,992,1,994,1,995,1,996,2,997,31,996,3,995,2,994,2,993,2,992,3,991,2,990,2,989,2,988,3,987,3,988,6,987,2,986,1,985,1,984,1,983,1,982,1,981,1,979,1,978,1,977,1,975,1,974,1,972,1,971,1,970,1,968,1,967,1,966,1,964,2,963,3,964,1,965,1,966,1,967,1,968,1,970,1,971,2,972,1,973,1,974,2,975,1,976,2,977,1,978,1,979,1,980,1,982,1,983,1,984,2,985,2,984,2,983,1,982,1,981,1,979,1,978,1,975,1,972,1,967,1,961,1,952,1,941,1,925,1,903,1,872,1,831,1,778,1,712,1,632,1,539,1,439,1,342,1,252,1,171,1,104,1,55,1,30,1,16,1,6,1,0,244,2,1,5,1,9,1,12,1,15,1,19,1,26,1,33,1,42,1,50,1,59,1,70,1,88,1,125,1,194,1,289,1,404,1,521,1,623,1,708,1,773,1,818,1,850,1,872,1,887,1,899,1,908,1,916,1,921,1,926,1,929,1,931,1,933,2,932,1,930,1,925,1,917,1,904,1,884,1,852,1,806,1,740,1,653,1,544,1,423,1,300,1,193,1,110,1,59,1,30,1,12,1,2,1,0,137,4,1,13,1,26,1,57,1,125,1,221,1,333,1,453,1,571,1,678,1,762,1,825,1,871,1,903,1,926,1,942,1,954,1,963,1,969,1,975,1,980,1,984,1,987,1,989,1,991,1,992,1,993,1,994,6,993,3,992,4,993,15,992,3,991,1,990,2,989,1,987,1,986,1,985,1,983,1,982,1,981,1,980,1,979,1,978,1,977,1,975,1,974,1,972,1,971,1,969,3,968,1,969,1,970,1,971,1,972,1,973,1,975,4,974,1,973,1,972,1,971,1,969,1,968,1,966,1,964,1,963,1,961,1,959,1,957,1,955,1,953,1,952,1,950,1,948,4,949,1,950,1,953,1,955,1,957,1,960,1,962,1,964,1,966,1,968,1,969,1,970,2,971,2,970,2,969,4,970,1,971,1,973,1,975,1,976,1,977,1,978,1,979,2,980,2,979,2,977,1,975,1,972,1,968,1,963,1,956,1,947,1,936,1,921,1,900,1,871,1,834,1,783,1,719,1,637,1,539,1,429,1,323,1,224,1,134,1,64,1,26,1,8,1,1,1,0,253,3,1,6,1,10,1,14,1,23,1,51,1,110,1,209,1,331,1,458,1,577,1,675,1,752,1,808,1,846,1,873,1,891,1,905,1,915,1,923,1,930,1,934,1,938,1,941,1,942,1,943,2,941,1,939,1,934,1,926,1,914,1,895,1,867,1,827,1,771,1,698,1,605,1,497,1,379,1,264,1,167,1,97,1,57,1,29,1,12,1,2,1,0,135,1,1,6,1,18,1,52,1,118,1,216,1,340,1,467,1,587,1,690,1,769,1,826,1,868,1,897,1,918,1,932,1,943,1,951,1,957,1,963,1,968,1,972,1,975,1,977,1,979,1,980,1,981,1,980,1,979,1,977,1,975,1,972,1,969,1,967,1,965,1,964,2,965,1,966,1,967,1,968,1,970,2,971,11,970,2,969,1,968,1,966,1,963,1,960,1,956,1,952,1,947,1,943,1,938,1,933,1,929,1,924,1,920,1,915,1,909,1,903,1,898,1,893,1,890,1,887,2,888,1,891,1,895,1,900,1,905,1,910,1,914,1,916,1,917,2,916,1,914,1,912,1,910,1,908,1,906,1,904,1,903,1,901,1,900,1,898,1,896,1,895,1,894,1,893,1,894,1,895,1,898,1,902,1,907,1,912,1,918,1,923,1,929,1,933,1,937,1,941,1,944,1,947,1,949,1,950,1,951,1,952,1,951,2,950,1,947,1,945,1,942,1,940,1,937,1,936,2,939,1,942,1,946,1,951,1,956,1,961,1,965,1,968,1,971,1,972,1,973,2,971,1,969,1,966,1,962,1,956,1,950,1,941,1,930,1,916,1,895,1,866,1,827,1,775,1,706,1,615,1,510,1,395,1,282,1,178,1,93,1,34,1,4,1,0,259,1,1,15,1,57,1,138,1,253,1,386,1,513,1,627,1,718,1,786,1,834,1,868,1,891,1,907,1,919,1,927,1,934,1,939,1,943,1,946,1,948,1,949,2,948,1,946,1,942,1,938,1,930,1,920,1,905,1,884,1,852,1,810,1,752,1,677,1,585,1,479,1,366,1,259,1,167,1,100,1,58,1,29,1,11,1,2,1,0,134,5,1,31,1,80,1,156,1,264,1,386,1,506,1,610,1,695,1,759,1,807,1,841,1,865,1,883,1,896,1,905,1,912,1,917,1,920,1,922,1,924,2,923,1,921,1,916,1,908,1,897,1,884,1,868,1,852,1,836,1,825,1,819,1,817,1,819,1,823,1,828,1,832,1,835,1,839,1,841,1,843,1,844,1,845,1,844,1,843,1,842,1,841,3,842,1,843,1,845,2,844,1,842,1,839,1,833,1,825,1,814,1,802,1,787,1,773,1,759,1,745,1,732,1,720,1,707,1,695,1,684,1,673,1,664,1,658,1,656,1,657,1,661,1,668,1,677,1,688,1,698,1,707,1,714,1,720,1,723,1,722,1,720,1,718,1,714,1,710,1,707,1,706,1,707,3,709,1,712,1,713,2,716,1,722,1,727,1,735,1,747,1,761,1,774,1,788,1,803,1,817,1,829,1,839,1,849,1,858,1,866,1,872,1,878,1,883,1,888,1,891,1,893,1,894,2,892,1,890,1,886,1,878,1,870,1,862,1,857,1,855,1,858,1,865,1,876,1,891,1,908,1,924,1,937,1,947,1,954,1,959,1,962,1,963,1,962,1,960,1,958,1,954,1,950,1,945,1,938,1,929,1,918,1,902,1,880,1,850,1,809,1,755,1,683,1,590,1,481,1,364,1,245,1,143,1,65,1,19,1,3,1,0,260,4,1,26,1,79,1,170,1,286,1,417,1,541,1,648,1,734,1,798,1,844,1,875,1,898,1,913,1,924,1,932,1,938,1,943,1,946,1,948,1,950,3,949,1,947,1,944,1,940,1,935,1,928,1,917,1,902,1,879,1,848,1,806,1,750,1,679,1,593,1,494,1,389,1,286,1,196,1,127,1,74,1,35,1,12,1,2,1,0,130,3,1,14,1,51,1,112,1,198,1,300,1,408,1,511,1,601,1,672,1,726,1,766,1,796,1,818,1,834,1,845,1,851,1,855,2,852,1,847,1,839,1,829,1,815,1,797,1,773,1,743,1,705,1,661,1,615,1,569,1,531,1,505,1,491,1,487,1,489,1,495,1,501,1,506,1,510,1,511,2,509,1,504,1,496,1,486,1,476,1,465,1,456,1,448,1,445,1,447,1,451,1,455,1,459,1,460,1,459,1,456,1,449,1,438,1,423,1,405,1,386,1,366,1,348,1,333,1,326,1,322,2,326,1,335,1,344,1,352,1,363,1,376,1,391,1,408,1,423,1,437,1,450,1,461,1,468,1,474,1,478,1,480,1,477,1,475,1,474,1,472,1,469,1,468,2,470,1,469,1,468,1,469,1,471,2,473,1,478,1,485,1,495,1,509,1,528,1,549,1,571,1,595,1,618,1,640,1,659,1,676,1,692,1,707,1,721,1,732,1,742,1,752,1,760,1,766,1,771,1,775,1,777,1,775,1,772,1,767,1,759,1,749,1,735,1,723,1,719,1,724,1,737,1,756,1,784,1,817,1,849,1,876,1,898,1,915,1,927,1,935,1,940,1,942,1,943,1,942,1,941,1,940,1,937,1,934,1,929,1,922,1,912,1,899,1,881,1,855,1,820,1,769,1,700,1,611,1,506,1,386,1,267,1,168,1,100,1,59,1,34,1,23,1,16,1,10,1,5,1,2,1,0,256,7,1,32,1,86,1,172,1,284,1,409,1,531,1,637,1,723,1,789,1,837,1,871,1,894,1,910,1,922,1,931,1,937,1,942,1,945,1,948,1,949,1,950,3,948,1,946,1,944,1,940,1,93", "5,1,928,1,918,1,903,1,882,1,853,1,815,1,765,1,702,1,625,1,535,1,440,1,344,1,257,1,182,1,118,1,66,1,30,1,9,1,2,1,0,125,1,1,9,1,35,1,87,1,167,1,271,1,382,1,489,1,581,1,654,1,709,1,750,1,779,1,800,1,816,1,827,1,835,1,839,1,841,1,840,1,836,1,828,1,815,1,798,1,774,1,740,1,695,1,639,1,570,1,494,1,418,1,353,1,306,1,276,1,259,1,254,1,258,1,260,1,259,1,257,1,252,1,244,1,234,1,220,1,201,1,181,1,160,1,140,1,122,1,107,1,97,1,92,6,90,1,88,1,86,1,84,1,80,1,75,1,68,1,61,1,57,1,56,1,64,1,80,1,100,1,125,1,152,1,182,1,211,1,239,1,264,1,286,1,306,1,322,1,336,1,349,1,360,1,369,1,375,1,381,1,386,1,389,1,392,1,395,1,398,1,399,1,398,3,397,1,394,1,391,1,389,1,386,1,383,2,389,1,395,1,406,1,423,1,442,1,461,1,480,1,501,1,520,1,536,1,550,1,563,1,577,1,589,1,598,1,608,1,616,1,624,1,631,1,637,1,641,1,644,2,641,1,634,1,621,1,606,1,586,1,567,1,554,1,549,1,555,1,575,1,612,1,661,1,715,1,767,1,813,1,851,1,879,1,899,1,913,1,922,1,929,1,933,1,937,1,939,1,941,3,938,1,934,1,927,1,918,1,905,1,884,1,853,1,812,1,758,1,688,1,604,1,512,1,424,1,353,1,298,1,252,1,216,1,189,1,165,1,143,1,122,1,103,1,86,1,70,1,56,1,43,1,33,1,24,1,18,1,13,1,10,1,8,1,6,1,5,41,4,1,3,1,2,2,1,1,0,200,6,1,27,1,74,1,151,1,256,1,373,1,493,1,602,1,693,1,765,1,819,1,857,1,884,1,903,1,916,1,926,1,934,1,939,1,943,1,946,1,948,1,949,1,950,3,949,1,947,1,944,1,941,1,936,1,929,1,919,1,905,1,887,1,862,1,829,1,786,1,732,1,666,1,589,1,505,1,419,1,333,1,255,1,183,1,121,1,72,1,39,1,18,1,7,1,2,1,0,120,1,1,17,1,58,1,129,1,226,1,341,1,459,1,563,1,647,1,710,1,755,1,787,1,809,1,824,1,835,1,842,1,847,1,850,2,848,1,844,1,836,1,824,1,806,1,778,1,737,1,681,1,605,1,512,1,408,1,306,1,222,1,167,1,138,1,128,2,130,1,128,1,124,1,117,1,107,1,94,1,80,1,65,1,50,1,36,1,24,1,15,1,7,1,2,4,1,2,2,1,1,7,0,4,3,1,10,1,21,1,38,1,57,1,79,1,102,1,127,1,151,1,173,1,193,1,213,1,230,1,244,1,256,1,267,1,276,1,283,1,288,1,293,1,296,1,297,2,298,2,296,1,292,1,288,1,285,1,281,1,275,1,268,1,262,1,261,2,263,1,267,1,278,1,293,1,311,1,328,1,344,1,361,1,379,1,397,1,412,1,425,1,439,1,453,1,465,1,476,1,487,1,498,1,506,1,512,2,507,1,497,1,482,1,461,1,434,1,401,1,370,1,347,1,332,1,331,1,356,1,409,1,483,1,569,1,655,1,730,1,794,1,841,1,875,1,898,1,914,1,926,1,934,1,940,1,944,1,948,1,950,1,952,2,950,1,947,1,942,1,935,1,924,1,907,1,885,1,857,1,823,1,782,1,735,1,688,1,645,1,605,1,569,1,536,1,506,1,478,1,450,1,422,1,397,1,371,1,345,1,320,1,297,1,275,1,255,1,237,1,219,1,202,1,188,1,173,1,160,1,150,1,140,1,131,1,124,1,119,1,116,1,113,1,112,1,113,2,112,2,113,2,112,2,113,2,112,2,113,2,112,2,113,2,112,2,113,2,112,2,113,1,112,1,111,1,109,1,108,1,105,1,102,1,99,1,95,1,91,1,86,1,83,1,79,1,75,1,71,1,68,1,63,1,57,1,50,1,45,1,38,1,32,1,26,1,19,1,14,1,11,1,9,1,5,1,3,1,1,1,0,185,2,1,14,1,47,1,113,1,204,1,315,1,433,1,545,1,645,1,725,1,787,1,834,1,867,1,890,1,906,1,918,1,928,1,934,1,939,1,943,1,946,1,948,1,949,1,950,3,949,1,947,1,944,1,941,1,936,1,929,1,920,1,908,1,892,1,871,1,844,1,809,1,765,1,712,1,648,1,576,1,500,1,420,1,345,1,273,1,208,1,151,1,106,1,73,1,50,1,34,1,24,1,15,1,9,1,4,1,2,1,1,1,0,111,1,1,23,1,74,1,161,1,273,1,397,1,518,1,620,1,700,1,756,1,795,1,821,1,839,1,851,1,860,1,866,1,869,1,870,2,867,1,862,1,855,1,844,1,826,1,797,1,753,1,690,1,603,1,493,1,368,1,245,1,146,1,82,1,48,1,35,2,36,2,34,1,32,1,29,1,24,1,19,1,14,1,9,1,4,1,1,1,0,23,1,1,5,1,13,1,22,1,32,1,44,1,57,1,70,1,82,1,92,1,103,1,113,1,120,1,125,1,129,1,132,1,134,1,135,2,133,1,131,1,127,1,123,1,121,1,118,1,114,1,109,1,105,1,100,1,95,1,90,1,88,1,89,1,93,1,99,1,106,1,119,1,135,1,154,1,173,1,191,1,211,1,233,1,253,1,272,1,288,1,303,1,317,1,328,1,334,1,335,1,330,1,320,1,304,1,282,1,255,1,224,1,189,1,155,1,128,1,114,1,118,1,141,1,186,1,260,1,361,1,470,1,572,1,665,1,742,1,802,1,846,1,876,1,899,1,915,1,927,1,936,1,943,1,948,1,952,1,955,1,956,1,957,1,956,1,954,1,950,1,944,1,936,1,925,1,911,1,894,1,876,1,857,1,837,1,818,1,801,1,784,1,768,1,752,1,735,1,721,1,705,1,688,1,671,1,654,1,636,1,617,1,599,1,580,1,562,1,544,1,527,1,508,1,491,1,474,1,457,1,440,1,425,1,410,1,397,1,385,1,375,1,366,1,358,1,352,1,348,1,345,1,342,2,343,2,342,2,343,2,342,2,343,2,344,1,345,1,347,1,348,2,350,1,352,1,354,1,353,1,355,1,359,1,361,2,363,1,367,1,370,1,374,1,378,1,381,1,383,2,381,1,377,1,368,1,354,1,336,1,314,1,288,1,260,1,230,1,199,1,166,1,135,1,107,1,81,1,58,1,40,1,28,1,0,188,2,1,20,1,66,1,142,1,240,1,352,1,466,1,572,1,664,1,738,1,795,1,838,1,869,1,890,1,906,1,918,1,927,1,934,1,939,1,943,1,945,1,948,1,949,1,950,3,949,1,947,1,944,1,941,1,937,1,931,1,923,1,913,1,899,1,882,1,860,1,832,1,798,1,756,1,704,1,646,1,583,1,517,1,451,1,385,1,324,1,266,1,218,1,176,1,145,1,120,1,100,1,83,1,66,1,51,1,38,1,27,1,18,1,10,1,4,1,1,1,0,104,1,1,24,1,80,1,176,1,300,1,434,1,557,1,659,1,735,1,788,1,824,1,847,1,863,1,874,1,881,1,886,1,889,2,888,1,886,1,881,1,873,1,861,1,843,1,813,1,768,1,702,1,610,1,492,1,357,1,225,1,119,1,52,1,15,1,2,1,1,5,0,36,2,1,4,1,6,1,8,1,10,1,13,1,14,1,15,1,16,3,15,1,13,1,12,1,11,1,9,1,8,1,7,1,6,1,4,2,3,5,2,1,4,1,9,1,15,1,23,1,32,1,43,1,57,1,72,1,87,1,101,1,113,1,125,1,134,1,140,1,144,1,143,1,138,1,130,1,118,1,102,1,84,1,65,1,47,1,31,1,20,1,11,1,8,1,15,1,40,1,80,1,135,1,208,1,297,1,399,1,499,1,591,1,671,1,739,1,793,1,834,1,866,1,890,1,908,1,921,1,931,1,939,1,945,1,949,1,953,1,955,1,956,2,955,1,953,1,949,1,944,1,938,1,931,1,923,1,916,1,908,1,902,1,896,1,889,1,882,1,877,1,870,1,864,1,857,1,851,1,844,1,836,1,829,1,821,1,814,1,807,1,798,1,790,1,783,1,776,1,767,1,760,1,753,1,745,1,737,1,730,1,724,1,716,1,709,1,703,1,698,1,694,1,689,1,685,1,682,1,680,1,678,1,677,5,678,1,679,2,680,1,682,1,683,2,684,1,686,1,688,1,689,1,691,1,694,1,696,1,698,1,701,1,704,1,707,1,710,1,714,1,717,1,720,1,721,1,720,1,717,1,711,1,702,1,690,1,673,1,652,1,627,1,599,1,565,1,525,1,480,1,434,1,383,1,330,1,275,1,225,1,176,1,130,1,0,191,4,1,28,1,80,1,161,1,260,1,369,1,479,1,580,1,667,1,738,1,793,1,834,1,865,1,887,1,904,1,916,1,926,1,933,1,938,1,942,1,945,1,947,1,948,1,949,3,948,1,947,1,945,1,942,1,939,1,934,1,928,1,919,1,908,1,894,1,877,1,855,1,827,1,794,1,754,1,708,1,659,1,606,1,550,1,492,1,436,1,380,1,330,1,286,1,248,1,217,1,191,1,166,1,142,1,120,1,96,1,74,1,55,1,36,1,21,1,10,1,3,1,0,100,1,1,24,1,82,1,179,1,310,1,450,1,578,1,680,1,755,1,807,1,841,1,864,1,879,1,888,1,894,1,899,1,901,2,900,1,897,1,892,1,883,1,871,1,851,1,820,1,773,1,704,1,608,1,486,1,347,1,211,1,107,1,44,1,12,1,1,1,0,71,1,1,3,1,6,1,9,1,12,1,15,1,18,1,21,1,23,1,24,2,23,1,20,1,16,1,12,1,7,1,3,1,1,1,0,6,4,1,21,1,52,1,96,1,156,1,231,1,314,1,404,1,492,1,573,1,647,1,712,1,765,1,808,1,843,1,870,1,890,1,906,1,918,1,928,1,935,1,941,1,945,1,948,1,950,1,951,2,950,1,949,1,947,1,944,1,942,1,940,1,938,1,936,1,934,1,932,1,930,1,928,1,926,1,924,1,922,1,920,1,918,1,916,1,914,1,912,1,910,1,907,1,905,1,903,1,900,1,898,1,897,1,895,1,893,1,892,1,890,1,888,1,887,1,886,1,884,1,882,1,881,1,879,1,878,1,876,1,875,1,874,1,873,1,872,6,873,3,874,4,875,1,876,2,877,1,878,1,879,1,880,1,881,1,883,1,884,1,885,3,884,1,881,1,876,1,870,1,862,1,851,1,838,1,824,1,807,1,786,1,762,1,735,1,703,1,667,1,624,1,577,1,524,1,464,1,402,1,340,1,279,1,0,194,5,1,33,1,88,1,167,1,262,1,366,1,471,1,569,1,653,1,724,1,780,1,823,1,856,1,880,1,898,1,912,1,923,1,930,1,935,1,939,1,943,1,945,1,947,1,948,2,949,1,948,1,947,1,946,1,944,1,941,1,937,1,932,1,925,1,916,1,905,1,890,1,873,1,851,1,824,1,793,1,755,1,713,1,667,1,616,1,562,1,509,1,455,1,405,1,362,1,323,1,289,1,260,1,234,1,206,1,176,1,147,1,117,1,87,1,60,1,38,1,19,1,7,1,1,1,0,96,1,1,23,1,83,1,181,1,313,1,456,1,586,1,690,1,765,1,816,1,849,1,871,1,885,1,894,1,900,1,904,1,906,2,905,1,902,1,896,1,887,1,874,1,853,1,822,1,773,1,701,1,601,1,475,1,335,1,201,1,98,1,37,1,8,1,0,97,5,1,23,1,53,1,97,1,155,1,220,1,292,1,371,1,451,1,524,1,594,1,655,1,710,1,758,1,798,1,829,1,855,1,876,1,892,1,905,1,915,1,923,1,930,1,934,1,938,1,940,1,942,2,943,3,944,6,943,4,942,3,941,3,940,1,939,2,938,2,937,3,936,3,935,3,934,3,933,2,932,2,931,14,932,4,933,3,934,2,935,3,933,1,931,1,928,1,923,1,917,1,909,1,900,1,888,1,875,1,860,1,843,1,822,1,799,1,772,1,741,1,704,1,664,1,619,1,567,1,506,1,442,1,379,1,0,197,9,1,36,1,85,1,158,1,245,1,342,1,441,1,538,1,623,1,697,1,757,1,804,1,840,1,868,1,888,1,904,1,916,1,925,1,931,1,935,1,939,1,942,1,945,1,946,1,947,1,948,2,947,1,946,1,945,1,943,1,940,1,935,1,930,1,922,1,913,1,902,1,889,1,873,1,852,1,828,1,797,1,761,1,720,1,672,1,620,1,567,1,513,1,462,1,415,1,374,1,339,1,308,1,281,1,253,1,221,1,186,1,151,1,117,1,84,1,54,1,31,1,13,1,3,1,0,93,1,1,24,1,81,1,183,1,319,1,462,1,590,1,693,1,769,1,819,1,852,1,873,1,887,1,896,1,903,1,906,1,908,1,909,1,907,1,903,1,897,1,888,1,875,1,854,1,821,1,771,1,697,1,595,1,467,1,325,1,190,1,88,1,30,1,4,1,0,98,5,1,18,1,40,1,78,1,125,1,180,1,241,1,308,1,375,1,439,1,503,1,563,1,618,1,671,1,716,1,755,1,788,1,816,1,839,1,858,1,874,1,887,1,896,1,904,1,911,1,917,1,921,1,925,1,928,1,931,1,933,1,935,1,937,1,938,1,940,1,941,2,942,1,943,2,944,2,945,2,946,6,947,3,946,1,947,7,946,1,947,1,946,6,945,1,946,2,945,2,946,2,945,2,946,8,947,4,948,1,947,1,946,1,945,1,943,1,939,1,934,1,928,1,922,1,913,1,903,1,891,1,877,1,860,1,841,1,818,1,793,1,764,1,731,1,693,1,650,1,602,1,545,1,483,1,418,1,0,199,1,1,11,1,37,1,81,1,141,1,217,1,305,1,400,1,495,1,583,1,659,1,724,1,775,1,815,1,846,1,870,1,889,1,903,1,914,1,923,1,929,1,934,1,938,1,941,1,943,1,945,1,946,2,947,1,946,1,945,1,944,1,942,1,938,1,934,1,930,1,924,1,917,1,907,1,896,1,881,1,863,1,839,1,810,1,776,1,735,1,689,1,639,1,588,1,536,1,488,1,444,1,404,1,368,1,333,1,299,1,264,1,227,1,190,1,153,1,119,1,86,1,59,1,37,1,21,1,10,1,4,1,1,1,0,87,1,1,24,1,80,1,185,1,323,1,467,1,595,1,697,1,770,1,820,1,852,1,872,1,885,1,894,1,900,1,904,1,906,2,904,1,900,1,894,1,886,1,873,1,852,1,820,1,769,1,694,1,591,1,461,1,314,1,177,1,77,1,22,1,2,1,0,99,3,1,9,1,24,1,48,1,80,1,120,1,167,1,218,1,270,1,325,1,382,1,437,1,489,1,541,1,589,1,632,1,671,1,707,1,737,1,762,1,785,1,805,1,821,1,836,1,849,1,860,1,870,1,879,1,887,1,893,1,899,1,905,1,909,1,913,1,917,1,920,1,923,1,925,1,928,1,930,1,932,1,933,1,935,1,936,1,938,1,939,2,940,1,941,2,942,3,943,3,944,5,945,25,946,5,945,1,943,1,941,1,938,1,933,1,927,1,920,1,912,1,902,1,890,1,876,1,859,1,839,1,816,1,790,1,760,1,726,1,687,1,642,1,591,1,533,1,471,1,404,1,0,202,1,1,11,1,35,1,74,1,127,1,194,1,271,1,359,1,449,1,535,1,611,1,678,1,734,1,778,1,814,1,843,1,866,1,885,1,900,1,911,1,920,1,927,1,932,1,936,1,939,1,941,1,943,1,945,2,946,1,945,2,944,1,942,1,940,1,937,1,934,1,928,1,921,1,913,1,901,1,887,1,868,1,844,1,816,1,782,1,742,1,699,1,653,1,606,1,559,1,513,1,470,1,429,1,388,1,349,1,310,1,271,1,232,1,194,1,158,1,122,1,91,1,63,1,41,1,23,1,10,1,3,1,0,15,2,1,4,1,6,1,9,1,12,1,16,1,19,1,22,1,24,1,26,1,27,1,28,1,29,1,30,2,31,5,32,7,31,1,30,1,28,1,27,1,25,1,23,1,21,1,19,1,17,1,15,1,14,1,13,1,12,5,11,2,10,1,8,1,7,1,6,1,4,1,3,1,2,14,3,1,4,1,5,1,7,1,29,1,86,1,192,1,328,1,472,1,598,1,697,1,768,1,815,1,845,1,865,1,877,1,885,1,891,1,894,1,896,2,894,1,891,1,885,1,876,1,864,1,844,1,812,1,761,1,685,1,581,1,450,1,305,1,168,1,67,1,16,1,1,1,0,101,1,1,7,1,19,1,35,1,56,1,85,1,119,1,157,1,199,1,242,1,285,1,329,1,374,1,417,1,457,1,496,1,532,1,565,1,595,1,623,1,649,1,673,1,695,1,717,1,737,1,755,1,771,1,787,1,801,1,813,1,824,1,834,1,843,1,851,1,859,1,866,1,872,1,878,1,883,1,889,1,893,1,897,1,901,1,905,1,908,1,911,1,913,1,915,1,917,1,918,1,919,1,920,1,921,2,922,1,923,1,924,3,925,1,926,4,927,7,926,1,927,3,926,1,927,2,926,12,924,1,922,1,919,1,915,1,910,1,903,1,895,1,884,1,871,1,855,1,837,1,815,1,788,1,758,1,724,1,683,1,637,1,586,1,528,1,466,1,401,1,338,1,0,205,2,1,10,1,32,1,69,1,119,1,181,1,249,1,323,1,402,1,481,1,554,1,623,1,682,1,732,1,775,1,811,1,839,1,863,1,881,1,896,1,907,1,916,1,923,1,928,1,932,1,936,1,939,1,941,1,943,1,944,1,945,2,944,1,943,1,941,1,938,1,934,1,929,1,923,1,915,1,906,1,895,1,881,1,864,1,844,1,821,1,793,1,763,1,731,1,696,1,659,1,621,1,583,1,547,1,511,1,472,1,434,1,397,1,358,1,319,1,280,1,242,1,206,1,173,1,145,1,123,1,106,1,95,1,91,1,90,1,87,1,84,1,83,2,85,1,88,1,96,1,107,1,119,1,133,1,150,1,166,1,180,1,193,1,205,1,215,1,222,1,227,1,231,1,233,1,232,1,231,3,228,1,226,1,225,1,226,3,227,2,226,2,224,1,223,1,220,1,217,1,212,1,208,1,204,1,199,1,192,1,186,1,180,1,174,1,167,1,161,1,155,1,149,1,143,1,138,1,134,1,131,1,127,1,124,1,123,1,121,1,118,1,117,1,118,1,117,1,115,2,116,1,115,1,114,1,116,1,119,1,121,1,125,1,130,1,136,1,142,1,149,1,156,1,162,1,165,1,167,2,178,1,220,1,302,1,412,1,527,1,631,1,714,1,774,1,815,1,840,1,855,1,865,1,872,1,876,1,878,1,879,2,877,1,873,1,867,1,858,1,845,1,825,1,793,1,742,1,665,1,561,1,432,1,290,1,157,1,61,1,12,1,0,106,4,1,12,1,23,1,38,1,56,1,77,1,102,1,129,1,160,1,192,1,225,1,256,1,287,1,318,1,348,1,378,1,407,1,435,1,460,1,484,1,510,1,535,1,558,1,581,1,603,1,622,1,639,1,658,1,675,1,690,1,704,1,718,1,731,1,743,1,755,1,766,1,777,1,787,1,796,1,805,1,814,1,821,1,827,1,833,1,839,1,844,1,847,1,851,1,855,1,857,1,859,1,861,1,863,1,865,1,866,1,868,1,869,1,870,1,871,1,872,4,873,2,872,4,871,7,870,1,869,2,868,1,867,1,866,1,865,1,864,1,862,1,861,1,860,1,858,1,854,1,849,1,843,1,836,1,825,1,812,1,797,1,778,1,754,1,726,1,694,1,656,1,612,1,563,1,512,1,455,1,395,1,336,1,282,1,230,1,0,208,2,1,10,1,30,1,63,1,105,1,156,1,215,1,279,1,350,1,422,1,493,1,562,1,625,1,681,1,730,1,772,1,807,1,834,1,857,1,875,1,888,1,899,1,908,1,915,1,921,1,925,1,929,1,933,1,935,1,937,1,938,3,937,1,935,1,933,1,931,1,928,1,925,1,921,1,916,1,911,1,904,1,896,1,886,1,875,1,861,1,846,1,829,1,811,1,792,1,772,1,751,1,731,1,709,1,688,1,666,1,643,1,618,1,592,1,564,1,537,1,511,1,488,1,465,1,446,1,433,1,422,1,413,1,408,1,405,2,411,1,423,1,435,1,450,1,467,1,483,1,496,1,508,1,518,1,527,1,532,1,535,1,537,1,538,1,536,1,533,1,530,1,526,1,520,1,514,1,509,1,506,1,502,1,498,1,496,2,495,1,493,1,490,1,487,1,484,1,479,1,475,1,470,1,464,1,459,1,455,1,450,1,444,1,439,1,434,1,430,1,423,1,415,1,407,1,399,1,392,1,385,1,380,1,377,2,379,1,383,1,390,1,397,1,406,1,417,1,429,1,441,1,452,1,464,1,476,1,486,1,495,1,505,1,514,1,522,1,530,1,536,1,541,1,543,1,542,1,539,1,532,1,523,1,519,1,532,1,569,1,623,1,684,1,741,1,789,1,824,1,847,1,861,1,868,1,872,1,873,2,872,1,869,1,866,1,860,1,854,1,845,1,834,1,818,1,795,1,760,1,705,1,628,1,525,1,400,1,265,1,141,1,51,1,9,1,0,110,1,1,4,1,10,1,18,1,28,1,41,1,56,1,73,1,90,1,107,1,127,1,146,1,165,1,186,1,207,1,227,1,246,1,267,1,288,1,310,1,331,1,352,1,373,1,392,1,409,1,428,1,446,1,460,1,474,1,488,1,504,1,517,1,530,1,543,1,557,1,570,1,582,1,596,1,609,1,620,1,630,1,641,1,650,1,658,1,665,1,672,1,679,1,684,1,688,1,692,1,696,1,698,1,700,1,703,1,704,2,705,1,706,1,707,1,706,1,705,1,706,1,705,1,704,1,703,2,702,1,701,1,700,2,699,1,698,1,697,1,695,1,693,1,690,1,688,1,684,1,680,1,675,1,671,1,666,1,660,1,655,1,650,1,643,1,633,1,621,1,608,1,592,1,572,1,549,1,523,1,492,1,457,1,420,1,380,1,336,1,291,1,249,1,210,1,172,1,139,1,111,1,0,211,2,1,10,1,24,1,47,1,80,1,120,1,170,1,225,1,287,1,355,1,425,1,495,1,563,1,625,1,679,1,727,1,767,1,799,1,825,1,846,1,863,1,876,1,886,1,894,1,901,1,907,1,912,1,917,1,921,1,924,1,927,1,930,1,931,1,933,1,934,2,935,2,934,2,933,1,931,1,928,1,925,1,921,1,917,1,911,1,905,1,898,1,892,1,885,1,877,1,869,1,862,1,854,1,843,1,832,1,819,1,802,1,784,1,766,1,747,1,728,1,710,1,697,1,689,1,683,1,681,1,682,1,685,1,689,1,695,1,702,1,708,1,714,1,720,1,725,1,729,1,732,1,735,1,738,3,737,1,735,1,732,1,728,1,724,1,718,1,711,1,705,1,700,1,696,1,691,1,686,1,683,1,681,1,678,1,674,1,671,1,668,1,666,1,663,1,662,1,661,2,662,1,665,1,668,1,669,1,671,1,673,1,675,1,676,1,677,1,679,1,681,1,684,1,688,1,693,1,700,1,708,1,715,1,723,1,733,1,742,1,750,1,758,1,766,1,774,1,781,1,788,1,795,1,802,1,807,1,811,1,813,1,814,2,811,1,807,1,801,1,794,1,785,1,778,2,790,1,810,1,833,1,855,1,875,1,890,1,900,1,905,1,906,1,905,1,902,1,897,1,892,1,886,1,878,1,867,1,855,1,841,1,824,1,803,1,775,1,734,1,674,1,591,1,487,1,366,1,240,1,128,1,47,1,8,1,0,117,1,1,3,1,8,1,14,1,20,1,27,1,35,1,43,1,51,1,60,1,68,1,76,1,85,1,94,1,104,1,113,1,123,1,133,1,142,1,151,1,162,1,172,1,181,1,190,1,201,1,212,1,221,1,228,1,236,1,245,1,253,1,258,1,264,1,272,1,280,1,287,1,294,1,302,1,309,1,313,1,317,1,322,1,327,1,329,1,331,1,334,1,336,2,335,1,336,1,337,1,336,3,337,1,336,1,335,1,334,1,333,1,332,1,329,1,328,1,327,1,325,1,324,1,321,1,320,1,318,1,317,1,314,1,311,1,307,1,303,1,298,1,294,1,287,1,279,1,269,1,261,1,252,1,240,1,228,1,216,1,204,1,191,1,176,1,163,1,148,1,132,1,115,1,100,1,85,1,70,1,57,1,47,1,38,1,29,1,0,214,1,1,5,1,14,1,28,1,49,1,78,1,116,1,162,1,215,1,276,1,345,1,416,1,489,1,559,1,621,1,675,1,722,1,760,1,789,1,812,1,831,1,847,1,859,1,869,1,879,1,888,1,897,1,904,1,910,1,916,1,921,1,926,1,929,1,933,1,936,1,938,1,940,1,941,1,942,3,941,1,940,1,938,1,937,1,935,1,932,1,930,1,927,1,924,1,920,1,916,1,910,1,904,1,896,1,885,1,873,1,860,1,845,1,830,1,817,1,808,1,800,1,797,2,798,1,799,1,800,1,801,1,802,1,803,2,805,1,808,1,810,1,813,1,816,1,820,1,822,1,824,1,826,2,824,1,821,1,819,1,815,1,810,1,804,1,798,1,794,1,789,1,785,1,781,1,779,1,778,1,777,2,778,1,780,1,783,1,787,1,791,1,797,1,802,1,808,1,814,1,820,1,825,1,830,1,837,1,843,1,848,1,854,1,860,1,866,1,870,1,875,1,879,1,883,1,886,1,889,1,892,1,894,1,895,1,898,1,900,1,901,1,903,1,905,1,907,1,908,1,909,1,910,2,909,1,907,1,905,1,901,1,897,1,892,1,887,1,884,2,887,1,893,1,901,1,910,1,918,1,924,1,928,2,927,1,925,1,921,1,916,1,908,1,899,1,890,1,877,1,862,1,844,1,822,1,794,1,758,1,710,1,645,1,561,1,459,1,346,1,234,1,134,1,62,1,27,1,12,1,4,1,0,126,1,2,2,1,3,1,4,1,6,1,9,1,11,1,14,1,17,1,19,1,21,1,23,1,26,1,28,1,29,2,30,2,31,5,32,8,33,19,32,3,31,3,32,1,31,2,32,4,31,1,30,1,28,1,27,1,25,1,22,1,19,1,16,1,13,1,9,1,6,1,4,1,3,1,2,4,1,3,0,221,3,1,10,1,22,1,41,1,66,1,101,1,143,1,193,1,256,1,327,1,399,1,472,1,542,1,602,1,654,1,700,1,738,1,768,1,793,1,815,1,833,1,847,1,860,1,871,1,882,1,891,1,898,1,906,1,913,1,920,1,926,1,930,1,935,1,938,1,939,1,940,1,941,5,940,1,939,1,937,1,936,1,933,1,929,1,925,1,919,1,913,1,905,1,895,1,885,1,873,1,862,1,852,1,846,1,841,1,839,2,840,1,841,1,840,1,839,2,838,1,836,1,835,1,836,1,838,1,840,1,843,1,847,1,851,1,853,1,855,1,857,2,855,1,853,1,850,1,845,1,840,1,835,1,831,1,826,1,822,1,821,2,822,1,823,1,826,1,832,1,837,1,842,1,849,1,856,1,862,1,868,1,874,1,880,1,885,1,890,1,895,1,902,1,907,1,912,1,917,1,923,1,927,1,930,1,933,1,936,1,938,1,939,1,940,2,941,7,942,1,941,1,940,3,938,1,936,1,933,1,931,1,929,1,925,1,922,1,920,1,919,1,918,1,919,1,922,1,925,1,927,1,928,1,929,1,928,1,926,1,921,1,916,1,909,1,899,1,889,1,877,1,862,1,844,1,822,1,796,1,764,1,721,1,666,1,598,1,517,1,424,1,323,1,230,1,153,1,93,1,54,1,32,1,19,1,8,1,1,1,0,433,1,1,6,1,14,1,27,1,48,1,77,1,114,1,162,1,219,1,286,1,356,1,425,1,493,1,554,1,608,1,658,1,701,1,735,1,763,1,787,1,808,1,824,1,839,1,852,1,866,1,878,1,889,1,899,1,908,1,915,1,920,1,925,1,928,1,930,1,932,1,933,1,935,2,934,1,933,1,932,1,930,1,925,1,921,1,916,1,911,1,903,1,894,1,885,1,876,1,866,1,858,1,853,1,849,1,846,2,847,2,846,1,844,1,843,1,842,1,841,1,839,2,840,1,842,1,844,1,848,1,852,1,856,1,858,1,860,2,859,1,857,1,853,1,848,1,843,1,838,1,833,1,829,1,828,1,827,1,829,1,831,1,835,1,841,1,847,1,853,1,859,1,866,1,874,1,880,1,886,1,891,1,897,1,902,1,908,1,913,1,919,1,924,1,929,1,934,1,939,1,943,1,945,1,948,1,950,1,951,1,952,2,953,2,952,2,953,1,952,4,951,1,950,1,949,1,948,1,946,1,944,1,941,1,939,1,937,1,934,1,932,1,930,1,928,1,925,1,923,2,922,1,920,1,918,1,917,1,914,1,908,1,901,1,893,1,884,1,871,1,857,1,842,1,825,1,804,1,777,1,747,1,709,1,659,1,598,1,527,1,452,1,371,1,290,1,218,1,161,1,114,1,76,1,48,1,30,1,17,1,6,1,0,438,1,1,5,1,14,1,27,1,46,1,72,1,112,1,164,1,223,1,287,1,355,1,424,1,488,1,545,1,597,1,641,1,678,1,709,1,737,1,763,1,787,1,809,1,830,1,848,1,863,1,876,1,887,1,896,1,902,1,906,1,910,1,913,1,915,3,914,1,911,1,908,1,903,1,899,1,893,1,884,1,876,1,867,1,857,1,847,1,839,1,833,1,830,1,827,1,825,2,824,1,823,1,822,1,821,1,820,1,819,1,818,1,819,1,821,1,823,1,826,1,830,1,834,1,838,1,840,1,841,1,840,1,837,1,833,1,827,1,822,1,816,1,811,1,806,1,803,2,804,1,807,1,811,1,817,1,825,1,833,1,840,1,848,1,857,1,865,1,871,1,878,1,885,1,891,1,897,1,902,1,909,1,915,1,920,1,926,1,931,1,936,1,940,1,942,1,945,1,948,1,949,3,950,6,949,4,947,1,946,1,945,1,942,1,940,1,937,1,935,1,932,1,929,1,927,1,925,1,922,1,918,1,915,1,911,1,907,1,902,1,897,1,891,1,885,1,876,1,865,1,854,1,840,1,824,1,806,1,787,1,766,1,741,1,710,1,674,1,630,1,575,1,512,1,446,1,378,1,310,1,248,1,195,1,153,1,114,1,79,1,51,1,33,1,18,1,7,1,1,1,0,209],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":0,\"ends\":\"wrap\"}]}" ],
                        [ "bgcolor", 0, 0, 0, 1 ],
                        [ "color", 1, 1, 1, 1 ],
                        [ "frame", 3 ],
                        [ "grid_color", 1, 1, 1, 0.12 ],
                        [ "grid_unit", 1000 ],
                        [ "hardness", 0.4308593749999999 ],
                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                        [ "length", 30000 ],
                        [ "radius", 9.880691570270393 ],
                        [ "resolution", 50 ],
                        [ "show_grid", 0 ],
                        [ "show_name", 1 ],
                        [ "strength", 0.1 ],
                        [ "textcolor", 1, 1, 1, 0.55 ]
                    ],
                    "filename": "bachmcp.mask.2d.js",
                    "id": "obj-31",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 933.0, 328.0, 774.0, 193.0 ],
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
                    "id": "obj-14",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 920.0, 1464.0, 150.0, 20.0 ]
                }
            },
            {
                "box": {
                    "args": [ "advanced_mask", 2, "database", "freesound", 1, "freesound_candidates", 400, "freesound_write_with_preview", 1, "plans", 3, "allow_vst", 1, "candidates", 3 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-28",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 394.0, 663.0, 309.0, 411.0 ],
                    "viewvisibility": 1
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-4", 0 ],
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-34", 0 ],
                    "source": [ "obj-10", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-9", 0 ],
                    "source": [ "obj-11", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-2", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-25", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-37", 0 ],
                    "source": [ "obj-28", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-91", 0 ],
                    "source": [ "obj-28", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-30", 0 ],
                    "source": [ "obj-29", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-39", 1 ],
                    "source": [ "obj-31", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-39", 0 ],
                    "source": [ "obj-34", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-29", 0 ],
                    "source": [ "obj-35", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-35", 0 ],
                    "source": [ "obj-37", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-41", 0 ],
                    "source": [ "obj-39", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-28", 0 ],
                    "source": [ "obj-4", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-31", 0 ],
                    "source": [ "obj-40", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-28", 0 ],
                    "source": [ "obj-41", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-31", 0 ],
                    "midpoints": [ 403.5, 186.94921875, 942.125, 186.94921875, 942.125, 325.0, 942.5, 325.0 ],
                    "order": 0,
                    "source": [ "obj-47", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-34", 0 ],
                    "order": 1,
                    "source": [ "obj-47", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-5", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-92", 0 ],
                    "source": [ "obj-86", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-31", 0 ],
                    "source": [ "obj-9", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-34", 0 ],
                    "source": [ "obj-9", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-90", 0 ],
                    "source": [ "obj-91", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-28", 0 ],
                    "midpoints": [ 775.5, 1088.90234375, 727.390625, 1088.90234375, 727.390625, 642.16796875, 403.5, 642.16796875 ],
                    "source": [ "obj-92", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-91": [ "mc.live.gain~[1]", "mc.live.gain~", 0 ],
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