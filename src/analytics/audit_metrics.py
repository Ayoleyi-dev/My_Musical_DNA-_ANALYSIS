"""Compute every headline number once, from the loaded database only.

Docs, notebooks and dashboards read AuditMetrics instead of retyping numbers.
"""
from src.config import ALL_YT_CLASSES, CLASS_DELETED, CLASS_YTM_UNAVAILABLE

VALID = "is_podcast = 0 AND is_timestamp_anomaly = 0"
UNKNOWN_ARTISTS = {"Unknown Artist", "Unknown / Deleted"}


def _one(conn, sql, params=()):
    row = conn.execute(sql, params).fetchone()
    return row[0] if row else None


def compute(conn):
    """Return {metric: (value, note)}."""
    m = {}

    def put(key, value, note=""):
        m[key] = (value, note)

    q = lambda sql, params=(): _one(conn, sql, params)

    # ---- Spotify ----
    put("sp_rows_total", q("SELECT COUNT(*) FROM FactSpotifyStreams"))
    put("sp_rows_audio_files", q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE media_type='Audio'"))
    put("sp_rows_video_files", q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE media_type='Video'"))
    put("sp_podcast_rows", q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE is_podcast=1"))
    put("sp_anomaly_rows", q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE is_timestamp_anomaly=1"))
    put("sp_music_rows", q("SELECT COUNT(*) FROM FactSpotifyStreams WHERE " + VALID))
    put("sp_qualified_plays", q("SELECT SUM(is_qualified_play_30s) FROM FactSpotifyStreams WHERE " + VALID))
    put("sp_short_plays", q("SELECT SUM(is_short_play_under_30s) FROM FactSpotifyStreams WHERE " + VALID))
    put("sp_hours_all", q("SELECT SUM(ms_played)/3600000.0 FROM FactSpotifyStreams WHERE " + VALID))
    put("sp_hours_qualified", q("SELECT SUM(ms_played)/3600000.0 FROM FactSpotifyStreams WHERE is_qualified_play_30s=1"))
    for key, col in (("sp_short_play_rate", "is_short_play_under_30s"), ("sp_explicit_skip_rate", "is_explicit_skip"),
                     ("sp_completion_rate", "is_completed_trackdone"), ("sp_shuffle_share", "shuffle_flag"),
                     ("sp_offline_share", "offline_flag")):
        put(key, q("SELECT AVG(%s) FROM FactSpotifyStreams WHERE %s" % (col, VALID)))
    put("sp_android_share", q("SELECT AVG(device_category='Android Mobile') FROM FactSpotifyStreams WHERE " + VALID))
    put("sp_fwdbtn_plays", q("SELECT SUM(reason_end='fwdbtn') FROM FactSpotifyStreams WHERE " + VALID),
        "plays ended by the forward/next button (manual skip from the queue)")
    put("sp_fwdbtn_share", q("SELECT AVG(reason_end='fwdbtn') FROM FactSpotifyStreams WHERE " + VALID),
        "share of plays whose end reason is fwdbtn")
    put("sp_first_month", q("SELECT MIN(month_wat) FROM FactSpotifyStreams WHERE is_timestamp_anomaly=0"))
    put("sp_last_month", q("SELECT MAX(month_wat) FROM FactSpotifyStreams WHERE is_timestamp_anomaly=0"))
    put("sp_distinct_artists_qualified", q("SELECT COUNT(DISTINCT canonical_artist) FROM FactSpotifyStreams WHERE is_qualified_play_30s=1"))
    put("sp_distinct_tracks_qualified", q("SELECT COUNT(DISTINCT norm_track_key) FROM FactSpotifyStreams WHERE is_qualified_play_30s=1"))

    # ---- Juice WRLD: lead-artist vs featured-credit footprint ----
    jw_lead = conn.execute(
        "SELECT SUM(is_qualified_play_30s), SUM(ms_played)/3600000.0 FROM FactSpotifyStreams "
        "WHERE %s AND canonical_artist='Juice WRLD'" % VALID).fetchone()
    jw_feat = conn.execute(
        "SELECT SUM(is_qualified_play_30s), SUM(ms_played)/3600000.0 FROM FactSpotifyStreams "
        "WHERE %s AND has_juice_wrld_feature=1 AND canonical_artist<>'Juice WRLD'" % VALID).fetchone()
    lead_h, feat_h = jw_lead[1] or 0, jw_feat[1] or 0
    put("jw_lead_qualified", jw_lead[0] or 0)
    put("jw_lead_hours", lead_h)
    put("jw_feat_qualified", jw_feat[0] or 0)
    put("jw_feat_hours", feat_h)
    put("jw_combined_hours", lead_h + feat_h)
    put("jw_share_of_music_hours", (lead_h + feat_h) / max(1e-9, m["sp_hours_all"][0]),
        "all-play hours / all-play hours (like for like)")

    # ---- Artist concentration ----
    conc = conn.execute("""
        WITH t AS (SELECT canonical_artist, SUM(is_qualified_play_30s) AS q, SUM(ms_played)/3600000.0 AS h
                   FROM FactSpotifyStreams WHERE is_podcast=0 AND is_timestamp_anomaly=0 GROUP BY canonical_artist),
        r AS (SELECT q, h, ROW_NUMBER() OVER (ORDER BY q DESC) AS rnk,
                     SUM(q) OVER () AS gq, SUM(h) OVER () AS gh FROM t)
        SELECT SUM(CASE WHEN rnk<=5 THEN q ELSE 0 END)*1.0/MAX(gq),
               SUM(CASE WHEN rnk<=10 THEN q ELSE 0 END)*1.0/MAX(gq),
               SUM(CASE WHEN rnk<=20 THEN q ELSE 0 END)*1.0/MAX(gq),
               SUM(CASE WHEN rnk<=10 THEN h ELSE 0 END)*1.0/MAX(gh)
        FROM r""").fetchone()
    for key, val in zip(("top5_play_share", "top10_play_share", "top20_play_share", "top10_hours_share"), conc):
        put(key, val or 0)

    # ---- YouTube ----
    put("yt_rows_total", q("SELECT COUNT(*) FROM FactYouTubeEvents"))
    put("yt_music_events", q("SELECT SUM(is_music_event) FROM FactYouTubeEvents"))
    put("yt_first_month", q("SELECT MIN(month_wat) FROM FactYouTubeEvents WHERE year_wat>=2021"))
    put("yt_last_month", q("SELECT MAX(month_wat) FROM FactYouTubeEvents"))
    present = dict(conn.execute(
        "SELECT event_classification, COUNT(*) FROM FactYouTubeEvents GROUP BY 1").fetchall())
    for cls in ALL_YT_CLASSES:
        if cls in present:
            put("yt_class|" + cls, present[cls])
    put("yt_missing_metadata_rows", q("SELECT SUM(is_missing_channel_metadata) FROM FactYouTubeEvents"),
        "rows with no channel info and not an ad (the old '765 gap')")
    gap = "SELECT COUNT(*) FROM FactYouTubeEvents WHERE is_missing_channel_metadata=1 AND event_classification=?"
    put("yt_gap_deleted_private", q(gap, (CLASS_DELETED,)))
    put("yt_gap_ytm_unavailable", q(gap, (CLASS_YTM_UNAVAILABLE,)))
    put("yt_gap_other", m["yt_missing_metadata_rows"][0] - m["yt_gap_deleted_private"][0] - m["yt_gap_ytm_unavailable"][0])
    put("yt_music_related_post_views", q("SELECT SUM(is_music_related_post) FROM FactYouTubeEvents"),
        "community-post views that look music-related; NOT counted as plays")
    deleted = conn.execute(
        "SELECT COUNT(*), SUM(in_saved_library), SUM(playlist_context<>''), SUM(is_music_event) "
        "FROM FactYouTubeEvents WHERE event_classification=?", (CLASS_DELETED,)).fetchone()
    for key, val in zip(("deleted_total", "deleted_in_library", "deleted_in_playlist", "deleted_flagged_music"), deleted):
        put(key, val or 0)

    # ---- Playlists ----
    pl = conn.execute("SELECT SUM(csv_rows), SUM(blank_video_id), SUM(duplicate_video_id), COUNT(*) "
                      "FROM PlaylistAudit").fetchone()
    put("playlist_csv_rows", pl[0] or 0)
    put("playlist_bridge_rows", q("SELECT COUNT(*) FROM BridgePlaylistTrack"))
    put("playlist_blank_video_id", pl[1] or 0)
    put("playlist_duplicate_video_id", pl[2] or 0)
    put("playlist_count", pl[3] or 0)
    put("leak_playlist_distinct_tracks",
        q("SELECT COUNT(DISTINCT b.video_id) FROM BridgePlaylistTrack b "
          "JOIN DimPlaylist p USING (playlist_name) WHERE p.is_leak_playlist=1"),
        "distinct videos across playlists flagged as Juice WRLD / leak playlists")

    # ---- Saved library vs actual playback ----
    col = lambda sql: set(r[0] for r in conn.execute(sql))
    yt_vids = col("SELECT video_id FROM FactYouTubeEvents WHERE is_music_event=1 AND video_id<>''")
    yt_norms = col("SELECT norm_track_key FROM FactYouTubeEvents WHERE is_music_event=1 AND norm_track_key<>''")
    sp_norms = col("SELECT norm_track_key FROM FactSpotifyStreams WHERE is_qualified_play_30s=1 AND norm_track_key<>''")
    lib = conn.execute("SELECT video_id, norm_key FROM DimSavedLibrary").fetchall()
    on_yt = [vid in yt_vids or nk in yt_norms for vid, nk in lib]
    on_sp = [nk in sp_norms for _, nk in lib]
    put("lib_total", len(lib))
    put("lib_played_youtube", sum(on_yt))
    put("lib_played_spotify", sum(on_sp))
    put("lib_played_either", sum(a or b for a, b in zip(on_yt, on_sp)))
    put("lib_played_both", sum(a and b for a, b in zip(on_yt, on_sp)))
    put("lib_never_observed", sum(not a and not b for a, b in zip(on_yt, on_sp)))

    # ---- Cross-platform overlap ----
    sp_artists = col("SELECT canonical_artist FROM FactSpotifyStreams WHERE is_qualified_play_30s=1")
    yt_artists = col("SELECT canonical_artist FROM FactYouTubeEvents WHERE is_music_event=1")
    put("overlap_spotify_artists", len(sp_artists))
    put("overlap_youtube_artists", len(yt_artists))
    put("overlap_shared_artists", len((sp_artists & yt_artists) - UNKNOWN_ARTISTS))
    put("overlap_shared_tracks", len((sp_norms & yt_norms) - {"", "unknown"}))
    return m


def write(conn, metrics):
    rows = []
    for key, (val, note) in sorted(metrics.items()):
        if isinstance(val, (int, float)):
            rows.append((key, float(val), None, note))
        else:
            rows.append((key, None, val, note))
    conn.executemany("INSERT INTO AuditMetrics VALUES (?, ?, ?, ?)", rows)
