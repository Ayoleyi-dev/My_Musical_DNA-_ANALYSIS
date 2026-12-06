-- One row per normalised "artist::title" key seen in either platform's music rows.
INSERT INTO DimTrack (track_key, norm_track_key, track_title, canonical_artist, featured_artists,
                      genre_category, played_on_spotify, played_on_youtube, is_cross_platform_track)
SELECT ROW_NUMBER() OVER (ORDER BY norm_track_key),
       norm_track_key,
       MAX(track_title), MAX(canonical_artist), MAX(featured_artists), MAX(genre_category),
       MAX(on_spotify), MAX(on_youtube),
       CASE WHEN MAX(on_spotify) = 1 AND MAX(on_youtube) = 1 THEN 1 ELSE 0 END
FROM (
    SELECT norm_track_key, raw_track_name AS track_title, canonical_artist, featured_artists,
           genre_category, 1 AS on_spotify, 0 AS on_youtube
    FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0 AND norm_track_key <> ''
    UNION ALL
    SELECT norm_track_key, cleaned_title, canonical_artist, featured_artists,
           genre_category, 0, 1
    FROM FactYouTubeEvents WHERE is_music_event = 1 AND norm_track_key <> ''
)
GROUP BY norm_track_key;
