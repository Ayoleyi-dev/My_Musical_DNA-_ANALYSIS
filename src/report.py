"""Human-readable run summary. Prints counts only: no titles, channels or paths to raw data."""


def format_report(metrics, conn):
    mv = lambda k: metrics[k][0]
    out = []
    w = out.append
    w("=" * 78)
    w("MY MUSICAL DNA - PIPELINE RUN")
    w("=" * 78)
    w("\n--- SPOTIFY ---")
    w("  rows: {:,} = music {:,} + podcast {:,} + timestamp anomaly {:,}".format(
        mv("sp_rows_total"), mv("sp_music_rows"), mv("sp_podcast_rows"), mv("sp_anomaly_rows")))
    w("  music rows {:,} = qualified (>=30s) {:,} + short (<30s) {:,}".format(
        mv("sp_music_rows"), mv("sp_qualified_plays"), mv("sp_short_plays")))
    w("  hours: {:.2f} all plays / {:.2f} qualified only".format(mv("sp_hours_all"), mv("sp_hours_qualified")))
    w("  Juice WRLD hours: {:.2f} lead + {:.2f} featured = {:.2f} ({:.1%} of all music hours)".format(
        mv("jw_lead_hours"), mv("jw_feat_hours"), mv("jw_combined_hours"), mv("jw_share_of_music_hours")))
    w("\n--- YOUTUBE: EVERY ROW HAS EXACTLY ONE CLASS ---")
    classes = sorted((k.split("|", 1)[1], v[0]) for k, v in metrics.items() if k.startswith("yt_class|"))
    for cls, n in classes:
        w("  {:>7,}  {}".format(n, cls))
    w("  {:>7,}  TOTAL (raw rows {:,})".format(sum(n for _, n in classes), mv("yt_rows_total")))
    w("  rows with no channel metadata and not an ad: {:,} = deleted/private {:,} + YTM unavailable {:,} + other {:,}".format(
        mv("yt_missing_metadata_rows"), mv("yt_gap_deleted_private"), mv("yt_gap_ytm_unavailable"), mv("yt_gap_other")))
    w("  music events (counted as plays): {:,}".format(mv("yt_music_events")))
    w("  music-looking community-post views (NOT plays): {:,}".format(mv("yt_music_related_post_views")))
    w("  deleted videos: {:,} total | {:,} in saved library | {:,} in a playlist | {:,} flagged music".format(
        mv("deleted_total"), mv("deleted_in_library"), mv("deleted_in_playlist"), mv("deleted_flagged_music")))
    w("\n--- PLAYLISTS ---")
    w("  CSV rows {:,} | rows with video id (bridge) {:,} | blank id {:,} | duplicates inside a playlist {:,}".format(
        mv("playlist_csv_rows"), mv("playlist_bridge_rows"), mv("playlist_blank_video_id"), mv("playlist_duplicate_video_id")))
    w("\n--- LIBRARY & OVERLAP ---")
    w("  saved songs {:,} | played either {:,} | YouTube {:,} | Spotify {:,} | both {:,} | never seen {:,}".format(
        mv("lib_total"), mv("lib_played_either"), mv("lib_played_youtube"), mv("lib_played_spotify"),
        mv("lib_played_both"), mv("lib_never_observed")))
    w("  shared artists {:,} | shared tracks {:,}".format(mv("overlap_shared_artists"), mv("overlap_shared_tracks")))
    w("\n--- TABLES ---")
    for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        w("  %-22s %9s rows" % (t, "{:,}".format(conn.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0])))
    return "\n".join(out)
