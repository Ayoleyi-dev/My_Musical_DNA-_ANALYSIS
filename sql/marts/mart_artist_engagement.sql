-- RQ3: loved vs merely played. Lead-artist and featured-credit activity kept separate.
-- Rates are over all of the artist's lead-credit Spotify plays (including < 30 s).
-- Included: >= 25 Spotify qualified plays (lead + featured) OR >= 25 YouTube music events
-- OR >= 5 songs in the saved library.
WITH sp AS (
    SELECT b.artist_name,
           SUM(CASE WHEN b.artist_role = 'Primary'  THEN 1 ELSE 0 END)              AS lead_plays_all,
           SUM(CASE WHEN b.artist_role = 'Primary'  THEN s.is_qualified_play_30s ELSE 0 END) AS lead_qualified_plays,
           SUM(CASE WHEN b.artist_role = 'Primary'  THEN s.ms_played ELSE 0 END) / 3600000.0 AS lead_hours,
           AVG(CASE WHEN b.artist_role = 'Primary'  THEN s.is_explicit_skip END)        AS lead_skip_rate,
           AVG(CASE WHEN b.artist_role = 'Primary'  THEN s.is_short_play_under_30s END) AS lead_short_play_rate,
           AVG(CASE WHEN b.artist_role = 'Primary'  THEN s.is_completed_trackdone END)  AS lead_completion_rate,
           COUNT(DISTINCT CASE WHEN b.artist_role = 'Primary' AND s.is_qualified_play_30s = 1
                               THEN s.norm_track_key END)                              AS lead_distinct_tracks,
           SUM(CASE WHEN b.artist_role = 'Featured' THEN s.is_qualified_play_30s ELSE 0 END) AS featured_qualified_plays,
           SUM(CASE WHEN b.artist_role = 'Featured' THEN s.ms_played ELSE 0 END) / 3600000.0 AS featured_hours,
           COUNT(DISTINCT CASE WHEN s.is_qualified_play_30s = 1 THEN s.month_wat END)  AS spotify_active_months,
           MIN(s.month_wat) AS spotify_first_month,
           MAX(s.month_wat) AS spotify_last_month
    FROM BridgePlayArtist b
    JOIN FactSpotifyStreams s ON b.platform = 'Spotify' AND s.stream_id = b.play_id
    GROUP BY b.artist_name
),
yt AS (
    SELECT b.artist_name,
           SUM(CASE WHEN b.artist_role = 'Primary'  THEN 1 ELSE 0 END) AS youtube_lead_events,
           SUM(CASE WHEN b.artist_role = 'Featured' THEN 1 ELSE 0 END) AS youtube_featured_events,
           COUNT(DISTINCT y.month_wat)                                 AS youtube_active_months
    FROM BridgePlayArtist b
    JOIN FactYouTubeEvents y ON b.platform = 'YouTube' AND y.event_id = b.play_id
    GROUP BY b.artist_name
),
lib AS (
    SELECT primary_artist_canonical AS artist_name, COUNT(*) AS saved_library_songs
    FROM DimSavedLibrary GROUP BY primary_artist_canonical
),
artists AS (
    SELECT artist_name FROM sp UNION SELECT artist_name FROM yt UNION SELECT artist_name FROM lib
)
SELECT a.artist_name,
       d.primary_genre,
       COALESCE(sp.lead_qualified_plays, 0)                         AS spotify_lead_qualified_plays,
       ROUND(COALESCE(sp.lead_hours, 0), 2)                         AS spotify_lead_hours,
       COALESCE(sp.featured_qualified_plays, 0)                     AS spotify_featured_qualified_plays,
       ROUND(COALESCE(sp.featured_hours, 0), 2)                     AS spotify_featured_hours,
       ROUND(COALESCE(sp.lead_hours, 0) + COALESCE(sp.featured_hours, 0), 2) AS spotify_total_hours,
       COALESCE(sp.lead_plays_all, 0)                               AS spotify_lead_plays_all,
       ROUND(sp.lead_skip_rate, 4)                                  AS spotify_skip_rate,
       ROUND(sp.lead_short_play_rate, 4)                            AS spotify_short_play_rate,
       ROUND(sp.lead_completion_rate, 4)                            AS spotify_completion_rate,
       ROUND(sp.lead_hours * 60.0 / NULLIF(sp.lead_plays_all, 0), 2) AS spotify_minutes_per_play,
       COALESCE(sp.lead_distinct_tracks, 0)                         AS spotify_distinct_tracks,
       COALESCE(sp.spotify_active_months, 0)                        AS spotify_active_months,
       sp.spotify_first_month,
       sp.spotify_last_month,
       COALESCE(yt.youtube_lead_events, 0)                          AS youtube_lead_events,
       COALESCE(yt.youtube_featured_events, 0)                      AS youtube_featured_events,
       COALESCE(yt.youtube_active_months, 0)                        AS youtube_active_months,
       COALESCE(lib.saved_library_songs, 0)                         AS saved_library_songs
FROM artists a
LEFT JOIN sp  ON sp.artist_name  = a.artist_name
LEFT JOIN yt  ON yt.artist_name  = a.artist_name
LEFT JOIN lib ON lib.artist_name = a.artist_name
LEFT JOIN DimArtist d ON d.canonical_artist = a.artist_name
WHERE COALESCE(sp.lead_qualified_plays, 0) + COALESCE(sp.featured_qualified_plays, 0) >= 25
   OR COALESCE(yt.youtube_lead_events, 0) >= 25
   OR COALESCE(lib.saved_library_songs, 0) >= 5
ORDER BY spotify_total_hours DESC, youtube_lead_events DESC, a.artist_name
