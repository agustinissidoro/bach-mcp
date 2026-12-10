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
            1700.0,
            954.0
        ],
        "boxes": [
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-101",
                    "linecount": 4,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        12.0,
                        1100.0,
                        60.0
                    ],
                    "text": "Freesound as a database\n\nFreesound's own library can be searched like a database: the sounds found there are described once and kept in freesound.db, next to your own databases. Searching and listening to previews needs only an API key; downloading the original files needs a login too. Both take about five minutes, once."
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-102",
                    "linecount": 7,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        90,
                        1100.0,
                        105.0
                    ],
                    "text": "1. Get the key\n\nLog in (or sign up) at freesound.org, then open https://freesound.org/apiv2/apply and create a new API credential: any name and description, and for what you use it, e.g. a personal research/composition tool. If it asks for a callback URL, leave it empty or use https://freesound.org/home/app_permissions/permission_granted/. The page then shows two values: \"Client id\" and \"Client secret/Api key\". Keep that page open."
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-103",
                    "linecount": 8,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        230,
                        1100.0,
                        120.0
                    ],
                    "text": "2. Give them to bachmcp\n\nCreate a text file called bachmcp.local.toml in the bachmcp folder, next to bachmcp.toml (it is not in git; this is where keys live), with:\n\n[audio]\nfreesound_api_key = \"the Client secret/Api key\"\nfreesound_client_id = \"the Client id\"\n\nRestart bachmcp (close and reopen the patch, or restart the server) so it reads the file."
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-104",
                    "linecount": 6,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        390,
                        1100.0,
                        90.0
                    ],
                    "text": "3. Log in once (only to keep the original files)\n\nWithout it you can search and hear previews. To download originals: send  login  to the freesound script (bachmcp.server.freesound.js), or in a terminal run  python py/main.py freesound-login . A browser page opens: allow access and copy the code it shows (or the whole address of the page). In Max send  code <that code>  to the same script; in the terminal paste it when asked. The login is kept in freesound_token.json and renews itself."
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-105",
                    "linecount": 6,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        510,
                        1100.0,
                        90.0
                    ],
                    "text": "4. Use it\n\nIn a buffer instance, send  buffer_settings freesound 1  : before each run every material role is also searched on Freesound, and what is found is added to freesound.db. Or name it as a source:  buffer_settings soundfile_sources database freesound . Freesound allows 60 requests a minute and 2000 a day, so a run reports how many it used."
                }
            },
            {
                "box": {
                    "fontface": 0,
                    "id": "obj-106",
                    "linecount": 3,
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [
                        14.0,
                        620,
                        1100.0,
                        45.0
                    ],
                    "text": "If something fails, the message says which key is missing: 'needs [audio] freesound_api_key' = step 2, 'not logged in' = step 3. Never put the key in a patch or in a prompt."
                }
            }
        ],
        "lines": [],
        "autosave": 0,
        "patchlinecolor": [
            0.592156862745098,
            0.592156862745098,
            0.592156862745098,
            1.0
        ]
    }
}