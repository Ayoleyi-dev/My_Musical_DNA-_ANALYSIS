"""Read Spotify Extended Streaming History JSON files. PII fields are dropped on read."""
import json
from pathlib import Path

from src.config import PII_FIELDS


def locate_files(spotify_dir):
    files = sorted(Path(spotify_dir).rglob("Streaming_History_*.json"))
    if not files:
        raise SystemExit(
            "No Streaming_History_*.json found under: %s\n"
            "Pass --spotify-dir or set MDNA_SPOTIFY_DIR." % spotify_dir)
    return files


def load_records(files):
    """Return a list of (source_file_name, media_type, record) with PII keys removed."""
    out = []
    for f in files:
        media_type = "Video" if "Video" in f.name else "Audio"
        with open(f, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for r in data:
            out.append((f.name, media_type, {k: v for k, v in r.items() if k not in PII_FIELDS}))
    return out
