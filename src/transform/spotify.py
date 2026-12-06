"""Build FactSpotifyStreams rows (one row per raw Spotify record, nothing dropped)."""
from src.config import QUALIFIED_PLAY_MS
from src.transform.normalize import (
    GENRE_BY_ARTIST, MUSIC_HINT_REGEX, canonicalize_artist, extract_featured_artists,
    infer_genre, normalize_track_key, parse_iso_wat,
)


def device_category(platform):
    p = (platform or "unknown").lower()
    if "android" in p:
        return "Android Mobile"
    if "win" in p:
        return "Windows Desktop"
    return p


def build_fact_spotify(records):
    """records: (source_file, media_type, record) tuples.

    Returns (rows, known_artists) where known_artists is the lower-cased set of every
    canonical artist seen on Spotify plus the curated genre map; the YouTube step uses
    it to recognise music channels.
    """
    rows = []
    known_artists = set(a.lower() for a in GENRE_BY_ARTIST)
    for source_file, media_type, r in records:
        _, dt_wat = parse_iso_wat(r.get("ts"))
        ms = int(r.get("ms_played") or 0)
        raw_track = r.get("master_metadata_track_name")
        raw_artist = r.get("master_metadata_album_artist_name")
        raw_album = r.get("master_metadata_album_album_name")
        ep_name = r.get("episode_name")
        ep_show = r.get("episode_show_name")

        is_podcast = int(bool(ep_name or r.get("spotify_episode_uri")))
        # Unofficial slowed/leaked songs uploaded as "podcast episodes"
        is_disguised = int(bool(is_podcast and ep_name and
                                (MUSIC_HINT_REGEX.search(ep_name) or "slowed" in ep_name.lower())))

        artist = canonicalize_artist(raw_artist) if not is_podcast else (ep_show or "Podcast Host")
        if raw_artist:
            known_artists.add(artist.lower())

        feats = extract_featured_artists(raw_track)
        # Offline plays logged before the device clock synced can carry 2010 timestamps.
        is_anomaly = int(dt_wat.year < 2020) if dt_wat else 1
        is_qual = int((not is_podcast) and ms >= QUALIFIED_PLAY_MS and (not is_anomaly))
        is_short = int((not is_podcast) and ms < QUALIFIED_PLAY_MS and (not is_anomaly))

        rows.append({
            "stream_id": len(rows) + 1,
            "source_file": source_file,
            "ts_utc": r.get("ts"),
            "ts_wat": dt_wat.strftime("%Y-%m-%d %H:%M:%S") if dt_wat else None,
            "date_key": dt_wat.strftime("%Y-%m-%d") if dt_wat else "1970-01-01",
            "year_wat": dt_wat.year if dt_wat else 1970,
            "month_wat": dt_wat.strftime("%Y-%m") if dt_wat else "1970-01",
            "day_of_week": dt_wat.strftime("%A") if dt_wat else "Unknown",
            "hour_wat": dt_wat.hour if dt_wat else 0,
            "device_category": device_category(r.get("platform")),
            "media_type": media_type,
            "raw_track_name": raw_track or ep_name or "Unknown",
            "raw_artist_name": raw_artist or ep_show or "Unknown",
            "raw_album_name": raw_album or "Unknown Album",
            "canonical_artist": artist,
            "featured_artists": "; ".join(feats),
            "has_juice_wrld_feature": int("Juice WRLD" in feats),
            "genre_category": infer_genre(artist, raw_track),
            "spotify_track_uri": r.get("spotify_track_uri") or r.get("spotify_episode_uri") or "",
            "norm_track_key": normalize_track_key(raw_track, artist) if not is_podcast else "",
            "ms_played": ms,
            "seconds_played": round(ms / 1000.0, 2),
            "is_podcast": is_podcast,
            "is_disguised_music_podcast": is_disguised,
            "is_timestamp_anomaly": is_anomaly,
            "is_qualified_play_30s": is_qual,
            "is_short_play_under_30s": is_short,
            "is_explicit_skip": int(bool(r.get("skipped"))),
            "is_completed_trackdone": int(r.get("reason_end") == "trackdone"),
            "shuffle_flag": int(bool(r.get("shuffle"))),
            "offline_flag": int(bool(r.get("offline"))),
            "incognito_flag": int(bool(r.get("incognito_mode"))),
            "reason_start": r.get("reason_start") or "unknown",
            "reason_end": r.get("reason_end") or "unknown",
        })
    return rows, known_artists
