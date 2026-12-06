"""My Musical DNA - build the star schema from your own Spotify + Google Takeout exports.

    python run_pipeline.py                                   # paths from .env or data/raw/
    python run_pipeline.py --spotify-dir PATH --youtube-dir PATH

Writes data/processed/musical_dna.db plus one CSV per table (local only), the public-safe
aggregates in data/public/, then runs validation.
Exit code is 1 if any validation check fails.
"""
import argparse
import sys

from src.analytics import audit_metrics, public_marts
from src.config import REPO_ROOT, resolve_paths
from src.extract import spotify as sp_extract
from src.extract import youtube as yt_extract
from src.load import sqlite as db
from src.report import format_report
from src.transform.dims import PLATFORMS, bridge_play_artist, bridge_track_artist, dim_time
from src.transform.spotify import build_fact_spotify
from src.transform.youtube import build_fact_youtube
from src.validation import checks as validation
from src.validation import public_checks


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--spotify-dir", help="Folder containing Streaming_History_*.json (searched recursively). "
                                          "Default: $MDNA_SPOTIFY_DIR or data/raw/spotify")
    ap.add_argument("--youtube-dir", help="Takeout folder containing history/watch-history.json. "
                                          "Default: $MDNA_YOUTUBE_DIR or data/raw/youtube")
    ap.add_argument("--output-dir", help="Root to write data/processed/ into. Default: repo root")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    paths = resolve_paths(args.spotify_dir, args.youtube_dir, args.output_dir)

    # Extract
    sp_records = sp_extract.load_records(sp_extract.locate_files(paths.spotify_dir))
    watch_path, yt_base = yt_extract.locate_inputs(paths.youtube_dir)
    watch = yt_extract.load_watch_history(watch_path)
    library = yt_extract.load_saved_library(yt_base)
    vid_to_playlists, playlists, playlist_audit, playlist_bridge = yt_extract.load_playlists(yt_base)

    # Transform
    fact_spotify, known_artists = build_fact_spotify(sp_records)
    fact_youtube, _ = build_fact_youtube(watch, library, vid_to_playlists, known_artists)

    # Load
    conn = db.create_database(paths.db_path)
    for table, rows in (("FactSpotifyStreams", fact_spotify), ("FactYouTubeEvents", fact_youtube),
                        ("DimTime", dim_time()), ("DimSavedLibrary", list(library.values())),
                        ("DimPlaylist", playlists), ("BridgePlaylistTrack", playlist_bridge),
                        ("PlaylistAudit", playlist_audit), ("DimPlatform", PLATFORMS)):
        db.insert_rows(conn, table, rows)
    db.run_transformations(conn)
    tracks = conn.execute("SELECT norm_track_key, canonical_artist, featured_artists FROM DimTrack ORDER BY rowid")
    db.insert_rows(conn, "BridgeTrackArtist", bridge_track_artist(tracks.fetchall()))
    db.insert_rows(conn, "BridgePlayArtist", bridge_play_artist(conn))

    metrics = audit_metrics.compute(conn)
    audit_metrics.write(conn, metrics)
    conn.commit()
    public_marts.create_views(conn)
    conn.commit()
    for table in db.all_tables(conn):
        db.export_csv(conn, table, paths.processed_dir)
    public_files = public_marts.export(conn, paths.public_dir)

    # Validate
    results = validation.run_all(conn, {
        "spotify_rows": len(sp_records),
        "youtube_rows": len(watch),
        "library_rows": len(library),
        "playlist_csv_rows": sum(a["csv_rows"] for a in playlist_audit),
    })
    results += public_checks.run_all(conn, paths.public_dir, public_files)
    print(format_report(metrics, conn))
    print(validation.format_report(results))
    print("\n[database] %s" % paths.db_path.relative_to(paths.output_dir))
    print("[public]   %s (%d files)" % (paths.public_dir.relative_to(paths.output_dir), len(public_files)))
    conn.close()
    return 0 if all(c.ok for c in results) else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
