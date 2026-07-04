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
