"""Build FactYouTubeEvents rows: every watch-history entry gets exactly one event class.

A YouTube event is NOT equivalent to a Spotify qualified stream: Takeout carries no
duration, so an event only proves a video page was opened.
"""
import re
from collections import Counter

from src.config import (
    CLASS_AD, CLASS_DELETED, CLASS_OTHER, CLASS_POST, CLASS_STD_MUSIC, CLASS_STD_OTHER,
    CLASS_YTM_STREAM, CLASS_YTM_UNAVAILABLE,
)
from src.transform.normalize import (
    MUSIC_HINT_REGEX, canonicalize_artist, clean_track_title, extract_featured_artists,
    extract_yt_video_id, infer_genre, normalize_track_key, parse_iso_wat,
)

NON_MUSIC_PLAYLISTS = ("Watch later", "Clips")
LEAK_MARKERS = ("unreleased", "leak", "kyo's archive", "session")


def entry_signals(entry):
    """Raw facts about one watch-history entry, before any judgement."""
    title = entry.get("title") or ""
    url = entry.get("titleUrl") or ""
    subs = entry.get("subtitles")
    det = entry.get("details")
    return {
        "header": entry.get("header") or "YouTube",
        "title": title,
        "url": url,
        "video_id": extract_yt_video_id(url) or "",
        "has_subs": bool(subs),
        "channel": subs[0].get("name", "") if subs else "",
        "prefix": title.split(" ", 1)[0] if title else "",
        "is_ad": bool(det and any("Google Ads" in str(d.get("name", "")) for d in det)),
        # Community posts are identified by URL only. "Viewed " titles are NOT a signal:
        # the prefix is shared by posts, ads and other no-video activity.
        "is_post": "/post/" in url,
        "is_removed": ("video that has been removed" in title.lower()) or title.startswith("Watched http"),
    }


def classify_event(sig, looks_like_music, deleted_is_music):
    """Return (event_class, is_music). Rules are evaluated in priority order.

    looks_like_music(): heuristic for standard YouTube videos.
    deleted_is_music(): whether a deleted video was saved/playlisted as music.
    """
    if sig["header"] == "YouTube Music":
        return (CLASS_YTM_STREAM if sig["has_subs"] else CLASS_YTM_UNAVAILABLE), 1
    if sig["is_ad"]:
        return CLASS_AD, 0
    if sig["is_post"]:
        return CLASS_POST, 0
    if not sig["has_subs"] and sig["is_removed"]:
        return CLASS_DELETED, int(deleted_is_music())
    if sig["prefix"] != "Watched" or not sig["has_subs"]:
        return CLASS_OTHER, 0
    if looks_like_music():
        return CLASS_STD_MUSIC, 1
    return CLASS_STD_OTHER, 0


def build_fact_youtube(entries, saved_library, vid_to_playlists, known_artists):
    rows = []
    class_counter = Counter()

    def looks_like_music(channel, cleaned, vid):
        return bool(
            channel.endswith(" - Topic")
            or "vevo" in channel.lower()
            or MUSIC_HINT_REGEX.search(cleaned)
            or canonicalize_artist(channel).lower() in known_artists
            or vid in saved_library
        )

    for entry in entries:
        sig = entry_signals(entry)
        _, dt_wat = parse_iso_wat(entry.get("time"))
        vid, channel = sig["video_id"], sig["channel"]
        playlists = vid_to_playlists.get(vid, [])
        cleaned_probe = clean_track_title(sig["title"])

        event_class, is_music = classify_event(
            sig,
            looks_like_music=lambda: looks_like_music(channel, cleaned_probe, vid),
            deleted_is_music=lambda: vid in saved_library or any(
                p not in NON_MUSIC_PLAYLISTS for p in playlists),
        )
        music_related_post = int(event_class == CLASS_POST and looks_like_music(channel, cleaned_probe, vid))
        class_counter[event_class] += 1

        pl_context = "; ".join(playlists)
        cleaned_title, artist = resolve_title_and_artist(
            sig, cleaned_probe, is_music, pl_context, playlists, saved_library, known_artists)
        is_leak = int(any(x in (cleaned_title + " " + pl_context).lower() for x in LEAK_MARKERS))

        rows.append({
            "event_id": len(rows) + 1,
            "ts_utc": entry.get("time"),
            "ts_wat": dt_wat.strftime("%Y-%m-%d %H:%M:%S") if dt_wat else None,
            "date_key": dt_wat.strftime("%Y-%m-%d") if dt_wat else "1970-01-01",
            "year_wat": dt_wat.year if dt_wat else 1970,
            "month_wat": dt_wat.strftime("%Y-%m") if dt_wat else "1970-01",
            "day_of_week": dt_wat.strftime("%A") if dt_wat else "Unknown",
            "hour_wat": dt_wat.hour if dt_wat else 0,
            "header_source": sig["header"],
            "title_prefix": sig["prefix"],
            "event_classification": event_class,
            "video_id": vid,
            "cleaned_title": cleaned_title[:180],
            "raw_channel": channel[:100],
            "canonical_artist": artist[:100],
            "featured_artists": "; ".join(extract_featured_artists(cleaned_title)),
            "genre_category": infer_genre(artist, cleaned_title) if is_music else "Non-Music Video",
            "norm_track_key": normalize_track_key(cleaned_title, artist) if is_music else "",
            "is_music_event": is_music,
            "is_explicit_ytm": int(sig["header"] == "YouTube Music"),
            "is_deleted_or_private": int(sig["is_removed"]),
            "is_missing_channel_metadata": int(not sig["has_subs"] and not sig["is_ad"]),
            "is_music_related_post": music_related_post,
            "is_unreleased_leak": is_leak,
            "playlist_context": pl_context,
            "in_saved_library": int(vid in saved_library),
        })
    return rows, class_counter


def resolve_title_and_artist(sig, cleaned_probe, is_music, pl_context, playlists, saved_library, known_artists):
    """Best available (title, canonical artist): saved library > playlist context > channel/title."""
    vid, channel = sig["video_id"], sig["channel"]
    if vid in saved_library:
        info = saved_library[vid]
        return info["song_title"], info["primary_artist_canonical"]
    if sig["is_removed"] and pl_context:
        title = "[Deleted Video %s] (In: %s)" % (vid, pl_context)
        if any("juice" in p.lower() for p in playlists):
            return title, "Juice WRLD"
        if any("iann dior" in p.lower() for p in playlists):
            return title, "iann dior"
        return title, "Deleted / Unlisted Upload"
    ch = canonicalize_artist(channel)
    if channel.endswith(" - Topic") or ch.lower() in known_artists:
        return cleaned_probe, ch
    if " - " in cleaned_probe and is_music:
        head = cleaned_probe.split(" - ", 1)[0].strip()
        head = re.split(r"[,&]|\bft\.?\b|\bfeat\.?\b", head, flags=re.IGNORECASE)[0].strip()
        return cleaned_probe, canonicalize_artist(head)
    return cleaned_probe, (ch if ch != "Unknown Artist" else "Unknown / Deleted")
