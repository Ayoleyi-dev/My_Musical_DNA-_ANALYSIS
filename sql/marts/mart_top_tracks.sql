-- RQ1/RQ3/RQ5: top 200 tracks by Spotify qualified plays + YouTube music events
-- (ranking only; the two counts stay in separate columns).
WITH sp AS (
    SELECT norm_track_key,
           COUNT(*)                     AS spotify_plays_all,
           SUM(is_qualified_play_30s)   AS spotify_qualified_plays,
           SUM(ms_played) / 3600000.0   AS spotify_hours,
           AVG(is_explicit_skip)        AS spotify_skip_rate,
           AVG(is_completed_trackdone)  AS spotify_completion_rate,
           MIN(month_wat)               AS spotify_first_month,
           MAX(month_wat)               AS spotify_last_month
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0 AND norm_track_key <> ''
    GROUP BY norm_track_key
),
yt AS (
    SELECT norm_track_key, COUNT(*) AS youtube_music_events
    FROM FactYouTubeEvents
    WHERE is_music_event = 1 AND norm_track_key <> ''
    GROUP BY norm_track_key
),
lib AS (SELECT DISTINCT norm_key FROM DimSavedLibrary)
SELECT t.track_title,
       t.canonical_artist,
       t.featured_artists,
       t.genre_category,
       COALESCE(sp.spotify_qualified_plays, 0)       AS spotify_qualified_plays,
       COALESCE(sp.spotify_plays_all, 0)             AS spotify_plays_all,
       ROUND(COALESCE(sp.spotify_hours, 0), 2)       AS spotify_hours,
       ROUND(sp.spotify_skip_rate, 4)                AS spotify_skip_rate,
       ROUND(sp.spotify_completion_rate, 4)          AS spotify_completion_rate,
       sp.spotify_first_month,
       sp.spotify_last_month,
       COALESCE(yt.youtube_music_events, 0)          AS youtube_music_events,
       CASE WHEN lib.norm_key IS NULL THEN 0 ELSE 1 END AS in_saved_library,
       t.is_cross_platform_track
FROM DimTrack t
LEFT JOIN sp  ON sp.norm_track_key = t.norm_track_key
LEFT JOIN yt  ON yt.norm_track_key = t.norm_track_key
LEFT JOIN lib ON lib.norm_key      = t.norm_track_key
ORDER BY COALESCE(sp.spotify_qualified_plays, 0) + COALESCE(yt.youtube_music_events, 0) DESC, t.norm_track_key
LIMIT 200
