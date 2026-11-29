"""Freesound (https://freesound.org/docs/api/): search, study, download.

Two keys, both from https://freesound.org/apiv2/apply, in bachmcp.local.toml [audio] (not in git):
    freesound_client_id   the "Client id" of your API credential
    freesound_api_key     its "Client secret/Api key"

Search, sound information and previews need only the key. The original file needs OAuth2:
`python py/main.py freesound-login` once opens the authorization page, you paste the code
it shows, and the tokens are kept in freesound_token.json at the root of the repository
(not in git). The access token lasts a day and is refreshed by itself.

Study before downloading: `search` gives name, tags, description, license, duration and
Freesound's analysis; `preview` fetches the HQ mp3 preview so our own analysis
(text spectrogram, tagger, CLAP) can read it; `download` fetches the original.
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from ..config import REPO_ROOT, AudioConfig, ConfigError

API = "https://freesound.org/apiv2"
TOKEN_FILE = os.path.join(REPO_ROOT, "freesound_token.json")
DEFAULT_REDIRECT = "https://freesound.org/home/app_permissions/permission_granted/"
INFO = ("id,name,tags,description,license,username,duration,samplerate,channels,bitdepth,"
        "type,filesize,avg_rating,num_downloads,geotag,created,url,previews,images")
# Freesound's analysis (Essentia, AudioCommons), asked for by name in `fields`: none come by default.
# The same as bachmcp.server.freesound.js asks for, so both write the same store (search.db).
DESCRIPTORS = ("pitch,pitch_var,pitch_confidence,note_midi,note_confidence,loudness,dynamic_range,"
               "brightness,warmth,hardness,depth,roughness,sharpness,boominess,reverbness,inharmonicity,"
               "spectral_centroid,spectral_flatness,log_attack_time,decay_strength,onset_count,bpm,"
               "tonality,single_event,loopable")
SPACE = "laion_clap"   # Freesound's similarity space: LAION CLAP 630k-audioset-fusion (laion-clap-freesound)
FIELDS = INFO + "," + DESCRIPTORS + ",sim_" + SPACE
LICENSES = {"cc0": "Creative Commons 0", "by": "Attribution", "nc": "Attribution NonCommercial",
            "sampling+": "Sampling+"}
CACHE_MB = 500         # the previews' cache, as the Max script keeps it


class FreesoundError(RuntimeError):
    pass


class Freesound:
    def __init__(self, audio: AudioConfig):
        self.key = audio.freesound_api_key.strip()
        self.client_id = audio.freesound_client_id.strip()
        self.redirect_uri = audio.freesound_redirect_uri.strip() or DEFAULT_REDIRECT
        self.verifier = self.state = ""
        if not self.key:
            raise ConfigError("Freesound needs [audio] freesound_api_key in bachmcp.local.toml "
                              "(https://freesound.org/apiv2/apply)")

    # --- requests -------------------------------------------------------------------------
    def _request(self, url: str, data: dict | None = None, bearer: str = "") -> bytes:
        headers = {"User-Agent": "bach-mcp"}
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            raise FreesoundError(f"Freesound {e.code}: {detail}") from None

    def _get(self, path: str, **params: Any) -> Any:
        params["token"] = self.key
        raw = params.pop("similar_to", None)   # a vector as it is: encoded, it no longer fits in a URL
        url = f"{API}{path}?{urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, '')})}"
        if raw not in (None, ""):
            url += f"&similar_to={raw}"
        return json.loads(self._request(url))

    # --- OAuth2 ---------------------------------------------------------------------------
    def authorize_url(self) -> str:
        """The page where the user grants access. Uses PKCE (S256) and a random state, as Freesound
        requires for credentials registered from November 2026; both are kept for login()."""
        import base64, hashlib, secrets
        if not self.client_id:
            raise ConfigError("the Freesound login needs [audio] freesound_client_id in bachmcp.local.toml "
                              "(the \"Client id\" next to your key at https://freesound.org/apiv2/apply)")
        self.verifier = secrets.token_urlsafe(64)
        self.state = secrets.token_urlsafe(16)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).rstrip(b"=").decode()
        return f"{API}/oauth2/authorize/?" + urllib.parse.urlencode(
            {"client_id": self.client_id, "response_type": "code", "redirect_uri": self.redirect_uri,
             "code_challenge": challenge, "code_challenge_method": "S256", "state": self.state})

    def _token_request(self, **data: str) -> dict:
        data.update(client_id=self.client_id, client_secret=self.key)
        token = json.loads(self._request(f"{API}/oauth2/access_token/", data))
        token["expires_at"] = time.time() + float(token.get("expires_in", 86400)) - 60
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            json.dump(token, f, indent=2)
        try:
            os.chmod(TOKEN_FILE, 0o600)
        except OSError:
            pass
        return token

    def login(self, code: str) -> dict:
        """Exchange the code of the authorization page (from authorize_url() of this same object)
        for tokens. The code lasts 10 minutes and works once. Pasting the whole redirect URL works too:
        its code and state are read from it, and a state that differs stops the login."""
        if not self.verifier:
            raise FreesoundError("call authorize_url() first")
        code = code.strip()
        if code.startswith("http"):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(code).query)
            if q.get("error"):
                raise FreesoundError(f"Freesound answered {q['error'][0]}: access was not granted")
            if q.get("state", [self.state])[0] != self.state:
                raise FreesoundError("the state of that URL is not this login's: run the login again")
            code = q.get("code", [""])[0]
        return self._token_request(grant_type="authorization_code", code=code,
                                   code_verifier=self.verifier, redirect_uri=self.redirect_uri)

    def access_token(self) -> str:
        try:
            with open(TOKEN_FILE, encoding="utf-8") as f:
                token = json.load(f)
        except (OSError, ValueError):
            raise FreesoundError("not logged in to Freesound: run `python py/main.py freesound-login`") from None
        if time.time() >= token.get("expires_at", 0):
            try:
                token = self._token_request(grant_type="refresh_token", refresh_token=token["refresh_token"])
            except (FreesoundError, KeyError):
                raise FreesoundError("the Freesound login expired: run `python py/main.py freesound-login` again") from None
        return token["access_token"]

    def me(self) -> dict:
        return json.loads(self._request(f"{API}/me/", bearer=self.access_token()))

    # --- study ----------------------------------------------------------------------------
    def search(self, query: str = "", filter: str = "", sort: str = "score",
               page_size: int = 15, page: int = 1) -> dict:
        """Text search. filter uses Freesound's syntax, also on descriptors: 'duration:[1 TO 10] tag:metal
        pitch:[435 TO 445]'. sort: score, duration_desc, downloads_desc ... or target values of
        descriptors, 'pitch:220,pitch_var:0' (nearest first).
        Answers {count, results: [sound]} with tags, description, license and analysis."""
        data = self._get("/search/", query=query, filter=filter, sort=sort, fields=FIELDS,
                         page_size=max(1, min(int(page_size), 150)), page=page)
        return {"count": data.get("count", 0), "results": [_sound(s) for s in data.get("results", [])]}

    def sound(self, sound_id: int) -> dict:
        return _sound(self._get(f"/sounds/{int(sound_id)}/", fields=FIELDS))

    def similar(self, sound_id: int, page_size: int = 15, space: str = "laion_clap") -> list[dict]:
        """Sounds like this one: space laion_clap (CLAP) or freesound_classic (descriptors)."""
        data = self._get(f"/sounds/{int(sound_id)}/similar/", fields=FIELDS, page_size=page_size,
                         similarity_space=space)
        return [_sound(s) for s in data.get("results", [])]

    def preview(self, sound_id: int, folder: str) -> str:
        """The HQ mp3 preview into folder (only the key needed): the file's path."""
        url = self.sound(sound_id)["preview"]
        path = os.path.join(folder, f"freesound-{int(sound_id)}-preview.mp3")
        return _save(self._request(url), path)

    # --- download -------------------------------------------------------------------------
    def download(self, sound_id: int, folder: str) -> dict:
        """The original file into folder (needs the login): the sound's information plus 'path'.
        A file already there is not downloaded again. Named <id>-<name>.<ext>, as
        bachmcp.server.freesound.js names them."""
        info = self.sound(sound_id)
        name = _safe(f"{info['id']}-{info['name']}")
        if not os.path.splitext(name)[1] and info.get("type"):
            name += "." + info["type"]
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            data = self._request(f"{API}/sounds/{info['id']}/download/", bearer=self.access_token())
            _save(data, path)
        info["path"] = path
        return info


def _sound(s: dict) -> dict:
    """One sound, flattened: what the model reads to choose before downloading."""
    previews, images = s.get("previews") or {}, s.get("images") or {}
    out = {k: s.get(k) for k in ("id", "name", "tags", "description", "license", "username", "duration",
                                 "samplerate", "channels", "bitdepth", "type", "filesize", "avg_rating",
                                 "num_downloads", "geotag", "created", "url")}
    out["preview"] = previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3")
    out["spectrogram_png"] = images.get("spectral_l") or images.get("spectral_m")
    out["waveform_png"] = images.get("waveform_l") or images.get("waveform_m")
    a = {k: s[k] for k in DESCRIPTORS.split(",") if s.get(k) is not None}
    if isinstance(a.get("pitch"), (int, float)) and a["pitch"] > 0:   # Hz, and in bach's units
        a["pitch_mc"] = round(6900 + 1200 * math.log2(a["pitch"] / 440.0))
    if isinstance(a.get("note_midi"), (int, float)):   # Freesound's note names count A4 = 440: give midicents only
        a["note_mc"] = int(a.pop("note_midi")) * 100
    out["analysis"] = a
    return out


def _safe(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_. " else "_" for c in name).strip()[:100]


def original_for(preview: str, playground: str, audio) -> str:
    """The original of a preview of <playground>/freesound/previews/<id>.mp3: in <playground>/freesound/
    (downloaded once; needs the login), recorded in the Max script's store (search.db) when it is there."""
    import sqlite3
    sound_id = int(os.path.splitext(os.path.basename(preview))[0])
    folder = os.path.join(playground, "freesound")
    store = os.path.join(folder, "search.db")
    if os.path.isfile(store):
        db = sqlite3.connect(store)
        try:
            row = db.execute("SELECT original_path FROM sounds WHERE id = ?", (sound_id,)).fetchone()
            if row and row[0] and os.path.isfile(row[0]):
                return row[0]
        except sqlite3.Error:
            pass
        finally:
            db.close()
    path = Freesound(audio).download(sound_id, folder)["path"]
    if os.path.isfile(store):
        db = sqlite3.connect(store, timeout=10)
        try:
            db.execute("UPDATE sounds SET original_path = ? WHERE id = ?", (path, sound_id))
            db.commit()
        except sqlite3.Error:
            pass
        finally:
            db.close()
    return path


def is_preview(path: str, playground: str) -> bool:
    folder = os.path.abspath(os.path.join(playground, "freesound", "previews"))
    return os.path.dirname(os.path.abspath(path)) == folder and os.path.splitext(path)[0].rsplit("/", 1)[-1].isdigit()


def _save(data: bytes, path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


# ── The store and the cache, shared with bachmcp.server.freesound.js ──────────────── #
#
#   <playground>/freesound/search.db         what was found (the same table the Max script writes)
#   <playground>/freesound/previews/<id>.mp3  the previews, a cache of CACHE_MB, least used out first
#   <playground>/databases/freesound.db      the previews analysed (database_core: the shipped core)

_SCHEMA = """
    CREATE TABLE IF NOT EXISTS sounds(
        id INTEGER PRIMARY KEY, name TEXT, tags TEXT, description TEXT, license TEXT, username TEXT,
        duration REAL, samplerate REAL, channels INTEGER, type TEXT, filesize INTEGER, url TEXT,
        preview_url TEXT, analysis TEXT, clap BLOB, query TEXT, found TEXT,
        preview_path TEXT, used TEXT, original_path TEXT);
    CREATE TABLE IF NOT EXISTS requests(at REAL, kind TEXT);
"""


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def license_name(url: str) -> str:
    """Freesound's license URL as its name (as the Max script stores it)."""
    u = str(url or "")
    if "publicdomain/zero" in u:
        return "Creative Commons 0"
    if "by-nc" in u:
        return "Attribution NonCommercial"
    if "sampling+" in u:
        return "Sampling+"
    if "licenses/by/" in u:
        return "Attribution"
    return u


def license_filter(licenses) -> str:
    names = [LICENSES.get(str(l).lower(), str(l)) for l in licenses]
    if not names or "all" in [str(l).lower() for l in licenses]:
        return ""
    return "license:(" + " OR ".join(f'"{n}"' for n in names) + ")"


def reverb_filter(value: str, filter: str = "") -> str:
    """reverbness:false unless the search says otherwise (any: none; the filter's own wins)."""
    v = str(value).lower()
    if "reverbness:" in filter or v in ("any", ""):
        return ""
    return "reverbness:" + ("true" if v in ("true", "1") else "false")


class Store:
    """<playground>/freesound/search.db and the previews' folder."""

    def __init__(self, playground: str):
        import sqlite3
        self.playground = os.path.abspath(playground)
        self.base = os.path.join(self.playground, "freesound")
        self.previews = os.path.join(self.base, "previews")
        self.analysis = os.path.join(self.playground, "databases", "freesound.db")
        os.makedirs(self.previews, exist_ok=True)
        self.db = sqlite3.connect(os.path.join(self.base, "search.db"), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(_SCHEMA)

    def close(self) -> None:
        self.db.close()

    def remember(self, s: dict, query: str = "") -> None:
        import numpy as np
        vector = s.get("sim_" + SPACE)
        clap = np.asarray(vector, dtype="<f4").tobytes() if isinstance(vector, list) and vector else None
        analysis = {k: s[k] for k in DESCRIPTORS.split(",") if s.get(k) is not None}
        if isinstance(analysis.get("pitch"), (int, float)) and analysis["pitch"] > 0:
            analysis["pitch_mc"] = round(6900 + 1200 * math.log2(analysis["pitch"] / 440.0))
        if isinstance(analysis.get("note_midi"), (int, float)):
            analysis["note_mc"] = int(round(analysis.pop("note_midi"))) * 100
        previews = s.get("previews") or {}
        self.db.execute("""
            INSERT INTO sounds(id, name, tags, description, license, username, duration, samplerate, channels,
                               type, filesize, url, preview_url, analysis, clap, query, found)
            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET name = excluded.name, tags = excluded.tags,
                description = excluded.description, license = excluded.license, analysis = excluded.analysis,
                preview_url = excluded.preview_url, clap = COALESCE(excluded.clap, sounds.clap)""",
            (int(s["id"]), s.get("name") or "", json.dumps(s.get("tags") or []), s.get("description") or "",
             license_name(s.get("license")), s.get("username") or "", s.get("duration"), s.get("samplerate"),
             s.get("channels"), s.get("type") or "", s.get("filesize"), s.get("url") or "",
             previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3") or "", json.dumps(analysis), clap,
             query, _now()))
        self.db.commit()

    def row(self, sound_id: int):
        return self.db.execute("SELECT * FROM sounds WHERE id = ?", (int(sound_id),)).fetchone()

    def vector(self, sound_id: int):
        import numpy as np
        r = self.row(sound_id)
        return np.frombuffer(r["clap"], dtype="<f4") if r is not None and r["clap"] else None

    @staticmethod
    def short(r, description: int = 200) -> dict:
        return {"id": r["id"], "name": r["name"], "tags": json.loads(r["tags"] or "[]"), "license": r["license"],
                "author": r["username"], "duration": r["duration"], "description": (r["description"] or "")[:description],
                "analysis": json.loads(r["analysis"] or "{}"), "previewed": bool(r["preview_path"])}


_clap = None


def text_vector(text: str):
    """Words in Freesound's space: laion-clap-freesound (models/catalog.toml), through listen.Clap (the same
    numbers as the C++ core's, in this process's onnxruntime), loaded once."""
    global _clap
    import numpy as np
    if _clap is None:
        from . import listen
        from ..config import load_config
        folder = load_config().audio.model_path("laion-clap-freesound")
        if not listen.available(folder):
            raise FreesoundError("Freesound's CLAP is not downloaded: python py/main.py download laion-clap-freesound "
                                 "(or the model download in Max)")
        _clap = listen.Clap(folder)
    return np.asarray(_clap.embed_text(text), dtype=np.float32)


STOP = {"a", "an", "the", "of", "with", "and", "or", "in", "on", "at", "to", "from", "by", "some", "any"}
SYNONYMS = {"speech": ["talk", "talking", "voice", "voices", "conversation", "speaking"], "voice": ["voices", "speech", "talking"],
            "music": ["song", "melody", "musical"], "car": ["traffic", "engine"], "cars": ["traffic", "engine"],
            "bird": ["birdsong", "birds"], "birds": ["bird", "birdsong"], "delay": ["echo"], "echo": ["delay"],
            "reverb": ["reverberation"], "dog": ["bark", "barking"], "singing": ["vocals", "singer", "choir"],
            "drums": ["drum", "drumkit"], "water": ["tap", "sink"], "thunder": ["thunderstorm"]}


def negative_words(negative) -> list:
    """The words of the negative prompt's terms that Freesound's tags and names are checked against, with
    their SYNONYMS ("a dog barking, music" -> dog, bark, barking, music, song, melody, musical)."""
    import re
    terms = [negative] if isinstance(negative, str) else list(negative or [])
    out = []
    for term in terms:
        for w in re.findall(r"[a-z0-9]+", str(term).lower()):
            for v in [w] + SYNONYMS.get(w, []):
                if v not in STOP and len(v) > 1 and v not in out:
                    out.append(v)
    return out


def negative_filter(words) -> str:
    """Freesound's filter leaving out sounds tagged with the words (and their plural): -tag:music -tag:musics.
    Measured 2026-11-28: halves the unwanted (speech 0.40 -> 0.20 of the results) at no cost to the match."""
    tags = []
    for w in words:
        tags += [w] + ([w + "s"] if not w.endswith("s") else [])
    return " ".join(f"-tag:{t}" for t in tags)


def _named(r, words) -> bool:
    """A sound named or tagged with one of the words (whole words)."""
    import re
    said = set(re.findall(r"[a-z0-9]+", (r["name"] or "").lower()))
    for t in json.loads(r["tags"] or "[]"):   # compound tags too: Music-Based-on-Final-Fantasy
        said |= {t.lower()} | set(re.findall(r"[a-z0-9]+", t.lower()))
    return any(w in said or w + "s" in said for w in words)


def find(fs: "Freesound", store: Store, query: str = "", text: str = "", filter: str = "", sort: str = "score",
         page_size: int = 15, licenses=("cc0", "by"), reverbness: str = "false", negative=()) -> dict:
    """Search Freesound and keep what it found in the store. text: a short description of ONE sound, as
    CLAP reads it ("a metal object struck, ringing"): searched by its embedding in Freesound's own space
    (laion-clap-freesound, through the shipped core), each result with `match`, its cosine to the words.
    query: words as Freesound's text search takes them. Both: the words, ranked by the text.
    negative: what the user does not want (terms): sounds tagged with its words are filtered out by
    Freesound, and of twice as many results those named or tagged with them are dropped (the answer's
    "negative" says how many)."""
    import numpy as np
    avoid = negative_words(negative)
    full = " ".join(x for x in (filter, license_filter(licenses), reverb_filter(reverbness, filter),
                                negative_filter(avoid)) if x)
    size = max(1, min(int(page_size), 150))
    asked = min(150, size * 2) if avoid else size
    target = None
    if text:
        target = text_vector(text)
    if target is not None and not query:   # by the embedding: ids first, then what the store lacks
        vector = "[" + ",".join(f"{v:.3f}" for v in target) + "]"   # 3 decimals: room for the filter (~4 kB URL)
        data = fs._get("/search/", similar_to=vector, similarity_space=SPACE, filter=full, fields="id", page_size=asked)
        ids = [int(s["id"]) for s in data.get("results", [])]
        missing = [i for i in ids if store.row(i) is None]
        if missing:
            more = fs._get("/search/", filter="id:(" + " OR ".join(map(str, missing)) + ")", fields=FIELDS,
                           page_size=len(missing))
            for s in more.get("results", []):
                store.remember(s, text)
    else:
        data = fs._get("/search/", query=query, filter=full, sort=sort or "score", fields=FIELDS, page_size=asked)
        ids = []
        for s in data.get("results", []):
            store.remember(s, query)
            ids.append(int(s["id"]))
    results, dropped = [], 0
    for i in ids:
        r = store.row(i)
        if r is None:
            continue
        if avoid and _named(r, avoid):
            dropped += 1
            continue
        item = Store.short(r)
        v = store.vector(i)
        if target is not None and v is not None:
            item["match"] = round(float(v @ target / max(np.linalg.norm(v), 1e-12)), 3)
        results.append(item)
    if target is not None and query:   # words searched, the text ranks them
        results.sort(key=lambda item: -item.get("match", -1.0))
    found = {"count": data.get("count", 0), "results": results[:size]}
    if avoid:
        found["negative"] = {"words": avoid, "dropped": dropped,
                             "note": "tagged with them: filtered out by Freesound; named or tagged: dropped here"}
    return found


def preview(fs: "Freesound", store: Store, ids) -> list:
    """The previews into the cache (they cost no request of the day's), the new ones analysed into
    <playground>/databases/freesound.db, then the cache kept under CACHE_MB: [{id, path}]."""
    from . import database_core
    done, fresh = [], []
    for sound_id in [int(i) for i in ids]:
        r = store.row(sound_id)
        if r is None:
            store.remember(fs._get(f"/sounds/{sound_id}/", fields=FIELDS))
            r = store.row(sound_id)
        if not r["preview_url"]:
            raise FreesoundError(f"{sound_id} has no preview")
        path = os.path.join(store.previews, f"{sound_id}.mp3")
        if not os.path.exists(path):
            _save(fs._request(r["preview_url"]), path)
            fresh.append(path)
        store.db.execute("UPDATE sounds SET preview_path = ?, used = ? WHERE id = ?", (path, _now(), sound_id))
        done.append({"id": sound_id, "path": path})
    store.db.commit()
    if fresh:
        report = database_core.add(store.analysis, fresh, recursive=False)
        if report.get("failed_files"):
            bad = "; ".join(f"{os.path.basename(f['path'])}: {f['message']}" for f in report["failed_files"])
            raise FreesoundError(f"not analysed: {bad}")
    trim(store, keep=[d["id"] for d in done])
    return done


def trim(store: Store, keep=(), limit_mb: float = CACHE_MB) -> list:
    """The least used previews out until the cache is under limit_mb, and out of freesound.db."""
    from . import database_core
    rows = store.db.execute("SELECT id, preview_path FROM sounds WHERE preview_path != '' ORDER BY used").fetchall()
    files = [(r["id"], r["preview_path"], os.path.getsize(r["preview_path"])) for r in rows if os.path.isfile(r["preview_path"])]
    total = sum(size for _, _, size in files)
    gone = []
    for sound_id, path, size in files:
        if total <= limit_mb * 1e6:
            break
        if sound_id in keep:
            continue
        os.remove(path)
        store.db.execute("UPDATE sounds SET preview_path = '' WHERE id = ?", (sound_id,))
        total -= size
        gone.append(path)
    store.db.commit()
    if gone and os.path.isfile(store.analysis):
        database_core.remove(store.analysis, gone)
    return gone
