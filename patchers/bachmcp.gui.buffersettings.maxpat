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
   100.0,
   100.0,
   440.0,
   200.0
  ],
  "boxes": [
   {
    "box": {
     "id": "obj-1",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      20.0,
      20.0,
      72.0,
      22.0
     ],
     "text": "patcherargs buffersettings"
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      20.0,
      60.0,
      400.0,
      22.0
     ],
     "text": "v8 bachmcp.bpatcher.replace.js bachmcp.bpatcher.gui.buffersettings 360 560"
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      20.0,
      100.0,
      380.0,
      47.0
     ],
     "linecount": 3,
     "text": "[bachmcp.gui.buffersettings] becomes [bpatcher @name bachmcp.bpatcher.gui.buffersettings]: the prompt and every buffer setting of the bachmcp.renderer~ / bachmcp.soundrender~ its outlet goes to (bachmcp.bpatcher.replace.js). patcherargs needs a default word: with no argument it says nothing and the box would stay as it is."
    }
   },
   {
    "box": {
     "comment": "Max lists a patcher as an object only if it has an inlet or an outlet",
     "id": "obj-4",
     "index": 1,
     "maxclass": "outlet",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      340.0,
      20.0,
      30.0,
      30.0
     ]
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
   }
  ]
 }
}