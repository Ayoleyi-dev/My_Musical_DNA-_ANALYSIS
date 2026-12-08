# Limitations

These limits are stated so the findings are read at the right strength.

## Data coverage
- **Effective history starts in 2023.** The YouTube history begins in January 2021, but 2021–2022 contain only 2 music events. Spotify history covers April 2023 to October 2026. RQ1 ("taste 2021–2026") can only describe 2023 onward.
- **Exports are snapshots.** The Takeout was taken mid-November 2026, so November 2026 is a partial month, and the saved library and playlists reflect that date only.
- **One listener.** Findings describe one person's behaviour and are not generalisable.

## Measurement
- **YouTube has no duration.** A music event only means a page was opened. It may have played for seconds or for the whole song, and autoplay is indistinguishable from choice. YouTube is therefore reported in events and shares, never hours, and never added to Spotify plays.
- **No device or skip data on YouTube.** The device split, offline share, skip rates and sessions describe Spotify only. Since July 2026 most listening is on YouTube Music, so the earbud usage profile rests on the Spotify period.
- **Skip flag semantics.** Spotify's `skipped` field is set by the client and is not documented in detail. Skip rate is used as a relative signal between artists and hours, not as an absolute truth.
- **Sessions are inferred** with a 30-minute gap rule. A different threshold changes the counts, though not the overall shape.

## Classification and matching
- **Genre is rule-based.** It comes from a curated artist map plus keywords. 53% of Spotify qualified plays fall into the unmapped fallback ("Melodic Rap / General Rotation"), so genre shares describe mapped plays only.
- **YouTube music heuristic.** Standard (non-YouTube-Music) videos are classed as music by channel and title signals. Some music videos will be missed and some non-music videos included. The effect is small: standard music videos are 124 of 13,980 music events, and an evidence-based alternative rule would add only 6.
- **Artist resolution is curated.** Unknown aliases stay separate. 127 YouTube music events have no resolvable artist.
- **Track matching** across platforms uses a normalised `artist::title` key. Remixes, sped-up versions and differently titled uploads may fail to match, which makes cross-platform overlap and library-played figures lower bounds.
- **Deleted videos** (586) cannot be identified. They are excluded from music counts, which may slightly understate early YouTube listening.

## Analysis
- **The affinity score is a heuristic.** It combines six percentile-ranked signals with equal weights. It ranks artists transparently but is not a validated measure of preference. Artists need ≥ 100 lead plays to be scored, so newer favourites (mostly heard on YouTube) are under-represented.
- **Platform eras** depend on the 5% low-activity cut-off and on indexing each platform to its own peak. The pattern of alternation is robust; exact era boundaries shift by a month or so with different cut-offs.
- **Earbud implications.** Codec and service bitrates (LDAC up to 990 kbps; YouTube Music up to 256 kbps AAC; Spotify 320 kbps lossy) are published specifications, not measured. The data supports statements about usage (device, session length, time of day), not about audio quality.
- **Earbud comparison inputs are not measured.** Prices in `reports/earbud_shortlist.csv` are Nigerian retail listings seen in Dec 2026, specs are manufacturer claims, and the Liberty 5 frequency-response observations come from third-party reviews. The decision matrix links usage signals to those claims; it does not test the earbuds. Genre shares come from artist and track metadata, not audio analysis.
