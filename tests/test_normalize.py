from src.transform.normalize import (canonicalize_artist, extract_featured_artists, extract_yt_video_id,
                                     normalize_track_key, parse_iso_wat)


def test_legal_names_and_topic_channels_resolve_to_stage_names():
    assert canonicalize_artist("Jarad Higgins") == "Juice WRLD"
    assert canonicalize_artist("Juice WRLD - Topic") == "Juice WRLD"
    assert canonicalize_artist("") == "Unknown Artist"


def test_featured_artists_parsed_from_feat_and_with():
    assert extract_featured_artists("Song (feat. Juice WRLD & Polo G)") == ["Juice WRLD", "Polo G"]
    assert extract_featured_artists("Song [with The Kid LAROI]") == ["The Kid LAROI"]
    assert extract_featured_artists("Plain Song") == []


def test_track_key_ignores_features_and_brackets():
    a = normalize_track_key("Song (feat. X) [Official Video]", "Juice WRLD")
    assert a == normalize_track_key("song", "Juice WRLD") == "juice wrld::song"


def test_timestamps_convert_to_wat():
    _, wat = parse_iso_wat("2024-01-01T23:30:00Z")
    assert (wat.date().isoformat(), wat.hour) == ("2024-01-02", 0)


def test_video_id_extraction():
    assert extract_yt_video_id("https://music.youtube.com/watch?v=abcdefghijk&list=x") == "abcdefghijk"
    assert extract_yt_video_id(None) is None
