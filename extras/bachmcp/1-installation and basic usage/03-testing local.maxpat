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
        "rect": [ 126.0, 95.0, 1216.0, 853.0 ],
        "boxes": [
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 319.0, 572.0, 32.0, 22.0 ],
                    "text": "print"
                }
            },
            {
                "box": {
                    "id": "obj-31",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 291.0, 452.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-29",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 254.0, 170.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 339.0, 505.0, 190.0, 20.0 ],
                    "text": "1) set your model here if different"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 153.0, 171.0, 82.0, 22.0 ],
                    "text": "tonedivision 8"
                }
            },
            {
                "box": {
                    "id": "obj-14",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "patching_rect": [ 153.0, 119.0, 58.0, 22.0 ],
                    "text": "loadbang"
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 72.0, 548.0, 189.0, 232.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 756.0, 366.0, 242.0, 20.0 ],
                    "text": "4) watch your computer burn and wait ;)"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-5",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 18.0, 64.0, 832.0, 20.0 ],
                    "text": "First, be sure that there's no other instance of bachmcp.server active!"
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 756.0, 136.0, 112.0, 20.0 ],
                    "text": "3) send the prompt"
                }
            },
            {
                "box": {
                    "id": "obj-25",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 727.0, 134.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-21",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 727.0, 773.0, 47.0, 22.0 ],
                    "text": "s to.roll"
                }
            },
            {
                "box": {
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-12",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 727.0, 190.0, 365.0, 155.0 ],
                    "prompt_sent": 1,
                    "prompt_text": "a scale that comprises an octave and a half and can contain as many notes as wished, all equally distanced."
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 72.0, 423.0, 61.0, 22.0 ],
                    "text": "s from.roll"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 72.0, 171.0, 45.0, 22.0 ],
                    "text": "r to.roll"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 98.0, 453.0, 108.0, 20.0 ],
                    "text": "2) start the server"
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
                    "patching_rect": [ 72.0, 451.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "bwcompatibility": 80300,
                    "clefs": [ "G", "G" ],
                    "defaultnoteslots": [ "null" ],
                    "enharmonictable": [ "default", "default" ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "fontsize": 12.0,
                    "hidevoices": [ 0, 0 ],
                    "id": "obj-2",
                    "keys": [ "CM", "CM" ],
                    "loop": [ 0.0, 1000.0 ],
                    "maxclass": "bach.roll",
                    "midichannels": [ 1, 2 ],
                    "notationstyles": [ "et", "et" ],
                    "numinlets": 6,
                    "numoutlets": 8,
                    "numparts": [ 1, 1 ],
                    "numvoices": 2,
                    "out": "nnnnnnnn",
                    "outlettype": [ "", "", "", "", "", "", "", "" ],
                    "patching_rect": [ 72.0, 225.0, 526.0, 186.66666666666669 ],
                    "pitcheditrange": [ "null" ],
                    "stafflines": [ 5, 5 ],
                    "textcolor": [ 0.0, 0.0, 0.0, 1.0 ],
                    "tonedivision": 8,
                    "versionnumber": 80901,
                    "voicenames": [ "[", "Flute", "]", "[", "Oboe", "]" ],
                    "voicespacing": [ 0.0, 17.0, 17.0 ],
                    "whole_roll_data_0000000000": [ "roll", "[", "slotinfo", "[", 1, "[", "name", "velocity envelope", "]", "[", "type", "function", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1080016896, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "grid", "]", "[", "ysnap", "]", "[", "domain", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1072693248, "]", "[", "domainslope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "temporalmode", "relative", "]", "[", "extend", 0, "]", "[", "width", "auto", "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 2, "[", "name", "slot function", "]", "[", "type", "function", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1072693248, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "grid", "]", "[", "ysnap", "]", "[", "domain", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1072693248, "]", "[", "domainslope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "temporalmode", "relative", "]", "[", "extend", 0, "]", "[", "width", "auto", "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 3, "[", "name", "slot intlist", "]", "[", "type", "intlist", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1080016896, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "default", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1078984704, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 4, "[", "name", "slot floatlist", "]", "[", "type", "floatlist", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1072693248, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "default", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 5, "[", "name", "slot int", "]", "[", "type", "int", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1080016896, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "default", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1078984704, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 6, "[", "name", "slot float", "]", "[", "type", "float", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1072693248, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "default", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 7, "[", "name", "slot text", "]", "[", "type", "text", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 8, "[", "name", "slot filelist", "]", "[", "type", "filelist", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1080213504, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 9, "[", "name", "slot spat", "]", "[", "type", "spat", "]", "[", "key", 0, "]", "[", "range", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1076101120, "]", "[", "slope", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "]", "[", "representation", "]", "[", "temporalmode", "relative", "]", "[", "extend", 0, "]", "[", "width", "auto", "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 10, "[", "name", "slot llll", "]", "[", "type", "llll", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 11, "[", "name", "slot 11", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 12, "[", "name", "slot 12", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 13, "[", "name", "slot 13", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 14, "[", "name", "slot 14", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 15, "[", "name", "slot 15", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 16, "[", "name", "slot 16", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 17, "[", "name", "slot 17", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 18, "[", "name", "slot 18", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 19, "[", "name", "slot 19", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 20, "[", "name", "dynamics", "]", "[", "type", "dynamics", "]", "[", "key", "d", "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079738368, "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 21, "[", "name", "lyrics", "]", "[", "type", "text", "]", "[", "key", "l", "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 0, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 22, "[", "name", "articulations", "]", "[", "type", "articulations", "]", "[", "key", "a", "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079738368, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 23, "[", "name", "notehead", "]", "[", "type", "notehead", "]", "[", "key", "h", "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079738368, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 24, "[", "name", "annotation", "]", "[", "type", "text", "]", "[", "key", "t", "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 25, "[", "name", "slot 25", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 26, "[", "name", "slot 26", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 27, "[", "name", "slot 27", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 28, "[", "name", "slot 28", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 29, "[", "name", "slot 29", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "[", 30, "[", "name", "slot 30", "]", "[", "type", "none", "]", "[", "key", 0, "]", "[", "temporalmode", "none", "]", "[", "extend", 0, "]", "[", "width", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1079574528, "]", "[", "height", "auto", "]", "[", "copywhensplit", 1, "]", "[", "access", "readandwrite", "]", "[", "follownotehead", 0, "]", "]", "]", "[", "commands", "[", 1, "[", "name", "command", "]", "[", "note", "note", "]", "[", "chord", "chord", "]", "[", "rest", "rest", "]", "[", "marker", "marker", "]", "[", "start", "none", "]", "[", "end", "none", "]", "[", "key", 0, "]", "]", "[", 2, "[", "name", "command", "]", "[", "note", "note", "]", "[", "chord", "chord", "]", "[", "rest", "rest", "]", "[", "marker", "marker", "]", "[", "start", "none", "]", "[", "end", "none", "]", "[", "key", 0, "]", "]", "[", 3, "[", "name", "command", "]", "[", "note", "note", "]", "[", "chord", "chord", "]", "[", "rest", "rest", "]", "[", "marker", "marker", "]", "[", "start", "none", "]", "[", "end", "none", "]", "[", "key", 0, "]", "]", "[", 4, "[", "name", "command", "]", "[", "note", "note", "]", "[", "chord", "chord", "]", "[", "rest", "rest", "]", "[", "marker", "marker", "]", "[", "start", "none", "]", "[", "end", "none", "]", "[", "key", 0, "]", "]", "[", 5, "[", "name", "command", "]", "[", "note", "note", "]", "[", "chord", "chord", "]", "[", "rest", "rest", "]", "[", "marker", "marker", "]", "[", "start", "none", "]", "[", "end", "none", "]", "[", "key", 0, "]", "]", "]", "[", "groups", "]", "[", "markers", "]", "[", "midichannels", 1, 2, "]", "[", "articulationinfo", "]", "[", "noteheadinfo", "]", "[", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 0, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086504960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1081593660, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833783, 1082252141, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1082642236, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089009, 1083032332, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833783, 1083300717, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655766, 1083495765, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1083690812, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267026, 1083885860, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089008, 1084080908, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922791, 1084251769, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086716160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833782, 1084349293, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744773, 1084446817, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655764, 1084544341, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566755, 1084641865, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445042, 1084739388, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356033, 1084836912, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267024, 1084934436, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178015, 1085031960, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089006, 1085129484, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4294967293, 1085227007, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922790, 1085300345, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086504960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878286, 1085349107, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833782, 1085397869, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789278, 1085446631, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744774, 1085495393, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700270, 1085544155, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655766, 1085592917, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611262, 1085641679, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566758, 1085690441, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522254, 1085739203, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445046, 1085787964, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400542, 1085836726, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086716160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356038, 1085885488, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311534, 1085934250, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267030, 1085983012, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222526, 1086031774, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178022, 1086080536, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133518, 1086129298, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089014, 1086178060, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044510, 1086226822, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 6, 1086275584, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922798, 1086324345, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922795, 1086348921, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086504960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400543, 1086373302, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878291, 1086397683, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356039, 1086422064, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833787, 1086446445, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311535, 1086470826, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789283, 1086495207, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267031, 1086519588, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744779, 1086543969, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222527, 1086568350, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700275, 1086592731, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178023, 1086617112, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086716160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655771, 1086641493, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133519, 1086665874, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611267, 1086690255, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089015, 1086714636, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566763, 1086739017, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044511, 1086763398, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522259, 1086787779, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 7, 1086812160, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445051, 1086836540, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922799, 1086860921, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400547, 1086885302, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086504960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878295, 1086909683, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356043, 1086934064, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833791, 1086958445, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311539, 1086982826, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789287, 1087007207, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267035, 1087031588, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744783, 1087055969, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222531, 1087080350, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700279, 1087104731, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178027, 1087129112, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655775, 1087153493, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086716160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133523, 1087177874, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086696960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611271, 1087202255, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086677760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089019, 1087226636, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086658560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566767, 1087251017, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086639360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044515, 1087275398, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086620160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522263, 1087299779, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086600960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 11, 1087324160, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086581760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445055, 1087348540, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086562560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922803, 1087372921, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086543360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700275, 1087385307, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086524160, "_x_x_x_x_bach_float64_x_x_x_x_", 3067833783, 1082252141, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", 0, "]", "[", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1084178432, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086556160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878287, 1084300531, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789278, 1084398055, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700269, 1084495579, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611260, 1084593103, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522251, 1084690627, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400538, 1084788150, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311529, 1084885674, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222520, 1084983198, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133511, 1085080722, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044502, 1085178246, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922789, 1085275769, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086767360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400538, 1085324726, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356034, 1085373488, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311530, 1085422250, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084 ],
                    "whole_roll_data_0000000001": [ 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267026, 1085471012, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222522, 1085519774, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178018, 1085568536, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133514, 1085617298, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089010, 1085666060, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044506, 1085714822, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2, 1085763584, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922794, 1085812345, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086556160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878290, 1085861107, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833786, 1085909869, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789282, 1085958631, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744778, 1086007393, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700274, 1086056155, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655770, 1086104917, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611266, 1086153679, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566762, 1086202441, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522258, 1086251203, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445050, 1086299964, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700273, 1086336731, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086767360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178021, 1086361112, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655769, 1086385493, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133517, 1086409874, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611265, 1086434255, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089013, 1086458636, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566761, 1086483017, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044509, 1086507398, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522257, 1086531779, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 5, 1086556160, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445049, 1086580540, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922797, 1086604921, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086556160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400545, 1086629302, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878293, 1086653683, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356041, 1086678064, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833789, 1086702445, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311537, 1086726826, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789285, 1086751207, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267033, 1086775588, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744781, 1086799969, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222529, 1086824350, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700277, 1086848731, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1636178025, 1086873112, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086767360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1431655773, 1086897493, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1227133521, 1086921874, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1022611269, 1086946255, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089017, 1086970636, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566765, 1086995017, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044513, 1087019398, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522261, 1087043779, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 9, 1087068160, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445053, 1087092540, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3885922801, 1087116921, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3681400549, 1087141302, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086556160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3476878297, 1087165683, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3272356045, 1087190064, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 3067833793, 1087214445, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311541, 1087238826, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789289, 1087263207, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267037, 1087287588, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744785, 1087311969, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222533, 1087336350, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700281, 1087360731, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 818089014, 1087379212, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2863311536, 1087391402, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086767360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 613566762, 1087403593, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086748160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2658789284, 1087415783, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086728960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 409044510, 1087427974, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086709760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2454267032, 1087440164, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086690560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 204522258, 1087452355, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086671360, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2249744780, 1087464545, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086652160, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 6, 1087476736, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086632960, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 2045222528, 1087488926, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086613760, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 4090445050, 1087501116, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086594560, "_x_x_x_x_bach_float64_x_x_x_x_", 4090445044, 1080545084, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", "[", "_x_x_x_x_bach_float64_x_x_x_x_", 1840700276, 1087513307, "[", "_x_x_x_x_bach_float64_x_x_x_x_", 0, 1086575360, "_x_x_x_x_bach_float64_x_x_x_x_", 3067833783, 1082252141, 80, "[", "slots", "[", 22, "staccato", "]", "]", 0, "]", 0, "]", 0, "]" ],
                    "whole_roll_data_count": [ 2 ]
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-16",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 18.0, 32.0, 832.0, 20.0 ],
                    "text": "Test if the software is working (installation, model, prompt and algorithms)."
                }
            },
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 72.0, 504.0, 266.0, 22.0 ],
                    "text": "bachmcp.server local @model qwen3.8-27b-4bit"
                }
            },
            {
                "box": {
                    "args": [ "hello-local", "generator" ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-20",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.algorithm.maxpat",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "", "", "" ],
                    "patching_rect": [ 727.0, 396.0, 288.0, 365.0 ],
                    "viewvisibility": 1
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-13", 0 ],
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-1", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-20", 0 ],
                    "source": [ "obj-12", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 0 ],
                    "order": 1,
                    "source": [ "obj-14", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-29", 0 ],
                    "order": 0,
                    "source": [ "obj-14", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "midpoints": [ 162.5, 210.0, 81.5, 210.0 ],
                    "source": [ "obj-17", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-10", 0 ],
                    "source": [ "obj-2", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-21", 0 ],
                    "source": [ "obj-20", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-25", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-29", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-1", 0 ],
                    "midpoints": [ 300.5, 489.0, 81.5, 489.0 ],
                    "source": [ "obj-31", 0 ]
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
                    "destination": [ "obj-2", 0 ],
                    "source": [ "obj-9", 0 ]
                }
            }
        ],
        "autosave": 0
    }
}