-- Data quality: every watch-history row in exactly one class (counts only, no titles).
SELECT event_classification,
       COUNT(*)                                   AS events,
       SUM(is_music_event)                        AS music_events,
       SUM(is_missing_channel_metadata)           AS missing_metadata_events,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM FactYouTubeEvents), 4) AS share_of_rows
FROM FactYouTubeEvents
GROUP BY event_classification
ORDER BY event_classification
