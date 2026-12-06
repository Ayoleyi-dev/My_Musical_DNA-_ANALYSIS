-- Every date that appears in either fact table, so no fact row is orphaned.
-- is_in_study_window = 1 for 2021-01-01 onward. It is 0 for the Spotify clock-reset row
-- (2010-01-01) and the three earliest YouTube events (2020); time-series charts filter on it.
INSERT INTO DimDate (date_key, year_wat, month_wat, month_number, day_of_week, is_weekend, is_in_study_window)
SELECT DISTINCT date_key, year_wat, month_wat,
       CAST(SUBSTR(date_key, 6, 2) AS INTEGER),
       day_of_week,
       CASE WHEN day_of_week IN ('Saturday', 'Sunday') THEN 1 ELSE 0 END,
       CASE WHEN date_key >= '2021-01-01' THEN 1 ELSE 0 END
FROM (
    SELECT date_key, year_wat, month_wat, day_of_week FROM FactSpotifyStreams
    UNION
    SELECT date_key, year_wat, month_wat, day_of_week FROM FactYouTubeEvents
)
ORDER BY date_key;
