-- =============================================================================
-- MY MUSICAL DNA: CORE ANALYTICAL SQL QUERIES (CTEs, WINDOW FUNCTIONS, JOINS)
-- =============================================================================

-- Q1: True Artist Footprint Including Featured Credits (Juice WRLD Case Study)
SELECT
    CASE
        WHEN canonical_artist = 'Juice WRLD' THEN 'Primary Album Artist'
        WHEN has_juice_wrld_feature = 1 THEN 'Featured Artist Credit'
    END AS credit_role,
    COUNT(*) AS raw_events,
    SUM(is_qualified_play_30s) AS qualified_plays_30s,
    ROUND(SUM(ms_played) / 3600000.0, 2) AS listening_hours
FROM FactSpotifyStreams
WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
  AND (canonical_artist = 'Juice WRLD' OR has_juice_wrld_feature = 1)
GROUP BY 1;

-- Q2: Artist Concentration & Pareto Cumulative Share (Window Functions)
WITH ArtistPlays AS (
    SELECT
        canonical_artist,
        SUM(is_qualified_play_30s) AS qual_plays,
        SUM(ms_played) / 3600000.0 AS hours
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY canonical_artist
),
Ordered AS (
    SELECT
        canonical_artist,
        qual_plays,
        ROUND(hours, 2) AS hours,
        ROW_NUMBER() OVER (ORDER BY qual_plays DESC) AS artist_rank,
        ROUND(SUM(qual_plays) OVER (ORDER BY qual_plays DESC) * 100.0 / SUM(qual_plays) OVER (), 2) AS cumulative_play_share_pct
    FROM ArtistPlays
)
SELECT * FROM Ordered WHERE artist_rank <= 25;

-- Q3: Temporal Skip Behaviour by Time-of-Day Bucket
SELECT
    t.time_of_day_bucket,
    COUNT(*) AS total_music_events,
    SUM(s.is_qualified_play_30s) AS qualified_plays,
    ROUND(SUM(s.ms_played) / 3600000.0, 1) AS total_hours,
    ROUND(AVG(s.is_short_play_under_30s) * 100.0, 1) AS short_play_rate_pct,
    ROUND(AVG(s.is_explicit_skip) * 100.0, 1) AS explicit_skip_rate_pct
FROM FactSpotifyStreams s
JOIN DimTime t ON s.hour_wat = t.hour_wat
WHERE s.is_podcast = 0 AND s.is_timestamp_anomaly = 0
GROUP BY t.time_of_day_bucket
ORDER BY total_hours DESC;

-- Q4: Cross-Platform Migration Timeline (Spotify vs YouTube Music by Month)
WITH MonthlySp AS (
    SELECT month_wat, COUNT(*) AS sp_raw, SUM(is_qualified_play_30s) AS sp_qual, ROUND(SUM(ms_played)/3600000.0, 1) AS sp_hours
    FROM FactSpotifyStreams WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY month_wat
),
MonthlyYt AS (
    SELECT month_wat, SUM(is_music_event) AS yt_music_events, SUM(is_explicit_ytm) AS ytm_explicit_events
    FROM FactYouTubeEvents
    GROUP BY month_wat
)
SELECT
    COALESCE(s.month_wat, y.month_wat) AS month_wat,
    COALESCE(s.sp_qual, 0) AS spotify_qualified_plays,
    COALESCE(s.sp_hours, 0.0) AS spotify_hours,
    COALESCE(y.yt_music_events, 0) AS youtube_music_events
FROM MonthlySp s
FULL OUTER JOIN MonthlyYt y ON s.month_wat = y.month_wat
WHERE COALESCE(s.month_wat, y.month_wat) >= '2024-01'
ORDER BY 1;

-- Q5: Cross-Platform Track Overlap Top 25
SELECT
    d.track_title,
    d.canonical_artist,
    COUNT(DISTINCT s.stream_id) AS spotify_qualified_plays,
    COUNT(DISTINCT y.event_id) AS youtube_music_plays,
    COUNT(DISTINCT s.stream_id) + COUNT(DISTINCT y.event_id) AS combined_engagements
FROM DimTrack d
LEFT JOIN FactSpotifyStreams s ON d.norm_track_key = s.norm_track_key AND s.is_qualified_play_30s = 1
LEFT JOIN FactYouTubeEvents y ON d.norm_track_key = y.norm_track_key AND y.is_music_event = 1
WHERE d.is_cross_platform_track = 1
GROUP BY d.track_key, d.track_title, d.canonical_artist
ORDER BY combined_engagements DESC
LIMIT 25;
