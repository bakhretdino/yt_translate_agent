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
