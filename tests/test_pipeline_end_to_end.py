"""Run the whole pipeline on a tiny synthetic export and require every validation check to pass."""
import json
import sqlite3

import run_pipeline


def _write_fixtures(root):
    sp = root / "spotify"
    sp.mkdir()
    plays = [
        {"ts": "2024-03-01T20:00:00Z", "platform": "android", "ms_played": 200000, "ip_addr": "10.0.0.1",
         "master_metadata_track_name": "Song A (feat. Juice WRLD)", "master_metadata_album_artist_name": "Polo G",
         "master_metadata_album_album_name": "Album", "spotify_track_uri": "spotify:track:1",
         "reason_start": "clickrow", "reason_end": "trackdone", "shuffle": False, "skipped": False,
         "offline": False, "incognito_mode": False},
        {"ts": "2024-03-01T20:05:00Z", "platform": "windows", "ms_played": 5000,
         "master_metadata_track_name": "Song B", "master_metadata_album_artist_name": "Juice WRLD",
         "master_metadata_album_album_name": "Album 2", "reason_end": "fwdbtn", "skipped": True},
        {"ts": "2010-01-01T00:01:00Z", "platform": "android", "ms_played": 15000, "offline": True,
         "master_metadata_track_name": "Song C", "master_metadata_album_artist_name": "iann dior"},
        {"ts": "2024-03-02T08:00:00Z", "ms_played": 60000, "episode_name": "Some Song (Slowed)",
         "episode_show_name": "Uploader", "spotify_episode_uri": "spotify:episode:1"},
    ]
    (sp / "Streaming_History_Audio_2024.json").write_text(json.dumps(plays), encoding="utf-8")

    yt = root / "takeout" / "Takeout" / "YouTube and YouTube Music"
    (yt / "history").mkdir(parents=True)
    subs = [{"name": "Juice WRLD - Topic"}]
    vid = "https://music.youtube.com/watch?v=aaaaaaaaaaa"
    watch = [
        {"header": "YouTube Music", "title": "Watched Song B", "titleUrl": vid, "subtitles": subs,
         "time": "2024-03-03T10:00:00Z"},
        {"header": "YouTube Music", "title": "Watched " + vid, "titleUrl": vid, "time": "2024-03-03T10:05:00Z"},
        {"header": "YouTube", "title": "Viewed a post", "titleUrl": "https://www.youtube.com/post/X",
         "subtitles": [{"name": "Someone"}], "time": "2024-03-03T11:00:00Z"},
        {"header": "YouTube", "title": "Watched an ad", "titleUrl": "https://www.youtube.com/watch?v=bbbbbbbbbbb",
         "details": [{"name": "From Google Ads"}], "time": "2024-03-03T12:00:00Z"},
        {"header": "YouTube", "title": "Watched https://www.youtube.com/watch?v=ccccccccccc",
         "titleUrl": "https://www.youtube.com/watch?v=ccccccccccc", "time": "2020-10-04T12:00:00Z"},
        {"header": "YouTube", "title": "Watched Cooking show", "titleUrl": "https://www.youtube.com/watch?v=ddddddddddd",
         "subtitles": [{"name": "Chef"}], "time": "2024-03-04T12:00:00Z"},
    ]
    (yt / "history" / "watch-history.json").write_text(json.dumps(watch), encoding="utf-8")
    lib = yt / "music (library and uploads)"
    lib.mkdir()
    (lib / "music library songs.csv").write_text(
        "Video ID,Song Title,Album Title,Artist Name 1,Artist Name 2\n"
        "aaaaaaaaaaa,Song B,Album 2,Juice WRLD,Jarad Higgins\n", encoding="utf-8")
    (yt / "playlists").mkdir()
    (yt / "playlists" / "Favs videos.csv").write_text(
        "Video ID,Playlist video creation timestamp\naaaaaaaaaaa,2024-01-01T00:00:00+00:00\n", encoding="utf-8")
    return sp, root / "takeout"


def test_pipeline_runs_and_validates(tmp_path):
    sp, yt = _write_fixtures(tmp_path)
    out = tmp_path / "out"
    assert run_pipeline.main(["--spotify-dir", str(sp), "--youtube-dir", str(yt), "--output-dir", str(out)]) == 0

    conn = sqlite3.connect(out / "data" / "processed" / "musical_dna.db")
    q = lambda sql: conn.execute(sql).fetchone()[0]
    assert q("SELECT COUNT(*) FROM FactSpotifyStreams") == 4
    assert q("SELECT SUM(is_timestamp_anomaly) FROM FactSpotifyStreams") == 1
    assert q("SELECT SUM(is_disguised_music_podcast) FROM FactSpotifyStreams") == 1
    assert q("SELECT has_juice_wrld_feature FROM FactSpotifyStreams WHERE stream_id=1") == 1
    assert q("SELECT COUNT(DISTINCT event_classification) FROM FactYouTubeEvents") == 6
    assert q("SELECT SUM(is_music_event) FROM FactYouTubeEvents") == 2
    assert q("SELECT is_in_study_window FROM DimDate WHERE date_key='2020-10-04'") == 0
    assert (out / "data" / "processed" / "AuditMetrics.csv").exists()

    public = out / "data" / "public"
    assert (public / "mart_monthly_trend.csv").exists()
    assert (public / "sample_spotify_streams.csv").exists()
    assert q("SELECT COUNT(*) FROM mart_hour_weekday") == 168
    # The non-music YouTube title must never reach a public file.
    assert not any("Cooking show" in p.read_text(encoding="utf-8") for p in public.glob("*.csv"))

    # Every documented analytical query must run against the schema.
    sql = (run_pipeline.REPO_ROOT / "sql" / "analysis" / "02_analytical_queries.sql").read_text(encoding="utf-8")
    statements = [s for s in sql.split(";")
                  if any(line.strip() and not line.strip().startswith("--") for line in s.splitlines())]
    assert len(statements) >= 10
    for stmt in statements:
        conn.execute(stmt).fetchall()
