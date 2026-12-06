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
            34.0,
            92.0,
            1560.0,
            1060.0
        ],
        "boxes": [
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-102",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        130.0,
                        740.0,
                        395.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-115",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        770.0,
                        130.0,
                        780.0,
                        395.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-127",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        530.0,
                        1536.0,
                        515.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "angle": 270.0,
                    "background": 1,
                    "bgcolor": [
                        0.7254901960784313,
                        0.7254901960784313,
                        0.7254901960784313,
                        1.0
                    ],
                    "id": "obj-146",
                    "maxclass": "panel",
                    "mode": 0,
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        1050.0,
                        800.0,
                        500.0,
                        235.0
                    ],
                    "proportion": 0.5
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "UI utilities: type, chat and tune without leaving the patch\n\nFour small pieces make the daily work comfortable: bachmcp.prompt (where you write), bachmcp.chat (the chat page), bachmcp.gui.params (the panel of an algorithm's parameters) and bachmcp.value (a bach.roll the model can read). The first three are meant to be used together with the server; bachmcp.value only needs a name.",
                    "linecount": 5,
                    "fontface": 1,
                    "id": "obj-101",
                    "patching_rect": [
                        14.0,
                        12.0,
                        900.0,
                        81.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "1) bachmcp.prompt: a prompt box that is nice to type in",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-103",
                    "patching_rect": [
                        24.0,
                        138.0,
                        560.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "color": [
                        1,
                        1,
                        1,
                        1
                    ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "parameter_enable": 0,
                    "prompt_sent": 0,
                    "prompt_text": "an algorithm that creates tonal counterpoint",
                    "id": "obj-104",
                    "patching_rect": [
                        24.0,
                        170.0,
                        420.0,
                        120.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Click it and type. Enter sends, Shift+Enter is a new line. The whole text leaves as ONE symbol (commas, quotes and new lines included), already as a prompt message: connect it straight to an instance.",
                    "linecount": 5,
                    "id": "obj-105",
                    "patching_rect": [
                        460.0,
                        170.0,
                        280.0,
                        81.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "After sending, the text stays dimmed until you click it again. Cmd+Z / Cmd+Shift+Z undo and redo (20 steps). It is saved with the patch and works with pattr and preset.",
                    "linecount": 4,
                    "id": "obj-106",
                    "patching_rect": [
                        460.0,
                        262.0,
                        280.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "color": [
                        1,
                        1,
                        1,
                        1
                    ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "parameter_enable": 0,
                    "prompt_sent": 0,
                    "prompt_text": "pass the notes through unchanged",
                    "negative": 1,
                    "prompt_negative_text": "parallel fifths, parallel octaves",
                    "id": "obj-107",
                    "patching_rect": [
                        24.0,
                        330.0,
                        420.0,
                        100.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "@negative 1 adds a second text, the NEGATIVE prompt: what you do NOT want. It leaves first, so the instance already knows it when the positive prompt arrives. No need to manage any order.",
                    "linecount": 5,
                    "id": "obj-108",
                    "patching_rect": [
                        460.0,
                        330.0,
                        280.0,
                        81.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "messages:",
                    "linecount": 1,
                    "id": "obj-109",
                    "patching_rect": [
                        24.0,
                        450.0,
                        100.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "set select chords with major 5ths",
                    "id": "obj-110",
                    "patching_rect": [
                        24.0,
                        472.0,
                        243.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "append and only the first beat",
                    "id": "obj-111",
                    "patching_rect": [
                        24.0,
                        500.0,
                        222.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "clear",
                    "id": "obj-112",
                    "patching_rect": [
                        300.0,
                        472.0,
                        47.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "paste",
                    "id": "obj-113",
                    "patching_rect": [
                        355.0,
                        472.0,
                        47.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "set replaces the text without sending; append adds to it; clear empties it; paste inserts the clipboard; bang sends what is typed; undo / redo as the keys.",
                    "linecount": 4,
                    "id": "obj-114",
                    "patching_rect": [
                        440.0,
                        448.0,
                        300.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "2) bachmcp.chat: the chat page, inside Max",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-116",
                    "patching_rect": [
                        780.0,
                        138.0,
                        600.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The server serves a chat page (http://<url>:<url_port>, default 127.0.0.1:8090) that you can open in any browser. bachmcp.chat shows that same page in a window of Max. A full history is kept in your playground (prompts/<name>.jsonl).",
                    "linecount": 3,
                    "id": "obj-117",
                    "patching_rect": [
                        780.0,
                        170.0,
                        520.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "open",
                    "id": "obj-118",
                    "patching_rect": [
                        780.0,
                        260.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "floating 1",
                    "id": "obj-119",
                    "patching_rect": [
                        830.0,
                        260.0,
                        82.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "bachmcp.chat @floating 0 @auto_open 0",
                    "id": "obj-120",
                    "patching_rect": [
                        780.0,
                        310.0,
                        250.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "open (or double-click it) shows the window. floating 1 keeps it above other windows. @auto_open 1 opens it when the server starts.",
                    "linecount": 2,
                    "id": "obj-121",
                    "patching_rect": [
                        1050.0,
                        255.0,
                        480.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Needs bachmcp.server running (start it in section 3).",
                    "linecount": 1,
                    "id": "obj-122",
                    "patching_rect": [
                        780.0,
                        350.0,
                        760.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "bachmcp.chat is already embedded in bachmcp.server: you do not need to create one. Send open (page in Max's window) or openbrowser (your system browser) to the server instead:",
                    "linecount": 2,
                    "fontface": 1,
                    "bgcolor": [
                        1.0,
                        0.0,
                        0.0,
                        1.0
                    ],
                    "id": "obj-123",
                    "patching_rect": [
                        780.0,
                        385.0,
                        760.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "open",
                    "id": "obj-124",
                    "patching_rect": [
                        780.0,
                        460.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "open_browser",
                    "id": "obj-125",
                    "patching_rect": [
                        830.0,
                        460.0,
                        96.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "s to.server",
                    "id": "obj-126",
                    "patching_rect": [
                        960.0,
                        460.0,
                        91.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "3) The parameter panel: bachmcp.gui.params",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-128",
                    "patching_rect": [
                        24.0,
                        533.0,
                        760.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        "int"
                    ],
                    "parameter_enable": 0,
                    "id": "obj-129",
                    "patching_rect": [
                        24.0,
                        570.0,
                        24.0,
                        24.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [
                        "dictionary",
                        ""
                    ],
                    "text": "bachmcp.server claude",
                    "id": "obj-130",
                    "patching_rect": [
                        24.0,
                        640.0,
                        163.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "r to.server",
                    "id": "obj-131",
                    "patching_rect": [
                        154.0,
                        600.0,
                        91.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "start it",
                    "linecount": 1,
                    "id": "obj-132",
                    "patching_rect": [
                        60.0,
                        568.0,
                        70.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "The panel is part of bachmcp.bpatcher.algorithm (and of the typed boxes bachmcp.generator, .transformer and .selector). It builds itself from the 'params' block of the algorithm file the model writes:",
                    "linecount": 6,
                    "id": "obj-133",
                    "patching_rect": [
                        24.0,
                        675.0,
                        250.0,
                        96.0
                    ]
                }
            },
            {
                "box": {
                    "args": [
                        "ui-demo",
                        "transformer"
                    ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.algorithm.maxpat",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "offset": [
                        0.0,
                        0.0
                    ],
                    "outlettype": [
                        "",
                        "",
                        ""
                    ],
                    "viewvisibility": 1,
                    "id": "obj-134",
                    "patching_rect": [
                        300.0,
                        570.0,
                        288.0,
                        365.0
                    ]
                }
            },
            {
                "box": {
                    "color": [
                        1,
                        1,
                        1,
                        1
                    ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "parameter_enable": 0,
                    "prompt_sent": 0,
                    "prompt_text": "a transformer with sliders for density and transposition, a menu and a toggle",
                    "id": "obj-135",
                    "patching_rect": [
                        610.0,
                        570.0,
                        420.0,
                        100.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Prompt it and watch cards appear: one per parameter. Move a slider and the score is processed again at once (auto_dump).",
                    "linecount": 2,
                    "id": "obj-136",
                    "patching_rect": [
                        610.0,
                        690.0,
                        420.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "What a parameter becomes:\n- slider: a number (range, step, unit)\n- range: two handles, low and high\n- toggle: on / off\n- menu: one of a list of options\n- seed: a random seed with a re-roll\n- curve: breakpoint envelope\n- list: a multislider\nBeside them: the algorithm's description and the runner's options.",
                    "linecount": 9,
                    "id": "obj-137",
                    "patching_rect": [
                        1050.0,
                        570.0,
                        480.0,
                        141.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Hover over a card's name to read what the model says it does. Values are saved with the patch and work with pattr and pattrstorage if you give the panel a scripting name.",
                    "linecount": 3,
                    "id": "obj-138",
                    "patching_rect": [
                        1050.0,
                        735.0,
                        480.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Messages the panel and its instance understand (send them to the bpatcher):",
                    "linecount": 3,
                    "id": "obj-139",
                    "patching_rect": [
                        24.0,
                        800.0,
                        250.0,
                        51.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "open",
                    "id": "obj-140",
                    "patching_rect": [
                        300.0,
                        950.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "auto_dump 0",
                    "id": "obj-141",
                    "patching_rect": [
                        340.0,
                        950.0,
                        89.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "bypass 1",
                    "id": "obj-142",
                    "patching_rect": [
                        430.0,
                        950.0,
                        68.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "snap 1",
                    "id": "obj-143",
                    "patching_rect": [
                        500.0,
                        950.0,
                        54.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [
                        ""
                    ],
                    "text": "bang",
                    "id": "obj-144",
                    "patching_rect": [
                        560.0,
                        950.0,
                        40.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "open: show the algorithm's code in an editor. auto_dump 0: stop re-running on every change (then send bang). bypass 1: pass the score through unchanged. snap 1: sliders land on their step. bang: run and output.",
                    "linecount": 2,
                    "id": "obj-145",
                    "patching_rect": [
                        300.0,
                        985.0,
                        740.0,
                        36.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "4) bachmcp.value: let the model read another roll",
                    "linecount": 1,
                    "fontface": 1,
                    "id": "obj-147",
                    "patching_rect": [
                        1060.0,
                        808.0,
                        480.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Name it and feed it a bach.roll (gathered syntax): [bachmcp.value drums]. The model can then read that score by its name (read_score source=drums), without it being a generator, transformer or selector. It has no conversation and is never the active instance.",
                    "linecount": 4,
                    "id": "obj-148",
                    "patching_rect": [
                        1060.0,
                        835.0,
                        480.0,
                        66.0
                    ]
                }
            },
            {
                "box": {
                    "bwcompatibility": 80901,
                    "defaultnoteslots": [
                        "null"
                    ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "fontsize": 12.0,
                    "loop": [
                        0.0,
                        1000.0
                    ],
                    "maxclass": "bach.roll",
                    "numinlets": 6,
                    "numoutlets": 8,
                    "numvoices": 1,
                    "out": "nnnnnnnn",
                    "outlettype": [
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                        ""
                    ],
                    "pitcheditrange": [
                        "null"
                    ],
                    "stafflines": [
                        5
                    ],
                    "textcolor": [
                        0,
                        0,
                        0,
                        1
                    ],
                    "versionnumber": 80901,
                    "voicenames": [
                        "[",
                        "]"
                    ],
                    "voicespacing": [
                        0.0,
                        17.0
                    ],
                    "id": "obj-149",
                    "patching_rect": [
                        1060.0,
                        935.0,
                        300.0,
                        70.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "text": "bachmcp.value drums",
                    "id": "obj-150",
                    "patching_rect": [
                        1380.0,
                        935.0,
                        148.0,
                        22.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Without a name it says: A value must have a name!",
                    "linecount": 1,
                    "id": "obj-151",
                    "patching_rect": [
                        1060.0,
                        1010.0,
                        480.0,
                        21.0
                    ]
                }
            },
            {
                "box": {
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "text": "Resizing: select the bpatcher and drag its corner; the panel follows (bachmcp.gui.resize.js reads the bpatcher's rect), so you can show a narrow or a tall panel in presentation mode.",
                    "linecount": 5,
                    "id": "obj-152",
                    "patching_rect": [
                        24.0,
                        880.0,
                        250.0,
                        81.0
                    ]
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [
                        "obj-104",
                        0
                    ],
                    "source": [
                        "obj-110",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-104",
                        0
                    ],
                    "source": [
                        "obj-111",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-104",
                        0
                    ],
                    "source": [
                        "obj-112",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-104",
                        0
                    ],
                    "source": [
                        "obj-113",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-120",
                        0
                    ],
                    "source": [
                        "obj-118",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-120",
                        0
                    ],
                    "source": [
                        "obj-119",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-126",
                        0
                    ],
                    "source": [
                        "obj-124",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-126",
                        0
                    ],
                    "source": [
                        "obj-125",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-130",
                        0
                    ],
                    "source": [
                        "obj-129",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-130",
                        0
                    ],
                    "source": [
                        "obj-131",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-135",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-140",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-141",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-142",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-143",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-134",
                        0
                    ],
                    "source": [
                        "obj-144",
                        0
                    ]
                }
            },
            {
                "patchline": {
                    "destination": [
                        "obj-150",
                        0
                    ],
                    "source": [
                        "obj-149",
                        0
                    ]
                }
            }
        ],
        "autosave": 0,
        "patchlinecolor": [
            0.592156862745098,
            0.592156862745098,
            0.592156862745098,
            1.0
        ]
    }
}