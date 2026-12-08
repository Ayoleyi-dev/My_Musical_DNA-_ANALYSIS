# My Musical DNA

**An end-to-end analytics engineering project on 61,568 personal streaming records**: Spotify Extended Streaming History and Google Takeout (YouTube & YouTube Music), modelled as product telemetry to answer five research questions and inform a real hardware purchase.

`Python` · `SQLite` · `SQL (CTEs, window functions)` · `pandas` · `matplotlib` · `Jupyter` · `Power BI / DAX` · `pytest`

![Platform switching](reports/figures/fig11_platform_switching.png)

## Highlights

| | |
|---|---|
| **Records reconciled** | 34,992 Spotify + 26,576 YouTube rows, **0 unaccounted** |
| **Automated checks** | 43 pipeline checks (reconciliation, keys, privacy) + 52 tests |
| **Biggest surprise** | not one Spotify→YouTube migration but **7 alternating platform eras** |
| **Hidden footprint** | Juice WRLD: 95.9 h as lead artist **+ 39.3 h as a featured artist** = 135.2 h |
| **Decision** | Soundcore Liberty 4 Pro, picked from a nine-entry shortlist with the Liberty 5 as runner-up: the data favours its coaxial drivers (85% of mapped plays are rap, trap or drill); 9,427 next-button skips show controls on the earbuds matter (both skip with a pinch; swipe volume is a Liberty 4 Pro extra); LDAC is not the bottleneck on YouTube Music |

## Research questions and answers

| # | Question | Answer |
|---|---|---|
| RQ1 | How did taste evolve? | Usable history starts in 2023. Taste is concentrated (the top 10 artists take 31% of plays). Emo-trap grew from 7% to 25% of mapped plays, with a phonk wave in 2024–25 |
| RQ2 | What changed in the 2026 move to YouTube Music? | It was the 7th platform era. Spotify fell from 43.7 to 6.3 h/month, and 10 of the top 20 artists carried over |
| RQ3 | Loved vs merely played? | The most-played artists (Juice WRLD, iann dior, Young M.A) are skipped above the median. An affinity score ranks Trippie Redd, 41 and Polo G highest |
| RQ4 | When and where? | Phone-first (82% of hours on Android), daytime (19% late night), long sessions (61% of hours in sessions of 1 h+), 10.8% offline |
| RQ5 | Saved library vs playback? | 753 of 765 saved songs (98%) were played; 435 on both platforms |

Read the [executive summary](reports/executive_summary.md) or the full [analytical findings](reports/analytical_findings.md).

<table>
<tr>
<td><img src="reports/figures/fig04_artist_lead_vs_featured.png" alt="Lead vs featured hours"></td>
<td><img src="reports/figures/fig13_loved_vs_played.png" alt="Loved vs played"></td>
</tr>
<tr>
<td><img src="reports/figures/fig15_listening_heatmap.png" alt="Listening heatmap"></td>
<td><img src="reports/figures/fig14_library_vs_playback.png" alt="Library vs playback"></td>
</tr>
</table>

## Architecture

```
Spotify JSON ─┐                                   ┌─► data/processed/   (row-level, local only)
              ├─► src/extract ─► src/transform ─► SQLite star schema ─► sql/marts ─► data/public/  (aggregates, committed)
Takeout JSON ─┘    PII dropped    facts + bridges  (built from DDL)          │
                                                                              ├─► src/validation (43 checks, exit 1 on failure)
                                                                              └─► notebooks 01–05 ─► reports/figures, key_findings.csv
                                                                                                   └─► Power BI (dashboard/)
```

**Design choices worth noting**
- **Two fact tables, two grains.** Spotify rows have durations; YouTube rows only record that a page was opened. They share conformed dimensions but are never added together. Cross-platform charts use shares or an index against each platform's own peak.
- **Keep every row, flag instead of filter.** Podcasts, a 2010 clock-reset timestamp, ads, community posts and deleted videos are all kept and classified, so totals reconcile exactly.
- **The schema is the contract.** `sql/schema/01_create_star_schema.sql` creates every table, and the loader rejects column drift.
- **Numbers are computed, not typed.** Headline figures live in an `AuditMetrics` table, and the docs cite them.
- **Play-grain artist bridge.** Featured artists parsed from `(feat. …)` titles get their own bridge rows, which makes "lead vs featured" a simple join.
- **Privacy by construction.** PII is dropped at read time. Only aggregates and a 200-row de-identified sample are published, and validation fails the run if a non-music title, local path or IP reaches `data/public/`.

## Repository structure

```
run_pipeline.py              entrypoint: extract → transform → load → marts → validate
src/
  extract/                   Spotify + Takeout readers (search history/comments never opened)
  transform/                 normalisation, YouTube classifier, facts, dimensions, bridges
  load/                      DDL-driven SQLite loader, CSV export
  analytics/                 AuditMetrics, public marts, chart style
  validation/                reconciliation, key, FK, privacy and mart checks
sql/
  schema/                    star schema DDL (authoritative)
  transformations/           derived dimensions
  marts/                     public aggregate marts (also DB views)
  analysis/                  10 analytical queries (tested)
notebooks/                   01 audit · 02 Spotify · 03 YouTube · 04 cross-platform · 05 insights
data/public/                 committed aggregates + de-identified sample (see its README)
reports/                     executive summary, findings, figures, key_findings.csv
documentation/               data quality, dictionary, metrics, methodology, limitations
dashboard/                   rendered dashboard pages, Power BI build guide + DAX measures
tests/                       unit + end-to-end tests on synthetic data
```

## Reproduce it

**Explore the published results (no personal data needed)**

```bash
pip install -r requirements.txt
jupyter lab notebooks/        # notebooks read only data/public/
python -m src.analytics.dashboard   # re-render the seven dashboard pages
```

**Run the full pipeline on your own exports**

1. Request **Extended streaming history** from Spotify (Account → Privacy) and a **YouTube and YouTube Music** export from Google Takeout.
2. Unzip them into the project (both folders are git-ignored):
   ```
   data/raw/spotify/    <- the Spotify export folder
   data/raw/youtube/    <- the Takeout folder (contains "YouTube and YouTube Music")
   ```
   then run `python run_pipeline.py`. To keep the exports elsewhere, set `MDNA_SPOTIFY_DIR` / `MDNA_YOUTUBE_DIR`
   in `.env` (see `.env.example`), or pass the folders directly:
   ```bash
   python run_pipeline.py --spotify-dir PATH/TO/spotify --youtube-dir PATH/TO/takeout
   ```
3. Check that the run ends with `43 checks, 0 failed`, then run the notebooks.
4. Run `pytest` to execute the test suite. It uses synthetic data only.

The pipeline itself needs only the Python standard library (3.10+). The alias and genre maps in `src/transform/normalize.py` are curated for this listener; extend them for your own artists.

## Documentation

| Document | Contents |
|---|---|
| [Data quality report](documentation/data_quality_report.md) | full reconciliation, anomalies, corrections |
| [Data dictionary](documentation/data_dictionary.md) | every table and column, event classes |
| [Metric definitions](documentation/metric_definitions.md) | how each number is computed |
| [Methodology](documentation/methodology.md) | pipeline, design decisions, analysis methods |
| [Limitations](documentation/limitations.md) | what the data can and cannot support |
| [Power BI build guide](dashboard/powerbi_build_guide.md) · [DAX measures](dashboard/powerbi_dax_measures.md) | model, measures, expected values |

## Dashboard

Seven dashboard pages, rendered in Python from `data/public/` with `python -m src.analytics.dashboard` (output: [`dashboard/pages/`](dashboard/pages/)).

![Overview](dashboard/pages/01_overview.png)

| | |
|---|---|
| ![Taste evolution](dashboard/pages/02_taste_evolution.png) | ![Platform switching](dashboard/pages/03_platform_switching.png) |
| ![Loved vs played](dashboard/pages/04_loved_vs_played.png) | ![When and where](dashboard/pages/05_when_and_where.png) |
| ![Library](dashboard/pages/06_library.png) | ![Earbud verdict](dashboard/pages/07_earbud_verdict.png) |

The same seven pages can also be built as an interactive Power BI report from `data/processed/`. See the [build guide](dashboard/powerbi_build_guide.md) and [DAX measures](dashboard/powerbi_dax_measures.md).

## Privacy

Raw exports, the SQLite database and row-level tables never enter git (`.gitignore`). The committed `data/public/` folder contains only aggregates and a music-only sample with timestamps and playlist names removed, and every pipeline run re-checks it.
