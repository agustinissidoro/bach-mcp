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
			95.0,
			1444.0,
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
						200.0,
						22.0
					],
					"saved_object_attributes": {
						"filename": "helpstarter",
						"parameter_enable": 0
					},
					"text": "js helpstarter bachmcp.mask.1d"
				}
			},
			{
				"box": {
					"border": 0,
					"filename": "helpname.js",
					"id": "obj-2",
					"ignoreclick": 1,
					"jsarguments": [
						"bachmcp.mask.1d"
					],
					"maxclass": "jsui",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"parameter_enable": 0,
					"patching_rect": [
						10.0,
						10.0,
						300.0,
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
							121.0,
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"id": "obj-1",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.1d"
									],
									"maxclass": "jsui",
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
									]
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-2",
									"linecount": 2,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										100.0,
										1040.0,
										36.0
									],
									"text": "Masks: each a weight from 0 to 1 over time, painted with the mouse, one lane each. A recipe reads one by its name (ac.mask(\"density\")) to shape what it controls: events, density, pan, pitch, any parameter. Paint below: drag adds, option-drag takes away, shift-drag blurs."
								}
							},
							{
								"box": {
									"border": 0,
									"embed": 0,
									"embedstate": [
										[
											"restore",
											"{\"name\":\"density\",\"length\":30000,\"resolution\":50,\"cells\":[129,3,130,1,131,1,134,1,136,1,139,1,142,1,146,1,151,1,157,1,163,1,170,1,178,1,187,1,196,1,205,1,214,1,223,1,232,1,240,1,248,1,256,1,264,1,271,1,277,1,283,1,287,1,291,1,294,1,296,1,297,1,299,1,300,1,303,1,308,1,316,1,328,1,345,1,367,1,392,1,418,1,443,1,465,1,484,1,498,1,508,1,515,1,520,1,522,1,524,2,525,1,526,1,528,1,530,1,535,1,542,1,552,1,564,1,579,1,595,1,612,1,628,1,644,1,658,1,670,1,680,1,688,1,695,1,700,1,704,1,706,1,708,3,706,1,705,1,704,1,702,2,701,1,702,1,703,1,705,1,706,2,705,1,701,1,694,1,681,1,663,1,637,1,604,1,566,1,523,1,479,1,437,1,399,1,369,1,348,1,335,1,329,1,328,2,329,1,327,1,323,1,317,1,310,1,301,1,292,1,284,1,276,1,269,1,264,1,261,1,259,1,258,1,259,1,260,1,262,1,264,1,266,1,268,1,270,1,271,1,273,1,274,2,275,1,274,1,273,1,272,1,271,3,272,1,274,1,275,1,277,1,278,1,279,1,280,6,281,1,283,1,285,1,288,1,292,1,297,1,302,1,307,1,312,1,316,1,319,1,322,1,324,1,325,1,327,1,329,1,333,1,337,1,344,1,353,1,363,1,374,1,386,1,398,1,408,1,417,1,424,1,428,2,425,1,416,1,401,1,379,1,349,1,313,1,272,1,228,1,185,1,145,1,111,1,84,1,66,1,55,1,50,2,54,1,60,1,66,1,73,1,79,1,85,1,90,1,95,1,98,1,101,1,102,2,100,1,97,1,93,1,88,1,82,1,77,1,73,1,70,1,68,1,67,1,66,4,65,8,64,2,63,2,62,1,61,1,60,1,59,1,58,1,57,1,55,1,54,1,53,1,51,1,50,1,48,1,47,1,46,1,45,1,44,2,45,1,47,1,49,1,53,1,57,1,61,1,65,1,67,1,69,1,71,1,72,3,73,1,74,1,75,1,77,1,80,1,83,1,88,1,92,1,95,1,97,2,95,1,92,1,89,1,87,2,90,1,94,1,101,1,107,1,114,1,119,1,124,1,127,1,129,1,130,2,131,7,132,2,134,1,137,1,142,1,150,1,160,1,172,1,185,1,195,1,202,1,204,1,200,1,192,1,180,1,167,1,153,1,139,1,128,1,118,1,109,1,103,1,97,1,92,1,89,1,86,1,84,1,82,1,81,1,80,4,79,3,78,2,77,2,76,3,75,10,76,2,78,1,81,1,85,1,90,1,98,1,108,1,119,1,131,1,143,1,154,1,165,1,174,1,183,1,191,1,200,1,210,1,222,1,236,1,252,1,270,1,287,1,303,1,318,1,332,1,345,1,357,1,372,1,389,1,410,1,435,1,462,1,490,1,515,1,535,1,545,1,546,1,536,1,516,1,487,1,454,1,418,1,383,1,352,1,326,1,307,1,294,1,288,1,286,1,287,1,290,1,294,1,298,1,301,1,304,1,307,1,309,1,310,1,311,1,312,1,313,1,314,1,316,1,319,1,324,1,330,1,338,1,348,1,360,1,371,1,383,1,394,1,403,1,411,1,416,1,420,1,422,1,424,2,425,9,424,2,422,1,420,1,418,1,414,1,410,1,405,1,401,1,399,1,398,1,399,1,402,1,407,1,411,1,416,1,419,1,422,1,423,1,424,1,423,1,422,1,418,1,413,1,404,1,390,1,372,1,349,1,322,1,292,1,261,1,232,1,207,1,186,1,170,1,160,1,154,1,151,1,152,1,155,1,161,1,170,1,181,1,195,1,211,1,228,1,248,1,274,1,306,1,348,1,400,1,458,1,519,1,575,1,623,1,660,1,685,1,702,1,714,1,722,1,729,1,735,1,740,1,744,1,746,1,747,1,748,1,750,1,756,1,765,1,778,1,794,1,812,1,830,1,846,1,860,1,871,1,878,1,884,1,887,1,888,1,889,1,890,5,889,1,888,1,884,1,878,1,868,1,853,1,832,1,804,1,771,1,736,1,700,1,669,1,643,1,623,1,607,1,593,1,577,1,558,1,537,1,516,1,498,1,484,1,474,1,468,1,464,1,460,1,455,1,446,1,430,1,403,1,369,1,342,1,341,1,376,1,448,1,540,1,634,1,712,1,771,1,811,1,834,1,845,1,848,1,850,13,849,1,846,1,839,1,828,1,811,1,792,1,771,1,750,1,733,1,723,1,719,1,718,7,651,1],\"target\":null,\"range\":null,\"log\":false,\"about\":\"\",\"follow\":1}"
										],
										[
											"bgcolor",
											0,
											0,
											0,
											1
										],
										[
											"color",
											1,
											1,
											1,
											1
										],
										[
											"frame",
											3
										],
										[
											"grid_color",
											1,
											1,
											1,
											0.12
										],
										[
											"grid_unit",
											1000
										],
										[
											"hardness",
											0
										],
										[
											"lanecolor",
											0.13,
											0.13,
											0.14,
											1
										],
										[
											"length",
											30000
										],
										[
											"radius",
											3
										],
										[
											"resolution",
											50
										],
										[
											"show_grid",
											1
										],
										[
											"show_name",
											1
										],
										[
											"strength",
											0.1
										],
										[
											"textcolor",
											1,
											1,
											1,
											0.55
										]
									],
									"filename": "bachmcp.mask.1d.js",
									"id": "obj-3",
									"jsarguments": [
										"density"
									],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										185.0,
										600.0,
										66.0
									],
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
									"fontsize": 13.0,
									"id": "obj-4",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										273.0,
										180.0,
										23.0
									],
									"text": "prepend call buffer_mask"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-5",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										30.0,
										309.0,
										86.0,
										23.0
									],
									"text": "print mask"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-6",
									"linecount": 4,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										661.0,
										150.0,
										380.0,
										66.0
									],
									"text": "The arguments are masks (here one, density). After every change (a stroke let go, a message) the box sends dictionary <name>, nothing else: one Max dictionary, a dictionary inside it for each mask."
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-7",
									"linecount": 2,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										230.0,
										285.0,
										810.0,
										36.0
									],
									"text": "In a patch: [prepend call buffer_mask] \u2192 [bachmcp.python] running max_runner.py, the buffer instance's runner: these become the instance's masks (those not in the dictionary go). Here it only prints."
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-8",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										141.0,
										37.6,
										23.0
									],
									"text": "bang"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-9",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										90.0,
										375.0,
										600.0,
										21.0
									],
									"text": "sends every mask again (after the runner starts: it does not save masks)."
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-10",
									"linecount": 2,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										425.0,
										1040.0,
										36.0
									],
									"text": "Range, unit and target are set by messages (messages tab), to every mask or to one by its name; the brush and the look by attributes (look tab, or the Inspector). Everything is saved with the patch, and nothing is sent on reopening."
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										490.0,
										1040,
										21
									],
									"text": "Several masks in one box",
									"fontface": 1,
									"id": "obj-11"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										514.0,
										1040,
										21
									],
									"text": "mask <name> makes a mask, a lane. <name> <verb> tells that mask only; <verb> alone tells every mask.",
									"id": "obj-12"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30,
										545.0,
										182.20000000000002,
										23.0
									],
									"text": "mask violin, mask cello",
									"id": "obj-13"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30,
										575.0,
										100.80000000000001,
										23.0
									],
									"text": "violin clear",
									"id": "obj-14"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										140,
										575.0,
										115.60000000000001,
										23.0
									],
									"text": "cello gradient",
									"id": "obj-15"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										270,
										575.0,
										49.0,
										23.0
									],
									"text": "clear",
									"id": "obj-16"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										330,
										575.0,
										108.2,
										23.0
									],
									"text": "violin remove",
									"id": "obj-17"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										250,
										545.0,
										400,
										21
									],
									"text": "two lanes (paint them; the names are messages now)",
									"id": "obj-18"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.1d.js",
									"jsarguments": [],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"textfile": {
										"filename": "bachmcp.mask.1d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30.0,
										610.0,
										600.0,
										120.0
									],
									"id": "obj-19"
								}
							},
							{
								"box": {
									"maxclass": "dict.view",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										660.0,
										545.0,
										380.0,
										185.0
									],
									"id": "obj-20"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										660,
										735.0,
										380,
										21
									],
									"text": "[dict.view]: what the box sends, one dictionary of masks.",
									"id": "obj-21"
								}
							}
						],
						"lines": [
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
										"obj-5",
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
										"obj-3",
										0
									],
									"source": [
										"obj-8",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-19",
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
										"obj-19",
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
										"obj-19",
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
										"obj-19",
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
										"obj-19",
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
										"obj-20",
										0
									],
									"source": [
										"obj-19",
										0
									]
								}
							}
						]
					},
					"patching_rect": [
						10.0,
						205.0,
						87.5,
						22.0
					],
					"text": "p basic",
					"varname": "basic_tab"
				}
			},
			{
				"box": {
					"id": "obj-4",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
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
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"id": "obj-1",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.1d"
									],
									"maxclass": "jsui",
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
									]
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-2",
									"linecount": 2,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										100.0,
										976.0,
										36.0
									],
									"text": "The mouse does the painting; keys held with it change what it does. A stroke builds up as it passes again, like an airbrush: with strength 0.10 the weight comes in layers."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-3",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										140.0,
										225.0,
										21.0
									],
									"text": "drag"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-4",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										140.0,
										799.0,
										21.0
									],
									"text": "add: the weight rises toward 1 where the brush passes."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-5",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										167.0,
										225.0,
										21.0
									],
									"text": "option-drag"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-6",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										167.0,
										799.0,
										21.0
									],
									"text": "subtract: it falls toward 0."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-7",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										194.0,
										225.0,
										21.0
									],
									"text": "shift-drag"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-8",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										194.0,
										799.0,
										21.0
									],
									"text": "blur: each cell moves toward its neighbours."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-9",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										221.0,
										225.0,
										21.0
									],
									"text": "wheel"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-10",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										221.0,
										799.0,
										21.0
									],
									"text": "the brush's size (the circle where the pointer is)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-11",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										248.0,
										225.0,
										21.0
									],
									"text": "shift-wheel"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-12",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										248.0,
										799.0,
										21.0
									],
									"text": "the brush's edge: up sharpens (hard), down softens (a long fall). The inner circle is its full part."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-13",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										275.0,
										225.0,
										21.0
									],
									"text": "cmd-wheel"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-14",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										275.0,
										799.0,
										21.0
									],
									"text": "the brush's strength."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-15",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										302.0,
										225.0,
										21.0
									],
									"text": "[  ]   {  }"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-16",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										302.0,
										799.0,
										21.0
									],
									"text": "with [key] connected: smaller / bigger, softer / sharper, while the pointer is over the box."
								}
							},
							{
								"box": {
									"border": 0,
									"embed": 0,
									"embedstate": [
										[
											"restore",
											"{\"name\":\"keys_demo\",\"length\":30000,\"resolution\":50,\"cells\":[0,49,1,2,2,1,3,1,5,1,8,1,12,1,17,1,24,1,33,1,45,1,61,1,80,1,103,1,130,1,162,1,198,1,238,1,282,1,328,1,376,1,425,1,475,1,523,1,569,1,612,1,652,1,688,1,719,1,746,1,769,1,788,1,803,1,815,1,823,1,828,1,831,2,828,1,823,1,815,1,805,1,792,1,777,1,759,1,739,1,716,1,692,1,666,1,640,1,612,1,584,1,557,1,531,1,505,1,482,1,460,1,442,1,426,1,413,1,403,1,396,1,391,1,389,1,390,1,392,1,396,1,402,1,408,1,415,1,421,1,427,1,433,1,439,1,444,1,448,1,452,1,455,1,458,1,460,1,462,1,464,1,465,2,466,2,467,56,466,3,465,2,464,1,463,1,462,1,461,1,459,1,457,1,454,1,451,1,448,1,444,1,440,1,435,1,429,1,424,1,417,1,410,1,403,1,394,1,386,1,377,1,368,1,358,1,348,1,338,1,327,1,317,1,308,1,299,1,292,1,286,1,283,1,282,1,286,1,293,1,305,1,322,1,344,1,369,1,398,1,429,1,462,1,495,1,527,1,557,1,585,1,608,1,627,1,639,1,645,1,647,1,643,1,635,1,623,1,608,1,590,1,570,1,548,1,525,1,500,1,474,1,446,1,417,1,386,1,355,1,323,1,291,1,260,1,231,1,205,1,183,1,167,1,157,1,154,1,158,1,168,1,185,1,206,1,231,1,259,1,288,1,317,1,345,1,370,1,393,1,412,1,427,1,440,1,449,1,456,1,462,1,466,1,469,1,472,1,476,1,481,1,487,1,496,1,507,1,520,1,537,1,556,1,579,1,604,1,631,1,660,1,689,1,717,1,744,1,768,1,788,1,805,1,819,1,829,1,837,1,842,1,845,1,847,1,848,1,849,1,850,38,849,2,848,1,846,1,842,1,834,1,818,1,794,1,761,1,720,1,673,1,626,1,581,1,544,1,515,1,495,1,482,1,475,1,471,1,470,1,469,22,470,1,473,1,479,1,489,1,506,1,531,1,566,1,607,1,652,1,696,1,736,1,770,1,798,1,819,1,835,1,848,1,859,1,869,1,880,1,890,1,901,1,912,1,922,1,932,1,940,1,946,1,952,1,956,1,959,1,962,1,965,1,968,1,970,1,973,1,975,1,977,1,979,1,981,1,983,1,985,1,987,1,988,1,989,1,990,5,989,2,988,1,987,1,985,1,984,1,982,1,981,1,979,1,978,1,976,1,975,2,974,3,975,3,976,2,975,1,974,1,973,1,971,1,969,1,965,1,961,1,956,1,949,1,942,1,932,1,922,1,909,1,895,1,878,1,860,1,841,1,820,1,800,1,780,1,761,1,744,1,727,1,710,1,691,1,665,1,630,1,584,1,526,1,454,1,372,1,284,1,198,1,125,1,72,1,37,1,17,1,7,1,3,1,1,1,0,45,100,1,190,1,271,1,344,1,410,1,469,8,410,1,344,1,271,1,190,1,100,1,0,34],\"target\":null,\"range\":null,\"log\":false,\"about\":\"\",\"follow\":1}"
										],
										[
											"bgcolor",
											0,
											0,
											0,
											1
										],
										[
											"color",
											1,
											1,
											1,
											1
										],
										[
											"frame",
											3
										],
										[
											"grid_color",
											1,
											1,
											1,
											0.12
										],
										[
											"grid_unit",
											1000
										],
										[
											"hardness",
											1
										],
										[
											"lanecolor",
											0.13,
											0.13,
											0.14,
											1
										],
										[
											"length",
											30000
										],
										[
											"radius",
											3
										],
										[
											"resolution",
											50
										],
										[
											"show_grid",
											1
										],
										[
											"show_name",
											1
										],
										[
											"strength",
											0.1
										],
										[
											"textcolor",
											1,
											1,
											1,
											0.55
										]
									],
									"filename": "bachmcp.mask.1d.js",
									"id": "obj-17",
									"jsarguments": [
										"keys_demo"
									],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										349.0,
										600.0,
										80.0
									],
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
									"fontsize": 13.0,
									"id": "obj-18",
									"maxclass": "newobj",
									"numinlets": 0,
									"numoutlets": 4,
									"outlettype": [
										"int",
										"int",
										"int",
										"int"
									],
									"patching_rect": [
										30.0,
										449.0,
										34.2,
										23.0
									],
									"text": "key"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-19",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										484.0,
										93.4,
										23.0
									],
									"text": "prepend keypress"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-20",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										200.0,
										449.0,
										600.0,
										21.0
									],
									"text": "[key] \u2192 [prepend keypress] \u2192 the mask: keys work only while the pointer is over it."
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-19",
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
										"obj-17",
										0
									],
									"source": [
										"obj-19",
										0
									]
								}
							}
						]
					},
					"patching_rect": [
						137.5,
						205.0,
						155.0,
						22.0
					],
					"text": "p mouse and keys",
					"varname": "mouse_and_keys_tab"
				}
			},
			{
				"box": {
					"id": "obj-5",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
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
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"id": "obj-1",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.1d"
									],
									"maxclass": "jsui",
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
									]
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-2",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										100.0,
										1040.0,
										21.0
									],
									"text": "What a mask means, and painting by numbers. <verb> tells every mask; <name> <verb> tells one (level clear). Each change sends the dictionary."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-3",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										130.0,
										225.0,
										21.0
									],
									"text": "target <word> | none"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-4",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										130.0,
										799.0,
										21.0
									],
									"text": "what it is bound to (a parameter of the recipe, e.g. density, pan); none: free, the model decides."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-5",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										157.0,
										225.0,
										21.0
									],
									"text": "range <low> <high> | none"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-6",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										157.0,
										799.0,
										21.0
									],
									"text": "what 0..1 becomes, in the target's units (mc, deg, hz, db, m)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-7",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										184.0,
										225.0,
										21.0
									],
									"text": "log 0 | 1"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-8",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										184.0,
										799.0,
										21.0
									],
									"text": "the range on a log scale (both ends above 0)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-9",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										211.0,
										225.0,
										21.0
									],
									"text": "follow <0..1>"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-10",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										211.0,
										799.0,
										21.0
									],
									"text": "how closely the recipe must follow it (1: exactly; less: a guide)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-11",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										238.0,
										225.0,
										21.0
									],
									"text": "about <words...>"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-12",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										238.0,
										799.0,
										21.0
									],
									"text": "what it is for, in words, for the model."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-13",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										265.0,
										225.0,
										21.0
									],
									"text": "clear   fill <0..1>   invert"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-14",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										265.0,
										799.0,
										21.0
									],
									"text": "a whole mask at once."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-15",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										292.0,
										288.0,
										21.0
									],
									"text": "gradient <from> <to> [<start_ms> <end_ms>]"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-16",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										292.0,
										799.0,
										21.0
									],
									"text": "a ramp over that part; the rest kept."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-17",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										319.0,
										225.0,
										21.0
									],
									"text": "noise <amount> [<seed>]"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-18",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										319.0,
										799.0,
										21.0
									],
									"text": "every cell moved by chance (the same seed, the same noise)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-19",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										346.0,
										225.0,
										21.0
									],
									"text": "feather <cells>"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-20",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										346.0,
										799.0,
										21.0
									],
									"text": "softened all along."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-21",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										373.0,
										225.0,
										21.0
									],
									"text": "playhead <ms>"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-22",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										373.0,
										799.0,
										21.0
									],
									"text": "a line where the music is (-1 hides it)."
								}
							},
							{
								"box": {
									"border": 0,
									"embed": 0,
									"embedstate": [
										[
											"restore",
											"{\"name\":\"level\",\"length\":30000,\"resolution\":50,\"cells\":[0,300,1000,1,997,1,993,1,990,1,987,1,983,1,980,1,977,1,973,1,970,1,967,1,963,1,960,1,957,1,953,1,950,1,947,1,943,1,940,1,937,1,933,1,930,1,927,1,923,1,920,1,917,1,913,1,910,1,907,1,903,1,900,1,897,1,893,1,890,1,887,1,883,1,880,1,877,1,873,1,870,1,867,1,863,1,860,1,857,1,853,1,850,1,847,1,843,1,840,1,837,1,833,1,830,1,827,1,823,1,820,1,817,1,813,1,810,1,807,1,803,1,800,1,797,1,793,1,790,1,787,1,783,1,780,1,777,1,773,1,770,1,767,1,763,1,760,1,757,1,753,1,750,1,747,1,743,1,740,1,737,1,733,1,730,1,727,1,723,1,720,1,717,1,713,1,710,1,707,1,703,1,700,1,697,1,693,1,690,1,687,1,683,1,680,1,677,1,673,1,670,1,667,1,663,1,660,1,657,1,653,1,650,1,647,1,643,1,640,1,637,1,633,1,630,1,627,1,623,1,620,1,617,1,613,1,610,1,607,1,603,1,600,1,597,1,593,1,590,1,587,1,583,1,580,1,577,1,573,1,570,1,567,1,563,1,560,1,557,1,553,1,550,1,547,1,543,1,540,1,537,1,533,1,530,1,527,1,523,1,520,1,517,1,513,1,510,1,507,1,503,1,500,1,497,1,493,1,490,1,487,1,483,1,480,1,477,1,473,1,470,1,467,1,463,1,460,1,457,1,453,1,450,1,447,1,443,1,440,1,437,1,433,1,430,1,427,1,423,1,420,1,417,1,413,1,410,1,407,1,403,1,400,1,397,1,393,1,390,1,387,1,383,1,380,1,377,1,373,1,370,1,367,1,363,1,360,1,357,1,353,1,350,1,347,1,343,1,340,1,337,1,333,1,330,1,327,1,323,1,320,1,317,1,313,1,310,1,307,1,303,1,300,1,297,1,293,1,290,1,287,1,283,1,280,1,277,1,273,1,270,1,267,1,263,1,260,1,257,1,253,1,250,1,247,1,243,1,240,1,237,1,233,1,230,1,227,1,223,1,220,1,217,1,213,1,210,1,207,1,203,1,200,1,197,1,193,1,190,1,187,1,183,1,180,1,177,1,173,1,170,1,167,1,163,1,160,1,157,1,153,1,150,1,147,1,143,1,140,1,137,1,133,1,130,1,127,1,123,1,120,1,117,1,113,1,110,1,107,1,103,1,100,1,97,1,93,1,90,1,87,1,83,1,80,1,77,1,73,1,70,1,67,1,63,1,60,1,57,1,53,1,50,1,47,1,43,1,40,1,37,1,33,1,30,1,27,1,23,1,20,1,17,1,13,1,10,1,7,1,3,1,0,1],\"target\":null,\"range\":null,\"log\":false,\"about\":\"\",\"follow\":1}"
										],
										[
											"bgcolor",
											0,
											0,
											0,
											1
										],
										[
											"color",
											1,
											1,
											1,
											1
										],
										[
											"frame",
											3
										],
										[
											"grid_color",
											1,
											1,
											1,
											0.12
										],
										[
											"grid_unit",
											1000
										],
										[
											"hardness",
											0.5
										],
										[
											"lanecolor",
											0.13,
											0.13,
											0.14,
											1
										],
										[
											"length",
											30000
										],
										[
											"radius",
											24
										],
										[
											"resolution",
											50
										],
										[
											"show_grid",
											1
										],
										[
											"show_name",
											1
										],
										[
											"strength",
											0.1
										],
										[
											"textcolor",
											1,
											1,
											1,
											0.55
										]
									],
									"filename": "bachmcp.mask.1d.js",
									"id": "obj-23",
									"jsarguments": [
										"level"
									],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										500.0,
										600.0,
										80.0
									],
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
									"fontsize": 13.0,
									"id": "obj-24",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										410.0,
										252.20000000000002,
										23.0
									],
									"text": "target density, range 2 40, log 1"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-25",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										370.0,
										410.0,
										156.0,
										23.0
									],
									"text": "gradient 0 1 0 15000"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-26",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										710.0,
										410.0,
										185.60000000000002,
										23.0
									],
									"text": "gradient 1 0 15000 30000"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-27",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										438.0,
										96.80000000000001,
										23.0
									],
									"text": "noise 0.15 3"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-28",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										370.0,
										438.0,
										82.0,
										23.0
									],
									"text": "feather 10"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-29",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										710.0,
										438.0,
										52.400000000000006,
										23.0
									],
									"text": "invert"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-30",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30.0,
										466.0,
										45.0,
										23.0
									],
									"text": "clear"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-31",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										370.0,
										466.0,
										111.60000000000001,
										23.0
									],
									"text": "playhead 12000"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										600.0,
										225,
										21
									],
									"text": "mask <name> ...",
									"fontface": 1,
									"id": "obj-32"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240,
										600.0,
										799,
										21
									],
									"text": "a new mask (a lane) for each name; a name cannot be a message of the box (clear, fill, target, length ...).",
									"id": "obj-33"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										627.0,
										225,
										21
									],
									"text": "remove",
									"fontface": 1,
									"id": "obj-34"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240,
										627.0,
										799,
										21
									],
									"text": "<name> remove: that mask goes; remove alone: every mask.",
									"id": "obj-35"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										654.0,
										225,
										21
									],
									"text": "<name> name <new>",
									"fontface": 1,
									"id": "obj-36"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240,
										654.0,
										799,
										21
									],
									"text": "renames one mask.",
									"id": "obj-37"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10,
										681.0,
										225,
										21
									],
									"text": "bang",
									"fontface": 1,
									"id": "obj-38"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240,
										681.0,
										799,
										21
									],
									"text": "the dictionary again (every mask, whichever mask is named).",
									"id": "obj-39"
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-24",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-25",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-26",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-27",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-28",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-29",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-30",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-23",
										0
									],
									"source": [
										"obj-31",
										0
									]
								}
							}
						]
					},
					"patching_rect": [
						332.5,
						205.0,
						110.0,
						22.0
					],
					"text": "p messages",
					"varname": "messages_tab"
				}
			},
			{
				"box": {
					"id": "obj-6",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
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
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"id": "obj-1",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.1d"
									],
									"maxclass": "jsui",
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
									]
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-2",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										100.0,
										1040.0,
										21.0
									],
									"text": "Attributes: the Inspector, @ in the box, these attrui, or as messages. Colors are RGBA."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-3",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										130.0,
										225.0,
										21.0
									],
									"text": "length  resolution"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-4",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										130.0,
										799.0,
										21.0
									],
									"text": "its duration (ms) and its cells (ms each): length keeps the painted times, resolution resamples."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-5",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										157.0,
										225.0,
										21.0
									],
									"text": "radius  strength  hardness"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-6",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										157.0,
										799.0,
										21.0
									],
									"text": "the brush: size (px), how much one pass gives (0.10), its edge (0 soft .. 1 hard)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-7",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										184.0,
										225.0,
										21.0
									],
									"text": "show_grid  grid_unit  grid_color"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-8",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										184.0,
										799.0,
										21.0
									],
									"text": "off by default: a line every grid_unit ms, with its time as often as there is room."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-9",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										211.0,
										225.0,
										21.0
									],
									"text": "bgcolor  frame"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-10",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										211.0,
										799.0,
										21.0
									],
									"text": "the frame around the lane, and its width (px)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-11",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										238.0,
										225.0,
										21.0
									],
									"text": "lanecolor  color"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-12",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										238.0,
										799.0,
										21.0
									],
									"text": "empty, and fully painted (between them, the weight)."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-13",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										265.0,
										225.0,
										21.0
									],
									"text": "textcolor  show_name"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-14",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										265.0,
										799.0,
										21.0
									],
									"text": "the brush and the playhead; and whether the name shows (it is dark or light by what is under it)."
								}
							},
							{
								"box": {
									"border": 0,
									"embed": 0,
									"embedstate": [
										[
											"restore",
											"{\"name\":\"look\",\"length\":30000,\"resolution\":50,\"cells\":[0,601],\"target\":null,\"range\":null,\"log\":false,\"about\":\"\",\"follow\":1}"
										],
										[
											"bgcolor",
											0,
											0,
											0,
											1
										],
										[
											"color",
											1,
											1,
											1,
											1
										],
										[
											"frame",
											3
										],
										[
											"grid_color",
											1,
											1,
											1,
											0.12
										],
										[
											"grid_unit",
											1000
										],
										[
											"hardness",
											0.5
										],
										[
											"lanecolor",
											0.13,
											0.13,
											0.14,
											1
										],
										[
											"length",
											30000
										],
										[
											"radius",
											24
										],
										[
											"resolution",
											50
										],
										[
											"show_grid",
											1
										],
										[
											"show_name",
											1
										],
										[
											"strength",
											0.1
										],
										[
											"textcolor",
											1,
											1,
											1,
											0.55
										]
									],
									"filename": "bachmcp.mask.1d.js",
									"id": "obj-15",
									"jsarguments": [
										"look"
									],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										312.0,
										600.0,
										66.0
									],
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
									"attr": "length",
									"id": "obj-16",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										402.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "resolution",
									"id": "obj-17",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280.0,
										402.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "radius",
									"id": "obj-18",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530.0,
										402.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "strength",
									"id": "obj-19",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780.0,
										402.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "hardness",
									"id": "obj-20",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										430.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "show_grid",
									"id": "obj-21",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280.0,
										430.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "grid_unit",
									"id": "obj-22",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530.0,
										430.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "frame",
									"id": "obj-23",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780.0,
										430.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "show_name",
									"id": "obj-24",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										458.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "grid_color",
									"id": "obj-25",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280.0,
										458.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "bgcolor",
									"id": "obj-26",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530.0,
										458.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "lanecolor",
									"id": "obj-27",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780.0,
										458.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "color",
									"id": "obj-28",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30.0,
										486.0,
										240.0,
										22.0
									]
								}
							},
							{
								"box": {
									"attr": "textcolor",
									"id": "obj-29",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280.0,
										486.0,
										240.0,
										22.0
									]
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-15",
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
										"obj-15",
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
										"obj-15",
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
										"obj-15",
										0
									],
									"source": [
										"obj-19",
										0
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
										"obj-20",
										0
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
										"obj-21",
										0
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
										"obj-22",
										0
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
										"obj-23",
										0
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
										"obj-24",
										0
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
										"obj-25",
										0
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
										"obj-26",
										0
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
										"obj-27",
										0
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
										"obj-28",
										0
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
										"obj-29",
										0
									]
								}
							}
						]
					},
					"patching_rect": [
						482.5,
						205.0,
						80.0,
						22.0
					],
					"text": "p look",
					"varname": "look_tab"
				}
			},
			{
				"box": {
					"id": "obj-7",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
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
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"id": "obj-1",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.1d"
									],
									"maxclass": "jsui",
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
									]
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-2",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										100.0,
										1040.0,
										21.0
									],
									"text": "Other bachmcp objects that work with it."
								}
							},
							{
								"box": {
									"fontface": 1,
									"fontsize": 13.0,
									"id": "obj-3",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										10.0,
										131.0,
										225.0,
										21.0
									],
									"text": "objects"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"id": "obj-4",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										240.0,
										131.0,
										799.0,
										21.0
									],
									"text": "bachmcp.mask.2d, bachmcp.python, bachmcp.soundrender~, bachmcp.algorithm~"
								}
							}
						],
						"lines": []
					},
					"patching_rect": [
						602.5,
						205.0,
						102.5,
						22.0
					],
					"text": "p related",
					"varname": "related_tab"
				}
			},
			{
				"box": {
					"id": "obj-8",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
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
							1444.0,
							827.0
						],
						"showontab": 1,
						"boxes": [],
						"lines": []
					},
					"patching_rect": [
						745.0,
						205.0,
						57.5,
						22.0
					],
					"text": "p ?",
					"varname": "q_tab"
				}
			}
		],
		"lines": [],
		"autosave": 0
	}
}