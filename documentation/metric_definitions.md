# Metric definitions

Every metric below is computed by the pipeline (`src/analytics/audit_metrics.py`, `sql/marts/`) or by notebook 05 (`reports/key_findings.csv`). Values quoted in the reports come from those files, never retyped.

## Base filters

| Name | Filter |
|---|---|
| **Valid Spotify music row** | `is_podcast = 0 AND is_timestamp_anomaly = 0` |
| **YouTube music event** | `is_music_event = 1` |
| **Study window** | `DimDate.is_in_study_window = 1` (dates from 2021-01-01) |

## Spotify

| Metric | Definition | Notes |
|---|---|---|
| Music plays | count of valid music rows | 34,934 |
| **Qualified play** | valid music row with `ms_played ≥ 30 000` | Spotify's own royalty threshold; 23,362 |
| Short play | valid music row with `ms_played < 30 000` | 11,572 |
| **Listening hours** | `SUM(ms_played) / 3 600 000` over valid music rows | includes short plays; 983.69 h |
| Qualified hours | same, qualified plays only | 961.22 h |
| Skip rate | `AVG(is_explicit_skip)` over valid music rows | Spotify's `skipped` flag; 45.3% |
| Short-play rate | `AVG(is_short_play_under_30s)` | 33.1% |
| Completion rate | `AVG(reason_end = 'trackdone')` | 48.5% |
| Shuffle / offline share | `AVG(shuffle_flag)`, `AVG(offline_flag)` | 37.8% / 10.8% |
| Android share | share of valid music **plays** on Android | 83.2% of plays (81.8% of **hours**, notebook 05) |
| Top-N play share | qualified plays of the N artists with most qualified plays ÷ all qualified plays | ranked by lead artist |

## Artist credit

| Metric | Definition |
|---|---|
| **Lead (primary) credit** | the play's `canonical_artist` (Spotify album artist after alias resolution) |
| **Featured credit** | the artist appears in `featured_artists`, parsed from `(feat. …)`, `(ft. …)`, `(with …)` in the track title, and is not the lead |
| Lead hours / featured hours | listening hours of plays with that credit; `BridgePlayArtist` holds one row per play per credited artist |
| Total credited hours | lead + featured hours. A play is counted once per artist, so an artist's total never double-counts |
| Juice WRLD share | (lead + featured hours) ÷ all music hours = 135.16 ÷ 983.69 = 13.7% |

## YouTube

| Metric | Definition | Notes |
|---|---|---|
| **Music event** | one watch-history row in class 1, 2 or 7 (or a deleted video evidenced as music) | 13,980. **Not** a play: Takeout has no duration |
| YouTube Music stream | class `1_YTM_Stream` | 13,711 |
| Rows without channel metadata | no `subtitles`, not an ad | 765 = 586 deleted + 145 YTM unavailable + 34 other |

## Cross-platform

| Metric | Definition |
|---|---|
| **Platform activity index** | a platform's monthly activity ÷ its own busiest month × 100 (Spotify: qualified plays; YouTube: music events). The only way the two are put on one axis |
| **Platform era** | run of consecutive months led by the same platform (higher index); months where both indices are < 5 are "low activity". 7 eras since July 2023 |
| Shared artist / shared track | appears in Spotify qualified plays **and** YouTube music events; tracks matched on `norm_track_key` |
| Artist share of platform-period | artist's activity ÷ platform total in that period (used to compare before/after a switch) |

## Loved vs played (RQ3)

| Metric | Definition |
|---|---|
| Quadrant | for artists with ≥ 100 lead plays: above/below the median of lead qualified plays × above/below the median skip rate. *Loved* = high volume, low skips |
| **Affinity score** | mean percentile rank (×100), among those artists, of six signals: completion rate, 1 − skip rate, minutes per play, Spotify active months, YouTube lead events, saved-library songs. A transparent heuristic, not a validated scale |

## Saved library (RQ5)

| Metric | Definition |
|---|---|
| Played on YouTube | a music event with the same `video_id` **or** the same `norm_track_key` |
| Played on Spotify | a qualified play with the same `norm_track_key` |
| Played share | played on either ÷ saved songs = 753 / 765 = 98.4% |

## Sessions (RQ4)

| Metric | Definition |
|---|---|
| Session | consecutive valid Spotify music plays where each play starts ≤ 30 min after the previous play ended (start = `ts − ms_played`) |
| Session span | first start to last end |
| Share of hours in 1 h+ sessions | listening hours in sessions spanning ≥ 60 min ÷ all hours = 61% |
