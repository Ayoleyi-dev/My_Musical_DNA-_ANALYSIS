"""Static dashboard: seven 16:9 pages rendered with matplotlib from data/public/ only.

    python -m src.analytics.dashboard            # writes dashboard/pages/*.png
    python -m src.analytics.dashboard --out DIR

Mirrors the page plan in dashboard/powerbi_build_guide.md, so the project has a finished
dashboard without Power BI. Spotify (qualified plays, hours) and YouTube (music events) are
never summed or drawn on one count axis; cross-platform views use shares or each platform's
own-peak index.
"""
import argparse
from datetime import timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

from src.analytics import viz  # noqa: E402
from src.analytics.public_data import mart, metrics  # noqa: E402
from src.config import REPO_ROOT  # noqa: E402

OUT_DIR = REPO_ROOT / "dashboard" / "pages"
UNMAPPED = "Melodic Rap / General Rotation"
PHONK = "Phonk / Slowed Brazilian Funk"
PAGE_W, PAGE_H = 16, 9
N_PAGES = 7
TILE_BG = "#f5f6f8"


# --------------------------------------------------------------------------- data

def load():
    d = {name: mart(name) for name in (
        "mart_monthly_trend", "mart_artist_engagement", "mart_artist_quarterly", "mart_top_tracks",
        "mart_hour_weekday", "mart_device_context", "mart_genre_by_year", "mart_spotify_sessions",
        "mart_library_engagement", "mart_youtube_event_classes")}
    d["M"] = metrics()
    mt = d["mart_monthly_trend"].copy()
    mt["month"] = pd.PeriodIndex(mt.month_wat, freq="M").to_timestamp()
    d["mart_monthly_trend"] = mt
    return d


def platform_eras(mt):
    """Months from 2023-07 with each platform indexed to its own peak, plus collapsed eras."""
    w = mt[mt.month_wat >= "2023-07"].copy()
    w["sp_idx"] = 100 * w.spotify_qualified_plays / w.spotify_qualified_plays.max()
    w["yt_idx"] = 100 * w.youtube_music_events / w.youtube_music_events.max()
    w["leader"] = np.select([w[["sp_idx", "yt_idx"]].max(axis=1) < 5, w.sp_idx >= w.yt_idx],
                            ["Low activity", "Spotify"], "YouTube Music")
    eras = (w.assign(era=(w.leader != w.leader.shift()).cumsum())
              .groupby("era").agg(leader=("leader", "first"), start=("month_wat", "first"),
                                  end=("month_wat", "last"), months=("month_wat", "size"))
              .reset_index(drop=True))
    return w, eras


def affinity(art):
    core = art[art.spotify_lead_plays_all >= 100].copy()
    pct = pd.DataFrame({
        "c": core.spotify_completion_rate.rank(pct=True), "s": (1 - core.spotify_skip_rate).rank(pct=True),
        "m": core.spotify_minutes_per_play.rank(pct=True), "a": core.spotify_active_months.rank(pct=True),
        "y": core.youtube_lead_events.rank(pct=True), "l": core.saved_library_songs.rank(pct=True)})
    core["affinity_score"] = pct.mean(axis=1) * 100
    core["volume_rank"] = core.spotify_lead_qualified_plays.rank(ascending=False).astype(int)
    core["affinity_rank"] = core.affinity_score.rank(ascending=False, method="min").astype(int)
    return core


def period_share(aq, platform, quarters):
    d = aq[(aq.platform == platform) & aq.quarter.isin(quarters)]
    total = d.groupby("quarter").platform_quarter_total.first().sum()
    s = d.groupby("artist_name").activity_count.sum() / total
    return s.drop(index=[i for i in s.index if str(i).startswith(("Unknown", "Deleted"))], errors="ignore")


# --------------------------------------------------------------------------- layout helpers

def new_page(number, title, subtitle):
    fig = plt.figure(figsize=(PAGE_W, PAGE_H))
    fig.text(0.03, 0.955, "MY MUSICAL DNA", fontsize=9, color=viz.TEXT_2, weight="bold")
    fig.text(0.03, 0.915, title, fontsize=20, weight="bold", color=viz.TEXT)
    fig.text(0.03, 0.885, subtitle, fontsize=10.5, color=viz.TEXT_2)
    fig.text(0.97, 0.955, f"{number} / {N_PAGES}", fontsize=9, color=viz.TEXT_2, ha="right")
    fig.text(0.03, 0.018, "Source: personal Spotify Extended Streaming History (Apr 2023 – Oct 2026) + Google Takeout "
             "(YouTube & YouTube Music, to Nov 2026, partial month). Times in WAT (UTC+1). "
             "Spotify = qualified plays / hours; YouTube = music events (no duration).",
             fontsize=7.5, color=viz.TEXT_2)
    return fig


def kpi_row(fig, tiles, top=0.845, height=0.105, left=0.03, right=0.97, gap=0.012):
    """tiles: list of (value, label, note, accent_colour or None)."""
    n = len(tiles)
    w = (right - left - gap * (n - 1)) / n
    for i, (value, label, note, accent) in enumerate(tiles):
        x = left + i * (w + gap)
        ax = fig.add_axes([x, top - height, w, height])
        ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.06",
                                    transform=ax.transAxes, facecolor=TILE_BG, edgecolor="none"))
        if accent:
            ax.add_patch(plt.Rectangle((0, 0.14), 0.012, 0.72, transform=ax.transAxes, color=accent, lw=0))
        ax.text(0.06, 0.66, value, fontsize=21, weight="bold", color=viz.TEXT, va="center", transform=ax.transAxes)
        ax.text(0.06, 0.32, label, fontsize=9.5, color=viz.TEXT, va="center", transform=ax.transAxes)
        ax.text(0.06, 0.13, note, fontsize=8, color=viz.TEXT_2, va="center", transform=ax.transAxes)


def panel(ax, title, sub=None):
    ax.set_title(title, fontsize=11.5, pad=20 if sub else 8)
    if sub:
        ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 5), textcoords="offset points",
                    fontsize=8.5, color=viz.TEXT_2, va="bottom")


def table(ax, df, formats, title, sub=None, col_x=None, fontsize=9):
    ax.set_axis_off()
    panel(ax, title, sub)
    cols = list(df.columns)
    col_x = col_x or list(np.linspace(0, 1, len(cols), endpoint=False))
    row_h = min(0.085, 0.92 / (len(df) + 1))
    y = 0.96
    for c, x in zip(cols, col_x):
        ax.text(x, y, c, fontsize=fontsize - 0.5, color=viz.TEXT_2, weight="bold", transform=ax.transAxes, va="top",
                ha="left" if x == col_x[0] else "right" if False else "left")
    ax.plot([0, 1], [y - row_h * 0.75] * 2, color=viz.GRID, lw=1, transform=ax.transAxes)
    for _, r in df.iterrows():
        y -= row_h
        for c, x in zip(cols, col_x):
            v = r[c]
            txt = formats.get(c, "{}").format(v) if pd.notna(v) else "–"
            ax.text(x, y - row_h * 0.15, txt, fontsize=fontsize, color=viz.TEXT, transform=ax.transAxes, va="top")


def genre_shares(g, platform, order=None):
    g = g[(g.platform == platform) & (g.year_wat >= 2023)]
    tot = g.groupby("year_wat").activity_count.sum()
    unm = g[g.genre_category == UNMAPPED].groupby("year_wat").activity_count.sum().reindex(tot.index, fill_value=0)
    mapped = g[g.genre_category != UNMAPPED]
    order = order or mapped.groupby("genre_category").activity_count.sum().sort_values(ascending=False).index[:6].tolist()
    mapped = mapped.assign(genre=np.where(mapped.genre_category.isin(order), mapped.genre_category, "Other mapped genres"))
    share = mapped.pivot_table(index="year_wat", columns="genre", values="activity_count", aggfunc="sum").fillna(0)
    share = share.reindex(columns=order + ["Other mapped genres"], fill_value=0)
    return share.div(share.sum(axis=1), axis=0), (tot - unm), order


def draw_genre_bars(ax, share, n_mapped, title, sub, legend=False):
    left = np.zeros(len(share))
    labels = [f"{y}  (n={int(n_mapped[y]):,})" for y in share.index]
    for col, c in zip(share.columns, viz.GENRE + [viz.OTHER]):
        ax.barh(labels, share[col], left=left, color=c, height=0.62, edgecolor=viz.SURFACE, linewidth=2, label=col)
        for i, (l, v) in enumerate(zip(left, share[col])):
            if v >= 0.08:
                ax.text(l + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=8.5, color=viz.TEXT)
        left += share[col].values
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(mticker.PercentFormatter(1, decimals=0))
    ax.set_xlim(0, 1)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    panel(ax, title, sub)


def draw_index_chart(ax, w, eras, compact=False):
    shade = {"Spotify": viz.BLUE_RAMP[0], "YouTube Music": viz.ORANGE_RAMP[0]}
    half = timedelta(days=15)
    for e in eras.itertuples():
        if e.leader in shade:
            ax.axvspan(pd.Period(e.start, "M").to_timestamp() - half, pd.Period(e.end, "M").to_timestamp() + half,
                       color=shade[e.leader], zorder=0, lw=0)
    ax.plot(w.month, w.sp_idx, color=viz.SPOTIFY, marker="o", markersize=3, label="Spotify (qualified plays)")
    ax.plot(w.month, w.yt_idx, color=viz.YOUTUBE, marker="o", markersize=3, label="YouTube (music events)")
    ax.set_ylim(0, 115)
    ax.set_ylabel("index, own peak month = 100")
    ax.legend(loc="upper left", ncol=2, fontsize=8.5)


# --------------------------------------------------------------------------- pages

def page_overview(d):
    M = d["M"]
    lib = d["mart_library_engagement"].query("artist_name == '(all saved songs)'").iloc[0]
    dev = d["mart_device_context"]
    android = dev.loc[dev.device_category == "Android Mobile", "spotify_hours"].sum() / dev.spotify_hours.sum()
    w, eras = platform_eras(d["mart_monthly_trend"])
    n_eras = int((eras.leader != "Low activity").sum())

    fig = new_page(1, "Overview", "Two platforms, one listener: what 61,568 streaming records say")
    kpi_row(fig, [
        (f"{M['sp_hours_all']:,.1f} h", "Spotify listening hours", f"{int(M['sp_music_rows']):,} music plays", viz.SPOTIFY),
        (f"{int(M['sp_qualified_plays']):,}", "Spotify qualified plays", "played ≥ 30 seconds", viz.SPOTIFY),
        (f"{int(M['yt_music_events']):,}", "YouTube music events", f"of {int(M['yt_rows_total']):,} history rows", viz.YOUTUBE),
        (f"{n_eras}", "platform eras", "Spotify ↔ YouTube Music since mid-2023", None),
        (f"{lib.played_share:.0%}", "of saved songs played", f"{int(lib.played_either)} of {int(lib.saved_songs)}", viz.THIRD),
        (f"{android:.0%}", "Spotify hours on Android", "phone-first listening", None),
    ])
    gs = fig.add_gridspec(1, 3, left=0.05, right=0.97, top=0.66, bottom=0.08, wspace=0.55)
    ax = fig.add_subplot(gs[0, :2])
    draw_index_chart(ax, w, eras)
    panel(ax, "Listening alternates between platforms",
          "Each platform indexed to its own busiest month. Shading = leading platform (blue Spotify, orange YouTube Music)")

    art = d["mart_artist_engagement"].nlargest(10, "spotify_total_hours").iloc[::-1]
    ax = fig.add_subplot(gs[0, 2])
    ax.barh(art.artist_name, art.spotify_lead_hours, color=viz.SPOTIFY, height=0.66, edgecolor=viz.SURFACE, lw=1.5,
            label="lead")
    ax.barh(art.artist_name, art.spotify_featured_hours, left=art.spotify_lead_hours, color=viz.BLUE_RAMP[1],
            height=0.66, edgecolor=viz.SURFACE, lw=1.5, label="featured")
    for i, v in enumerate(art.spotify_total_hours):
        ax.text(v + 1.5, i, f"{v:.0f} h", va="center", fontsize=8.5, color=viz.TEXT)
    ax.set_xlim(0, art.spotify_total_hours.max() * 1.22)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.legend(loc="lower right", fontsize=8.5)
    panel(ax, "Top 10 artists, Spotify hours", "Lead + featured credits")
    return fig


def page_taste(d):
    M = d["M"]
    g = d["mart_genre_by_year"]
    sp_share, sp_n, order = genre_shares(g, "Spotify")
    yt_share, yt_n, _ = genre_shares(g, "YouTube", order)
    emo = "Melodic Rap / Emo-Trap"
    fig = new_page(2, "Taste evolution (RQ1)",
                   "Usable history starts in 2023: 2021–2022 contain only 2 YouTube music events")
    kpi_row(fig, [
        (f"{M['top10_play_share']:.0%}", "of plays go to the top 10 artists", f"top 5: {M['top5_play_share']:.0%} · top 20: {M['top20_play_share']:.0%}", None),
        (f"{int(M['sp_distinct_artists_qualified']):,}", "artists with a qualified Spotify play", f"{int(M['overlap_youtube_artists']):,} on YouTube", None),
        (f"{int(M['sp_distinct_tracks_qualified']):,}", "distinct tracks played ≥ 30 s", "on Spotify", viz.SPOTIFY),
        (f"{sp_share.loc[2023, emo]:.0%} → {sp_share.loc[2026, emo]:.0%}", "emo-trap share, 2023 → 2026", "of mapped Spotify plays", viz.GENRE[0]),
        (f"{yt_share[PHONK].max():.0%}", "peak phonk share on YouTube",
         f"{yt_share[PHONK].idxmax()}, vs {sp_share[PHONK].max():.0%} peak on Spotify", viz.GENRE[3]),
    ])
    gs = fig.add_gridspec(1, 2, left=0.13, right=0.97, top=0.66, bottom=0.2, wspace=0.32)
    ax1 = fig.add_subplot(gs[0, 0])
    draw_genre_bars(ax1, sp_share, sp_n, "Spotify genre mix by year", "Share of mapped qualified plays")
    ax2 = fig.add_subplot(gs[0, 1])
    draw_genre_bars(ax2, yt_share, yt_n, "YouTube genre mix by year", "Share of mapped music events")
    handles = [Patch(color=c, label=l) for l, c in zip(list(sp_share.columns), viz.GENRE + [viz.OTHER])]
    fig.legend(handles=handles, loc="lower center", ncol=7, fontsize=8.5, bbox_to_anchor=(0.55, 0.075), frameon=False)
    unm = g[(g.genre_category == UNMAPPED) & (g.platform == "Spotify")].activity_count.sum() / g[g.platform == "Spotify"].activity_count.sum()
    fig.text(0.13, 0.055, f"Genre is a rule-based label from a curated artist map; {unm:.0%} of Spotify plays belong to unmapped "
             "artists and are excluded from these shares.", fontsize=8, color=viz.TEXT_2)
    return fig


def page_switching(d):
    mt = d["mart_monthly_trend"]
    w, eras = platform_eras(mt)
    h1 = mt[(mt.month_wat >= "2026-01") & (mt.month_wat <= "2026-06")]
    h2 = mt[mt.month_wat >= "2026-07"]
    before = period_share(d["mart_artist_quarterly"], "Spotify", ["2026-Q1", "2026-Q2"])
    after = period_share(d["mart_artist_quarterly"], "YouTube", ["2026-Q3", "2026-Q4"])
    carry = len(set(before.nlargest(20).index) & set(after.nlargest(20).index))
    fig = new_page(3, "Platform switching (RQ2)",
                   "The July 2026 move to YouTube Music was the latest of several switches, not a one-off migration")
    kpi_row(fig, [
        (f"{int((eras.leader != 'Low activity').sum())}", "platform eras since Jul 2023", "alternating leaders", None),
        (f"{h1.spotify_hours.mean():.1f} → {h2.spotify_hours.mean():.1f}", "Spotify hours / month", "Jan–Jun vs Jul–Nov 2026", viz.SPOTIFY),
        (f"{h1.youtube_music_events.mean():,.0f} → {h2.youtube_music_events.mean():,.0f}", "YouTube music events / month", "Jan–Jun vs Jul–Nov 2026", viz.YOUTUBE),
        (f"{carry} / 20", "top-20 artists carried over", "the taste moved with the app", None),
    ])
    gs = fig.add_gridspec(2, 3, left=0.05, right=0.97, top=0.66, bottom=0.07, hspace=0.62, wspace=0.35,
                          height_ratios=[1.05, 1])
    ax = fig.add_subplot(gs[0, :])
    draw_index_chart(ax, w, eras)
    panel(ax, "Activity index by month", "Spotify qualified plays and YouTube music events, each ÷ own peak month × 100. Nov 2026 partial")

    e = eras[eras.leader != "Low activity"].copy()
    e["period"] = e.apply(lambda r: r.start if r.start == r.end else f"{r.start} → {r.end}", axis=1)
    table(fig.add_subplot(gs[1, 0]), e[["leader", "period", "months"]].rename(columns=str.title),
          {}, "Eras", "Consecutive months led by one platform", col_x=[0, 0.42, 0.88])

    keep = sorted(set(before.nlargest(6).index) | set(after.nlargest(6).index))
    cmp_ = pd.concat([before.rename("b"), after.rename("a")], axis=1).fillna(0).loc[keep]
    cmp_ = cmp_.loc[cmp_.max(axis=1).sort_values().index]
    ax = fig.add_subplot(gs[1, 1:])
    y = np.arange(len(cmp_))
    ax.hlines(y, cmp_.min(axis=1), cmp_.max(axis=1), color=viz.GRID, lw=3, zorder=1)
    ax.scatter(cmp_.b, y, s=55, color=viz.SPOTIFY, edgecolor=viz.SURFACE, lw=1.2, zorder=3, label="Spotify, Jan–Jun 2026")
    ax.scatter(cmp_.a, y, s=55, color=viz.YOUTUBE, edgecolor=viz.SURFACE, lw=1.2, zorder=3, label="YouTube, Jul–Nov 2026")
    ax.set_yticks(y, cmp_.index, fontsize=8.5)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter(1, decimals=0))
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.legend(loc="lower right", fontsize=8.5)
    panel(ax, "Who travelled with the 2026 switch", "Artist share of each platform's activity, before vs after")
    return fig


def page_loved(d):
    M = d["M"]
    art = d["mart_artist_engagement"]
    core = affinity(art)
    mx, my = core.spotify_lead_qualified_plays.median(), core.spotify_skip_rate.median()
    loved = (core.spotify_lead_qualified_plays >= mx) & (core.spotify_skip_rate < my)
    jw = art.set_index("artist_name").loc["Juice WRLD"]
    fig = new_page(4, "Loved vs merely played (RQ3)",
                   "Volume rewards whatever is on repeat; skips, completion and cross-platform loyalty tell a different story")
    kpi_row(fig, [
        (f"{jw.spotify_total_hours:.1f} h", "Juice WRLD on Spotify", f"incl. {jw.spotify_featured_hours:.1f} h as a featured artist", viz.SPOTIFY),
        (f"{M['sp_explicit_skip_rate']:.1%}", "overall skip rate", "share of music plays skipped", None),
        (f"{M['sp_completion_rate']:.1%}", "completion rate", "plays that reached the end", None),
        (f"{int(loved.sum())} / {len(core)}", "artists in the 'loved' quadrant", "high volume, below-median skips", viz.SPOTIFY),
    ])
    gs = fig.add_gridspec(1, 2, left=0.06, right=0.97, top=0.66, bottom=0.08, wspace=0.18, width_ratios=[1.25, 1])
    ax = fig.add_subplot(gs[0, 0])
    ax.scatter(core.loc[~loved, "spotify_lead_qualified_plays"], core.loc[~loved, "spotify_skip_rate"], s=36,
               color=viz.OTHER, edgecolor=viz.SURFACE, lw=1, label="Other artists")
    ax.scatter(core.loc[loved, "spotify_lead_qualified_plays"], core.loc[loved, "spotify_skip_rate"], s=50,
               color=viz.SPOTIFY, edgecolor=viz.SURFACE, lw=1, label="Loved: high volume, low skips")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(1, decimals=0))
    ax.axvline(mx, color=viz.TEXT_2, lw=0.8, ls="--"); ax.axhline(my, color=viz.TEXT_2, lw=0.8, ls="--")
    ax.set_xlim(core.spotify_lead_qualified_plays.min() * 0.85, core.spotify_lead_qualified_plays.max() * 1.45)
    ax.grid(axis="x", visible=True)
    fig.canvas.draw()
    placed = []
    label_set = core[(core.spotify_lead_qualified_plays >= core.spotify_lead_qualified_plays.quantile(0.88))
                     | (loved & (core.spotify_skip_rate < core.spotify_skip_rate.quantile(0.12)))]
    for _, r in label_set.sort_values("spotify_skip_rate", ascending=False).iterrows():
        px, py = ax.transData.transform((r.spotify_lead_qualified_plays, r.spotify_skip_rate))
        dy = 3
        while any(abs(px - qx) < 110 and abs(py + dy - qy) < 14 for qx, qy in placed):
            dy -= 13
        placed.append((px, py + dy))
        ax.annotate(r.artist_name, (r.spotify_lead_qualified_plays, r.spotify_skip_rate), xytext=(5, dy),
                    textcoords="offset points", fontsize=8, color=viz.TEXT)
    ax.text(0.99, 0.97, "HEAVY ROTATION", transform=ax.transAxes, ha="right", va="top", fontsize=8, color=viz.TEXT_2)
    ax.text(0.99, 0.03, "LOVED", transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color=viz.TEXT_2)
    ax.set_xlabel("Spotify qualified plays as lead artist (log)"); ax.set_ylabel("skip rate")
    ax.legend(loc="upper center", fontsize=8.5)
    panel(ax, "Volume vs skip rate", f"{len(core)} artists with ≥ 100 lead plays; dashed lines = medians")

    top = core.nlargest(10, "affinity_score")[["affinity_rank", "artist_name", "affinity_score", "volume_rank",
                                               "spotify_skip_rate", "spotify_completion_rate", "saved_library_songs"]]
    top.columns = ["#", "Artist", "Affinity", "Vol. rank", "Skip", "Complete", "Saved"]
    table(fig.add_subplot(gs[0, 1]), top,
          {"Affinity": "{:.1f}", "Skip": "{:.0%}", "Complete": "{:.0%}", "Saved": "{:.0f}", "#": "{:.0f}", "Vol. rank": "{:.0f}"},
          "Affinity score: top 10", "Mean percentile of completion, 1 − skip, min/play, active months, YouTube events, saves",
          col_x=[0, 0.06, 0.34, 0.5, 0.64, 0.76, 0.91], fontsize=9)
    return fig


def page_when(d):
    M = d["M"]
    hw = d["mart_hour_weekday"]
    dev = d["mart_device_context"]
    ss = d["mart_spotify_sessions"]
    android = dev.loc[dev.device_category == "Android Mobile", "spotify_hours"].sum() / dev.spotify_hours.sum()
    late = hw.loc[(hw.hour_wat >= 21) | (hw.hour_wat <= 3), "spotify_hours"].sum() / hw.spotify_hours.sum()
    b = ss.groupby(["bucket_order", "session_length"])[["sessions", "listened_hours"]].sum().reset_index()
    b["share"] = b.listened_hours / b.listened_hours.sum()
    long_share = b.loc[b.bucket_order >= 4, "share"].sum()
    under3 = b.loc[b.bucket_order <= 5, "sessions"].sum() / b.sessions.sum()

    fig = new_page(5, "When & where (RQ4)", "Phone-first, daytime, long sessions: the usage profile behind the earbud decision")
    kpi_row(fig, [
        (f"{android:.0%}", "Spotify hours on Android", "LDAC-capable source", viz.SPOTIFY),
        (f"{late:.0%}", "of hours 21:00–03:59", "mostly daytime listening", None),
        (f"{long_share:.0%}", "of hours in sessions ≥ 1 h", f"{under3:.0%} of sessions end within 3 h", None),
        (f"{M['sp_offline_share']:.1%}", "offline plays", "mostly streamed", None),
        (f"{M['sp_shuffle_share']:.1%}", "shuffle plays", "of Spotify music plays", None),
    ])
    gs = fig.add_gridspec(2, 3, left=0.05, right=0.97, top=0.66, bottom=0.07, hspace=0.6, wspace=0.3)
    ax = fig.add_subplot(gs[0, :2])
    days = hw.drop_duplicates("weekday_number").sort_values("weekday_number").day_of_week.str[:3].tolist()
    grid = hw.pivot(index="weekday_number", columns="hour_wat", values="spotify_hours")
    cmap = LinearSegmentedColormap.from_list("b", ["#f5f9ff"] + viz.BLUE_RAMP)
    im = ax.imshow(grid.values, aspect="auto", cmap=cmap, interpolation="nearest")
    ax.set_yticks(range(7), days, fontsize=8.5); ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)], fontsize=8.5)
    ax.set_xticks(np.arange(-0.5, 24, 1), minor=True); ax.set_yticks(np.arange(-0.5, 7, 1), minor=True)
    ax.grid(which="minor", color=viz.SURFACE, linewidth=1.2); ax.grid(which="major", visible=False)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01); cb.outline.set_visible(False); cb.set_label("hours", fontsize=8)
    panel(ax, "Spotify hours by weekday × hour (WAT)", "Peak: weekday daytime")

    ax = fig.add_subplot(gs[0, 2])
    piv = dev.pivot(index="year_wat", columns="device_category", values="spotify_hours").fillna(0)
    bottom = np.zeros(len(piv))
    for col, c in zip(piv.columns, [viz.SPOTIFY, viz.BLUE_RAMP[1]]):
        ax.bar(piv.index.astype(str), piv[col], bottom=bottom, color=c, width=0.6, edgecolor=viz.SURFACE, lw=2,
               label=col.replace(" Mobile", "").replace(" Desktop", ""))
        bottom += piv[col].values
    ax.legend(fontsize=8, loc="upper left")
    ax.set_ylabel("hours")
    panel(ax, "Spotify hours by device", "2026 partial")

    ax = fig.add_subplot(gs[1, :2])
    ax.bar(b.session_length, b.share, color=viz.SPOTIFY, width=0.62, edgecolor=viz.SURFACE, lw=1.5)
    for i, (v, n) in enumerate(zip(b.share, b.sessions)):
        ax.text(i, v + 0.008, f"{v:.0%} · {n:,}", ha="center", va="bottom", fontsize=8, color=viz.TEXT)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(1, decimals=0))
    ax.set_ylim(0, b.share.max() * 1.3)
    panel(ax, "Share of listening hours by session length", "Label: share of hours · number of sessions (break = gap > 30 min)")

    ax = fig.add_subplot(gs[1, 2])
    tod = hw.groupby("time_of_day_bucket")[["spotify_hours", "youtube_music_events"]].sum()
    tod = (tod / tod.sum()).reindex(["Morning (05:00-11:59)", "Afternoon (12:00-16:59)", "Evening (17:00-20:59)",
                                     "Late Night (21:00-04:59)"])
    x = np.arange(len(tod))
    ax.bar(x - 0.19, tod.spotify_hours, 0.36, color=viz.SPOTIFY, edgecolor=viz.SURFACE, lw=1.5, label="Spotify hours")
    ax.bar(x + 0.19, tod.youtube_music_events, 0.36, color=viz.YOUTUBE, edgecolor=viz.SURFACE, lw=1.5, label="YouTube events")
    ax.set_xticks(x, [t.split(" (")[0] for t in tod.index], fontsize=8)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(1, decimals=0))
    ax.legend(fontsize=8, loc="upper right")
    panel(ax, "Time-of-day share, by platform", "Each platform's own share")
    return fig


def page_library(d):
    M = d["M"]
    lib = d["mart_library_engagement"]
    allrow = lib[lib.artist_name == "(all saved songs)"].iloc[0]
    fig = new_page(6, "Saved library vs playback (RQ5)", "The saved YouTube Music library is an active rotation, not an archive")
    kpi_row(fig, [
        (f"{int(allrow.saved_songs)}", "saved songs", "YouTube Music library", None),
        (f"{allrow.played_share:.0%}", "played on either platform", f"{int(allrow.played_either)} songs", viz.THIRD),
        (f"{int(allrow.played_both)}", "played on both platforms", "matched by video id or title", viz.THIRD),
        (f"{int(allrow.never_observed)}", "never observed", "in any playback", None),
        (f"{int(M['overlap_shared_artists'])}", "artists on both platforms", f"{int(M['overlap_shared_tracks']):,} shared tracks", None),
    ])
    gs = fig.add_gridspec(2, 2, left=0.1, right=0.97, top=0.66, bottom=0.07, hspace=0.55, wspace=0.22,
                          height_ratios=[0.32, 1])
    ax = fig.add_subplot(gs[0, :])
    parts = [("Played on both", allrow.played_both, viz.THIRD),
             ("YouTube only", allrow.played_on_youtube - allrow.played_both, viz.YOUTUBE),
             ("Spotify only", allrow.played_on_spotify - allrow.played_both, viz.SPOTIFY),
             ("Never observed", allrow.never_observed, viz.OTHER)]
    left = 0
    for label, v, c in parts:
        ax.barh([0], [v], left=left, color=c, height=0.55, edgecolor=viz.SURFACE, lw=2)
        txt = f"{label}  {int(v)} ({v / allrow.saved_songs:.0%})"
        if v / allrow.saved_songs >= 0.1:
            ax.text(left + v / 2, 0, txt, ha="center", va="center", fontsize=9, color=viz.TEXT if c != viz.YOUTUBE else viz.TEXT)
        left += v
    small = [p for p in parts if p[1] / allrow.saved_songs < 0.1]
    ax.text(allrow.saved_songs, -0.55, "   ·   ".join(f"{l}: {int(v)} ({v / allrow.saved_songs:.0%})" for l, v, _ in small),
            ha="right", va="top", fontsize=8.5, color=viz.TEXT)
    ax.set_xlim(0, allrow.saved_songs); ax.set_ylim(-0.9, 0.5); ax.set_axis_off()
    panel(ax, "Where each saved song was played")

    ax = fig.add_subplot(gs[1, 0])
    top = lib[lib.artist_name != "(all saved songs)"].nlargest(10, "saved_songs").iloc[::-1]
    ax.barh(top.artist_name, top.saved_songs, color=viz.OTHER, height=0.62, edgecolor=viz.SURFACE, lw=1.5, label="saved")
    ax.barh(top.artist_name, top.played_either, color=viz.THIRD, height=0.62, edgecolor=viz.SURFACE, lw=1.5, label="played")
    for i, (s, p) in enumerate(zip(top.saved_songs, top.played_either)):
        ax.text(s + 1, i, f"{int(p)}/{int(s)}", va="center", fontsize=8.5, color=viz.TEXT)
    ax.set_xlim(0, top.saved_songs.max() * 1.15)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.legend(loc="lower right", fontsize=8.5)
    panel(ax, "Top 10 saved artists: saved vs played", "Played = observed on either platform")

    tt = d["mart_top_tracks"]
    tt = tt[tt.is_cross_platform_track == 1].head(10)[["track_title", "canonical_artist", "spotify_qualified_plays",
                                                        "youtube_music_events", "in_saved_library"]].copy()
    tt["track_title"] = tt.track_title.str.replace(r"\s*\((feat|with)[^)]*\)", "", regex=True).str.slice(0, 30)
    tt["in_saved_library"] = tt.in_saved_library.map({1: "yes", 0: ""})
    tt.columns = ["Track", "Artist", "Spotify plays", "YT events", "Saved"]
    table(fig.add_subplot(gs[1, 1]), tt, {"Spotify plays": "{:,.0f}", "YT events": "{:,.0f}"},
          "Top cross-platform tracks", "Qualified Spotify plays and YouTube music events, shown separately",
          col_x=[0, 0.37, 0.58, 0.74, 0.92], fontsize=8.5)
    return fig


def page_verdict(d):
    """The earbud decision: listening signals vs the Liberty 4 Pro / Liberty 5 trade-offs."""
    M = d["M"]
    ss = d["mart_spotify_sessions"]
    hw = d["mart_hour_weekday"]
    sl = pd.read_csv(REPO_ROOT / "reports" / "earbud_shortlist.csv").set_index("model")
    gm = d["mart_genre_by_year"].query("platform == 'Spotify' and genre_category != @UNMAPPED")
    rap = gm.loc[gm.genre_category.str.contains("Rap|Trap|Drill"), "activity_count"].sum() / gm.activity_count.sum()
    b = ss.groupby("bucket_order").sessions.sum()
    under3 = b[b.index <= 5].sum() / b.sum()
    mixed = int(ss.loc[ss.device_category == "Mixed", "sessions"].sum())
    late = hw.loc[(hw.hour_wat >= 21) | (hw.hour_wat <= 3), "spotify_hours"].sum() / hw.spotify_hours.sum()
    l4p, l5 = sl.loc["Soundcore Liberty 4 Pro"], sl.loc["Soundcore Liberty 5"]
    prem = ((l4p.price_ngn_low - l5.price_ngn_high) / 1000, (l4p.price_ngn_low - l5.price_ngn_low) / 1000)

    fig = new_page(7, "Earbud verdict", "Listening telemetry vs marketing specs: why the Liberty 4 Pro beat the Liberty 5")
    kpi_row(fig, [
        (f"{rap:.0%}", "rap, trap or drill", "of genre-mapped Spotify plays", viz.SPOTIFY),
        (f"{int(M['sp_fwdbtn_plays']):,}", "next-button skips", f"{M['sp_fwdbtn_share']:.1%} of Spotify plays", None),
        (f"{M['sp_android_share']:.1%}", "Spotify plays on Android", f"{1 - M['sp_android_share']:.1%} on Windows", None),
        (f"{under3:.0%}", "of sessions end within 3 h", "battery target: 3 h with ANC on", None),
        (f"₦{prem[0]:,.0f}k–{prem[1]:,.0f}k", "Liberty 4 Pro premium", "over the Liberty 5", viz.THIRD),
    ])
    gs = fig.add_gridspec(2, 3, left=0.03, right=0.97, top=0.66, bottom=0.07, hspace=0.32, wspace=0.12,
                          height_ratios=[0.8, 1])
    matrix = pd.DataFrame([
        ("Taste", f"{rap:.0%} rap/trap/drill; {int(M['leak_playlist_distinct_tracks'])} leak-playlist tracks",
         "Coaxial dual driver vs single driver", "Liberty 4 Pro"),
        ("Queue control", f"{int(M['sp_fwdbtn_plays']):,} next-button skips; {M['sp_shuffle_share']:.1%} shuffle",
         "Both pinch to skip; 4 Pro adds swipe volume", "Tie on skips; swipe extra"),
        ("Source device", f"{M['sp_android_share']:.1%} Android; {mixed} sessions switched device",
         "LDAC or multipoint vs both together", "Liberty 5"),
        ("Platform", "YouTube Music since Jul 2026 (≤ 256 kbps AAC)",
         "LDAC has little to carry: multipoint mode costs little", "Neutral"),
        ("Sessions", f"{under3:.0%} end within 3 h", "5 min = 4 h fast charge vs 8 h ANC on", "Both pass"),
        ("Context", f"{late:.0%} late night; {M['sp_offline_share']:.1%} offline", "Both ANC 3.0; barometric sensor on 4 Pro",
         "Slight edge: 4 Pro"),
    ], columns=["Signal", "Evidence from the data", "Liberty 4 Pro vs Liberty 5", "Favours"])
    table(fig.add_subplot(gs[0, :]), matrix, {}, "Telemetry-to-hardware decision matrix",
          "Each listening signal, and the hardware difference it bears on", col_x=[0, 0.12, 0.47, 0.82], fontsize=9.5)

    specs = pd.DataFrame([
        ("Price", f"₦{l4p.price_ngn_low / 1000:,.0f}k", f"₦{l5.price_ngn_low / 1000:,.0f}k–{l5.price_ngn_high / 1000:,.0f}k"),
        ("Drivers", "10.5 mm + 4.6 mm coaxial", "9.2 mm single"),
        ("LDAC + multipoint", l4p.ldac_with_multipoint, l5.ldac_with_multipoint),
        ("Controls", l4p.controls, l5.controls),
        ("Battery", l4p.battery, l5.battery),
        ("Rating", l4p.ip_rating, l5.ip_rating),
    ], columns=["", "Liberty 4 Pro (pick)", "Liberty 5 (runner-up)"])
    table(fig.add_subplot(gs[1, :2]), specs, {}, "Head-to-head", "Manufacturer specs and Nigerian retail prices, Dec 2026",
          col_x=[0, 0.22, 0.6], fontsize=9.5)

    ax = fig.add_subplot(gs[1, 2])
    ax.set_axis_off()
    panel(ax, "Verdict: Liberty 4 Pro")
    ax.text(0, 0.95,
            "Data favours its drivers for bass-heavy taste.\n"
            "Skips show controls matter; both pinch to skip\n"
            "and swipe volume is an extra. Level on battery.\n\n"
            "The Liberty 5 runs LDAC and multipoint together.\nOn YouTube Music's 256 kbps AAC, LDAC adds\n"
            "little, so run the 4 Pro in multipoint mode and\nswitch to LDAC for a lossless source.\n\n"
            "Under ₦100k: Redmi Buds 6 Pro (coaxial, LDAC).\n"
            "Genre comes from metadata, acoustics from specs\nand reviews. No audio was measured.",
            fontsize=9.5, color=viz.TEXT, va="top", transform=ax.transAxes, linespacing=1.45)
    return fig


PAGES = [("01_overview", page_overview), ("02_taste_evolution", page_taste), ("03_platform_switching", page_switching),
         ("04_loved_vs_played", page_loved), ("05_when_and_where", page_when), ("06_library", page_library),
         ("07_earbud_verdict", page_verdict)]


def build(out_dir=OUT_DIR, dpi=150):
    viz.apply_style()
    matplotlib.rcParams["savefig.bbox"] = "standard"  # keep the exact 16:9 canvas on every page
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    d = load()
    written = []
    for name, fn in PAGES:
        fig = fn(d)
        path = out_dir / (name + ".png")
        fig.savefig(path, dpi=dpi)
        plt.close(fig)
        written.append(path)
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render the seven dashboard pages from data/public/.")
    ap.add_argument("--out", default=str(OUT_DIR), help="output folder (default: dashboard/pages)")
    args = ap.parse_args(argv)
    for p in build(args.out):
        try:
            print(p.relative_to(REPO_ROOT))
        except ValueError:
            print(p)


if __name__ == "__main__":
    main()
