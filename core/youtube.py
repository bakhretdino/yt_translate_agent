import json
import subprocess
from dataclasses import dataclass


@dataclass
class VideoResult:
    video_id: str
    title: str
    duration: int
    url: str


def _parse_yt_dlp_entry(data: dict) -> VideoResult:
    video_id = data.get("id", "")
    return VideoResult(
        video_id=video_id,
        title=data.get("title", "(untitled)"),
        duration=int(data.get("duration") or 0),
        url=data.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}",
    )


def get_watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def search(query: str, max_results: int = 10) -> list[VideoResult]:
    """Search YouTube and return a list of VideoResult using yt-dlp."""
    cmd = [
        "yt-dlp",
        f"ytsearch{max_results}:{query}",
        "--dump-json",
        "--no-download",
        "--no-playlist",
        "--quiet",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        return []

    entries: list[VideoResult] = []
    for line in result.stdout.strip().splitlines():
        if not line.strip():
            continue
        try:
            data = json.loads(line)
            entries.append(_parse_yt_dlp_entry(data))
        except (json.JSONDecodeError, KeyError):
            continue
    return entries
