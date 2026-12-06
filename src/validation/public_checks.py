"""Checks on data/public/ before anything is committed.

1. Privacy: no PII columns, no IP/e-mail/local-path cells, no title of a non-music
   YouTube event anywhere, timestamps redacted in the samples, samples music-only.
2. Reconciliation: public marts add back up to the AuditMetrics totals.
"""
import csv
import re

from src.config import PII_FIELDS
from src.validation.checks import Check

SAMPLE_FILES = ("sample_spotify_streams.csv", "sample_youtube_music_events.csv")
MAX_SAMPLE_ROWS = 200
IPV4 = re.compile(r"\s*(?:\d{1,3}\.){3}\d{1,3}\s*")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# A drive letter must stand alone ("C:\x", "D:/x"), so URLs such as "https://" do not match.
LOCAL_PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:(?:\\|/(?!/))|[\\/]Users[\\/]|[\\/]home[\\/]", re.IGNORECASE)


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def run_all(conn, public_dir, files):
    checks = []
    add = lambda name, ok, detail="": checks.append(Check(name, bool(ok), detail))
    tables = {f: _read(public_dir / f) for f in files}

    # ---- Privacy ----
    pii_cols = sorted("%s:%s" % (f, c) for f, (cols, _) in tables.items() for c in cols if c.lower() in PII_FIELDS)
    add("public privacy: no PII columns", not pii_cols, ", ".join(pii_cols) or "none")

    bad = {"IPv4": 0, "e-mail": 0, "local path": 0}
    for _, rows in tables.values():
        for row in rows:
            for v in row:
                bad["IPv4"] += bool(IPV4.fullmatch(v))
                bad["e-mail"] += bool(EMAIL.search(v))
                bad["local path"] += bool(LOCAL_PATH.search(v))
    add("public privacy: no IP, e-mail or local-path values", not any(bad.values()),
        ", ".join("%s %d" % kv for kv in bad.items()))

    music_titles = {r[0] for r in conn.execute("SELECT cleaned_title FROM FactYouTubeEvents WHERE is_music_event = 1")}
    private = {r[0] for r in conn.execute("SELECT cleaned_title FROM FactYouTubeEvents WHERE is_music_event = 0")
               if r[0] and len(r[0]) >= 4} - music_titles
    leaks = sum(v in private for _, rows in tables.values() for row in rows for v in row)
    add("public privacy: no non-music YouTube title appears", leaks == 0, "%d cells" % leaks)

    n_sample = sum(len(tables[f][1]) for f in SAMPLE_FILES)
    add("public sample: at most %d rows" % MAX_SAMPLE_ROWS, n_sample <= MAX_SAMPLE_ROWS, "%d rows" % n_sample)
    unredacted = 0
    for f in SAMPLE_FILES:
        cols, rows = tables[f]
        for c in ("ts_utc", "ts_wat", "playlist_context"):
            if c in cols:
                i = cols.index(c)
                unredacted += sum(bool(r[i]) for r in rows)
    add("public sample: timestamps and playlist names redacted", unredacted == 0, "%d cells" % unredacted)
    cols, rows = tables["sample_spotify_streams.csv"]
    not_music = sum(r[cols.index("is_podcast")] != "0" or r[cols.index("incognito_flag")] != "0" for r in rows)
    cols, rows = tables["sample_youtube_music_events.csv"]
    not_music += sum(r[cols.index("is_music_event")] != "1" for r in rows)
    add("public sample: music only, no incognito plays", not_music == 0, "%d rows" % not_music)

    # ---- Reconciliation with AuditMetrics ----
    m = dict(conn.execute("SELECT metric, value FROM AuditMetrics"))
    col_sum = lambda f, c, rows=None: sum(float(r[tables[f][0].index(c)] or 0) for r in (rows or tables[f][1]))

    f = "mart_monthly_trend.csv"
    add("mart reconciles: monthly Spotify qualified plays", col_sum(f, "spotify_qualified_plays") == m["sp_qualified_plays"],
        "%d vs %d" % (col_sum(f, "spotify_qualified_plays"), m["sp_qualified_plays"]))
    add("mart reconciles: monthly YouTube music events", col_sum(f, "youtube_music_events") == m["yt_music_events"],
        "%d vs %d" % (col_sum(f, "youtube_music_events"), m["yt_music_events"]))
    hours = col_sum(f, "spotify_hours")
    add("mart reconciles: monthly Spotify hours (rounding tolerance)",
        abs(hours - m["sp_hours_all"]) <= 0.005 * len(tables[f][1]), "%.2f vs %.2f" % (hours, m["sp_hours_all"]))

    f = "mart_youtube_event_classes.csv"
    add("mart reconciles: YouTube classes sum to all rows", col_sum(f, "events") == m["yt_rows_total"],
        "%d vs %d" % (col_sum(f, "events"), m["yt_rows_total"]))

    f = "mart_hour_weekday.csv"
    add("mart reconciles: hour x weekday grid is complete (168 cells)", len(tables[f][1]) == 168,
        "%d cells" % len(tables[f][1]))
    add("mart reconciles: hour x weekday Spotify qualified plays",
        col_sum(f, "spotify_qualified_plays") == m["sp_qualified_plays"],
        "%d vs %d" % (col_sum(f, "spotify_qualified_plays"), m["sp_qualified_plays"]))

    f = "mart_spotify_sessions.csv"
    add("mart reconciles: session plays cover every Spotify music play",
        col_sum(f, "plays") == m["sp_music_rows"], "%d vs %d" % (col_sum(f, "plays"), m["sp_music_rows"]))

    f = "mart_library_engagement.csv"
    cols, rows = tables[f]
    overall = [r for r in rows if r[0] == "(all saved songs)"]
    pairs = (("saved_songs", "lib_total"), ("played_on_youtube", "lib_played_youtube"),
             ("played_on_spotify", "lib_played_spotify"), ("played_both", "lib_played_both"),
             ("never_observed", "lib_never_observed"))
    ok = bool(overall) and all(float(overall[0][cols.index(c)]) == m[k] for c, k in pairs)
    add("mart reconciles: library engagement overall row", ok,
        " / ".join("%s %s" % (c, overall[0][cols.index(c)]) for c, _ in pairs) if overall else "missing")

    f = "mart_artist_engagement.csv"
    cols, rows = tables[f]
    if rows:  # recompute the top artist's lead/featured hours straight from the fact table
        top = rows[0][0]
        lead, feat = conn.execute(
            "SELECT SUM(CASE WHEN canonical_artist = ? THEN ms_played ELSE 0 END) / 3600000.0, "
            "       SUM(CASE WHEN canonical_artist <> ? AND '; ' || featured_artists || '; ' LIKE '%; ' || ? || '; %' "
            "                THEN ms_played ELSE 0 END) / 3600000.0 "
            "FROM FactSpotifyStreams WHERE is_podcast = 0 AND is_timestamp_anomaly = 0", (top, top, top)).fetchone()
        got = (float(rows[0][cols.index("spotify_lead_hours")]), float(rows[0][cols.index("spotify_featured_hours")]))
        ok = abs(got[0] - (lead or 0)) < 0.006 and abs(got[1] - (feat or 0)) < 0.006
        add("mart reconciles: top artist lead/featured hours vs fact table", ok,
            "%s: %.2f / %.2f vs %.2f / %.2f" % (top, got[0], got[1], lead or 0, feat or 0))
    return checks
