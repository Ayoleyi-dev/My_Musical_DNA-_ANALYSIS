# Power BI data model & DAX measures

Companion to [`powerbi_build_guide.md`](powerbi_build_guide.md). Source tables are the CSVs in `data/processed/` (local only; produced by `python run_pipeline.py`). The pre-aggregated `data/public/mart_*.csv` files can be added for fast summary visuals.

> **Validation status:** these measures follow the same definitions as `src/analytics/audit_metrics.py`. They have not been executed in Power BI from this repository. After building the model, check each measure against the **expected values** table in §5. Any mismatch points to a relationship or data-type issue.

## 1. Tables to load

| Load | From | Notes |
|---|---|---|
| `FactSpotifyStreams` | `data/processed/FactSpotifyStreams.csv` | change `date_key` to **Date** type |
| `FactYouTubeEvents` | `data/processed/FactYouTubeEvents.csv` | change `date_key` to **Date** type |
| `DimTime`, `DimTrack`, `DimArtist`, `DimSavedLibrary`, `DimPlatform` | matching CSVs | |
| `BridgeSpotifyArtist` | `BridgePlayArtist.csv`, Power Query filter `platform = "Spotify"` | |
| `BridgeYouTubeArtist` | `BridgePlayArtist.csv` (reference the query), filter `platform = "YouTube"` | |
| `Calendar` | DAX (below) | replaces `DimDate` in the model |

**Why a DAX calendar instead of `DimDate`?** `DimDate` only contains dates that have activity, and Power BI's *Mark as date table* requires a contiguous range. Create:

```dax
Calendar =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2021, 1, 1 ), DATE ( 2026, 11, 30 ) ),
    "Year", YEAR ( [Date] ),
    "Month", FORMAT ( [Date], "YYYY-MM" ),
    "Month Number", MONTH ( [Date] ),
    "Quarter", YEAR ( [Date] ) & "-Q" & QUARTER ( [Date] ),
    "Weekday", FORMAT ( [Date], "ddd" ),
    "Weekday Number", WEEKDAY ( [Date], 2 ),
    "Is Weekend", IF ( WEEKDAY ( [Date], 2 ) > 5, 1, 0 )
)
```

Mark it as the date table on `[Date]`. Sort `Weekday` by `Weekday Number`. Rows outside the window (the 2010 clock-reset play and three 2020 YouTube events) have no calendar match, which is intended: none of them are music plays.

## 2. Relationships

| From (1) | To (*) | Direction |
|---|---|---|
| `Calendar[Date]` | `FactSpotifyStreams[date_key]` | single |
| `Calendar[Date]` | `FactYouTubeEvents[date_key]` | single |
| `DimTime[hour_wat]` | `FactSpotifyStreams[hour_wat]` | single |
| `DimTime[hour_wat]` | `FactYouTubeEvents[hour_wat]` | single |
| `DimTrack[norm_track_key]` | `FactSpotifyStreams[norm_track_key]` | single |
| `DimTrack[norm_track_key]` | `FactYouTubeEvents[norm_track_key]` | single |
| `FactSpotifyStreams[stream_id]` | `BridgeSpotifyArtist[play_id]` | single |
| `FactYouTubeEvents[event_id]` | `BridgeYouTubeArtist[play_id]` | single |
| `DimArtist[canonical_artist]` | `BridgeSpotifyArtist[artist_name]` | single |
| `DimArtist[canonical_artist]` | `BridgeYouTubeArtist[artist_name]` | single |

**Do not** relate `DimArtist` directly to the fact tables. Artist filtering goes through the bridges, which carry both lead (`Primary`) and `Featured` credits. A direct link would create an ambiguous second path. The artist measures below enable the bridge→fact direction only inside `CALCULATE` with `CROSSFILTER`.

`DimSavedLibrary` stays unrelated and is matched with `TREATAS` (§3.5).

## 3. Measures (create a `_Measures` table)

### 3.1 Spotify core

```dax
Spotify Music Plays =
CALCULATE (
    COUNTROWS ( FactSpotifyStreams ),
    FactSpotifyStreams[is_podcast] = 0,
    FactSpotifyStreams[is_timestamp_anomaly] = 0
)

Spotify Qualified Plays =
SUM ( FactSpotifyStreams[is_qualified_play_30s] )   -- flag already excludes podcasts and the anomaly

Spotify Hours =
CALCULATE (
    DIVIDE ( SUM ( FactSpotifyStreams[ms_played] ), 3600000 ),
    FactSpotifyStreams[is_podcast] = 0,
    FactSpotifyStreams[is_timestamp_anomaly] = 0
)

Spotify Skip Rate =
DIVIDE (
    CALCULATE ( SUM ( FactSpotifyStreams[is_explicit_skip] ),
                FactSpotifyStreams[is_podcast] = 0, FactSpotifyStreams[is_timestamp_anomaly] = 0 ),
    [Spotify Music Plays]
)

Spotify Short-Play Rate =
DIVIDE ( SUM ( FactSpotifyStreams[is_short_play_under_30s] ), [Spotify Music Plays] )

Spotify Completion Rate =
DIVIDE (
    CALCULATE ( SUM ( FactSpotifyStreams[is_completed_trackdone] ),
                FactSpotifyStreams[is_podcast] = 0, FactSpotifyStreams[is_timestamp_anomaly] = 0 ),
    [Spotify Music Plays]
)

Spotify Offline Share =
DIVIDE (
    CALCULATE ( SUM ( FactSpotifyStreams[offline_flag] ),
                FactSpotifyStreams[is_podcast] = 0, FactSpotifyStreams[is_timestamp_anomaly] = 0 ),
    [Spotify Music Plays]
)

Spotify Shuffle Share =
DIVIDE (
    CALCULATE ( SUM ( FactSpotifyStreams[shuffle_flag] ),
                FactSpotifyStreams[is_podcast] = 0, FactSpotifyStreams[is_timestamp_anomaly] = 0 ),
    [Spotify Music Plays]
)

Android Share of Hours =
DIVIDE (
    CALCULATE ( [Spotify Hours], FactSpotifyStreams[device_category] = "Android Mobile" ),
    CALCULATE ( [Spotify Hours], REMOVEFILTERS ( FactSpotifyStreams[device_category] ) )
)
```

### 3.2 YouTube core (events, never hours)

```dax
YouTube Music Events =
CALCULATE ( COUNTROWS ( FactYouTubeEvents ), FactYouTubeEvents[is_music_event] = 1 )

YouTube Music Streams (YTM) =
CALCULATE ( COUNTROWS ( FactYouTubeEvents ), FactYouTubeEvents[event_classification] = "1_YTM_Stream" )

YouTube History Rows =
COUNTROWS ( FactYouTubeEvents )

YouTube Music Share of History =
DIVIDE ( [YouTube Music Events], [YouTube History Rows] )
```

There is deliberately **no** measure that adds Spotify plays to YouTube events.

### 3.3 Artist credits (lead vs featured, via the bridges)

```dax
Spotify Lead Hours =
CALCULATE (
    [Spotify Hours],
    BridgeSpotifyArtist[artist_role] = "Primary",
    CROSSFILTER ( BridgeSpotifyArtist[play_id], FactSpotifyStreams[stream_id], BOTH )
)

Spotify Featured Hours =
CALCULATE (
    [Spotify Hours],
    BridgeSpotifyArtist[artist_role] = "Featured",
    CROSSFILTER ( BridgeSpotifyArtist[play_id], FactSpotifyStreams[stream_id], BOTH )
)

Spotify Credited Hours =        -- lead + featured; a play counts once per artist
[Spotify Lead Hours] + [Spotify Featured Hours]

Spotify Lead Qualified Plays =
CALCULATE (
    [Spotify Qualified Plays],
    BridgeSpotifyArtist[artist_role] = "Primary",
    CROSSFILTER ( BridgeSpotifyArtist[play_id], FactSpotifyStreams[stream_id], BOTH )
)

Spotify Lead Skip Rate =
CALCULATE (
    [Spotify Skip Rate],
    BridgeSpotifyArtist[artist_role] = "Primary",
    CROSSFILTER ( BridgeSpotifyArtist[play_id], FactSpotifyStreams[stream_id], BOTH )
)

Featured Share of Hours =
DIVIDE ( [Spotify Featured Hours], [Spotify Credited Hours] )

YouTube Lead Events =
CALCULATE (
    [YouTube Music Events],
    BridgeYouTubeArtist[artist_role] = "Primary",
    CROSSFILTER ( BridgeYouTubeArtist[play_id], FactYouTubeEvents[event_id], BOTH )
)
```

With no artist selected, `Spotify Lead Hours` equals `Spotify Hours`, because every music play has exactly one Primary row.

### 3.4 Platform switching

```dax
Spotify Activity Index =
VAR PeakMonth =
    MAXX ( ALL ( Calendar[Month] ), CALCULATE ( [Spotify Qualified Plays] ) )
RETURN DIVIDE ( [Spotify Qualified Plays], PeakMonth ) * 100

YouTube Activity Index =
VAR PeakMonth =
    MAXX ( ALL ( Calendar[Month] ), CALCULATE ( [YouTube Music Events] ) )
RETURN DIVIDE ( [YouTube Music Events], PeakMonth ) * 100

Leading Platform =
VAR s = [Spotify Activity Index]
VAR y = [YouTube Activity Index]
RETURN
    SWITCH ( TRUE (),
        MAX ( s, y ) < 5, "Low activity",
        s >= y, "Spotify",
        "YouTube Music" )
```

Plot both indices on one line chart by `Calendar[Month]`. Both are 0–100, so they share an axis honestly. Use `Leading Platform` for a background or colour band.

### 3.5 Saved library vs playback

```dax
Saved Songs =
COUNTROWS ( DimSavedLibrary )

Saved Songs Played on Spotify =
SUMX (
    DimSavedLibrary,
    IF (
        CALCULATE (
            [Spotify Qualified Plays],
            TREATAS ( VALUES ( DimSavedLibrary[norm_key] ), FactSpotifyStreams[norm_track_key] )
        ) > 0, 1 )
)

Saved Songs Played on YouTube =
SUMX (
    DimSavedLibrary,
    VAR ByVideo =
        CALCULATE ( [YouTube Music Events],
                    TREATAS ( VALUES ( DimSavedLibrary[video_id] ), FactYouTubeEvents[video_id] ) )
    VAR ByTitle =
        CALCULATE ( [YouTube Music Events],
                    TREATAS ( VALUES ( DimSavedLibrary[norm_key] ), FactYouTubeEvents[norm_track_key] ) )
    RETURN IF ( ByVideo + ByTitle > 0, 1 )
)

Saved Songs Played Either =
SUMX (
    DimSavedLibrary,
    VAR Sp = CALCULATE ( [Spotify Qualified Plays],
                 TREATAS ( VALUES ( DimSavedLibrary[norm_key] ), FactSpotifyStreams[norm_track_key] ) )
    VAR YtV = CALCULATE ( [YouTube Music Events],
                 TREATAS ( VALUES ( DimSavedLibrary[video_id] ), FactYouTubeEvents[video_id] ) )
    VAR YtT = CALCULATE ( [YouTube Music Events],
                 TREATAS ( VALUES ( DimSavedLibrary[norm_key] ), FactYouTubeEvents[norm_track_key] ) )
    RETURN IF ( Sp + YtV + YtT > 0, 1 )
)

Library Played Share =
DIVIDE ( [Saved Songs Played Either], [Saved Songs] )
```

### 3.6 Cross-platform tracks

```dax
Cross-Platform Tracks =
CALCULATE ( COUNTROWS ( DimTrack ), DimTrack[is_cross_platform_track] = 1 )
```

This uses DimTrack's flag (any Spotify music play, including < 30 s). The pipeline's `overlap_shared_tracks` metric counts qualified plays only, so it is smaller (see §5).

## 4. Formatting

| Measure type | Format |
|---|---|
| Hours | `#,0.0` |
| Plays / events | `#,0` |
| Rates and shares | `0.0%` |
| Index | `0` |

Colours: Spotify `#257de0`, YouTube `#f47230`, both/overlap `#00b894`, other `#b4b4b4`, the same palette as the report figures.

## 5. Expected values (whole dataset, no slicers)

| Measure | Expected | Source |
|---|---|---|
| Spotify Music Plays | 34,934 | `sp_music_rows` |
| Spotify Qualified Plays | 23,362 | `sp_qualified_plays` |
| Spotify Hours | 983.7 | `sp_hours_all` |
| Spotify Skip Rate | 45.3% | `sp_explicit_skip_rate` |
| Spotify Short-Play Rate | 33.1% | `sp_short_play_rate` |
| Spotify Completion Rate | 48.5% | `sp_completion_rate` |
| Spotify Offline Share | 10.8% | `sp_offline_share` |
| Spotify Shuffle Share | 37.8% | `sp_shuffle_share` |
| Android Share of Hours | 81.8% | `key_findings.csv` |
| YouTube Music Events | 13,980 | `yt_music_events` |
| YouTube Music Streams (YTM) | 13,711 | `yt_class|1_YTM_Stream` |
| YouTube History Rows | 26,576 | `yt_rows_total` |
| Spotify Lead Hours, artist = Juice WRLD | 95.9 | `jw_lead_hours` |
| Spotify Featured Hours, artist = Juice WRLD | 39.3 | `jw_feat_hours` |
| Spotify Credited Hours, artist = Juice WRLD | 135.2 | `jw_combined_hours` |
| YouTube Lead Events, artist = Juice WRLD | 1,326 | `mart_artist_engagement` |
| Saved Songs | 765 | `lib_total` |
| Saved Songs Played on Spotify | 466 | `lib_played_spotify` |
| Saved Songs Played on YouTube | 722 | `lib_played_youtube` |
| Saved Songs Played Either | 753 | `lib_played_either` |
| Cross-Platform Tracks | 1,336 | DimTrack flag (qualified-only overlap = 1,161) |
| Spotify Activity Index, May 2025 | 100 | peak Spotify month |
| YouTube Activity Index, Oct 2026 | 100 | peak YouTube month |
