# Data dictionary

The authoritative schema is [`sql/schema/01_create_star_schema.sql`](../sql/schema/01_create_star_schema.sql). The pipeline creates every table from that file and rejects rows whose columns differ from it. All timestamps are converted from UTC to **WAT (UTC+1)** before dates and hours are derived.

**Where each table lives**

| Location | Contents | In git? |
|---|---|---|
| `data/processed/musical_dna.db` + one CSV per table | every table below (row-level) | **no** (personal data) |
| `data/public/` | aggregate marts + a 200-row de-identified sample | yes |

## Model overview

```
                 DimDate ──┐                ┌── DimTime
                           │                │
   DimSavedLibrary   FactSpotifyStreams  FactYouTubeEvents   DimPlaylist
          │            │        │          │        │             │
          │            └── BridgePlayArtist ┘        │   BridgePlaylistTrack
          │                     │                    │
          └──── (norm_key) ─── DimTrack ── BridgeTrackArtist
                                 DimArtist   DimAlbum   DimPlatform
```

The two facts have **different grains** and share only conformed dimensions (date, hour, artist, track). They are never unioned into one "plays" measure.

---

## Fact tables

### FactSpotifyStreams — one row per Spotify playback record (all rows kept)

| Column | Type | Description |
|---|---|---|
| `stream_id` | INTEGER PK | Surrogate key, in file order |
| `source_file` | TEXT | Export file name (`Streaming_History_Audio_2024.json` …) |
| `ts_utc` / `ts_wat` | TEXT | Play **end** time in UTC (as exported) / converted to WAT |
| `date_key` | TEXT FK → DimDate | `YYYY-MM-DD` in WAT |
| `year_wat`, `month_wat`, `day_of_week`, `hour_wat` | | Calendar parts in WAT; `hour_wat` FK → DimTime |
| `device_category` | TEXT | `Android Mobile` / `Windows Desktop`, from Spotify's `platform` field |
| `media_type` | TEXT | `Audio` or `Video`: which export file family the row came from |
| `raw_track_name`, `raw_artist_name`, `raw_album_name` | TEXT | As exported; episode/show names for podcasts |
| `canonical_artist` | TEXT | Album artist after alias resolution (e.g. `Jarad Higgins` → `Juice WRLD`) |
| `featured_artists` | TEXT | `; `-separated artists parsed from `(feat. …)` / `(with …)` |
| `has_juice_wrld_feature` | INTEGER 0/1 | Juice WRLD appears in `featured_artists` |
| `genre_category` | TEXT | Rule-based genre label (see methodology) |
| `spotify_track_uri` | TEXT | Public Spotify catalogue URI (track or episode) |
| `norm_track_key` | TEXT | `artist::title` match key, empty for podcasts |
| `ms_played`, `seconds_played` | INTEGER / REAL | Playback duration |
| `is_podcast` | 0/1 | Row is a podcast episode |
| `is_disguised_music_podcast` | 0/1 | Podcast "episode" that is actually a song (slowed/leaked upload) |
| `is_timestamp_anomaly` | 0/1 | Timestamp before 2020 (device clock reset); excluded from time series |
| `is_qualified_play_30s` | 0/1 | Music, valid timestamp, `ms_played ≥ 30 000` |
| `is_short_play_under_30s` | 0/1 | Music, valid timestamp, `ms_played < 30 000` |
| `is_explicit_skip` | 0/1 | Spotify `skipped = true` |
| `is_completed_trackdone` | 0/1 | `reason_end = 'trackdone'` |
| `shuffle_flag`, `offline_flag`, `incognito_flag` | 0/1 | Playback context flags |
| `reason_start`, `reason_end` | TEXT | Spotify's start/end reasons (`clickrow`, `fwdbtn`, …) |

Dropped at read time and never stored: `ip_addr`, `username`, `user_agent_decrypted`, `ip_addr_decrypted`, `conn_country`.

### FactYouTubeEvents — one row per `watch-history.json` entry (all rows kept)

| Column | Type | Description |
|---|---|---|
| `event_id` | INTEGER PK | Surrogate key, in file order |
| `ts_utc` / `ts_wat`, `date_key`, calendar parts | | As for Spotify (the event time) |
| `header_source` | TEXT | `YouTube` or `YouTube Music` |
| `title_prefix` | TEXT | First word of the title: `Watched`, `Viewed`, `Visited`, `Answered`, `Used` |
| `event_classification` | TEXT | Exactly one of the 8 classes below |
| `video_id` | TEXT | 11-character video id (or post id) parsed from the URL |
| `cleaned_title` | TEXT | Title without the prefix; replaced by the saved-library title where available |
| `raw_channel` | TEXT | Channel name from `subtitles` (empty when missing) |
| `canonical_artist` | TEXT | Resolved artist: saved library → `- Topic`/known channel → `Artist - Title` pattern |
| `featured_artists`, `genre_category`, `norm_track_key` | TEXT | As for Spotify; genre is `Non-Music Video` and key is empty for non-music rows |
| `is_music_event` | 0/1 | Counted as a music event (classes 1, 2, 7, and music-flagged class 6) |
| `is_explicit_ytm` | 0/1 | `header_source = 'YouTube Music'` |
| `is_deleted_or_private` | 0/1 | Title is a bare URL or "a video that has been removed" |
| `is_missing_channel_metadata` | 0/1 | No `subtitles` and not an ad |
| `is_music_related_post` | 0/1 | Community post that looks music-related. **Not** counted as a play |
| `is_unreleased_leak` | 0/1 | Title or playlist mentions unreleased/leak/session |
| `playlist_context` | TEXT | `; `-separated playlists containing the video (**personal: never published**) |
| `in_saved_library` | 0/1 | Video id is in the saved music library |

**Event classes** (`event_classification`)

| Class | Rule (evaluated in this order) | Music? |
|---|---|---|
| `1_YTM_Stream` | header = YouTube Music, has channel metadata | yes |
| `2_YTM_Unavailable_Track` | header = YouTube Music, no metadata (track removed) | yes |
| `3_Google_Ad_Impression` | `details` contains "From Google Ads" | no |
| `4_Community_Post_View` | URL contains `/post/` | no |
| `6_Deleted_Or_Private_Video` | no metadata and title is a URL / "removed" | only if saved or in a music playlist |
| `5_Other_Activity_No_Video` | prefix is not `Watched`, or no metadata | no |
| `7_Standard_Music_Video` | `Watched`, has channel, and passes the music heuristic | yes |
| `8_Standard_Non_Music_Video` | everything else | no |

Music heuristic for class 7: channel ends with `- Topic`, contains `VEVO`, is a known Spotify artist, the video is in the saved library, or the title contains music keywords (`official audio`, `lyrics`, `prod.`, `slowed`, …).

---

## Dimensions

| Table | Grain / key | Columns |
|---|---|---|
| **DimDate** | one row per date seen in either fact; `date_key` | `year_wat`, `month_wat`, `month_number`, `day_of_week`, `is_weekend`, `is_in_study_window` (1 from 2021-01-01; 0 for the 2010 anomaly and three 2020 events) |
| **DimTime** | 24 hours; `hour_wat` | `hour_label`, `time_of_day_bucket` (Morning 05–11, Afternoon 12–16, Evening 17–20, Late Night 21–04), `is_late_night_wat` (21:00–03:59) |
| **DimPlatform** | 4 rows; `platform_key` | `platform_name`, `device_type`, `has_duration_telemetry`, `has_skip_telemetry` |
| **DimArtist** | one row per canonical artist with music activity; `artist_key`, unique `canonical_artist` | `primary_genre` = the artist's most frequent genre label |
| **DimAlbum** | Spotify album × artist; `album_key` | `album_name`, `canonical_artist` |
| **DimTrack** | one row per `norm_track_key` seen in music rows | `track_title`, `canonical_artist`, `featured_artists`, `genre_category`, `played_on_spotify`, `played_on_youtube`, `is_cross_platform_track` |
| **DimSavedLibrary** | one row per saved song; `video_id` | `song_title`, `album_title`, `primary_artist_raw`, `primary_artist_canonical` (from `Artist Name 1`), `songwriter_credits` (`Artist Name 2..5`: writers/producers, **not** performers), `norm_key` |
| **DimPlaylist** | one row per playlist; `playlist_name` | `track_count`, `is_leak_playlist` |

## Bridges

| Table | Grain | Purpose |
|---|---|---|
| **BridgePlayArtist** | (platform, play_id, artist) | Play-level credits: one `Primary` row per music play/event plus one `Featured` row per parsed featured artist. Powers lead-vs-featured analysis on both platforms |
| **BridgeTrackArtist** | (track, artist, role) | Same idea at track grain, from DimTrack |
| **BridgePlaylistTrack** | playlist item | `playlist_name`, `video_id`, `added_timestamp` (84 within-playlist duplicates kept as exported) |

## Pipeline metadata

| Table | Contents |
|---|---|
| **AuditMetrics** | every headline number (`metric`, `value`, `text_value`, `note`); exported as `data/public/audit_metrics.csv` |
| **PlaylistAudit** | per-playlist CSV rows, rows with id, blank ids, duplicates |

## Public marts (`sql/marts/` → views in the DB → `data/public/*.csv`)

| Mart | Grain |
|---|---|
| `mart_monthly_trend` | month, continuous from 2021-01 |
| `mart_artist_engagement` | artist (≥ 25 Spotify qualified plays, ≥ 25 YouTube music events, or ≥ 5 saved songs) |
| `mart_artist_quarterly` | quarter × platform × lead artist (≥ 3 plays/events) |
| `mart_top_tracks` | top 200 tracks |
| `mart_hour_weekday` | 7 × 24 grid |
| `mart_device_context` | year × Spotify device |
| `mart_genre_by_year` | year × platform × genre |
| `mart_spotify_sessions` | session-length bucket × device |
| `mart_library_engagement` | saved-library primary artist + overall row |
| `mart_youtube_event_classes` | event class |

Column-level descriptions for the marts are in the header comment of each SQL file and in [`data/public/README.md`](../data/public/README.md).
