"""Post-load assertions. Any failure makes run_pipeline.py exit non-zero.

Checks reconcile the database against counts taken independently from the raw inputs,
so a dropped or double-counted row cannot pass silently.
"""
import re
from dataclasses import dataclass

from src.config import ALL_YT_CLASSES, PII_FIELDS
from src.load.sqlite import all_tables, table_columns

# (table, key columns) that must be unique
PRIMARY_KEYS = {
    "FactSpotifyStreams": ("stream_id",),
    "FactYouTubeEvents": ("event_id",),
    "DimDate": ("date_key",),
    "DimTime": ("hour_wat",),
    "DimPlatform": ("platform_key",),
    "DimArtist": ("canonical_artist",),
    "DimAlbum": ("album_name", "canonical_artist"),
    "DimTrack": ("norm_track_key",),
    "DimSavedLibrary": ("video_id",),
    "DimPlaylist": ("playlist_name",),
    "BridgeTrackArtist": ("norm_track_key", "artist_name", "artist_role"),
    "AuditMetrics": ("metric",),
}
# Matched against whole cells: a leaked ip_addr fills a cell, while titles can contain
# version strings such as "1.23.45.67".
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def run_all(conn, raw_counts):
    """raw_counts: {'spotify_rows', 'youtube_rows', 'library_rows', 'playlist_csv_rows'} from extract."""
    checks = []
    add = lambda name, ok, detail="": checks.append(Check(name, bool(ok), detail))
    q = lambda sql, p=(): conn.execute(sql, p).fetchone()[0]

    # ---- Row reconciliation against raw inputs ----
    n = q("SELECT COUNT(*) FROM FactSpotifyStreams")
    add("spotify: every raw record loaded", n == raw_counts["spotify_rows"],
        "%d loaded / %d raw" % (n, raw_counts["spotify_rows"]))
    music, pod, anom = (q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE is_podcast=0 AND is_timestamp_anomaly=0"),
                        q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE is_podcast=1"),
                        q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE is_timestamp_anomaly=1 AND is_podcast=0"))
    add("spotify: music + podcast + anomaly = total", music + pod + anom == n,
        "%d + %d + %d = %d" % (music, pod, anom, n))
    qual, short = (q("SELECT SUM(is_qualified_play_30s) FROM FactSpotifyStreams"),
                   q("SELECT SUM(is_short_play_under_30s) FROM FactSpotifyStreams"))
    add("spotify: qualified + short = music rows", qual + short == music, "%d + %d = %d" % (qual, short, music))

    n = q("SELECT COUNT(*) FROM FactYouTubeEvents")
    add("youtube: every watch-history entry loaded", n == raw_counts["youtube_rows"],
        "%d loaded / %d raw" % (n, raw_counts["youtube_rows"]))
    placeholders = ",".join("?" * len(ALL_YT_CLASSES))
    unclassed = q("SELECT COUNT(*) FROM FactYouTubeEvents WHERE event_classification NOT IN (%s) "
                  "OR event_classification IS NULL" % placeholders, ALL_YT_CLASSES)
    add("youtube: every row has exactly one known class", unclassed == 0, "%d unaccounted" % unclassed)
    gap = conn.execute("SELECT SUM(is_missing_channel_metadata), "
                       "SUM(is_missing_channel_metadata AND event_classification IN "
                       "('2_YTM_Unavailable_Track','4_Community_Post_View','5_Other_Activity_No_Video',"
                       "'6_Deleted_Or_Private_Video')) FROM FactYouTubeEvents").fetchone()
    add("youtube: no-metadata rows all explained (unavailable/deleted/post/other)", gap[0] == gap[1],
        "%d rows, %d explained" % gap)
    bad_music = q("SELECT COUNT(*) FROM FactYouTubeEvents WHERE is_music_event=1 AND event_classification IN "
                  "('3_Google_Ad_Impression','4_Community_Post_View','5_Other_Activity_No_Video','8_Standard_Non_Music_Video')")
    add("youtube: ads/posts/other never counted as music", bad_music == 0, "%d violations" % bad_music)

    n = q("SELECT COUNT(*) FROM DimSavedLibrary")
    add("library: every saved song loaded", n == raw_counts["library_rows"],
        "%d loaded / %d raw" % (n, raw_counts["library_rows"]))
    bridge, blank = q("SELECT COUNT(*) FROM BridgePlaylistTrack"), q("SELECT COALESCE(SUM(blank_video_id),0) FROM PlaylistAudit")
    add("playlists: bridge rows + blank ids = raw CSV rows", bridge + blank == raw_counts["playlist_csv_rows"],
        "%d + %d vs %d raw" % (bridge, blank, raw_counts["playlist_csv_rows"]))

    # ---- Keys ----
    for table, cols in PRIMARY_KEYS.items():
        key = ", ".join('"%s"' % c for c in cols)
        dupes = q('SELECT COUNT(*) FROM (SELECT %s FROM "%s" GROUP BY %s HAVING COUNT(*) > 1)' % (key, table, key))
        add("unique key: %s(%s)" % (table, ", ".join(cols)), dupes == 0, "%d duplicate keys" % dupes)

    # ---- Referential integrity (conformed dimensions) ----
    for fact in ("FactSpotifyStreams", "FactYouTubeEvents"):
        orphans = q('SELECT COUNT(*) FROM "%s" f LEFT JOIN DimDate d ON f.date_key=d.date_key '
                    'WHERE d.date_key IS NULL' % fact)
        add("FK: %s.date_key -> DimDate" % fact, orphans == 0, "%d orphan rows" % orphans)
        orphans = q('SELECT COUNT(*) FROM "%s" f LEFT JOIN DimTime t ON f.hour_wat=t.hour_wat '
                    'WHERE t.hour_wat IS NULL' % fact)
        add("FK: %s.hour_wat -> DimTime" % fact, orphans == 0, "%d orphan rows" % orphans)
    orphans = q("SELECT COUNT(*) FROM BridgeTrackArtist b LEFT JOIN DimTrack t USING (norm_track_key) "
                "WHERE t.norm_track_key IS NULL")
    add("FK: BridgeTrackArtist.norm_track_key -> DimTrack", orphans == 0, "%d orphan rows" % orphans)

    # ---- Privacy ----
    leaked = sorted({"%s.%s" % (t, c) for t in all_tables(conn) for c in table_columns(conn, t)
                     if c.lower() in PII_FIELDS})
    add("privacy: no PII columns in any table", not leaked, ", ".join(leaked) or "none")
    ip_hits = 0
    for t in all_tables(conn):
        text_cols = [r[1] for r in conn.execute('PRAGMA table_info("%s")' % t) if r[2].upper() == "TEXT"]
        for c in text_cols:
            for (v,) in conn.execute('SELECT "%s" FROM "%s" WHERE "%s" GLOB \'*[0-9].[0-9]*.[0-9]*.[0-9]*\'' % (c, t, c)):
                ip_hits += bool(v and IPV4.fullmatch(v))
    add("privacy: no cell is an IPv4 address", ip_hits == 0, "%d values" % ip_hits)
    return checks


def format_report(checks):
    lines = ["", "--- VALIDATION ---"]
    for c in checks:
        lines.append("  [%s] %s%s" % ("PASS" if c.ok else "FAIL", c.name, ("  (%s)" % c.detail) if c.detail else ""))
    failed = sum(not c.ok for c in checks)
    lines.append("  %d checks, %d failed" % (len(checks), failed))
    return "\n".join(lines)
