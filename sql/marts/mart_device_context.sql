-- RQ4: where listening happens (Spotify only: Takeout has no device field).
SELECT year_wat,
       device_category,
       COUNT(*)                                AS spotify_plays_all,
       SUM(is_qualified_play_30s)              AS spotify_qualified_plays,
       ROUND(SUM(ms_played) / 3600000.0, 2)    AS spotify_hours,
       ROUND(AVG(offline_flag), 4)             AS offline_share,
       ROUND(AVG(shuffle_flag), 4)             AS shuffle_share,
       ROUND(AVG(is_explicit_skip), 4)         AS skip_rate,
       ROUND(AVG(is_completed_trackdone), 4)   AS completion_rate,
       ROUND(AVG(media_type = 'Video'), 4)     AS video_share
FROM FactSpotifyStreams
WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
GROUP BY year_wat, device_category
ORDER BY year_wat, device_category
