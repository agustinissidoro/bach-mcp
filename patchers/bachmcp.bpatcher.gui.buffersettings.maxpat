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
   200.0,
   120.0,
   760.0,
   780.0
  ],
  "openinpresentation": 1,
  "boxes": [
   {
    "box": {
     "id": "obj-1",
     "maxclass": "textedit",
     "numinlets": 1,
     "numoutlets": 4,
     "outlettype": [
      "",
      "int",
      "",
      ""
     ],
     "parameter_enable": 0,
     "keymode": 0,
     "outputmode": 1,
     "wordwrap": 1,
     "patching_rect": [
      30.0,
      60.0,
      320.0,
      84.0
     ],
     "presentation": 1,
     "presentation_rect": [
      0.0,
      0.0,
      360.0,
      100.0
     ],
     "varname": "prompt_box",
     "fontsize": 12.0,
     "bgcolor": [
      0.14,
      0.145,
      0.16,
      1.0
     ],
     "textcolor": [
      0.9,
      0.91,
      0.93,
      1.0
     ],
     "bordercolor": [
      0.22,
      0.225,
      0.245,
      1.0
     ],
     "rounded": 4.0,
     "fontname": "Arial"
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      30.0,
      160.0,
      115.0,
      22.0
     ],
     "text": "prepend prompt_text"
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      250.0,
      160.0,
      57.0,
      22.0
     ],
     "text": "deferlow"
    }
   },
   {
    "box": {
     "id": "obj-4",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "patching_rect": [
      250.0,
      190.0,
      29.5,
      22.0
     ],
     "text": "t b"
    }
   },
   {
    "box": {
     "embed": 0,
     "filename": "bachmcp.gui.buffersettings.v8ui.js",
     "id": "obj-10",
     "maxclass": "v8ui",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "parameter_enable": 0,
     "patching_rect": [
      30.0,
      230.0,
      320.0,
      330.0
     ],
     "presentation": 1,
     "presentation_rect": [
      0.0,
      104.0,
      360.0,
      426.0
     ],
     "textfile": {
      "filename": "bachmcp.gui.buffersettings.v8ui.js",
      "flags": 0,
      "embed": 0,
      "autowatch": 1
     },
     "varname": "panel"
    }
   },
   {
    "box": {
     "id": "obj-11",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      30.0,
      580.0,
      108.0,
      22.0
     ],
     "text": "route get_settings"
    }
   },
   {
    "box": {
     "id": "obj-12",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "bang"
     ],
     "patching_rect": [
      30.0,
      610.0,
      29.5,
      22.0
     ],
     "text": "t b"
    }
   },
   {
    "box": {
     "id": "obj-13",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      30.0,
      640.0,
      100.0,
      22.0
     ],
     "text": "zl.reg #0settings"
    }
   },
   {
    "box": {
     "id": "obj-14",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      30.0,
      670.0,
      121.0,
      22.0
     ],
     "text": "prepend get_settings"
    }
   },
   {
    "box": {
     "comment": "to a bachmcp.renderer~ or bachmcp.soundrender~",
     "id": "obj-20",
     "index": 1,
     "maxclass": "outlet",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      30.0,
      720.0,
      30.0,
      30.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-15",
     "maxclass": "newobj",
     "numinlets": 3,
     "numoutlets": 3,
     "outlettype": [
      "",
      "",
      ""
     ],
     "patching_rect": [
      260.0,
      580.0,
      135.0,
      22.0
     ],
     "text": "route field prompt_box"
    }
   },
   {
    "box": {
     "id": "obj-16",
     "maxclass": "textedit",
     "numinlets": 1,
     "numoutlets": 4,
     "outlettype": [
      "",
      "int",
      "",
      ""
     ],
     "parameter_enable": 0,
     "keymode": 1,
     "outputmode": 1,
     "lines": 1,
     "patching_rect": [
      260.0,
      620.0,
      320.0,
      22.0
     ],
     "presentation": 1,
     "presentation_rect": [
      0.0,
      534.0,
      360.0,
      26.0
     ],
     "varname": "field",
     "fontsize": 12.0,
     "bgcolor": [
      0.14,
      0.145,
      0.16,
      1.0
     ],
     "textcolor": [
      0.9,
      0.91,
      0.93,
      1.0
     ],
     "bordercolor": [
      0.22,
      0.225,
      0.245,
      1.0
     ],
     "rounded": 4.0,
     "fontname": "Arial"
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
      260.0,
      660.0,
      107.0,
      22.0
     ],
     "text": "prepend field_text"
    }
   },
   {
    "box": {
     "id": "obj-18",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      400.0,
      190.0,
      80.0,
      22.0
     ],
     "text": "r #0settings"
    }
   },
   {
    "box": {
     "comment": "settings dictionary <name> (optional: the reply comes by its own receive)",
     "id": "obj-21",
     "index": 1,
     "maxclass": "inlet",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      500.0,
      190.0,
      30.0,
      30.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-30",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      380.0,
      30.0,
      330.0,
      100.0
     ],
     "linecount": 7,
     "text": "[bachmcp.gui.buffersettings] becomes this bpatcher (bachmcp.bpatcher.replace.js). Its outlet -> a bachmcp.renderer~ or bachmcp.soundrender~. The panel asks get_settings with this patch's own receive name (#0settings): the instance answers settings dictionary <name> there, no cord back needed. Prompt above, the field below (the setting being edited). Resize the bpatcher: the panel lays the prompt, itself and the field out again. bachmcp.gui.buffersettings.v8ui.js says the rest."
    }
   }
  ],
  "lines": [
   {
    "patchline": {
     "destination": [
      "obj-2",
      0
     ],
     "source": [
      "obj-1",
      0
     ]
    }
   },
   {
    "patchline": {
     "destination": [
      "obj-3",
      0
     ],
     "source": [
      "obj-1",
      3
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
      "obj-3",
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
     "source": [
      "obj-4",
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
      "obj-2",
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
      "obj-10",
      0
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
      "obj-11",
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
      "obj-12",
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
      "obj-14",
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
      "obj-11",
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
      "obj-10",
      1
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
      "obj-15",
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
     "source": [
      "obj-15",
      1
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
      "obj-16",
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
      "obj-17",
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
      "obj-18",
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
      "obj-21",
      0
     ]
    }
   }
  ]
 }
}