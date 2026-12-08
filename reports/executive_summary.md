# Executive summary: My Musical DNA

**Scope:** 61,568 personal streaming records: 34,992 Spotify playback records (Apr 2023 – Oct 2026) and 26,576 YouTube / YouTube Music history entries (Jan 2021 – Nov 2026), plus a 765-song saved library. All raw rows were reconciled with zero unaccounted records. YouTube music history is effectively empty before 2023 (2 music events in 2021–2022), so the analysis covers 2023–2026.

**Decision supported:** which earbuds to buy. The Soundcore Liberty 4 Pro (coaxial dual drivers, LDAC up to 990 kbps) was picked from a nine-entry shortlist from the Nigerian market, with the Liberty 5 as runner-up.

## Five findings

1. **Listening alternates between platforms; there was no single migration.** Since mid-2023 there have been **7 platform eras** (Spotify ↔ YouTube Music). In the July 2026 switch, Spotify fell from **43.7 to 6.3 hours/month**, and **10 of the top 20 artists** carried over: the core taste moved, the app changed.

2. **Taste is concentrated and anchored by Juice WRLD.** The top 10 artists take **31%** of Spotify qualified plays. Juice WRLD alone accounts for **135.2 h** (13.7% of all music hours), of which **39.3 h** come from featured appearances on other artists' tracks, which a lead-artist-only count would miss. Within mapped genres, emo-trap grew from 7% (2023) to 25% (2026), with a phonk wave in 2024–25 that was stronger on YouTube.

3. **The most-played artist is not the most loved.** Juice WRLD, iann dior and Young M.A combine high volume with above-median skip rates (heavy rotation). A six-signal affinity score (completion, skips, minutes per play, months active, YouTube plays, library saves) ranks **Trippie Redd, 41 and Polo G** highest.

4. **Usage is phone-first, daytime and long-session.** **82%** of Spotify hours are on the Android phone. Only **19%** of hours fall between 21:00 and 03:59. **61%** of hours come from sessions of an hour or more, yet **99%** of sessions end within 3 hours. Just **10.8%** of plays are offline.

5. **The saved library is genuinely used.** **753 of 765** saved songs (98%) appear in playback; 435 were played on both platforms and only 12 never appear.

## Recommendation

**Buy, with the right expectations.** The profile matches the Liberty 4 Pro's strengths: Android phone (so LDAC is usable), long daytime sessions, and bass-heavy genres. However, YouTube Music, the current platform, streams at most 256 kbps AAC, so the 990 kbps LDAC link is not the quality bottleneck. The purchase is justified by the drivers, fit, per-charge battery (aim to cover a 3-hour session with ANC on) and noise cancelling. Getting full value from LDAC would require a lossless source. On the Windows desktop (18% of hours) the earbuds fall back to AAC/SBC, so multipoint support matters more than the codec there.

**Why not the Liberty 5 (₦95k–106k)?** The data favours the Liberty 4 Pro on the driver signal: 85% of genre-mapped Spotify plays are rap, trap or drill, which suits its coaxial dual driver over the Liberty 5's single driver. Meanwhile, 9,427 plays (27.0%) ended with the next button, showing that controls on the earbuds matter, though both models can skip with a pinch and swipe volume is an extra on the Liberty 4 Pro rather than something the skip data proves. Both pass the 3-hour battery test. The Liberty 5 wins one signal: it runs LDAC and multipoint together, while the Liberty 4 Pro makes you choose. On YouTube Music that choice costs little, so multipoint mode is the practical default. The premium is ₦37k–48k. Under a ₦100k cap, the Redmi Buds 6 Pro would be the closest substitute. Prices and specs are retail listings and manufacturer claims, not measurements.

## How it was built

Python ETL (stdlib) → SQLite star schema defined by DDL → SQL marts → 43 automated checks (reconciliation, keys, privacy) → five executed notebooks → Power BI. Only aggregates and a 200-row de-identified sample are published; the row-level history stays local. Full detail is in [analytical_findings.md](analytical_findings.md).
