INSERT INTO DimDate (date_key, year_wat, month_wat, month_number, day_of_week, is_weekend)
SELECT DISTINCT date_key, year_wat, month_wat,
       CAST(SUBSTR(date_key, 6, 2) AS INTEGER),
       day_of_week,
       CASE WHEN day_of_week IN ('Saturday', 'Sunday') THEN 1 ELSE 0 END
FROM (
    SELECT date_key, year_wat, month_wat, day_of_week FROM FactSpotifyStreams WHERE is_timestamp_anomaly = 0
    UNION
    SELECT date_key, year_wat, month_wat, day_of_week FROM FactYouTubeEvents
)
WHERE date_key >= '2021-01-01'
ORDER BY date_key;
