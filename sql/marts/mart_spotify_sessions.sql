-- RQ4 (earbud battery/comfort): Spotify listening sessions.
-- A session breaks when more than 30 minutes pass between one play ending and the next
-- starting. Spotify's ts is the END of a play; start = end - ms_played.
-- Grain: one row per session-length bucket x device.
WITH p AS (
    SELECT stream_id, device_category, ms_played,
           julianday(ts_utc) AS end_jd,
           julianday(ts_utc) - ms_played / 86400000.0 AS start_jd
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
),
o AS (
    SELECT *, LAG(end_jd) OVER (ORDER BY end_jd, stream_id) AS prev_end FROM p
),
s AS (
    SELECT *, SUM(CASE WHEN prev_end IS NULL OR (start_jd - prev_end) * 1440 > 30 THEN 1 ELSE 0 END)
              OVER (ORDER BY end_jd, stream_id ROWS UNBOUNDED PRECEDING) AS session_id
    FROM o
),
sess AS (
    SELECT session_id,
           (MAX(end_jd) - MIN(start_jd)) * 1440 AS span_minutes,
           SUM(ms_played) / 3600000.0          AS listened_hours,
           COUNT(*)                            AS plays,
           CASE WHEN COUNT(DISTINCT device_category) > 1 THEN 'Mixed' ELSE MAX(device_category) END AS device_category
    FROM s GROUP BY session_id
),
b AS (
    SELECT *,
           CASE WHEN span_minutes < 15  THEN 1 WHEN span_minutes < 30  THEN 2
                WHEN span_minutes < 60  THEN 3 WHEN span_minutes < 120 THEN 4
                WHEN span_minutes < 180 THEN 5 WHEN span_minutes < 240 THEN 6 ELSE 7 END AS bucket_order
    FROM sess
)
SELECT bucket_order,
       CASE bucket_order WHEN 1 THEN '< 15 min' WHEN 2 THEN '15-30 min' WHEN 3 THEN '30-60 min'
                         WHEN 4 THEN '1-2 h' WHEN 5 THEN '2-3 h' WHEN 6 THEN '3-4 h' ELSE '4 h +' END AS session_length,
       device_category,
       COUNT(*)                           AS sessions,
       ROUND(SUM(listened_hours), 2)      AS listened_hours,
       ROUND(SUM(span_minutes) / 60.0, 2) AS span_hours,
       SUM(plays)                         AS plays
FROM b
GROUP BY bucket_order, device_category
ORDER BY bucket_order, device_category
