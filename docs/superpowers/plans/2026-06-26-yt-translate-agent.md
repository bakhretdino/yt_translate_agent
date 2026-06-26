# YouTube Translate Agent — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Python desktop app that searches YouTube, streams videos natively, and lets the user generate CC subtitles or dubbed audio for any video using the sibling `dub_gen` pipeline.

**Architecture:** PySide6 desktop window with a split layout: search panel (left) + mpv video player (right) + translate controls (bottom). The `dub_gen/dub.py` module is imported directly via `sys.path`. Long-running pipeline tasks run in `QThread` workers so the UI stays responsive. Per-video output is cached in `~/.cache/yt_translate_agent/<video_id>/`.

**Tech Stack:** PySide6 (UI), python-mpv + libmpv (video player), yt-dlp (YouTube search + stream resolution), openai-whisper + nllb/piper from dub_gen (translation pipeline), pytest (tests).

## Global Constraints

- Python 3.10–3.12 (matches dub_gen requirement)
- `dub_gen/` lives at `../../dub_gen/` relative to the project root (i.e. `../dub_gen` from the repo root at `Desktop/projects/yt_translate_agent/`)
- libmpv must be installed: `brew install mpv` on macOS
- All pipeline output goes to `~/.cache/yt_translate_agent/<video_id>/`
- No API keys required by default (nllb for translation, piper for TTS — both local)
- Default Whisper model: `medium` on `cpu`
- Default TTS: `piper` with `en_US-ryan-high`
- Default translation: `nllb`

---

## File Map

```
yt_translate_agent/
├── main.py                      CREATE  Entry point: QApplication + MainWindow
├── requirements.txt             CREATE  All Python deps
├── config.py                    CREATE  AppConfig dataclass
├── core/
│   ├── __init__.py              CREATE  Empty
│   ├── youtube.py               CREATE  VideoResult, search(), get_watch_url()
│   ├── subtitle_pipeline.py     CREATE  SubtitleWorker (QThread), segments_to_srt()
│   └── dub_pipeline.py          CREATE  DubWorker (QThread), make_pipeline_config()
├── ui/
│   ├── __init__.py              CREATE  Empty
│   ├── main_window.py           CREATE  MainWindow (QMainWindow), layout wiring
│   ├── search_panel.py          CREATE  SearchPanel + SearchWorker (QThread)
│   ├── player_widget.py         CREATE  PlayerWidget (mpv embed + controls)
│   └── translate_panel.py       CREATE  TranslatePanel (CC/Audio mode, lang, Run button)
└── tests/
    ├── test_youtube.py          CREATE  Tests for _parse_yt_dlp_entry()
    ├── test_subtitle_pipeline.py CREATE  Tests for segments_to_srt()
    └── test_dub_pipeline.py     CREATE  Tests for make_pipeline_config()
```

---

### Task 1: Project scaffold + config

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `core/__init__.py`
- Create: `ui/__init__.py`
- Create: `tests/__init__.py` (empty, lets pytest discover tests)

**Interfaces:**
- Produces: `AppConfig` dataclass importable as `from config import AppConfig`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_config.py
from config import AppConfig
from pathlib import Path

def test_app_config_defaults():
    cfg = AppConfig()
    assert cfg.translation_backend == "nllb"
    assert cfg.tts_backend == "piper"
    assert cfg.whisper_model == "medium"
    assert cfg.whisper_device == "cpu"
    assert "yt_translate_agent" in cfg.cache_dir

def test_app_config_cache_dir_is_absolute():
    cfg = AppConfig()
    assert Path(cfg.cache_dir).is_absolute()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/usuario/Desktop/projects/yt_translate_agent
python -m pytest tests/test_config.py -v
```

Expected: `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Create directory structure and files**

```bash
mkdir -p core ui tests
touch core/__init__.py ui/__init__.py tests/__init__.py
```

- [ ] **Step 4: Write `requirements.txt`**

```
# UI
PySide6>=6.6.0
python-mpv>=1.0.7

# YouTube
yt-dlp>=2024.1.0

# Pipeline (matches dub_gen requirements)
openai-whisper>=20231117
pydub>=0.25.1
librosa>=0.10.0
soundfile>=0.12.1
numpy>=1.24.0
noisereduce>=3.0.0
pedalboard>=0.9.0
torchaudio>=2.1.0
transformers>=4.37.0
sentencepiece>=0.1.99
piper-tts>=1.2.0

# Dev
pytest>=8.0.0
```

- [ ] **Step 5: Write `config.py`**

```python
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AppConfig:
    translation_backend: str = "nllb"
    tts_backend: str = "piper"
    whisper_model: str = "medium"
    whisper_device: str = "cpu"
    piper_voice: str = "en_US-ryan-high"
    deepl_api_key: str = ""
    claude_api_key: str = ""
    cache_dir: str = field(
        default_factory=lambda: str(Path.home() / ".cache" / "yt_translate_agent")
    )
```

- [ ] **Step 6: Run test to verify it passes**

```bash
python -m pytest tests/test_config.py -v
```

Expected: `2 passed`

- [ ] **Step 7: Install dependencies**

```bash
pip install PySide6 python-mpv yt-dlp pytest
```

(Heavy ML deps like whisper/piper installed when first pipeline run occurs.)

- [ ] **Step 8: Commit**

```bash
git add requirements.txt config.py core/__init__.py ui/__init__.py tests/__init__.py tests/test_config.py
git commit -m "feat: project scaffold, requirements, AppConfig"
```

---

### Task 2: YouTube search module

**Files:**
- Create: `core/youtube.py`
- Create: `tests/test_youtube.py`

**Interfaces:**
- Produces:
  - `VideoResult(video_id: str, title: str, duration: int, url: str)`
  - `search(query: str, max_results: int = 10) -> list[VideoResult]`
  - `_parse_yt_dlp_entry(data: dict) -> VideoResult` (internal, tested directly)
  - `get_watch_url(video_id: str) -> str`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_youtube.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_youtube.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.youtube'`

- [ ] **Step 3: Write `core/youtube.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_youtube.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add core/youtube.py tests/test_youtube.py
git commit -m "feat: YouTube search module with yt-dlp"
```

---

### Task 3: Player widget

**Files:**
- Create: `ui/player_widget.py`
- Create: `main.py` (minimal stub for manual testing)

**Interfaces:**
- Produces: `PlayerWidget(QWidget)` with:
  - `load_url(url: str)` — loads a YouTube URL (or local file)
  - `add_subtitle(path: str)` — adds and enables an SRT subtitle track
  - `set_dubbed_audio(path: str)` — adds and selects a local audio track
  - `toggle_play_pause()` — play/pause
  - `seek(seconds: float)` — seek to position

- [ ] **Step 1: Write `ui/player_widget.py`**

(No unit test possible without a display; test manually in Step 4.)

```python
import mpv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSlider, QLabel,
)
from PySide6.QtCore import Qt, QTimer


class PlayerWidget(QWidget):
    """Embeds an mpv player window inside a Qt widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self._player: mpv.MPV | None = None
        self._duration: float = 0.0
        self._seeking = False

        # Controls bar
        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedWidth(40)
        self._play_btn.clicked.connect(self.toggle_play_pause)

        self._seek_slider = QSlider(Qt.Horizontal)
        self._seek_slider.setRange(0, 1000)
        self._seek_slider.sliderPressed.connect(self._on_slider_pressed)
        self._seek_slider.sliderReleased.connect(self._on_slider_released)

        self._time_label = QLabel("0:00 / 0:00")

        controls = QHBoxLayout()
        controls.addWidget(self._play_btn)
        controls.addWidget(self._seek_slider)
        controls.addWidget(self._time_label)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)  # mpv renders into the stretch area
        layout.addLayout(controls)

        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._update_position)

    def showEvent(self, event):
        super().showEvent(event)
        if self._player is None:
            self._player = mpv.MPV(
                wid=str(int(self.winId())),
                ytdl=True,
                input_default_bindings=True,
                input_vo_keyboard=True,
            )
            self._player.observe_property("duration", self._on_duration)

    def _on_duration(self, name, value):
        if value:
            self._duration = float(value)

    def _update_position(self):
        if self._player is None or self._seeking:
            return
        pos = self._player.time_pos or 0.0
        dur = self._duration or 1.0
        self._seek_slider.setValue(int(pos / dur * 1000))
        self._time_label.setText(f"{_fmt(pos)} / {_fmt(self._duration)}")

    def _on_slider_pressed(self):
        self._seeking = True

    def _on_slider_released(self):
        if self._player and self._duration:
            target = self._seek_slider.value() / 1000.0 * self._duration
            self._player.seek(target, reference="absolute")
        self._seeking = False

    def load_url(self, url: str):
        if self._player is None:
            return
        self._player.play(url)
        self._timer.start()
        self._play_btn.setText("⏸")

    def toggle_play_pause(self):
        if self._player is None:
            return
        self._player.pause = not self._player.pause
        self._play_btn.setText("▶" if self._player.pause else "⏸")

    def add_subtitle(self, path: str):
        """Add a local .srt file and make it the active subtitle track."""
        if self._player:
            self._player.sub_add(path, "select")

    def set_dubbed_audio(self, path: str):
        """Add a local .wav dubbed audio file and switch to it."""
        if self._player:
            self._player.audio_add(path, "select")

    def seek(self, seconds: float):
        if self._player:
            self._player.seek(seconds, reference="absolute")


def _fmt(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 60}:{s % 60:02d}"
```

- [ ] **Step 2: Write `main.py` (minimal stub for manual testing)**

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from ui.player_widget import PlayerWidget


def main():
    app = QApplication(sys.argv)
    win = QMainWindow()
    win.setWindowTitle("YT Translate Agent")
    win.resize(1000, 600)
    player = PlayerWidget()
    win.setCentralWidget(player)
    win.show()
    # Test: load a YouTube video
    player.load_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Manual test — verify video plays**

```bash
python main.py
```

Expected: Window opens, Rick Astley video starts playing, play/pause button and seek slider work.

If libmpv is missing:
```bash
brew install mpv
```

- [ ] **Step 4: Commit**

```bash
git add ui/player_widget.py main.py
git commit -m "feat: mpv player widget with play/pause and seek"
```

---

### Task 4: Search panel and main window layout

**Files:**
- Create: `ui/search_panel.py`
- Modify: `ui/main_window.py` (full file, new)
- Modify: `main.py` (update stub to use MainWindow)

**Interfaces:**
- Consumes: `search(query, max_results) -> list[VideoResult]` from `core.youtube`
- Produces:
  - `SearchPanel(QWidget)` with signal `video_selected(VideoResult)`
  - `MainWindow(QMainWindow)` wiring search → player

- [ ] **Step 1: Write `ui/search_panel.py`**

```python
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QLabel,
)
from PySide6.QtCore import Qt, Signal, QThread, QObject
from core.youtube import search, VideoResult


class _SearchWorker(QObject):
    results_ready = Signal(list)  # list[VideoResult]
    error = Signal(str)

    def __init__(self, query: str):
        super().__init__()
        self._query = query

    def run(self):
        try:
            results = search(self._query)
            self.results_ready.emit(results)
        except Exception as e:
            self.error.emit(str(e))


class SearchPanel(QWidget):
    video_selected = Signal(VideoResult)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(320)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search YouTube…")
        self._search_input.returnPressed.connect(self._do_search)

        self._search_btn = QPushButton("Search")
        self._search_btn.clicked.connect(self._do_search)

        top = QHBoxLayout()
        top.addWidget(self._search_input)
        top.addWidget(self._search_btn)

        self._status = QLabel("")
        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._on_item_double_clicked)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self._status)
        layout.addWidget(self._list)

        self._results: list[VideoResult] = []
        self._thread: QThread | None = None

    def _do_search(self):
        query = self._search_input.text().strip()
        if not query:
            return
        self._status.setText("Searching…")
        self._list.clear()
        self._results = []
        self._search_btn.setEnabled(False)

        self._thread = QThread()
        self._worker = _SearchWorker(query)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.results_ready.connect(self._on_results)
        self._worker.error.connect(self._on_error)
        self._worker.results_ready.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.start()

    def _on_results(self, results: list):
        self._results = results
        self._list.clear()
        for r in results:
            mins, secs = divmod(r.duration, 60)
            label = f"{r.title}  [{mins}:{secs:02d}]"
            item = QListWidgetItem(label)
            self._list.addItem(item)
        self._status.setText(f"{len(results)} results")
        self._search_btn.setEnabled(True)

    def _on_error(self, msg: str):
        self._status.setText(f"Error: {msg}")
        self._search_btn.setEnabled(True)

    def _on_item_double_clicked(self, item: QListWidgetItem):
        idx = self._list.row(item)
        if 0 <= idx < len(self._results):
            self.video_selected.emit(self._results[idx])
```

- [ ] **Step 2: Write `ui/main_window.py`**

```python
from PySide6.QtWidgets import QMainWindow, QWidget, QSplitter, QVBoxLayout
from PySide6.QtCore import Qt
from ui.search_panel import SearchPanel
from ui.player_widget import PlayerWidget
from core.youtube import VideoResult


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YT Translate Agent")
        self.resize(1280, 720)

        self._search_panel = SearchPanel()
        self._player = PlayerWidget()

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._search_panel)
        splitter.addWidget(self._player)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        self.setCentralWidget(splitter)

        self._search_panel.video_selected.connect(self._on_video_selected)
        self._current_video: VideoResult | None = None

    def _on_video_selected(self, result: VideoResult):
        self._current_video = result
        self._player.load_url(result.url)
```

- [ ] **Step 3: Update `main.py` to use MainWindow**

```python
import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Manual test — verify search + playback**

```bash
python main.py
```

Expected: Window opens with search panel on left; type a query and press Enter; results appear in list; double-click a result starts the video in the player.

- [ ] **Step 5: Commit**

```bash
git add ui/search_panel.py ui/main_window.py main.py
git commit -m "feat: search panel and main window layout"
```

---

### Task 5: Subtitle pipeline

**Files:**
- Create: `core/subtitle_pipeline.py`
- Create: `tests/test_subtitle_pipeline.py`

**Interfaces:**
- Consumes: functions from `dub_gen/dub.py` (imported via sys.path)
- Produces:
  - `segments_to_srt(segments: list[dict], lang: str) -> str` (pure, tested)
  - `SubtitleWorker(QThread)` with signals:
    - `progress = Signal(str)`
    - `finished = Signal(str)` — path to the generated .srt file
    - `error = Signal(str)`
  - Constructor: `SubtitleWorker(video_url, target_lang, output_dir, app_config)`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_subtitle_pipeline.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_subtitle_pipeline.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.subtitle_pipeline'`

- [ ] **Step 3: Write `core/subtitle_pipeline.py`**

```python
import sys
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from config import AppConfig

_DUB_GEN_DIR = str(Path(__file__).parent.parent.parent / "dub_gen")
if _DUB_GEN_DIR not in sys.path:
    sys.path.insert(0, _DUB_GEN_DIR)


def segments_to_srt(segments: list[dict], lang: str) -> str:
    """Convert a list of master.json segment dicts to SRT text for the given language."""
    lines: list[str] = []
    idx = 1
    for seg in segments:
        text = seg.get("translations", {}).get(lang, "").strip()
        if not text:
            continue
        start = seg.get("start", 0.0)
        end = seg.get("end", start + 1.0)
        lines.append(str(idx))
        lines.append(f"{_ts(start)} --> {_ts(end)}")
        lines.append(text)
        lines.append("")
        idx += 1
    return "\n".join(lines)


def _ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1_000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


class SubtitleWorker(QThread):
    """Runs the subtitle generation pipeline in a background thread.

    Stages: download audio → transcribe (Whisper) → translate (nllb) → export .srt
    Uses dub_gen/dub.py functions directly.
    """

    progress = Signal(str)
    finished = Signal(str)  # path to .srt file
    error = Signal(str)

    def __init__(
        self,
        video_url: str,
        target_lang: str,
        output_dir: str,
        app_config: AppConfig,
    ):
        super().__init__()
        self._video_url = video_url
        self._target_lang = target_lang
        self._output_dir = output_dir
        self._app_config = app_config

    def run(self):
        try:
            from dub import (
                PipelineConfig,
                run_pipeline,
                master_to_subtitles,
            )
        except ImportError as e:
            self.error.emit(f"dub_gen import failed: {e}")
            return

        cfg = PipelineConfig(
            youtube_url=self._video_url,
            target_lang=self._target_lang,
            output_dir=self._output_dir,
            translation_backend=self._app_config.translation_backend,
            whisper_model=self._app_config.whisper_model,
            whisper_device=self._app_config.whisper_device,
            separate_vocals=False,  # skip demucs for subtitle-only mode (faster)
        )

        try:
            self.progress.emit("Downloading audio…")
            # stop_after="translate" skips TTS and alignment — we only need subtitles
            run_pipeline(cfg, stop_after="translate")

            self.progress.emit("Exporting subtitles…")
            paths = master_to_subtitles(
                str(Path(self._output_dir) / "master.json"),
                out_dir=self._output_dir,
                fmt="srt",
            )
            if not paths:
                self.error.emit("No subtitles generated")
                return

            # Return the srt for the requested target language
            target_srt = str(
                Path(self._output_dir) / f"subs_{self._target_lang}.srt"
            )
            if Path(target_srt).exists():
                self.finished.emit(target_srt)
            else:
                self.finished.emit(paths[0])
        except Exception as e:
            self.error.emit(str(e))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_subtitle_pipeline.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add core/subtitle_pipeline.py tests/test_subtitle_pipeline.py
git commit -m "feat: subtitle pipeline worker and SRT formatting"
```

---

### Task 6: Dubbed audio pipeline

**Files:**
- Create: `core/dub_pipeline.py`
- Create: `tests/test_dub_pipeline.py`

**Interfaces:**
- Consumes: `AppConfig` from `config`, `PipelineConfig` + `run_pipeline` from dub_gen
- Produces:
  - `make_pipeline_config(video_url, target_lang, output_dir, app_config) -> PipelineConfig`
  - `DubWorker(QThread)` with signals:
    - `progress = Signal(str)`
    - `finished = Signal(str)` — path to `dubbed_output.wav`
    - `error = Signal(str)`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_dub_pipeline.py
import sys
from pathlib import Path

_DUB_GEN_DIR = str(Path(__file__).parent.parent.parent / "dub_gen")
if _DUB_GEN_DIR not in sys.path:
    sys.path.insert(0, _DUB_GEN_DIR)

from config import AppConfig
from core.dub_pipeline import make_pipeline_config


def test_make_pipeline_config_basic():
    app_cfg = AppConfig()
    cfg = make_pipeline_config(
        video_url="https://www.youtube.com/watch?v=abc123",
        target_lang="en",
        output_dir="/tmp/test_output",
        app_config=app_cfg,
    )
    assert cfg.youtube_url == "https://www.youtube.com/watch?v=abc123"
    assert cfg.target_lang == "en"
    assert cfg.output_dir == "/tmp/test_output"
    assert cfg.translation_backend == "nllb"
    assert cfg.tts_backend == "piper"
    assert cfg.piper_voice == "en_US-ryan-high"


def test_make_pipeline_config_custom_backend():
    app_cfg = AppConfig(translation_backend="ollama", tts_backend="chatterbox")
    cfg = make_pipeline_config(
        video_url="https://youtube.com/watch?v=x",
        target_lang="es",
        output_dir="/tmp/x",
        app_config=app_cfg,
    )
    assert cfg.translation_backend == "ollama"
    assert cfg.tts_backend == "chatterbox"
    assert cfg.target_lang == "es"


def test_make_pipeline_config_whisper_settings():
    app_cfg = AppConfig(whisper_model="small", whisper_device="mps")
    cfg = make_pipeline_config(
        video_url="https://youtube.com/watch?v=y",
        target_lang="fr",
        output_dir="/tmp/y",
        app_config=app_cfg,
    )
    assert cfg.whisper_model == "small"
    assert cfg.whisper_device == "mps"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_dub_pipeline.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.dub_pipeline'`

- [ ] **Step 3: Write `core/dub_pipeline.py`**

```python
import sys
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from config import AppConfig

_DUB_GEN_DIR = str(Path(__file__).parent.parent.parent / "dub_gen")
if _DUB_GEN_DIR not in sys.path:
    sys.path.insert(0, _DUB_GEN_DIR)


def make_pipeline_config(
    video_url: str,
    target_lang: str,
    output_dir: str,
    app_config: AppConfig,
):
    """Build a dub.py PipelineConfig from app settings. Pure function, no side effects."""
    from dub import PipelineConfig

    return PipelineConfig(
        youtube_url=video_url,
        target_lang=target_lang,
        output_dir=output_dir,
        translation_backend=app_config.translation_backend,
        tts_backend=app_config.tts_backend,
        piper_voice=app_config.piper_voice,
        whisper_model=app_config.whisper_model,
        whisper_device=app_config.whisper_device,
        deepl_api_key=app_config.deepl_api_key,
        claude_api_key=app_config.claude_api_key,
    )


class DubWorker(QThread):
    """Runs the full dubbing pipeline in a background thread.

    Stages: download → separate vocals → transcribe → translate → TTS → align+mix
    Output: dubbed_output.wav in output_dir.
    """

    progress = Signal(str)
    finished = Signal(str)  # path to dubbed_output.wav
    error = Signal(str)

    def __init__(
        self,
        video_url: str,
        target_lang: str,
        output_dir: str,
        app_config: AppConfig,
    ):
        super().__init__()
        self._video_url = video_url
        self._target_lang = target_lang
        self._output_dir = output_dir
        self._app_config = app_config

    def run(self):
        try:
            from dub import run_pipeline
        except ImportError as e:
            self.error.emit(f"dub_gen import failed: {e}")
            return

        cfg = make_pipeline_config(
            self._video_url,
            self._target_lang,
            self._output_dir,
            self._app_config,
        )

        try:
            self.progress.emit("Starting dub pipeline…")
            out_path = run_pipeline(cfg)
            if Path(out_path).exists():
                self.finished.emit(out_path)
            else:
                self.error.emit(f"Output not found: {out_path}")
        except Exception as e:
            self.error.emit(str(e))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_dub_pipeline.py -v
```

Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add core/dub_pipeline.py tests/test_dub_pipeline.py
git commit -m "feat: dub audio pipeline worker"
```

---

### Task 7: Translate panel and full integration

**Files:**
- Create: `ui/translate_panel.py`
- Modify: `ui/main_window.py` (add translate panel + wiring)

**Interfaces:**
- Consumes: `SubtitleWorker` from `core.subtitle_pipeline`, `DubWorker` from `core.dub_pipeline`, `AppConfig` from `config`
- Produces:
  - `TranslatePanel(QWidget)` with:
    - `set_video(url: str, video_id: str)` — called when user selects a video
    - Signal `subtitle_ready(str)` — path to .srt
    - Signal `audio_ready(str)` — path to .wav

- [ ] **Step 1: Write `ui/translate_panel.py`**

```python
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QRadioButton, QButtonGroup,
    QComboBox, QPushButton, QLabel,
)
from PySide6.QtCore import Signal

from config import AppConfig
from core.subtitle_pipeline import SubtitleWorker
from core.dub_pipeline import DubWorker

_LANGUAGES = [
    ("English", "en"),
    ("Spanish", "es"),
    ("French", "fr"),
    ("German", "de"),
    ("Russian", "ru"),
    ("Portuguese", "pt"),
    ("Italian", "it"),
    ("Chinese", "zh"),
    ("Japanese", "ja"),
    ("Korean", "ko"),
]


class TranslatePanel(QWidget):
    subtitle_ready = Signal(str)   # path to .srt
    audio_ready = Signal(str)      # path to dubbed .wav

    def __init__(self, app_config: AppConfig, parent=None):
        super().__init__(parent)
        self._app_config = app_config
        self._video_url: str = ""
        self._video_id: str = ""
        self._worker: SubtitleWorker | DubWorker | None = None

        # Mode selector
        self._cc_radio = QRadioButton("CC Subtitles")
        self._audio_radio = QRadioButton("Dubbed Audio")
        self._cc_radio.setChecked(True)
        mode_group = QButtonGroup(self)
        mode_group.addButton(self._cc_radio)
        mode_group.addButton(self._audio_radio)

        mode_row = QHBoxLayout()
        mode_row.addWidget(self._cc_radio)
        mode_row.addWidget(self._audio_radio)

        # Language selector
        self._lang_combo = QComboBox()
        for label, code in _LANGUAGES:
            self._lang_combo.addItem(label, code)

        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Target:"))
        lang_row.addWidget(self._lang_combo)

        # Run button + status
        self._run_btn = QPushButton("Generate")
        self._run_btn.setEnabled(False)
        self._run_btn.clicked.connect(self._on_run)
        self._status = QLabel("Select a video to translate")

        layout = QVBoxLayout(self)
        layout.addLayout(mode_row)
        layout.addLayout(lang_row)
        layout.addWidget(self._run_btn)
        layout.addWidget(self._status)

    def set_video(self, url: str, video_id: str):
        self._video_url = url
        self._video_id = video_id
        self._run_btn.setEnabled(True)
        self._status.setText("Ready to translate")

    def _on_run(self):
        if not self._video_url:
            return

        target_lang = self._lang_combo.currentData()
        output_dir = str(
            Path(self._app_config.cache_dir) / self._video_id / target_lang
        )
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        self._run_btn.setEnabled(False)

        if self._cc_radio.isChecked():
            self._status.setText("Generating subtitles…")
            self._worker = SubtitleWorker(
                self._video_url, target_lang, output_dir, self._app_config
            )
            self._worker.progress.connect(self._status.setText)
            self._worker.finished.connect(self._on_subtitle_done)
            self._worker.error.connect(self._on_error)
        else:
            self._status.setText("Dubbing audio — this may take several minutes…")
            self._worker = DubWorker(
                self._video_url, target_lang, output_dir, self._app_config
            )
            self._worker.progress.connect(self._status.setText)
            self._worker.finished.connect(self._on_audio_done)
            self._worker.error.connect(self._on_error)

        self._worker.start()

    def _on_subtitle_done(self, path: str):
        self._status.setText(f"Subtitles ready: {Path(path).name}")
        self._run_btn.setEnabled(True)
        self.subtitle_ready.emit(path)

    def _on_audio_done(self, path: str):
        self._status.setText(f"Dubbed audio ready: {Path(path).name}")
        self._run_btn.setEnabled(True)
        self.audio_ready.emit(path)

    def _on_error(self, msg: str):
        self._status.setText(f"Error: {msg}")
        self._run_btn.setEnabled(True)
```

- [ ] **Step 2: Update `ui/main_window.py` to include translate panel**

```python
from PySide6.QtWidgets import QMainWindow, QWidget, QSplitter, QVBoxLayout
from PySide6.QtCore import Qt

from config import AppConfig
from core.youtube import VideoResult
from ui.search_panel import SearchPanel
from ui.player_widget import PlayerWidget
from ui.translate_panel import TranslatePanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YT Translate Agent")
        self.resize(1280, 720)

        self._app_config = AppConfig()

        self._search_panel = SearchPanel()
        self._player = PlayerWidget()
        self._translate_panel = TranslatePanel(self._app_config)

        # Right side: player on top, translate controls on bottom
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(self._player, stretch=1)
        right_layout.addWidget(self._translate_panel)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._search_panel)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        self.setCentralWidget(splitter)

        self._search_panel.video_selected.connect(self._on_video_selected)
        self._translate_panel.subtitle_ready.connect(self._player.add_subtitle)
        self._translate_panel.audio_ready.connect(self._player.set_dubbed_audio)

        self._current_video: VideoResult | None = None

    def _on_video_selected(self, result: VideoResult):
        self._current_video = result
        self._player.load_url(result.url)
        self._translate_panel.set_video(result.url, result.video_id)
```

- [ ] **Step 3: Manual test — full end-to-end**

```bash
python main.py
```

Expected end-to-end test sequence:
1. Search for a short video (e.g. "hello world python tutorial")
2. Double-click a result — video starts playing
3. Select "CC Subtitles", pick a target language, click "Generate"
4. Status label shows progress messages (Downloading audio…, Exporting subtitles…)
5. When done: subtitle file is added to the player, subtitles appear on video

For audio dub (takes much longer):
1. Select "Dubbed Audio", pick English, click "Generate"
2. Wait for full pipeline (~5–30 min depending on video length and hardware)
3. When done: dubbed audio track is switched in, video plays with translated voice

- [ ] **Step 4: Run all tests to confirm nothing broke**

```bash
python -m pytest tests/ -v
```

Expected: `all tests pass`

- [ ] **Step 5: Commit**

```bash
git add ui/translate_panel.py ui/main_window.py
git commit -m "feat: translate panel with CC subtitle and audio dub modes"
```

---

## Post-implementation notes

**First run setup checklist:**
```bash
# 1. Install libmpv (macOS)
brew install mpv

# 2. Install Python packages
pip install -r requirements.txt

# 3. Run app
python main.py
```

**First subtitle generation** will auto-download:
- Whisper `medium` model (~1.5GB) to `~/.cache/whisper/`
- NLLB-200 model (~600MB) via HuggingFace

**First audio dub** will additionally download:
- Piper `en_US-ryan-high` voice (~65MB) to `~/.cache/piper_voices/`

**Cache structure** (per video, per language):
```
~/.cache/yt_translate_agent/
  └── {video_id}/
      └── {lang}/
          ├── source.wav
          ├── master.json          ← cached segments + translations
          ├── subs_{lang}.srt      ← subtitle output
          └── dubbed_output.wav    ← audio dub output
```

Rerunning translate on a cached video skips already-completed stages automatically (dub.py resume logic).
