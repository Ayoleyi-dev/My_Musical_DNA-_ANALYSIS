-- RQ4: when listening happens. Full 7 x 24 grid in WAT, study window only.
WITH days(day_of_week, weekday_number) AS (
    VALUES ('Monday', 1), ('Tuesday', 2), ('Wednesday', 3), ('Thursday', 4),
           ('Friday', 5), ('Saturday', 6), ('Sunday', 7)
),
sp AS (
    SELECT day_of_week, hour_wat,
           COUNT(*)                    AS spotify_plays_all,
           SUM(is_qualified_play_30s)  AS spotify_qualified_plays,
           SUM(ms_played) / 3600000.0  AS spotify_hours,
           AVG(is_explicit_skip)       AS spotify_skip_rate,
           AVG(offline_flag)           AS spotify_offline_share
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    GROUP BY day_of_week, hour_wat
),
yt AS (
    SELECT day_of_week, hour_wat, SUM(is_music_event) AS youtube_music_events
    FROM FactYouTubeEvents
    WHERE year_wat >= 2021
    GROUP BY day_of_week, hour_wat
)
SELECT d.day_of_week, d.weekday_number, t.hour_wat, t.time_of_day_bucket,
       COALESCE(sp.spotify_plays_all, 0)         AS spotify_plays_all,
       COALESCE(sp.spotify_qualified_plays, 0)   AS spotify_qualified_plays,
       ROUND(COALESCE(sp.spotify_hours, 0), 2)   AS spotify_hours,
       ROUND(sp.spotify_skip_rate, 4)            AS spotify_skip_rate,
       ROUND(sp.spotify_offline_share, 4)        AS spotify_offline_share,
       COALESCE(yt.youtube_music_events, 0)      AS youtube_music_events
FROM days d
CROSS JOIN DimTime t
LEFT JOIN sp ON sp.day_of_week = d.day_of_week AND sp.hour_wat = t.hour_wat
LEFT JOIN yt ON yt.day_of_week = d.day_of_week AND yt.hour_wat = t.hour_wat
ORDER BY d.weekday_number, t.hour_wat
