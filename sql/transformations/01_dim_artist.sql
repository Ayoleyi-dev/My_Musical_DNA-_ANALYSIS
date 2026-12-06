-- One row per canonical artist (Spotify music plays + YouTube music events).
-- primary_genre = the artist's most frequent genre label; ties broken alphabetically.
INSERT INTO DimArtist (artist_key, canonical_artist, primary_genre)
WITH src AS (
    SELECT canonical_artist, genre_category FROM FactSpotifyStreams
    WHERE is_podcast = 0 AND is_timestamp_anomaly = 0
    UNION ALL
    SELECT canonical_artist, genre_category FROM FactYouTubeEvents WHERE is_music_event = 1
),
counted AS (
    SELECT canonical_artist, genre_category, COUNT(*) AS n FROM src
    WHERE canonical_artist IS NOT NULL AND canonical_artist <> ''
    GROUP BY canonical_artist, genre_category
),
ranked AS (
    SELECT canonical_artist, genre_category,
           ROW_NUMBER() OVER (PARTITION BY canonical_artist ORDER BY n DESC, genre_category) AS rn
    FROM counted
)
SELECT ROW_NUMBER() OVER (ORDER BY canonical_artist), canonical_artist, genre_category
FROM ranked WHERE rn = 1;
