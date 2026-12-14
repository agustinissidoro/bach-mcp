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
                    "id": "obj-85",
                    "maxclass": "live.line",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 161.0, 1178.0, 1472.0, 5.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-32",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 405.0, 418.25, 245.0, 33.0 ],
                    "text": "The prompt needs so specify the masks' names and tell the model what are they for."
                }
            },
            {
                "box": {
                    "bgcolor": [ 1.0, 0.788235, 0.470588, 1.0 ],
                    "fontname": "Arial Bold",
                    "hint": "",
                    "id": "obj-21",
                    "ignoreclick": 1,
                    "legacytextcolor": 1,
                    "maxclass": "textbutton",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 381.0, 424.0, 22.0, 21.5 ],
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
                    "id": "obj-17",
                    "ignoreclick": 1,
                    "legacytextcolor": 1,
                    "maxclass": "textbutton",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 665.0, 139.0, 22.0, 21.5 ],
                    "rounded": 60.0,
                    "text": "2",
                    "textcolor": [ 0.34902, 0.34902, 0.34902, 1.0 ]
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
                    "patching_rect": [ 30.0, 226.0, 22.0, 21.5 ],
                    "rounded": 60.0,
                    "text": "1",
                    "textcolor": [ 0.34902, 0.34902, 0.34902, 1.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-20",
                    "maxclass": "newobj",
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 609.0, 194.0, 75.0, 22.0 ],
                    "text": "r playhead.1"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1018.0, 980.0, 74.0, 22.0 ],
                    "text": "playhead $1"
                }
            },
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1018.0, 1015.0, 77.0, 22.0 ],
                    "text": "s playhead.1"
                }
            },
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "float" ],
                    "patching_rect": [ 1018.0, 945.0, 53.0, 22.0 ],
                    "text": "* 30000."
                }
            },
            {
                "box": {
                    "fontface": 0,
                    "fontname": "Arial",
                    "fontsize": 12.0,
                    "id": "obj-4",
                    "maxclass": "number~",
                    "mode": 2,
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "signal", "float" ],
                    "patching_rect": [ 981.0, 907.0, 56.0, 22.0 ],
                    "sig": 0.0
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "maxclass": "mc.ezdac~",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 695.0, 1086.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-33",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 353.0, 423.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-25",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 86.0, 261.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-23",
                    "lastchannelcount": 2,
                    "maxclass": "mc.live.gain~",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "multichannelsignal", "", "float", "list" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 695.0, 915.0, 59.0, 136.0 ],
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
                    "color": [ 1.0, 1.0, 1.0, 1.0 ],
                    "fontface": 0,
                    "fontname": "Arial",
                    "id": "obj-19",
                    "maxclass": "bachmcp.prompt",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 353.0, 468.0, 303.0, 238.0 ],
                    "prompt_sent": 1,
                    "prompt_text": "A tape-edit-like electroacoustic composition made of violin and trumpet sounds in the style of Pierre Schaeffer. The texture is made of 2 voices, one for each instrument, and each voice presents many versions and perspectives of the instrument. It is not one trumpert and one violin, but many of them, coming from different recordings, processed differently, played differently, in different spaces.\nThe violin and trumpet masks guide the density of the events for each voice, respectively."
                }
            },
            {
                "box": {
                    "bubble": 1,
                    "id": "obj-12",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 726.0, 138.0, 111.0, 24.0 ],
                    "text": "send the masks"
                }
            },
            {
                "box": {
                    "bubble": 1,
                    "id": "obj-9",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 917.0, 404.0, 111.0, 24.0 ],
                    "text": "take a look here"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 29.0, 354.0, 204.0, 204.0 ]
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
                    "patching_rect": [ 29.0, 260.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 29.0, 305.0, 299.0, 22.0 ],
                    "text": "bachmcp.server claude @model opus @effort medium"
                }
            },
            {
                "box": {
                    "id": "obj-11",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 5,
                    "outlettype": [ "dictionary", "", "", "", "" ],
                    "patching_rect": [ 850.0, 405.0, 61.0, 22.0 ],
                    "saved_object_attributes": {
                        "legacy": 0,
                        "parameter_enable": 0,
                        "parameter_mappable": 0
                    },
                    "text": "dict mask"
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 695.0, 405.0, 85.0, 22.0 ],
                    "text": "prepend mask"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 695.0, 138.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 695.0, 194.0, 147.0, 22.0 ],
                    "text": "mask violin, mask trumpet"
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"dims\":1,\"length\":30000,\"resolution\":50,\"masks\":[{\"name\":\"violin\",\"rows\":1,\"y_axis\":null,\"cells\":[614,1,651,1,682,1,714,1,740,1,764,1,787,1,806,1,824,1,838,1,849,1,855,1,860,1,865,1,867,2,863,1,852,1,834,1,811,1,786,1,761,1,735,1,708,1,677,1,643,1,606,1,565,1,520,1,470,1,415,1,354,1,288,1,221,1,155,1,98,1,55,1,26,1,11,1,4,1,1,1,0,4,1,1,2,1,6,1,15,1,28,1,45,1,64,1,82,1,97,1,106,1,108,1,105,1,98,1,90,1,83,1,77,1,74,1,72,1,71,1,73,1,75,1,79,1,84,1,90,1,96,1,104,1,113,1,122,1,133,1,145,1,158,1,172,1,188,1,206,1,225,1,247,1,272,1,299,1,329,1,362,1,397,1,435,1,475,1,516,1,559,1,602,1,644,1,686,1,726,1,764,1,800,1,832,1,860,1,885,1,906,1,924,1,938,1,950,1,958,1,964,1,968,1,970,2,968,1,964,1,959,1,951,1,940,1,926,1,909,1,888,1,864,1,834,1,800,1,762,1,720,1,674,1,625,1,574,1,521,1,469,1,419,1,370,1,325,1,283,1,246,1,215,1,188,1,167,1,150,1,138,1,129,1,124,1,122,1,121,1,122,1,123,1,125,1,128,1,130,1,132,1,134,1,135,1,136,2,135,1,134,1,133,1,131,1,128,1,126,1,122,1,119,1,115,1,110,1,106,1,101,1,96,1,92,1,87,1,84,1,82,1,81,1,82,1,84,1,85,1,87,1,88,1,91,1,94,1,99,1,105,1,114,1,123,1,132,1,140,1,146,1,152,1,159,1,168,1,180,1,195,1,213,1,236,1,264,1,298,1,338,1,383,1,432,1,484,1,537,1,588,1,635,1,678,1,714,1,743,1,766,1,784,1,796,1,804,1,809,1,812,2,809,1,803,1,794,1,780,1,762,1,739,1,712,1,682,1,650,1,618,1,586,1,558,1,532,1,510,1,490,1,473,1,456,1,440,1,423,1,405,1,387,1,367,1,347,1,326,1,303,1,280,1,257,1,232,1,207,1,181,1,155,1,130,1,105,1,82,1,62,1,45,1,31,1,20,1,12,1,7,1,4,1,2,1,1,1,0,36,182,1,606,1,815,1,850,11,795,1,546,1,112,1,0,34,1,4,2,5,1,10,2,2,3,1,5,1,7,1,10,1,16,1,22,1,34,1,49,1,73,1,102,1,137,1,164,1,183,1,188,1,184,1,179,1,173,1,171,1,169,1,167,1,164,1,167,1,175,1,189,1,209,1,236,1,268,1,306,1,349,1,396,1,447,1,498,1,551,1,603,1,653,1,700,1,744,1,784,1,820,1,851,1,878,1,901,1,920,1,935,1,948,1,958,1,966,1,972,1,977,1,980,1,982,1,984,4,982,1,980,1,977,1,974,1,969,1,963,1,955,1,946,1,935,1,922,1,906,1,886,1,863,1,836,1,805,1,768,1,727,1,681,1,631,1,578,1,523,1,468,1,415,1,364,1,317,1,273,1,234,1,198,1,166,1,136,1,109,1,84,1,62,1,43,1,28,1,17,1,9,1,5,1,2,1,1,1,0,24,14,1,40,1,69,1,109,1,160,1,210,1,265,1,330,1,388,1,446,1,513,1,568,1,619,1,676,1,722,1,762,1,803,1,837,1,864,1,890,1,910,1,923,1,935,1,947,1,955,1,962,1,968,1,972,1,976,1,977,1,961,1,933,1,905,1,872,1,845,1,818,1,788,1,763,1,738,1,710,1,687,1,665,1,640,1,619,1,599,1,576,1,557,1,539,1,518,1,508,1,505,1,502,1,503,1,502,1,497,1,498,1,496,1,490,1,488,1,484,1,476,1,473,1,467,1,457,1,452,1,445,1,431,1,423,1,413,1,406,1,413,1,420,2,423,1,424,1,421,1,422,1,424,1,421,1,422,1,424,1,421,1,422,1,424,1,421,1,422,1,424,1,422,2,421,1,410,1,397,1,388,1,384,1,386,1,394,1,403,1,415,1,426,1,433,1,475,1,549,1,618,1,663,1,682,1,738,1,804,1,853,1,875,1,879,1,884,1,888,1,892,1,896,1,900,1,904,1,907,1,909,2,906,1,892,1,874,1,857,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":0,\"ends\":\"wrap\"},{\"name\":\"trumpet\",\"rows\":1,\"y_axis\":null,\"cells\":[218,1,244,1,271,1,296,1,319,1,343,1,366,1,387,1,409,1,429,1,448,1,468,1,486,1,493,1,495,1,497,1,494,1,495,1,496,1,491,2,493,1,490,1,491,1,493,1,490,1,491,1,487,1,503,1,547,1,591,1,615,1,612,1,603,1,593,1,586,1,577,1,568,1,561,1,557,1,555,2,556,1,555,2,556,2,546,1,503,1,442,1,393,1,384,1,395,1,411,1,427,1,439,1,456,1,474,1,484,1,490,1,493,1,490,2,493,1,490,2,504,1,597,1,714,1,799,1,837,1,840,1,841,1,840,1,839,1,836,1,830,1,825,1,821,1,816,1,811,1,808,1,803,1,799,1,795,1,791,1,756,1,660,1,495,1,336,1,283,1,268,1,254,1,245,1,234,1,222,1,208,1,188,1,168,1,141,1,115,1,88,1,69,1,55,1,47,1,40,1,37,1,34,1,31,1,30,1,33,1,37,1,44,1,55,1,70,1,98,1,136,1,188,1,244,1,317,1,384,1,473,1,570,1,657,1,689,1,709,1,726,1,739,1,750,1,759,1,769,1,783,1,804,1,831,1,860,1,883,1,895,1,897,1,893,1,886,1,878,1,869,1,860,1,850,1,840,1,830,1,821,1,812,1,804,1,792,1,774,1,743,1,697,1,638,1,572,1,511,1,461,1,422,1,392,1,367,1,343,1,319,1,294,1,269,1,243,1,216,1,189,1,160,1,131,1,103,1,76,1,52,1,32,1,19,1,11,1,8,1,10,1,18,1,30,1,46,1,63,1,81,1,96,1,108,1,118,1,125,1,129,1,132,1,134,1,133,1,131,1,127,1,122,1,117,1,112,1,109,1,107,1,108,1,110,1,115,1,120,1,125,1,131,1,137,1,142,1,147,1,153,1,158,1,164,1,169,1,173,1,175,1,173,1,166,1,156,1,140,1,123,1,106,1,94,1,90,1,96,1,111,1,135,1,162,1,191,1,220,1,247,1,273,1,298,1,323,1,347,1,373,1,404,1,445,1,499,1,559,1,622,1,682,1,734,1,777,1,814,1,843,1,868,1,890,1,907,1,922,1,935,1,945,1,954,1,961,1,967,1,972,1,976,1,979,1,981,1,982,2,983,2,982,3,981,1,980,1,978,1,976,1,973,1,969,1,964,1,958,1,951,1,941,1,929,1,913,1,894,1,869,1,839,1,801,1,756,1,704,1,643,1,577,1,507,1,437,1,370,1,305,1,244,1,187,1,135,1,90,1,54,1,28,1,11,1,3,1,1,1,0,5,1,1,4,1,14,1,34,1,67,1,108,1,149,1,189,1,225,1,255,1,277,1,289,1,293,1,290,1,283,1,273,1,260,1,243,1,223,1,203,1,184,1,167,1,153,1,142,1,135,1,130,1,128,1,127,8,128,1,130,1,138,1,154,1,182,1,217,1,253,1,288,1,322,1,355,1,385,1,415,1,443,1,469,1,494,1,517,1,535,1,547,1,553,1,555,1,556,5,554,1,550,1,541,1,527,1,510,1,490,1,457,1,415,1,359,1,294,1,230,1,169,1,118,1,74,1,45,1,26,1,15,1,8,1,5,1,3,1,2,1,1,3,0,11,1,2,2,2,4,1,6,1,9,1,14,1,19,1,25,1,29,1,31,1,30,2,28,1,27,1,23,1,20,1,14,1,9,1,5,1,2,1,1,1,0,10,2,1,7,1,21,1,47,1,83,1,125,1,167,1,206,1,244,1,281,1,315,1,348,1,379,1,408,1,435,1,459,1,476,1,487,1,492,1,497,1,504,1,510,1,513,1,509,1,496,1,476,1,453,1,427,1,402,1,376,1,351,1,328,1,311,1,303,1,308,1,323,1,346,1,372,1,399,1,427,1,455,1,481,1,506,1,530,1,553,1,577,1,601,1,625,1,646,1,663,1,679,1,691,1,700,1,704,1,700,1,691,1,677,1,660,1,641,1,618,1,589,1,551,1,505,1,456,1,405,1,358,1,321,1,300,1,296,1,307,1,328,1,352,1,376,1,397,1,417,1,437,1,455,1,471,1,481,1,487,1,490,1,491,1,492,1,493,1,497,1,507,1,523,1,550,1,587,1,631,1,678,1,724,1,765,1,799,1,826,1,847,1,863,1,877,1,888,1,896,1,902,1,905,2,902,1,897,1,890,1,884,1,878,1,876,1,877,1,882,1,892,1,905,1,920,1,933,1,943,1,951,1,957,1,961,1,965,1,967,1,969,1,970,1,968,1,965,1,958,1,948,1,935,1,919,1,901,1,881,1,855,1,823,1,783,1,736,1,684,1,630,1,576,1,523,1,469,1,414,1,357,1,302,1,254,1,219,1,203,1,207,1,229,1,264,1,306,1,348,1,386,1,422,1,453,1,481,1,506,1,527,1,542,1,551,1,558,1,565,1,569,1,572,3,576,1,575,1,579,1,575,1,576,1,569,1,557,1,521,1],\"range\":null,\"log\":false,\"about\":\"\",\"offset\":0,\"ends\":\"wrap\"}]}" ],
                        [ "bgcolor", 0, 0, 0, 1 ],
                        [ "color", 1, 1, 1, 1 ],
                        [ "frame", 3 ],
                        [ "grid_color", 1, 1, 1, 0.12 ],
                        [ "grid_unit", 1000 ],
                        [ "hardness", 0.6078124999999951 ],
                        [ "lanecolor", 0.13, 0.13, 0.14, 1 ],
                        [ "length", 30000 ],
                        [ "radius", 7.396420906371796 ],
                        [ "resolution", 50 ],
                        [ "show_grid", 0 ],
                        [ "show_name", 1 ],
                        [ "strength", 0.1 ],
                        [ "textcolor", 1, 1, 1, 0.55 ]
                    ],
                    "filename": "bachmcp.mask.1d.js",
                    "id": "obj-1",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 695.0, 234.0, 655.0, 113.0 ],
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
                    "args": [ "mask1", 2, "freesound", 1, "freesound_candidates", 100, "allow_vst", 1, "candidates", 3, "plans", 3 ],
                    "bgmode": 0,
                    "border": 0,
                    "clickthrough": 0,
                    "enablehscroll": 0,
                    "enablevscroll": 0,
                    "id": "obj-15",
                    "lockeddragscroll": 0,
                    "lockedsize": 0,
                    "maxclass": "bpatcher",
                    "name": "bachmcp.bpatcher.soundrender~.maxpat",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "offset": [ 0.0, 0.0 ],
                    "outlettype": [ "multichannelsignal", "signal" ],
                    "patching_rect": [ 695.0, 468.0, 305.0, 425.0 ],
                    "viewvisibility": 1
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-10", 0 ],
                    "order": 1,
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-11", 0 ],
                    "midpoints": [ 704.5, 381.92578125, 859.5, 381.92578125 ],
                    "order": 0,
                    "source": [ "obj-1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-15", 0 ],
                    "source": [ "obj-10", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-18", 0 ],
                    "source": [ "obj-13", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-23", 0 ],
                    "source": [ "obj-15", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-4", 0 ],
                    "source": [ "obj-15", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-16", 0 ],
                    "source": [ "obj-18", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-15", 0 ],
                    "midpoints": [ 362.5, 760.20703125, 669.73828125, 760.20703125, 669.73828125, 447.5625, 704.5, 447.5625 ],
                    "source": [ "obj-19", 0 ]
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
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-20", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-23", 0 ]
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
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-3", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-19", 0 ],
                    "source": [ "obj-33", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-13", 0 ],
                    "source": [ "obj-4", 1 ]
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
                    "destination": [ "obj-1", 0 ],
                    "source": [ "obj-7", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-23": [ "mc.live.gain~", "mc.live.gain~", 0 ],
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