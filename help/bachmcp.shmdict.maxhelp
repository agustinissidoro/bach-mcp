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
   333.0,
   92.0,
   1068.0,
   853.0
  ],
  "showrootpatcherontab": 0,
  "boxes": [
   {
    "box": {
     "id": "obj-1",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      10.0,
      300.0,
      220.0,
      22.0
     ],
     "saved_object_attributes": {
      "filename": "helpstarter",
      "parameter_enable": 0
     },
     "text": "js helpstarter bachmcp.shmdict"
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "jsui",
     "filename": "helpname.js",
     "jsarguments": [
      "bachmcp.shmdict"
     ],
     "border": 0,
     "ignoreclick": 1,
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "parameter_enable": 0,
     "patching_rect": [
      10.0,
      10.0,
      400.0,
      57.6
     ]
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      10.0,
      205.0,
      65.1,
      22.0
     ],
     "text": "p basic",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [
       {
        "box": {
         "maxclass": "jsui",
         "filename": "helpdetails.js",
         "jsarguments": [
          "bachmcp.shmdict"
         ],
         "border": 0,
         "ignoreclick": 1,
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "parameter_enable": 0,
         "patching_rect": [
          10.0,
          10.0,
          620.0,
          76.0
         ],
         "id": "obj-1"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          100,
          1000.0,
          35.5
         ],
         "text": "The dictionary lives in shared memory (/bachmcp.d.<name>) as JSON text: Python reads and writes that very dictionary (ShmDict in py/bach_mcp/utilities/shmdict.py), with nothing sent over UDP and no file written, so a large, nested dictionary goes as easily as a small one.",
         "linecount": 2,
         "id": "obj-2"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          150,
          700.0,
          21.0
         ],
         "text": "1. Fill a Max dictionary, then send it: dictionary <name> copies it into the memory.",
         "id": "obj-3"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          178,
          130.8,
          23.0
         ],
         "text": "replace tempo 90",
         "id": "obj-4"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          170,
          178,
          218.4,
          23.0
         ],
         "text": "replace notes 6000 6400 6700",
         "id": "obj-5"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          400,
          178,
          196.5,
          23.0
         ],
         "text": "replace voice::name flute",
         "id": "obj-6"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          30,
          212,
          24.0,
          24.0
         ],
         "id": "obj-7"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          60,
          212,
          400.0,
          21.0
         ],
         "text": "bang the dict: dictionary <name> goes out",
         "id": "obj-8"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          30,
          245,
          160.0,
          23.0
         ],
         "text": "dict shmdicthelp-src",
         "id": "obj-9"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          290,
          900.0,
          21.0
         ],
         "text": "2. bang: the memory into a dictionary (with no @target, one the object makes); dictionary <name> goes out the left outlet.",
         "id": "obj-10"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          30,
          318,
          24.0,
          24.0
         ],
         "id": "obj-11"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          75,
          318,
          43.2,
          23.0
         ],
         "text": "info",
         "id": "obj-12"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          125,
          318,
          50.5,
          23.0
         ],
         "text": "clear",
         "id": "obj-13"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          30,
          360,
          211.1,
          23.0
         ],
         "text": "bachmcp.shmdict shmdicthelp",
         "id": "obj-14"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          30,
          400,
          420.0,
          180.0
         ],
         "id": "obj-15"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          470,
          400,
          108.9,
          23.0
         ],
         "text": "print shmdict",
         "id": "obj-16"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          470,
          435,
          420.0,
          50.0
         ],
         "text": "right outlet: bang when dictionary, source, target, clear or bang is done; info: name, shm, bytes, capacity, serial",
         "linecount": 3,
         "id": "obj-17"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          470,
          495,
          420.0,
          35.5
         ],
         "text": "left outlet: dictionary <name>, the one just written (the target, or the object's own)",
         "linecount": 2,
         "id": "obj-18"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          600,
          1000.0,
          35.5
         ],
         "text": "Argument: [name], at most 20 characters; none: the object makes one up (get_name). The memory is removed when the object that made it is freed; other objects and programs under the same name share it. The top level is always a dictionary (a JSON object).",
         "linecount": 2,
         "id": "obj-19"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          650,
          1000.0,
          35.5
         ],
         "text": "@verbose 1 posts \"python written <name>\" in the Max console each time Python writes the dictionary; @notify 1 is what outputs it by itself (see the python tab).",
         "linecount": 2,
         "id": "obj-20"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-4",
          0
         ],
         "destination": [
          "obj-9",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-5",
          0
         ],
         "destination": [
          "obj-9",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-6",
          0
         ],
         "destination": [
          "obj-9",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "obj-9",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-9",
          0
         ],
         "destination": [
          "obj-14",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-11",
          0
         ],
         "destination": [
          "obj-14",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-12",
          0
         ],
         "destination": [
          "obj-14",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-13",
          0
         ],
         "destination": [
          "obj-14",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-14",
          0
         ],
         "destination": [
          "obj-15",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-14",
          1
         ],
         "destination": [
          "obj-16",
          0
         ]
        }
       }
      ]
     },
     "varname": "basic_tab"
    }
   },
   {
    "box": {
     "id": "obj-4",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      105.1,
      205.0,
      65.1,
      22.0
     ],
     "text": "p dicts",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [
       {
        "box": {
         "maxclass": "jsui",
         "filename": "helpdetails.js",
         "jsarguments": [
          "bachmcp.shmdict"
         ],
         "border": 0,
         "ignoreclick": 1,
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "parameter_enable": 0,
         "patching_rect": [
          10.0,
          10.0,
          620.0,
          76.0
         ],
         "id": "obj-1"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          100,
          1000.0,
          35.5
         ],
         "text": "@source: the named Max dictionary the memory is filled from. As a message, source also copies it now. Given as an argument, it is read once the patcher is loaded, so its dict may come later in the patch.",
         "linecount": 2,
         "id": "obj-2"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          150,
          1000.0,
          35.5
         ],
         "text": "@target: the named Max dictionary bang writes into, cleared first (made if there is none). As a message, target also writes now. target alone: no target, bang writes the object's own dictionary again.",
         "linecount": 2,
         "id": "obj-3"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          620,
          205,
          160.0,
          23.0
         ],
         "text": "replace title shared",
         "id": "obj-4"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          780,
          205,
          116.2,
          23.0
         ],
         "text": "replace size 3",
         "id": "obj-5"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          620,
          240,
          145.4,
          23.0
         ],
         "text": "dict shmdicthelp-a",
         "id": "obj-6"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          780,
          240,
          200.0,
          21.0
         ],
         "text": "a source",
         "id": "obj-7"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          215,
          160.0,
          23.0
         ],
         "text": "source shmdicthelp-a",
         "id": "obj-8"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          250,
          160.0,
          23.0
         ],
         "text": "target shmdicthelp-b",
         "id": "obj-9"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          200,
          250,
          57.8,
          23.0
         ],
         "text": "target",
         "id": "obj-10"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          30,
          285,
          24.0,
          24.0
         ],
         "id": "obj-11"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          60,
          285,
          320.0,
          21.0
         ],
         "text": "bang: to the target (or the own dictionary)",
         "id": "obj-12"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          30,
          325,
          554.2,
          23.0
         ],
         "text": "bachmcp.shmdict shmdicthelp-io @source shmdicthelp-a @target shmdicthelp-b",
         "id": "obj-13"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          30,
          370,
          420.0,
          160.0
         ],
         "id": "obj-14"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          470,
          370,
          108.9,
          23.0
         ],
         "text": "print shmdict",
         "id": "obj-15"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          620,
          290,
          24.0,
          24.0
         ],
         "id": "obj-16"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          620,
          325,
          145.4,
          23.0
         ],
         "text": "dict shmdicthelp-b",
         "id": "obj-17"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          780,
          325,
          200.0,
          21.0
         ],
         "text": "the target",
         "id": "obj-18"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          620,
          370,
          420.0,
          160.0
         ],
         "id": "obj-19"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          620,
          540,
          420.0,
          21.0
         ],
         "text": "shmdicthelp-b, the target: bang the dict to see it here.",
         "id": "obj-20"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-4",
          0
         ],
         "destination": [
          "obj-6",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-5",
          0
         ],
         "destination": [
          "obj-6",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-8",
          0
         ],
         "destination": [
          "obj-13",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-9",
          0
         ],
         "destination": [
          "obj-13",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-10",
          0
         ],
         "destination": [
          "obj-13",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-11",
          0
         ],
         "destination": [
          "obj-13",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-13",
          0
         ],
         "destination": [
          "obj-14",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-13",
          1
         ],
         "destination": [
          "obj-15",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-16",
          0
         ],
         "destination": [
          "obj-17",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-17",
          0
         ],
         "destination": [
          "obj-19",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "obj-5",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      200.2,
      205.0,
      72.4,
      22.0
     ],
     "text": "p python",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [
       {
        "box": {
         "maxclass": "jsui",
         "filename": "helpdetails.js",
         "jsarguments": [
          "bachmcp.shmdict"
         ],
         "border": 0,
         "ignoreclick": 1,
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "parameter_enable": 0,
         "patching_rect": [
          10.0,
          10.0,
          620.0,
          76.0
         ],
         "id": "obj-1"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          100,
          1000.0,
          50.0
         ],
         "text": "Python works on the same dictionary. Start the example (examples/python/shmdicts.py) with bachmcp.python, then call its functions: each one writes the dictionary, which tells the object. With @notify 1 the object then outputs it by itself, as for bang; with 0, the next bang does.",
         "linecount": 3,
         "id": "obj-2"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          175,
          240.3,
          23.0
         ],
         "text": "run examples/python/shmdicts.py",
         "id": "obj-3"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          205,
          269.5,
          23.0
         ],
         "text": "call set shmdicthelp-py title hello",
         "id": "obj-4"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          235,
          254.9,
          23.0
         ],
         "text": "call set shmdicthelp-py row 1 2 3",
         "id": "obj-5"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          265,
          298.7,
          23.0
         ],
         "text": "call transpose shmdicthelp-py notes 200",
         "id": "obj-6"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          295,
          225.7,
          23.0
         ],
         "text": "call get shmdicthelp-py notes",
         "id": "obj-7"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          325,
          189.2,
          23.0
         ],
         "text": "call keys shmdicthelp-py",
         "id": "obj-8"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          355,
          218.4,
          23.0
         ],
         "text": "call big shmdicthelp-py 2000",
         "id": "obj-9"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          385,
          196.5,
          23.0
         ],
         "text": "call watch shmdicthelp-py",
         "id": "obj-10"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          415,
          35.9,
          23.0
         ],
         "text": "eof",
         "id": "obj-11"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          175,
          260.0,
          21.0
         ],
         "text": "start the script (relative to @folder)",
         "id": "obj-12"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          205,
          260.0,
          21.0
         ],
         "text": "one key",
         "id": "obj-13"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          235,
          260.0,
          21.0
         ],
         "text": "several values: a list",
         "id": "obj-14"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          265,
          260.0,
          21.0
         ],
         "text": "every number under notes + 200 midicents",
         "id": "obj-15"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          295,
          260.0,
          21.0
         ],
         "text": "one key's value, out the left outlet",
         "id": "obj-16"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          325,
          260.0,
          21.0
         ],
         "text": "the keys",
         "id": "obj-17"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          355,
          260.0,
          21.0
         ],
         "text": "2000 notes as nested dicts (~150 KB): bigger than UDP",
         "id": "obj-18"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          385,
          260.0,
          21.0
         ],
         "text": "Python waits for Max: changed ...",
         "id": "obj-19"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          340,
          415,
          260.0,
          21.0
         ],
         "text": "end the script",
         "id": "obj-20"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 3,
         "outlettype": [
          "",
          "",
          ""
         ],
         "patching_rect": [
          30,
          457,
          400.9,
          23.0
         ],
         "text": "bachmcp.python @python ../.venv/bin/python @folder ..",
         "id": "obj-21"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          30,
          500,
          116.2,
          23.0
         ],
         "text": "print messages",
         "id": "obj-22"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          185,
          500,
          79.7,
          23.0
         ],
         "text": "print log",
         "id": "obj-23"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          340,
          500,
          101.6,
          23.0
         ],
         "text": "print status",
         "id": "obj-24"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          620,
          175,
          218.4,
          23.0
         ],
         "text": "replace notes 6000 6400 6700",
         "id": "obj-25"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          840,
          175,
          50.5,
          23.0
         ],
         "text": "clear",
         "id": "obj-26"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          810,
          210,
          24.0,
          24.0
         ],
         "id": "obj-27"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          840,
          210,
          220.0,
          21.0
         ],
         "text": "bang: the dict into the memory",
         "id": "obj-28"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          620,
          210,
          174.6,
          23.0
         ],
         "text": "dict shmdicthelp-pysrc",
         "id": "obj-29"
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
         "patching_rect": [
          820,
          245,
          24.0,
          24.0
         ],
         "id": "obj-30"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          855,
          245,
          79.7,
          23.0
         ],
         "text": "notify $1",
         "id": "obj-31"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          620,
          245,
          24.0,
          24.0
         ],
         "id": "obj-32"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          620,
          285,
          306.0,
          23.0
         ],
         "text": "bachmcp.shmdict shmdicthelp-py @notify 1",
         "id": "obj-33"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          620,
          325,
          420.0,
          180.0
         ],
         "id": "obj-34"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          950,
          285,
          108.9,
          23.0
         ],
         "text": "print shmdict",
         "id": "obj-35"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          620,
          515,
          420.0,
          50.0
         ],
         "text": "After call watch, a dictionary or clear here comes back from Python as changed shmdicthelp-py <bytes> <keys...>: Max says so whenever it changes the memory.",
         "linecount": 3,
         "id": "obj-36"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          590,
          1000.0,
          35.5
         ],
         "text": "In Python:  d = ShmDict(\"shmdicthelp-py\");  d.read()  (a dict, a copy);  d[\"key\"] = value;  d.update(...);  d.write(data);  d.wait().  A reader never sees a half-written dictionary; one writer at a time.",
         "linecount": 2,
         "id": "obj-37"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-3",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-4",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-5",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-6",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-8",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-9",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-10",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-11",
          0
         ],
         "destination": [
          "obj-21",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-21",
          0
         ],
         "destination": [
          "obj-22",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-21",
          1
         ],
         "destination": [
          "obj-23",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-21",
          2
         ],
         "destination": [
          "obj-24",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-25",
          0
         ],
         "destination": [
          "obj-29",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-27",
          0
         ],
         "destination": [
          "obj-29",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-29",
          0
         ],
         "destination": [
          "obj-33",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-26",
          0
         ],
         "destination": [
          "obj-33",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-32",
          0
         ],
         "destination": [
          "obj-33",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-30",
          0
         ],
         "destination": [
          "obj-31",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-31",
          0
         ],
         "destination": [
          "obj-33",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-33",
          0
         ],
         "destination": [
          "obj-34",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-33",
          1
         ],
         "destination": [
          "obj-35",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "obj-6",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      302.6,
      205.0,
      57.8,
      22.0
     ],
     "text": "p name",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [
       {
        "box": {
         "maxclass": "jsui",
         "filename": "helpdetails.js",
         "jsarguments": [
          "bachmcp.shmdict"
         ],
         "border": 0,
         "ignoreclick": 1,
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "parameter_enable": 0,
         "patching_rect": [
          10.0,
          10.0,
          620.0,
          76.0
         ],
         "id": "obj-1"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10,
          100,
          1000.0,
          35.5
         ],
         "text": "set_name <name> (or name): the object goes to another memory. One already there: it joins it. None: its dictionary comes along to the new name, and the old memory is removed if this object made it.",
         "linecount": 2,
         "id": "obj-2"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          160,
          181.9,
          23.0
         ],
         "text": "set_name shmdicthelp-n2",
         "id": "obj-3"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          230,
          160,
          380.0,
          21.0
         ],
         "text": "joins the memory of the object on the right",
         "id": "obj-4"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          190,
          181.9,
          23.0
         ],
         "text": "set_name shmdicthelp-n3",
         "id": "obj-5"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          230,
          190,
          380.0,
          21.0
         ],
         "text": "nothing there: the dictionary comes along",
         "id": "obj-6"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          220,
          181.9,
          23.0
         ],
         "text": "set_name shmdicthelp-n1",
         "id": "obj-7"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          250,
          72.4,
          23.0
         ],
         "text": "get_name",
         "id": "obj-8"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          110,
          250,
          24.0,
          24.0
         ],
         "id": "obj-9"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          30,
          290,
          400.9,
          23.0
         ],
         "text": "bachmcp.shmdict shmdicthelp-n1 @source shmdicthelp-na",
         "id": "obj-10"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          30,
          330,
          420.0,
          140.0
         ],
         "id": "obj-11"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          470,
          290,
          108.9,
          23.0
         ],
         "text": "print shmdict",
         "id": "obj-12"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          620,
          225,
          152.7,
          23.0
         ],
         "text": "dict shmdicthelp-na",
         "id": "obj-13"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          620,
          190,
          123.5,
          23.0
         ],
         "text": "replace from n1",
         "id": "obj-14"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 4,
         "outlettype": [
          "dictionary",
          "",
          "",
          ""
         ],
         "patching_rect": [
          820,
          225,
          152.7,
          23.0
         ],
         "text": "dict shmdicthelp-nb",
         "id": "obj-15"
        }
       },
       {
        "box": {
         "maxclass": "message",
         "fontsize": 13.0,
         "numinlets": 2,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          820,
          190,
          123.5,
          23.0
         ],
         "text": "replace from n2",
         "id": "obj-16"
        }
       },
       {
        "box": {
         "maxclass": "newobj",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          620,
          290,
          400.9,
          23.0
         ],
         "text": "bachmcp.shmdict shmdicthelp-n2 @source shmdicthelp-nb",
         "id": "obj-17"
        }
       },
       {
        "box": {
         "maxclass": "button",
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          "bang"
         ],
         "parameter_enable": 0,
         "patching_rect": [
          620,
          257,
          24.0,
          24.0
         ],
         "id": "obj-18"
        }
       },
       {
        "box": {
         "maxclass": "dict.view",
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          620,
          330,
          420.0,
          140.0
         ],
         "id": "obj-19"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-3",
          0
         ],
         "destination": [
          "obj-10",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-5",
          0
         ],
         "destination": [
          "obj-10",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-7",
          0
         ],
         "destination": [
          "obj-10",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-8",
          0
         ],
         "destination": [
          "obj-10",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-9",
          0
         ],
         "destination": [
          "obj-10",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-10",
          0
         ],
         "destination": [
          "obj-11",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-10",
          1
         ],
         "destination": [
          "obj-12",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-14",
          0
         ],
         "destination": [
          "obj-13",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-16",
          0
         ],
         "destination": [
          "obj-15",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-18",
          0
         ],
         "destination": [
          "obj-17",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-17",
          0
         ],
         "destination": [
          "obj-19",
          0
         ]
        }
       }
      ]
     }
    }
   },
   {
    "box": {
     "id": "obj-7",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      390.40000000000003,
      205.0,
      32.9,
      22.0
     ],
     "text": "p ?",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [],
      "lines": []
     },
     "varname": "q_tab"
    }
   },
   {
    "box": {
     "id": "obj-8",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 0,
     "patching_rect": [
      990.0,
      205.0,
      86.5,
      22.0
     ],
     "text": "p related",
     "varname": "related_tab",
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
       0.0,
       26.0,
       1068.0,
       827.0
      ],
      "showontab": 1,
      "boxes": [
       {
        "box": {
         "maxclass": "jsui",
         "filename": "helpdetails.js",
         "jsarguments": [
          "bachmcp.shmdict"
         ],
         "border": 0,
         "ignoreclick": 1,
         "numinlets": 1,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "parameter_enable": 0,
         "patching_rect": [
          10.0,
          10.0,
          620.0,
          76.0
         ],
         "id": "obj-1"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10.0,
          100.0,
          1040.0,
          21.0
         ],
         "text": "Other bachmcp objects that work with it, and the tutorials (Extras menu, bachmcp folder) that use it. Tutorials are named here by title only.",
         "id": "obj-2"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10.0,
          131.0,
          225.0,
          21.0
         ],
         "text": "objects",
         "fontface": 1,
         "id": "obj-3"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          240.0,
          131.0,
          799.0,
          21.0
         ],
         "text": "bachmcp.shmbuffer~ (samples instead of a dictionary), bachmcp.pshmbuffer~, bachmcp.python, dict, dict.view",
         "id": "obj-4"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          10.0,
          163.0,
          225.0,
          21.0
         ],
         "text": "tutorials",
         "fontface": 1,
         "id": "obj-5"
        }
       },
       {
        "box": {
         "maxclass": "comment",
         "fontsize": 13.0,
         "numinlets": 1,
         "numoutlets": 0,
         "patching_rect": [
          240.0,
          163.0,
          799.0,
          21.0
         ],
         "text": "processing out of max",
         "id": "obj-6"
        }
       }
      ],
      "lines": []
     }
    }
   }
  ],
  "lines": [],
  "autosave": 0
 }
}