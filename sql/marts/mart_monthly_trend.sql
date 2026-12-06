-- RQ1/RQ2: monthly activity on each platform (study window, WAT months).
-- Spotify and YouTube use different units (qualified plays vs events) and are NOT summed.
-- Continuous month spine (no gaps) from the first to the last study-window month.
WITH RECURSIVE months(month_start) AS (
    SELECT (SELECT MIN(month_wat) FROM DimDate WHERE is_in_study_window = 1) || '-01'
    UNION ALL
    SELECT DATE(month_start, '+1 month') FROM months
    WHERE SUBSTR(DATE(month_start, '+1 month'), 1, 7) <= (SELECT MAX(month_wat) FROM DimDate WHERE is_in_study_window = 1)
),
spine AS (SELECT SUBSTR(month_start, 1, 7) AS month_wat FROM months),
sp AS (
    SELECT month_wat,
           COUNT(*)                                   AS spotify_plays_all,
           SUM(is_qualified_play_30s)                 AS spotify_qualified_plays,
           SUM(ms_played) / 3600000.0                 AS spotify_hours,
           AVG(is_short_play_under_30s)               AS spotify_short_play_rate,
           AVG(is_explicit_skip)                      AS spotify_skip_rate,
           COUNT(DISTINCT CASE WHEN is_qualified_play_30s = 1 THEN canonical_artist END) AS spotify_distinct_artists
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY month_wat
),
yt AS (
    SELECT month_wat,
           SUM(is_music_event)                                       AS youtube_music_events,
           SUM(event_classification = '1_YTM_Stream')                AS ytm_streams,
           SUM(event_classification = '2_YTM_Unavailable_Track')     AS ytm_unavailable_tracks,
           SUM(event_classification = '7_Standard_Music_Video')      AS youtube_standard_music_videos,
           COUNT(DISTINCT CASE WHEN is_music_event = 1 THEN canonical_artist END) AS youtube_distinct_artists
    FROM FactYouTubeEvents
    WHERE year_wat >= 2021
    GROUP BY month_wat
)
SELECT m.month_wat,
       COALESCE(sp.spotify_plays_all, 0)                     AS spotify_plays_all,
       COALESCE(sp.spotify_qualified_plays, 0)               AS spotify_qualified_plays,
       ROUND(COALESCE(sp.spotify_hours, 0), 2)               AS spotify_hours,
       ROUND(sp.spotify_short_play_rate, 4)                  AS spotify_short_play_rate,
       ROUND(sp.spotify_skip_rate, 4)                        AS spotify_skip_rate,
       COALESCE(sp.spotify_distinct_artists, 0)              AS spotify_distinct_artists,
       COALESCE(yt.youtube_music_events, 0)                  AS youtube_music_events,
       COALESCE(yt.ytm_streams, 0)                           AS ytm_streams,
       COALESCE(yt.ytm_unavailable_tracks, 0)                AS ytm_unavailable_tracks,
       COALESCE(yt.youtube_standard_music_videos, 0)         AS youtube_standard_music_videos,
       COALESCE(yt.youtube_distinct_artists, 0)              AS youtube_distinct_artists
FROM spine m
LEFT JOIN sp ON sp.month_wat = m.month_wat
LEFT JOIN yt ON yt.month_wat = m.month_wat
ORDER BY m.month_wat
