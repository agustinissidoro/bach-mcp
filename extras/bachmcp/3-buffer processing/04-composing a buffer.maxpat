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
        "rect": [ 34.0, 92.0, 1852.0, 954.0 ],
        "boxes": [
            {
                "box": {
                    "id": "obj-13",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 1440.0, 302.0, 49.0, 22.0 ],
                    "text": "remove"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 1526.0, 8.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-11", "bachmcp.prompt", "set", "A sound collage like tape edit made of violin sounds. Each sample is different from the other, so we listen different versions of violins playing very different things - each sample is also differently processed so we understand them beloning to different places, perspectives, etc. It's important that we listen different spaces. Samples are meaningful gestures, attacks, one-shot techniques. Avoid samples too short that we can't relate to something musical - but also avoid samples that are too long.\nThe texture is dynamic and complex in density, space and rhythm. Changes are fast and abrupt. A collage means that a following event is really different and unrelated to the previous event.\n\nI want to control density over time with a function; I also want to control a spread of space and processing.", 5, "obj-11", "bachmcp.prompt", "set_negative", "granular" ]
                        },
                        {
                            "number": 9,
                            "data": [ 5, "obj-8", "bachmcp.prompt", "set", "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics, complex, with some internal irregular beatings, as if result of the inertia of the hit. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles, very short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual.", 5, "obj-8", "bachmcp.prompt", "set_negative", "crossfade, audible filtering" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"title\":\"violin_collage\",\"description\":\"A violin collage: deformed violin gestures interrupting and covering each other, each from a different place (real recorded rooms, or impossible bodies), density following a curve with abrupt jumps.\",\"path\":\"Macintosh HD:/Users/agustin/Documents/GitHub/bach-mcp/playground/recipes/violin_collage.json\",\"type\":\"buffer\",\"params\":[{\"name\":\"length_ms\",\"type\":\"slider\",\"range\":[15000,60000],\"step\":1,\"unit\":\"ms\",\"description\":\"length of the collage\",\"options\":null,\"value\":30000,\"default\":30000,\"kind\":\"time\",\"grid\":500,\"display\":\"\"},{\"name\":\"density_start\",\"type\":\"slider\",\"range\":[0.3,12],\"step\":0,\"unit\":\"/s\",\"description\":\"events a second at the start\",\"options\":null,\"value\":2,\"default\":2,\"kind\":\"\",\"grid\":0.1,\"display\":\"\"},{\"name\":\"density_peak\",\"type\":\"slider\",\"range\":[0.5,20],\"step\":0,\"unit\":\"/s\",\"description\":\"events a second at the peak\",\"options\":null,\"value\":8,\"default\":8,\"kind\":\"\",\"grid\":0.2,\"display\":\"\"},{\"name\":\"peak_at\",\"type\":\"slider\",\"range\":[0.1,0.9],\"step\":0,\"unit\":\"\",\"description\":\"where the density peak falls (0..1 of the length)\",\"options\":null,\"value\":0.6,\"default\":0.6,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"density_end\",\"type\":\"slider\",\"range\":[0.2,12],\"step\":0,\"unit\":\"/s\",\"description\":\"events a second at the end\",\"options\":null,\"value\":1.2,\"default\":1.2,\"kind\":\"\",\"grid\":0.1,\"display\":\"\"},{\"name\":\"abrupt\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"how hard the density jumps around the curve, in sudden blocks\",\"options\":null,\"value\":0.6,\"default\":0.6,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"regularity\",\"type\":\"slider\",\"range\":[0,0.8],\"step\":0,\"unit\":\"\",\"description\":\"0 clumps and holes, higher a steadier pulse\",\"options\":null,\"value\":0.15,\"default\":0.15,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"space_spread\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"how many sounds get a place and how strong the places are\",\"options\":null,\"value\":1,\"default\":0.7,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"deform\",\"type\":\"slider\",\"range\":[0,1],\"step\":0,\"unit\":\"\",\"description\":\"how strongly each violin image is deformed\",\"options\":null,\"value\":0.543038,\"default\":0.7,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"natural_share\",\"type\":\"slider\",\"range\":[0,0.6],\"step\":0,\"unit\":\"\",\"description\":\"share of sounds left undeformed\",\"options\":null,\"value\":0.268636,\"default\":0.15,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"a_patch_rate\",\"type\":\"slider\",\"range\":[0.03,0.6],\"step\":0,\"unit\":\"/s\",\"description\":\"splice and cover: how often a long line covers the strip\",\"options\":null,\"value\":0.379856,\"default\":0.2,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"a_floor_db\",\"type\":\"slider\",\"range\":[-30,-3],\"step\":1,\"unit\":\"dB\",\"description\":\"splice and cover: how far the strip sinks under a cover\",\"options\":null,\"value\":-19,\"default\":-12,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"a_ring_chance\",\"type\":\"slider\",\"range\":[0,0.7],\"step\":0,\"unit\":\"\",\"description\":\"splice and cover: chance a sound rings on under the next instead of being cut\",\"options\":null,\"value\":0.227948,\"default\":0.2,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"b_tear\",\"type\":\"slider\",\"range\":[0,0.85],\"step\":0,\"unit\":\"\",\"description\":\"torn insets: how much of each piece is torn away\",\"options\":null,\"value\":0.316771,\"default\":0.4,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"b_inset_share\",\"type\":\"slider\",\"range\":[0.1,0.95],\"step\":0,\"unit\":\"\",\"description\":\"torn insets: share of fragments with another fragment pasted in\",\"options\":null,\"value\":0.9,\"default\":0.5,\"kind\":\"\",\"grid\":0.01,\"display\":\"\"},{\"name\":\"b_duck_db\",\"type\":\"slider\",\"range\":[4,36],\"step\":1,\"unit\":\"dB\",\"description\":\"torn insets: how deep a fragment ducks under its inset\",\"options\":null,\"value\":30,\"default\":18,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"b_split_cents\",\"type\":\"slider\",\"range\":[200,1900],\"step\":1,\"unit\":\"mc\",\"description\":\"torn insets: how far the high band is raised in the split view\",\"options\":null,\"value\":700,\"default\":700,\"kind\":\"interval\",\"grid\":100,\"display\":\"cents\"},{\"name\":\"b_gate_db\",\"type\":\"slider\",\"range\":[3,20],\"step\":1,\"unit\":\"dB\",\"description\":\"torn insets: how hard partials and bow noise are separated\",\"options\":null,\"value\":10,\"default\":10,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"variation\",\"type\":\"slider\",\"range\":[1,16],\"step\":1,\"unit\":\"\",\"description\":\"another draw\",\"options\":null,\"value\":2,\"default\":1,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"seed\",\"type\":\"slider\",\"range\":[0,999],\"step\":1,\"unit\":\"\",\"description\":\"chance seed\",\"options\":null,\"value\":0,\"default\":0,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"plan\",\"type\":\"menu\",\"range\":null,\"step\":0,\"unit\":\"\",\"description\":\"which pre-composed plan the sound makes (each option of a run is another one)\",\"options\":[\"splice and cover\",\"torn insets\"],\"value\":\"torn insets\",\"default\":\"splice and cover\",\"kind\":\"\",\"grid\":0,\"display\":\"\"}],\"snap\":true,\"qualities\":{\"deformation\":{\"ends\":[\"a recognisable violin\",\"a cubist violin\"],\"value\":0.65,\"moves\":{\"deform\":[[0,0.1],[1,1]],\"natural_share\":[[0,0.5],[1,0.03]]}},\"space spread\":{\"ends\":[\"mostly dry\",\"every sound in its own place\"],\"value\":0.7,\"moves\":{\"space_spread\":[[0,0.05],[1,1]]}}},\"qualityPositions\":{\"deformation\":0.492264,\"space spread\":1,\"tear\":0.395964,\"insets\":1},\"layers\":{\"strip\":{\"text\":\"violin gestures cut against each other, each in another place\",\"description\":\"the main collage line: sounds interrupting each other\"},\"patches\":{\"text\":\"violin sounds laid over the line, covering it\",\"description\":\"inserts glued over the strip: while one sounds, what lies under it sinks back and darkens, then comes back\"}},\"materials\":{\"strokes\":{\"text\":\"a violin bow stroke, an accented arco attack or a short bowed phrase\",\"level\":\"event\",\"where\":{\"duration_ms\":[400,3500]},\"not\":\"synth, piano, guitar\",\"plan\":\"splice and cover\"},\"plucks\":{\"text\":\"a violin plucked pizzicato or struck col legno with the wood of the bow\",\"level\":\"event\",\"where\":{\"duration_ms\":[300,3000]},\"not\":\"synth, piano, guitar\",\"plan\":\"splice and cover\"},\"colors\":{\"text\":\"a violin playing harmonics, a fast tremolo, a scratch sul ponticello or a glissando\",\"level\":\"event\",\"where\":{\"duration_ms\":[500,4000]},\"not\":\"synth, piano, guitar\",\"plan\":\"splice and cover\"},\"lines\":{\"text\":\"a violin playing a long sustained note or a slow melodic phrase\",\"level\":\"section\",\"where\":{\"duration_ms\":[1500,6000]},\"not\":\"synth, piano, guitar\",\"plan\":\"splice and cover\"},\"irs\":{\"text\":\"an impulse response of a reverberant space, a stairwell, a church, a tank, a tunnel\",\"level\":\"file\",\"where\":{\"duration_ms\":[300,9000]},\"not\":\"music, voice\",\"prepare\":{\"level\":false},\"plan\":\"splice and cover\"},\"phrases\":{\"text\":\"a solo violin improvising, many different gestures and techniques\",\"level\":\"file\",\"where\":{\"duration_ms\":[6000,90000]},\"not\":\"synth, piano, guitar, orchestra\",\"plan\":\"torn insets\"}},\"plan_cards\":[{\"name\":\"splice and cover\",\"description\":\"Violin gestures chopped against each other like tape edits, each from a different real place (stairwell, church, tank, tunnel), many slowed, reversed, detuned or combed; now and then a long violin line covers the cut-up strip, which falls behind it and comes back.\",\"chain\":{\"strip\":[\"events density curve\",\"length cut at the next event\",\"voice fx per event: time deformation + a convolved real space\",\"stretch\",\"reverse\",\"varispeed\",\"glide\",\"stutter roll\",\"echo clean comb\",\"convolve recorded space\"],\"patches\":[\"events sparse\",\"varispeed + reverse\",\"convolve recorded space\",\"focus: patch in front, strip dimmed\"],\"mix\":[\"focus\",\"finish\"]},\"values\":{\"deform\":0.64,\"natural_share\":0.218,\"space_spread\":0.715,\"a_patch_rate\":0.23,\"a_floor_db\":-13,\"a_ring_chance\":0.18,\"plan\":\"splice and cover\"},\"qualities\":{\"coverage\":{\"ends\":[\"rare covers, strip clearly behind\",\"many covers, strip buried\"],\"value\":0.4,\"moves\":{\"a_patch_rate\":[[0,0.05],[1,0.5]],\"a_floor_db\":[[0,-6],[1,-24]]}},\"splice\":{\"ends\":[\"every sound cut by the next\",\"sounds ring under each other\"],\"value\":0.3,\"moves\":{\"a_ring_chance\":[[0,0],[1,0.6]]}}}},{\"name\":\"torn insets\",\"description\":\"Torn-out pieces of violin playing, starting and stopping mid-gesture, each a different view of the violin (split, glassy partials, bow hiss, ghost, metal) inside a different unreal place (a plate, a broken room, a pipe, a metal box); into many of them a second fragment is pasted, and the first ducks away under it.\",\"chain\":{\"strip\":[\"pieces of improvisations torn out\",\"band + pitch split\",\"spectral_gate peaks + frequency_shift\",\"spectral_gate noise + formant\",\"dissolve\",\"cross with another piece\",\"frequency_shift\",\"space plate / broken / dark / room\",\"resonator tube or plate as a space\",\"duck under its inset\"],\"patches\":[\"other pieces, another facet\",\"another space\",\"placed inside the strip event\"],\"mix\":[\"finish\"]},\"values\":{\"deform\":0.73,\"natural_share\":0.171,\"space_spread\":0.81,\"b_tear\":0.4,\"b_inset_share\":0.525,\"b_duck_db\":18,\"plan\":\"torn insets\"},\"qualities\":{\"tear\":{\"ends\":[\"whole pieces\",\"small torn scraps\"],\"value\":0.5,\"moves\":{\"b_tear\":[[0,0],[1,0.8]]}},\"insets\":{\"ends\":[\"few insets, light ducking\",\"insets everywhere, deep ducking\"],\"value\":0.5,\"moves\":{\"b_inset_share\":[[0,0.15],[1,0.9]],\"b_duck_db\":[[0,6],[1,30]]}}}}],\"tab\":\"qualities\",\"useOnly\":{},\"presetData\":{\"1\":{\"params\":{\"length_ms\":[30000],\"density_start\":[2],\"density_peak\":[8],\"peak_at\":[0.6],\"density_end\":[1.2],\"abrupt\":[0.6],\"regularity\":[0.15],\"space_spread\":[1],\"deform\":[0.788602],\"natural_share\":[0.140397],\"a_patch_rate\":[0.379856],\"a_floor_db\":[-19],\"a_ring_chance\":[0.141279],\"b_tear\":[0.4],\"b_inset_share\":[0.5],\"b_duck_db\":[18],\"b_split_cents\":[700],\"b_gate_db\":[10],\"variation\":[1],\"seed\":[0],\"plan\":[\"splice and cover\"]},\"qualities\":{\"deformation\":0.765113,\"space spread\":1,\"coverage\":0.733013,\"splice\":0.235465}}},\"presets\":{\"current\":0,\"stored\":{\"1\":true}},\"candRole\":\"phrases\",\"sourceMode\":\"nondestructive\",\"involutive\":false,\"selectionOnly\":true,\"bypass\":false,\"autoDump\":false,\"autoDumpChosen\":false,\"mute\":false,\"withinSelection\":false,\"pitchSnap\":3,\"timeSnap\":0}" ]
                    ],
                    "filename": "bachmcp.gui.params.v8ui.js",
                    "id": "obj-16",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "", "", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1707.0, 417.0, 367.0, 601.0 ],
                    "textfile": {
                        "filename": "bachmcp.gui.params.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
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
                    "patching_rect": [ 1526.0, 69.0, 458.0, 255.0 ],
                    "prompt_negative_text": "granular",
                    "prompt_sent": 0,
                    "prompt_text": "A sound collage like tape edit made of violin sounds. Each sample is different from the other, so we listen different versions of violins playing very different things - each sample is also differently processed so we understand them beloning to different places, perspectives, etc. It's important that we listen different spaces. Samples are meaningful gestures, attacks, one-shot techniques. Avoid samples too short that we can't relate to something musical - but also avoid samples that are too long.\nThe texture is dynamic and complex in density, space and rhythm. Changes are fast and abrupt. A collage means that a following event is really different and unrelated to the previous event.\n\nI want to control density over time with a function; I also want to control a spread of space and processing."
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "linecount": 3,
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "" ],
                    "patching_rect": [ 1526.0, 350.0, 381.0, 49.0 ],
                    "text": "bachmcp.soundrender~ violin_collage @database mydatabase @freesound 1 @freesound_candidates 20 @candidates 2 @plans 2 @database_mix 0.35 0.65 @freesound_write_with_preview 1"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 2146.0, 433.0, 150.0, 20.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 823.0, 289.0, 49.0, 22.0 ],
                    "text": "remove"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 148.0, 112.0, 35.0, 22.0 ],
                    "text": "open"
                }
            },
            {
                "box": {
                    "id": "obj-12",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "multichannelsignal", "bang" ],
                    "patching_rect": [ 1164.0, 1076.0, 174.0, 22.0 ],
                    "text": "mcs.play~ complex_texture.1 2"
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
                    "patching_rect": [ 1164.0, 1138.0, 96.0, 136.0 ],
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
                    "id": "obj-14",
                    "maxclass": "mc.ezdac~",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 1164.0, 1308.0, 45.0, 45.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-10",
                    "maxclass": "preset",
                    "numinlets": 1,
                    "numoutlets": 5,
                    "outlettype": [ "preset", "int", "preset", "int", "" ],
                    "patching_rect": [ 896.0, 20.0, 100.0, 40.0 ],
                    "preset_data": [
                        {
                            "number": 1,
                            "data": [ 5, "obj-8", "bachmcp.prompt", "set", "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics, complex, with some internal irregular beatings, as if result of the inertia of the hit. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles, very short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual.", 5, "obj-8", "bachmcp.prompt", "set_negative", "crossfade, audible filtering" ]
                        },
                        {
                            "number": 9,
                            "data": [ 5, "obj-8", "bachmcp.prompt", "set", "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics, complex, with some internal irregular beatings, as if result of the inertia of the hit. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles, very short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual.", 5, "obj-8", "bachmcp.prompt", "set_negative", "crossfade, audible filtering" ]
                        }
                    ]
                }
            },
            {
                "box": {
                    "embed": 0,
                    "embedstate": [
                        [ "restore", "{\"title\":\"metal2rain\",\"description\":\"A bell struck hard rings out whole and narrow; under its decay its own ring is held, enriched and beating, opens wide and slowly becomes soft wide rain, with faint sparkling metal dust.\",\"path\":\"Macintosh HD:/Users/agustin/Documents/GitHub/bach-mcp/playground/recipes/metal2rain.json\",\"type\":\"buffer\",\"params\":[{\"name\":\"length_ms\",\"type\":\"slider\",\"range\":[18000,45000],\"step\":1,\"unit\":\"ms\",\"description\":\"length of the whole sound\",\"options\":null,\"value\":28000,\"default\":28000,\"kind\":\"time\",\"grid\":200,\"display\":\"\"},{\"name\":\"punch\",\"type\":\"slider\",\"range\":[0,0.7],\"step\":0,\"unit\":\"\",\"description\":\"how hard the strike hits\",\"options\":null,\"value\":0.26,\"default\":0.3,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"ring_ms\",\"type\":\"slider\",\"range\":[800,8000],\"step\":1,\"unit\":\"ms\",\"description\":\"latest moment of the ring that is held under the decay\",\"options\":null,\"value\":5079,\"default\":3000,\"kind\":\"time\",\"grid\":50,\"display\":\"\"},{\"name\":\"richness\",\"type\":\"slider\",\"range\":[0.1,0.7],\"step\":0,\"unit\":\"\",\"description\":\"extra partials from the bell's own spectrum\",\"options\":null,\"value\":0.484406,\"default\":0.4,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"brightness\",\"type\":\"slider\",\"range\":[0.5,0.95],\"step\":0,\"unit\":\"\",\"description\":\"how bright the added partials are\",\"options\":null,\"value\":0.7163,\"default\":0.8,\"kind\":\"\",\"grid\":0.005,\"display\":\"\"},{\"name\":\"beating\",\"type\":\"slider\",\"range\":[2,35],\"step\":1,\"unit\":\"mc\",\"description\":\"detune between partials: inner beating\",\"options\":null,\"value\":12,\"default\":12,\"kind\":\"interval\",\"grid\":100,\"display\":\"cents\"},{\"name\":\"beat_hz\",\"type\":\"slider\",\"range\":[0.3,6],\"step\":0,\"unit\":\"Hz\",\"description\":\"irregular beat from the shifted partials\",\"options\":null,\"value\":1.7731,\"default\":1.5,\"kind\":\"\",\"grid\":0.05,\"display\":\"\"},{\"name\":\"width\",\"type\":\"slider\",\"range\":[0.4,0.75],\"step\":0,\"unit\":\"\",\"description\":\"how wide the resonance opens\",\"options\":null,\"value\":0.5744,\"default\":0.6,\"kind\":\"\",\"grid\":0.002,\"display\":\"\"},{\"name\":\"morph_start\",\"type\":\"slider\",\"range\":[0.2,0.5],\"step\":0,\"unit\":\"\",\"description\":\"when the ring starts becoming rain (share of the length)\",\"options\":null,\"value\":0.3836,\"default\":0.3,\"kind\":\"\",\"grid\":0.002,\"display\":\"\"},{\"name\":\"morph_end\",\"type\":\"slider\",\"range\":[0.6,0.92],\"step\":0,\"unit\":\"\",\"description\":\"when it is fully rain\",\"options\":null,\"value\":0.8167,\"default\":0.8,\"kind\":\"\",\"grid\":0.002,\"display\":\"\"},{\"name\":\"dust_density\",\"type\":\"slider\",\"range\":[3,40],\"step\":1,\"unit\":\"\",\"description\":\"sparkles per second at the start\",\"options\":null,\"value\":12,\"default\":15,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"dust_level\",\"type\":\"slider\",\"range\":[-28,-6],\"step\":1,\"unit\":\"dB\",\"description\":\"loudness of the dust\",\"options\":null,\"value\":-22,\"default\":-13,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"variation\",\"type\":\"slider\",\"range\":[1,16],\"step\":1,\"unit\":\"\",\"description\":\"another take\",\"options\":null,\"value\":2,\"default\":1,\"kind\":\"\",\"grid\":1,\"display\":\"\"},{\"name\":\"seed\",\"type\":\"slider\",\"range\":[0,999],\"step\":1,\"unit\":\"\",\"description\":\"chance\",\"options\":null,\"value\":7,\"default\":7,\"kind\":\"\",\"grid\":1,\"display\":\"\"}],\"snap\":true,\"qualities\":{\"ring\":{\"ends\":[\"plain, held early\",\"rich, held later\"],\"value\":0.5,\"moves\":{\"ring_ms\":[[0,1200],[1,7000]],\"richness\":[[0,0.15],[1,0.65]]}},\"inner beating\":{\"ends\":[\"calm\",\"restless\"],\"value\":0.4,\"moves\":{\"beating\":[[0,3],[1,32]],\"beat_hz\":[[0,0.4],[1,5]]}},\"when the rain comes\":{\"ends\":[\"early\",\"late\"],\"value\":0.35,\"moves\":{\"morph_start\":[[0,0.2],[1,0.48]],\"morph_end\":[[0,0.62],[1,0.92]]}},\"dust\":{\"ends\":[\"a few faint grains\",\"a shower of sparkles\"],\"value\":0.45,\"moves\":{\"dust_density\":[[0,4],[1,35]],\"dust_level\":[[0,-26],[1,-8]]}}},\"qualityPositions\":{\"ring\":0.67,\"inner beating\":0.3,\"when the rain comes\":0.66,\"dust\":0.21},\"layers\":{\"hit\":{\"text\":\"a bell struck hard, ringing out, centred\",\"description\":\"the whole bell recording with its natural decay, narrow\"},\"resonance\":{\"text\":\"a rich beating sustained bell ring slowly turning into soft wide rain\",\"description\":\"the bell's loud ring held under its decay, enriched, widening and morphing into rain\"},\"dust\":{\"text\":\"very soft tiny sparkles\",\"description\":\"metal dust shed by the hit, thinning out\"}},\"materials\":{\"bell\":{\"text\":\"a large bell struck once, long ringing decay\",\"level\":\"file\",\"not\":\"music, voice\",\"where\":{\"duration_ms\":[7000,120000]}},\"rain\":{\"text\":\"soft steady rain on leaves, fine drops, wide\",\"level\":\"section\",\"not\":\"music, voice, thunder\",\"where\":{\"duration_ms\":[6000,600000]}},\"dust\":{\"text\":\"tiny glass crumbs and fine sparkles, delicate crackles\",\"level\":\"attack\",\"not\":\"music, voice\",\"where\":{\"duration_ms\":[20,800]}}},\"plan_cards\":[],\"tab\":\"qualities\",\"useOnly\":{},\"presetData\":{},\"presets\":{\"current\":0,\"stored\":{}},\"candRole\":\"dust\",\"sourceMode\":\"nondestructive\",\"involutive\":false,\"selectionOnly\":true,\"bypass\":false,\"autoDump\":false,\"autoDumpChosen\":false,\"mute\":false,\"withinSelection\":false,\"pitchSnap\":3,\"timeSnap\":0}" ]
                    ],
                    "filename": "bachmcp.gui.params.v8ui.js",
                    "id": "obj-9",
                    "maxclass": "v8ui",
                    "numinlets": 1,
                    "numoutlets": 4,
                    "outlettype": [ "", "", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 1048.0, 417.0, 367.0, 601.0 ],
                    "textfile": {
                        "filename": "bachmcp.gui.params.v8ui.js",
                        "flags": 0,
                        "embed": 0,
                        "autowatch": 1
                    }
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
                    "patching_rect": [ 896.0, 69.0, 458.0, 255.0 ],
                    "prompt_negative_text": "crossfade, audible filtering",
                    "prompt_sent": 0,
                    "prompt_text": "A strong metal hit, like a bell, very resonant, that slowly morphs into a soft rain. The resonance of the hit is very rich in harmonics, complex, with some internal irregular beatings, as if result of the inertia of the hit. There resonance layer has also some little particles of dust, as if the metal had broken or lost some particles due to the strenght of the hit. The dust is extremely soft and is like little sparkles, very short and delicate. The metal sound starts very narrow in the stereo field and its resonance opens up gradually. The complex resonance morphs into the rain. The rain occupies fully the stereo field and is very wide. The morphing is slow and gradual."
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "linecount": 3,
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "", "", "" ],
                    "patching_rect": [ 896.0, 350.0, 323.0, 49.0 ],
                    "text": "bachmcp.soundrender~ metal2rain @database mydatabase @freesound 1 @freesound_candidates 10 @candidates 5"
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
                    "patching_rect": [ 83.0, 111.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "dict.view",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 83.0, 210.0, 415.0, 360.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 83.0, 161.0, 299.0, 22.0 ],
                    "text": "bachmcp.server claude @model opus @effort medium"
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
                    "destination": [ "obj-8", 0 ],
                    "source": [ "obj-10", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-5", 0 ],
                    "source": [ "obj-11", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-25", 0 ],
                    "source": [ "obj-12", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-5", 0 ],
                    "source": [ "obj-13", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "midpoints": [ 1832.5, 1062.0, 1173.5, 1062.0 ],
                    "source": [ "obj-16", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-5", 0 ],
                    "midpoints": [ 1716.5, 1032.98046875, 1457.984375, 1032.98046875, 1457.984375, 335.875, 1535.5, 335.875 ],
                    "source": [ "obj-16", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-11", 0 ],
                    "source": [ "obj-17", 0 ]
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
                    "destination": [ "obj-14", 0 ],
                    "source": [ "obj-25", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-9", 0 ],
                    "source": [ "obj-3", 1 ]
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
                    "destination": [ "obj-16", 0 ],
                    "source": [ "obj-5", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "source": [ "obj-6", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "source": [ "obj-8", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-12", 0 ],
                    "source": [ "obj-9", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "midpoints": [ 1057.5, 1042.6049023853943, 851.10546875, 1042.6049023853943, 851.10546875, 330.9140625, 905.5, 330.9140625 ],
                    "source": [ "obj-9", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-25": [ "mc.live.gain~", "mc.live.gain~", 0 ],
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