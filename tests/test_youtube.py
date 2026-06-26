from core.youtube import _parse_yt_dlp_entry, get_watch_url, VideoResult


def test_parse_yt_dlp_entry_full():
    data = {
        "id": "dQw4w9WgXcQ",
        "title": "Rick Astley - Never Gonna Give You Up",
        "duration": 213,
        "webpage_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    }
    result = _parse_yt_dlp_entry(data)
    assert isinstance(result, VideoResult)
    assert result.video_id == "dQw4w9WgXcQ"
    assert result.title == "Rick Astley - Never Gonna Give You Up"
    assert result.duration == 213
    assert result.url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def test_parse_yt_dlp_entry_no_webpage_url():
    data = {"id": "abc123", "title": "Test Video", "duration": 100}
    result = _parse_yt_dlp_entry(data)
    assert result.url == "https://www.youtube.com/watch?v=abc123"


def test_parse_yt_dlp_entry_missing_duration():
    data = {"id": "xyz", "title": "No Duration", "webpage_url": "https://youtube.com/watch?v=xyz"}
    result = _parse_yt_dlp_entry(data)
    assert result.duration == 0


def test_get_watch_url():
    url = get_watch_url("dQw4w9WgXcQ")
    assert url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
