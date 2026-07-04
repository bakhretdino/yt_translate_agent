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
