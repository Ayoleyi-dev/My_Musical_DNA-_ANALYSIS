-- RQ5: saved YouTube Music library vs observed playback, per primary artist plus an overall row.
-- "Played on YouTube" = a music event with the same video id or track key;
-- "played on Spotify" = a qualified (>= 30 s) play with the same track key.
WITH lib AS (
    SELECT l.primary_artist_canonical AS artist_name,
           (EXISTS (SELECT 1 FROM FactYouTubeEvents y WHERE y.is_music_event = 1 AND y.video_id = l.video_id)
            OR EXISTS (SELECT 1 FROM FactYouTubeEvents y WHERE y.is_music_event = 1 AND y.norm_track_key = l.norm_key)) AS on_yt,
           EXISTS (SELECT 1 FROM FactSpotifyStreams s WHERE s.is_qualified_play_30s = 1 AND s.norm_track_key = l.norm_key) AS on_sp
    FROM DimSavedLibrary l
),
agg AS (
    SELECT artist_name, 0 AS sort_group,
           COUNT(*) AS saved_songs, SUM(on_yt) AS played_on_youtube, SUM(on_sp) AS played_on_spotify,
           SUM(on_yt OR on_sp) AS played_either, SUM(on_yt AND on_sp) AS played_both,
           SUM(NOT on_yt AND NOT on_sp) AS never_observed
    FROM lib GROUP BY artist_name
    UNION ALL
    SELECT '(all saved songs)', -1, COUNT(*), SUM(on_yt), SUM(on_sp), SUM(on_yt OR on_sp),
           SUM(on_yt AND on_sp), SUM(NOT on_yt AND NOT on_sp)
    FROM lib
)
SELECT artist_name, saved_songs, played_on_youtube, played_on_spotify, played_either, played_both,
       never_observed, ROUND(played_either * 1.0 / saved_songs, 4) AS played_share
FROM agg
ORDER BY sort_group, saved_songs DESC, artist_name
