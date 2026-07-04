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
            from dub import run_pipeline, master_to_subtitles
        except ImportError as e:
            self.error.emit(f"dub_gen import failed: {e}")
            return

        try:
            from core.dub_pipeline import make_pipeline_config
        except ImportError as e:
            self.error.emit(f"dub_pipeline import failed: {e}")
            return

        cfg = make_pipeline_config(
            self._video_url,
            self._target_lang,
            self._output_dir,
            self._app_config,
        )
        cfg.separate_vocals = False  # subtitle mode: skip Demucs, faster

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
