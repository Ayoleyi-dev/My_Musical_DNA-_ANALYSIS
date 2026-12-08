"""Docs must quote the numbers the pipeline actually produced.

Reads the committed data/public/audit_metrics.csv and reports/key_findings.csv, formats
each headline value the way the docs write it, and asserts it appears in every listed
document. If the data changes, this test fails until the docs are updated.
"""
import csv

import pytest

from src.config import REPO_ROOT

README = "README.md"
EXEC = "reports/executive_summary.md"
FIND = "reports/analytical_findings.md"
DQ = "documentation/data_quality_report.md"
MET = "documentation/metric_definitions.md"
DAX = "dashboard/powerbi_dax_measures.md"


def _load(path, key, val):
    with open(REPO_ROOT / path, encoding="utf-8") as f:
        return {r[key]: r[val] for r in csv.DictReader(f)}


AUDIT = _load("data/public/audit_metrics.csv", "metric", "value")
FINDINGS = _load("reports/key_findings.csv", "metric", "value")

n = lambda k: f"{float(AUDIT[k]):,.0f}"            # 34,992
h1 = lambda k: f"{float(AUDIT[k]):.1f}"             # 135.2
h2 = lambda k: f"{float(AUDIT[k]):.2f}"             # 135.16
p0 = lambda k: f"{float(AUDIT[k]):.0%}"             # 31%
p1 = lambda k: f"{float(AUDIT[k]) * 100:.1f}%"      # 45.3%
f0 = lambda k: f"{float(FINDINGS[k]):.0%}"
f1 = lambda k: f"{float(FINDINGS[k]):.1f}"

CASES = [
    (n("sp_rows_total"), [README, EXEC, DQ]),
    (n("yt_rows_total"), [README, EXEC, DQ, FIND]),
    (n("yt_music_events"), [DQ, FIND, MET, DAX]),
    (n("sp_qualified_plays"), [DQ, FIND, MET, DAX]),
    (n("sp_music_rows"), [DQ, FIND, MET, DAX]),
    (n("yt_missing_metadata_rows"), [DQ, MET]),
    (n("yt_gap_deleted_private"), [DQ, MET]),
    (n("yt_class|7_Standard_Music_Video"), [DQ]),
    (n("yt_class|4_Community_Post_View"), [DQ, FIND]),
    (h2("jw_combined_hours"), [DQ, FIND, MET]),
    (h2("jw_feat_hours"), [DQ, FIND]),
    (h2("jw_lead_hours"), [DQ, FIND]),
    (h1("jw_combined_hours"), [README, EXEC, DAX]),
    (n("jw_feat_qualified"), [DQ, FIND]),
    (p0("top10_play_share"), [README, EXEC, FIND]),
    (p1("sp_explicit_skip_rate"), [MET, DAX]),
    (p1("sp_offline_share"), [README, EXEC, FIND, MET, DAX]),
    (n("lib_played_either"), [README, EXEC, FIND, DAX]),
    (n("lib_played_both"), [README, EXEC, FIND]),
    (n("overlap_shared_tracks"), [FIND, DAX]),
    (f1("spotify_hours_per_month_h1_2026"), [README, EXEC, FIND]),
    (f1("spotify_hours_per_month_h2_2026"), [README, EXEC, FIND]),
    (f0("android_share_of_spotify_hours"), [README, EXEC, FIND]),
    (f0("late_night_share_of_hours"), [README, EXEC, FIND]),
    (f0("hours_in_sessions_1h_plus"), [README, EXEC, FIND]),
    (f0("sessions_under_3h"), [EXEC, FIND]),
    (str(int(float(FINDINGS["platform_eras_since_2023_07"]))) + " ", [README, EXEC, FIND]),
    # Earbud comparison (RQ4 decision matrix)
    (n("sp_fwdbtn_plays"), [README, EXEC, FIND]),
    (p1("sp_fwdbtn_share"), [EXEC, FIND]),
    (p1("sp_android_share"), [FIND]),
    (p1("sp_shuffle_share"), [FIND]),
    (n("leak_playlist_distinct_tracks") + " tracks", [FIND]),
    (f0("rap_trap_drill_share_of_mapped_plays"), [README, EXEC, FIND]),
]


@pytest.mark.parametrize("text,docs", CASES, ids=[c[0].strip() for c in CASES])
def test_number_quoted_in_docs(text, docs):
    missing = [d for d in docs if text not in (REPO_ROOT / d).read_text(encoding="utf-8")]
    assert not missing, f"{text!r} not found in {missing}"


def test_top_affinity_artists_quoted():
    names = [s.strip() for s in FINDINGS["top_affinity_artists"].split(",")]
    for d in (README, EXEC, FIND):
        body = (REPO_ROOT / d).read_text(encoding="utf-8")
        assert all(name in body for name in names), d


def test_retired_numbers_absent():
    """Figures from the pre-fix prototype must not reappear as current claims."""
    import re
    retired = re.compile(r"(?<![\w#.,])(?:14,605|894)(?![\w.,])")  # standalone, not inside e.g. #00b894
    for d in (README, EXEC, FIND, MET, DAX):
        body = (REPO_ROOT / d).read_text(encoding="utf-8")
        assert not retired.search(body), d
