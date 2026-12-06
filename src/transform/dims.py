"""Dimensions and bridges built in Python. SQL-derived dimensions live in sql/transformations/."""
from src.transform.normalize import time_of_day_bucket

PLATFORMS = [
    {"platform_key": 1, "platform_name": "Spotify", "device_type": "Android Mobile",
     "has_duration_telemetry": 1, "has_skip_telemetry": 1},
    {"platform_key": 2, "platform_name": "Spotify", "device_type": "Windows Desktop",
     "has_duration_telemetry": 1, "has_skip_telemetry": 1},
    {"platform_key": 3, "platform_name": "YouTube Music", "device_type": "Mobile / Web",
     "has_duration_telemetry": 0, "has_skip_telemetry": 0},
    {"platform_key": 4, "platform_name": "YouTube Standard", "device_type": "Mobile / Web",
     "has_duration_telemetry": 0, "has_skip_telemetry": 0},
]


def dim_time():
    return [{
        "hour_wat": h,
        "hour_label": "%02d:00 WAT" % h,
        "time_of_day_bucket": time_of_day_bucket(h),
        "is_late_night_wat": int(h >= 21 or h <= 3),
    } for h in range(24)]


def bridge_track_artist(dim_track_rows):
    """One Primary row per track plus one Featured row per distinct featured artist.

    dim_track_rows: (norm_track_key, canonical_artist, featured_artists) tuples.
    """
    rows = []
    for nk, primary, feat_str in dim_track_rows:
        if primary:
            rows.append({"bridge_id": len(rows) + 1, "norm_track_key": nk,
                         "artist_name": primary, "artist_role": "Primary"})
        for fa in [x.strip() for x in (feat_str or "").split(";") if x.strip()]:
            if fa != primary:
                rows.append({"bridge_id": len(rows) + 1, "norm_track_key": nk,
                             "artist_name": fa, "artist_role": "Featured"})
    return rows


def bridge_play_artist(conn):
    """Play-grain artist credits for valid Spotify music rows and YouTube music events."""
    rows = []
    sources = (
        ("Spotify", "SELECT stream_id, canonical_artist, featured_artists FROM FactSpotifyStreams "
                    "WHERE is_podcast = 0 AND is_timestamp_anomaly = 0 ORDER BY stream_id"),
        ("YouTube", "SELECT event_id, canonical_artist, featured_artists FROM FactYouTubeEvents "
                    "WHERE is_music_event = 1 ORDER BY event_id"),
    )
    for platform, sql in sources:
        for play_id, primary, feat_str in conn.execute(sql):
            if primary:
                rows.append({"platform": platform, "play_id": play_id,
                             "artist_name": primary, "artist_role": "Primary"})
            for fa in dict.fromkeys(x.strip() for x in (feat_str or "").split(";") if x.strip()):
                if fa != primary:
                    rows.append({"platform": platform, "play_id": play_id,
                                 "artist_name": fa, "artist_role": "Featured"})
    return rows
