# Power BI build guide: `My_Musical_DNA.pbix`

A static version of these seven pages is already generated in Python (`python -m src.analytics.dashboard` → `dashboard/pages/`). This guide is for building the same pages as an interactive Power BI report.

Step-by-step assembly of the dashboard from the pipeline output. The model and every measure are in [`powerbi_dax_measures.md`](powerbi_dax_measures.md). The `.pbix` file stays local (`*.pbix` is git-ignored because it embeds the row-level data); only screenshots are committed.

## 0. Prerequisites
1. Run `python run_pipeline.py` and confirm the output ends with `0 failed`.
2. Power BI Desktop (any 2024+ release).

## 1. Get data
1. **Get data → Text/CSV** for each file listed in §1 of the measures guide, from `data/processed/`.
2. In **Power Query**:
   - `FactSpotifyStreams[date_key]` and `FactYouTubeEvents[date_key]` → type **Date**.
   - `BridgePlayArtist` → right-click **Reference** twice. Filter one to `platform = "Spotify"` (rename `BridgeSpotifyArtist`) and the other to `"YouTube"` (rename `BridgeYouTubeArtist`). Disable load on the original.
   - Keep text columns such as `artist_name`, `canonical_artist`, `norm_track_key` and `video_id` as **Text**. (An artist named `41` must not become a number.)
3. **Close & Apply.**

## 2. Model
1. **Modeling → New table**: paste the `Calendar` DAX, then **Mark as date table** on `Calendar[Date]`.
2. Create the relationships in §2 of the measures guide (all single direction). Delete any relationships Power BI auto-detects between `DimArtist` and the facts.
3. Create a blank table `_Measures` and paste the measures from §3. Apply the formats from §4.
4. **Validate:** put each measure in a card with no slicers and compare against §5. Fix any mismatch before building pages.

## 3. Report pages

Use a 16:9 canvas, white background, one title per page, and slicers in a single row across the top (`Calendar[Year]`, and `DimArtist[canonical_artist]` where relevant). Colours: Spotify `#257de0`, YouTube `#f47230`, overlap `#00b894`, other `#b4b4b4`.

| # | Page | Visuals | Answers |
|---|---|---|---|
| 1 | **Overview** | KPI cards: Spotify Hours, Spotify Qualified Plays, YouTube Music Events, Library Played Share, Android Share of Hours. A small multiples line chart of the two activity indices by month | headline numbers |
| 2 | **Taste evolution** | 100% stacked bar of `genre_category` by `Calendar[Year]` (filter out `Melodic Rap / General Rotation`, the unmapped fallback). Bar chart of top 15 artists by Spotify Credited Hours | RQ1 |
| 3 | **Platform switching** | Line chart: Spotify Activity Index and YouTube Activity Index by `Calendar[Month]` on one 0–100 axis. Table of months with `Leading Platform` | RQ2 |
| 4 | **Loved vs played** | Scatter: x = Spotify Lead Qualified Plays (log axis), y = Spotify Lead Skip Rate, details = `DimArtist[canonical_artist]`, filtered to artists with ≥ 100 plays, with average lines. Stacked bar: Spotify Lead Hours + Spotify Featured Hours by artist | RQ3 |
| 5 | **When & where** | Matrix heatmap: rows `Calendar[Weekday]`, columns `DimTime[hour_wat]`, value Spotify Hours with background-colour conditional formatting (white → `#0e3d7e`). Stacked column of Spotify Hours by year × `device_category`. Cards: offline share, shuffle share | RQ4 |
| 6 | **Library** | Cards: Saved Songs, Played Either, Played on Spotify, Played on YouTube. Table of `DimSavedLibrary[primary_artist_canonical]` with the library measures | RQ5 |
| 7 | **Earbud verdict** | Cards: Android share of plays (`sp_android_share`), next-button skips (`sp_fwdbtn_plays`), sessions under 3 h. Table visual from `reports/earbud_shortlist.csv` (load it as a separate, unrelated table). Text box with the decision matrix and verdict from notebook 05 §3.3 | the purchase |

Tips:
- Never put a Spotify measure and a YouTube measure on one count axis. Use the indices (page 3), or two visuals side by side.
- For page 1's monthly trend you can instead load `data/public/mart_monthly_trend.csv`, which already has a continuous month spine.
- Add a text box on page 3 noting that November 2026 is a partial month.

## 4. Screenshots
Export each page (**File → Export → PDF**, or a screenshot at 1600 px wide) and save as:

```
dashboard/screenshots/01_overview.png
dashboard/screenshots/02_taste_evolution.png
dashboard/screenshots/03_platform_switching.png
dashboard/screenshots/04_loved_vs_played.png
dashboard/screenshots/05_when_and_where.png
dashboard/screenshots/06_library.png
dashboard/screenshots/07_earbud_verdict.png
```

**Before committing**, check every screenshot for a visible file path, a Windows username, or non-music YouTube titles in tooltips or tables. Crop or hide them. Then add the images to the README's Dashboard section.
