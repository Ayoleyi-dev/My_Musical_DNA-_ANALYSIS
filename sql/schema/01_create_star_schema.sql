-- =============================================================================
-- MY MUSICAL DNA - STAR SCHEMA (SQLite)
-- Authoritative: src/load/sqlite.py creates every table from this file, and the
-- pipeline refuses to load a row whose columns differ from the ones declared here.
-- Column order here = column order in the exported CSVs.
-- Grain: FactSpotifyStreams = one Spotify play record; FactYouTubeEvents = one
-- watch-history entry. The two facts are never summed together: they share only
-- the conformed dimensions (date, hour, artist, track).
-- =============================================================================

-- ---------- Dimensions ----------

CREATE TABLE DimDate (
    date_key          TEXT PRIMARY KEY,       -- YYYY-MM-DD in WAT (UTC+1)
    year_wat          INTEGER NOT NULL,
    month_wat         TEXT NOT NULL,          -- YYYY-MM
    month_number      INTEGER NOT NULL,
    day_of_week       TEXT NOT NULL,
    is_weekend        INTEGER NOT NULL,
    is_in_study_window INTEGER NOT NULL       -- 1 from 2021-01-01; 0 = anomaly/pre-study dates
);

CREATE TABLE DimTime (
    hour_wat           INTEGER PRIMARY KEY,   -- 0..23 in WAT
    hour_label         TEXT NOT NULL,
    time_of_day_bucket TEXT NOT NULL,
    is_late_night_wat  INTEGER NOT NULL       -- 21:00-03:59
);

CREATE TABLE DimPlatform (
    platform_key           INTEGER PRIMARY KEY,
    platform_name          TEXT NOT NULL,
    device_type            TEXT NOT NULL,
    has_duration_telemetry INTEGER NOT NULL,
    has_skip_telemetry     INTEGER NOT NULL
);

CREATE TABLE DimArtist (
    artist_key        INTEGER PRIMARY KEY,
    canonical_artist  TEXT NOT NULL UNIQUE,
    primary_genre     TEXT
);

CREATE TABLE DimAlbum (
    album_key         INTEGER PRIMARY KEY,
    album_name        TEXT,
    canonical_artist  TEXT
);

CREATE TABLE DimTrack (
    track_key               INTEGER PRIMARY KEY,
    norm_track_key          TEXT NOT NULL UNIQUE,  -- "artist::title" match key across platforms
    track_title             TEXT,
    canonical_artist        TEXT,
    featured_artists        TEXT,
    genre_category          TEXT,
    played_on_spotify       INTEGER NOT NULL,
    played_on_youtube       INTEGER NOT NULL,
    is_cross_platform_track INTEGER NOT NULL
);

CREATE TABLE DimSavedLibrary (
    video_id                 TEXT PRIMARY KEY,
    song_title               TEXT,
    album_title              TEXT,
    primary_artist_raw       TEXT,
    primary_artist_canonical TEXT,
    songwriter_credits       TEXT,                 -- Artist Name 2..5: writers/producers, NOT performers
    norm_key                 TEXT
);

CREATE TABLE DimPlaylist (
    playlist_name     TEXT PRIMARY KEY,
    track_count       INTEGER NOT NULL,
    is_leak_playlist  INTEGER NOT NULL
);

-- ---------- Bridges ----------

CREATE TABLE BridgePlaylistTrack (
    playlist_name     TEXT NOT NULL REFERENCES DimPlaylist(playlist_name),
    video_id          TEXT NOT NULL,
    added_timestamp   TEXT
);

CREATE TABLE BridgeTrackArtist (
    bridge_id         INTEGER PRIMARY KEY,
    norm_track_key    TEXT NOT NULL REFERENCES DimTrack(norm_track_key),
    artist_name       TEXT NOT NULL,
    artist_role       TEXT NOT NULL            -- Primary | Featured
);

-- Play-grain artist credits: one Primary row per music play/event plus one Featured row
-- per artist parsed from "(feat. ...)"/"(with ...)". Covers valid Spotify music rows
-- (not podcast, not timestamp anomaly) and YouTube rows with is_music_event = 1.
CREATE TABLE BridgePlayArtist (
    platform          TEXT NOT NULL,           -- Spotify | YouTube
    play_id           INTEGER NOT NULL,        -- stream_id or event_id
    artist_name       TEXT NOT NULL,
    artist_role       TEXT NOT NULL,           -- Primary | Featured
    PRIMARY KEY (platform, play_id, artist_name)
);

-- ---------- Facts ----------

CREATE TABLE FactSpotifyStreams (
    stream_id                  INTEGER PRIMARY KEY,
    source_file                TEXT NOT NULL,
    ts_utc                     TEXT,
    ts_wat                     TEXT,
    date_key                   TEXT REFERENCES DimDate(date_key),
    year_wat                   INTEGER,
    month_wat                  TEXT,
    day_of_week                TEXT,
    hour_wat                   INTEGER REFERENCES DimTime(hour_wat),
    device_category            TEXT,
    media_type                 TEXT,                -- Audio | Video (source file family)
    raw_track_name             TEXT,
    raw_artist_name            TEXT,
    raw_album_name             TEXT,
    canonical_artist           TEXT,
    featured_artists           TEXT,
    has_juice_wrld_feature     INTEGER NOT NULL,
    genre_category             TEXT,
    spotify_track_uri          TEXT,
    norm_track_key             TEXT,
    ms_played                  INTEGER NOT NULL,
    seconds_played             REAL,
    is_podcast                 INTEGER NOT NULL,
    is_disguised_music_podcast INTEGER NOT NULL,
    is_timestamp_anomaly       INTEGER NOT NULL,    -- pre-2020 clock reset; excluded from time series
    is_qualified_play_30s      INTEGER NOT NULL,
    is_short_play_under_30s    INTEGER NOT NULL,
    is_explicit_skip           INTEGER NOT NULL,
    is_completed_trackdone     INTEGER NOT NULL,
    shuffle_flag               INTEGER NOT NULL,
    offline_flag               INTEGER NOT NULL,
    incognito_flag             INTEGER NOT NULL,
    reason_start               TEXT,
    reason_end                 TEXT
);

CREATE TABLE FactYouTubeEvents (
    event_id                    INTEGER PRIMARY KEY,
    ts_utc                      TEXT,
    ts_wat                      TEXT,
    date_key                    TEXT REFERENCES DimDate(date_key),
    year_wat                    INTEGER,
    month_wat                   TEXT,
    day_of_week                 TEXT,
    hour_wat                    INTEGER REFERENCES DimTime(hour_wat),
    header_source               TEXT,               -- YouTube | YouTube Music
    title_prefix                TEXT,               -- Watched | Viewed | Visited | ...
    event_classification        TEXT NOT NULL,      -- exactly one of the 8 classes in src/config.py
    video_id                    TEXT,
    cleaned_title               TEXT,
    raw_channel                 TEXT,
    canonical_artist            TEXT,
    featured_artists            TEXT,
    genre_category              TEXT,
    norm_track_key              TEXT,
    is_music_event              INTEGER NOT NULL,
    is_explicit_ytm             INTEGER NOT NULL,
    is_deleted_or_private       INTEGER NOT NULL,
    is_missing_channel_metadata INTEGER NOT NULL,
    is_music_related_post       INTEGER NOT NULL,   -- music-looking community post; NOT a play
    is_unreleased_leak          INTEGER NOT NULL,
    playlist_context            TEXT,
    in_saved_library            INTEGER NOT NULL
);

-- ---------- Pipeline metadata ----------

CREATE TABLE PlaylistAudit (
    playlist_name      TEXT PRIMARY KEY,
    csv_rows           INTEGER NOT NULL,
    rows_with_video_id INTEGER NOT NULL,
    blank_video_id     INTEGER NOT NULL,
    duplicate_video_id INTEGER NOT NULL
);

CREATE TABLE AuditMetrics (
    metric      TEXT PRIMARY KEY,
    value       REAL,
    text_value  TEXT,
    note        TEXT
);

-- ---------- Indexes (used by marts and Power BI relationships) ----------
CREATE INDEX ix_sp_norm   ON FactSpotifyStreams (norm_track_key);
CREATE INDEX ix_sp_date   ON FactSpotifyStreams (date_key);
CREATE INDEX ix_yt_norm   ON FactYouTubeEvents (norm_track_key);
CREATE INDEX ix_yt_vid    ON FactYouTubeEvents (video_id);
CREATE INDEX ix_yt_date   ON FactYouTubeEvents (date_key);
CREATE INDEX ix_bpa_artist ON BridgePlayArtist (artist_name);
