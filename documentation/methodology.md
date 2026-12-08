# Methodology

## 1. Approach

Personal streaming exports are treated like product telemetry. Raw events go into a star schema, every row is reconciled, aggregate marts are built, and analysis runs only on those marts. The whole chain is one command:

```
python run_pipeline.py        # extract → transform → load → marts → validate
```

```
raw exports ──► src/extract ──► src/transform ──► SQLite (DDL-driven) ──► sql/transformations (dims)
   (local)        PII dropped     facts, bridges        │                         │
                                                         ▼                         ▼
                                            src/analytics/audit_metrics     sql/marts (views)
                                                         │                         │
                                                         └──► src/validation ◄─────┘
                                                                     │
                                         data/processed (local)  ◄───┴───►  data/public (committed)
                                                                                     │
                                                                       notebooks 01–05 → reports/
```

## 2. Sources

| Source | Rows | Coverage | Telemetry |
|---|---|---|---|
| Spotify Extended Streaming History (7 JSON files: 4 audio, 3 video) | 34,992 | Apr 2023 – Oct 2026 | duration, device, skip, shuffle, offline |
| Google Takeout `watch-history.json` | 26,576 | Jan 2021 – Nov 2026 (music from late 2023) | timestamp, title, channel. **No duration** |
| Saved music library CSV | 765 songs | snapshot | performer + writer credits |
| Playlist CSVs | 24 playlists, 3,557 items | snapshot | membership |

Search history, comments, live chats and channel data in the Takeout are never opened.

## 3. Key design decisions

**Separate fact grains.** Spotify rows are playback records with duration, while YouTube rows only say that a page was opened. They sit in separate fact tables linked through conformed dimensions. A YouTube event is never equated with a Spotify qualified play. Cross-platform comparisons use shares, or an index against each platform's own peak.

**Keep every row; flag, don't filter.** Podcasts, the timestamp anomaly, ads, community posts and deleted videos all stay in the facts with flags or a class. As a result the reconciliation is exact: raw rows = loaded rows, and every YouTube row has exactly one class.

**Timezone.** All timestamps are converted from UTC to WAT (UTC+1, no daylight saving) before dates and hours are derived.

**Schema as contract.** `sql/schema/01_create_star_schema.sql` creates every table. The loader rejects rows whose columns differ, so the documented schema and the database cannot drift apart.

**Numbers are computed, not typed.** Headline figures are written to `AuditMetrics` (and `reports/key_findings.csv` for notebook-level findings). Docs and dashboards cite those values.

## 4. Transformations

### Artist entity resolution
- A curated alias map converts legal names and spelling variants to stage names (`Jarad Higgins` → Juice WRLD, `Michael Olmo` → iann dior, `Divine Ikubor` → Rema).
- YouTube `Artist - Topic` channels are stripped to the artist name.
- In the saved library, only `Artist Name 1` is treated as the performer. `Artist Name 2..5` are songwriter/producer credits and are kept separately, so writers are not counted as performers.

### Featured artists
Credits are parsed from `(feat. …)`, `(ft. …)` and `(with …)` in square or round brackets, split on `,`, `&` and `and`, then canonicalised. `BridgePlayArtist` stores one `Primary` row per play and one `Featured` row per credited guest, which is what lets "Juice WRLD on someone else's track" be counted (39.30 h on top of 95.86 h as lead).

### Cross-platform track key
`norm_track_key = artist::title`, lower-cased, with `(feat. …)` and any `[…]` tag removed and punctuation collapsed. It matches the same song across Spotify, YouTube and the saved library.

### YouTube classification
Each watch-history entry is classified by a single, ordered rule set (`classify_event()` in `src/transform/youtube.py`, unit-tested):

1. YouTube Music header → stream (with metadata) or unavailable track (without).
2. Google Ads in `details` → ad impression.
3. `/post/` in the URL → community post.
4. No metadata and the title is a bare URL → deleted/private video (counted as music only if saved or in a music playlist).
5. Not a "Watched" entry, or no metadata → other activity.
6. Otherwise the music heuristic decides between standard music video and non-music video.

An earlier prototype also treated any title starting with `"Viewed "` as a post. Checking the URLs showed that all 4,149 such post rows really are `/post/` URLs, so the URL rule alone is used. A stricter evidence-based music rule (title matches a Spotify-played track, or the video is in a music playlist) was tested; it would add only 6 videos, so the heuristic was kept.

### Genre
Genre is rule-based: a curated artist → genre map, then keyword fallback (`phonk`, `slowed`, `unreleased`, `amapiano`, …). Artists outside the map fall into **"Melodic Rap / General Rotation"** (53% of Spotify qualified plays). Charts treat that label as *unmapped* and show genre shares among mapped plays only.

### Sessions
Spotify's `ts` is the end of a play, so a play's start is `ts − ms_played`. A new session starts when the gap between the previous end and the next start exceeds 30 minutes.

## 5. Analysis methods

| Question | Method | Where |
|---|---|---|
| RQ1 taste evolution | genre shares among mapped plays by year; artist concentration (top-N share, Pareto) | notebook 02, 03; SQL Q2 |
| RQ2 platform switching | activity indexed to each platform's peak; gaps-and-islands to find eras; artist share before vs after the 2026 switch | notebook 04; SQL Q6 |
| RQ3 loved vs played | volume × skip-rate quadrants (medians); composite affinity score from six percentile-ranked signals | notebook 04; SQL Q8 |
| RQ4 when/where | hour × weekday matrix, device split, offline share, session-length distribution | notebooks 02, 05; SQL Q3, Q10 |
| RQ5 library vs playback | match saved songs to playback by video id or track key | notebook 04; SQL Q9 |

## 6. Validation

`src/validation/checks.py` and `public_checks.py` run on every pipeline execution (43 checks), and the run exits non-zero if any fails:

- **Reconciliation:** loaded rows = raw rows for Spotify, YouTube, library and playlists; Spotify music + podcast + anomaly = total; qualified + short = music; every YouTube row has exactly one known class; every metadata-less row is explained.
- **Keys and integrity:** unique keys on every dimension and fact; every fact row joins to DimDate and DimTime.
- **Privacy:** no PII columns anywhere; no IP, e-mail or local-path values and no non-music YouTube title in `data/public/`; samples are music-only with timestamps blanked.
- **Mart reconciliation:** monthly, hour × weekday, session, library and class marts add back up to `AuditMetrics`.

`pytest` adds 52 tests: classifier rules (including a regression test for the "Viewed" mistake), normalisation helpers, privacy patterns, an end-to-end run on a synthetic export that also executes every query in `sql/analysis/`, a dashboard render, and a docs-sync check that every quoted headline number matches the pipeline output.

## 7. Reproducing with your own data

1. Request **Extended streaming history** from Spotify and a **YouTube and YouTube Music** Takeout from Google.
2. Unzip them into `data/raw/spotify/` and `data/raw/youtube/` (the defaults), or point `MDNA_SPOTIFY_DIR` / `MDNA_YOUTUBE_DIR` in `.env` at another location, or pass `--spotify-dir` / `--youtube-dir`.
3. `python run_pipeline.py`, then run the notebooks.

The curated alias and genre maps (`src/transform/normalize.py`) reflect this listener's artists; extend them for yours.
