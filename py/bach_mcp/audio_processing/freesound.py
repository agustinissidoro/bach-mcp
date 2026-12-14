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
import re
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
PAGE = 150             # Freesound's largest page: a larger search is asked page by page (a request each)
MAX_RESULTS = 1000     # settings.MAX_FREESOUND_CANDIDATES: the most one search brings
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


def adopt_original(preview: str, original: str, playground: str) -> None:
    """The original takes the preview's place: the preview file is deleted and leaves freesound.db, the
    original is analysed into it, and search.db's preview_path is the original, so the sound is used from
    its original from then on (and is no longer a preview: nothing more to fetch to write it)."""
    from . import database_core
    sound_id = int(os.path.splitext(os.path.basename(preview))[0])
    store = Store(playground)
    try:
        if os.path.isfile(store.analysis):
            database_core.remove(store.analysis, [preview])
        store.db.execute("UPDATE sounds SET preview_path = ?, original_path = ? WHERE id = ?",
                         (os.path.abspath(original), os.path.abspath(original), sound_id))
        store.db.commit()
        if os.path.isfile(preview):
            os.remove(preview)
        database_core.add(store.analysis, [original], recursive=False)
    finally:
        store.close()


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
#   <playground>/freesound/previews/<id>.mp3  the previews, a cache of CACHE_MB, least used out first (never one
#                                             that freesound.db holds: trim)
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
        self.db.execute("PRAGMA journal_mode=DELETE")   # one file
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
        _clap = listen.shared("clap", folder)
    return np.asarray(_clap.embed_text(text), dtype=np.float32)


STOP = {"a", "an", "the", "of", "with", "and", "or", "in", "on", "at", "to", "from", "by", "some", "any"}
SYNONYMS = {"speech": ["talk", "talking", "voice", "voices", "conversation", "speaking"], "voice": ["voices", "speech", "talking"],
            "music": ["song", "melody", "musical"], "car": ["traffic", "engine"], "cars": ["traffic", "engine"],
            "bird": ["birdsong", "birds"], "birds": ["bird", "birdsong"], "delay": ["echo"], "echo": ["delay"],
            "reverb": ["reverberation"], "dog": ["bark", "barking"], "singing": ["vocals", "singer", "choir"],
            "drums": ["drum", "drumkit"], "water": ["tap", "sink"], "thunder": ["thunderstorm"]}


GENERIC = {"sound", "sounds", "noises", "recording", "recordings", "audio", "sample", "samples", "clip", "clips",
           "field", "type", "kind", "kinds", "like", "very", "too", "much", "many", "fx", "fxs", "effect", "effects"}
NEGATION = re.compile(r"^\s*(non|no|not|without|un|anti)\b[\s-]*", re.I)   # "non-pitched": a property, not a tag


def _forms(words) -> set:
    """The words with their singular and plural."""
    out = set()
    for w in words:
        out |= {w, w + "s"} | ({w[:-1]} if w.endswith("s") and len(w) > 3 else set())
    return out


def negative_words(negative, keep: str = "") -> list:
    """The words of the negative prompt's terms that Freesound's tags and names are checked against, with
    their SYNONYMS ("a dog barking, music" -> dog, bark, barking, music, song, melody, musical). Each term is
    one of the comma-separated ones. A negated term ("non-pitched", "no reverb") names a property the analysis
    measures, not a tag: never a word to drop by (2026-12-12: "non-pitched" dropped every sound tagged
    "pitched"). Generic words (sounds, recording ...) say nothing of what is unwanted. keep: the words searched
    (the role's text, the query): none of them, nor their forms, is a negative word, the synonyms included
    (2026-12-12: "music" -> "song" dropped all 17 results of "nightingale song", "person singing" every bird
    "singing")."""
    terms = [negative] if isinstance(negative, str) else list(negative or [])
    terms = [t for term in terms for t in re.split(r"[,;\n]+", str(term))]
    kept = _forms(re.findall(r"[a-z0-9]+", str(keep or "").lower()))
    out = []
    for term in terms:
        if NEGATION.match(term):
            continue
        for w in re.findall(r"[a-z0-9]+", term.lower()):
            if w in GENERIC:
                continue
            for v in [w] + SYNONYMS.get(w, []):
                if v not in STOP and len(v) > 1 and v not in out and v not in kept:
                    out.append(v)
    return out


def negative_filter(words) -> str:
    """Freesound's filter leaving out sounds tagged with the words (and their plural): -tag:music -tag:musics.
    Measured 2026-11-28: halves the unwanted (speech 0.40 -> 0.20 of the results) at no cost to the match."""
    tags = []
    for w in words:
        tags += [w] + ([w + "s"] if not w.endswith("s") else [])
    return " ".join(f"-tag:{t}" for t in tags)


URL_ROOM = 4000   # Freesound refuses a request line over 4094 bytes (2026-12-10: "Request Line is too large")
URL_OTHER = 160   # the rest of it: GET, path, token, similarity_space, fields, page_size, HTTP/1.1


def _fitted_filter(filter: str, licenses, reverbness: str, avoid, taken: int) -> str:
    """The search's filter, its negative tags as many as fit the request line beside `taken` bytes (the
    vector, the words): those left out are still dropped from the results by name and tag (_named)."""
    def made(n):
        return " ".join(x for x in (filter, license_filter(licenses), reverb_filter(reverbness, filter),
                                    negative_filter(avoid[:n])) if x)
    n = len(avoid)
    while n > 0 and taken + len(urllib.parse.quote_plus(made(n))) + URL_OTHER > URL_ROOM:
        n -= 1
    return made(n)


def _named(r, words) -> bool:
    """A sound named or tagged with one of the words (whole words). A compound tag says what it is by its first
    word (Music-Based-on-Final-Fantasy is music, bird-song a bird, not a song: 2026-12-12)."""
    said = set(re.findall(r"[a-z0-9]+", (r["name"] or "").lower()))
    for t in json.loads(r["tags"] or "[]"):
        parts = re.findall(r"[a-z0-9]+", t.lower())
        said |= {t.lower()} | set(parts[:1])
    return any(w in said or w + "s" in said for w in words)


def _pages(fs: "Freesound", asked: int, **params):
    """A search of `asked` results, page by page (PAGE each, one request a page) until it has them or Freesound
    has no more: (the first page's answer, [results])."""
    size = min(PAGE, asked)
    first, got, page = None, [], 1
    while len(got) < asked:
        data = fs._get("/search/", page_size=size, **({"page": page} if page > 1 else {}), **params)
        first = data if first is None else first
        results = data.get("results", [])
        got += [r for r in results if r.get("id") not in {g.get("id") for g in got}]
        if len(results) < size or not data.get("next"):
            break
        page += 1
    return first or {}, got[:asked]


def find(fs: "Freesound", store: Store, query: str = "", text: str = "", filter: str = "", sort: str = "score",
         page_size: int = 15, licenses=("cc0", "by"), reverbness: str = "false", negative=(),
         vector=None) -> dict:
    """Search Freesound and keep what it found in the store. text: a short description of ONE sound, as
    CLAP reads it ("a metal object struck, ringing"): searched by its embedding in Freesound's own space
    (laion-clap-freesound, through the shipped core), each result with `match`, its cosine to the words.
    query: words as Freesound's text search takes them. Both: the words, ranked by the text.
    negative: what the user does not want (terms): sounds tagged with its words are filtered out by
    Freesound, and of twice as many results those named or tagged with them are dropped (the answer's
    "negative" says how many). vector: the words' embedding already made (Freesound's space), not made
    again here."""
    import numpy as np
    avoid = negative_words(negative, keep=f"{query or ''} {text or ''}")
    size = max(1, min(int(page_size), MAX_RESULTS))
    asked = min(MAX_RESULTS, size * 2) if avoid else size
    target = None
    if vector is not None:
        target = np.asarray(vector, dtype=np.float32)
    elif text:
        target = text_vector(text)
    by_vector = target is not None and not query
    vector = "[" + ",".join(f"{v:.3f}" for v in target) + "]" if by_vector else ""   # 3 decimals: room for the filter
    full = _fitted_filter(filter, licenses, reverbness, avoid, len(vector) + len(query or ""))
    if by_vector:   # by the embedding: ids first, then what the store lacks
        data, got = _pages(fs, asked, similar_to=vector, similarity_space=SPACE, filter=full, fields="id")
        ids = [int(s["id"]) for s in got]
        missing = [i for i in ids if store.row(i) is None]
        for at in range(0, len(missing), 100):   # by the hundred: the filter stays a short URL
            chunk = missing[at:at + 100]
            more = fs._get("/search/", filter="id:(" + " OR ".join(map(str, chunk)) + ")", fields=FIELDS,
                           page_size=len(chunk))
            for s in more.get("results", []):
                store.remember(s, text)
    else:
        data, got = _pages(fs, asked, query=query, filter=full, sort=sort or "score", fields=FIELDS)
        ids = []
        for s in got:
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


DOWNLOADS = 8   # previews fetched at once (they cost no request of the day's)


def preview(fs: "Freesound", store: Store, ids) -> list:
    """The previews into the cache (they cost no request of the day's), the new ones analysed into
    <playground>/databases/freesound.db, then the cache kept under CACHE_MB: [{id, path}]."""
    from concurrent.futures import ThreadPoolExecutor
    from . import database_core
    done, wanted = [], []
    for sound_id in dict.fromkeys(int(i) for i in ids):   # once each, in order
        r = store.row(sound_id)
        if r is None:
            store.remember(fs._get(f"/sounds/{sound_id}/", fields=FIELDS))
            r = store.row(sound_id)
        if not r["preview_url"]:
            raise FreesoundError(f"{sound_id} has no preview")
        path = os.path.join(store.previews, f"{sound_id}.mp3")
        if not os.path.exists(path) and r["preview_path"] and os.path.isfile(r["preview_path"]):
            path = r["preview_path"]   # its original took the preview's place (adopt_original)
        if not os.path.exists(path):
            wanted.append((r["preview_url"], path))
        done.append({"id": sound_id, "path": path})
    # the downloads at once (only HTTP and the file in the threads; the store stays in this one): a
    # preview took ~1 s alone, ten of them one after another were most of a role's search
    def fetch(w):
        try:
            _save(fs._request(w[0]), w[1])
            return None
        except Exception as exc:  # noqa: BLE001 - said below, after the others
            return exc
    with ThreadPoolExecutor(max_workers=min(DOWNLOADS, len(wanted)) or 1) as pool:
        failed = [e for e in pool.map(fetch, wanted) if e is not None]
    fresh = [path for _, path in wanted]
    if failed:   # none kept: a preview on disk counts as analysed, so the next call fetches them all again
        for path in fresh:
            if os.path.exists(path):
                os.remove(path)
        raise failed[0]
    for d in done:
        store.db.execute("UPDATE sounds SET preview_path = ?, used = ? WHERE id = ?", (d["path"], _now(), d["id"]))
    store.db.commit()
    if fresh:
        report = database_core.add(store.analysis, fresh, recursive=False)
        if report.get("failed_files"):
            bad = "; ".join(f"{os.path.basename(f['path'])}: {f['message']}" for f in report["failed_files"])
            raise FreesoundError(f"not analysed: {bad}")
    trim(store, keep=[d["id"] for d in done])
    return done


# ── Every material role, searched on Freesound before a run ───────────── #
#
# With Freesound among an instance's sources (freesound 1), each material role that may draw from it (no
# "from", or "freesound" in it) has its own search made on Freesound with its words, and what it finds
# previewed and analysed into freesound.db, before the recipe runs: the role then draws from the user's
# databases and from Freesound together (audio_corpus.find_all gives Freesound its share). Once per search:
# <playground>/freesound/roles.json remembers each one (its words, bounds, negative and size) and the ids it
# brought; the same search again only fetches back previews the cache let go (free of the day's requests).

ROLES_FILE = "roles.json"
LONGEST_S = 60.0   # a role cut from inside its files (attack, event ...): no file longer than this


def role_filter(role: dict) -> str:
    """Freesound's duration filter for a role: its own duration bounds when it takes whole files (level
    file or section, or none), else only files up to LONGEST_S (its units are cut from inside them)."""
    where = role.get("where") if isinstance(role.get("where"), dict) else {}
    bounds = where.get("duration_ms")
    level = str(role.get("level") or "file")
    if level in ("file", "section"):
        if isinstance(bounds, (list, tuple)) and len(bounds) == 2:
            low = 0.0 if bounds[0] is None else max(0.0, float(bounds[0]) / 1000.0)
            high = "*" if bounds[1] is None else f"{float(bounds[1]) / 1000.0:g}"
            return f"duration:[{low:g} TO {high}]"
        return ""
    return f"duration:[0 TO {LONGEST_S:g}]"


def role_wants(role: dict, candidates: int) -> int:
    """How many Freesound candidates a role wants: the run's freesound_candidates, or more for a role whose
    "sources" count asks at least more than that (his call 2026-12-11: a hard count may pass the budget)."""
    from .recipe_spec import library_module
    c = library_module("audio_sources").contract(role)
    if c is None or c.get("min") is None:
        return int(candidates)
    return max(int(candidates), int(-(-c["min"] * 3 // 2)))   # the count and half again: gates leave some out


def searches_freesound(role: dict) -> bool:
    """A role whose words can be searched on Freesound and that may draw from it."""
    if not isinstance(role, dict) or not str(role.get("text") or "").strip():
        return False
    if role.get("units"):   # its units chosen already (from a look): nothing to search
        return False
    origin = role.get("from")
    if not origin:
        return True
    names = [origin] if isinstance(origin, str) else list(origin)
    return any(str(n).lower().removesuffix(".db") == "freesound" for n in names)


def _roles_file(store: Store) -> str:
    return os.path.join(store.base, ROLES_FILE)


def _read_roles(store: Store) -> dict:
    try:
        with open(_roles_file(store), encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_roles(store: Store, found: dict) -> None:
    path = _roles_file(store)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)
    os.replace(path + ".tmp", path)


LOCAL_MATCH = 0.52   # a sound of freesound.db this close to a role's words (cosine, Freesound's CLAP space) counts as found
# measured 2026-12-06 on 30 role searches: the search's own finds had medians 0.46-0.61 (Freesound's top 3 ~0.06
# closer than what freesound.db held): a sound at 0.52 or more is as good as most searches bring


# ── A role's qualities before the download: Freesound's own descriptors, calibrated against ours ── #
# A role's "where" and "rank" name our descriptors (the core's analysis in freesound.db). Before a preview is
# fetched only Freesound's analysis is known; where one of Freesound's descriptors follows one of ours on the
# sounds analysed both ways (rank correlation PROXY_RHO or more), it stands in for it: a search brings
# PROXY_OVERFETCH times what it needs and keeps those whose proxies pass (bounds) and come first (rank).
# Measured 2026-12-09 on 614 sounds: pitched ~ pitch_confidence 0.63 (>= 0.5 kept 98% of the pitched, half of
# all), centroid_mean ~ spectral_centroid 0.78, log_attack ~ log_attack_time 0.79, lufs ~ loudness 0.97,
# onset_count 0.60, roughness_mean ~ roughness 0.54; pitch ~ pitch 0.46 and pitch_std ~ pitch_var -0.09 too weak.
PROXIES = {"pitched": "pitch_confidence", "periodicity_mean": "pitch_confidence", "centroid_mean": "spectral_centroid",
           "rolloff_mean": "spectral_centroid", "log_attack": "log_attack_time", "attack_ms": "log_attack_time",
           "lufs": "loudness", "onset_count": "onset_count", "roughness_mean": "roughness", "pitch": "pitch_mc"}
PROXY_RHO = 0.5        # a proxy stands in only when it follows our descriptor at least this well (|Spearman|)
PROXY_PAIRS = 40       # ... measured on at least so many sounds analysed both ways
PROXY_KEEP = 0.95      # a bound's proxy keeps this share of the paired sounds that pass our bound
PROXY_PASS = 15        # ... found among at least so many of them (fewer: no proxy for that bound)
PROXY_OVERFETCH = 3    # a role with proxies asks Freesound for so many times what it needs (one request either way)
_calibration: dict = {}


def calibration(store: "Store") -> dict:
    """{our descriptor: {"key": Freesound's, "rho": Spearman, "pairs": [(ours, theirs), ...]}} for the proxies
    that hold (PROXY_RHO, PROXY_PAIRS), measured on the sounds of freesound.db (our analysis, file level) whose
    Freesound analysis search.db keeps. Kept until freesound.db grows."""
    import sqlite3
    import numpy as np
    if not os.path.isfile(store.analysis):
        return {}
    try:
        db = sqlite3.connect(f"file:{store.analysis}?mode=ro", uri=True, timeout=10)
        try:
            cols = {r[1] for r in db.execute("PRAGMA table_info(units)")}
            ours = [k for k in PROXIES if k in cols]
            if not ours:
                return {}
            count = db.execute("SELECT COUNT(*) FROM files").fetchone()[0]
            mark = (store.analysis, count)
            if _calibration.get("mark") == mark:
                return _calibration["found"]
            rows = db.execute("SELECT f.path, " + ", ".join("u." + k for k in ours) +
                              " FROM units u JOIN files f ON f.id = u.file WHERE u.level = 'file'").fetchall()
        finally:
            db.close()
    except sqlite3.Error:
        return {}
    theirs: dict = {}
    for i, a, path in store.db.execute("SELECT id, analysis, preview_path FROM sounds WHERE preview_path != ''"):
        try:
            theirs[os.path.basename(path)] = json.loads(a or "{}")
        except ValueError:
            continue
    from scipy.stats import spearmanr
    found: dict = {}
    for j, k in enumerate(ours):
        fk = PROXIES[k]
        pairs = []
        for r in rows:
            t = theirs.get(os.path.basename(r[0])) or {}
            v, w = r[1 + j], t.get(fk)
            if isinstance(v, (int, float)) and isinstance(w, (int, float)) and not isinstance(w, bool):
                pairs.append((float(v), float(w)))
        if len(pairs) < PROXY_PAIRS:
            continue
        m = np.asarray(pairs)
        rho = float(spearmanr(m[:, 0], m[:, 1])[0])
        if np.isfinite(rho) and abs(rho) >= PROXY_RHO:
            found[k] = {"key": fk, "rho": round(rho, 3), "pairs": m}
    _calibration.update(mark=mark, found=found)
    return found


def _bound(where_value):
    """(low, high) of a where condition ([min, max] or {"min", "max"}; None: open), None when not a range."""
    if isinstance(where_value, dict):
        low, high = where_value.get("min"), where_value.get("max")
    elif isinstance(where_value, (list, tuple)) and len(where_value) == 2 and \
            all(v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)) for v in where_value):
        low, high = where_value
    else:
        return None
    return (None if low is None else float(low), None if high is None else float(high))


def _whole_files(role: dict) -> bool:
    """Whether the role takes whole files (its level "file"): only then do Freesound's descriptors, which are a
    whole file's, stand in for its qualities. A slice's (an attack, an event) are not its file's: a spoken
    sentence has a low pitch confidence and pitched vowels (2026-12-10: every speech file left out)."""
    level = role.get("level")
    levels = [level] if isinstance(level, str) else list(level) if isinstance(level, (list, tuple)) else []
    return bool(levels) and all(l == "file" for l in levels)


def proxy_bounds(role: dict, cal: dict) -> list:
    """[(Freesound key, low, high)] standing in for the role's where bounds on our descriptors: on the paired
    sounds that pass our bound, the span that keeps PROXY_KEEP of them (one side when our bound has one)."""
    import numpy as np
    out = []
    if not _whole_files(role):
        return out
    for k, said in ((role.get("where") or {}) if isinstance(role.get("where"), dict) else {}).items():
        c, b = cal.get(k), _bound(said)
        if c is None or b is None:
            continue
        m = c["pairs"]
        if b[0] is not None and b[0] <= float(m[:, 0].min()):   # a bound at the edge of what is found: open
            b = (None, b[1])
        if b[1] is not None and b[1] >= float(m[:, 0].max()):
            b = (b[0], None)
        if b == (None, None):
            continue
        ok = np.ones(len(m), dtype=bool)
        if b[0] is not None:
            ok &= m[:, 0] >= b[0]
        if b[1] is not None:
            ok &= m[:, 0] <= b[1]
        if ok.sum() < PROXY_PASS:
            continue
        w = m[ok, 1]
        up = c["rho"] > 0   # our low bound is their low bound when they rise together
        lows, highs = (b[0] is not None, b[1] is not None) if up else (b[1] is not None, b[0] is not None)
        tail = 1.0 - PROXY_KEEP if not (lows and highs) else (1.0 - PROXY_KEEP) / 2.0
        low = float(np.quantile(w, tail)) if lows else None
        high = float(np.quantile(w, 1.0 - tail)) if highs else None
        out.append((c["key"], low, high))
    return out


def proxy_rank(role: dict, cal: dict) -> dict:
    """The role's rank in Freesound's descriptors ({key: weight}, the sign turned where they fall as ours rise;
    "match": the search's own order); {} when no rank key has a proxy. A "near" is left to after the analysis."""
    rank = role.get("rank") if isinstance(role.get("rank"), dict) else {}
    if not _whole_files(role):
        return {}
    out: dict = {}
    for k, w in rank.items():
        if k == "match" and isinstance(w, (int, float)):
            out["match"] = float(w)
        elif k in cal and isinstance(w, (int, float)) and not isinstance(w, bool):
            fk = cal[k]["key"]
            out[fk] = out.get(fk, 0.0) + float(w) * (1.0 if cal[k]["rho"] > 0 else -1.0)
    return out if any(k != "match" for k in out) else {}


def prefer(store: "Store", ids: list, bounds: list, rank: dict) -> list:
    """The ids (best match first) whose Freesound descriptors pass the proxy bounds (a sound without the
    descriptor passes), ordered by the proxy rank ("match": their place in ids)."""
    sys_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
    import sys
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    import audio_corpus
    kept, analysis = [], {}
    for i in ids:
        r = store.row(i)
        a = json.loads(r["analysis"] or "{}") if r is not None else {}
        ok = True
        for key, low, high in bounds:
            v = a.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                ok &= (low is None or v >= low) and (high is None or v <= high)
        if ok:
            kept.append(i)
            analysis[i] = a
    if not rank or len(kept) < 2:
        return kept
    place = {i: -n for n, i in enumerate(kept)}

    def value(i, key):
        if key == "match":
            return place[i]
        v = analysis[i].get(key)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    scores = audio_corpus.rank_scores(kept, rank, value)
    return [kept[n] for n in sorted(range(len(kept)), key=lambda n: -scores[n])]


def local_qualities(store: "Store", ids: list, role: dict) -> list:
    """The ids of freesound.db sounds (already analysed by our core) whose analysis passes the role's where,
    ordered by its rank when it has one; ids not found there are kept, after."""
    where = role.get("where") if isinstance(role.get("where"), dict) else {}
    rank = role.get("rank") if isinstance(role.get("rank"), dict) else {}
    bounded = [k for k, v in where.items() if k != "duration_ms" and _bound(v) is not None]
    keys = list(dict.fromkeys(bounded + [k for k in rank if k != "match"]))
    if not ids or not keys or not os.path.isfile(store.analysis):
        return list(ids)
    import sqlite3
    try:
        db = sqlite3.connect(f"file:{store.analysis}?mode=ro", uri=True, timeout=10)
        try:
            cols = {r[1] for r in db.execute("PRAGMA table_info(units)")}
            keys = [k for k in dict.fromkeys(keys) if k in cols]
            if not keys:
                return list(ids)
            rows = db.execute("SELECT f.path, " + ", ".join("u." + k for k in keys) +
                              " FROM units u JOIN files f ON f.id = u.file WHERE u.level = 'file'").fetchall()
        finally:
            db.close()
    except sqlite3.Error:
        return list(ids)
    values = {}
    for r in rows:
        stem = os.path.splitext(os.path.basename(r[0]))[0]
        if stem.isdigit():
            values[int(stem)] = dict(zip(keys, r[1:]))
    known = [i for i in ids if i in values]
    unknown = [i for i in ids if i not in values]
    passed = []
    for i in known:
        ok = True
        for k in keys:
            b = _bound(where.get(k)) if k in where else None
            v = values[i].get(k)
            if b is not None:
                ok &= v is not None and (b[0] is None or v >= b[0]) and (b[1] is None or v <= b[1])
        if ok:
            passed.append(i)
    if rank and len(passed) > 1:
        sys_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
        import sys
        if sys_path not in sys.path:
            sys.path.insert(0, sys_path)
        import audio_corpus
        place = {i: -n for n, i in enumerate(passed)}
        scores = audio_corpus.rank_scores(passed, rank, lambda i, k: place[i] if k == "match" else values[i].get(k))
        passed = [passed[n] for n in sorted(range(len(passed)), key=lambda n: -scores[n])]
    return passed + unknown


def qualities_mark(role: dict) -> str:
    """What of the role's where and rank changes a search (roles.json: another rank or bound is searched again)."""
    where = role.get("where") if isinstance(role.get("where"), dict) else {}
    said = {k: v for k, v in where.items() if k != "duration_ms"}
    rank = role.get("rank") if isinstance(role.get("rank"), dict) else {}
    return json.dumps({"where": said, "rank": rank}, sort_keys=True) if (said or rank) else ""


def _search_key(text: str, flt: str, avoid: list, licenses) -> list:
    return [text, flt, avoid, sorted(licenses)]


def _known_search(known: dict, base: list, want: int = 0):
    """The search made before with these words, bounds, negative and licenses, made for at least `want`
    candidates (the run's freesound_candidates then, or, in roles.json written before that was kept, the
    sounds it found): its key, the largest of them, or None (a larger setting searches again)."""
    best, size = None, -1
    for key, record in known.items():
        try:
            if json.loads(key)[:4] != base:
                continue
        except (ValueError, TypeError):
            continue
        record = record if isinstance(record, dict) else {}
        made = int(record.get("asked") or len(record.get("ids") or []))
        if made > size:
            best, size = key, made
    return best if best is not None and size >= int(want) else None


def _duration_ok(flt: str, duration) -> bool:
    import re
    m = re.match(r"duration:\[([0-9.]+) TO ([0-9.]+|\*)\]", flt or "")
    if not m or duration is None:
        return True
    low, high = float(m.group(1)), (float("inf") if m.group(2) == "*" else float(m.group(2)))
    return low <= float(duration) <= high


def local_matches(store: Store, vector, flt: str = "", avoid=(), licenses=("cc0", "by"), keep: str = "") -> list:
    """The sounds of freesound.db (previewed and analysed) for a role, closest to its words first:
    [(cosine, id)], within its duration bounds and licenses, none named or tagged with the negative words,
    none marked reverberant (as Freesound's own search filters them)."""
    import numpy as np
    if vector is None:
        return []
    target = np.asarray(vector, dtype=np.float32)
    target = target / max(float(np.linalg.norm(target)), 1e-12)
    allowed = {LICENSES[k] for k in licenses if k in LICENSES}
    words = negative_words(list(avoid), keep=keep)
    out = []
    for r in store.db.execute("SELECT * FROM sounds WHERE clap IS NOT NULL AND preview_path IS NOT NULL "
                              "AND preview_path != ''"):
        if allowed and r["license"] not in allowed:
            continue
        if not _duration_ok(flt, r["duration"]) or (words and _named(r, words)):
            continue
        if json.loads(r["analysis"] or "{}").get("reverbness") is True or not os.path.exists(r["preview_path"]):
            continue
        v = np.frombuffer(r["clap"], dtype="<f4")
        out.append((float(v @ target / max(float(np.linalg.norm(v)), 1e-12)), int(r["id"])))
    out.sort(reverse=True)
    return out


def _shares(budget: int, needs: list) -> dict:
    """The run's Freesound budget (freesound_candidates) over the roles still missing sounds: needs
    [(role, missing)], each role given at most what it misses, the neediest (most missing) first, one at a
    time round the roles until the budget or the needs end: {role: sounds to bring}."""
    left = max(0, int(budget))
    missing = {name: max(0, int(m)) for name, m in needs if int(m) > 0}
    order = [name for name, _ in sorted(missing.items(), key=lambda item: -item[1])]
    out: dict = {}
    while left and any(out.get(n, 0) < missing[n] for n in order):
        for name in order:
            if left and out.get(name, 0) < missing[name]:
                out[name] = out.get(name, 0) + 1
                left -= 1
    return out


def ensure_roles(playground: str, roles: dict, candidates: int = 15, negative: str = "",
                 licenses=("cc0", "by"), say=None, fs: "Freesound" = None, embed=None) -> dict:
    """Every material role that may draw from Freesound (searches_freesound), before a run, saving the
    day's requests: each role wants `candidates` sounds, and those of freesound.db (found and previewed before)
    within LOCAL_MATCH of its words count first. A search made before (roles.json, same words, bounds,
    negative and licenses) is not made again (its previews only fetched back when the cache let them go: no
    request). What the roles still miss is brought from Freesound, `candidates` at most for the whole run
    (_shares, the neediest first), each searched by its words and bounds, its "not" and the user's negative
    prompt left out, its new finds previewed and
    analysed into <playground>/databases/freesound.db. say(text): one line per role, for Max. embed(text):
    the words' embedding in Freesound's space (default: the shipped core, in a child process, so the runner
    loads no model itself). {role: {"ids": [...], "new": bool, "local": n} or {"error": why}, plus
    "_requests": the API requests made}; a role that fails does not stop the others."""
    from ..config import load_config
    roles = {k: v for k, v in (roles or {}).items() if searches_freesound(v)}
    if not roles or not playground:
        return {}
    with _ensuring:
        store = Store(playground)
        requests = []
        try:
            known = _read_roles(store)
            out: dict = {}
            pending: dict = {}   # role -> (text, key, ids, new, gone): searched, previews not yet fetched
            plan: dict = {}      # role -> (text, flt, avoid, base, key or None)
            want = {name: role_wants(role, candidates) for name, role in roles.items()}   # a "sources" count: more
            over = sum(max(0, w - int(candidates)) for w in want.values())   # past the budget, for the counts asked
            for name, role in roles.items():
                text = str(role["text"]).strip()
                avoid = [t for t in (role.get("not"), negative) if t]
                flt = role_filter(role)
                mark = qualities_mark(role)
                base = _search_key(text, flt + (" | " + mark if mark else ""), avoid, licenses)
                plan[name] = (text, flt, avoid, base, _known_search(known, base, want[name]))
            texts = {name: p[0] for name, p in plan.items() if p[4] is None}
            vectors: dict = {}
            if texts and embed is None:   # every unsearched role's words in one go (one child process)
                try:
                    from . import database_core
                    vectors = dict(zip(texts, database_core.embed_texts(list(texts.values()))))
                except Exception:  # noqa: BLE001 - each role tries alone below, and says its own failure
                    vectors = {}

            def fail(name, exc):
                out[name] = {"error": str(exc)}
                if say is not None:
                    say(f"freesound: {name}: not searched ({exc}); the role draws from the databases only")

            def vector_of(name):
                if name not in vectors:
                    if embed is not None:
                        vectors[name] = embed(plan[name][0])
                    else:
                        from . import database_core
                        vectors[name] = database_core.embed(text=plan[name][0])
                return vectors[name]

            # 0. freesound.db first: what it already holds counts; only the rest of `candidates` is searched
            needs, local = [], {}
            for name, (text, flt, avoid, base, key) in plan.items():
                if key is not None:
                    continue
                try:
                    good = [i for c, i in local_matches(store, vector_of(name), flt, avoid, licenses, keep=text) if c >= LOCAL_MATCH]
                    good = local_qualities(store, good, roles[name])   # by our analysis: its where and rank
                except Exception as exc:  # noqa: BLE001
                    fail(name, exc)
                    continue
                local[name] = good[:want[name]]
                if len(good) >= want[name]:
                    out[name] = {"ids": local[name], "new": False, "local": len(good)}
                    if say is not None:
                        say(f"freesound: {name}: {len(good)} close sounds already in freesound.db, not searched")
                else:
                    needs.append((name, want[name] - len(good)))
            shares = _shares(int(candidates) + over, needs)
            if over and say is not None:
                say(f"freesound: up to {over} sounds past the run's {int(candidates)} candidates, for the roles' "
                    "\"sources\" counts")
            for name, missing in needs:
                if name not in shares:
                    out[name] = {"ids": local[name], "new": False, "local": len(local[name])}
                    if say is not None:
                        say(f"freesound: {name}: {len(local[name])} close sounds in freesound.db; not searched for "
                            f"the {missing} more (the run's {int(candidates)} Freesound candidates went to other roles)")

            # 1. the searches (the store is touched here, so one after another)
            for name, (text, flt, avoid, base, key) in plan.items():
                if key is None and name not in shares:
                    continue
                try:
                    ids = list((known.get(key) or {}).get("ids") or []) if key else []
                    new = key is None
                    gone = [i for i in ids if not _has_preview(store, i)]
                    if (new or gone) and fs is None:
                        fs = Freesound(load_config().audio)
                    if fs is not None and not hasattr(fs, "_counted"):
                        _count_requests(fs, requests)
                    if new:   # asked for as many more as it holds, so that its own ones can be skipped (one request either way)
                        have = set(local.get(name) or [])
                        cal = calibration(store)
                        bounds, prank = proxy_bounds(roles[name], cal), proxy_rank(roles[name], cal)
                        asked = shares[name] + len(have)
                        found = find(fs, store, text=text, filter=flt,
                                     page_size=min(MAX_RESULTS, asked * PROXY_OVERFETCH) if (bounds or prank) else asked,
                                     licenses=licenses, negative=avoid, vector=vector_of(name))
                        fresh = [int(r["id"]) for r in found["results"] if int(r["id"]) not in have]
                        if bounds or prank:   # Freesound's own descriptors standing in for the role's qualities
                            kept = prefer(store, fresh, bounds, prank)
                            if say is not None:
                                said = ", ".join(f"{k} {'' if lo is None else f'>= {lo:.3g}'}"
                                                 f"{' ' if lo is not None and hi is not None else ''}"
                                                 f"{'' if hi is None else f'<= {hi:.3g}'}" for k, lo, hi in bounds)
                                say(f"freesound: {name}: {len(kept)} of {len(fresh)} found pass the role's qualities "
                                    f"by Freesound's analysis" + (f" ({said})" if said else "")
                                    + (", ranked by " + ", ".join(k for k in prank if k != "match") if prank else ""))
                            fresh = kept
                        fresh = fresh[:shares[name]]
                        ids = list(local.get(name) or []) + fresh
                        gone = [i for i in fresh if not _has_preview(store, i)]
                        key = json.dumps(base + [shares[name]])
                    pending[name] = (text, key, ids, new, gone)
                except Exception as exc:  # noqa: BLE001 - no key, no network, a refused search: the others go on
                    fail(name, exc)

            # 2. every role's previews at once: downloaded together, analysed in one pass of the core;
            # if that fails, each role alone, so that one bad preview does not cost the others
            everything = [i for (_, _, _, _, gone) in pending.values() for i in gone]
            alone = False
            if everything:
                try:
                    preview(fs, store, everything)
                except Exception:  # noqa: BLE001 - tried again role by role below
                    alone = True
            for name, (text, key, ids, new, gone) in pending.items():
                try:
                    if gone and alone:
                        preview(fs, store, gone)
                    if new or gone:
                        known[key] = {"role": name, "ids": ids, "asked": want[name], "at": _now()}
                        _write_roles(store, known)
                    out[name] = {"ids": ids, "new": new}
                    if say is not None and (new or gone):
                        say(f"freesound: {name}: {len(ids)} sounds for \"{text}\""
                            + (f", {len(gone)} previewed and analysed" if gone else ""))
                except Exception as exc:  # noqa: BLE001
                    fail(name, exc)
            if requests:
                store.db.executemany("INSERT INTO requests(at, kind) VALUES(?, ?)", requests)
                store.db.commit()
                if say is not None:
                    day = store.db.execute("SELECT COUNT(*) FROM requests WHERE at > ?",
                                           (time.time() - 86400,)).fetchone()[0]
                    say(f"freesound: {len(requests)} API requests for this run, {day} in the last 24 h (2000 a day)")
            out["_requests"] = len(requests)
            return out
        finally:
            store.close()


def _count_requests(fs, into: list) -> None:
    """Each API request of fs (its _get: searches and sound information; previews are not requests of the
    day's) appended to `into` as (time, kind)."""
    plain = fs._get

    def counted(path, **params):
        into.append((time.time(), "search" if path.startswith("/search") else "sound"))
        return plain(path, **params)
    fs._get = counted
    fs._counted = True


def _has_preview(store: Store, sound_id: int) -> bool:
    r = store.row(sound_id)
    return bool(r is not None and r["preview_path"] and os.path.isfile(r["preview_path"]))


import threading as _threading  # noqa: E402
_ensuring = _threading.Lock()   # one role search at a time (two instances: one roles.json, one cache)


def restore_previews(playground: str, ids, fs: "Freesound" = None) -> dict:
    """The previews of these Freesound sounds on disk and in freesound.db again (a recipe chose them; the
    cache let them go): {id: path}. Those still there cost nothing; the others are fetched (no request of the
    day's when search.db knows them) and analysed. Raises FreesoundError (or the request's error) when one
    cannot be brought back."""
    from ..config import load_config
    ids = list(dict.fromkeys(int(i) for i in ids))
    if not ids:
        return {}
    with _ensuring:
        store = Store(playground)
        try:
            if fs is None and any(not _has_preview(store, i) for i in ids):
                fs = Freesound(load_config().audio)
            if fs is None:
                return {i: store.row(i)["preview_path"] for i in ids}
            return {d["id"]: d["path"] for d in preview(fs, store, ids)}
        finally:
            store.close()


def trim(store: Store, keep=(), limit_mb: float = CACHE_MB) -> list:
    """The least used previews out until the cache is under limit_mb, except those freesound.db holds: an
    analysed preview is a sound of the database, which recipes name by its unit (their roles' "units") and
    which a run may draw; it never goes for the cache's size (his rule 2026-12-14: before, it went with its
    units, and a recipe that chose them no longer reloaded). As the Max script's cache (bachmcp.server.freesound.js)."""
    import sqlite3
    held = set()
    if os.path.isfile(store.analysis):
        try:
            db = sqlite3.connect(store.analysis)
            try:
                held = {os.path.realpath(p) for (p,) in db.execute("SELECT path FROM files")}
            finally:
                db.close()
        except sqlite3.Error:
            return []   # which are analysed is unknown: none goes
    rows = store.db.execute("SELECT id, preview_path FROM sounds WHERE preview_path != '' ORDER BY used").fetchall()
    files = [(r["id"], r["preview_path"], os.path.getsize(r["preview_path"])) for r in rows if os.path.isfile(r["preview_path"])]
    total = sum(size for _, _, size in files)
    gone = []
    for sound_id, path, size in files:
        if total <= limit_mb * 1e6:
            break
        if sound_id in keep or os.path.realpath(path) in held:
            continue
        os.remove(path)
        store.db.execute("UPDATE sounds SET preview_path = '' WHERE id = ?", (sound_id,))
        total -= size
        gone.append(path)
    store.db.commit()
    return gone
