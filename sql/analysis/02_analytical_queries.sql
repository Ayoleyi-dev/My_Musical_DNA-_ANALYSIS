-- =============================================================================
-- MY MUSICAL DNA - ANALYTICAL QUERIES (SQLite 3.39+)
-- Run against data/processed/musical_dna.db. Every statement is executed by
-- tests/test_pipeline_end_to_end.py, so syntax and table/column names stay valid.
-- Spotify plays and YouTube events are never summed together (different units).
-- =============================================================================

-- Q1 (RQ3): Juice WRLD's footprint as lead artist vs featured credit (Spotify)
SELECT
    CASE WHEN canonical_artist = 'Juice WRLD' THEN 'Primary Album Artist'
         ELSE 'Featured Artist Credit' END            AS credit_role,
    COUNT(*)                                          AS plays_all,
    SUM(is_qualified_play_30s)                        AS qualified_plays_30s,
    ROUND(SUM(ms_played) / 3600000.0, 2)              AS listening_hours
FROM FactSpotifyStreams
WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
  AND (canonical_artist = 'Juice WRLD' OR has_juice_wrld_feature = 1)
GROUP BY 1;

-- Q2 (RQ1/RQ3): artist concentration with a cumulative (Pareto) share
WITH ArtistPlays AS (
    SELECT canonical_artist,
           SUM(is_qualified_play_30s)  AS qual_plays,
           SUM(ms_played) / 3600000.0  AS hours
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY canonical_artist
),
Ordered AS (
    SELECT canonical_artist, qual_plays, ROUND(hours, 2) AS hours,
           ROW_NUMBER() OVER (ORDER BY qual_plays DESC) AS artist_rank,
           ROUND(SUM(qual_plays) OVER (ORDER BY qual_plays DESC ROWS UNBOUNDED PRECEDING) * 100.0
                 / SUM(qual_plays) OVER (), 2)      AS cumulative_play_share_pct
    FROM ArtistPlays
)
SELECT * FROM Ordered WHERE artist_rank <= 25;

-- Q3 (RQ4): skip behaviour by time-of-day bucket
SELECT t.time_of_day_bucket,
       COUNT(*)                                    AS plays_all,
       SUM(s.is_qualified_play_30s)                AS qualified_plays,
       ROUND(SUM(s.ms_played) / 3600000.0, 1)      AS total_hours,
       ROUND(AVG(s.is_short_play_under_30s) * 100.0, 1) AS short_play_rate_pct,
       ROUND(AVG(s.is_explicit_skip) * 100.0, 1)   AS explicit_skip_rate_pct
FROM FactSpotifyStreams s
JOIN DimTime t ON s.hour_wat = t.hour_wat
WHERE s.is_podcast = 0 AND s.is_timestamp_anomaly = 0
GROUP BY t.time_of_day_bucket
ORDER BY total_hours DESC;

-- Q4 (RQ2): monthly activity per platform, side by side (separate units)
WITH MonthlySp AS (
    SELECT month_wat, SUM(is_qualified_play_30s) AS sp_qual, ROUND(SUM(ms_played) / 3600000.0, 1) AS sp_hours
    FROM FactSpotifyStreams WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY month_wat
),
MonthlyYt AS (
    SELECT month_wat, SUM(is_music_event) AS yt_music_events
    FROM FactYouTubeEvents WHERE year_wat >= 2021
    GROUP BY month_wat
)
SELECT COALESCE(s.month_wat, y.month_wat)  AS month_wat,
       COALESCE(s.sp_qual, 0)              AS spotify_qualified_plays,
       COALESCE(s.sp_hours, 0.0)           AS spotify_hours,
       COALESCE(y.yt_music_events, 0)      AS youtube_music_events
FROM MonthlySp s
FULL OUTER JOIN MonthlyYt y ON s.month_wat = y.month_wat
WHERE COALESCE(s.month_wat, y.month_wat) >= '2023-01'
ORDER BY 1;

-- Q5 (RQ5): top cross-platform tracks
SELECT d.track_title, d.canonical_artist,
       COUNT(DISTINCT s.stream_id)  AS spotify_qualified_plays,
       COUNT(DISTINCT y.event_id)   AS youtube_music_events
FROM DimTrack d
LEFT JOIN FactSpotifyStreams s ON d.norm_track_key = s.norm_track_key AND s.is_qualified_play_30s = 1
LEFT JOIN FactYouTubeEvents  y ON d.norm_track_key = y.norm_track_key AND y.is_music_event = 1
WHERE d.is_cross_platform_track = 1
GROUP BY d.track_key, d.track_title, d.canonical_artist
ORDER BY spotify_qualified_plays + youtube_music_events DESC
LIMIT 25;

-- Q6 (RQ2): platform "eras" - which platform leads each month, indexed to its own peak,
-- then consecutive months with the same leader collapsed (gaps-and-islands).
WITH m AS (
    SELECT month_wat, spotify_qualified_plays AS sp, youtube_music_events AS yt
    FROM mart_monthly_trend WHERE month_wat >= '2023-07'
),
idx AS (
    SELECT month_wat,
           sp * 1.0 / MAX(sp) OVER () AS sp_idx,
           yt * 1.0 / MAX(yt) OVER () AS yt_idx
    FROM m
),
lead AS (
    SELECT month_wat,
           CASE WHEN MAX(sp_idx, yt_idx) < 0.05 THEN 'Low activity'
                WHEN sp_idx >= yt_idx THEN 'Spotify' ELSE 'YouTube Music' END AS leader
    FROM idx
),
islands AS (
    SELECT month_wat, leader,
           ROW_NUMBER() OVER (ORDER BY month_wat)
         - ROW_NUMBER() OVER (PARTITION BY leader ORDER BY month_wat) AS grp
    FROM lead
)
SELECT leader, MIN(month_wat) AS start_month, MAX(month_wat) AS end_month, COUNT(*) AS months
FROM islands
GROUP BY leader, grp
ORDER BY start_month;

-- Q7 (RQ3): lead vs featured hours for any artist via the play-grain bridge
SELECT b.artist_name,
       ROUND(SUM(CASE WHEN b.artist_role = 'Primary'  THEN s.ms_played ELSE 0 END) / 3600000.0, 2) AS lead_hours,
       ROUND(SUM(CASE WHEN b.artist_role = 'Featured' THEN s.ms_played ELSE 0 END) / 3600000.0, 2) AS featured_hours,
       ROUND(SUM(s.ms_played) / 3600000.0, 2)                                                       AS total_hours
FROM BridgePlayArtist b
JOIN FactSpotifyStreams s ON b.platform = 'Spotify' AND s.stream_id = b.play_id
GROUP BY b.artist_name
ORDER BY total_hours DESC
LIMIT 20;

-- Q8 (RQ3): loved vs merely played - quadrant by median volume and median skip rate
WITH a AS (
    SELECT artist_name, spotify_lead_qualified_plays AS plays, spotify_skip_rate AS skip
    FROM mart_artist_engagement WHERE spotify_lead_plays_all >= 100
),
ranked AS (
    SELECT *, PERCENT_RANK() OVER (ORDER BY plays) AS p_plays,
              PERCENT_RANK() OVER (ORDER BY skip)  AS p_skip
    FROM a
)
SELECT artist_name, plays, skip,
       CASE WHEN p_plays >= 0.5 AND p_skip <  0.5 THEN 'Loved'
            WHEN p_plays >= 0.5 AND p_skip >= 0.5 THEN 'Heavy rotation, often skipped'
            WHEN p_plays <  0.5 AND p_skip <  0.5 THEN 'Quiet favourite'
            ELSE 'Sampled' END AS quadrant
FROM ranked
ORDER BY plays DESC;

-- Q9 (RQ5): saved library vs playback, overall
SELECT * FROM mart_library_engagement WHERE artist_name = '(all saved songs)';

-- Q10 (RQ4): where the listening hours come from, by session length
SELECT session_length, SUM(sessions) AS sessions, ROUND(SUM(listened_hours), 1) AS listened_hours,
       ROUND(SUM(listened_hours) * 100.0 / (SELECT SUM(listened_hours) FROM mart_spotify_sessions), 1) AS pct_of_hours
FROM mart_spotify_sessions
GROUP BY bucket_order, session_length
ORDER BY bucket_order;
