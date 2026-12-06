-- Spotify albums only (YouTube Takeout has no album metadata for playback events).
INSERT INTO DimAlbum (album_key, album_name, canonical_artist)
SELECT ROW_NUMBER() OVER (ORDER BY raw_album_name, canonical_artist), raw_album_name, canonical_artist
FROM FactSpotifyStreams
WHERE is_podcast = 0 AND raw_album_name IS NOT NULL
GROUP BY raw_album_name, canonical_artist;
