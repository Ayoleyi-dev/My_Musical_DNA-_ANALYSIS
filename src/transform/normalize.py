"""Pure helpers shared by every transform: artist entity resolution, featured-artist
parsing, title cleaning, cross-platform track keys, genre inference, timestamps."""
import re
from datetime import datetime

from src.config import WAT

# --- CANONICAL ARTIST ENTITY RESOLUTION MAP ---
ARTIST_ALIAS_MAP = {
    "jarad higgins": "Juice WRLD",
    "juice wrld": "Juice WRLD",
    "juice wrld 999": "Juice WRLD",
    "michael olmo": "iann dior",
    "iann dior": "iann dior",
    "divine ikubor": "Rema",
    "rema": "Rema",
    "nicholas mira": "Nick Mira",
    "nick mira": "Nick Mira",
    "machine gun kelly": "mgk",
    "mgk": "mgk",
    "young m.a": "Young M.A",
    "the kid laroi": "The Kid LAROI",
    "lil uzi vert": "Lil Uzi Vert",
    "trippie redd": "Trippie Redd",
    "nle choppa": "NLE Choppa",
    "a boogie wit da hoodie": "A Boogie Wit da Hoodie",
    "kodak black": "Kodak Black",
    "polo g": "Polo G",
    "lil tecca": "Lil Tecca",
    "central cee": "Central Cee",
    "ice spice": "Ice Spice",
    "sexyy red": "Sexyy Red",
    "lil nas x": "Lil Nas X",
    "vdycd": "VDYCD",
    "41": "41",
    "kyle richh": "Kyle Richh",
    "jenn carter": "Jenn Carter",
    "burna boy": "Burna Boy",
    "shalipopi": "Shallipopi",
    "shallipopi": "Shallipopi",
    "charlyblackvevo": "Charly Black",
}

GENRE_BY_ARTIST = {
    "Juice WRLD": "Melodic Rap / Emo-Trap",
    "iann dior": "Melodic Rap / Pop-Punk",
    "The Kid LAROI": "Melodic Rap / Pop",
    "Trippie Redd": "Melodic Rap / Emo-Trap",
    "Lil Uzi Vert": "Melodic Rap / Emo-Trap",
    "mgk": "Melodic Rap / Pop-Punk",
    "Polo G": "Melodic Street Rap",
    "A Boogie Wit da Hoodie": "Melodic Street Rap",
    "Kodak Black": "Melodic Street Rap",
    "G Herbo": "Melodic Street Rap",
    "Lil Tecca": "Melodic Rap / Pop",
    "24kGoldn": "Melodic Rap / Pop",
    "overtonight": "Melodic Rap / Indie",
    "Kee Nola": "Melodic Rap / Emo-Trap",
    "Young M.A": "NY Drill & Hard Trap",
    "41": "NY Drill & Hard Trap",
    "Kyle Richh": "NY Drill & Hard Trap",
    "Jenn Carter": "NY Drill & Hard Trap",
    "NLE Choppa": "NY Drill & Hard Trap",
    "Ice Spice": "NY Drill & Hard Trap",
    "Central Cee": "UK / Sample Drill",
    "ArrDee": "UK / Sample Drill",
    "Future": "Hard Trap",
    "Sexyy Red": "Hard Trap",
    "DaBaby": "Hard Trap",
    "BossMan Dlow": "Hard Trap",
    "VDYCD": "Phonk / Slowed Brazilian Funk",
    "Nateki": "Phonk / Slowed Brazilian Funk",
    "shrxm": "Phonk / Slowed Brazilian Funk",
    "ATLXS": "Phonk / Slowed Brazilian Funk",
    "yukan": "Phonk / Slowed Brazilian Funk",
    "prodbyobi": "Phonk / Slowed Brazilian Funk",
    "MCVERTT": "Jersey Club / Funk",
    "Artemas": "Dark Synthwave / Alt-Pop",
    "Videoclub": "Synthwave / French Indie Pop",
    "Linkin Park": "Alternative Rock / Nu-Metal",
    "ILLENIUM": "Melodic Bass / EDM",
    "Kygo": "Tropical House / EDM",
    "Rema": "Afrobeats / Afrorave",
    "Burna Boy": "Afrobeats / Afro-Fusion",
    "Shallipopi": "Afrobeats / Street-Pop",
    "Lil Nas X": "Pop-Rap",
    "Doja Cat": "Pop-Rap",
}

FEAT_REGEX = re.compile(r"\((?:feat\.?|ft\.?|with)\s+([^)]+)\)|\[(?:feat\.?|ft\.?|with)\s+([^\]]+)\]", re.IGNORECASE)
MUSIC_HINT_REGEX = re.compile(
    r"\b(official audio|official video|official music video|lyric video|lyrics|"
    r"visualizer|unreleased|leak|studio session|remix|slowed|reverb|sped up|"
    r"ft\.|feat\.|prod\.|phonk|funk|freestyle|amapiano|999)\b",
    re.IGNORECASE,
)


def parse_iso_wat(ts_str):
    if not ts_str:
        return None, None
    try:
        dt_utc = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        dt_wat = dt_utc.astimezone(WAT)
        return dt_utc, dt_wat
    except Exception:
        return None, None


def canonicalize_artist(name):
    if not name:
        return "Unknown Artist"
    cleaned = name.strip()
    if cleaned.endswith(" - Topic"):
        cleaned = cleaned[:-8].strip()
    low = cleaned.lower()
    if low in ARTIST_ALIAS_MAP:
        return ARTIST_ALIAS_MAP[low]
    return cleaned


def extract_featured_artists(track_title):
    if not track_title:
        return []
    matches = FEAT_REGEX.findall(track_title)
    featured = []
    for m1, m2 in matches:
        raw_str = m1 or m2
        parts = re.split(r",|&|\band\b", raw_str, flags=re.IGNORECASE)
        for p in parts:
            c = canonicalize_artist(p)
            if c and c != "Unknown Artist" and c not in featured:
                featured.append(c)
    return featured


def clean_track_title(title):
    if not title:
        return "Unknown Track"
    t = title.strip()
    for pfx in ("Watched ", "Listened to ", "Viewed "):
        if t.startswith(pfx):
            t = t[len(pfx):].strip()
    return t


def normalize_track_key(title, canonical_artist):
    if not title:
        return "unknown"
    t = title.lower()
    # Strip (feat. ...), [Official Video], etc. for cross-platform matching
    t = re.sub(r"\((?:feat|ft|with)[^)]*\)", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    a = re.sub(r"[^a-z0-9]+", " ", (canonical_artist or "").lower()).strip()
    return f"{a}::{t}"


def infer_genre(canonical_artist, title):
    if canonical_artist in GENRE_BY_ARTIST:
        return GENRE_BY_ARTIST[canonical_artist]
    t_low = (title or "").lower()
    a_low = (canonical_artist or "").lower()
    comb = f"{a_low} {t_low}"
    if any(w in comb for w in ["phonk", "funk", "slowed", "montagem", "brazil"]):
        return "Phonk / Slowed Brazilian Funk"
    if any(w in comb for w in ["unreleased", "leak", "kyo's archive", "999"]):
        return "Melodic Rap / Unreleased Leaks"
    if any(w in comb for w in ["gospel", "worship", "praise", "choir"]):
        return "Gospel / Soul"
    if any(w in comb for w in ["afrobeat", "amapiano", "naija"]):
        return "Afrobeats / Afro-Fusion"
    return "Melodic Rap / General Rotation"


def extract_yt_video_id(url):
    if not url:
        return None
    m = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", url)
    if m:
        return m.group(1)
    m_post = re.search(r"/post/([A-Za-z0-9_-]+)", url)
    if m_post:
        return m_post.group(1)
    return None


def time_of_day_bucket(hr):
    if 5 <= hr <= 11:
        return "Morning (05:00-11:59)"
    if 12 <= hr <= 16:
        return "Afternoon (12:00-16:59)"
    if 17 <= hr <= 20:
        return "Evening (17:00-20:59)"
    return "Late Night (21:00-04:59)"
