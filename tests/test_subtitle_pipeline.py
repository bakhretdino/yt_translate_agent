from core.subtitle_pipeline import segments_to_srt


def test_segments_to_srt_basic():
    segs = [
        {"index": 0, "start": 0.0, "end": 2.5, "translations": {"en": "Hello"}},
        {"index": 1, "start": 3.0, "end": 5.5, "translations": {"en": "World"}},
    ]
    srt = segments_to_srt(segs, "en")
    assert "1\n00:00:00,000 --> 00:00:02,500\nHello" in srt
    assert "2\n00:00:03,000 --> 00:00:05,500\nWorld" in srt


def test_segments_to_srt_skips_empty_translation():
    segs = [
        {"index": 0, "start": 0.0, "end": 2.0, "translations": {"en": "Hello"}},
        {"index": 1, "start": 2.5, "end": 4.0, "translations": {"en": ""}},
        {"index": 2, "start": 4.5, "end": 6.0, "translations": {"en": "Bye"}},
    ]
    srt = segments_to_srt(segs, "en")
    lines = [l for l in srt.split("\n") if l.strip().isdigit()]
    assert lines == ["1", "2"]


def test_segments_to_srt_missing_lang():
    segs = [
        {"index": 0, "start": 0.0, "end": 2.0, "translations": {"fr": "Bonjour"}},
    ]
    srt = segments_to_srt(segs, "en")
    assert srt.strip() == ""


def test_segments_to_srt_timestamp_format():
    segs = [
        {"index": 0, "start": 3661.5, "end": 3663.0, "translations": {"en": "Test"}},
    ]
    srt = segments_to_srt(segs, "en")
    assert "01:01:01,500 --> 01:01:03,000" in srt
