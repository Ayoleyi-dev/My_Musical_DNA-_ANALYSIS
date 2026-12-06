-- RQ1: genre mix per year and platform. Genre is a rule-based label (see methodology).
-- activity_count is qualified plays on Spotify and music events on YouTube: compare shares, not counts.
SELECT year_wat, 'Spotify' AS platform, genre_category,
       SUM(is_qualified_play_30s)            AS activity_count,
       'qualified plays'                     AS activity_unit,
       ROUND(SUM(CASE WHEN is_qualified_play_30s = 1 THEN ms_played ELSE 0 END) / 3600000.0, 2) AS hours
FROM FactSpotifyStreams
WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
GROUP BY year_wat, genre_category
HAVING SUM(is_qualified_play_30s) > 0
UNION ALL
SELECT year_wat, 'YouTube', genre_category, COUNT(*), 'music events', NULL
FROM FactYouTubeEvents
WHERE is_music_event = 1 AND year_wat >= 2021
GROUP BY year_wat, genre_category
ORDER BY year_wat, platform, activity_count DESC
