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
			406.0,
			231.0,
			1069.0,
			853.0
		],
		"showrootpatcherontab": 0,
		"autosave": 0,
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
					"text": "js helpstarter bachmcp.mask.2d"
				}
			},
			{
				"box": {
					"border": 0,
					"filename": "helpname.js",
					"id": "obj-2",
					"ignoreclick": 1,
					"jsarguments": [
						"bachmcp.mask.2d"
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
					"patching_rect": [
						10.0,
						205.0,
						87.5,
						22.0
					],
					"text": "p basic",
					"varname": "basic_tab",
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.2d"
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
									],
									"id": "obj-1"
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
										100,
										1040,
										36
									],
									"text": "Masks over time and up an axis: each a field of weights 0..1, painted with the mouse, one lane each. A recipe reads one by its name (ac.mask(\"melody\")) to place what it makes: pitches, positions in space, frequencies. Paint below: drag adds, option-drag takes away, shift-drag blurs.",
									"linecount": 2,
									"id": "obj-2"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.2d.js",
									"jsarguments": [
										"melody"
									],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"textfile": {
										"filename": "bachmcp.mask.2d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30,
										150,
										600,
										160
									],
									"id": "obj-3"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30,
										330,
										189.60000000000002,
										23.0
									],
									"text": "prepend call buffer_mask",
									"id": "obj-4"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30,
										365,
										86.0,
										23.0
									],
									"text": "print mask",
									"id": "obj-5"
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
										150,
										380,
										81
									],
									"text": "The arguments are masks (here one, melody, on the pitch axis). After every change (a stroke let go, a message) the box sends dictionary <name>, nothing else: one Max dictionary, a dictionary inside it for each mask.",
									"linecount": 5,
									"id": "obj-6"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										230,
										330,
										810,
										36
									],
									"text": "In a patch: [prepend call buffer_mask] \u2192 [bachmcp.python] running max_runner.py, the buffer instance's runner: these become the instance's masks (those not in the dictionary go). Here it only prints.",
									"linecount": 2,
									"id": "obj-7"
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
										410,
										37.6,
										23.0
									],
									"text": "bang",
									"id": "obj-8"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										90,
										410,
										600,
										21
									],
									"text": "sends every mask again (after the runner starts: it does not save masks).",
									"id": "obj-9"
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
										450,
										1040,
										21
									],
									"text": "Several masks in one box",
									"fontface": 1,
									"id": "obj-10"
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
										474,
										1040,
										36
									],
									"text": "mask <name> [<axis>] makes a mask, a lane (pitch unless an axis follows the name). <name> <verb> tells that mask only; <verb> alone tells every mask.",
									"linecount": 2,
									"id": "obj-11"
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
										520,
										237.4,
										23.0
									],
									"text": "mask melody, mask space azimuth",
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
										550,
										111.60000000000001,
										23.0
									],
									"text": "space gradient",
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
										150,
										550,
										96.80000000000001,
										23.0
									],
									"text": "melody clear",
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
										260,
										550,
										45.0,
										23.0
									],
									"text": "clear",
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
										320,
										550,
										96.80000000000001,
										23.0
									],
									"text": "space remove",
									"id": "obj-16"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.2d.js",
									"jsarguments": [],
									"maxclass": "v8ui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"textfile": {
										"filename": "bachmcp.mask.2d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30,
										585,
										600,
										220
									],
									"id": "obj-17"
								}
							},
							{
								"box": {
									"maxclass": "dict.view",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										660.0,
										520.0,
										380.0,
										260.0
									],
									"id": "obj-18"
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
										785,
										380,
										21
									],
									"text": "[dict.view]: what the box sends, one dictionary of masks.",
									"id": "obj-19"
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
										"obj-17",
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
										"obj-17",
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
										"obj-17",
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
										"obj-17",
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
										"obj-18",
										0
									],
									"source": [
										"obj-17",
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
					"id": "obj-4",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
					"patching_rect": [
						137.5,
						205.0,
						155.0,
						22.0
					],
					"text": "p mouse and keys",
					"varname": "mouse_and_keys_tab",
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.2d"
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
									],
									"id": "obj-1"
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
										100,
										1040,
										36
									],
									"text": "The mouse does the painting; keys held with it change what it does. The brush is a disc: a stretch of time and of the axis. A stroke builds up as it passes again, like an airbrush: with strength 0.10 the weight comes in layers.",
									"linecount": 2,
									"id": "obj-2"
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
										140,
										225,
										21
									],
									"text": "drag",
									"fontface": 1,
									"id": "obj-3"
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
										140,
										799,
										21
									],
									"text": "add: the weight rises toward 1 where the brush passes.",
									"id": "obj-4"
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
										167,
										225,
										21
									],
									"text": "option-drag",
									"fontface": 1,
									"id": "obj-5"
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
										167,
										799,
										21
									],
									"text": "subtract: it falls toward 0.",
									"id": "obj-6"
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
										194,
										225,
										21
									],
									"text": "shift-drag",
									"fontface": 1,
									"id": "obj-7"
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
										194,
										799,
										21
									],
									"text": "blur: each cell moves toward its neighbours, in time and up the axis.",
									"id": "obj-8"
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
										221,
										225,
										21
									],
									"text": "wheel",
									"fontface": 1,
									"id": "obj-9"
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
										221,
										799,
										21
									],
									"text": "the brush's size (the circle where the pointer is).",
									"id": "obj-10"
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
										248,
										225,
										21
									],
									"text": "shift-wheel",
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
										240,
										248,
										799,
										21
									],
									"text": "the brush's edge: up sharpens (hard), down softens (a long fall). The inner circle is its full part.",
									"id": "obj-12"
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
										275,
										225,
										21
									],
									"text": "cmd-wheel",
									"fontface": 1,
									"id": "obj-13"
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
										275,
										799,
										21
									],
									"text": "the brush's strength.",
									"id": "obj-14"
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
										302,
										225,
										21
									],
									"text": "[  ]   {  }",
									"fontface": 1,
									"id": "obj-15"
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
										302,
										799,
										21
									],
									"text": "with [key] connected: smaller / bigger, softer / sharper, while the pointer is over the box.",
									"id": "obj-16"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.2d.js",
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
									"textfile": {
										"filename": "bachmcp.mask.2d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30,
										349,
										600,
										180
									],
									"id": "obj-17"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "newobj",
									"numinlets": 0,
									"numoutlets": 4,
									"outlettype": [
										"",
										"",
										"",
										""
									],
									"patching_rect": [
										30,
										549,
										34.2,
										23.0
									],
									"text": "key",
									"id": "obj-18"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										30,
										584,
										93.4,
										23.0
									],
									"text": "prepend keypress",
									"id": "obj-19"
								}
							},
							{
								"box": {
									"fontsize": 13.0,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										200,
										549,
										600,
										21
									],
									"text": "[key] \u2192 [prepend keypress] \u2192 the mask: keys work only while the pointer is over it.",
									"id": "obj-20"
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
						332.5,
						205.0,
						110.0,
						22.0
					],
					"text": "p messages",
					"varname": "messages_tab",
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.2d"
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
									],
									"id": "obj-1"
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
										100,
										1040,
										21
									],
									"text": "What a mask means, and painting by numbers. <verb> tells every mask; <name> <verb> tells one (level clear). Each change sends the dictionary.",
									"id": "obj-2"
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
										130,
										225,
										21
									],
									"text": "axis <preset>",
									"fontface": 1,
									"id": "obj-3"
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
										130,
										799,
										21
									],
									"text": "pitch (C2..C8, a row a semitone), azimuth, elevation, frequency (log), distance, amount; the rows resampled.",
									"id": "obj-4"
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
										157,
										225,
										21
									],
									"text": "axis <name> <unit> <low> <high> [log]",
									"fontface": 1,
									"id": "obj-5"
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
										157,
										799,
										21
									],
									"text": "your own (units mc, deg, hz, db, m, ms, none); the rows kept.",
									"id": "obj-6"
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
										184,
										225,
										21
									],
									"text": "target <word> | none",
									"fontface": 1,
									"id": "obj-7"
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
										184,
										799,
										21
									],
									"text": "what it is bound to (a parameter of the recipe, e.g. pitch, azimuth); none: free, the model decides.",
									"id": "obj-8"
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
										211,
										225,
										21
									],
									"text": "follow <0..1>",
									"fontface": 1,
									"id": "obj-9"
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
										211,
										799,
										21
									],
									"text": "how closely the recipe must follow it (1: exactly; less: a guide).",
									"id": "obj-10"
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
										238,
										225,
										21
									],
									"text": "about <words...>",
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
										240,
										238,
										799,
										21
									],
									"text": "what it is for, in words, for the model.",
									"id": "obj-12"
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
										265,
										225,
										21
									],
									"text": "clear   fill <0..1>   invert",
									"fontface": 1,
									"id": "obj-13"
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
										265,
										799,
										21
									],
									"text": "a whole mask at once.",
									"id": "obj-14"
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
										292,
										225,
										21
									],
									"text": "gradient [<from> <to> [<start_ms> <end_ms>]]",
									"fontface": 1,
									"id": "obj-15"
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
										292,
										799,
										21
									],
									"text": "a ramp along time over that part, every row; the rest kept.",
									"id": "obj-16"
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
										319,
										225,
										21
									],
									"text": "noise <amount> [<seed>]",
									"fontface": 1,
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
										240,
										319,
										799,
										21
									],
									"text": "every cell moved by chance (the same seed, the same noise).",
									"id": "obj-18"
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
										346,
										225,
										21
									],
									"text": "feather <cells>",
									"fontface": 1,
									"id": "obj-19"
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
										346,
										799,
										21
									],
									"text": "softened, along time and up the axis.",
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
										10,
										373,
										225,
										21
									],
									"text": "playhead <ms>",
									"fontface": 1,
									"id": "obj-21"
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
										373,
										799,
										21
									],
									"text": "a line where the music is (-1 hides it).",
									"id": "obj-22"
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
										400,
										225,
										21
									],
									"text": "mask <name> [<axis>] ...",
									"fontface": 1,
									"id": "obj-23"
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
										400,
										799,
										21
									],
									"text": "a new mask for each name; a name cannot be a message of the box (clear, axis, length ...).",
									"id": "obj-24"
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
										427,
										225,
										21
									],
									"text": "remove   <name> name <new>",
									"fontface": 1,
									"id": "obj-25"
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
										427,
										799,
										21
									],
									"text": "<name> remove: that mask goes, remove alone every mask; renames one.",
									"id": "obj-26"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.2d.js",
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
									"textfile": {
										"filename": "bachmcp.mask.2d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30,
										554,
										600,
										180
									],
									"id": "obj-27"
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
										464,
										111.60000000000001,
										23.0
									],
									"text": "axis frequency",
									"id": "obj-28"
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
										370,
										464,
										82.0,
										23.0
									],
									"text": "axis pitch",
									"id": "obj-29"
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
										710,
										464,
										185.60000000000002,
										23.0
									],
									"text": "target pitch, follow 0.8",
									"id": "obj-30"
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
										492,
										156.0,
										23.0
									],
									"text": "gradient 0 1 0 15000",
									"id": "obj-31"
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
										370,
										492,
										185.60000000000002,
										23.0
									],
									"text": "gradient 1 0 15000 30000",
									"id": "obj-32"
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
										710,
										492,
										96.80000000000001,
										23.0
									],
									"text": "noise 0.15 3",
									"id": "obj-33"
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
										520,
										74.60000000000001,
										23.0
									],
									"text": "feather 3",
									"id": "obj-34"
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
										370,
										520,
										52.400000000000006,
										23.0
									],
									"text": "invert",
									"id": "obj-35"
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
										710,
										520,
										45.0,
										23.0
									],
									"text": "clear",
									"id": "obj-36"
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
										548,
										111.60000000000001,
										23.0
									],
									"text": "playhead 12000",
									"id": "obj-37"
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-27",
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
										"obj-27",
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
										"obj-27",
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
										"obj-27",
										0
									],
									"source": [
										"obj-31",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-32",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-33",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-34",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-35",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-36",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"source": [
										"obj-37",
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
						482.5,
						205.0,
						80.0,
						22.0
					],
					"text": "p look",
					"varname": "look_tab",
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.2d"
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
									],
									"id": "obj-1"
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
										100,
										1040,
										21
									],
									"text": "Attributes: the Inspector, @ in the box, these attrui, or as messages. Colors are RGBA.",
									"id": "obj-2"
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
										130,
										225,
										21
									],
									"text": "length  resolution",
									"fontface": 1,
									"id": "obj-3"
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
										130,
										799,
										21
									],
									"text": "its duration (ms) and its columns (ms each): length keeps the painted times, resolution resamples.",
									"id": "obj-4"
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
										157,
										225,
										21
									],
									"text": "radius  strength  hardness",
									"fontface": 1,
									"id": "obj-5"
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
										157,
										799,
										21
									],
									"text": "the brush: size (px), how much one pass gives (0.10), its edge (0 soft .. 1 hard).",
									"id": "obj-6"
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
										184,
										225,
										21
									],
									"text": "show_grid  grid_unit  grid_color",
									"fontface": 1,
									"id": "obj-7"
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
										184,
										799,
										21
									],
									"text": "off by default: a line every grid_unit ms, with its time as often as there is room.",
									"id": "obj-8"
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
										211,
										225,
										21
									],
									"text": "bgcolor  frame",
									"fontface": 1,
									"id": "obj-9"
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
										211,
										799,
										21
									],
									"text": "the frame around the lanes, and its width (px).",
									"id": "obj-10"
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
										238,
										225,
										21
									],
									"text": "lanecolor  color",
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
										240,
										238,
										799,
										21
									],
									"text": "empty, and fully painted (between them, the weight).",
									"id": "obj-12"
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
										265,
										225,
										21
									],
									"text": "textcolor  show_name",
									"fontface": 1,
									"id": "obj-13"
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
										265,
										799,
										21
									],
									"text": "the brush and the playhead; and whether the names show (dark or light by what is under them).",
									"id": "obj-14"
								}
							},
							{
								"box": {
									"border": 0,
									"filename": "bachmcp.mask.2d.js",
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
									"textfile": {
										"filename": "bachmcp.mask.2d.js",
										"flags": 0,
										"embed": 0,
										"autowatch": 1
									},
									"patching_rect": [
										30,
										312,
										600,
										160
									],
									"id": "obj-15"
								}
							},
							{
								"box": {
									"attr": "length",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30,
										492,
										240,
										23.0
									],
									"id": "obj-16"
								}
							},
							{
								"box": {
									"attr": "resolution",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280,
										492,
										240,
										23.0
									],
									"id": "obj-17"
								}
							},
							{
								"box": {
									"attr": "radius",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530,
										492,
										240,
										23.0
									],
									"id": "obj-18"
								}
							},
							{
								"box": {
									"attr": "strength",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780,
										492,
										240,
										23.0
									],
									"id": "obj-19"
								}
							},
							{
								"box": {
									"attr": "hardness",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30,
										520,
										240,
										23.0
									],
									"id": "obj-20"
								}
							},
							{
								"box": {
									"attr": "show_grid",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280,
										520,
										240,
										23.0
									],
									"id": "obj-21"
								}
							},
							{
								"box": {
									"attr": "grid_unit",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530,
										520,
										240,
										23.0
									],
									"id": "obj-22"
								}
							},
							{
								"box": {
									"attr": "frame",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780,
										520,
										240,
										23.0
									],
									"id": "obj-23"
								}
							},
							{
								"box": {
									"attr": "show_name",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30,
										548,
										240,
										23.0
									],
									"id": "obj-24"
								}
							},
							{
								"box": {
									"attr": "grid_color",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280,
										548,
										240,
										23.0
									],
									"id": "obj-25"
								}
							},
							{
								"box": {
									"attr": "bgcolor",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										530,
										548,
										240,
										23.0
									],
									"id": "obj-26"
								}
							},
							{
								"box": {
									"attr": "lanecolor",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										780,
										548,
										240,
										23.0
									],
									"id": "obj-27"
								}
							},
							{
								"box": {
									"attr": "color",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										30,
										576,
										240,
										23.0
									],
									"id": "obj-28"
								}
							},
							{
								"box": {
									"attr": "textcolor",
									"maxclass": "attrui",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"parameter_enable": 0,
									"patching_rect": [
										280,
										576,
										240,
										23.0
									],
									"id": "obj-29"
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
						602.5,
						205.0,
						102.5,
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [
							{
								"box": {
									"border": 0,
									"filename": "helpdetails.js",
									"ignoreclick": 1,
									"jsarguments": [
										"bachmcp.mask.2d"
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
									],
									"id": "obj-1"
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
										100,
										1040,
										21
									],
									"text": "Other bachmcp objects that work with it.",
									"id": "obj-2"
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
										131,
										225,
										21
									],
									"text": "objects",
									"fontface": 1,
									"id": "obj-3"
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
										131,
										799,
										21
									],
									"text": "bachmcp.mask.1d (the same box over time only), bachmcp.python, bachmcp.soundrender~",
									"id": "obj-4"
								}
							}
						],
						"lines": []
					}
				}
			},
			{
				"box": {
					"id": "obj-8",
					"maxclass": "newobj",
					"numinlets": 0,
					"numoutlets": 0,
					"patching_rect": [
						745.0,
						205.0,
						57.5,
						22.0
					],
					"text": "p ?",
					"varname": "q_tab",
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
							1069.0,
							827.0
						],
						"showontab": 1,
						"boxes": [],
						"lines": []
					}
				}
			}
		],
		"lines": []
	}
}