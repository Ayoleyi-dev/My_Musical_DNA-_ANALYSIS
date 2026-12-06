"""Read the Google Takeout 'YouTube and YouTube Music' export.

Only three things are read: history/watch-history.json, the saved music library CSV and the
playlist CSVs. Search history, comments, live chats and channel data are never opened.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

from src.transform.normalize import canonicalize_artist, normalize_track_key

WATCH_FIELDS = ("header", "title", "titleUrl", "subtitles", "details", "time")
LIBRARY_REL = Path("music (library and uploads)") / "music library songs.csv"
CREDIT_COLUMNS = ("Artist Name 2", "Artist Name 3", "Artist Name 4", "Artist Name 5")


def locate_inputs(youtube_dir):
    """Return (watch_history_path, takeout_base) where base is '.../YouTube and YouTube Music'."""
    watch = sorted(Path(youtube_dir).rglob("watch-history.json"))
    if not watch:
        raise SystemExit(
            "No watch-history.json found under: %s\n"
            "Pass --youtube-dir or set MDNA_YOUTUBE_DIR." % youtube_dir)
    return watch[0], watch[0].parent.parent


def load_watch_history(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return [{k: e.get(k) for k in WATCH_FIELDS} for e in data]


def load_saved_library(yt_base):
    """video_id -> saved song. Artist Name 1 is the performer; 2..5 are writer/producer credits."""
    library = {}
    path = Path(yt_base) / LIBRARY_REL
    if not path.exists():
        return library
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        for row in csv.DictReader(fh):
            vid = (row.get("Video ID") or "").strip()
            if not vid:
                continue
            title = (row.get("Song Title") or "").strip()
            primary_raw = (row.get("Artist Name 1") or "").strip()
            primary = canonicalize_artist(primary_raw)
            credits = [v for v in ((row.get(c) or "").strip() for c in CREDIT_COLUMNS) if v]
            library[vid] = {
                "video_id": vid,
                "song_title": title,
                "album_title": (row.get("Album Title") or "").strip(),
                "primary_artist_raw": primary_raw,
                "primary_artist_canonical": primary,
                "songwriter_credits": "; ".join(credits),
                "norm_key": normalize_track_key(title, primary),
            }
    return library


def load_playlists(yt_base):
    """Return (vid_to_playlists, playlist_rows, audit_rows, bridge_rows)."""
    vid_to_playlists = defaultdict(list)
    playlists, audit, bridge = [], [], []
    pl_dir = Path(yt_base) / "playlists"
    if not pl_dir.exists():
        return vid_to_playlists, playlists, audit, bridge
    for p_csv in sorted(pl_dir.glob("*videos.csv")):
        name = p_csv.name[:-len(" videos.csv")].strip()
        is_leak = int(any(x in name.lower() for x in ("unreleased", "leak", "juice wrld")))
        csv_rows = with_id = blank = dup = 0
        seen = set()
        with open(p_csv, "r", encoding="utf-8-sig", errors="replace") as fh:
            for row in csv.DictReader(fh):
                csv_rows += 1
                vid = (row.get("Video ID") or "").strip()
                if not vid:
                    blank += 1
                    continue
                with_id += 1
                dup += int(vid in seen)
                seen.add(vid)
                if name not in vid_to_playlists[vid]:
                    vid_to_playlists[vid].append(name)
                bridge.append({
                    "playlist_name": name,
                    "video_id": vid,
                    "added_timestamp": (row.get("Playlist video creation timestamp") or "").strip(),
                })
        playlists.append({"playlist_name": name, "track_count": with_id, "is_leak_playlist": is_leak})
        audit.append({"playlist_name": name, "csv_rows": csv_rows, "rows_with_video_id": with_id,
                      "blank_video_id": blank, "duplicate_video_id": dup})
    return vid_to_playlists, playlists, audit, bridge
