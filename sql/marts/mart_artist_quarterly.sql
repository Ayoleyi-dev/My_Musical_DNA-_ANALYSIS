-- RQ1/RQ2: lead-artist activity per calendar quarter and platform (study window).
-- activity_count = qualified plays (Spotify) or music events (YouTube); compare shares
-- within a platform-quarter, never raw counts across platforms.
-- Rows with fewer than 3 plays/events in a quarter are omitted (long tail, not analysed).
WITH acts AS (
    SELECT 'Spotify' AS platform, year_wat, month_wat, canonical_artist AS artist_name,
           is_qualified_play_30s AS activity
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    UNION ALL
    SELECT 'YouTube', year_wat, month_wat, canonical_artist, 1
    FROM FactYouTubeEvents
    WHERE is_music_event = 1 AND year_wat >= 2021
),
q AS (
    SELECT platform, artist_name,
           year_wat || '-Q' || ((CAST(SUBSTR(month_wat, 6, 2) AS INTEGER) - 1) / 3 + 1) AS quarter,
           activity
    FROM acts
),
totals AS (
    SELECT platform, quarter, SUM(activity) AS platform_quarter_total FROM q GROUP BY platform, quarter
)
SELECT q.quarter, q.platform, q.artist_name,
       SUM(q.activity) AS activity_count,
       t.platform_quarter_total,
       ROUND(SUM(q.activity) * 1.0 / NULLIF(t.platform_quarter_total, 0), 4) AS share_of_platform_quarter
FROM q JOIN totals t ON t.platform = q.platform AND t.quarter = q.quarter
GROUP BY q.quarter, q.platform, q.artist_name
HAVING SUM(q.activity) >= 3
ORDER BY q.quarter, q.platform, activity_count DESC, q.artist_name
