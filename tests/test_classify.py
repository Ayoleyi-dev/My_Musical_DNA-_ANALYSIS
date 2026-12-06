"""YouTube event classification rules, on synthetic entries only."""
import pytest

from src.config import (CLASS_AD, CLASS_DELETED, CLASS_OTHER, CLASS_POST, CLASS_STD_MUSIC,
                        CLASS_STD_OTHER, CLASS_YTM_STREAM, CLASS_YTM_UNAVAILABLE)
from src.transform.youtube import classify_event, entry_signals

SUBS = [{"name": "Some Channel", "url": "https://www.youtube.com/channel/x"}]
ADS = [{"name": "From Google Ads"}]
VID = "https://www.youtube.com/watch?v=abcdefghijk"


def classify(entry, music=False, deleted_music=False):
    return classify_event(entry_signals(entry), lambda: music, lambda: deleted_music)


def test_ytm_with_metadata_is_stream():
    e = {"header": "YouTube Music", "title": "Watched Song", "titleUrl": VID, "subtitles": SUBS}
    assert classify(e) == (CLASS_YTM_STREAM, 1)


def test_ytm_without_metadata_is_unavailable_but_still_music():
    e = {"header": "YouTube Music", "title": "Watched " + VID, "titleUrl": VID}
    assert classify(e) == (CLASS_YTM_UNAVAILABLE, 1)


def test_ad_beats_everything_except_ytm():
    e = {"header": "YouTube", "title": "Watched Ad", "titleUrl": VID, "details": ADS}
    assert classify(e, music=True) == (CLASS_AD, 0)


@pytest.mark.parametrize("has_subs", [True, False])
def test_post_is_identified_by_url(has_subs):
    e = {"header": "YouTube", "title": "Viewed Some post", "titleUrl": "https://www.youtube.com/post/Ugkx123",
         "subtitles": SUBS if has_subs else None}
    assert classify(e, music=True) == (CLASS_POST, 0)


def test_viewed_prefix_alone_is_not_a_post():
    """Regression: the prototype treated every 'Viewed ...' title as a community post."""
    e = {"header": "YouTube", "title": "Viewed something", "titleUrl": None}
    assert classify(e)[0] == CLASS_OTHER


def test_deleted_video_uses_library_or_playlist_evidence():
    e = {"header": "YouTube", "title": "Watched " + VID, "titleUrl": VID}
    assert classify(e, deleted_music=True) == (CLASS_DELETED, 1)
    assert classify(e, deleted_music=False) == (CLASS_DELETED, 0)


def test_standard_video_split_by_music_heuristic():
    e = {"header": "YouTube", "title": "Watched Artist - Song", "titleUrl": VID, "subtitles": SUBS}
    assert classify(e, music=True) == (CLASS_STD_MUSIC, 1)
    assert classify(e, music=False) == (CLASS_STD_OTHER, 0)
