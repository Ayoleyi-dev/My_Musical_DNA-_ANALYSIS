# Analytical findings

Detailed results for the five research questions. Figures are produced by the notebooks in [`notebooks/`](../notebooks/); every number comes from `data/public/audit_metrics.csv` or `reports/key_findings.csv`. Spotify is measured in **qualified plays** (≥ 30 s) and **hours**, and YouTube in **music events** (no duration available). The two units are never added together.

---

## 0. Data foundation

| | Spotify | YouTube / YouTube Music |
|---|---|---|
| Raw rows (all reconciled) | 34,992 | 26,576 |
| Music rows | 34,934 plays (23,362 qualified) | 13,980 music events |
| Music hours | 983.7 h | not measurable |
| Coverage with music | Apr 2023 – Oct 2026 | late 2023 – Nov 2026 (partial) |

![Every YouTube row is classified](figures/fig01_youtube_event_classes.png)

Of the 26,576 YouTube rows, 53% are music. The rest are non-music videos (6,599), community-post views (4,149), ads (1,226), deleted videos (586) and other activity (36). All are kept and classified, and none are counted as listening. See the [data quality report](../documentation/data_quality_report.md) for the full reconciliation, including the corrected "Viewed" classification.

![Coverage by month](figures/fig02_data_coverage.png)

**Scope consequence:** 2021–2022 contain only 2 YouTube music events, so findings describe **2023–2026**.

---

## RQ1. How did listening taste evolve?

![Spotify hours per month](figures/fig03_spotify_monthly_hours.png)

- Spotify listening peaked at **80 h in May 2025**. The months with no Spotify listening are YouTube Music periods (RQ2), not breaks from music.
- **Concentration:** the top 5 artists take 26% of qualified plays, the top 10 take 31%, and the top 20 take 38%.

![Genre mix, Spotify](figures/fig07_spotify_genre_mix.png)

![Genre mix, YouTube](figures/fig10_youtube_genre_mix.png)

Genre shares are among **mapped** plays (about half of plays belong to artists outside the curated genre map; see [limitations](../documentation/limitations.md)).

- **Emo-trap / melodic rap grew steadily:** 7% of mapped Spotify plays in 2023, 16% in 2024, 25% in 2025 and 25% in 2026.
- **A phonk / slowed-funk wave in 2024–25**, much stronger on YouTube: up to 30% of mapped YouTube events in 2025, against a Spotify peak of 17% the same year. It faded to 9% on YouTube in 2026.
- **NY drill and hard trap** ran second only to pop-punk in 2023 (32% vs 38%) and led in 2024 (24%). It dipped to 11% in 2025 and returned as the largest mapped genre in 2026 (26% on Spotify).

---

## RQ2. What changed in the 2026 move from Spotify to YouTube Music?

![Platform switching](figures/fig11_platform_switching.png)

**The 2026 move was the latest of several.** Indexing each platform to its own busiest month and labelling the leader each month gives **7 eras** since July 2023 (also reproduced in pure SQL, query Q6):

| Era | Leader | Months |
|---|---|---|
| Oct 2023 | YouTube Music | 1 |
| Dec 2023 – Oct 2024 | Spotify | 11 |
| Nov 2024 – Mar 2025 | YouTube Music | 5 |
| Apr – Jun 2025 | Spotify | 3 |
| Jul – Aug 2025 | YouTube Music | 2 |
| Sep 2025 – Jun 2026 | Spotify | 10 |
| Jul – Nov 2026 | YouTube Music | 5 (Nov partial) |

**The July 2026 switch in numbers**

| Per month | Jan–Jun 2026 | Jul–Nov 2026 |
|---|---|---|
| Spotify hours | 43.7 | 6.3 |
| Spotify qualified plays | 1,027.5 | 157.0 |
| YouTube music events | 9.2 | 1,064.0 |

![Who travelled with the switch](figures/fig12_2026_switch_artist_shares.png)

- **The core taste carried over.** Juice WRLD led both before (10.2% of Spotify plays) and after (9.5% of YouTube events), and **10 of the top 20** artists are the same on both sides.
- **What changed:** mgk, Lil Nas X, Trippie Redd and yukan gained share after the move. 41 and iann dior kept their places but with lower shares. New names in the post-switch top 20 include mgk, Lil Nas X, yukan, Kee Nola, Yeat, Young Thug, Kyle Richh and Rema.
- **14 artists** have ≥ 25 YouTube music events but < 5 Spotify qualified plays, which suggests YouTube Music also works as a discovery channel.

---

## RQ3. Which artists are genuinely loved vs merely played often?

![Lead vs featured hours](figures/fig04_artist_lead_vs_featured.png)

**Featured credits change the picture.** Juice WRLD has **95.86 h** as lead artist plus **39.30 h** (892 qualified plays) as a featured artist, **135.16 h** in total, or 13.7% of all Spotify music hours. Other artists depend even more on features: Kyle Richh's Spotify footprint is 96% featured, Sexyy Red's 59% and Trippie Redd's 42%.

![Loved vs merely played](figures/fig13_loved_vs_played.png)

Among the 53 artists with ≥ 100 lead plays (median 107 qualified plays, 40% skip rate):

| Quadrant | Artists (by volume) |
|---|---|
| **Loved**: high volume, low skips | 41, Trippie Redd, Lil Tecca, Future, A Boogie Wit da Hoodie, Kodak Black, Polo G, Central Cee … |
| **Heavy rotation, often skipped** | Juice WRLD, iann dior, Young M.A, NLE Choppa … |

The most-played artists sit in *heavy rotation*. A deep catalogue played on shuffle produces many plays and many skips.

**Affinity score** (mean percentile of completion, 1 − skip rate, minutes per play, active months, YouTube events, saved songs; see [metric definitions](../documentation/metric_definitions.md)):

| Rank | Artist | Affinity | Volume rank |
|---|---|---|---|
| 1 | Trippie Redd | 88.7 | 10 |
| 2 | 41 | 83.5 | 4 |
| 3 | Polo G | 74.5 | 12 |
| 4 | Kodak Black | 72.5 | 9 |
| 4 | iann dior | 72.5 | 2 |
| 6 | Juice WRLD | 72.2 | 1 |

**Played often, less loved:** ArrDee (volume rank 15 → affinity rank 47), overtonight (18 → 49), 24kGoldn (13 → 30) and Young M.A (3 → 19).

---

## RQ4. When and where does listening happen, and what does it mean for the earbuds?

![Hourly profile](figures/fig05_spotify_hourly_profile.png)

![Hour x weekday](figures/fig15_listening_heatmap.png)

- **Daytime listener:** 76% of Spotify hours fall between 08:00 and 20:59 WAT, and only 19% between 21:00 and 03:59. The peak cells are Thursday 13:00 (Spotify) and Monday 10:00 (YouTube).
- Skip rate drifts upward through the day: around 40% in the early morning, about 45% in the afternoon, and peaks near 50% in the evening.
- Weekends hold 26% of hours, slightly below their 29% share of the week.

![Device split](figures/fig06_device_split.png)

- **82% of Spotify hours are on the Android phone** (83% of plays); the Windows desktop joined in 2025. 61 sessions switched device midway.
- Offline playback is **10.8%** of plays, and shuffle **37.8%**.

![Session lengths](figures/fig16_session_lengths.png)

- **61% of listening hours come from sessions of an hour or more**; the 1–2 h bucket alone holds 35%. **93%** of sessions end within 2 h, **99%** within 3 h.

**Earbud implications (Soundcore Liberty 4 Pro)**

| Requirement | Evidence | Implication |
|---|---|---|
| Source device | 82% of hours on Android | LDAC is usable for most listening; the Windows desktop (18%) falls back to AAC/SBC, so multipoint matters there |
| Current platform | YouTube Music since Jul 2026 | YouTube Music streams at most 256 kbps AAC (Spotify lossy: 320 kbps). LDAC 990 kbps is not the bottleneck; the gain comes from drivers and tuning |
| Session length | 99% of sessions ≤ 3 h; 61% of hours in sessions of 1 h+ | per-charge battery with ANC on should cover 3 h |
| Time of day | 19% late night | daytime comfort and transparency modes matter more than sleep fit |
| Offline | 10.8% offline | mostly streamed, so link stability matters; adaptive LDAC may be more practical than fixed 990 kbps |

**Verdict:** a good fit, bought for the drivers, fit, battery and ANC rather than for LDAC alone, unless a lossless source is added.

### The comparison: Liberty 4 Pro vs Liberty 5 and the shortlist

![Earbud verdict](../dashboard/pages/07_earbud_verdict.png)

Nine models were priced in the Nigerian market before the purchase (Dec 2026; full table in [`earbud_shortlist.csv`](earbud_shortlist.csv)):

| Model | Price | Drivers | Role |
|---|---|---|---|
| Soundcore Liberty 4 Pro | ₦143k | Coaxial dual: 10.5 mm + 4.6 mm | **Final pick** |
| Soundcore Liberty 5 | ₦95k–106k | Single 9.2 mm | Runner-up |
| Xiaomi Redmi Buds 6 Pro | ₦90k | Coaxial triple | Best under ₦100k |
| CMF Buds Pro 2 | ₦64k–89k | Dual: 11 mm + 6 mm micro-planar | Shortlist |
| Soundcore Liberty 4 NC | ₦70k–98k | Single 11 mm | Shortlist |
| Soundcore P40i | ₦100k | Single 11 mm | Shortlist |
| OnePlus Nord Buds 4 Pro | ₦90k | Single 12 mm | Shortlist |
| Nothing Ear (a) | ₦160k–198k | – | Shortlist |
| Oraimo SpaceBuds N / 2 | ₦27k / ₦53k | – | Budget baseline |

**Telemetry-to-hardware decision matrix (Liberty 4 Pro vs Liberty 5)**

| Signal | Evidence from the data | Hardware difference | Favours |
|---|---|---|---|
| Taste | 85% of genre-mapped Spotify plays are rap, trap or drill; 1,034 phonk / slowed-funk plays; 939 tracks in Juice WRLD / leak playlists | Coaxial dual driver vs single driver | Liberty 4 Pro |
| Queue control | 9,427 plays ended with the next button (27.0% of plays); 37.8% on shuffle | Both pinch to skip; 4 Pro adds swipe volume | Tie on skipping; swipe volume is a Liberty 4 Pro extra |
| Source device | 83.2% of Spotify plays on Android; 61 of 1,852 sessions switched device | Liberty 5 runs LDAC + multipoint together; Liberty 4 Pro makes you choose | Liberty 5 |
| Platform | YouTube Music since Jul 2026 (256 kbps AAC at most) | LDAC has little to carry, so choosing multipoint costs little | Neutral |
| Sessions | 99% of sessions end within 3 h | Liberty 5: 8 h with ANC on; Liberty 4 Pro: 4 h from a 5-minute charge | Both pass |
| Context | 19% of hours late night; 10.8% offline | Both ANC 3.0; barometric sensor on the 4 Pro (on paper) | Slight edge: Liberty 4 Pro |

Third-party frequency-response measurements noted during research (SoundGuys) showed the Liberty 5 with a dip around 200 Hz, a peak around 5–8 kHz and a roll-off towards 20 Hz. On a catalogue built on 808 sub-bass under forward vocals, those are the regions that matter.

**Head-to-head verdict: Liberty 4 Pro**, at a ₦37k–48k premium. The data favours it on the driver signal (taste) and it is level on battery; the 9,427 next-button skips show that controls on the earbuds matter, though both models can skip with a pinch and swipe volume is an extra on the Liberty 4 Pro rather than something the skip data proves. The Liberty 5's one advantage, LDAC and multipoint at the same time, is worth little while the source is YouTube Music, so the 4 Pro runs in multipoint mode by default and switches to LDAC for a lossless source. If the budget had been capped at ₦100k, the Redmi Buds 6 Pro would be the closest acoustic substitute. If multipoint mattered most, the Liberty 5 would win.

*Post-purchase setup (a preference, not a finding):* a custom 8-band Soundcore EQ (100 Hz +2.0, 200 Hz +1.0, 400 Hz +1.0, 800 Hz +1.5, 1.6 kHz +2.0, 3.2 kHz +0.5, 6.4 kHz −1.5, 12.8 kHz +2.0 dB), and with LDAC on, Android Developer options set to 48 kHz / 24-bit at 990 kbps, or adaptive mode on the move.

*Method guardrail:* genre comes from artist and track metadata, prices are retail listings, and driver behaviour comes from manufacturer specs and third-party reviews. Nothing in this project measured audio.

---

## RQ5. Saved library vs actual playback

![Library vs playback](figures/fig14_library_vs_playback.png)

- **753 of 765 saved songs (98.4%)** appear in playback: **435** on both platforms, 287 on YouTube only, 31 on Spotify only. **12** were never observed.
- Top saved artists are fully played: Juice WRLD (110 saved, all played), iann dior (80, 78 played), Rema (29, 27 played), 41 (24, all played).
- The library is an active rotation, not an archive. Matching is by video id or normalised title, so 98% is a lower bound.

### Cross-platform overlap
**563 artists** and **1,161 tracks** appear on both platforms. The top shared track is *Sick and Tired* (iann dior feat. Machine Gun Kelly & Travis Barker): 119 Spotify qualified plays and 48 YouTube music events.
