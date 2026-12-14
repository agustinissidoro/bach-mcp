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
        "rect": [ 514.0, 92.0, 940.0, 853.0 ],
        "boxes": [
            {
                "box": {
                    "bgcolor": [ 1.0, 0.0, 0.0, 1.0 ],
                    "id": "obj-13",
                    "linecount": 3,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 31.0, 27.0, 609.0, 47.0 ],
                    "presentation_linecount": 5,
                    "text": "If you have installed the package using the package installer .dmg, then you can skip these steps!\n\nIf you have cloned the repo, then you need to complete the installation."
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "linecount": 9,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 434.0, 465.0, 319.0, 141.0 ],
                    "text": "When installing for Claude, you need to have the Claude App installed. Claude Code is also necessary to prompt directly from Max (instead of prompting from Claude app), but currently Claude Code doesn't have a free version.\nIf installing for Claude, you might need to run an authorisation. This is the only step in which you need to use the terminal. The rest (downloading models, starting the server, etc.) can be done in Max through bachmcp.server\n"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-12",
                    "linecount": 2,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 31.0, 106.0, 342.0, 33.0 ],
                    "text": "bachmcp relies on a specific folder structure. The main folder needs to be placed inside /Max 9/Packages"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-11",
                    "linecount": 4,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 50.0, 760.0, 486.0, 60.0 ],
                    "text": "To uninstall bachmcp, simply remove the folder from Max's packages.\n\nIf you also had a Claude installation, you will need to remove the entry from Claude manually. Leaving it does no harm, but Claude will try to connect to it."
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-10",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 31.0, 152.0, 342.0, 20.0 ],
                    "text": "To install bachmcp you need Python 3.11 or newer"
                }
            },
            {
                "box": {
                    "id": "obj-9",
                    "linecount": 8,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 291.0, 615.0, 318.0, 114.0 ],
                    "text": "Both versions of installation will create a venv using any Python version on your machine. Be aware that, if you have Conda installed and it creates a venv using Conda's Python version, whevener you remove Conda you will have to do another installation.\n\nThe Claude installation will try to automatically set the MCP. If it fails, you will have to do it manually."
                }
            },
            {
                "box": {
                    "id": "obj-8",
                    "linecount": 4,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 434.0, 378.0, 318.0, 74.0 ],
                    "text": "Check the console to follow the installation state. If the installation succeeds, you can continue either with downloading a model (check 2 - downloading a model) or using it with Claude.\n"
                }
            },
            {
                "box": {
                    "id": "obj-7",
                    "linecount": 3,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 291.0, 188.0, 318.0, 47.0 ],
                    "text": "Choose only one:\n1) \"install\" will install both, claude and local options\n2) \"install [arg]\" will only install that option"
                }
            },
            {
                "box": {
                    "id": "obj-6",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 394.0, 404.0, 32.0, 22.0 ],
                    "text": "print"
                }
            },
            {
                "box": {
                    "id": "obj-5",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 441.0, 247.0, 67.0, 22.0 ],
                    "text": "install local"
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 345.0, 247.0, 78.0, 22.0 ],
                    "text": "install claude"
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "message",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 291.0, 247.0, 39.0, 22.0 ],
                    "text": "install"
                }
            },
            {
                "box": {
                    "id": "obj-1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "dictionary", "" ],
                    "patching_rect": [ 291.0, 346.0, 122.0, 22.0 ],
                    "text": "bachmcp.server local"
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-6", 0 ],
                    "source": [ "obj-1", 1 ]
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
                    "destination": [ "obj-1", 0 ],
                    "midpoints": [ 354.5, 332.0, 300.5, 332.0 ],
                    "source": [ "obj-4", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-1", 0 ],
                    "midpoints": [ 450.5, 332.0, 300.5, 332.0 ],
                    "source": [ "obj-5", 0 ]
                }
            }
        ],
        "autosave": 0
    }
}